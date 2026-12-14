#!/usr/bin/env python3
"""specter_run: run a spec's tasks through planner, builder and inspector agents. Exit: 0 done, 1 escalated, 2 bad input, 3 stopped."""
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
ROLES = ("planner", "builder", "inspector")
ALIASES = {"generator": "builder", "reviewer": "inspector"}  # retired runner names: accepted for one release
ENV_NAME = re.compile(r"[A-Z_][A-Z0-9_]*")
FEATURE = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
# shortcut: own task-line and Status parsing (spec_lint's is not importable from an installed repo without path
# guessing), so a change to the kit's grammar must be mirrored here; upgrade when the kit exposes a parser module
TASK = re.compile(r"^\s*- \[([ xX])\] (\d+)\b(?!\.\d)")  # never 11.1 as task 11 (#297)
AFTER = re.compile(r"after:\s*(\d+(?:\s*,\s*\d+)*)\s*(?:—|$)")
STATUS = re.compile(r"^\s*>?\s*(?:\*\*Status:\*\*|\*\*Status\*\*:|Status:)\s*(.*)$", re.I | re.M)


def die(key, reason):
    print(f"config: {key}: {reason}", file=sys.stderr)
    sys.exit(2)


def warn_unknown(obj, known, prefix=""):
    for k in obj:
        if k not in known:
            print(f"config: warning: unknown key: {prefix}{k} (ignored)", file=sys.stderr)


def _runner(runners, role):
    r = runners.get(role) if isinstance(runners, dict) else None
    if not isinstance(r, dict):
        die(f"runners.{role}", "missing")
    warn_unknown(r, ("cmd", "model", "report", "env_pass"), f"runners.{role}.")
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
        data = Path(path).read_bytes()
        raw = json.loads(data)
    except OSError as e:
        die("file", f"cannot read {path}: {e.strerror}")
    except ValueError as e:
        die("file", f"bad JSON in {path}: {e}")
    if not isinstance(raw, dict):
        die("file", "top level must be an object")
    warn_unknown(raw, ("runtime", "container_allowed", "timeout_s", "max_dispatches", "runners", "gate_image", "preflight",
                     "box_image", "box_memory", "box_cpus", "queue", "platform", "egress_allow", "organize"))  # queue: board_queue.py; organize: organize.py
    if isinstance(raw.get("runners"), dict):
        rs = raw["runners"] = dict(raw["runners"])
        for old, new in ALIASES.items():
            if old in rs:
                new in rs and die(f"runners.{old} and runners.{new} both set", f"keep runners.{new}")
                print(f"config: warning: runners.{old} is a retired name: use runners.{new}", file=sys.stderr)
                rs[new] = rs.pop(old)
        warn_unknown(rs, ROLES, "runners.")
    runners = {role: _runner(raw.get("runners"), role) for role in ROLES}
    if runners["inspector"]["model"] == runners["builder"]["model"]:
        die("runners.inspector.model", "must differ from runners.builder.model")
    t = raw.get("timeout_s", 2700)
    if type(t) is not int or not 60 <= t <= 14400:
        die("timeout_s", "must be an integer from 60 to 14400")
    runtime = raw.get("runtime", "host")
    if runtime not in ("host", "container"):
        die("runtime", "must be host or container")
    allowed = raw.get("container_allowed")
    if allowed is not None:
        try:
            ok = bool(re.fullmatch(r"\d{4}-\d{2}-\d{2} \S.*", allowed)) and datetime.strptime(allowed[:10], "%Y-%m-%d")
        except (TypeError, ValueError):
            ok = False
        if not ok:
            die("container_allowed", 'must be a string "<YYYY-MM-DD> <who>" with a real date')
    if runtime == "container":
        if not allowed:
            die("runtime", 'container needs "container_allowed": "<YYYY-MM-DD> <who>"')
        if not os.environ.get(BOX_TOKEN):
            die("runtime", f"container needs {BOX_TOKEN} in the environment (see README, Container runtime)")
    if runtime == "host":  # the container example's runners (Bash, no permission prompts) must not run on the host
        for role, r in runners.items():
            if any(word in a for a in r["cmd"] for word in BOX_ONLY):  # substrings: --allowedTools=Bash, "Read,Bash", --x=bypassPermissions
                die(f"runners.{role}.cmd", "Bash and permission bypass are for runtime container only")
    images = {k: raw.get(k, d) for k, d in (("box_image", "specter-box:0.2"), ("gate_image", None))}
    for k, v in images.items():
        if v is not None and not (isinstance(v, str) and re.fullmatch(r"[a-z0-9][\w./:@-]*", v, re.A)):  # a leading "-" would parse as a docker flag
            die(k, "must be an image reference like specter-box:0.2 (no leading dash)")
    box_memory = raw.get("box_memory", "4g")
    if not isinstance(box_memory, str) or not re.fullmatch(r"[1-9]\d*[mg]", box_memory):
        die("box_memory", 'must be a string like "4g" or "512m"')
    box_cpus = raw.get("box_cpus", 2)
    if type(box_cpus) not in (int, float) or not 0 < box_cpus <= 64:
        die("box_cpus", "must be a number above 0 and up to 64")
    md = raw.get("max_dispatches", 7)
    if type(md) is not int or not 1 <= md <= 7:
        die("max_dispatches", "must be an integer from 1 to 7")
    pre = raw.get("preflight")
    if pre is not None and (not isinstance(pre, list) or not pre or not all(isinstance(a, str) for a in pre)):
        die("preflight", "must be a non-empty list of strings (a command)")
    import platform_gh, egress  # import this module back: main() registers it as specter_run first
    plat = platform_gh.parse(raw.get("platform"), runners)
    return {"runtime": runtime, "platform": plat, "path": os.path.abspath(path), "sha256": hashlib.sha256(data).hexdigest(), "preflight": pre, "container_allowed": allowed, "timeout_s": t,
            "max_dispatches": md, "runners": runners, "gate_image": images["gate_image"],
            "box_image": images["box_image"], "box_memory": box_memory, "box_cpus": box_cpus,
            "egress_allow": egress.allow(raw.get("egress_allow", egress.DEFAULT))}


# the board is rendered on these only (each render reads up to MAX_RUNS journals): the events that start a run or an agent
# step, so a new run and a running agent show at once, and the events that close a step
RENDER_ON = ("task_start", "dispatch", "dispatched", "dispatch_failed", "gate", "review", "pr", "pushed", "escalated", "stopped")


class Journal:
    def __init__(self, run_id, root=STATE):
        self.root = Path(root)
        self.path = Path(root) / "journal" / f"{run_id}.jsonl"  # the dir appears on the first write, so bad input leaves nothing

    def write(self, event, **fields):
        rec = {**fields, "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "event": event}  # ts and event win
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a") as f:
            f.write(json.dumps(rec) + "\n")
            f.flush()
            os.fsync(f.fileno())
        if event not in RENDER_ON:
            return
        try:
            import board
            board.write(self.root)
        except Exception:  # noqa: BLE001 - the board must never fail a run
            pass


ENV_ALLOW = ("PATH", "HOME", "LANG", "TERM")
BOX_ONLY = ("Bash", "bypassPermissions", "--dangerously-skip-permissions")  # refused anywhere in a host runner's args
BOX_TOKEN = "CLAUDE_CODE_OAUTH_TOKEN"  # passed to the box by name (-e NAME): the value is never on argv, in a file or in the journal
BOX_M2 = "specter-box-m2"  # the agent's own Maven cache; never the gates' specter-acme-m2 (a planted jar would run in the trusted gates)
# shortcut: in runtime host, agent-written gate code gets the host docker daemon (and HOME), so this env split is hygiene, not
# isolation; upgrade by using runtime container, where only the gate container's docker client gets them
GATES_ENV_EXTRA = ("DOCKER_HOST", "DOCKER_CONTEXT", "DOCKER_CONFIG")  # gates run containers; agents, tier and ready children never need a socket


def box_cmd(box, cmd, cwd, timeout_s):
    """The runner cmd wrapped in a throwaway container. box["mounts"] is [(host dir, "rw"|"ro")], each at the same path;
    `timeout` inside bounds the box even when the orchestrator is gone."""
    proxy = f"http://{box['proxy']}:3128"  # network and proxy have no default: a missing one is a KeyError, never the open default bridge
    return ["docker", "run", "--rm", "-i", "--init", "--name", box["name"], "--user", f"{os.getuid()}:{os.getgid()}",
            "--memory", box["memory"], "--cpus", str(box["cpus"]), "--pids-limit", "1024", "--network", box["network"],
            "--sysctl", "net.ipv6.conf.all.disable_ipv6=1", "--sysctl", "net.ipv6.conf.default.disable_ipv6=1",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "-e", BOX_TOKEN, "-e", "PYTHONDONTWRITEBYTECODE=1",
            "-e", f"HTTPS_PROXY={proxy}", "-e", f"HTTP_PROXY={proxy}", "-e", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1",
            *[a for d, mode in box["mounts"] for a in ("-v", f"{d}:{d}" + (":ro" if mode == "ro" else ""))],
            "-w", str(cwd), "-v", f"{BOX_M2}:/home/agent/.m2", box["image"], "timeout", "-k", "10", str(timeout_s + 30), *cmd]


def _box_kill(name, env, confirm=True, wait_s=5):
    """SIGKILL on the docker client leaves the container running: kill it by name, then (confirm) require that it is gone or
    stopped (--rm removes it a moment later; a stopped container runs nothing). Raises RuntimeError when `docker container
    inspect` still finds it running or cannot say."""
    try:
        subprocess.run(["docker", "kill", name], env=env, capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        pass  # the inspect below decides
    if not confirm:
        return
    deadline, r = time.monotonic() + wait_s, None
    while True:
        try:
            r = subprocess.run(["docker", "container", "inspect", "--format", "{{.State.Running}}", name], env=env, capture_output=True,
                               text=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise RuntimeError(f"cannot confirm container {name} is gone: {e}")
        if (r.returncode and "No such" in r.stderr) or (r.returncode == 0 and r.stdout.strip() == "false"):
            return
        if time.monotonic() >= deadline:
            raise RuntimeError(f"container {name} is still running or unconfirmed after docker kill: {(r.stderr or r.stdout).strip()[:120]}")
        time.sleep(0.5)


def _term_to_exit():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))  # so a polite kill unwinds through run_role's finally


def _killpg(pgid, sig):
    try:
        os.killpg(pgid, sig)
    except ProcessLookupError:
        pass


# shortcut: host mode kills by pgid only; a descendant that calls setsid escapes. Container mode (box) kills by container name.
def run_role(role, runner, prompt, cwd, report, timeout_s, journal, grace_s=10, box=None, logbase=None):
    """Run one agent: allowlisted env, prompt on stdin, own process group, SIGTERM then SIGKILL after timeout_s.
    With box (image, memory, cpus, mounts, name) the runner runs inside `docker run`; the client gets the docker env and the token.
    stdout and stderr go to <logbase or report>.stdout/.stderr."""
    tmp = tempfile.mkdtemp(prefix="specter-run-")
    extra = (BOX_TOKEN,) + GATES_ENV_EXTRA if box else ()  # the docker client needs its endpoint; the agent inside never sees DOCKER_*
    env = {k: os.environ[k] for k in ENV_ALLOW + extra + tuple(runner.get("env_pass", [])) if k in os.environ}
    env.update(PYTHONDONTWRITEBYTECODE="1", TMPDIR=tmp)
    report = Path(report)
    logs = f"{logbase or report}"
    t0, timed_out, proc = time.monotonic(), False, subprocess.Popen.__new__(subprocess.Popen)
    pgid = None  # proc is bound before __init__ spawns, so a signal landing mid-spawn still finds the pid
    try:
        try:
            with open(prompt) as pin, open(f"{logs}.stdout", "w") as out, open(f"{logs}.stderr", "w") as err:
                # shortcut: a handler can still run in the one bytecode between the fork and the pid store, orphaning the agent;
                # upgrade with a deferring signal handler or the container runtime
                try:
                    proc.__init__(box_cmd(box, runner["cmd"], cwd, timeout_s) if box else runner["cmd"], stdin=pin, stdout=out, stderr=err, cwd=cwd, env=env, start_new_session=True)
                finally:
                    pgid = getattr(proc, "pid", None) if getattr(proc, "returncode", 0) is None else None  # session leader: pgid == pid; a failed exec is already reaped
                journal.write("dispatch", role=role, pid=proc.pid, pgid=pgid, timeout_s=timeout_s)
                try:
                    proc.wait(timeout=timeout_s)
                except subprocess.TimeoutExpired:
                    timed_out = True
                    if box:
                        _box_kill(box["name"], env, confirm=False)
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
                try:
                    if box:
                        _box_kill(box["name"], env)  # raises when the box is not confirmed gone: nothing may go on while it can write
                finally:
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
# no status recurses into a gitlink; no commit starts background maintenance, whose repack writes info/refs (git 2.54, from
# 100 loose objects) and trips the gitdir check
SAFE = ("-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false", "-c", "diff.ignoreSubmodules=all", "-c", "maintenance.auto=false",
        "-c", "gc.auto=0")


NOCONF = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}  # global and system config can define filters too


def _git(repo, *args, adm=None, errors="replace"):
    """git in repo; with adm (a worktree's admin dir) the git dir is explicit, so a rewritten `.git` file is never followed.
    errors: how undecodable output bytes are decoded (a Latin-1 file in a diff is data; None: strict, for a read that fails closed)."""
    where = [f"--git-dir={adm}", f"--work-tree={repo}"] if adm else []
    env = {**{k: os.environ[k] for k in ENV_ALLOW if k in os.environ}, **NOCONF}  # allow-listed: a hook's GIT_DIR must not redirect it
    return subprocess.run(["git", *SAFE, *where, "-C", str(repo), *args], capture_output=True, text=True, errors=errors, env=env,
                          timeout=600)  # a planted FIFO (.gitignore) blocks git; the timeout escalates instead of hanging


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
        env = {k: os.environ[k] for k in ENV_ALLOW if k in os.environ}  # the repo's own spec_lint never sees the box token
        r = subprocess.run([sys.executable, "-I", str(script), "--specs", ".specs"], cwd=base, capture_output=True, text=True, env=env)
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
    fails, m = [], STATUS.search(req.split("\n## ")[0])
    if not m or not m.group(1).replace("**", "").strip().lower().startswith("in progress"):
        fails.append(f"Status: must be In progress (found {m.group(1).strip() if m else 'none'!r})")
    fails += [f"task {t}: sub-numbered ids are not supported, number tasks 1, 2, 3" for t in re.findall(r"(?m)^\s*- \[[ xX]\] (\d+\.\d[\d.]*)", tasks)]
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
        blocked = not all(int(i) in done for i in re.findall(r"\d+", a.group(1))) if a else "after:" in item or any(m < n and not t for m, t, _ in items)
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
        print("preconditions: FAIL", *[f"  - {f}" for f in fails], sep="\n")
        return 1
    base = f".specs/features/{feature}"
    ready = ready_tasks(_show(repo, f"{base}/tasks.md"))
    print("preconditions: ok")
    print("ready: " + (", ".join(map(str, ready)) or "none"))
    design = _show(repo, f"{base}/design.md")
    for n in ready:
        print(f"  task {n}: touches: {touches(design, n) or 'none declared (runs alone)'}")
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
    t.add_argument("--plan", type=int, help="plan issue number: turns platform mode on (needs config platform, runtime container)")
    b = sub.add_parser("board", help="write ~/.specter-run/board.html")
    b.add_argument("--open", action="store_true")
    b.add_argument("--demo", action="store_true", help="write board-demo.html from a synthetic run instead")
    b.add_argument("--refresh-queue", action="store_true", help="first fetch the project board into queue.json (runs gh)")
    args = p.parse_args(argv)
    _term_to_exit()
    sys.modules.setdefault("specter_run", sys.modules[__name__])  # task.py and platform_gh.py import this file: run as a script, it is not loaded twice
    if args.cmd == "board":
        import board, board_queue
        rc = args.refresh_queue and board_queue.refresh(STATE, board.write_file)
        if rc:
            return rc
        page = board.demo(STATE) if args.demo else STATE / "board.html"
        if not args.demo:
            board.write(STATE)
        print(page)
        if args.open:
            import webbrowser
            webbrowser.open(page.as_uri())
        return 0
    cfg = load_config(args.config)
    if args.cmd == "plan":
        return plan(Path.cwd(), args.feature)
    from task import run_task
    journal = Journal(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + f"-{os.getpid()}")
    plat = None
    if args.plan is not None:
        import platform_gh
        plat, rc = platform_gh.start(cfg, args.plan, journal)  # mints the token and reads the stop label before any dispatch
        if rc is not None:
            return rc
    try:
        return run_task(cfg, Path.cwd(), args.feature, args.n, args.sandbox.resolve(), journal, plat)
    finally:
        if plat:
            plat.close()


if __name__ == "__main__":
    sys.exit(main())
