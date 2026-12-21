"""Installer logic for install.sh. Python 3.8+, stdlib only. Idempotent: every write is a full copy or a marker block."""
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from contextlib import suppress
from pathlib import Path

BEGIN, END = "<!-- specter:begin -->", "<!-- specter:end -->"
KIT_PARTS = ("AGENT_RULES.md", "CHARTER.md", "CONTRACT", "playbooks", "templates", "roles", "scripts", "hooks", "docs")
HOOK_TAG = "specter"
ROLE_TAG = ".specs/kit/roles/"
RETIRED = {d + old + ".md": new for old, new in (("generator", "builder"), ("reviewer", "inspector"))
           for d in (".specs/kit/roles/", ".claude/agents/")}  # root-relative path: the role that replaced it
RULES_TAG = "Spec-first workflow (specter)"


HOME = Path.home()
# name: (project signals, CLI names, user dirs, project skill dir, user skill dir)
AGENTS = {
    "claude": ([".claude", "CLAUDE.md"], ["claude"], [".claude"], ".claude/skills", ".claude/skills"),
    "codex": ([".codex"], ["codex"], [".codex"], ".agents/skills", ".agents/skills"),
    "cursor": ([".cursor"], ["cursor-agent", "cursor"], [".cursor"], ".cursor/skills", ".cursor/skills"),
    "gemini": ([".gemini", "GEMINI.md"], ["gemini"], [".gemini"], ".gemini/skills", ".gemini/skills"),
    "copilot": ([".github/copilot-instructions.md", ".github/skills"], ["copilot"], [".copilot"], ".github/skills", ".copilot/skills"),
    "antigravity": ([".agent", ".agents/rules", ".agents/workflows"], ["agy"], [".gemini/antigravity-cli", ".gemini/antigravity"],
                    ".agents/skills", ".gemini/antigravity/skills"),
}


def detect_agents(target, args):
    """Return (agents to wire, source, found on machine). Project files say what the team uses; a CLI or home folder
    only says what this machine has, so machine-only finds are reported but not wired unless named with --agents=."""
    forced = [a.split("=", 1)[1] for a in args if a.startswith("--agents=")]
    if forced:
        return [a for a in forced[0].split(",") if a in AGENTS], "override", []
    in_project = [n for n, (signals, _, _, _, _) in AGENTS.items() if any((target / s).exists() for s in signals)]
    if in_project:
        return in_project, "project files", []
    on_machine = [n for n, (_, clis, user_dirs, _, _) in AGENTS.items()
                  if any(shutil.which(c) for c in clis) or any((HOME / d).is_dir() for d in user_dirs)]
    return [], "this machine only", on_machine


BUILD_FILES = ("pom.xml", "build.gradle", "build.gradle.kts", "package.json", "go.mod", "Cargo.toml",
               "pyproject.toml", "setup.py", "composer.json", "Gemfile", "mix.exs")
SOURCE_DIRS = ("src", "app", "lib", "cmd", "internal", "pkg")


def detect_code_globs(target):
    """Source folders at the root and in first-level modules (anything holding a build file or a child repo)."""
    globs = [d + "/*" for d in SOURCE_DIRS if (target / d).is_dir()]
    for module in sorted(p for p in target.iterdir() if p.is_dir() and not p.name.startswith(".")):
        if any((module / b).exists() for b in BUILD_FILES) or (module / ".git").exists():
            globs += [module.name + "/" + d + "/*" for d in SOURCE_DIRS if (module / d).is_dir()]
    return globs


class Ctx:
    """One run's state, passed down so a second run in one process starts clean. root: the target (None for --user);
    args: the CLI flags; up: backup state {"old", "rec", "dir", "saved"}, set by install() in every mode; owned: project
    files put_owned or install_hook wrote or found current, which go in MANIFEST."""
    def __init__(self, root, args):
        self.root, self.args, self.up, self.owned = root, args, None, []


def dry(c):
    return "--dry-run" in c.args


def say(c, msg, always=False):
    if always or not dry(c):
        print("  " + msg)


def write(c, path, kind, fn):
    """The only way install() touches disk. kind: create, modify or replace. In --dry-run: print and skip fn."""
    if dry(c):
        print("  " + kind + " " + shown(c, path))
    else:
        fn()


def put_file(c, path, text):
    """Write text unless the file already holds it. Returns True when a write was planned."""
    old = path.read_text() if path.exists() else None
    if old == text:
        return False
    def go():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    write(c, path, "create" if old is None else "replace", go)
    return True


def blob_id(data):
    """git's blob hash, so a file compares with `git ls-tree` output without a git call per file."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def manifest(kit):
    """{root-relative path: blob id} from kit/MANIFEST, or None when it is missing or malformed."""
    try:
        pairs = [l.split(" ", 1) for l in (kit / "MANIFEST").read_text().splitlines() if l]
    except OSError:
        return None
    return {path: blob for blob, path in pairs} if pairs and all(len(p) == 2 for p in pairs) else None


def recorded(kit_home, kit, old):
    """{root-relative path: blob id} of what the old kit shipped: its MANIFEST, else the v<old> tag, else None (unverified)."""
    rec = manifest(kit)
    if rec is not None:
        return rec
    done = git(kit_home, "ls-tree", "-r", "-z", "v" + old, "--", *["kit/" + p for p in KIT_PARTS])
    if done.returncode != 0 or not done.stdout:
        return None
    rec = {}
    for entry in done.stdout.split("\0"):
        meta, _, path = entry.partition("\t")
        if path and path != "kit/scripts/install.py":
            rec[".specs/" + path] = meta.split()[2]
    return rec or None


def kit_files(kit):
    return sorted(f for f in kit.rglob("*") if f.is_file() and f.name not in ("MANIFEST", "VERSION") and "__pycache__" not in f.parts)


def keep(c, path, new, rel=None, was=None):
    """Copy path into .specs/kit.bak-<old>/ (at rel when given) unless its bytes are the recorded ones (its row, else the
    blob id was), or the new ones."""
    if c.up is None or not path.is_file():
        return
    have, key = blob_id(path.read_bytes()), shown(c, path)
    if have == (blob_id(new) if new is not None else None) or (c.up["rec"] or {}).get(key, was) == have:
        return
    if c.up["dir"] is None:
        base = c.root / (".specs/kit.bak-" + c.up["old"])
        c.up["dir"] = next(d for d in [base] + [Path(str(base) + "-%d" % n) for n in range(2, 10000)] if not d.exists())
    rel = rel or (key[len(".specs/kit/"):] if key.startswith(".specs/kit/") else "project/" + key)
    dst = c.up["dir"] / rel
    def go():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dst)
    write(c, path, "back up", go)
    c.up["saved"].append(key)


def vtuple(v):  # X.Y.Z[-dev][+commit] -> (X, Y, Z, rank): a dev label ranks -1, just below its release
    return tuple(map(int, m[1].split("."))) + (-1 if m[2] else 0,) if (m := re.fullmatch(r"(\d+(?:\.\d+)*)(-dev)?(?:\+.*)?", v)) else None


def notes(text, old, new):
    """[(version, [action], [(key, default, prose)])] for each `## <version>` block of upgrading.md with old < v <= new.
    An old version that does not parse keeps every block."""
    lo, hi, out = vtuple(old), vtuple(new), []
    hi = hi and hi[:-1] + (0,)  # a dev new label counts as its release, so its open block shows
    for m in re.finditer(r"^## (\S+)\n(.*?)(?=^## |\Z)", text, re.M | re.S):
        v = vtuple(m.group(1))
        if v is None or (lo is not None and not lo < v) or (hi is not None and v > hi):
            continue
        body = re.sub(r"\n[ \t]+", " ", m.group(2))  # join wrapped lines
        out.append((m.group(1), re.findall(r"^- action: (.*)$", body, re.M),
                    re.findall(r"^- key: `(\w+)` = `([^`]*)`:? ?(.*)$", body, re.M)))
    return out


def upgrade_report(kit, src_kit, specs, old, new):
    """Lines describing what this upgrade does, from the old kit on disk (call before it is replaced)."""
    def tree(root):
        return {f.relative_to(root).as_posix(): blob_id(f.read_bytes()) for f in kit_files(root)
                if f.name != "install.py" and f.relative_to(root).parts[0] in KIT_PARTS}
    have, want = tree(kit), tree(src_kit)
    add, chg, rm = sorted(want.keys() - have.keys()), sorted(p for p in want.keys() & have.keys() if want[p] != have[p]), sorted(have.keys() - want.keys())
    lines = ["kit files: %d added, %d changed, %d removed" % (len(add), len(chg), len(rm))]
    lines += ["  " + sign + " " + p for sign, ps in (("+", add), ("~", chg), ("-", rm)) for p in ps]
    text = (src_kit / "docs/upgrading.md").read_text() if (src_kit / "docs/upgrading.md").is_file() else ""
    try:
        config = json.loads((specs / "spec-kit.json").read_text())
    except (OSError, ValueError):
        config = {}
    blocks = notes(text, old, new)
    if vtuple(old) is None:
        lines.append("old version " + old + " is not a release number: showing every release")
    keys = [(k, d, v, pr) for v, _, ks in blocks for k, d, pr in ks if k not in config]
    if keys:
        lines.append("spec-kit.json keys you can add (missing = the default; never written for you):")
        lines += ["  %s = %s (%s): %s" % (k, d, v, pr) for k, d, v, pr in keys]
    gone = sorted(t.name for t in (src_kit / "templates/steering").glob("*.md")
                  if t.name != "project-profile.md" and not (specs / "steering" / t.name).exists())
    if gone:
        lines.append("steering templates not in .specs/steering/: " + ", ".join(gone) + " (copy from .specs/kit/templates/steering/)")
    acts = [(v, a) for v, acts, _ in blocks for a in acts]
    if acts:
        lines.append("action needed (from .specs/kit/docs/upgrading.md):")
        for v, a in acts:
            lines.append("  " + v + ": " + a)
    return lines


def put_owned(c, path, text):
    """put_file for a file specter owns outside the kit (agent, skill, rule): an edited copy is backed up first."""
    keep(c, path, text.encode())
    c.owned.append(path)
    return put_file(c, path, text)


def read_raw(path):
    with open(path, newline="") as f:
        return f.read()


def markers_ok(text, name):
    """No marker, or one begin then one end: the only shapes put_block and drop_block act on (#208)."""
    b, e = text.count(BEGIN), text.count(END)
    if (b, e) == (0, 0) or (b == e == 1 and text.index(BEGIN) < text.index(END)):
        return True
    print("  %s: specter markers are broken (%d begin, %d end): fix them by hand; left as is" % (name, b, e))
    return False


def put_block(c, path, body, create=True):
    """Insert or replace the marker block in path. Appending never touches existing bytes. Returns False if skipped."""
    if not path.exists() and not create:
        return False
    text = read_raw(path) if path.exists() else ""
    if not markers_ok(text, shown(c, path)):
        return False
    nl = "\r\n" if "\r\n" in text else "\n"
    block = (BEGIN + "\n" + body.strip() + "\n" + END).replace("\n", nl)
    pattern = re.compile(re.escape(BEGIN) + ".*?" + re.escape(END), re.S)
    if pattern.search(text):
        new = pattern.sub(lambda _: block, text)
    elif not text:
        new = block + ("" if path.exists() else nl)  # an existing empty file gets no final newline: drop_block tells them apart
    else:
        # no trailing newline: no blank line, no final newline; a lone final CR gets CRLF, else drop_block eats it (#206)
        new = text + ("\r\n" if text.endswith("\r") else nl) + block + (nl if text.endswith(("\n", "\r")) else "")
    if new != text:
        def go():
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "w", newline="") as f:
                f.write(new)
        write(c, path, "modify" if path.exists() else "create", go)
    return True


def drop_block(c, path):
    """Remove the marker block and the separator newline put_block added; every other byte stays. A file is deleted only
    when it held nothing but a block that ends in a newline, which is how put_block writes a file it created."""
    if not path.exists():
        return False
    raw = read_raw(path)
    if not markers_ok(raw, shown(c, path)):
        return False
    m = re.search(r"(?:\r?\n)?" + re.escape(BEGIN) + ".*?" + re.escape(END) + r"(\r?\n)?", raw, re.S)
    if not m:
        return False
    rest = raw[:m.start()] + raw[m.end():]
    if rest == "" and m.start() == 0 and m.group(1):
        path.unlink()
    else:
        with open(path, "w", newline="") as f:
            f.write(rest)
    return True


GITIGNORE_TAG = "# specter"


def ensure_line(c, path, *lines):
    """Append each line under a `# specter` comment, in one write, unless the file already has it (then it is the user's).
    A file without a trailing newline (or empty) gets no final newline, so drop_line can restore the exact bytes."""
    text = read_raw(path) if path.exists() else ""
    new = [line for line in lines if line not in text.splitlines()]
    if not new:
        return
    nl = "\r\n" if "\r\n" in text else "\n"
    def go():
        path.parent.mkdir(parents=True, exist_ok=True)
        tail = nl if (not path.exists() or text.endswith(("\n", "\r"))) else ""
        with open(path, "w", newline="") as f:
            f.write(text + ("" if not text or text.endswith(("\n", "\r")) else nl) + nl.join(GITIGNORE_TAG + nl + x for x in new) + tail)
    write(c, path, "modify" if path.exists() else "create", go)


def drop_line(path, line):
    """Remove only the line (and its `# specter` comment) that ensure_line added, restoring the bytes around it."""
    if not path.exists():
        return False
    with open(path, newline="") as f:
        lines = f.read().splitlines(keepends=True)
    kept, i, ended = [], 0, True
    while i < len(lines):
        if lines[i].rstrip("\r\n") == GITIGNORE_TAG and i + 1 < len(lines) and lines[i + 1].rstrip("\r\n") == line:
            ended = lines[i + 1].endswith(("\n", "\r"))
            i += 2
            continue
        kept.append(lines[i])
        i += 1
    if len(kept) == len(lines):
        return False
    if not ended and kept and kept[-1].endswith(("\n", "\r")):
        kept[-1] = kept[-1].rstrip("\r\n")
    if kept or not ended:
        with open(path, "w", newline="") as f:
            f.write("".join(kept))
    else:
        path.unlink()
    return True


def git(target, *args):
    return subprocess.run(["git", "-C", str(target)] + list(args), capture_output=True, text=True)


def nested_repos(target):
    return sorted(p.parent.name for p in target.glob("*/.git"))


def ours(path):
    """True when specter wrote path (a missing file is not ours). Kit dir: VERSION plus the rules marker."""
    if path.is_dir():
        rules = path / "AGENT_RULES.md"
        return (path / "VERSION").exists() and rules.exists() and RULES_TAG in rules.read_text()
    if not path.is_file():
        return False
    text = path.read_text(errors="replace")
    if path.name == "SKILL.md":
        return ("name: spec-first" in text and ".specs/kit/" in text
                and re.search(r"^Kit source: `(?!\{\{)[^`]+`", text, re.M) is not None)
    return (RULES_TAG if path.suffix == ".mdc" else ROLE_TAG) in text


def writable(c, path):
    """True when path is absent or ours; otherwise say it is the user's and keep it."""
    if not path.exists() or ours(path):
        return True
    say(c, shown(c, path) + " exists and is yours: kept it", True)
    return False


def shown(c, path):
    try:
        return path.relative_to(c.root).as_posix()
    except (ValueError, TypeError):
        return str(path)


def install_skill(c, kit_home, dest_dir):
    dst = dest_dir / "spec-first" / "SKILL.md"
    if not writable(c, dst):
        return False
    text, readme = (kit_home / "kit/skill/spec-first/SKILL.md").read_text(), kit_home / "README.md"
    m = c.root is not None and readme.is_file() and re.search(r"git clone (\S+?)(?:\.git)?\s", readme.read_text())
    if m:  # a project install names the public repository, so every teammate's install writes the same bytes
        text = text.replace("{{KIT_HOME}}/GO.md", m.group(1) + "/blob/main/GO.md").replace("{{KIT_HOME}}", m.group(1))
    put_owned(c, dst, text.replace("{{KIT_HOME}}", str(kit_home)))
    return True


def install_hook(c, kit_home, kit_rules_note):
    hooks = Path(git(c.root, "rev-parse", "--path-format=absolute", "--git-path", "hooks").stdout.strip())
    hook = hooks / "pre-commit"
    if hook.exists() and HOOK_TAG not in hook.read_text():
        say(c, "pre-commit hook exists and isn't ours: add this line to it yourself:", True)
        say(c, '  f="$(git rev-parse --show-toplevel)/.specs/kit/scripts/spec_sync_check.py"; [ ! -f "$f" ] || python3 "$f" || exit 1', True)
        return
    if not Path(shown(c, hook)).is_absolute():  # a hooks dir outside the repo gets no MANIFEST row
        c.owned.append(hook)
    # flat rel: no .git entry under the backup; with no hook row (installs before 0.13), the old kit's copy is the recorded one
    keep(c, hook, (kit_home / "kit/hooks/pre-commit").read_bytes(), "project/git-hooks/pre-commit",
         (c.up["rec"] or {}).get(".specs/kit/hooks/pre-commit"))
    def go():
        hooks.mkdir(parents=True, exist_ok=True)
        shutil.copy(kit_home / "kit/hooks/pre-commit", hook)
        hook.chmod(0o755)
    write(c, hook, "replace" if hook.exists() else "create", go)
    say(c, "git pre-commit hook: spec-sync check (" + kit_rules_note + ")")


def hook_ours(target):
    hooks = git(target, "rev-parse", "--path-format=absolute", "--git-path", "hooks").stdout.strip()
    return bool(hooks) and (Path(hooks) / "pre-commit").is_file() and HOOK_TAG in (Path(hooks) / "pre-commit").read_text()


def sweep(c, specs):
    """Best effort, before the kit is read: clear what a stopped upgrade left; with no kit, the newest whole kit.bak-old-* comes
    back (never a partly deleted one)."""
    olds = sorted(specs.glob("kit.bak-old-*"), key=lambda p: p.stat().st_mtime)
    whole = [d for d in olds if ours(d)] if not (specs / "kit").exists() else []
    if whole:
        olds.remove(whole[-1])
        write(c, specs / "kit", "restore", lambda: os.rename(whole[-1], specs / "kit"))
    for d in [d for d in olds + [specs / "kit.bak-new"] if d.exists()]:
        write(c, d, "remove", lambda d=d: shutil.rmtree(d, ignore_errors=True))
        if d.exists() and not dry(c):
            say(c, "could not remove " + shown(c, d) + "/: remove it by hand", True)


def mode(c):
    """upgrade (kit installed), adopt (a spec system exists, no kit) or fresh. --fresh forces fresh unless upgrading."""
    specs = c.root / ".specs"
    return "upgrade" if ours(specs / "kit") else "fresh" if "--fresh" in c.args or not any((specs / d).exists() for d in ADOPT_DIRS) else "adopt"


ADOPT_DIRS = ("features", "domains", "system", "steering")


def install(c, kit_home):
    # shortcut: 162 lines, over hygiene's 80 (missed by the v110 audit); #203 splits it
    target, specs, kit = c.root, c.root / ".specs", c.root / ".specs/kit"
    sweep(c, specs)
    if kit.exists() and not ours(kit):
        print(".specs/kit/ exists and isn't specter's: move it, then re-run")
        return 2
    how = mode(c)
    seed = specs / "steering/project-profile.md"
    adopted = how == "adopt" or (how == "upgrade" and seed.exists() and "\nadopted:" in seed.read_text())
    src_kit = kit_home / "kit"
    print(("Dry run: nothing will be written. Planned changes for " if dry(c) else "Installing specter into ") + str(specs))
    if dry(c) or how == "adopt":
        print("  mode: " + how + {"adopt": " (existing spec system found: your .specs/ content is kept as is)",
                                  "upgrade": " (kit installed: it is replaced, your specs and settings kept)",
                                  "fresh": " (forced by --fresh)" if "--fresh" in c.args else " (no spec system yet)"}[how])
    old_version = (kit / "VERSION").read_text().strip() if how == "upgrade" else None
    c.up = {"old": old_version or how, "rec": recorded(kit_home, kit, old_version) if old_version else None, "dir": None, "saved": []}
    if how == "upgrade":
        for f in kit_files(kit):
            new = src_kit / f.relative_to(kit)
            keep(c, f, new.read_bytes() if new.is_file() else None)
        if c.up["rec"] is None:
            say(c, "could not verify what " + old_version + " shipped (no MANIFEST, no v" + old_version + " tag): "
                "backed up every file that differs from the new kit", True)
    sha = git(kit_home, "rev-parse", "--short=12", "HEAD").stdout.strip() if (kit_home / ".git").exists() else ""  # not a tarball's host repo
    version, new = (kit_home / "VERSION").read_text().strip() + ("+" + sha if sha else ""), specs / "kit.bak-new"
    old = next(d for d in (specs / ("kit.bak-old-%d-%d" % (os.getpid(), n)) for n in range(10000)) if not d.exists())  # a reused pid never clashes
    report = upgrade_report(kit, src_kit, specs, old_version, version) if how == "upgrade" else []
    stale = {r: (target / r).read_bytes() for r in RETIRED if how == "upgrade" and (target / r).is_file()}
    def build():  # the whole new kit beside the old one, then two renames: a failure leaves one whole kit
        new.mkdir(parents=True)
        for src in (src_kit / part for part in KIT_PARTS):
            shutil.copytree(src, new / src.name, ignore=shutil.ignore_patterns("install.py", "__pycache__")) if src.is_dir() else shutil.copy(src, new)
        (new / "VERSION").write_text(version + "\n")
        (new / "MANIFEST").write_text("".join(blob_id(f.read_bytes()) + " .specs/kit/" + f.relative_to(new).as_posix() + "\n" for f in kit_files(new)))
        if kit.exists():
            os.rename(kit, old)
        os.rename(new, kit)
    try:
        write(c, kit, "replace" if kit.exists() else "create", build)
    except OSError as err:  # before the swap, or in it: put the old kit back, whole
        shutil.rmtree(new, ignore_errors=True)
        if old.exists() and not kit.exists():
            os.rename(old, kit)
        print("install: could not build the new kit (%s): .specs/kit/ is as it was" % err)
        return 1
    shutil.rmtree(old, ignore_errors=True)
    if old.exists():
        say(c, "could not remove " + shown(c, old) + "/ (the old kit): the new one is in place; the next run removes it", True)
    for r, data in stale.items():
        if (c.up["rec"] or {}).get(r) == blob_id(data):
            write(c, target / r, "remove", lambda r=r: (target / r).unlink(missing_ok=True))  # a card is already gone with roles/
        else:
            say(c, "install: kept " + r + ": edited since install; the role is now " + RETIRED[r], True)
            if r.startswith(".specs/"): write(c, target / r, "restore", lambda r=r, d=data: (target / r).write_bytes(d))  # roles/ was replaced
    say(c, ".specs/kit/ " + version + ": rules, playbooks, templates, roles, scripts, docs")

    config_path = specs / "spec-kit.json"
    top = git(target, "rev-parse", "--show-toplevel").stdout.strip()
    is_repo = bool(top) and Path(top).resolve() == target
    repos = nested_repos(target)
    if not config_path.exists() and how != "upgrade":
        config = json.loads((src_kit / "spec-kit.json").read_text())
        if repos or not is_repo: config["spec_sync"] = "off"  # no hook to drive it
        config["code_globs"] = detect_code_globs(target) or config["code_globs"]
        config["kit_version"] = version
        put_file(c, config_path, json.dumps(config, indent=2) + "\n")
        say(c, ".specs/spec-kit.json (code paths: " + ", ".join(config["code_globs"][:4])
            + ("…" if len(config["code_globs"]) > 4 else "") + "; setup confirms them)")
    elif how == "adopt":
        say(c, ".specs/spec-kit.json exists: untouched (set tracker_pattern and merged_ref yourself, see README)")
    elif how == "upgrade" and not config_path.exists():
        say(c, ".specs/spec-kit.json is missing: not recreated on an upgrade (defaults apply); run setup (.specs/kit/playbooks/setup.md) to write it", True)
    if how == "upgrade":  # whole labels: two commits of one dev label are an upgrade too
        for line in (["upgrade " + old_version + " -> " + version + " (your settings kept)"] + report if old_version != version
                     else ["kit " + version + " is current: nothing to change"]):
            say(c, line, True)
    ensure_line(c, specs / ".gitignore", "report.html", "kit.bak-*/", "__pycache__/")  # one write: --dry-run lists the file once
    profile = specs / "steering" / "project-profile.md"
    if how == "upgrade" and not profile.exists():
        say(c, ".specs/steering/project-profile.md is missing: not recreated on an upgrade; run setup (.specs/kit/playbooks/setup.md) to write it", True)
    elif not profile.exists():
        text = (src_kit / "templates/steering/project-profile.md").read_text()
        if how == "adopt":
            text = text.replace("status: setup-incomplete", "status: active\nadopted: " + datetime.date.today().isoformat()
                                + ", existing spec system kept; setup interview not run", 1)
        put_file(c, profile, text)
        say(c, ".specs/steering/project-profile.md (status: " + ("active, adopted" if how == "adopt" else "setup-incomplete") + ")")
    rules = (src_kit / "AGENT_RULES.md").read_text()
    if put_block(c, target / "AGENTS.md", rules):
        say(c, "AGENTS.md: spec rules block (Codex, Cursor, Copilot, Gemini and others read this)")

    agents, source, on_machine = detect_agents(target, c.args)
    if agents:
        say(c, "agents (" + source + "): " + ", ".join(agents))
    else:
        say(c, "agents: none in the project files; AGENTS.md alone works with most agents")
        if on_machine:
            say(c, "  installed on this machine: " + ", ".join(on_machine) + ". To wire some: --agents=" + ",".join(on_machine))
    for name in agents:
        if install_skill(c, kit_home, target / AGENTS[name][3]):
            say(c, "skill spec-first -> " + AGENTS[name][3] + "/spec-first/")
    if "claude" in agents:
        if put_block(c, target / "CLAUDE.md", rules):
            say(c, "CLAUDE.md: spec rules block")
        wrote = []
        for agent in sorted((kit_home / "kit/adapters/claude/agents").glob("*.md")):
            if (HOME / ".claude/agents" / agent.name).exists():
                say(c, "user-level " + agent.stem + " agent found: the project copy takes precedence in this project", True)
            dst = target / ".claude/agents" / agent.name
            if writable(c, dst):
                put_owned(c, dst, agent.read_text())
                wrote.append(agent.stem)
        if wrote:
            say(c, ".claude/agents: " + " / ".join(wrote) + " (sub-agents for .specs/kit/roles/)")
    if "cursor" in agents and (target / ".cursor").is_dir():
        header = (kit_home / "kit/adapters/cursor/spec-first.mdc").read_text()
        if writable(c, target / ".cursor/rules/spec-first.mdc"):
            put_owned(c, target / ".cursor/rules/spec-first.mdc", header + rules)
            say(c, ".cursor/rules/spec-first.mdc")
    if put_block(c, target / ".github/copilot-instructions.md", rules, create=False):
        say(c, ".github/copilot-instructions.md: spec rules block")
    if put_block(c, target / "GEMINI.md", rules, create=False):
        say(c, "GEMINI.md: spec rules block")

    if repos:
        say(c, "multi-repo workspace (" + ", ".join(repos[:5]) + ("…" if len(repos) > 5 else "") + "): "
            "no git hook, since code commits happen in the child repos. Specs are kept in sync by the agent rules + review.")
    elif adopted and "--hook" not in c.args and not hook_ours(target):
        say(c, "no git hook: adopting never changes how commits behave. To enable the spec-sync check, re-run with --hook", True)
    elif is_repo:
        install_hook(c, kit_home, "mode from .specs/spec-kit.json")
    else:
        say(c, "not a git repo: no hook. Run `git init` here if you want the specs versioned.")

    if c.up["saved"]:
        say(c, ("would back up to " if dry(c) else "backed up to ") + shown(c, c.up["dir"]) + "/: " + ", ".join(c.up["saved"]), True)
    elif how == "upgrade":
        say(c, "backed up: none", True)
    if not dry(c):
        rows = sorted((shown(c, f), blob_id(f.read_bytes())) for f in kit_files(kit) + [p for p in c.owned if p.is_file()] if shown(c, f) not in RETIRED)
        put_file(c, kit / "MANIFEST", "".join(blob + " " + path + "\n" for path, blob in rows))
    if dry(c):
        print("\nDry run done (mode: " + how + "). Nothing was written.")
    elif how == "upgrade":
        print("\nDone.", "Walk the action lines above and any" if any(l.startswith("action needed") for l in report) else "Check any",
              ".specs/kit.bak-*/ backup.")
    elif "--from-go" in c.args and how == "adopt":
        print("\nDone. Setup interview skipped: your specs were kept. Next: read the README section on adding specter to a "
              "project that already has specs (tracker_pattern, merged_ref).")
    elif "--from-go" in c.args:
        print("\nDone. Continue with .specs/kit/playbooks/setup.md (GO.md step 5).")
    elif how == "adopt":
        print("\nDone. Your specs were kept. Next: read the README section on adding specter to a project that already has specs (tracker_pattern, merged_ref).")
    else:
        print("\nDone. Next: open your agent in " + str(target) + " and say:\n"
              "  \"Set up the spec system: follow .specs/kit/playbooks/setup.md\"")
    return 0


def untouched_seed(target):
    """Config and profile exactly as the installer wrote them (never edited): safe to remove with the kit."""
    specs, gone = target / ".specs", []
    profile, config = specs / "steering/project-profile.md", specs / "spec-kit.json"
    tmpl = (Path(__file__).resolve().parent.parent / "templates/steering/project-profile.md")
    if not (profile.exists() and tmpl.exists()):
        return []
    seed = re.escape(tmpl.read_text()).replace(re.escape("status: setup-incomplete"),
                                               r"status: (?:setup-incomplete|active\nadopted: [^\n]*)", 1)
    if not re.fullmatch(seed, read_raw(profile)):
        return []  # set up since: the config holds confirmed settings too
    gone.append(profile)
    if config.exists():
        try:
            have = json.loads(config.read_text())
            expect = json.loads((Path(__file__).resolve().parent.parent / "spec-kit.json").read_text())
        except (OSError, ValueError):
            return gone
        top = git(target, "rev-parse", "--show-toplevel").stdout.strip()
        if nested_repos(target) or not (top and Path(top).resolve() == target):
            expect["spec_sync"] = "off"
        expect["code_globs"] = detect_code_globs(target) or expect["code_globs"]
        # only kit_version may differ from what the installer wrote: any other edited key keeps the config
        if isinstance(have, dict) and have.get("kit_version") and have == dict(expect, kit_version=have["kit_version"]):
            gone.append(config)
    return gone


def uninstall(c):
    target, specs = c.root, c.root / ".specs"
    kit = specs / "kit"
    sweep(c, specs)  # a stopped upgrade's folders are the installer's, never the user's backup
    rec = manifest(kit) if ours(kit) else None  # None: edits cannot be told apart, so what specter wrote moves aside
    kit_hook = kit / "hooks/pre-commit"
    hook_blob = blob_id(kit_hook.read_bytes()) if rec is not None and kit_hook.is_file() else None  # read before the kit goes
    removed, kept, moved, held = [], [], [], {}  # held: {why it was kept: [paths]}

    def drop(path, flat=None, fallback=None):
        """Remove a file specter wrote when its bytes are its MANIFEST blob (fallback when it has no row), else keep it and
        say why. With no MANIFEST, move it to .specter-uninstalled/<flat or its path>."""
        key = shown(c, path)
        if rec is None:
            dst = target / ".specter-uninstalled" / (flat or key)
            if dst.exists():  # an earlier uninstall moved one there: keep both
                held.setdefault("already in .specter-uninstalled/", []).append(key)
                return
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(path), str(dst))
            moved.append(key + " -> " + shown(c, dst))
            return
        want = rec.get(key, fallback)
        if want != blob_id(path.read_bytes()):
            held.setdefault("edited" if want else "no MANIFEST row", []).append(key)
            return
        try:
            path.unlink()
            removed.append(key)
        except OSError:
            held.setdefault("could not remove", []).append(key)

    if kit.exists():
        if ours(kit):
            seeds, n = untouched_seed(target), len(removed)
            for d in list(kit.rglob("__pycache__")):  # generated, never user text
                shutil.rmtree(d, ignore_errors=True)
            for f in kit_files(kit):
                drop(f)
            for f in [kit / "VERSION", kit / "MANIFEST"] + sorted((d for d in kit.rglob("*") if d.is_dir()), reverse=True) + [kit]:
                with suppress(OSError):
                    f.rmdir() if f.is_dir() else f.unlink()  # a folder goes only when empty
            removed[n:] = ["%d files under .specs/kit/ (the folder stays: see Kept)" % (len(removed) - n) if kit.exists() else ".specs/kit/"]
            for f in seeds:
                f.unlink()
                removed.append(shown(c, f))
        else:
            kept.append(".specs/kit/ (not specter's)")
    if sum(drop_line(specs / ".gitignore", line) for line in ("report.html", "kit.bak-*/", "__pycache__/")):
        removed.append(".specs/.gitignore line")
    for f in ("AGENTS.md", "CLAUDE.md", ".github/copilot-instructions.md", "GEMINI.md"):
        if drop_block(c, target / f):
            removed.append(f + " block")
    rule = target / ".cursor/rules/spec-first.mdc"
    if rule.exists():
        if ours(rule):
            drop(rule)
        else:
            kept.append(shown(c, rule))
    for skill_dir in dict.fromkeys(a[3] for a in AGENTS.values()):  # codex and antigravity share .agents/skills
        skill = target / skill_dir / "spec-first" / "SKILL.md"
        if skill.exists():
            if ours(skill):
                drop(skill)
                if not skill.exists() and not any(skill.parent.iterdir()):
                    skill.parent.rmdir()
            else:
                kept.append(shown(c, skill))
    for agent in (target / ".claude/agents").glob("*.md"):
        if ours(agent):
            drop(agent)
        else:
            kept.append(shown(c, agent))
    hooks = git(target, "rev-parse", "--path-format=absolute", "--git-path", "hooks").stdout.strip()
    hook = Path(hooks) / "pre-commit" if hooks else None
    if hook and hook.exists() and HOOK_TAG in hook.read_text():
        drop(hook, "git-hooks/pre-commit", hook_blob)  # flat: a .git entry under the backup dir reads as a nested repo
    for d in (".claude/agents", ".claude/skills", ".claude", ".specs/steering"):
        with suppress(OSError):
            (target / d).rmdir()  # only when empty
    kept += [shown(c, d) + " (your backup)" for d in sorted(specs.glob("kit.bak-*")) if not d.name.startswith(("kit.bak-new", "kit.bak-old-"))]
    print("Removed: " + (", ".join(removed) or "nothing"))
    if moved:
        print("Moved (no .specs/kit/MANIFEST to tell your edits apart): " + ", ".join(moved))
    for why, keys in held.items():
        print("Kept (" + why + "): " + ", ".join(keys))
    if kept:
        print("Kept (not specter's): " + ", ".join(kept))
    print("Your specs in .specs/ are kept.")
    return 1 if "could not remove" in held else 0


def main(argv):
    kit_home, args = Path(argv[0]), argv[1:]
    if "--user" in args:
        agents, _, on_machine = detect_agents(Path.cwd(), args)
        agents = agents or on_machine
        for name in agents:
            install_skill(Ctx(None, args), kit_home, HOME / AGENTS[name][4])
            print("  skill spec-first -> ~/" + AGENTS[name][4] + "/spec-first/")
        print("In any project, ask your agent to \"install spec-first here\"." if agents else "No agents detected; use --agents=codex,claude")
        return 0
    targets = [a for a in args if not a.startswith("--")]
    if len(targets) != 1:
        print((kit_home / "install.sh").read_text().split("set -eu")[0])
        return 2
    target = Path(targets[0]).expanduser().resolve()
    if not target.is_dir():
        print("No such directory: " + str(target))
        return 2
    if target == kit_home:
        print("Target is the kit itself. Point it at your project.")
        return 2
    if "--detect" in args:
        agents, source, on_machine = detect_agents(target, args)
        print("agents: " + (",".join(agents) or "none") + "\nsource: " + source
              + ("\non this machine: " + ",".join(on_machine) if on_machine else ""))
        return 0
    if "--uninstall" in args:
        if "--dry-run" in args:
            print("--dry-run works with install only; uninstall was not run.")
            return 2
        return uninstall(Ctx(target, args))
    return install(Ctx(target, args), kit_home)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
