"""The task loop of specter_run: worktrees, pass list, generator rounds, gates, review, readiness, PR text, push."""
import sys
sys.dont_write_bytecode = True
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import stat
import subprocess
import time
from pathlib import Path

import escalation
import gatebox
from platform_gh import PlatformError, Stop
from resume import ESCALATED, proc_start, resume, unmerged
from stream import num
from specter_run import (BOX_TOKEN, ENV_ALLOW, GATES_ENV_EXTRA, NOCONF, STATE, _git, _killpg, _prune_state, _show, preconditions, ready_tasks,
                         run_role, stop_requested, task_items)


# shortcut: tier from the claude-<family> id (specter_run.MODEL, kit/docs/model-routing.md); add
# runners.<role>.tier when MODEL admits non-Claude runners
FAMILY_TIER = {"opus": "deep", "sonnet": "standard", "haiku": "light"}
TIER_RANK = {"light": 0, "standard": 1, "deep": 2}


# A failed dispatch is retried once when its output shows one of these: DNS or connection loss, or an HTTP 5xx or 429 from the model API.
NET_ERROR = re.compile(r"EAI_AGAIN|ECONNRESET|ETIMEDOUT|ENOTFOUND|getaddrinfo|Temporary failure in name resolution|Could not resolve host"
                       r"|Can't reach the API server|API Error: (?:5\d\d|429)\b|\b(?:HTTP|status)[ :]+(?:5\d\d|429)\b|overloaded_error")
RETRY_WAIT_S = 20  # backoff before the retry; SPECTER_RETRY_WAIT_S overrides it (the selftest sets 0)


class Halt(Exception):
    """Ends a task early: code 1 escalates to a human (worktrees kept as evidence), code 3 is a stop (cleaned up)."""
    def __init__(self, code, reason, kind=None):
        reason = escalation.clean(reason)  # every sink (terminal, journal, board, escalation.md) gets the same stripped text
        super().__init__(reason)
        self.code, self.reason, self.kind = code, reason, kind  # kind (a key of escalation.KINDS) is required for code 1


# shortcut: a task whose job is editing the feature's own spec always escalates in slice 1, upgrade when slice 2 lets the planner own spec edits
# The scripts a Gates row runs (scripts/, mvnw, .mvn/) are guarded: host mode runs them on the host, and in container mode an edit
# could still fake a green gate.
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
# a fix prompt: the last gate output's tail (the GATE FAILED line and the ### Gates block are at its end), the planner's diff's head
GATE_OUT_MAX, DIFF_MAX = 64_000, 200_000
# a runner's stdout: whole file, one line, Bash entries and denials kept per dispatch; and each kept evidence file
STREAM_MAX, LINE_MAX, BASH_MAX, KEEP_MAX = 32_000_000, 1_000_000, 200, 2_000_000
NAMES_MAX = 64  # tool names counted by name; the rest go under "other"
MASK = "[withheld: scan_text flagged this line]"
MASK_MAX = 5  # flagged lines in a report past which the reviewer gets none of it
NOSCAN = "the injection scanner did not load (kit/scripts/scan_text.py): report withheld"  # REQ-V110-04's fixed reason
KNOWN = "[known library notice: jqwik]"  # what the reviewer reads in place of text the base allow-list clears
HEADER = "| Severity | Location | Evidence | Trigger | Consequence | Fix |"
IDENT = ("-c", "user.name=specter-run", "-c", "user.email=specter-run@localhost", "-c", "commit.gpgsign=false")
ROUNDS = (("generator", "generator"), ("generator", "generator"), ("planner", "planner-fix"))  # by fix round
FOLLOW_UP, BODY_MAX = "specter:follow-up", 65_000  # BODY_MAX: the platform's 65,536 less the marker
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
        raise Halt(1, f"cannot read the base worktree: {e}", kind="infra")
    return h.hexdigest()


def env_fault(text):
    """The first line of gate output that matches a known container or runtime fault, or None."""
    return next((l.strip() for l in text.splitlines() if any(re.search(p, l.strip()) for p in ENV_FAULTS)), None)


def _open_regular(path):
    """A regular file opened for reading in binary, never through a symlink and never blocking on a FIFO; OSError otherwise."""
    f = os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb")
    if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
        f.close()
        raise OSError(f"not a regular file: {path}")
    return f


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


def _stream(path):
    """(events, last, truncated) of a runner's stdout: its JSON objects one per line (none when the file is over STREAM_MAX, then
    truncated is True), and the final non-empty line as an object (None when it is not one, or over LINE_MAX)."""
    def obj(line):
        try:
            e = json.loads(line, parse_constant=lambda _: None) if len(line) <= LINE_MAX else None
        except (ValueError, RecursionError):
            return None
        return e if isinstance(e, dict) else None
    try:
        with _open_regular(path) as f:
            size = os.fstat(f.fileno()).st_size
            f.seek(max(0, size - LINE_MAX - 2))
            _, nl, tail = f.read().rstrip().rpartition(b"\n")
            last = obj(tail) if nl or size <= LINE_MAX + 2 else None  # no newline in a read that began mid-file: the line is too long
            if size > STREAM_MAX:
                return [], last, True
            f.seek(0)
            return [e for e in map(obj, f) if e is not None], last, False
    except OSError:
        return [], None, False


def _text(content):
    """A tool_result's content, a string or a list of text blocks, as one string."""
    if isinstance(content, list):
        return "".join(b.get("text", "") for b in content if isinstance(b, dict) and isinstance(b.get("text"), str))
    return content if isinstance(content, str) else ""


def read_stdout(report):
    """(usage, tools) from the runner's stdout next to the report. `--output-format json` is one result object (usage and
    denials, no tool calls); `stream-json` is one event per line, its result line last. Usage and denials come only from the final
    non-empty line, which the CLI writes after the agent is done (a line forged earlier by a process in the box never counts).
    Never raises on odd input."""
    events, last, truncated = _stream(f"{report}.stdout")
    ok = last is not None and last.get("type", "result") == "result"
    data = last if ok else {}
    u, c = data.get("usage") if isinstance(data.get("usage"), dict) else {}, data.get("total_cost_usd")
    usage = {k: u[k] for k in USAGE if type(u.get(k)) is int and num(u[k]) is not None}
    if num(c) is not None and c >= 0:
        usage["total_cost_usd"] = c
    sid = lambda v: v if isinstance(v, str) else None  # ids are matched as keys: never an unhashable value from the stream
    pd = data.get("permission_denials")
    denials = [d for d in pd if isinstance(d, dict)][:BASH_MAX] if isinstance(pd, list) else []
    denied = {sid(d.get("tool_use_id")) for d in denials} - {None}
    stream = truncated or any(e.get("type") in ("system", "assistant", "user") for e in events)  # only stream-json grows that big
    counts, bash, calls, nbash = {}, [], {}, 0
    for e in events if stream else ():
        msg = e.get("message") if isinstance(e.get("message"), dict) else {}
        for b in msg.get("content") if isinstance(msg.get("content"), list) else ():
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use":
                name = _clip(b.get("name"), 64)
                key = name if name in counts or len(counts) < NAMES_MAX else "other"
                counts[key] = counts.get(key, 0) + 1
                nbash += name == "Bash"
                if name == "Bash" and len(bash) < BASH_MAX:
                    inp = b.get("input") if isinstance(b.get("input"), dict) else {}
                    bash.append({"cmd": _clip(inp.get("command"), 200), "ok": None})  # None: no result came back (a timeout)
                    if piped(inp.get("command")):
                        bash[-1]["piped"] = True  # ok is then the pipeline's (its last command's), not the inner command's
                    if sid(b.get("id")):
                        calls[b["id"]] = bash[-1]
            elif b.get("type") == "tool_result" and sid(b.get("tool_use_id")) in calls:
                # shortcut: rc comes from the Bash tool's text ("Exit code N" first on an error, CLI 2.1.332), a nonzero exit the CLI
                # does not count as an error (grep finding nothing) reads ok, and a call with no result (timed out) keeps ok None;
                # R1 checks the format on a real box run; upgrade when the stream carries the exit code
                call = calls.pop(b["tool_use_id"])
                call["ok"] = b.get("is_error") is not True
                m = re.match(r"Exit code (\d{1,3})\b", _text(b.get("content")))
                if m and not call["ok"]:
                    call["rc"] = int(m.group(1))
                if b["tool_use_id"] in denied:
                    call["denied"] = True
    tools = {"source": "stream-json" if stream else "json" if ok else "none", "counts": counts if stream and not truncated else None,
             "bash": bash, "denials": [], "stream_ok": ok}
    for d in denials:
        inp = d.get("tool_input") if isinstance(d.get("tool_input"), dict) else {}
        tools["denials"].append({"tool": _clip(d.get("tool_name"), 64), **({"cmd": _clip(inp["command"], 200)} if "command" in inp else {})})
    if nbash > len(bash):
        tools["bash_dropped"] = nbash - len(bash)
    if truncated:
        tools["truncated"] = True
    return usage, tools


def piped(cmd):
    """True when a shell command has a pipe (| or |&, not ||) outside quotes; an unparsable one with any | counts."""
    if not isinstance(cmd, str) or "|" not in cmd:
        return False
    lex = shlex.shlex(cmd, posix=True, punctuation_chars=True)
    lex.commenters = ""  # a # inside a word (--format=%H#%s) must not hide the rest of the line
    try:
        return any(t in ("|", "|&") for t in lex)
    except ValueError:  # an unclosed quote: say piped rather than vouch for ok
        return True


def _clip(v, cap):
    """Agent-derived text for the journal: whitespace runs to one space, control characters gone, capped."""
    return escalation.clean(" ".join(str(v).split()), cap) if v is not None else ""


def run_setup(cfg):
    """What this run runs with, for the journal: runtime, each runner's model, cmd and env names (never a value), images, the config
    path and hash, and specter's own commit. An argument holding the box token's value, and the value of a NAME=value argument
    (`env API_KEY=...`), are redacted."""
    tok = os.environ.get(BOX_TOKEN)
    hide = lambda a: "[redacted]" if tok and tok in a else re.sub(r"^([A-Za-z_]\w*)=.*", r"\1=[redacted]", a, flags=re.S)
    here = _git(Path(__file__).parent, "describe", "--always", "--dirty", "--abbrev=40", "--exclude=*")  # no tags: the full sha
    return {"runtime": cfg["runtime"], "config": cfg.get("path"), "config_sha256": cfg.get("sha256"), "box_image": cfg["box_image"], "gate_image": cfg["gate_image"],
            "specter": here.stdout.strip() if here.returncode == 0 else None,
            "runners": {r: {"model": c["model"], "cmd": [hide(a) for a in c["cmd"]], "env_pass": c["env_pass"]} for r, c in cfg["runners"].items()}}


class TaskRun:
    """One task's state and steps. to_green() leaves what the next step (tier, review, readiness, PR) continues from:
    base and head shas, base_wt and task_wt, round (fix rounds used), outputs (gate output files), journal."""

    def __init__(self, cfg, sandbox, feature, n, journal, plat=None):
        self.cfg, self.sandbox, self.feature, self.n, self.journal, self.plat = cfg, sandbox, feature, n, journal, plat
        self.pr_url = self.pr_number = self.follow = None
        self.claimed = False  # the plan comment is written, so an escalation may be posted
        self.started = False  # task_start is journaled: from here on the reconciler sees this run
        self.branch, self.stop = f"orch/{feature}/task-{n}", None  # stop: the Halt a draft PR ends in, raised once it is posted
        self.work = STATE / "work" / journal.path.stem
        self.base_wt, self.task_wt, self.reports = self.work / "base", self.work / "task", self.work / "reports"  # reports: the Foreman's own files, never mounted
        self.outbox, self.inputs = self.work / "outbox", self.work / "inputs"  # outbox/<dispatch>: the agent's one writable report dir; inputs: read-only for the reviewer
        self.gatesdir = self.work / "gates"  # gates/<n>: the export one gate container checks; never mounted into an agent's box
        self.base = self.head = self.round0 = None
        self.passlist = f".specs/features/{feature}/done.md"  # the pass list as committed in round 0; the worker may not edit it
        self.round, self.dispatches, self.outputs = 0, 0, []
        self.templates = {p.stem: p.read_text() for p in (Path(__file__).parent / "prompts").glob("*.md")}  # read once
        self.inv, self.adm = None, {}
        self.done = self.last_report = self.feedback = self.tier_text = ""
        self.rows, self.complexity, self.cost, self.reported = [], None, 0.0, 0
        self.review_wt, self.runs = self.work / "review", STATE / "runs" / journal.path.stem  # runs/<id>: what a success keeps

    def git(self, *args, errors=None):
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
                "work": sorted(p.name for p in self.work.iterdir()), "task": run(self.task_wt, "status", "--porcelain", adm=task)}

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
            raise Halt(1, f"{path} missing at base {self.base[:9]}", kind="decision")
        return r.stdout

    def setup(self):
        self.journal.write("run_setup", **run_setup(self.cfg))
        self.check_remote()
        self.base = _git(self.sandbox, "rev-parse", "HEAD").stdout.strip()
        for d in (self.reports, self.outbox, self.inputs, self.gatesdir):
            d.mkdir(parents=True)
        for wt in (self.base_wt, self.task_wt):
            r = _git(self.sandbox, "worktree", "add", "--detach", str(wt), self.base)
            adm = _git(wt, "rev-parse", "--absolute-git-dir").stdout.strip() if not r.returncode else ""
            self.adm[wt.name] = adm
            head = _git(wt, "rev-parse", "HEAD", adm=adm).stdout.strip() if adm else None
            if head != self.base:
                raise Halt(1, f"cannot create a worktree at the base: {r.stderr.strip() or head}", kind="infra")
        self.head = self.base
        self.inv = {"gitdir": self.gitstate(), "refs": _git(self.sandbox, "for-each-ref").stdout,
                    "sandbox": _git(self.sandbox, "status", "--porcelain", "--ignored").stdout, "base": _manifest(self.base_wt),
                    "taskgit": self.taskgit(), "work": ["base", "gates", "inputs", "outbox", "reports", "task"]}
        self.mark_start()

    def mark_start(self):
        """The run's first journal line, once. Platform mode writes it in claim(), right after the claim write: a run that escalates after
        that must be one the reconciler sees, or a label removed by anyone would send the next run to a fresh start."""
        if not self.started:
            self.started = True
            self.journal.write("task_start", feature=self.feature, n=self.n, base=_git(self.sandbox, "rev-parse", "HEAD").stdout.strip(),
                               work=str(self.work), repo=self.plat and self.plat.repo,
                               pid=os.getpid(), lstart=proc_start(os.getpid()))  # the start time tells a reused PID from this run (resume rows 11, 12)

    def spec(self):
        base = f".specs/features/{self.feature}"
        return "\n".join(f"### {base}/{f}\n{self.at_base(f'{base}/{f}')}" for f in ("requirements.md", "design.md", "tasks.md"))

    def task_line(self):
        tasks = self.at_base(f".specs/features/{self.feature}/tasks.md")
        return next(item for n, _, item in task_items(tasks) if n == self.n)

    def dispatch(self, role, template, name, cwd, **fields):
        """One agent run with the checks around it; returns the report text. Escalates on every misbehaviour, except that a clear network
        error (NET_ERROR in its logs) gets one more run under a new name: its own prompt, outbox and logs, counted and costed as a dispatch."""
        try:
            return self.dispatch_once(role, template, name, cwd, **fields)
        except Halt as h:
            if not getattr(h, "network", False):
                raise
        self.journal.write("dispatch_retry", role=role, dispatch=name, reason="network error")
        time.sleep(float(os.environ.get("SPECTER_RETRY_WAIT_S", RETRY_WAIT_S)))
        return self.dispatch_once(role, template, f"{name}-retry", cwd, **fields)

    def dispatch_once(self, role, template, name, cwd, **fields):
        if stop_requested():
            raise Halt(3, "STOP file present")
        if self.dispatches >= self.cfg["max_dispatches"]:
            raise Halt(1, f"max_dispatches ({self.cfg['max_dispatches']}) reached", kind="decision")
        brief = self.at_base(f".specs/kit/roles/{role}.md")
        prompt, logs = self.reports / f"{name}.prompt.md", self.reports / f"{name}.md"
        outbox = self.outbox / name
        try:
            outbox.mkdir()  # fresh and empty for this dispatch: nothing the box left earlier can pose as its report
        except OSError as e:
            raise Halt(1, f"outbox {outbox.name} cannot be created fresh ({e.strerror}): a report may have been planted", kind="tripwire")
        report = outbox / "report.md"
        cwd = cwd or outbox
        values = {**fields, "shell": SHELL_BOX if self.cfg["runtime"] == "container" else SHELL_HOST, "role": brief, "report": str(report), "task": self.task_line(), "spec": self.spec()}
        text = self.templates[template]
        prompt.write_text(re.sub(r"\{(\w+)\}", lambda m: values.get(m.group(1), m.group(0)), text))  # one pass: no re-expansion
        before = self.snapshot()
        self.dispatches += 1
        try:
            res = run_role(role, self.cfg["runners"][role], prompt, cwd, report, self.cfg["timeout_s"], self.journal, box=self.box(role, name, cwd), logbase=logs)
        except (Halt, Stop):
            raise
        except Exception as e:  # dispatch_failed is already journaled by run_role
            raise Halt(1, f"dispatch failed ({role}): {e}", kind="infra")
        self.usage(role, logs)
        after = self.verify(role)
        if role == "reviewer" and after["task"] != before["task"]:
            raise Halt(1, "worker changed something outside its worktree (reviewer: task worktree)", kind="tripwire")
        if res["timed_out"]:
            raise Halt(1, f"timeout after {self.cfg['timeout_s']}s ({role})", kind="infra")
        if res["rc"] != 0 or not res["report_exists"]:
            h = Halt(1, f"{role} exited {res['rc']} " + ("" if res["report_exists"] else "without a report"), kind="infra")
            h.network = res["rc"] != 0 and any(NET_ERROR.search(tail_text(f"{logs}.{e}", 4000)) for e in ("stdout", "stderr"))
            raise h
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
        f, tools = read_stdout(report)
        self.journal.write("tools", role=role, dispatch=Path(report).stem, **tools)
        if f:
            self.journal.write("usage", role=role, **f)
        if "total_cost_usd" in f:
            self.cost += f["total_cost_usd"]
            self.reported += 1

    def keep(self):
        """Each dispatch's prompt, stdout, stderr and report, and the gate outputs, into runs/<id>/dispatch/ (each capped at KEEP_MAX),
        so the evidence outlives the work dir on every outcome. A file that cannot be read safely is skipped. A `.stdout` keeps its
        tail (the last tool calls and the result line), everything else its head.
        shortcut: runs/*/dispatch is never pruned (up to ~50 MB a run), upgrade when runs/ passes a few GB or batches run unattended"""
        dest = self.runs / "dispatch"
        files = [(p, p.name) for p in sorted(self.reports.glob("*"))]
        files += [(d / "report.md", f"{d.name}.report.md") for d in sorted(self.outbox.glob("*")) if not d.is_symlink()]
        for src, name in files:
            try:
                with _open_regular(src) as f:
                    size = os.fstat(f.fileno()).st_size
                    if name.endswith(".stdout") and size > KEEP_MAX:
                        f.seek(size - KEEP_MAX)
                        body = f"[specter-run: cut, kept the last {KEEP_MAX} bytes]\n".encode() + f.read(KEEP_MAX)
                    else:
                        body = f.read(KEEP_MAX + 1)
                        body = body[:KEEP_MAX] + (f"\n[specter-run: cut at {KEEP_MAX} bytes]\n".encode() if len(body) > KEEP_MAX else b"")
                dest.mkdir(parents=True, exist_ok=True)
                (dest / name).write_bytes(body)
            except OSError:
                continue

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
            raise Halt(1, f"environment: preflight failed (output in {out.name})", kind="preflight")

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

    def commit(self, message):
        nested = self.nested_repos()  # before any git call that could recurse into one
        if nested:
            raise Halt(1, "nested repository planted in the task worktree: " + ", ".join(nested[:5]), kind="tripwire")
        self.verify("before commit")
        self.git("add", "-A")
        self.git(*IDENT, "commit", "-q", "--allow-empty", "-m", message)
        self.head = self.git("rev-parse", "HEAD").strip()
        self.git("clean", "-ffdxq")  # what the commit left out (ignored or nested-repo plants) must not reach a gate or a later step
        self.journal.write("commit", round=self.round, message=message, head=self.head)

    def changed(self, since):
        return [f for f in self.git("diff", "--no-renames", "--no-ext-diff", "--no-textconv", "--ignore-submodules=none", "--name-only", "-z",
                                    f"{since}..{self.head}").split("\0") if f]

    def guarded(self, files):
        """The subset of files (repo-relative) that the base's tiers.py plus GUARD_EXTRA guard, via an isolated child; Halt when it cannot run."""
        scripts = self.base_wt / ".specs/kit/scripts"
        if not (scripts / "tiers.py").is_file():
            raise Halt(1, ".specs/kit/scripts/tiers.py missing at base", kind="decision")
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
            raise Halt(1, "trust check failed to run: " + (r.stderr.strip().splitlines() or ["no output"])[-1] if r else "trust check failed to run", kind="infra")
        return hits

    def check_gates(self):
        """Fail closed on Gates rows this runtime cannot run safely (gatebox.refusal), before any dispatch."""
        cmds = gatebox.rows(self.at_base(".specs/steering/spec-rules.md"))
        if not cmds:
            raise Halt(1, "gates: no Gate/Command table with a command at base", kind="decision")
        why = gatebox.refusal(cmds, self.cfg["runtime"] == "container", self.guarded)
        if why:
            raise Halt(1, why, kind="decision")

    def trust_check(self):
        self.verify("before trust check")
        raw = self.git("diff", "--raw", "--no-renames", "--ignore-submodules=none", "-z", f"{self.base}..{self.head}").split("\0")
        links = [path for meta, path in zip(raw[::2], raw[1::2]) if meta.split()[1:2] in (["120000"], ["160000"])]
        if links:  # a gate or a host step could follow a symlink out of the worktree, or recurse into a gitlink's repo
            raise Halt(1, "symlink or gitlink added or changed in the committed diff: " + ", ".join(sorted(links)), kind="tripwire")
        files = [f for f in self.changed(self.base) if f != self.passlist]
        hits = self.guarded(files)
        hits += [f for f in self.changed(self.round0) if f == self.passlist]
        self.journal.write("trust_check", files=len(files), guarded=hits)
        if hits:
            raise Halt(1, "trust path touched: " + ", ".join(sorted(hits)), kind="tripwire")

    def gates(self):
        out = self.reports / f"gate-{len(self.outputs)}.out"
        env = self.gates_env()
        if self.cfg["runtime"] == "container":
            rc = self.gate_container(out, env)
        else:
            rc = self.gates_host(out, env)
        self.outputs.append(out)  # a timed-out run's output is evidence too
        if rc is None:
            raise Halt(1, f"gates timed out after {self.cfg['timeout_s']}s", kind="gate-limit")
        self.verify("gates")  # gate commands run worker code: they may not touch the base, the sandbox or any ref either
        self.journal.write("gate", rc=rc, round=self.round, output=str(out))
        fault = rc and env_fault(out.read_text(errors="replace"))
        if fault:  # agent-written output: quoted, stripped of control characters and capped, so it reads as evidence and not as our verdict
            line = escalation.clean(fault, 200)
            raise Halt(1, f"environment (gate output, quoted): {line!r} ({out.name})", kind="docker")
        if rc == -signal.SIGXFSZ:
            raise Halt(1, f"gate output over {gatebox.OUT_MAX} bytes ({out.name})", kind="gate-limit")
        if rc not in (0, 1):
            raise Halt(1, f"gates exited {rc} (neither green nor red)", kind="unexpected")
        if rc == 0:  # a green gates.py prints no gate output, so a second block or text after the verdict came from elsewhere
            lines = out.read_text(errors="replace").rstrip().splitlines()
            if sum(l == "### Gates" for l in lines) != 1 or not lines[-1].startswith("- verdict: "):
                raise Halt(1, f"green gate output must end in exactly one Gates block ({out.name})", kind="tripwire")
        return rc

    def gate_container(self, out, env):
        """The Gates in a throwaway container on a fresh export of the head (gatebox); None on timeout."""
        c, n = self.cfg, len(self.outputs)
        dest = self.gatesdir / str(n)
        try:
            gatebox.export(self.sandbox, self.head, dest)
            name = f"specter-{self.journal.path.stem}-gates-{n}"
            cmd = gatebox.argv(name, c["gate_image"] or c["box_image"], c["box_memory"], c["box_cpus"], self.base_wt, dest, c["timeout_s"])
            rc = gatebox.run(cmd, name, out, dest, c["timeout_s"], env)
            used = gatebox.disk_use(dest)
            if used > gatebox.EXPORT_MAX:  # after the run: a gate filled the host disk through the export's rw mount
                shutil.rmtree(dest, ignore_errors=True)
                raise RuntimeError(f"the export grew to {used} bytes (cap {gatebox.EXPORT_MAX}); removed")
            return rc
        except (OSError, RuntimeError) as e:
            if out.exists():
                self.outputs.append(out)
            raise Halt(1, f"gate container: {e}", kind="gate-limit" if "export grew" in str(e) else "infra")

    def gates_host(self, out, env):
        """gates.py from the base (trusted) against the task worktree, on the host; None on timeout."""
        cmd = [sys.executable, "-I", "-B", str(self.base_wt / ".specs/kit/scripts/gates.py"), "--specs", str(self.task_wt / ".specs"),
               "--file", str(self.base_wt / ".specs/steering/spec-rules.md")]
        with open(out, "w") as f:
            # shortcut: bound before __init__ spawns, but a handler can still run between the fork and the pid store (orphaning the
            # gates), upgrade with a deferring signal handler or the container runtime
            p = subprocess.Popen.__new__(subprocess.Popen)
            try:
                p.__init__(cmd, cwd=self.task_wt, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, env=env, start_new_session=True)
                return p.wait(timeout=self.cfg["timeout_s"])
            except subprocess.TimeoutExpired:
                return None
            finally:
                if getattr(p, "pid", None) and p.returncode is None:  # spawned and not yet reaped
                    _killpg(p.pid, signal.SIGKILL)  # stragglers too, also on interrupt
                    p.wait()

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
            raise Halt(1, f"{script} failed to run: {e}", kind="infra")
        self.verify(script)
        self.journal.write("kit", script=script, rc=r.returncode)
        return r

    def tier(self):
        rng = f"{self.base}...{self.head}"
        j, t = (self.kit("tiers.py", "--specs", ".specs", "--range", rng, *a) for a in (("--json",), ()))
        if j is None:
            raise Halt(1, ".specs/kit/scripts/tiers.py missing at base", kind="decision")
        try:
            data = json.loads(j.stdout)
        except ValueError:
            data = None
        self.journal.write("tier", rc=j.returncode, tier=data)
        if j.returncode or t.returncode:
            raise Halt(1, f"tiers.py exited {j.returncode or t.returncode}: " + (j.stderr.strip() or t.stderr.strip())[-200:], kind="infra")
        self.tier_text = t.stdout.strip()
        want, have = (data or {}).get("reviewer"), FAMILY_TIER.get(self.cfg["runners"]["reviewer"]["model"].split("-")[1])
        # an unknown family or label proceeds: no tier is claimed, and ready.py still warns
        if TIER_RANK.get(have, 9) < TIER_RANK.get(want, -1):  # guard: ORCH_SELFTEST_ONLY=o5
            raise Halt(1, f"reviewer model is {have} but the label asks for {want}: configure a deeper runners.reviewer.model", kind="decision")

    def screened(self, name):
        """The last report for the reviewer: the lines kit/scripts/scan_text.py flags, after the base's allow-list, masked, or a
        one-line note past MASK_MAX of them, and every text the allow-list clears replaced by KNOWN, so an allowed match never
        reaches the reviewer in the worker's words. Halts as a decision when the scanner does not load: no screen, no review.
        Masking removes flagged phrases only: against an instruction no phrase matches, the reviewer treats the report as
        data and the Foreman parses its verdict."""
        from scan import load
        scan, rel = load(), ".specs/steering/scan-allow.txt"
        if scan is None:
            raise Halt(1, NOSCAN, kind="decision")
        r = _git(self.sandbox, "show", f"{self.base}:{rel}")  # a non-UTF-8 file raises in _git: an "internal error" halt, fails closed
        try:
            allowed = scan.parse_allow(r.stdout) if r.returncode == 0 else []
        except re.error as e:
            raise Halt(1, f"{rel} at base has a bad re: line: {e}", kind="decision")
        except ValueError as e:  # a literal under scan_text.ALLOW_MIN characters
            raise Halt(1, f"{rel} at base: {e}", kind="decision")
        bad = {n for first, _, _, last in scan.scan(self.last_report, allowed) for n in range(first, last + 1)}
        # redact() keeps every "\n", and the text is NFKC as the phrase pass reads it; split on "\n" only: scan_text numbers lines
        # by "\n", splitlines() would also split on \r, \x85 and U+2028
        lines = scan.redact(self.last_report, allowed, KNOWN).split("\n")
        out = [MASK if i in bad else line for i, line in enumerate(lines, 1)]
        # the reviewer reads the delivered (NFKC) text, which the checks above never saw as such: a fullwidth "<!--" arrives as a
        # real one. Scan it as delivered, with no allow-list, and mask what it flags too
        late = {n for first, _, _, last in scan.scan("\n".join(out), []) for n in range(first, last + 1)}
        hit = bad | late  # one decision, one journal event, so report_table.py counts each review once
        if len(hit) > MASK_MAX:
            self.journal.write("withheld", file=name, lines=len(hit), reason="scan_text.py flags the implementer's report")
            return "Withheld: kit/scripts/scan_text.py flags this report; judge the patch alone.\n"
        if hit:
            self.journal.write("masked", file=name, lines=len(hit))
        return "\n".join(MASK if i in hit else line for i, line in enumerate(out, 1))

    def review(self):
        """Tier label, then the reviewer in a fresh detached worktree of the head. True when no complete blocker is left."""
        self.tier()
        self.verify("before review")
        if self.review_wt.exists():
            _git(self.sandbox, "worktree", "remove", "--force", str(self.review_wt))
        r = _git(self.sandbox, "worktree", "add", "--detach", str(self.review_wt), self.head)
        adm = _git(self.review_wt, "rev-parse", "--absolute-git-dir").stdout.strip() if not r.returncode else ""
        if not adm:
            raise Halt(1, f"cannot create the reviewer worktree: {r.stderr.strip()}", kind="infra")
        self.inv["gitdir"], self.inv["work"] = self.gitstate(), sorted(p.name for p in self.work.iterdir())  # our own worktree add
        patch = self.inputs / f"review-{self.round}.patch"
        patch.write_text(self.git("diff", "--no-renames", "--no-ext-diff", "--no-textconv", f"{self.base}..{self.head}"))
        genreport = self.inputs / f"review-{self.round}.report.md"  # last_report came through read_report: regular file, capped
        genreport.write_text(self.screened(genreport.name))
        text = self.dispatch("reviewer", "reviewer", f"review-{self.round}", self.review_wt, base=self.base, basewt=str(self.base_wt), patch=str(patch),
                             genreport=str(genreport), author=ROUNDS[self.round][0], passlist=self.done)
        st = _git(self.review_wt, "status", "--porcelain", "--ignored", adm=adm)
        if st.returncode or st.stdout.strip():
            raise Halt(1, "reviewer edited code", kind="tripwire")
        self.complexity, rows = parse_review(text)
        self.rows = [line for line, _ in rows]
        for line, c in rows:  # fails closed, as ready.py does: a blocker with a cell missing is never an advisory
            if c[0] == "blocker" and not all(c[1:]):
                raise Halt(1, f"incomplete review: blocker row needs Location, Evidence, Trigger, Consequence and Fix: {line[:80]}", kind="review-shape")
        complete = lambda c: c[0] == "blocker"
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
        """pr.md in the kit's block order, ready.py's verdict appended, screened whole by pr_text: the one text a later post step
        reads. Nothing is pushed unless ready.py says ready."""
        rng, pr = f"{self.base}...{self.head}", self.runs / "pr.md"
        m = re.search(r"^### Behaviour[ \t]*\n(.*?)(?=^### |\Z)", self.last_report, re.M | re.S)
        behaviour = "\n".join(l for l in (m.group(1).splitlines() if m else []) if l.startswith("- "))  # bullets only: no free prose in the PR text
        sd = self.kit("sort_diff.py", "--specs", ".specs", "--range", rng)
        if sd is not None and sd.returncode:
            raise Halt(1, f"sort_diff.py exited {sd.returncode}: {sd.stderr.strip()[-200:]}", kind="infra")
        gates = list(re.finditer(r"^### Gates\n", self.outputs[-1].read_text(), re.M))
        if not gates:
            raise Halt(1, "the last gate output has no ### Gates block", kind="tripwire")
        gate_block = gates_text(self.outputs[-1].read_text()[gates[-1].start():].strip())
        runners = self.cfg["runners"]
        rt = FAMILY_TIER.get(runners["reviewer"]["model"].split("-")[1], "")
        review = [f"### Review\n- implementer: {runners['generator']['model']}\n- reviewer: {runners['reviewer']['model']}{f' ({rt})' if rt else ''}\n"
                  f"- rules: {self.base}\n- reviewed at: {self.head}\n- rounds: {self.round}"]  # review() read self.head
        if self.complexity:
            review.append(f"- complexity: {self.complexity}")
        review += [HEADER, "|---|---|---|---|---|---|", *self.rows]
        blocks = ["### Behaviour\n" + (behaviour or "- Visible change: unknown"),
                  sd.stdout.strip() if sd is not None else "### Where to look\nsort_diff.py not at base",
                  gate_block, self.tier_text, "\n".join(review)]
        self.runs.mkdir(parents=True, exist_ok=True)
        body, withheld = pr_text("\n\n".join(blocks) + "\n")
        pr.write_text(body)  # ready.py judges the screened text, the one that is posted
        rd = self.kit("ready.py", "--range", rng, "--pr", str(pr))
        if rd is None:
            raise Halt(1, ".specs/kit/scripts/ready.py missing at base", kind="decision")
        text, more = pr_text(body + "\n" + rd.stdout.strip() + "\n")  # ready.py's block quotes file names too
        pr.write_text(text)
        self.journal.write("pr", path=str(pr), ready_rc=rd.returncode, withheld=withheld + more)
        if not behaviour:
            self.stop = Halt(1, "the generator's report has no ### Behaviour section (pr.md written" + ("" if self.plat else ", nothing pushed") + ")", kind="decision")
        elif rd.returncode:
            v = re.search(r"^- verdict: (.*)$", rd.stdout, re.M)
            self.stop = Halt(1, ("not ready: " if rd.returncode == 1 else f"ready.py exited {rd.returncode}: ") + (v.group(1) if v else rd.stdout.strip()[-200:] or rd.stderr.strip()[-200:]), kind="decision")
        if self.stop and (not self.plat or rd.returncode > 1):  # platform mode posts a draft for not ready; anything else, and offline, stops before a push
            raise self.stop

    def check_remote(self):
        """<sandbox>.git must be absent or the bare repo this orchestrator made (marker in `description`), and never a remote of the sandbox."""
        remote = self.sandbox.with_name(self.sandbox.name + ".git")
        for line in _git(self.sandbox, "config", "--get-regexp", r"^remote\..*\.(push)?url$").stdout.splitlines():  # a pushurl wins for pushes
            key, _, url = line.partition(" ")
            if (self.sandbox / url.removeprefix("file://")).resolve() == remote.resolve():
                raise Halt(1, f"{remote} is the sandbox's {key}: refusing to push into it", kind="decision")
        rewrites = _git(self.sandbox, "config", "--get-regexp", r"^url\..*\.(push)?insteadof$").stdout.split()
        if rewrites:  # a rewrite can send the push to another repo; shortcut: any rewrite halts, upgrade to a prefix match if operators need them
            raise Halt(1, f"sandbox config rewrites URLs ({rewrites[0]}): refusing to push, remove it or use another sandbox", kind="decision")
        desc = remote / "description"
        if remote.exists() and not (desc.is_file() and desc.read_text().strip() == REMOTE_MARK):
            raise Halt(1, f"{remote} exists and was not made by specter: move it or use another sandbox path", kind="decision")
        return remote

    def tripwire(self):
        """Nothing leaves in the pushed commits that must not: every commit's patch, not the net diff (a secret removed in a later round
        is still in the history), --text so a `* -diff` line cannot hide a file, no filters."""
        from scan import leak
        diff = self.git("log", "-p", "--format=", "--text", "--no-ext-diff", "--no-textconv", f"{self.base}..{self.head}", errors="replace")
        values = {"the box token": os.environ.get(BOX_TOKEN), "the platform token": self.plat.token(), "the home path": os.environ.get("HOME")}
        for role, r in self.cfg["runners"].items():  # whatever a runner is handed is a secret too
            values.update({f"{role}'s {k}": os.environ.get(k) for k in r.get("env_pass", [])})
        what = leak(diff, values)
        if what:  # guard: ORCH_SELFTEST_ONLY=o14
            raise Halt(1, f"the diff holds {what}: nothing was pushed", kind="tripwire")

    def push_platform(self):
        """The branch to the platform remote, then the PR from the screened pr.md plus the marker (a draft when not ready)."""
        self.verify("before push")
        self.tripwire()
        r = _git(self.sandbox, "branch", self.branch, self.head)
        try:
            # a refused push earlier left this branch local: it is reset to this head, but one the remote holds is never forced
            if r.returncode and self.plat.remote_sha(f"refs/heads/{self.branch}") is not None:  # guard: ORCH_SELFTEST_ONLY=o17 O17_CASE=q
                raise Halt(1, f"git branch {self.branch} failed: {r.stderr.strip()}", kind="infra")
            if r.returncode:
                r = _git(self.sandbox, "branch", "-f", self.branch, self.head)
            if r.returncode:
                raise Halt(1, f"git branch {self.branch} failed: {r.stderr.strip()}", kind="infra")
            self.plat.push(self.sandbox, self.branch)
        except PlatformError as e:
            raise Halt(1, str(e), kind="infra")
        self.journal.write("pushed", branch=self.branch, repo=self.plat.repo, head=self.head, draft=bool(self.stop), reason=self.stop and self.stop.reason)
        self.open_pr()

    def open_pr(self):
        """The PR from the kept pr.md plus the marker (a draft when self.stop is set); a rerun after a failed create calls this too."""
        body = self.body((f"**Not ready:** {self.stop.reason}\n\n" if self.stop else "") + (self.runs / "pr.md").read_text())
        file = self.runs / "pr-body.md"
        file.write_text(body + f"\n<!-- specter:bot obj=pr task={self.feature}/{self.n} head={self.head} -->\n")
        # shortcut: the PR base and the remote tip checked at start are both `main`; upgrade when a sandbox's default branch differs
        r = self.plat.gh("pr", "create", "--head", self.branch, "--base", "main", "--title", f"orch: {self.feature} task {self.n}", "--body-file", str(file),
                         *(["--draft"] if self.stop else []))
        if r.returncode:
            raise Halt(1, f"gh pr create failed after the push (exit {r.returncode}): {r.stderr.strip()[-200:]}", kind="infra")
        self.pr_url = r.stdout.strip()
        self.journal.write("pr_opened", feature=self.feature, n=self.n, repo=self.plat.repo, branch=self.branch, draft=bool(self.stop), url=self.pr_url)
        self.opened()

    def opened(self):
        """What follows an open PR: its number, the plan row and the follow-up issue."""
        num = re.search(r"/pull/(\d+)$", self.pr_url)
        if not num:
            raise Halt(1, "gh pr create printed no pull request URL", kind="infra")
        self.pr_number = int(num[1])
        self.soft_row(f"PR opened: {self.pr_url}")
        try:
            self.follow = self.follow_up()
        except PlatformError as e:
            raise Halt(1, f"{e} (the PR is open: {self.pr_url})", kind="infra")

    def body(self, text):
        """What is posted: screened, the home path read ~, cut under the platform's limit. The marker is added after, by the adapter."""
        text = pr_text(text)[0]
        if len(text) <= BODY_MAX:
            return text
        return text[:max(text.rfind("\n", 0, BODY_MAX), 0) or BODY_MAX] + "\n\n[cut: over the platform's body limit]"  # at a line end: never half a table row

    def plan_row(self, state):
        """This task's row in the feature's one plan comment on the plan issue (the claim): created if absent, else edited in place.
        The issue's body is never touched."""
        key, plat = f"task={self.feature}", self.plat
        found = plat.find_comment(plat.issue, "plan", key)
        rows = {int(m[1]): m[0] for m in re.finditer(r"^- task (\d+): .*$", found["body"], re.M)} if found else {}
        rows[self.n] = f"- task {self.n}: {state} (run {self.journal.path.stem})"
        plat.post_comment(plat.issue, "plan", key, self.body(f"### Plan: {self.feature}\n\n" + "\n".join(rows[k] for k in sorted(rows))), found)

    def claim(self):
        try:
            self.plan_row("claimed")
        except PlatformError as e:
            raise Halt(1, str(e), kind="infra")  # no task_start yet: a failed claim is no run the reconciler holds, and posts nothing
        self.claimed = True
        self.mark_start()  # right after the claim write, so any later escalation belongs to a run the reconciler sees

    def follow_up(self):
        """One issue per PR from advisories.md (screened like the PR text), linked by a PR comment; the issue's URL, or None."""
        adv = self.runs / "advisories.md"
        if not adv.exists():
            return None
        key, plat = f"task={self.feature}/{self.n} head={self.head}", self.plat
        found = plat.find_issue(FOLLOW_UP, "follow-up", key)
        url = found["html_url"] if found else plat.create_issue(f"follow-up: {self.feature} task {self.n}", self.body(
            f"Advisories from the review of {self.branch} at {self.head}.\n\n" + adv.read_text()), FOLLOW_UP, "follow-up", key)
        if not plat.find_comment(self.pr_number, "follow-up", key):
            plat.post_comment(self.pr_number, "follow-up", key, self.body(f"Follow-up issue for this PR's advisories: {url}"))
        return url

    def post_escalation(self, h, cost, src, category):
        """The escalation on the draft PR (label and comment), or as a bot issue when there is no PR; one per run. A failure here
        leaves the exit at 1 and escalation.md in place; a rerun finds the marker and posts what is missing."""
        try:
            self.publish(self.journal.path.stem, self.body(escalation.post_text(self.feature, self.n, h.reason, h.kind, self.round, self.dispatches, cost,
                                                                                self.sandbox, src, self.outputs, report=self.last_report)), category)
        except Stop:  # STOP or specter:stop outranks the post: the caller exits 3
            raise
        except Exception as e:  # noqa: BLE001 - Stop is re-raised above; any other failure of the post is journaled, the escalation stands
            self.journal.write("escalation_post_failed", error=f"{type(e).__name__}: {str(e)[:200]}")
            # GitHub must not keep saying "claimed": a second, soft write; it may fail too, escalation.md and the journal stand. A Stop passes through.
            try:
                self.soft_row(f"escalated (post failed: {escalation.ends(str(e), 80)}), rerun posts it")
            except Stop:
                raise
            except Exception as e2:  # noqa: BLE001 - a hung gh (TimeoutExpired) must not skip the kept work dir, the board and the escalated line
                self.journal.write("plan_row_failed", error=f"{type(e2).__name__}: {str(e2)[:200]}")

    def publish(self, run_id, body, category):
        """The escalation of run run_id: the label and a marked comment on the PR, or a labelled bot issue when there is none; the plan row."""
        key, plat = f"task={self.feature}/{self.n} run={run_id}", self.plat
        if self.pr_number:
            plat.add_label(self.pr_number, ESCALATED)
            if not plat.find_comment(self.pr_number, "escalation", key):
                plat.post_comment(self.pr_number, "escalation", key, body)
        elif not plat.find_issue(ESCALATED, "escalation", key):
            plat.create_issue(f"escalated: {self.feature} task {self.n}", body, ESCALATED, "escalation", key)
        self.plan_row(f"escalated ({category})")

    def repost(self, d):
        """Resume rows 2, 6, 13: post the escalation the platform never got, from the kept escalation.md without its Paths section."""
        md = STATE / "work" / d["run"] / "escalation.md"
        try:
            text = md.read_text(errors="replace")
        except OSError:
            raise Halt(1, f"the kept {md.name} of run {d['run']} is gone: post the escalation by hand", kind="infra")
        self.pr_number = d["pr"]
        self.publish(d["run"], self.body(re.split(r"^## Paths$", text, maxsplit=1, flags=re.M)[0]), d.get("category") or "unexpected state")
        print(f"escalated: {d['msg']}; posted from {md.name}")
        return 1

    def recover(self, d):
        """Resume rows 3 and 4: the branch is pushed, so the PR is created from the kept pr.md (3) or the bot's own PR adopted (4); the follow-up
        and the plan row finish; a draft (not ready) goes on to its escalation, as the first run would have. Exit 0, or the Halt."""
        run_id, push = d["push"]
        self.runs, self.head = STATE / "runs" / run_id, push["head"]
        self.stop = Halt(1, push["reason"], kind="decision") if push.get("draft") and push.get("reason") else None
        self.claim()
        if d["act"] == "create_pr":
            if not (self.runs / "pr.md").is_file():
                raise Halt(1, f"the kept {self.runs / 'pr.md'} is gone: open the PR by hand", kind="infra")
            self.open_pr()
        else:
            self.pr_url = d["pr"]["url"]
            self.journal.write("pr_adopted", feature=self.feature, n=self.n, repo=self.plat.repo, number=d["pr"]["number"])
            self.opened()
        if self.stop:
            raise self.stop
        self.finish()
        print(f"{self.branch}: PR {self.pr_url} {'opened from the kept pr.md' if d['act'] == 'create_pr' else 'adopted'}; nothing dispatched")
        return 0

    def soft_row(self, state):
        """plan_row for a status display: a failure is a journal line, never an escalation of what is already posted."""
        try:
            self.plan_row(state)
        except PlatformError as e:
            self.journal.write("plan_row_failed", error=str(e))

    def finish(self):
        self.soft_row(f"in review: {self.pr_url}" + (f", follow-up {self.follow}" if self.follow else ""))

    def push(self):
        """Branch orch/<feature>/task-<n> into <sandbox>.git, a local bare remote made here if absent. Only that ref goes."""
        if self.plat:
            return self.push_platform()
        branch, remote = self.branch, self.check_remote()
        self.verify("before push")
        if not remote.exists():
            r = _git(self.sandbox.parent, "init", "--bare", "-q", str(remote))
            if r.returncode:
                raise Halt(1, f"git init failed: {r.stderr.strip()}", kind="infra")
            try:
                (remote / "description").write_text(REMOTE_MARK + "\n")
            except OSError as e:
                raise Halt(1, f"cannot mark {remote}: {e}", kind="infra")
        # receive-pack runs the remote's hooks whatever the client's hooksPath says: the flag turns them off there
        refspec = f"refs/heads/{branch}:refs/heads/{branch}"
        for args in (("branch", branch, self.head), ("push", "-q", "--no-follow-tags", "--receive-pack=git -c core.hooksPath=/dev/null receive-pack", str(remote), refspec)):
            r = _git(self.sandbox, *args)
            if r.returncode:
                raise Halt(1, f"git {args[0]} failed: {r.stderr.strip()}", kind="infra")
        self.journal.write("pushed", branch=branch, remote=str(remote), head=self.head)

    def to_green(self):
        """Setup, pass list, then rounds of one counter until the gates are green and the review leaves no complete blocker."""
        self.setup()
        self.preflight()
        self.check_gates()
        self.done = self.dispatch("reviewer", "passlist", "passlist", None).strip()
        if not re.search(r"^\s*\d+[.)]\s+\S", self.done, re.M):
            raise Halt(1, "vague acceptance: the pass list is empty or not a numbered list", kind="decision")
        (self.task_wt / self.passlist).write_text(self.done + "\n")
        self.commit("round 0: pass list")
        self.round0 = self.head
        while True:
            role, template = ROUNDS[self.round]
            diff = self.git("diff", "--no-renames", "--no-ext-diff", "--no-textconv", f"{self.base}..{self.head}", errors="replace") \
                if role == "planner" else ""
            raw = diff.encode()
            if len(raw) > DIFF_MAX:
                diff = raw[:DIFF_MAX].decode(errors="ignore") + f"\n[diff cut at {DIFF_MAX} bytes]"
            outputs = "\n\n".join([tail_text(p, GATE_OUT_MAX) for p in self.outputs[-1:]] + [self.feedback] * bool(self.feedback)) or "(none)"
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
                raise Halt(1, f"{why} after {self.round} fix rounds", kind="gates" if why == "gates still red" else "review")
            self.round += 1  # the shared counter: gate failures and review blockers both spend a fix round


def gates_text(block):
    """The ### Gates block for pr.md: a passing row's quoted last line that kit/scripts/scan_text.py flags reads
    (agent-directed text withheld), and every one reads <text withheld: scan_text.py did not load> when it does not load.
    No allow-list: PR text reaches review bots, and an allowed clause still addresses an agent."""
    from scan import WITHHELD, load
    scan = load()
    hide = lambda t: "<text withheld: scan_text.py did not load>" if scan is None else WITHHELD if scan.scan(t, []) else t
    quoted = lambda m: m.group(1) + hide(m.group(2)) + ")"
    return re.sub(r"^(- .*?: pass \()(.*)\)$", quoted, block, flags=re.M)


def pr_text(text):
    """scan.pr_text, halting as a decision when the scanner does not load: no screen, no PR text."""
    from scan import pr_text as screen
    out = screen(text)
    if out is None:
        raise Halt(1, NOSCAN, kind="decision")
    from scan import tilde
    return tilde(out[0], os.environ.get("HOME", "")), out[1]  # after the screen: the posted text never names the operator's home


def parse_review(text):
    """(complexity or None, [(row line, 6 cells)]) of the verdict table in a review report; Halt on no table, a short
    row or an unknown severity. Cells split on unescaped `|` only, as gates.split_row does; `\\|` stays as written."""
    lines = text.splitlines()
    heads = [i for i, l in enumerate(lines) if " ".join(l.split()) == HEADER]
    if not heads:
        raise Halt(1, f"the reviewer's report has no verdict table (header {HEADER})", kind="review-shape")
    if len(heads) > 1:
        raise Halt(1, "malformed review: the verdict table header appears more than once", kind="review-shape")
    start = heads[0]
    rows = []
    for line in lines[start + 1:]:
        if not line.strip().startswith("|"):
            break
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        if "-" in line and set("".join(cells)) <= set("-: "):
            continue  # the |---| separator
        if len(cells) != 6:
            raise Halt(1, f"the reviewer's verdict row has {len(cells)} cells, not 6: {line.strip()[:80]}", kind="review-shape")
        cells[0] = cells[0].strip("_*` ").lower()  # markdown emphasis on the severity does not change it
        if cells[0] not in ("blocker", "advisory"):
            raise Halt(1, f"the reviewer's verdict row has severity {cells[0]!r}, not blocker or advisory", kind="review-shape")
        rows.append(("| " + " | ".join(cells) + " |", cells))  # rebuilt, so pr.md and the feedback carry the clean severity
    # any line with a pipe and a severity word anywhere (no \b: `_advisory_` has no word boundary); every table row is one,
    # the header is not. Prose with both halts: fail closed beats chasing row shapes
    every = [l for l in lines if "|" in l and re.search(r"blocker|advisory", l, re.I)]
    if len(every) != len(rows):  # a verdict row anywhere else (second table, after a blank line, in a fence) would be lost
        raise Halt(1, f"malformed review: {len(every)} verdict rows in the report, {len(rows)} in the table", kind="review-shape")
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


def _keep(run):
    try:
        run.keep()
    except Exception:  # noqa: BLE001 - the evidence copy must never change the outcome or hide its record
        pass


def _stopped(run, journal, sandbox, reason, clean=True):
    journal.write("stopped", reason=reason, round=run.round)
    _keep(run)
    if clean:  # an escalated run keeps its work dir: escalation.md and the worktrees are the human's brief
        _cleanup(sandbox, run.work)
    print(f"stopped: {reason}")
    return 3


def run_task(cfg, repo, feature, n, sandbox, journal, plat=None):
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
    if plat:
        try:
            tip = plat.remote_sha("refs/heads/main")
        except PlatformError as e:
            return bad(str(e))
        if tip != _git(sandbox, "rev-parse", "HEAD").stdout.strip():
            return bad(f"the sandbox's HEAD is not the platform's main ({tip}): fetch the sandbox")
        try:
            miss = plat.missing_labels((ESCALATED, FOLLOW_UP, "specter:stop"))
        except PlatformError as e:
            return bad(str(e))
        if miss:
            return bad("create the missing label(s), then rerun:\n" + "\n".join(f"gh label create {m} --repo {plat.repo}" for m in miss))
        try:
            wait = unmerged(plat, feature, n, _show(sandbox, f".specs/features/{feature}/tasks.md"))
        except PlatformError as e:
            return bad(str(e))
        if wait:
            return bad(f"ticked prerequisite {', '.join(f'task {m}' for m in wait)}: its PR is not merged; merge it, then rerun (#157)")
    run = TaskRun(cfg, sandbox, feature, n, journal, plat)
    try:
        if plat:
            done = resume(run)  # design.md Slice 2's table: before any dispatch, from the journal and the platform
            if done is not None:
                return done
            run.claim()  # the plan comment is the claim: before the first dispatch
        run.to_green()
        run.pr()
        run.push()
        if run.stop:
            raise run.stop
        if plat:
            run.finish()
    except Exception as e:  # noqa: BLE001 - Halt and Stop are mapped by type below; anything else escalates with evidence
        h = e if isinstance(e, Halt) else Halt(3, str(e)) if isinstance(e, Stop) else Halt(1, f"internal error: {type(e).__name__}: {e}", kind="unexpected")
        if h.code == 3:
            return _stopped(run, journal, sandbox, h.reason)
        run.work.mkdir(parents=True, exist_ok=True)
        src = escalation.evidence_file(h.kind, run.outputs, run.reports)
        category, do = escalation.action(h.kind, escalation.evidence_text(src), h.reason)
        journal.write("escalated", reason=h.reason, round=run.round, category=category, action=do)  # first: the board reads these, not escalation.md
        tail = ["## Paths", "", f"- run: {journal.path.stem}", f"worktree: {run.task_wt}", f"base worktree: {run.base_wt}", f"reports: {run.reports}"]
        if (run.runs / "pr.md").exists():
            tail.append(f"pr text: {run.runs / 'pr.md'}")
        tail += ["", "## Gate outputs", ""] + ([f"- {p}" for p in run.outputs] or ["none run"])
        cost = (f"${run.cost:.4f}" + (f" ({run.reported} of {run.dispatches} dispatches reported cost)" if run.reported < run.dispatches else "")) if run.reported else "unknown"
        text = escalation.safe_brief(feature, n, h.reason, h.kind, run.round, run.dispatches, cost, sandbox, src, tail, report=run.last_report)
        (run.work / "escalation.md").write_text(text)
        if plat and run.claimed:  # before the claim nothing was written, so nothing is posted (task 9 owns those starts)
            try:
                run.post_escalation(h, cost, src, category)
            except Stop as s:
                return _stopped(run, journal, sandbox, str(s), clean=False)  # the escalated line and escalation.md stand
        _keep(run)  # after the record and the brief: a full disk must never cost those (the work dir is kept here anyway)
        try:
            import board  # the journal's own render ran before escalation.md existed
            board.write(journal.root)
        except Exception:  # noqa: BLE001 - the board must never change the exit
            pass
        print(f"escalated: {h.reason}\nevidence kept in {run.work} (escalation.md)")
        return 1
    _keep(run)
    shutil.copy(journal.path, run.runs / "journal.jsonl")  # pr.md and advisories.md are already in runs/<id>/, outside the worktrees
    _cleanup(sandbox, run.work)
    print(f"pushed orch/{feature}/task-{n} after {run.round} fix round(s); pr.md in {run.runs}")
    return 0
