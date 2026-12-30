#!/usr/bin/env python3
"""docs_check.py: docs/factory-config.md against the orchestrator's config code, and the links of every checked doc.

Usage: python3 tests/docs_check.py (G4). One stdlib process, Python 3.8+. One `docs: ...` line per finding; exit 1 on any.
  keys      every key a `warn_unknown` call or an `org.get("<key>")` call in orchestrator/*.py names has a row, and every
            row names one of them
  defaults  a top-level or organize.* row's Default is `json.dumps` of what config.load_config returns without the key
            (`-` for none, `= <key>` for another key's value)
  ranges    a Range `a..b` loads at a and b and is refused at a-1 and b+1; any other Range is text
  links     readme_check.broken_links over each `cite_docs` file of .specs/spec-kit.json that exists
  name      no file of the tree (git's list, or every file where there is no .git) but .claude/ names the deleted mirror
A self-check first runs keys, defaults and ranges on a planted bad table and fails if one of them finds nothing.
"""
import ast
import contextlib
import copy
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "orchestrator"), str(ROOT / "kit" / "scripts")]  # kit first: tests/ has its own readme_check.py
import config  # noqa: E402
import core  # noqa: E402
import readme_check  # noqa: E402
sys.path.insert(0, str(ROOT / "tests"))  # tests first for this one: kit/scripts/org_check.py is the installed stub
import org_check  # noqa: E402

DOC = "docs/factory-config.md"
HEAD = "| Key | Default | Range | What |"
MODELS = (("planner", "claude-opus-5-5"), ("builder", "claude-haiku-5-5"), ("inspector", "claude-sonnet-5-5"))
MINIMAL = {"runners": {role: {"cmd": ["true"], "model": m} for role, m in MODELS}}
FINAL = {"organize": {"final": {"proof": ["/bin/true"]}}}  # organize.final is off by default: its keys are read with it on
RANGE = re.compile(r"(-?\d+)\.\.(-?\d+)")
GONE = re.compile("dog" + "food", re.I)  # the retired scratch-copy name (#727), spelled apart so this file holds no hit


def prefix_of(node):
    """A warn_unknown prefix as written: "platform." stays, f"runners.{role}." reads `runners.<role>.`."""
    if isinstance(node, ast.Constant):
        return node.value
    return "".join(v.value if isinstance(v, ast.Constant) else "<%s>" % v.value.id for v in node.values)


def code_keys():
    keys, odd = set(), []
    for f in sorted((ROOT / "orchestrator").glob("*.py")):
        tree = ast.parse(f.read_text(encoding="utf-8"))
        consts = {t.id: n.value for n in tree.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
        for n in ast.walk(tree):
            fn = n.func if isinstance(n, ast.Call) else None
            name = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", None)
            try:
                if name == "warn_unknown":
                    known = consts[n.args[1].id] if isinstance(n.args[1], ast.Name) else n.args[1]
                    keys |= {prefix_of(n.args[2]) + k if len(n.args) > 2 else k for k in ast.literal_eval(known)}
                elif name == "get" and getattr(fn.value, "id", None) == "org":
                    keys.add("organize." + ast.literal_eval(n.args[0]))
            except (KeyError, ValueError, AttributeError, IndexError):  # a key list the walk cannot read is a finding, never a skip
                odd.append("orchestrator/%s:%d: cannot read the keys of this %s call" % (f.name, n.lineno, name))
    return keys, odd


def rows(text):
    try:
        found = org_check.table(text.splitlines(), HEAD) or []
    except org_check.Bad:
        return None
    return {c[0].strip("`"): c for _, c in found}


def load(cfg):
    """config.load_config's result for cfg, or None when it refuses it (exit 2)."""
    fd, path = tempfile.mkstemp(suffix=".json")
    with os.fdopen(fd, "w") as f:
        json.dump(cfg, f)
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            return config.load_config(path)
    except SystemExit:
        return None
    finally:
        os.unlink(path)


def with_key(key, value):
    cfg = copy.deepcopy({**MINIMAL, **(FINAL if key.startswith("organize.final.") else {})})
    *outer, last = key.split(".")
    node = cfg
    for k in outer:
        node = node.setdefault(k, {})
    node[last] = value
    return cfg


def check_keys(table, keys):
    out = ["%s: no row for config key %s" % (DOC, k) for k in sorted(keys - set(table))]
    return out + ["%s: row %s names no key the orchestrator reads" % (DOC, k) for k in sorted(set(table) - keys)]


def check_defaults(table):
    base, out = load(MINIMAL), []
    if base is None:
        return ["%s: config.load_config refuses the minimal config %s" % (DOC, json.dumps(MINIMAL))]
    for key, c in sorted(table.items()):
        if key == "runners" or ("." in key and not key.startswith("organize.")):
            continue  # shortcut: nested platform.* defaults are checked for presence only; upgrade when one gains a default.
        final = key.startswith("organize.final.")
        got, cell = (load({**MINIMAL, **FINAL})["final"] if final else base).get(key.split(".")[-1]), c[1]
        rest = {k: v for k, v in FINAL["organize"]["final"].items() if k != key.split(".")[-1]}
        needed = final and load({**MINIMAL, "organize": {"final": rest}}) is None
        want = "required" if needed else "-" if got is None else "`%s`" % json.dumps(got)
        if cell.startswith("= ") and base.get(cell[2:].strip("`")) == got:
            continue
        if cell != want:
            out.append("%s: %s: default %s in the doc, %s from orchestrator/config.py#load_config" % (DOC, key, cell, want))
    return out


def check_ranges(table):
    out = []
    for key, c in sorted(table.items()):
        m = RANGE.fullmatch(c[2].strip("`"))
        if not m:
            continue  # shortcut: enum ranges such as runtime are text, since container needs an env token; upgrade if one drifts.
        a, b = int(m.group(1)), int(m.group(2))
        for v, ok in ((a, True), (b, True), (a - 1, False), (b + 1, False)):
            if (load(with_key(key, v)) is not None) != ok:
                out.append("%s: %s: range %s, but load_config %s %d" % (DOC, key, c[2], "refuses" if ok else "accepts", v))
    return out


def check_links():
    docs = json.loads((ROOT / ".specs" / "spec-kit.json").read_text(encoding="utf-8")).get("cite_docs", [])
    out = []
    for doc in docs:
        p = ROOT / doc
        if p.is_file():
            out += ["%s: broken link %s" % (doc, t) for t in readme_check.broken_links(p.read_text(encoding="utf-8"), str(p.parent), p.name)]
    return out


def check_name(root=ROOT):
    """Each line of the tree that names the retired scratch copy; git's list keeps ignored files (.pyc, target/) out."""
    git = subprocess.run(["git", "-C", str(root), "ls-files", "--cached", "--others", "--exclude-standard"],
                         capture_output=True, text=True) if (root / ".git").exists() else None
    files = git.stdout.splitlines() if git and not git.returncode else [
        p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and ".git" not in p.relative_to(root).parts]
    out = []
    for f in sorted(f for f in files if not f.startswith(".claude/") and (root / f).is_file()):
        out += ["%s: its path names the deleted mirror" % f] if GONE.search(f) else []
        for n, line in enumerate((root / f).read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if GONE.search(line):
                out.append("%s:%d: names the deleted mirror" % (f, n))
    return out


def self_check(keys):
    planted = rows(HEAD + "\n|---|---|---|---|\n| `timeout_s` | `1` | `1..14400` | planted |\n")
    return ["self-check: %s found nothing in a planted bad table" % name
            for name, found in (("keys", check_keys(planted, keys)), ("defaults", check_defaults(planted)),
                                ("ranges", check_ranges(planted))) if not found]


def main():
    keys, out = code_keys()
    out += self_check(keys)
    path = ROOT / DOC
    table = rows(path.read_text(encoding="utf-8")) if path.is_file() else None
    if table is None:
        out.append("%s: no table headed %s" % (DOC, HEAD))
    else:
        out += check_keys(table, keys) + check_defaults(table) + check_ranges(table)
    out += check_links() + check_name()
    for line in out:
        print("docs: " + line)
    print("docs_check: " + ("%d finding(s)" % len(out) if out else "%d config keys match the code; checked docs' links resolve" % len(keys)))
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main())
