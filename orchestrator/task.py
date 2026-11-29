"""The task loop of specter_run: worktrees, pass list, generator rounds, gates, review, readiness, PR text, push."""
import sys
sys.dont_write_bytecode = True
import hashlib
import json
import math
import os
import posixpath
import re
import shlex
import shutil
import signal
import stat
import subprocess
from pathlib import Path

from specter_run import (ENV_ALLOW, GATES_ENV_EXTRA, NOCONF, STATE, _git, _killpg, _prune_state, _show, preconditions, ready_tasks,
                         run_role, stop_requested, task_items)


class Halt(Exception):
    """Ends a task early: code 1 escalates to a human (worktrees kept as evidence), code 3 is a stop (cleaned up)."""
    def __init__(self, code, reason):
        super().__init__(reason)
        self.code, self.reason = code, reason


# shortcut: a task whose job is editing the feature's own spec always escalates in slice 1, upgrade when slice 2 lets the planner own spec edits
# shortcut: the scripts a Gates row runs (scripts/, mvnw, .mvn/) are guarded because the gates run them on the host; upgrade to running
# the gates in a gate container (gate_image, #103), after which a worker may edit them
GUARD_EXTRA = ["orchestrator/*", ".specs/features/*/requirements.md", ".specs/features/*/tasks.md",
               "scripts/*", "mvnw", "mvnw.cmd", ".mvn/*"]  # on top of tiers.py's GUARDED: the orchestrator, REQ/Status edits and the batch tick PR (O3) are not a worker's to make
REMOTE_MARK = "specter-run local remote"  # in the bare remote's description file: only a repo with it is ours to push into
SHELL_HOST = ("You have no shell: don't run tests, builds or git. The orchestrator commits and runs the Gates after you exit and gives you "
              "their output next round. Always write the report, also when blocked, saying what blocked you.")
SHELL_BOX = ("You MAY use Bash: you are in a throwaway container with its own offline Maven cache. Run the tests yourself and go red then "
             "green (for acme-shop: `./mvnw -o -q test`). git is unavailable here and the orchestrator commits for you. Don't touch the "
             "guarded paths below. The orchestrator still commits and re-runs the Gates from a trusted copy after you exit; those decide, "
             "not your runs. Always write the report, also when blocked, saying what blocked you.")
REPORT_MAX = 1_000_000
HEADER = "| Severity | Location | Evidence | Trigger | Consequence | Fix |"
IDENT = ("-c", "user.name=specter-run", "-c", "user.email=specter-run@localhost", "-c", "commit.gpgsign=false")
ROUNDS = (("generator", "generator"), ("generator", "generator"), ("planner", "planner-fix"))  # by fix round
ENV_FAULTS = ("unable to resolve docker endpoint", "Cannot connect to the Docker daemon", "docker: command not found", "docker: not found",
              "command not found: docker", "permission denied while trying to connect to the Docker daemon",
              r'context "[^"]+": context not found', r'^(docker: )?error during connect: (Get|Post|Head|Delete) "')  # Docker's own wording: a gate failing with one is the host's fault, not the code's
USAGE = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
# Run in an isolated child: the base's tiers.py says which of the changed files (JSON on stdin) are guarded.
TIERS_CHILD = """
import json, sys
sys.path.insert(0, sys.argv[1])
import tiers
d = json.load(sys.stdin)
globs = tiers.guarded_globs(d["profile"], d["rel"]) + d["extra"]
print(json.dumps(sorted(f for f in d["files"] if tiers.hit(f, globs))))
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
        raise Halt(1, f"cannot read the base worktree: {e}")
    return h.hexdigest()


def env_fault(text):
    """The first line of gate output that matches a known container or runtime fault, or None."""
    return next((l.strip() for l in text.splitlines() if any(re.search(p, l.strip()) for p in ENV_FAULTS)), None)


def read_report(path):
    """The agent's report: a regular file (never a symlink the box planted), at most REPORT_MAX bytes."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    except OSError as e:
        raise Halt(1, f"report is not a regular file ({e.strerror}): {Path(path).name}")
    with os.fdopen(fd, "rb") as f:
        st = os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode):
            raise Halt(1, f"report is not a regular file: {Path(path).name}")
        if st.st_size > REPORT_MAX:
            raise Halt(1, f"report too large ({st.st_size} bytes, cap {REPORT_MAX}): {Path(path).name}")
        return f.read().decode()


def read_usage(report):
    """Token counts and cost from the runner's `--output-format json` stdout next to the report; {} on anything odd or oversized."""
    try:
        path = Path(f"{report}.stdout")
        if path.stat().st_size > 1_000_000:
            return {}
        data = json.loads(path.read_text(), parse_constant=lambda _: None)
        u, c = data.get("usage") or {}, data.get("total_cost_usd")
        f = {k: u[k] for k in USAGE if type(u.get(k)) is int}
        if isinstance(c, (int, float)) and not isinstance(c, bool) and math.isfinite(c) and c >= 0:
            f["total_cost_usd"] = c
        return f
    except (OSError, ValueError, AttributeError, RecursionError):
        return {}


class TaskRun:
    """One task's state and steps. to_green() leaves what the next step (tier, review, readiness, PR) continues from:
    base and head shas, base_wt and task_wt, round (fix rounds used), outputs (gate output files), journal."""

    def __init__(self, cfg, sandbox, feature, n, journal):
        self.cfg, self.sandbox, self.feature, self.n, self.journal = cfg, sandbox, feature, n, journal
        self.work = STATE / "work" / journal.path.stem
        self.base_wt, self.task_wt, self.reports = self.work / "base", self.work / "task", self.work / "reports"  # reports: the Foreman's own files, never mounted
        self.outbox, self.inputs = self.work / "outbox", self.work / "inputs"  # outbox/<dispatch>: the agent's one writable report dir; inputs: read-only for the reviewer
        self.base = self.head = self.round0 = None
        self.passlist = f".specs/features/{feature}/done.md"  # the pass list as committed in round 0; the worker may not edit it
        self.round, self.dispatches, self.outputs = 0, 0, []
        self.templates = {p.stem: p.read_text() for p in (Path(__file__).parent / "prompts").glob("*.md")}  # read once
        self.inv, self.adm = None, {}
        self.done = self.last_report = self.feedback = self.tier_text = ""
        self.rows, self.complexity, self.cost, self.reported = [], None, 0.0, 0
        self.review_wt, self.runs = self.work / "review", STATE / "runs" / journal.path.stem  # runs/<id>: what a success keeps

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
        the container runtime: setsid escape, network and git push with keychain credentials, writes anywhere outside the
        sandbox and the run dir, tampering with the journal and reports, object-store tampering, same-uid process
        interference; the gates child honours the user's global and system git config."""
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
        self.check_remote()
        self.base = _git(self.sandbox, "rev-parse", "HEAD").stdout.strip()
        for d in (self.reports, self.outbox, self.inputs):
            d.mkdir(parents=True)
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
                    "taskgit": (self.task_wt / ".git").read_text(), "work": ["base", "inputs", "outbox", "reports", "task"]}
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
        prompt, logs = self.reports / f"{name}.prompt.md", self.reports / f"{name}.md"
        outbox = self.outbox / name
        try:
            outbox.mkdir()  # fresh and empty for this dispatch: nothing the box left earlier can pose as its report
        except OSError as e:
            raise Halt(1, f"outbox {outbox.name} cannot be created fresh ({e.strerror}): a report may have been planted")
        report = outbox / "report.md"
        cwd = cwd or outbox
        values = {**fields, "shell": SHELL_BOX if self.cfg["runtime"] == "container" else SHELL_HOST, "role": brief, "report": str(report), "task": self.task_line(), "spec": self.spec()}
        text = self.templates[template]
        prompt.write_text(re.sub(r"\{(\w+)\}", lambda m: values.get(m.group(1), m.group(0)), text))  # one pass: no re-expansion
        before = self.snapshot()
        self.dispatches += 1
        try:
            res = run_role(role, self.cfg["runners"][role], prompt, cwd, report, self.cfg["timeout_s"], self.journal, box=self.box(role, name, cwd), logbase=logs)
        except Exception as e:  # dispatch_failed is already journaled by run_role
            raise Halt(1, f"dispatch failed ({role}): {e}")
        self.usage(role, logs)
        after = self.verify(role)
        if role == "reviewer" and after["task"] != before["task"]:
            raise Halt(1, "worker changed something outside its worktree (reviewer: task worktree)")
        if res["timed_out"]:
            raise Halt(1, f"timeout after {self.cfg['timeout_s']}s ({role})")
        if res["rc"] != 0 or not res["report_exists"]:
            raise Halt(1, f"{role} exited {res['rc']} " + ("" if res["report_exists"] else "without a report"))
        return read_report(report)

    def box(self, role, name, cwd):
        """Container settings for this dispatch, or None in host mode. Mounts: base read-only, the task worktree read-write for a
        writer, the review worktree and inputs read-only for the reviewer, and this dispatch's outbox read-write. Nothing else."""
        c = self.cfg
        if c["runtime"] != "container":
            return None
        mounts = [(self.base_wt, "ro")]
        if cwd == self.task_wt:
            mounts.append((self.task_wt, "rw"))
        elif cwd == self.review_wt:
            mounts += [(self.review_wt, "ro"), (self.inputs, "ro")]
        mounts.append((self.outbox / name, "rw"))
        return {"image": c["box_image"], "memory": c["box_memory"], "cpus": c["box_cpus"], "mounts": [(str(d), m) for d, m in mounts],
                "name": f"specter-{self.journal.path.stem}-{role}-{self.dispatches}"}

    def usage(self, role, report):
        f = read_usage(report)
        if f:
            self.journal.write("usage", role=role, **f)
        if "total_cost_usd" in f:
            self.cost += f["total_cost_usd"]
            self.reported += 1

    def gates_env(self):
        env = {k: os.environ[k] for k in ENV_ALLOW + GATES_ENV_EXTRA if k in os.environ}
        env["PYTHONDONTWRITEBYTECODE"] = "1"  # git config stays: builds may need insteadOf or credential helpers
        return env

    def preflight(self):
        cmd = self.cfg.get("preflight")
        if not cmd:
            return
        out = self.reports / "preflight.out"
        with open(out, "w") as f:
            p = subprocess.Popen.__new__(subprocess.Popen)
            try:
                p.__init__(cmd, cwd=self.task_wt, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, env=self.gates_env(), start_new_session=True)
                rc = p.wait(timeout=120)
            except (OSError, subprocess.TimeoutExpired) as e:
                rc = str(e)
            finally:
                if getattr(p, "pid", None):
                    _killpg(p.pid, signal.SIGKILL)  # a hung grandchild too
                    p.wait()
        self.journal.write("preflight", cmd=cmd, rc=rc, output=str(out))
        if rc != 0:
            raise Halt(1, f"environment: preflight failed (output in {out.name})")

    def commit(self, message):
        self.verify("before commit")
        self.git("add", "-A")
        self.git(*IDENT, "commit", "-q", "--allow-empty", "-m", message)
        self.head = self.git("rev-parse", "HEAD").strip()
        self.journal.write("commit", round=self.round, message=message, head=self.head)

    def changed(self, since):
        return [f for f in self.git("diff", "--no-renames", "--no-ext-diff", "--no-textconv", "--name-only", "-z", f"{since}..{self.head}").split("\0") if f]

    def guarded(self, files):
        """The subset of files (repo-relative) that the base's tiers.py plus GUARD_EXTRA guard, via an isolated child; Halt when it cannot run."""
        scripts = self.base_wt / ".specs/kit/scripts"
        if not (scripts / "tiers.py").is_file():
            raise Halt(1, ".specs/kit/scripts/tiers.py missing at base")
        rel = ".specs/steering/autonomy.md"
        profile = _git(self.sandbox, "show", f"{self.base}:{rel}")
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
        return hits

    def check_gates(self):
        """Fail closed: a Gates row that runs a repo-relative script must run one a worker cannot edit (guarded), because the gates
        execute it on the host. shortcut: only `sh|bash|python[3] X` and `./X` at the start of a `&&`, `||`, `;` or `|` segment are
        seen; upgrade by running the gates in a gate container (gate_image, #103)."""
        text = self.at_base(".specs/steering/spec-rules.md")
        head, rows = None, []
        for line in text.splitlines():  # the Gate/Command table, as gates.py reads it (mirrored: it is not importable here)
            if not line.lstrip().startswith("|"):
                if rows:
                    break
                head = None
                continue
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
            if head is None:
                head = [c.lower() for c in cells]
                head = head if "gate" in head and "command" in head else False
            elif head and not set("".join(cells)) <= set("-: ") and head.index("command") < len(cells):
                rows += re.findall(r"`([^`]+)`", cells[head.index("command")])
        if not rows:
            raise Halt(1, "gates: no Gate/Command table with a command at base")
        found = {}
        for cmd in rows:
            for seg in re.split(r"&&|\|\||;|\|", cmd.replace("\\|", "|")):
                try:
                    words = shlex.split(seg)
                except ValueError:
                    raise Halt(1, f"gates: cannot parse the command {cmd!r}")
                while words and re.fullmatch(r"[A-Za-z_]\w*=.*", words[0]):
                    words.pop(0)
                if not words:
                    continue
                if words[0] in ("sh", "bash", "python", "python3"):
                    op = next((None if w in ("-c", "-m") else w for w in words[1:] if w in ("-c", "-m") or not w.startswith("-")), None)
                elif words[0].startswith("./"):
                    op = words[0]
                else:
                    op = None
                if op and not op.startswith(("/", "~", "$")):
                    found[posixpath.normpath(op)] = cmd
        bad = [f for f in found if f not in self.guarded(list(found))]
        if bad:
            raise Halt(1, f"gates: row runs repo script(s) {', '.join(sorted(bad))} that are not guarded, so a worker could edit what the host runs "
                          f"(guard them in GUARD_EXTRA or run the gates in a gate container, #103): {found[bad[0]]!r}")

    def trust_check(self):
        self.verify("before trust check")
        files = [f for f in self.changed(self.base) if f != self.passlist]
        hits = self.guarded(files)
        hits += [f for f in self.changed(self.round0) if f == self.passlist]
        self.journal.write("trust_check", files=len(files), guarded=hits)
        if hits:
            raise Halt(1, "trust path touched: " + ", ".join(sorted(hits)))

    def gates(self):
        out = self.reports / f"gate-{len(self.outputs)}.out"
        env = self.gates_env()
        # gates.py runs the table at the base (trusted) against the task worktree
        cmd = [sys.executable, "-I", "-B", str(self.base_wt / ".specs/kit/scripts/gates.py"), "--specs", str(self.task_wt / ".specs"),
               "--file", str(self.base_wt / ".specs/steering/spec-rules.md")]
        with open(out, "w") as f:
            # shortcut: bound before __init__ spawns, but a handler can still run between the fork and the pid store (orphaning the
            # gates), upgrade with a deferring signal handler or the container runtime
            p = subprocess.Popen.__new__(subprocess.Popen)
            try:
                p.__init__(cmd, cwd=self.task_wt, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, env=env, start_new_session=True)
                rc = p.wait(timeout=self.cfg["timeout_s"])
            except subprocess.TimeoutExpired:
                rc = None
            finally:
                if getattr(p, "pid", None) and p.returncode is None:  # spawned and not yet reaped
                    _killpg(p.pid, signal.SIGKILL)  # stragglers too, also on interrupt
                    p.wait()
        self.outputs.append(out)  # a timed-out run's output is evidence too
        if rc is None:
            raise Halt(1, f"gates timed out after {self.cfg['timeout_s']}s")
        self.verify("gates")  # gate commands run worker code: they may not touch the base, the sandbox or any ref either
        self.journal.write("gate", rc=rc, round=self.round, output=str(out))
        fault = rc and env_fault(out.read_text(errors="replace"))
        if fault:  # agent-written output: quoted, stripped of control characters and capped, so it reads as evidence and not as our verdict
            line = re.sub(r"[\x00-\x1f\x7f]", "", fault)[:200]
            raise Halt(1, f"environment (gate output, quoted): {line!r} ({out.name})")
        if rc not in (0, 1):
            raise Halt(1, f"gates exited {rc} (neither green nor red)")
        return rc

    def kit(self, script, *args):
        """A kit script from the base worktree (never the task's copy) as an isolated child; None when the base lacks it."""
        path = self.base_wt / ".specs/kit/scripts" / script
        if not path.is_file():
            return None
        env = {k: os.environ[k] for k in ENV_ALLOW if k in os.environ}
        env.update(NOCONF, PYTHONDONTWRITEBYTECODE="1", GIT_CONFIG_COUNT="2", GIT_CONFIG_KEY_0="core.fsmonitor",
                   GIT_CONFIG_VALUE_0="false", GIT_CONFIG_KEY_1="core.hooksPath", GIT_CONFIG_VALUE_1=os.devnull)
        try:
            r = subprocess.run([sys.executable, "-I", "-B", str(path), *args], cwd=self.base_wt, capture_output=True, text=True, env=env, timeout=120)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise Halt(1, f"{script} failed to run: {e}")
        self.verify(script)
        self.journal.write("kit", script=script, rc=r.returncode)
        return r

    def tier(self):
        rng = f"{self.base}...{self.head}"
        j, t = (self.kit("tiers.py", "--specs", ".specs", "--range", rng, *a) for a in (("--json",), ()))
        if j is None:
            raise Halt(1, ".specs/kit/scripts/tiers.py missing at base")
        try:
            data = json.loads(j.stdout)
        except ValueError:
            data = None
        self.journal.write("tier", rc=j.returncode, tier=data)
        if j.returncode or t.returncode:
            raise Halt(1, f"tiers.py exited {j.returncode or t.returncode}: " + (j.stderr.strip() or t.stderr.strip())[-200:])
        self.tier_text = t.stdout.strip()

    def review(self):
        """Tier label, then the reviewer in a fresh detached worktree of the head. True when no complete blocker is left."""
        self.tier()
        self.verify("before review")
        if self.review_wt.exists():
            _git(self.sandbox, "worktree", "remove", "--force", str(self.review_wt))
        r = _git(self.sandbox, "worktree", "add", "--detach", str(self.review_wt), self.head)
        adm = _git(self.review_wt, "rev-parse", "--absolute-git-dir").stdout.strip() if not r.returncode else ""
        if not adm:
            raise Halt(1, f"cannot create the reviewer worktree: {r.stderr.strip()}")
        self.inv["gitdir"], self.inv["work"] = self.gitstate(), sorted(p.name for p in self.work.iterdir())  # our own worktree add
        patch = self.inputs / f"review-{self.round}.patch"
        patch.write_text(self.git("diff", "--no-renames", "--no-ext-diff", "--no-textconv", f"{self.base}..{self.head}"))
        text = self.dispatch("reviewer", "reviewer", f"review-{self.round}", self.review_wt, base=self.base, basewt=str(self.base_wt), patch=str(patch), passlist=self.done)
        st = _git(self.review_wt, "status", "--porcelain", "--ignored", adm=adm)
        if st.returncode or st.stdout.strip():
            raise Halt(1, "reviewer edited code")
        self.complexity, rows = parse_review(text)
        self.rows = [line for line, _ in rows]
        for line, c in rows:  # fails closed, as ready.py does: a blocker with a cell missing is never an advisory
            if c[0].lower() == "blocker" and not all(c[1:]):
                raise Halt(1, f"incomplete review: blocker row needs Location, Evidence, Trigger, Consequence and Fix: {line[:80]}")
        complete = lambda c: c[0].lower() == "blocker"
        blockers = [line for line, c in rows if complete(c)]
        advisories = [line for line, c in rows if not complete(c)]
        if advisories:
            self.runs.mkdir(parents=True, exist_ok=True)
            with open(self.runs / "advisories.md", "a") as f:
                f.write(f"## Review at fix round {self.round}\n\n{HEADER}\n|---|---|---|---|---|---|\n" + "\n".join(advisories) + "\n\n")
        self.feedback = f"Review blockers, fix the root cause:\n{HEADER}\n" + "\n".join(blockers) if blockers else ""
        self.journal.write("review", round=self.round, blockers=len(blockers), advisories=len(advisories))
        return not blockers

    def pr(self):
        """pr.md in the kit's block order, ready.py's verdict appended. Nothing is pushed unless it says ready."""
        rng, pr = f"{self.base}...{self.head}", self.runs / "pr.md"
        m = re.search(r"^### Behaviour[ \t]*\n(.*?)(?=^### |\Z)", self.last_report, re.M | re.S)
        behaviour = "\n".join(l for l in (m.group(1).splitlines() if m else []) if l.startswith("- "))  # bullets only: no free prose in the PR text
        sd = self.kit("sort_diff.py", "--specs", ".specs", "--range", rng)
        if sd is not None and sd.returncode:
            raise Halt(1, f"sort_diff.py exited {sd.returncode}: {sd.stderr.strip()[-200:]}")
        gates = list(re.finditer(r"^### Gates\n", self.outputs[-1].read_text(), re.M))
        if not gates:
            raise Halt(1, "the last gate output has no ### Gates block")
        runners = self.cfg["runners"]
        review = [f"### Review\n- implementer: {runners['generator']['model']}\n- reviewer: {runners['reviewer']['model']}\n"
                  f"- rules: {self.base}\n- rounds: {self.round}"]
        if self.complexity:
            review.append(f"- complexity: {self.complexity}")
        review += [HEADER, "|---|---|---|---|---|---|", *self.rows]
        blocks = ["### Behaviour\n" + (behaviour or "- Visible change: unknown"),
                  sd.stdout.strip() if sd is not None else "### Where to look\nsort_diff.py not at base",
                  self.outputs[-1].read_text()[gates[-1].start():].strip(), self.tier_text, "\n".join(review)]
        self.runs.mkdir(parents=True, exist_ok=True)
        pr.write_text("\n\n".join(blocks) + "\n")
        rd = self.kit("ready.py", "--range", rng, "--pr", str(pr))
        if rd is None:
            raise Halt(1, ".specs/kit/scripts/ready.py missing at base")
        with open(pr, "a") as f:
            f.write("\n" + rd.stdout.strip() + "\n")
        self.journal.write("pr", path=str(pr), ready_rc=rd.returncode)
        if not behaviour:
            raise Halt(1, "the generator's report has no ### Behaviour section (pr.md written, nothing pushed)")
        if rd.returncode:
            v = re.search(r"^- verdict: (.*)$", rd.stdout, re.M)
            raise Halt(1, ("not ready: " if rd.returncode == 1 else f"ready.py exited {rd.returncode}: ") + (v.group(1) if v else rd.stdout.strip()[-200:] or rd.stderr.strip()[-200:]))

    def check_remote(self):
        """<sandbox>.git must be absent or the bare repo this orchestrator made (marker in `description`), and never a remote of the sandbox."""
        remote = self.sandbox.with_name(self.sandbox.name + ".git")
        for line in _git(self.sandbox, "config", "--get-regexp", r"^remote\..*\.(push)?url$").stdout.splitlines():  # a pushurl wins for pushes
            key, _, url = line.partition(" ")
            if (self.sandbox / url.removeprefix("file://")).resolve() == remote.resolve():
                raise Halt(1, f"{remote} is the sandbox's {key}: refusing to push into it")
        rewrites = _git(self.sandbox, "config", "--get-regexp", r"^url\..*\.(push)?insteadof$").stdout.split()
        if rewrites:  # a rewrite can send the push to another repo; shortcut: any rewrite halts, upgrade to a prefix match if operators need them
            raise Halt(1, f"sandbox config rewrites URLs ({rewrites[0]}): refusing to push, remove it or use another sandbox")
        desc = remote / "description"
        if remote.exists() and not (desc.is_file() and desc.read_text().strip() == REMOTE_MARK):
            raise Halt(1, f"{remote} exists and was not made by specter: move it or use another sandbox path")
        return remote

    def push(self):
        """Branch orch/<feature>/task-<n> into <sandbox>.git, a local bare remote made here if absent. Only that ref goes."""
        branch, remote = f"orch/{self.feature}/task-{self.n}", self.check_remote()
        self.verify("before push")
        if not remote.exists():
            r = _git(self.sandbox.parent, "init", "--bare", "-q", str(remote))
            if r.returncode:
                raise Halt(1, f"git init failed: {r.stderr.strip()}")
            try:
                (remote / "description").write_text(REMOTE_MARK + "\n")
            except OSError as e:
                raise Halt(1, f"cannot mark {remote}: {e}")
        # receive-pack runs the remote's hooks whatever the client's hooksPath says: the flag turns them off there
        refspec = f"refs/heads/{branch}:refs/heads/{branch}"
        for args in (("branch", branch, self.head), ("push", "-q", "--no-follow-tags", "--receive-pack=git -c core.hooksPath=/dev/null receive-pack", str(remote), refspec)):
            r = _git(self.sandbox, *args)
            if r.returncode:
                raise Halt(1, f"git {args[0]} failed: {r.stderr.strip()}")
        self.journal.write("pushed", branch=branch, remote=str(remote), head=self.head)

    def to_green(self):
        """Setup, pass list, then rounds of one counter until the gates are green and the review leaves no complete blocker."""
        self.setup()
        self.preflight()
        self.check_gates()
        self.done = self.dispatch("reviewer", "passlist", "passlist", None).strip()
        if not re.search(r"^\s*\d+[.)]\s+\S", self.done, re.M):
            raise Halt(1, "vague acceptance: the pass list is empty or not a numbered list")
        (self.task_wt / self.passlist).write_text(self.done + "\n")
        self.commit("round 0: pass list")
        self.round0 = self.head
        while True:
            role, template = ROUNDS[self.round]
            diff = self.git("diff", "--no-renames", "--no-ext-diff", "--no-textconv", f"{self.base}..{self.head}") if role == "planner" else ""
            outputs = "\n\n".join([p.read_text() for p in self.outputs] + [self.feedback] * bool(self.feedback)) or "(none)"
            self.last_report = self.dispatch(role, template, f"{template}-{self.round}", self.task_wt, outputs=outputs, passlist=self.done, diff=diff)
            self.commit(f"round {self.round}: {role}")
            self.trust_check()
            why = "gates still red"
            if self.gates() == 0:
                self.journal.write("gates_green", round=self.round, base=self.base, head=self.head)
                if self.review():
                    return self
                why = "review blockers remain"
            if self.round == len(ROUNDS) - 1:
                raise Halt(1, f"{why} after {self.round} fix rounds")
            self.round += 1  # the shared counter: gate failures and review blockers both spend a fix round


def parse_review(text):
    """(complexity or None, [(row line, 6 cells)]) of the verdict table in a review report; Halt on no table, a short
    row or an unknown severity. shortcut: cells split on every `|`, so an escaped pipe in a cell is a malformed row."""
    lines = text.splitlines()
    heads = [i for i, l in enumerate(lines) if " ".join(l.split()) == HEADER]
    if not heads:
        raise Halt(1, f"the reviewer's report has no verdict table (header {HEADER})")
    if len(heads) > 1:
        raise Halt(1, "malformed review: the verdict table header appears more than once")
    start = heads[0]
    rows = []
    for line in lines[start + 1:]:
        if not line.strip().startswith("|"):
            break
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if "-" in line and set("".join(cells)) <= set("-: "):
            continue  # the |---| separator
        if len(cells) != 6:
            raise Halt(1, f"the reviewer's verdict row has {len(cells)} cells, not 6: {line.strip()[:80]}")
        if cells[0].lower() not in ("blocker", "advisory"):
            raise Halt(1, f"the reviewer's verdict row has severity {cells[0]!r}, not blocker or advisory")
        rows.append((line.strip(), cells))
    row = lambda l: re.match(r"^[\s>*+-]*\|(.*)", l)  # a quote or list marker before the pipe does not hide a verdict row
    every = [l for l in lines if row(l) and row(l).group(1).split("|")[0].replace("*", "").strip().lower() in ("blocker", "advisory")]
    if len(every) != len(rows):  # a verdict row anywhere else (second table, after a blank line, in a fence) would be lost
        raise Halt(1, f"malformed review: {len(every)} verdict rows in the report, {len(rows)} in the table")
    m = re.search(r"^- complexity: *(\S+) *$", text, re.M | re.I)
    return (m.group(1).lower() if m else None), rows


def _cleanup(sandbox, work):
    """Kit rule (parallel.md, Landing 5): remove the task's worktrees and the work dir."""
    for wt in (work / "review", work / "task", work / "base"):
        if wt.exists():
            _git(sandbox, "worktree", "remove", "--force", str(wt))
    shutil.rmtree(work, ignore_errors=True)
    _git(sandbox, "worktree", "prune")
    _prune_state()


def run_task(cfg, repo, feature, n, sandbox, journal):
    """Run one task through gates, review and PR text to a pushed branch (exit 0), or stop (3) or escalate (1). repo is the
    invocation's cwd, unused. Exits 2 on bad input before anything is created."""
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
        run.pr()
        run.push()
    except Exception as e:  # anything else (a non-UTF-8 report, a full disk) escalates with evidence, not a traceback
        h = e if isinstance(e, Halt) else Halt(1, f"internal error: {type(e).__name__}: {e}")
        journal.write("stopped" if h.code == 3 else "escalated", reason=h.reason, round=run.round)
        if h.code == 3:
            _cleanup(sandbox, run.work)
            print(f"stopped: {h.reason}")
            return 3
        run.work.mkdir(parents=True, exist_ok=True)
        lines = [f"# Escalation: {feature} task {n}", "", f"- reason: {h.reason}", f"- round: {run.round}",
                 f"- run: {journal.path.stem}", f"- dispatches: {run.dispatches}", f"- cost so far: ${run.cost:.4f}" + (f" ({run.reported} of {run.dispatches} dispatches reported cost)" if run.reported < run.dispatches else ""), f"worktree: {run.task_wt}",
                 f"base worktree: {run.base_wt}", f"reports: {run.reports}"]
        if (run.runs / "pr.md").exists():
            lines.append(f"pr text: {run.runs / 'pr.md'}")
        lines += ["", "## Gate outputs", ""] + ([f"- {p}" for p in run.outputs] or ["none run"])
        (run.work / "escalation.md").write_text("\n".join(lines + [""]))
        try:
            import board  # the journal's own render ran before escalation.md existed
            board.write(journal.root)
        except Exception:  # the board must never change the exit
            pass
        print(f"escalated: {h.reason}\nevidence kept in {run.work} (escalation.md)")
        return 1
    shutil.copy(journal.path, run.runs / "journal.jsonl")  # pr.md and advisories.md are already in runs/<id>/, outside the worktrees
    _cleanup(sandbox, run.work)
    print(f"pushed orch/{feature}/task-{n} after {run.round} fix round(s); pr.md in {run.runs}")
    return 0
