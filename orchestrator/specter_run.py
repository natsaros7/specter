#!/usr/bin/env python3
"""specter_run: run a spec's tasks through planner, generator and reviewer agents. Exit: 0 done, 1 escalated, 2 bad input, 3 stopped."""
import sys
sys.dont_write_bytecode = True
import argparse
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
FEATURE = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
# shortcut: own task-line and Status parsing (spec_lint's is not importable from an installed repo without path
# guessing), so a change to the kit's grammar must be mirrored here; upgrade when the kit exposes a parser module
TASK = re.compile(r"^\s*- \[([ xX])\] (\d+)\b(.*)$")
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
    return {"cmd": cmd, "model": model, "report": "file"}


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
        d = Path(root) / "journal"
        d.mkdir(parents=True, exist_ok=True)
        self.path = d / f"{run_id}.jsonl"

    def write(self, event, **fields):
        rec = {**fields, "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "event": event}  # ts and event win
        with open(self.path, "a") as f:
            f.write(json.dumps(rec) + "\n")
            f.flush()
            os.fsync(f.fileno())


ENV_ALLOW = ("PATH", "HOME", "LANG", "TERM")


def _killpg(pgid, sig):
    try:
        os.killpg(pgid, sig)
    except ProcessLookupError:
        pass


def run_role(role, runner, prompt, cwd, report, timeout_s, journal, grace_s=10):
    """Run one agent: allowlisted env, prompt on stdin, own process group, SIGTERM then SIGKILL after timeout_s."""
    tmp = tempfile.mkdtemp(prefix="specter-run-")
    env = {k: os.environ[k] for k in ENV_ALLOW + tuple(runner.get("env_pass", [])) if k in os.environ}
    env.update(PYTHONDONTWRITEBYTECODE="1", TMPDIR=tmp)
    report = Path(report)
    t0, timed_out = time.monotonic(), False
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
            _killpg(pgid, signal.SIGKILL)  # also reaps stragglers that ignored SIGTERM or outlived the leader
            proc.wait()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    res = {"rc": proc.returncode, "seconds": round(time.monotonic() - t0, 2), "pid": proc.pid,
           "timed_out": timed_out, "report_exists": report.is_file()}
    journal.write("dispatched", role=role, **res)
    return res


def stop_requested(root=STATE):
    return (Path(root) / "STOP").exists()


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def _show(repo, path):
    r = _git(repo, "show", f"HEAD:{path}")
    return r.stdout if r.returncode == 0 else None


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
        r = subprocess.run([sys.executable, "-I", str(script), "--specs", ".specs"], cwd=repo, capture_output=True, text=True)
        return [f"spec_lint exit {r.returncode}: " + (r.stdout + r.stderr).strip().replace("\n", " | ")] if r.returncode else []
    finally:
        if base.exists():
            _git(repo, "worktree", "remove", "--force", str(base))
        shutil.rmtree(base.parent, ignore_errors=True)
        for d in (STATE / "work", STATE):  # only if empty: never touch a user's config or journal
            try:
                d.rmdir()
            except OSError:
                pass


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
    for line in tasks.splitlines():
        t = TASK.match(line)
        if t and t.group(1) == " " and "DECISION" in line:
            fails.append(f"DECISION: task {t.group(2)} is an unticked decision: {line.strip()}")
    return fails + _lint(repo)


def ready_tasks(tasks_md):
    done, todo = set(), {}
    for line in tasks_md.splitlines():
        t = TASK.match(line)
        if not t:
            continue
        n = int(t.group(2))
        if t.group(1) != " ":
            done.add(n)
            continue
        rest = t.group(3)
        a = AFTER.search(rest)
        todo[n] = [int(i) for i in re.findall(r"\d+", a.group(1))] if a else None if "after:" in rest else []
    return [n for n, deps in todo.items() if deps is not None and all(d in done for d in deps)]


def touches(design_md):
    m = re.search(r"^\*\*Touches:\*\*\s*(.+)$", design_md or "", re.M)
    return m.group(1).strip() if m else None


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
    # shortcut: Touches is one feature-wide line in design.md, per-task sets need a kit convention; upgrade with slice 2 parallelism
    t = touches(_show(repo, f"{base}/design.md")) or "none declared (runs alone)"
    for n in ready:
        print(f"  task {n}: touches: {t}")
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
    load_config(args.config)
    if args.cmd == "plan":
        return plan(Path.cwd(), args.feature)
    print(f"{args.cmd}: not implemented yet", file=sys.stderr)  # Tasks 3-6
    return 2


if __name__ == "__main__":
    sys.exit(main())
