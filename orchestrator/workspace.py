"""Shared by every station: the task's worktrees and the containment around them (what a worker may not change),
the trusted git and kit calls, the local remote check, and the gates' child env. Mixed into TaskRun."""
import sys
sys.dont_write_bytecode = True
import errno
import fcntl
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
from fnmatch import fnmatchcase
from pathlib import Path

import escalation
import gatebox
from halt import Halt
from stream import _open_regular, read_result
import core
from core import GATES_ENV_EXTRA, STATE, _git, _prune_state, child_env

# shortcut: a task whose job is editing the feature's own spec always escalates in slice 1, upgrade when slice 2 lets the planner own spec edits
# The scripts a Gates row runs are guarded: these usual homes (scripts/, mvnw, .mvn/), plus each row's own entry script at base
# (Workspace.guarded). Host mode runs them on the host, and in container mode an edit could still fake a green gate.
# [REQ-V450-01] Held: the gate-runner and toolchain homes. In container runtime a task may change one it names, and its PR then
# waits for the maintainer (Workspace.held); every other guarded path is hard, and so is every path in host runtime.
HELD = ["scripts/*", "mvnw", "mvnw.cmd", ".mvn/*", "*/mvnw", "*/mvnw.cmd", "*/.mvn/*", ".sdkmanrc", "*/.sdkmanrc", ".nvmrc", "*/.nvmrc"]
# CI workflows and actions: a pushed task branch runs them on GitHub with the repository's secrets. The box refuses its Write and
# Edit tools there (BOX_REFUSES), but a builder with a shell can still create one, so the trust check must see it.
# shortcut: an existing push-triggered workflow still runs the branch's build files; check Actions at onboarding before a repo has them on.
GUARD_EXTRA = ["orchestrator/*", "tests/live/factory/line.py", ".specs/features/*/requirements.md", ".specs/features/*/tasks.md",
               ".github/workflows/*", ".github/actions/*", *HELD]  # on top of tiers.py's GUARDED: the orchestrator, REQ/Status edits and ticks are not a worker's to make (build.py's tick_ok passes only the orchestrator's own tick, v200)
# CI workflows: refused on every account seen (#830). What one account's managed settings refuse besides (#894: `*.sh`) is the
# config's `box_refuses`, since another account builds those paths.
BOX_REFUSES = (".github/workflows", ".github/workflows/*")  # the box's agent asks a grant for these writes, which a headless run never gets
REMOTE_MARK = "specter-run local remote"  # in the bare remote's description file: only a repo with it is ours to push into
REPORT_MAX = 1_000_000
def box_refused(paths, rooted=False, extra=()):
    """The BOX_REFUSES and extra (the config's box_refuses) globs that paths hit: repo-relative Touches tokens, or with rooted the
    absolute paths of the box's denials."""
    rel = [p[2:] if p.startswith("./") else p for p in paths if isinstance(p, str)]  # `./.github/...` is the same Touches path
    return sorted({g for p in rel for g in (*BOX_REFUSES, *extra) if fnmatchcase(p, ("*/" if rooted else "") + g)})


def named(tasks_md, design_md, n, words=True):
    """[REQ-V450-02] The paths task n names: each backticked span of its design Touches and of its own tasks.md line, whole and
    (with words) word by word, so `bash -n scripts/load.sh` names scripts/load.sh (#882). Exact tokens: a glob names nothing."""
    line = next((item for m, _, item in core.task_items(tasks_md) if m == n), "")
    spans = re.findall(r"`([^`]+)`", (core.touches(design_md, n) or "") + " " + line)
    return list(dict.fromkeys(w for s in spans for w in ([s, *s.split()] if words else [s])))


def ident(name, email):
    return ("-c", f"user.name={name}", "-c", f"user.email={email}", "-c", "commit.gpgsign=false")


OFFLINE_IDENT = ident("specter-run", "specter-run@localhost")


def bot_ident(plat):
    """The bot's commit identity, so GitHub attributes a commit to it; None offline or without platform.bot_user_id."""
    if not plat or not plat.bot_user_id:
        return None
    bot = f"{plat.bot}[bot]"
    return ident(bot, f"{plat.bot_user_id}+{bot}@users.noreply.github.com")
# Run in an isolated child: the base's tiers.py says which of the changed files (JSON on stdin) are guarded.
TIERS_CHILD = """
import json, sys
sys.path.insert(0, sys.argv[1])
import tiers
d = json.load(sys.stdin)
globs = tiers.guarded_globs(d["profile"], d["rel"]) + d["extra"]
print(json.dumps(globs if d["files"] is None else sorted(f for f in d["files"] if tiers.hit(f, globs))))
"""


# shortcut: reads the whole base worktree on every verify (several per round), fine for repo-sized trees; a read-only
# mount of the base in the container runtime replaces it
def _manifest(root):
    """sha256 over every directory, file (mode and bytes) and symlink under root, `.git` file included: git's own view
    (status, even --ignored) hides skip-worktree and assume-unchanged files. Only regular files are read (a FIFO would hang)."""
    h = hashlib.sha256()
    try:
        for dirpath, dirs, files in os.walk(root):
            dirs.sort()
            for name in sorted(dirs + files):
                p = os.path.join(dirpath, name)
                st = os.lstat(p)
                body = os.readlink(p).encode() if stat.S_ISLNK(st.st_mode) else open(p, "rb").read() if stat.S_ISREG(st.st_mode) else b""
                h.update(os.path.relpath(p, root).encode() + b"\0" + str(st.st_mode).encode() + b"\0" + body + b"\0")
    except OSError as e:
        raise Halt(1, f"cannot read the base worktree: {e}", kind="infra")
    return h.hexdigest()


def report_from_result(report, logs):
    """A runner that exited 0 and answered but wrote no report file (#458): write its final result text as the report.
    False (nothing written) when the result is empty or over REPORT_MAX, or the path holds anything but nothing or an empty
    regular file (a planted symlink is never followed). The caller journals it."""
    text = read_result(logs).encode()
    if not text.strip() or len(text) > REPORT_MAX:
        return False
    try:
        try:
            fd = os.open(report, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
        except FileExistsError:  # an empty regular file counts as no report too
            with _open_regular(report) as f:
                if os.fstat(f.fileno()).st_size:
                    return False
            fd = os.open(report, os.O_WRONLY | os.O_NOFOLLOW | os.O_TRUNC)
        with os.fdopen(fd, "wb") as f:
            f.write(text)
    except OSError:
        return False
    return True


def read_report(path):
    """The agent's report: a regular file (never a symlink the box planted), at most REPORT_MAX bytes."""
    try:
        f = _open_regular(path)
    except OSError as e:
        raise Halt(1, "report is not a regular file" + (f" ({e.strerror})" if e.strerror else "") + f": {Path(path).name}", kind="tripwire")
    with f:
        size = os.fstat(f.fileno()).st_size
        if size > REPORT_MAX:
            raise Halt(1, f"report too large ({size} bytes, cap {REPORT_MAX}): {Path(path).name}", kind="tripwire")
        return f.read().decode()


def tail_text(path, cap):
    """The last cap bytes of a regular file as text, undecodable bytes replaced, at most cap bytes once encoded again."""
    try:
        f = _open_regular(path)
    except OSError as e:
        raise Halt(1, "gate output is not a regular file" + (f" ({e.strerror})" if e.strerror else "") + f": {Path(path).name}", kind="tripwire")
    with f:
        f.seek(max(0, os.fstat(f.fileno()).st_size - cap))
        return f.read().decode(errors="replace").encode()[-cap:].decode(errors="ignore")  # each replaced byte grows to 3


def _cleanup(sandbox, work):
    """Kit rule (parallel.md, Landing 5): remove the task's worktrees and the work dir."""
    for wt in (work / "review", work / "task", work / "base"):
        if wt.exists():
            _git(sandbox, "worktree", "remove", "--force", str(wt))
    shutil.rmtree(work, ignore_errors=True)
    _git(sandbox, "worktree", "prune")
    _prune_state()


def repo_key(repo):
    """The first 16 hex of the sha256 of repo's resolved git common dir, which every worktree of one clone shares (its path when
    git cannot say)."""
    r = _git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")
    where = r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else repo
    return hashlib.sha256(str(Path(where).resolve()).encode()).hexdigest()[:16]


def lock(name, what, wait=False):
    """(fd, None) once STATE/locks/<name> is held exclusively, until the fd closes or the process ends (the OS frees it, even
    after kill -9); (None, why) when another process holds it or it cannot be taken: the caller refuses, never runs unlocked.
    wait: block until the holder lets go (v090 task 15: the gate lock and the plan comment's), so only a fault is a refusal."""
    path = STATE / "locks" / name
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    except OSError as e:
        return None, f"cannot lock {what} ({path}): {e.strerror or e}"
    try:
        fcntl.flock(fd, fcntl.LOCK_EX if wait else fcntl.LOCK_EX | fcntl.LOCK_NB)
        os.ftruncate(fd, 0)
        os.write(fd, b"%d\n" % os.getpid())  # the holder, for control.py's stop
        return fd, None
    except OSError as e:
        os.close(fd)
        held = e.errno in (errno.EWOULDBLOCK, errno.EAGAIN)
        return None, f"another run holds {what} ({path})" if held else f"cannot lock {what} ({path}): {e.strerror or e}"


class Workspace:
    """Worktrees, invariants and trusted calls; every station reaches them through the carrier."""

    def git(self, *args, errors="replace"):
        r = _git(self.task_wt, *args, adm=self.adm["task"], errors=errors)
        if r.returncode:
            raise Halt(1, f"git {args[0]} failed in the task worktree: {r.stderr.strip()}", kind="infra")
        return r.stdout

    def gitstate(self):
        """Hash of what the shared repository runs or trusts besides refs: config, hooks, info/, per-worktree config."""
        r = _git(self.sandbox, "rev-parse", "--path-format=absolute", "--git-common-dir")
        if r.returncode or not r.stdout.strip():
            raise Halt(1, f"cannot locate the git common dir: {r.stderr.strip()}", kind="infra")
        common, h = Path(r.stdout.strip()), hashlib.sha256()
        files = [common / "config", *sorted((common / "hooks").rglob("*")), *sorted((common / "info").rglob("*")),
                 *sorted((common / "worktrees").glob("*/config*")),
                 *sorted((common / "worktrees").glob("*/commondir")), *sorted((common / "worktrees").glob("*/gitdir")),
                 *sorted((common / "worktrees").glob("*/info/*"))]
        for f in files:
            if f.is_file():
                h.update(str(f.relative_to(common)).encode() + b"\0" + f.read_bytes() + b"\0")
        return h.hexdigest()

    def snapshot(self):
        """What must not change under the worker, read git state first: a changed config could make the next git call run code."""
        state = self.gitstate()
        run = lambda repo, *a, adm=None: _git(repo, *a, adm=adm).stdout
        task, base = self.adm["task"], self.adm["base"]
        return {"gitdir": state, "head": run(self.task_wt, "rev-parse", "HEAD", adm=task).strip(),
                "base_head": run(self.base_wt, "rev-parse", "HEAD", adm=base).strip(), "refs": run(self.sandbox, "for-each-ref"),
                "sandbox": run(self.sandbox, "status", "--porcelain", "--ignored"), "base": _manifest(self.base_wt),
                "taskgit": self.taskgit(),
                "work": sorted(p.name for p in self.work.iterdir()), "task": run(self.task_wt, "status", "--porcelain", "--ignored", adm=task)}

    def taskgit(self):
        """The task worktree's `.git` file, never through a symlink the agent planted, and capped."""
        try:
            return read_report(self.task_wt / ".git")
        except Halt as e:
            return e.reason  # differs from the setup value, so verify halts on it

    def verify(self, who):
        """Compare with the invariants recorded at setup (never with the previous snapshot: a tampered state must not become the new normal).
        shortcut: host-mode containment detects a buggy or over-eager agent, not a deliberate same-uid adversary. Deferred to
        the container runtime: setsid escape, network and git push with keychain credentials, writes anywhere outside the
        sandbox and the run dir, tampering with the journal and reports, object-store tampering, same-uid process
        interference; the gates child honours the user's global and system git config."""
        if self.gitstate() != self.inv["gitdir"]:  # first, before any other git call could run what the worker planted
            raise Halt(1, f"worker changed something outside its worktree ({who}: gitdir)", kind="tripwire")
        now = self.snapshot()
        if now["head"] != self.head:
            raise Halt(1, f"worker committed or moved HEAD ({who})", kind="tripwire")
        if now["base_head"] != self.base:  # a commit on the base's detached HEAD makes no ref and leaves status clean
            raise Halt(1, f"worker changed something outside its worktree ({who}: base HEAD)", kind="tripwire")
        bad = [k for k in ("gitdir", "refs", "sandbox", "base", "taskgit", "work") if now[k] != self.inv[k]]
        if bad:
            raise Halt(1, f"worker changed something outside its worktree ({who}: {', '.join(bad)})", kind="tripwire")
        return now

    def at_base(self, path):
        r = _git(self.sandbox, "show", f"{self.base}:{path}")
        if r.returncode:
            raise Halt(1, f"{path} missing at base {self.base[:9]}", kind="decision", cause=escalation.ENVIRONMENT)
        return r.stdout

    def nested_repos(self):
        """`.git` entries (dir or file, any case) below the task worktree root, found without following symlinks: `git add -A` would
        store such a repo as a gitlink, and the next git status recurses into it and runs its own config (a clean filter) on the host."""
        def unreadable(e):  # a directory the walk cannot list could hide one
            raise Halt(1, f"task worktree has an unreadable directory: {os.path.relpath(e.filename, self.task_wt)}", kind="tripwire")
        found = []
        for dirpath, dirs, files in os.walk(self.task_wt, onerror=unreadable):
            if dirpath != str(self.task_wt):
                found += [os.path.relpath(os.path.join(dirpath, n), self.task_wt) for n in dirs + files if n.lower() == ".git"]
        return sorted(found)

    def commit(self, message, ident):
        nested = self.nested_repos()  # before any git call that could recurse into one
        if nested:
            raise Halt(1, "nested repository planted in the task worktree: " + ", ".join(nested[:5]), kind="tripwire")
        self.verify("before commit")
        self.git("add", "-A")
        self.git(*ident, "commit", "-q", "--allow-empty", "-m", message)
        self.head = self.git("rev-parse", "HEAD").strip()
        self.git("clean", "-ffdxq")  # what the commit left out (ignored or nested-repo plants) must not reach a gate or a later step
        self.journal.write("commit", round=self.round, message=message, head=self.head)

    def changed(self, since):
        return [f for f in self.git("diff", "--no-renames", "--no-ext-diff", "--no-textconv", "--ignore-submodules=none", "--name-only", "-z",
                                    f"{since}..{self.head}").split("\0") if f]

    def guarded(self, files, entry=True, held=True, also=()):
        """The subset of files (repo-relative) that the base's tiers.py plus GUARD_EXTRA guard (and, with entry, each Gates row's entry
        script), via an isolated child; Halt when it cannot run. check_gates passes entry=False: host mode trusts explicit guards only.
        files None: every guarded glob instead (the writer prompts list them, #754). held False: HELD's globs left out (the hard paths).
        also: more globs, matched under the base's own fold."""
        scripts = self.base_wt / ".specs/kit/scripts"
        if not (scripts / "tiers.py").is_file():
            raise Halt(1, ".specs/kit/scripts/tiers.py missing at base", kind="decision", cause=escalation.ENVIRONMENT)
        extra, link = (GUARD_EXTRA if held else [g for g in GUARD_EXTRA if g not in HELD]) + list(also), self.base_wt / ".specs/kit"
        if link.is_symlink():  # a self-hosted kit (specter: `.specs/kit -> ../kit`): its target is the trusted kit too
            target = os.path.relpath(os.path.realpath(link), os.path.realpath(self.base_wt)).replace(os.sep, "/")
            if target in (".", "..") or target.startswith("../"):
                raise Halt(1, f".specs/kit links outside the base ({target})", kind="decision", cause=escalation.ENVIRONMENT)
            extra = extra + [target + "/*"]
        try:  # each Gates row's entry script (tests/gates.sh on specter), only the base's table: a task may not edit its own judge
            # Entry scripts only, not the tests they run (tests/sections/*): guarding every test would make normal work a by-hand
            # task, and the Inspector reads a test edit; the script that decides what runs and what passes is what must not move.
            # Covered: a segment whose first word is sh|bash|python3 then the script, or ./<script>; `sh -e x`, `env X=1 sh x` and
            # `timeout N sh x` are not parsed. Not for host mode's refusal (entry=False there): the host runs what the script
            # sources too, so it must be guarded on purpose (tiers.py GUARDED or GUARD_EXTRA, e.g. a whole folder).
            rules = (self.base_wt / ".specs/steering/spec-rules.md").read_text(encoding="utf-8") if entry else ""
            extra = extra + gatebox.entry_scripts(gatebox.rows(rules))
        except (OSError, ValueError):  # no rules file, or a table check_gates refuses before any dispatch
            pass
        rel = ".specs/steering/autonomy.md"
        profile = _git(self.sandbox, "show", f"{self.base}:{rel}")
        env = {**child_env(git=True), "PYTHONDONTWRITEBYTECODE": "1"}
        stdin = json.dumps({"files": files, "rel": rel, "extra": extra, "profile": profile.stdout if profile.returncode == 0 else ""})
        try:  # the base's own program (the same globs the tier label uses) in an isolated child: it can exit or crash freely
            r = subprocess.run([sys.executable, "-I", "-B", "-c", TIERS_CHILD, str(scripts)], input=stdin, capture_output=True, text=True,
                               cwd=scripts, env=env, timeout=60)
            hits = json.loads(r.stdout) if r.returncode == 0 else None
            if hits is not None and not (isinstance(hits, list) and all(isinstance(h, str) for h in hits)):
                hits = None
        except (OSError, ValueError, subprocess.TimeoutExpired) as e:
            r, hits = None, None
            self.journal.write("trust_check_error", error=str(e))
        if hits is None:
            raise Halt(1, "trust check failed to run: " + (r.stderr.strip().splitlines() or ["no output"])[-1] if r else "trust check failed to run", kind="infra")
        return hits

    def held(self, files, runtime):
        """[REQ-V450-01] The files only HELD guards, sorted: the base's tiers.py run with and without HELD, so a path an entry
        script, a Knowledge link or a tiers.py glob also guards stays hard, and so does one whose name a word of a Gates row ends
        in. [] in host runtime, where the gates run on the host, and when the base's Gates table cannot be read."""
        if runtime != "container":  # guard: ORCH_SELFTEST_ONLY=o7
            return []
        try:  # a held path whose name a base row word ends in, any form (`timeout 9 sh x`, `cd -P api && ./mvnw`), is hard
            names = gatebox.row_names(gatebox.rows((self.base_wt / ".specs/steering/spec-rules.md").read_text(encoding="utf-8")))
        except (OSError, ValueError):
            return []  # no table to read: hold nothing
        hits, row = Workspace.guarded(self, files), []  # called on the class: the plan and the card guard pass a namespace
        row += [g for n in names for g in (n, "*/" + n, n + "/*", "*/" + n + "/*")]  # a file, or a folder a row runs  # guard: ORCH_SELFTEST_ONLY=o7
        hard = set(Workspace.guarded(self, hits, held=False, also=row)) if hits else set()  # tiers.hit folds as the tier label does
        return [f for f in hits if f not in hard]

    def kit(self, script, *args):
        """A kit script from the base worktree (never the task's copy) as an isolated child; None when the base lacks it."""
        path = self.base_wt / ".specs/kit/scripts" / script
        if not path.is_file():
            return None
        env = {**child_env(git=True), "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            r = subprocess.run([sys.executable, "-I", "-B", str(path), *args], cwd=self.base_wt, capture_output=True, text=True, env=env, timeout=120)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise Halt(1, f"{script} failed to run: {e}", kind="infra")
        self.verify(script)
        self.journal.write("kit", script=script, rc=r.returncode)
        return r

    def check_remote(self):
        """<sandbox>.git must be absent or the bare repo this orchestrator made (marker in `description`), and never a remote of the sandbox."""
        remote = self.sandbox.with_name(self.sandbox.name + ".git")
        for line in _git(self.sandbox, "config", "--get-regexp", r"^remote\..*\.(push)?url$").stdout.splitlines():  # a pushurl wins for pushes
            key, _, url = line.partition(" ")
            if (self.sandbox / url.removeprefix("file://")).resolve() == remote.resolve():
                raise Halt(1, f"{remote} is the sandbox's {key}: refusing to push into it", kind="decision", cause=escalation.ENVIRONMENT)
        rewrites = _git(self.sandbox, "config", "--get-regexp", r"^url\..*\.(push)?insteadof$").stdout.split()
        if rewrites:  # a rewrite can send the push to another repo; shortcut: any rewrite halts, upgrade to a prefix match if operators need them
            raise Halt(1, f"sandbox config rewrites URLs ({rewrites[0]}): refusing to push, remove it or use another sandbox",
                       kind="decision", cause=escalation.ENVIRONMENT)
        desc = remote / "description"
        if remote.exists() and not (desc.is_file() and desc.read_text().strip() == REMOTE_MARK):
            raise Halt(1, f"{remote} exists and was not made by specter: move it or use another sandbox path", kind="decision", cause=escalation.ENVIRONMENT)
        return remote

    def gates_env(self):
        return {**child_env(*GATES_ENV_EXTRA), "PYTHONDONTWRITEBYTECODE": "1"}  # git config stays: builds may need insteadOf or credential helpers
