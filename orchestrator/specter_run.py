#!/usr/bin/env python3
"""specter_run: run a spec's tasks through planner, generator and reviewer agents. Exit: 0 done, 1 escalated, 2 bad input, 3 stopped."""
import sys
sys.dont_write_bytecode = True
import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

STATE = Path.home() / ".specter-run"  # config, journal/, STOP; outside any repo
MODEL = re.compile(r"claude-[a-z]+-[0-9]+-[0-9]+")
ENV_NAME = re.compile(r"[A-Z_][A-Z0-9_]*")
FEATURE = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
# shortcut: own task-line and Status parsing (spec_lint's is not importable from an installed repo without path
# guessing), so a change to the kit's grammar must be mirrored here; upgrade when the kit exposes a parser module
TASK = re.compile(r"^\s*- \[([ xX])\] (\d+)\b")
AFTER = re.compile(r"after:\s*(\d+(?:\s*,\s*\d+)*)\s*(?:—|$)")
STATUS = re.compile(r"^\s*>?\s*(?:\*\*Status:\*\*|\*\*Status\*\*:|Status:)\s*(.*)$", re.I | re.M)


def die(key, reason):
    print(f"config: {key}: {reason}", file=sys.stderr)
    sys.exit(2)


def _runner(runners, role):
    r = runners.get(role) if isinstance(runners, dict) else None
    if not isinstance(r, dict):
        die(f"runners.{role}", "missing")
    cmd = r.get("cmd")
    if not isinstance(cmd, list) or not cmd or not all(isinstance(a, str) for a in cmd):
        die(f"runners.{role}.cmd", "must be a non-empty list of strings")
    model = r.get("model")
    if not isinstance(model, str) or not MODEL.fullmatch(model):
        die(f"runners.{role}.model", "must be a full model id like claude-opus-5-5")
    if r.get("report", "file") != "file":
        die(f"runners.{role}.report", 'must be "file"')
    env_pass = r.get("env_pass", [])
    if not isinstance(env_pass, list) or not all(isinstance(n, str) and ENV_NAME.fullmatch(n) for n in env_pass):
        die(f"runners.{role}.env_pass", "must be a list of environment variable names like API_KEY")
    return {"cmd": cmd, "model": model, "report": "file", "env_pass": env_pass}


def load_config(path):
    try:
        raw = json.loads(Path(path).read_text())
    except OSError as e:
        die("file", f"cannot read {path}: {e.strerror}")
    except ValueError as e:
        die("file", f"bad JSON in {path}: {e}")
    if not isinstance(raw, dict):
        die("file", "top level must be an object")
    runners = {role: _runner(raw.get("runners"), role) for role in ("planner", "generator", "reviewer")}
    if runners["reviewer"]["model"] == runners["generator"]["model"]:
        die("runners.reviewer.model", "must differ from runners.generator.model")
    t = raw.get("timeout_s", 2700)
    if type(t) is not int or not 60 <= t <= 14400:
        die("timeout_s", "must be an integer from 60 to 14400")
    runtime = raw.get("runtime", "host")
    if runtime not in ("host", "container"):
        die("runtime", "must be host or container")
    allowed = raw.get("container_allowed")
    if runtime == "container":
        if not allowed:
            die("runtime", 'container needs "container_allowed": "<YYYY-MM-DD> <who>"')
        die("runtime", "container runtime arrives in a later slice")
    md = raw.get("max_dispatches", 6)
    if type(md) is not int or not 1 <= md <= 6:
        die("max_dispatches", "must be an integer from 1 to 6")
    image = raw.get("gate_image", "python:3.12")
    if not isinstance(image, str) or not image:
        die("gate_image", "must be a non-empty string")
    return {"runtime": runtime, "container_allowed": allowed, "timeout_s": t,
            "max_dispatches": md, "runners": runners, "gate_image": image}


class Journal:
    def __init__(self, run_id, root=STATE):
        self.path = Path(root) / "journal" / f"{run_id}.jsonl"  # the dir appears on the first write, so bad input leaves nothing

    def write(self, event, **fields):
        rec = {**fields, "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "event": event}  # ts and event win
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a") as f:
            f.write(json.dumps(rec) + "\n")
            f.flush()
            os.fsync(f.fileno())


ENV_ALLOW = ("PATH", "HOME", "LANG", "TERM")


def _term_to_exit():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))  # so a polite kill unwinds through run_role's finally


def _killpg(pgid, sig):
    try:
        os.killpg(pgid, sig)
    except ProcessLookupError:
        pass


# shortcut: kill by pgid only; a descendant that calls setsid escapes, upgrade to a cgroup/container runtime in a later slice
def run_role(role, runner, prompt, cwd, report, timeout_s, journal, grace_s=10):
    """Run one agent: allowlisted env, prompt on stdin, own process group, SIGTERM then SIGKILL after timeout_s."""
    tmp = tempfile.mkdtemp(prefix="specter-run-")
    env = {k: os.environ[k] for k in ENV_ALLOW + tuple(runner.get("env_pass", [])) if k in os.environ}
    env.update(PYTHONDONTWRITEBYTECODE="1", TMPDIR=tmp)
    report = Path(report)
    t0, timed_out, pgid = time.monotonic(), False, None
    try:
        try:
            with open(prompt) as pin, open(f"{report}.stdout", "w") as out, open(f"{report}.stderr", "w") as err:
                proc = subprocess.Popen(runner["cmd"], stdin=pin, stdout=out, stderr=err, cwd=cwd, env=env, start_new_session=True)
                pgid = proc.pid  # session leader: pgid == pid
                journal.write("dispatch", role=role, pid=proc.pid, pgid=pgid, timeout_s=timeout_s)
                try:
                    proc.wait(timeout=timeout_s)
                except subprocess.TimeoutExpired:
                    timed_out = True
                    _killpg(pgid, signal.SIGTERM)
                    try:
                        proc.wait(timeout=grace_s)
                    except subprocess.TimeoutExpired:
                        pass
        except OSError as e:
            if pgid is None:
                journal.write("dispatch_failed", role=role, reason=str(e))
            raise
        finally:
            if pgid:  # also on KeyboardInterrupt, SystemExit or a journal error: never leave the agent running
                _killpg(pgid, signal.SIGKILL)  # reaps stragglers that ignored SIGTERM or outlived the leader
                proc.wait()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    res = {"rc": proc.returncode, "seconds": round(time.monotonic() - t0, 2), "pid": proc.pid,
           "timed_out": timed_out, "report_exists": report.is_file()}
    journal.write("dispatched", role=role, **res)
    return res


def stop_requested(root=STATE):
    return (Path(root) / "STOP").exists()


# every git call: no repo hooks and no fsmonitor command (both run code from the repository's own config)
SAFE = ("-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false")


NOCONF = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}  # global and system config can define filters too


def _git(repo, *args, adm=None):
    """git in repo; with adm (a worktree's admin dir) the git dir is explicit, so a rewritten `.git` file is never followed."""
    where = [f"--git-dir={adm}", f"--work-tree={repo}"] if adm else []
    return subprocess.run(["git", *SAFE, *where, "-C", str(repo), *args], capture_output=True, text=True, env={**os.environ, **NOCONF})


def _show(repo, path):
    r = _git(repo, "show", f"HEAD:{path}")
    return r.stdout if r.returncode == 0 else None


def _prune_state():
    for d in (STATE / "work", STATE):  # only if empty: never touch a user's config or journal
        try:
            d.rmdir()
        except OSError:
            pass


def _lint(repo):
    """spec_lint from a detached worktree of HEAD (never the working tree), removed afterwards."""
    base = STATE / "work" / f"plan-{os.getpid()}" / "base"
    base.parent.mkdir(parents=True, exist_ok=True)
    try:
        r = _git(repo, "worktree", "add", "--detach", str(base), "HEAD")
        if r.returncode:
            return [f"spec_lint: cannot create base worktree: {r.stderr.strip()}"]
        script = base / ".specs/kit/scripts/spec_lint.py"
        if not script.is_file():
            return ["spec_lint: .specs/kit/scripts/spec_lint.py missing at HEAD"]
        r = subprocess.run([sys.executable, "-I", str(script), "--specs", ".specs"], cwd=base, capture_output=True, text=True)
        lines = [l.strip() for l in (r.stdout + r.stderr).splitlines() if l.strip()]
        fl = [l for l in lines if "FAIL" in l] or lines[-1:]  # a crash has no FAIL line: name its last line
        return [f"spec_lint exit {r.returncode}: " + " | ".join(fl)] if r.returncode else []
    finally:
        if base.exists():
            _git(repo, "worktree", "remove", "--force", str(base))
        shutil.rmtree(base.parent, ignore_errors=True)
        _prune_state()


def task_items(text):
    """(n, ticked, whole item) per task: the checkbox line plus the non-blank, non-heading lines indented deeper
    than it, joined by spaces (spec_lint.task_blocks' rule; tabs count as 4 spaces)."""
    lines, items = text.splitlines(), []
    for i, line in enumerate(lines):
        t = TASK.match(line)
        if not t:
            continue
        indent, block = len(line.expandtabs(4)) - len(line.lstrip()), [line.strip()]
        for nxt in lines[i + 1:]:
            if not nxt.strip() or re.match(r"#{1,6}(\s|$)", nxt.lstrip()) or len(nxt.expandtabs(4)) - len(nxt.lstrip()) <= indent:
                break
            block.append(nxt.strip())
        items.append((int(t.group(2)), t.group(1) != " ", " ".join(block)))
    return items


def preconditions(repo, feature):
    if not FEATURE.fullmatch(feature):
        return [f"feature: {feature!r} is not a kebab-case feature name"]
    base = f".specs/features/{feature}"
    tasks, req = _show(repo, f"{base}/tasks.md"), _show(repo, f"{base}/requirements.md")
    if tasks is None or req is None:
        return [f"feature: {base}/ (requirements.md, tasks.md) not found at HEAD"]
    fails = []
    m = STATUS.search(req.split("\n## ")[0])
    if not m or not m.group(1).replace("**", "").strip().lower().startswith("in progress"):
        fails.append(f"Status: must be In progress (found {m.group(1).strip() if m else 'none'!r})")
    for n, ticked, item in task_items(tasks):
        if not ticked and "DECISION" in item:
            fails.append(f"DECISION: task {n} is an unticked decision: {item}")
    return fails + _lint(repo)


def ready_tasks(tasks_md):
    """Open tasks whose `after:` tasks are ticked; one without `after:` also waits for every lower-numbered open task
    (next-task.md: the first unchecked task whose prerequisites are done). An unparseable `after:` is never ready."""
    items = task_items(tasks_md)
    done = {n for n, ticked, _ in items if ticked}
    ready = []
    for n, ticked, item in items:
        if ticked:
            continue
        a = AFTER.search(item)
        if a:
            blocked = not all(int(i) in done for i in re.findall(r"\d+", a.group(1)))
        elif "after:" in item:
            blocked = True
        else:
            blocked = any(m < n and not t for m, t, _ in items)
        if not blocked:
            ready.append(n)
    return ready


def touches(design_md, n):
    """The `- **Touches:**` bullet (and its indented continuation lines) of `### Task N` in design.md, or None."""
    sec = re.search(rf"^### Task {n}\b.*?(?=^#{{1,3}} |\Z)", design_md or "", re.M | re.S)
    m = sec and re.search(r"^[-*] \*\*Touches:\*\*[ \t]*(.*(?:\n[ \t]+\S.*)*)", sec.group(0), re.M)
    return " ".join(m.group(1).split()) if m else None


def plan(repo, feature):
    fails = preconditions(repo, feature)
    if fails:
        print("preconditions: FAIL")
        for f in fails:
            print(f"  - {f}")
        return 1
    base = f".specs/features/{feature}"
    ready = ready_tasks(_show(repo, f"{base}/tasks.md"))
    print("preconditions: ok")
    print("ready: " + (", ".join(map(str, ready)) or "none"))
    design = _show(repo, f"{base}/design.md")
    for n in ready:
        print(f"  task {n}: touches: {touches(design, n) or 'none declared (runs alone)'}")
    return 0


class Halt(Exception):
    """Ends a task early: code 1 escalates to a human (worktrees kept as evidence), code 3 is a stop (cleaned up)."""
    def __init__(self, code, reason):
        super().__init__(reason)
        self.code, self.reason = code, reason


GUARD_EXTRA = ["orchestrator/*"]  # on top of tiers.py's GUARDED: the orchestrator is part of the trust layer
IDENT = ("-c", "user.name=specter-run", "-c", "user.email=specter-run@localhost", "-c", "commit.gpgsign=false")
ROUNDS = (("generator", "generator"), ("generator", "generator"), ("planner", "planner-fix"))  # by fix round
# Run in an isolated child: the base's tiers.py says which of the changed files (JSON on stdin) are guarded.
TIERS_CHILD = """
import json, sys
sys.path.insert(0, sys.argv[1])
import tiers
d = json.load(sys.stdin)
globs = tiers.guarded_globs(d["profile"], d["rel"]) + d["extra"]
print(json.dumps(sorted(f for f in d["files"] if tiers.hit(f, globs))))
"""


def _manifest(root):
    """sha256 over every directory, file (mode and bytes) and symlink under root, `.git` file included: git's own view
    (status, even --ignored) hides skip-worktree and assume-unchanged files."""
    h = hashlib.sha256()
    try:
        for dirpath, dirs, files in os.walk(root):
            dirs.sort()
            for name in sorted(dirs + files):
                p = os.path.join(dirpath, name)
                st = os.lstat(p)
                body = os.readlink(p).encode() if os.path.islink(p) else b"" if os.path.isdir(p) else open(p, "rb").read()
                h.update(os.path.relpath(p, root).encode() + b"\0" + str(st.st_mode).encode() + b"\0" + body + b"\0")
    except OSError as e:
        raise Halt(1, f"cannot read the base worktree: {e}")
    return h.hexdigest()


class TaskRun:
    """One task's state and steps. to_green() leaves what the next step (tier, review, readiness, PR) continues from:
    base and head shas, base_wt and task_wt, round (fix rounds used), outputs (gate output files), journal."""

    def __init__(self, cfg, sandbox, feature, n, journal):
        self.cfg, self.sandbox, self.feature, self.n, self.journal = cfg, sandbox, feature, n, journal
        self.work = STATE / "work" / journal.path.stem
        self.base_wt, self.task_wt, self.reports = self.work / "base", self.work / "task", self.work / "reports"
        self.base = self.head = self.round0 = None
        self.passlist = f".specs/features/{feature}/done.md"  # the pass list as committed in round 0; the worker may not edit it
        self.round, self.dispatches, self.outputs = 0, 0, []
        self.templates = {p.stem: p.read_text() for p in (Path(__file__).parent / "prompts").glob("*.md")}  # read once
        self.inv, self.adm = None, {}

    def git(self, *args):
        r = _git(self.task_wt, *args, adm=self.adm["task"])
        if r.returncode:
            raise Halt(1, f"git {args[0]} failed in the task worktree: {r.stderr.strip()}")
        return r.stdout

    def gitstate(self):
        """Hash of what the shared repository runs or trusts besides refs: config, hooks, info/, per-worktree config."""
        r = _git(self.sandbox, "rev-parse", "--path-format=absolute", "--git-common-dir")
        if r.returncode or not r.stdout.strip():
            raise Halt(1, f"cannot locate the git common dir: {r.stderr.strip()}")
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
                "taskgit": (self.task_wt / ".git").read_text() if (self.task_wt / ".git").is_file() else None,
                "work": sorted(p.name for p in self.work.iterdir()), "task": run(self.task_wt, "status", "--porcelain", adm=task)}

    def verify(self, who):
        """Compare with the invariants recorded at setup (never with the previous snapshot: a tampered state must not become the new normal).
        shortcut: host-mode containment detects a buggy or over-eager agent, not a deliberate same-uid adversary. Deferred to
        the container runtime: setsid escape, network and git push with keychain credentials, writes elsewhere in $HOME,
        tampering with the journal and reports, object-store tampering, same-uid process interference."""
        if self.gitstate() != self.inv["gitdir"]:  # first, before any other git call could run what the worker planted
            raise Halt(1, f"worker changed something outside its worktree ({who}: gitdir)")
        now = self.snapshot()
        if now["head"] != self.head:
            raise Halt(1, f"worker committed or moved HEAD ({who})")
        if now["base_head"] != self.base:  # a commit on the base's detached HEAD makes no ref and leaves status clean
            raise Halt(1, f"worker changed something outside its worktree ({who}: base HEAD)")
        bad = [k for k in ("gitdir", "refs", "sandbox", "base", "taskgit", "work") if now[k] != self.inv[k]]
        if bad:
            raise Halt(1, f"worker changed something outside its worktree ({who}: {', '.join(bad)})")
        return now

    def at_base(self, path):
        r = _git(self.sandbox, "show", f"{self.base}:{path}")
        if r.returncode:
            raise Halt(1, f"{path} missing at base {self.base[:9]}")
        return r.stdout

    def setup(self):
        self.base = _git(self.sandbox, "rev-parse", "HEAD").stdout.strip()
        self.reports.mkdir(parents=True)
        for wt in (self.base_wt, self.task_wt):
            r = _git(self.sandbox, "worktree", "add", "--detach", str(wt), self.base)
            adm = _git(wt, "rev-parse", "--absolute-git-dir").stdout.strip() if not r.returncode else ""
            self.adm[wt.name] = adm
            head = _git(wt, "rev-parse", "HEAD", adm=adm).stdout.strip() if adm else None
            if head != self.base:
                raise Halt(1, f"cannot create a worktree at the base: {r.stderr.strip() or head}")
        self.head = self.base
        self.inv = {"gitdir": self.gitstate(), "refs": _git(self.sandbox, "for-each-ref").stdout,
                    "sandbox": _git(self.sandbox, "status", "--porcelain", "--ignored").stdout, "base": _manifest(self.base_wt),
                    "taskgit": (self.task_wt / ".git").read_text(), "work": ["base", "reports", "task"]}
        self.journal.write("task_start", feature=self.feature, n=self.n, base=self.base, work=str(self.work))

    def spec(self):
        base = f".specs/features/{self.feature}"
        return "\n".join(f"### {base}/{f}\n{self.at_base(f'{base}/{f}')}" for f in ("requirements.md", "design.md", "tasks.md"))

    def task_line(self):
        tasks = self.at_base(f".specs/features/{self.feature}/tasks.md")
        return next(item for n, _, item in task_items(tasks) if n == self.n)

    def dispatch(self, role, template, name, cwd, **fields):
        """One agent run with the checks around it; returns the report text. Escalates on every misbehaviour."""
        if stop_requested():
            raise Halt(3, "STOP file present")
        if self.dispatches >= self.cfg["max_dispatches"]:
            raise Halt(1, f"max_dispatches ({self.cfg['max_dispatches']}) reached")
        brief = self.at_base(f".specs/kit/roles/{role}.md")
        report, prompt = self.reports / f"{name}.md", self.reports / f"{name}.prompt.md"
        values = {**fields, "role": brief, "report": str(report), "task": self.task_line(), "spec": self.spec()}
        text = self.templates[template]
        prompt.write_text(re.sub(r"\{(\w+)\}", lambda m: values.get(m.group(1), m.group(0)), text))  # one pass: no re-expansion
        before = self.snapshot()
        self.dispatches += 1
        try:
            res = run_role(role, self.cfg["runners"][role], prompt, cwd, report, self.cfg["timeout_s"], self.journal)
        except Exception as e:  # dispatch_failed is already journaled by run_role
            raise Halt(1, f"dispatch failed ({role}): {e}")
        after = self.verify(role)
        if role == "reviewer" and after["task"] != before["task"]:
            raise Halt(1, "worker changed something outside its worktree (reviewer: task worktree)")
        if res["timed_out"]:
            raise Halt(1, f"timeout after {self.cfg['timeout_s']}s ({role})")
        if res["rc"] != 0 or not res["report_exists"]:
            raise Halt(1, f"{role} exited {res['rc']} " + ("" if res["report_exists"] else "without a report"))
        return report.read_text()

    def commit(self, message):
        self.verify("before commit")
        self.git("add", "-A")
        self.git(*IDENT, "commit", "-q", "--allow-empty", "-m", message)
        self.head = self.git("rev-parse", "HEAD").strip()
        self.journal.write("commit", round=self.round, message=message, head=self.head)

    def changed(self, since):
        return [f for f in self.git("diff", "--no-renames", "--no-ext-diff", "--no-textconv", "--name-only", "-z", f"{since}..{self.head}").split("\0") if f]

    def trust_check(self):
        self.verify("before trust check")
        scripts = self.base_wt / ".specs/kit/scripts"
        if not (scripts / "tiers.py").is_file():
            raise Halt(1, ".specs/kit/scripts/tiers.py missing at base")
        rel = ".specs/steering/autonomy.md"
        profile = _git(self.sandbox, "show", f"{self.base}:{rel}")
        files = [f for f in self.changed(self.base) if f != self.passlist]
        env = {k: os.environ[k] for k in ENV_ALLOW if k in os.environ}
        env.update(NOCONF, PYTHONDONTWRITEBYTECODE="1")
        stdin = json.dumps({"files": files, "rel": rel, "extra": GUARD_EXTRA, "profile": profile.stdout if profile.returncode == 0 else ""})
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
            raise Halt(1, "trust check failed to run: " + (r.stderr.strip().splitlines() or ["no output"])[-1] if r else "trust check failed to run")
        hits += [f for f in self.changed(self.round0) if f == self.passlist]
        self.journal.write("trust_check", files=len(files), guarded=hits)
        if hits:
            raise Halt(1, "trust path touched: " + ", ".join(sorted(hits)))

    def gates(self):
        out = self.reports / f"gate-{len(self.outputs)}.out"
        env = {k: os.environ[k] for k in ENV_ALLOW if k in os.environ}
        env["PYTHONDONTWRITEBYTECODE"] = "1"  # git config stays: builds may need insteadOf or credential helpers
        # gates.py runs the table at the base (trusted) against the task worktree
        cmd = [sys.executable, "-I", "-B", str(self.base_wt / ".specs/kit/scripts/gates.py"), "--specs", str(self.task_wt / ".specs"),
               "--file", str(self.base_wt / ".specs/steering/spec-rules.md")]
        with open(out, "w") as f:
            p = subprocess.Popen(cmd, cwd=self.task_wt, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, env=env, start_new_session=True)
            try:
                rc = p.wait(timeout=self.cfg["timeout_s"])
            except subprocess.TimeoutExpired:
                rc = None
            finally:
                _killpg(p.pid, signal.SIGKILL)  # stragglers too, also on interrupt
                p.wait()
        if rc is None:
            raise Halt(1, f"gates timed out after {self.cfg['timeout_s']}s")
        self.outputs.append(out)
        self.verify("gates")  # gate commands run worker code: they may not touch the base, the sandbox or any ref either
        self.journal.write("gate", rc=rc, round=self.round, output=str(out))
        if rc not in (0, 1):
            raise Halt(1, f"gates exited {rc} (neither green nor red)")
        return rc

    def to_green(self):
        self.setup()
        done = self.dispatch("reviewer", "passlist", "passlist", self.reports).strip()
        if not re.search(r"^\s*\d+[.)]\s+\S", done, re.M):
            raise Halt(1, "vague acceptance: the pass list is empty or not a numbered list")
        (self.task_wt / self.passlist).write_text(done + "\n")
        self.commit("round 0: pass list")
        self.round0 = self.head
        while True:
            role, template = ROUNDS[self.round]
            diff = self.git("diff", "--no-renames", "--no-ext-diff", "--no-textconv", f"{self.base}..{self.head}") if role == "planner" else ""
            outputs = "\n\n".join(p.read_text() for p in self.outputs) or "(none)"
            self.dispatch(role, template, f"{template}-{self.round}", self.task_wt, outputs=outputs, passlist=done, diff=diff)
            self.commit(f"round {self.round}: {role}")
            self.trust_check()
            if self.gates() == 0:
                return self
            if self.round == len(ROUNDS) - 1:
                raise Halt(1, f"gates still red after {self.round} fix rounds")
            self.round += 1  # the shared counter: Task 6 resumes from it for review failures


def _cleanup(sandbox, work):
    """Kit rule (parallel.md, Landing 5): remove the task's worktrees and the work dir."""
    for wt in (work / "task", work / "base"):
        if wt.exists():
            _git(sandbox, "worktree", "remove", "--force", str(wt))
    shutil.rmtree(work, ignore_errors=True)
    _git(sandbox, "worktree", "prune")
    _prune_state()


def run_task(cfg, repo, feature, n, sandbox, journal):
    """Run one task up to green gates (exit 0), or stop (3) or escalate (1). repo is the invocation's cwd, unused until
    the PR step. Exits 2 on bad input before anything is created."""
    def bad(msg):
        print(f"task: {msg}", file=sys.stderr)
        return 2
    if not sandbox.is_dir() or _git(sandbox, "rev-parse", "--git-dir").returncode:
        return bad(f"sandbox: {sandbox} is not a git repository")
    if _git(sandbox, "status", "--porcelain").stdout.strip():
        return bad("sandbox: the working tree must be clean")
    fails = preconditions(sandbox, feature)
    if fails:
        print("preconditions: FAIL\n" + "\n".join(f"  - {f}" for f in fails))
        return 1
    if n not in ready_tasks(_show(sandbox, f".specs/features/{feature}/tasks.md")):
        return bad(f"task {n} is not ready (ticked, blocked by after:, or missing)")
    run = TaskRun(cfg, sandbox, feature, n, journal)
    try:
        run.to_green()
    except Halt as h:
        journal.write("stopped" if h.code == 3 else "escalated", reason=h.reason, round=run.round)
        if h.code == 3:
            _cleanup(sandbox, run.work)
            print(f"stopped: {h.reason}")
            return 3
        run.work.mkdir(parents=True, exist_ok=True)
        lines = [f"# Escalation: {feature} task {n}", "", f"- reason: {h.reason}", f"- round: {run.round}",
                 f"- run: {journal.path.stem}", f"- dispatches: {run.dispatches}", f"worktree: {run.task_wt}",
                 f"base worktree: {run.base_wt}", f"reports: {run.reports}", "", "## Gate outputs", ""]
        (run.work / "escalation.md").write_text("\n".join(lines + [f"- {p}" for p in run.outputs] + [""]))
        print(f"escalated: {h.reason}\nevidence kept in {run.work} (escalation.md)")
        return 1
    journal.write("gates_green", round=run.round, base=run.base, head=run.head)
    # shortcut: cleanup deletes reports and gate outputs now; Task 6 must move it to after the PR text is written
    _cleanup(sandbox, run.work)
    print(f"gates green after {run.round} fix round(s)")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="specter_run.py", description=__doc__)
    p.add_argument("--config", type=Path, default=STATE / "config.json")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan", help="plan a feature").add_argument("feature")
    t = sub.add_parser("task", help="run one task of a feature")
    t.add_argument("feature")
    t.add_argument("n", type=int)
    t.add_argument("--sandbox", type=Path, required=True)
    args = p.parse_args(argv)
    _term_to_exit()
    cfg = load_config(args.config)
    if args.cmd == "plan":
        return plan(Path.cwd(), args.feature)
    journal = Journal(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + f"-{os.getpid()}")
    return run_task(cfg, Path.cwd(), args.feature, args.n, args.sandbox.resolve(), journal)


if __name__ == "__main__":
    sys.exit(main())
