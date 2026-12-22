"""Factory board data model: journals in, plain dicts out. Stdlib only, read-only, never raises on odd input.
A run is a list of steps (kind, state, agent, timing, cost, gate rows, raw events); board_view.py turns it into HTML."""
import json
import os
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

from core import ALIASES
from stream import USAGE, num

END = ("pushed", "escalated", "stopped")
STALE_S = 4 * 3600  # a run id with no pid (a test or demo id) reads stale after the longest runner timeout
START_SLACK_S = 60  # the interpreter starts before the run id is stamped; a pid reused later started after this
RUN_ID = re.compile(r"(\d{8}T\d{6})-(\d+)")
# a journal with one of these and no task_start is the organizer's (organize.py), never a task run
ORG = ("organize_stage", "organize_skip", "pick_ignored", "organize_held", "preflight_refused", "manager_failed", "release_failed",
       "story_released")
STORY_DAY_S = 24 * 3600  # a lane neither live nor held shows for a day after its last event; older ones are counted only
# the story lane's stages, in order (organize.py#stage); bar-merge and decision are the task loop's own waits
STAGES = (("spec", "Spec"), ("spec-review", "Spec approval"), ("tasks", "Tasks"), ("close", "Close"), ("review", "Final review"),
          ("done", "Merged"))
STAGE_OF = {"bar-merge": "tasks", "decision": "tasks"}
ROLE_OF = {"passlist": "inspector", "build": "builder", "fix": "planner", "review": "inspector"}
LABEL = {"passlist": "Pass list", "build": "Build", "fix": "Planner fix", "verify": "Verify", "gates": "Gates",
         "review": "Review", "pr": "PR", "preflight": "Preflight", "escalated": "Escalated", "stopped": "Stopped"}
# mirrors task.ROUNDS without importing it (o6 fails when they drift): fix rounds by index, and which one the Planner takes
FIX_ROLE, ROUNDS = {2: "planner"}, 3
GATE_ROW = re.compile(r"^- (.+): (pass\b.*|FAIL \(exit -?\d+\)|not run|skipped \(out of scope\))$")
GATE_OUT = re.compile(r"^gate-\d+\.out$")
GATE_TAIL = 64_000  # the ### Gates block is at the end; a huge output is read from its tail only
# shortcut: the board reads the newest 50 journals only, to keep each render fast, so the escalations still waiting and today's
# totals see only those runs; upgrade to paging, or a cached summary, when a day runs more than 50 tasks
MAX_RUNS = 50
MAX_FILES = 4 * MAX_RUNS  # the organizer writes a small journal per pass (a skip, a stage): read past them to fill MAX_RUNS task runs


# --- untrusted values ---------------------------------------------------------------------------------------------------

def ts(s):
    """Epoch seconds of a journal timestamp; None when odd or outside 2000-2100 (fromtimestamp fails near years 1 and 9999)."""
    try:
        d = datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        return None
    return d.replace(tzinfo=timezone.utc).timestamp() if 2000 <= d.year <= 2100 else None


def gate_id(name):
    """'G3' of 'G3 Full build: ...', for the chip; the full name stays beside it."""
    return (name.split() or ["?"])[0][:8]


# --- is the run's process still there (REQ-V350-01) -------------------------------------------------------------------------

_STARTED = {}  # pid -> its start (epoch s): one ps per live pid, not per render; dropped once the pid is seen gone


def pid_alive(pid):
    try:
        os.kill(pid, 0)
    except PermissionError:
        return True  # someone else's process holds the pid
    except (OSError, OverflowError, ValueError):
        return False
    return True


def started(pid):
    """Epoch seconds the process started, from `ps -o etime=` (`[[dd-]hh:]mm:ss`); None when ps cannot say."""
    try:
        out = subprocess.run(["ps", "-o", "etime=", "-p", str(pid)], capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    m = re.fullmatch(r"(?:(?:(\d+)-)?(\d+):)?(\d+):(\d+)", out)
    if not m:
        return None
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return time.time() - (((d * 24 + h) * 60 + mi) * 60 + s)


def alive(run_id):
    """True while the run's process runs, False once it is gone, None when the id names no pid (`r1`, a demo or test id `-1`).
    A pid reused by a later process started after the id's stamp, so it reads gone. Without ps, the pid check alone decides."""
    m = RUN_ID.fullmatch(str(run_id))
    if not m or int(m[2]) <= 1:
        return None
    pid = int(m[2])
    if not pid_alive(pid):
        _STARTED.pop(pid, None)
        return False
    try:
        t0 = datetime.strptime(m[1], "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc).timestamp()
    except ValueError:
        return None
    if pid not in _STARTED:
        _STARTED[pid] = started(pid)
    return _STARTED[pid] is None or _STARTED[pid] <= t0 + START_SLACK_S


# --- files ----------------------------------------------------------------------------------------------------------------

def load_events(path):
    out = []
    try:
        for line in Path(path).read_text(errors="replace").splitlines():
            try:
                e = json.loads(line)
            except (ValueError, RecursionError):
                continue  # a half-written last line, or a hostile one
            if isinstance(e, dict):
                out.append(e)
    except OSError:
        pass
    return out


def models_of(runners):
    """role -> model from a runners object (a config's, or a run_setup event's); {} when odd."""
    if not isinstance(runners, dict):
        return {}
    return {ALIASES.get(str(r), str(r)): c["model"] for r, c in runners.items() if isinstance(c, dict) and isinstance(c.get("model"), str)}


def load_models(state):
    """role -> model from config.json: the current config, the fallback for a journal from before run_setup."""
    try:
        return models_of(json.loads((Path(state) / "config.json").read_text()).get("runners"))
    except (OSError, ValueError, AttributeError, RecursionError):
        return {}


def read_gate_rows(path):
    """[(name, 'ok'|'bad'|'todo')] from the last ### Gates block of a gates.py output, or None when it can't be read."""
    p = Path(path) if isinstance(path, str) else None
    if p is None or not GATE_OUT.match(p.name):  # the journal names the file: read only a gate output, never any other path
        return None
    try:
        with open(p, "rb") as f:
            f.seek(max(0, p.stat().st_size - GATE_TAIL))
            text = f.read().decode(errors="replace")
    except OSError:
        return None
    return parse_gate_rows(text)


def parse_gate_rows(text):
    block = text.rsplit("### Gates\n", 1)
    if len(block) < 2:
        return None
    rows = []
    for line in block[1].splitlines():
        m = GATE_ROW.match(line)
        if m:
            st = m.group(2)
            rows.append((m.group(1), "ok" if st.startswith("pass") else "bad" if st.startswith("FAIL") else "todo"))
    return rows or None


def load_prs(state):
    """Open PRs from the cached prs.json (gh pr list --json number,title,url,author); [] when absent or odd."""
    try:
        prs = json.loads((Path(state) / "prs.json").read_text())
    except (OSError, ValueError, RecursionError):
        return []
    out = []
    for p in prs if isinstance(prs, list) else []:
        if isinstance(p, dict):
            who = p["author"].get("login", "") if isinstance(p.get("author"), dict) else ""
            out.append({"number": p.get("number", "?"), "title": p.get("title", ""), "url": str(p.get("url", "")), "author": who})
    return out


# --- journal events to steps: one handler per event family ----------------------------------------------------------------

def _step(kind, rnd, e, state="live"):
    return {"kind": kind, "label": LABEL[kind], "role": ROLE_OF.get(kind), "round": rnd, "state": state, "note": "",
            "start": ts(e.get("ts")), "seconds": None, "cost": None, "tokens": None, "gates": None, "rc": None,
            "events": [e] if e else [], "paths": []}


def _live(run):
    return run["steps"][-1] if run["steps"] and run["steps"][-1]["state"] == "live" else None


def _role(role):
    return ALIASES.get(role, role) if isinstance(role, str) else role  # journals written before the rename; odd values pass through


def _dispatch_kind(role, committed):
    role = _role(role)
    if role == "inspector":
        return "review" if committed else "passlist"  # the pass list is round 0's first commit
    return "fix" if role == "planner" else "build"


def _open_dispatch(run, e, since):
    kind = _dispatch_kind(e.get("role"), run["committed"])
    run["steps"].append(_step(kind, None if kind == "passlist" else run["round"], e))


def _close_dispatch(run, e, since):
    s = _live(run)
    if s is None:
        return _attach(run, e, since)
    s["events"].append(e)
    s["seconds"], s["rc"] = num(e.get("seconds")), e.get("rc")
    if e.get("timed_out"):
        s["state"], s["note"] = "bad", "timed out"
    elif e.get("rc") != 0 or e.get("report_exists") is not True:
        s["state"], s["note"] = "bad", f"exit {e.get('rc')}" + ("" if e.get("report_exists") else ", no report")
    else:
        s["state"] = "ok"


def _fail_dispatch(run, e, since):
    s = _live(run)
    if s is None:
        run["steps"].append(s := _step(_dispatch_kind(e.get("role"), run["committed"]), run["round"], e))
    else:
        s["events"].append(e)
    s["state"], s["note"] = "bad", f"failed: {e.get('reason', '?')}"


def _add_usage(run, e, since):
    s = next((x for x in reversed(run["steps"]) if x["role"] == _role(e.get("role"))), None) or (run["steps"] or [None])[-1]
    if s is None:
        return
    s["events"].append(e)
    cost, tokens = num(e.get("total_cost_usd")), sum(num(e.get(k)) or 0 for k in USAGE)
    if cost is not None:
        s["cost"] = (s["cost"] or 0) + cost
    if tokens:
        s["tokens"] = (s["tokens"] or 0) + tokens


def _add_verify(run, e, since):
    s = _step("verify", run["round"], e, "bad")
    guarded = e.get("guarded") if isinstance(e.get("guarded"), list) else []
    if e.get("event") == "trust_check" and not guarded:
        n = e.get("files", "?")
        s["state"], s["note"] = "ok", f"{n} file{'' if n == 1 else 's'}, clean"
    elif guarded:
        s["note"] = "guarded: " + ", ".join(map(str, guarded))
    else:
        s["note"] = f"error: {e.get('error', '?')}"
    s["seconds"] = since
    run["steps"].append(s)


def _add_gate(run, e, since):
    r = e.get("round") if isinstance(e.get("round"), int) else run["round"]
    green = e.get("rc") == 0
    s = _step("gates", r, e, "ok" if green else "bad")
    s["seconds"], s["rc"], s["gates"] = since, e.get("rc"), run["gate_reader"](e.get("output"))
    red = [gate_id(n) for n, st in s["gates"] or [] if st == "bad"]
    s["note"] = "green" if green else "red: " + ", ".join(red) if red else f"rc {e.get('rc')}"
    if isinstance(e.get("output"), str):
        s["paths"].append(e["output"])
    run["steps"].append(s)
    if not green:
        run["round"] = r + 1


def _add_review(run, e, since):
    s = next((x for x in reversed(run["steps"]) if x["kind"] == "review"), None)
    if s is None:
        return _attach(run, e, since)
    s["events"].append(e)
    blockers, advisories = int(num(e.get("blockers")) or 0), int(num(e.get("advisories")) or 0)
    s["note"] = (f"{blockers} blockers" if blockers else "no blockers") + (f", {advisories} advisories" if advisories else "")
    if blockers:
        s["state"] = "bad"
        run["round"] += 1


def _add_preflight(run, e, since):
    ok = e.get("rc") == 0
    s = _step("preflight", None, e, "ok" if ok else "bad")
    s["seconds"], s["note"] = since, "ok" if ok else f"rc {e.get('rc')}"
    run["steps"].append(s)


def _add_pr(run, e, since):
    s = next((x for x in run["steps"] if x["kind"] == "pr"), None)
    if s is None:
        run["steps"].append(s := _step("pr", None, e, "ok"))
    else:
        s["events"].append(e)
    if e.get("event") == "pushed":
        s["state"], s["note"] = "ok", f"pushed {e.get('branch', '')}".strip()
        return
    s["state"], s["note"] = ("ok", "ready") if e.get("ready_rc") == 0 else ("bad", "not ready")
    if isinstance(e.get("path"), str):
        s["paths"].append(e["path"])


def _end(run, e, since):
    if _live(run):
        _live(run)["state"] = "bad"
    s = _step(e["event"], None, e, "bad")
    s["note"] = str(e.get("reason", ""))
    run["steps"].append(s)


def _commit(run, e, since):
    run["committed"] = True
    _attach(run, e, since)


def _attach(run, e, since):
    if run["steps"] and e.get("event") != "task_start":
        run["steps"][-1]["events"].append(e)  # gates_green, tier, kit, and any event this board does not know yet


HANDLERS = {"dispatch": _open_dispatch, "dispatched": _close_dispatch, "dispatch_failed": _fail_dispatch, "usage": _add_usage,
            "trust_check": _add_verify, "trust_check_error": _add_verify, "gate": _add_gate, "review": _add_review,
            "preflight": _add_preflight, "pr": _add_pr, "pushed": _add_pr, "escalated": _end, "stopped": _end, "commit": _commit}


def _report(work, s):
    name = {"passlist": "passlist", "build": f"builder-{s['round']}", "fix": f"planner-fix-{s['round']}",
            "review": f"review-{s['round']}"}.get(s["kind"])
    return f"{work}/reports/{name}.md" if work and name else None


def build_steps(ev, work=None, gate_reader=read_gate_rows):
    """The real steps of one run, in journal order. A step stays 'live' until its closing event arrives."""
    run, prev = {"steps": [], "round": 0, "committed": False, "gate_reader": gate_reader}, None
    for e in ev:
        t = ts(e.get("ts"))
        HANDLERS.get(e.get("event"), _attach)(run, e, t - prev if t is not None and prev is not None else None)
        prev = t if t is not None else prev
    for s in run["steps"]:
        path = _report(work, s)
        if path and Path(path).is_file():
            s["paths"].insert(0, path)
    return run["steps"]


# --- what comes next, for a live run ----------------------------------------------------------------------------------------

def _next_round(r):
    return None if r + 1 >= ROUNDS else ("fix" if FIX_ROLE.get(r + 1) else "build", r + 1)  # the last round escalates


def _next(s):
    """(kind, round) of the step that follows s on the happy path, or None after the PR (or the last round)."""
    k, r = s["kind"], s["round"] or 0
    if k == "preflight":
        return ("passlist", None)
    if k == "passlist":
        return ("build", 0)
    if k in ("build", "fix"):
        return ("verify", r)
    if k == "verify":
        return ("gates", r)
    if k == "gates":
        return ("review", r) if s["state"] == "ok" else _next_round(r)
    if k == "review":
        return ("pr", None) if s["state"] != "bad" else _next_round(r)
    return None


def project(steps, now):
    """For a live run: the step under way (the next one, when the orchestrator works between events), then the rest as todo."""
    out = list(steps)
    if not any(s["state"] == "live" for s in out):
        nxt = _next(out[-1]) if out else ("passlist", None)
        if nxt:
            s = _step(nxt[0], nxt[1], {})
            s["start"] = max((x["start"] for x in out if x["start"]), default=None)
            out.append(s)
    cur = out[-1] if out else None
    while cur and (nxt := _next({**cur, "state": "ok"})):
        cur = _step(nxt[0], nxt[1], {}, "todo")
        out.append(cur)
    for s in out:
        if s["state"] == "live" and s["start"] is not None:
            s["seconds"], s["note"] = max(now - s["start"], 0), "running"
    return out


# --- runs and the board -----------------------------------------------------------------------------------------------------

def build_run(run_id, ev, now, gate_reader=read_gate_rows, proc=alive):
    """proc: run id -> alive(); the demo passes one that knows no pid, so its synthetic ids never meet a real process."""
    first = next((e for e in ev if e.get("event") == "task_start"), {})
    setup = next((e for e in ev if e.get("event") == "run_setup"), {})
    times = [t for t in (ts(e.get("ts")) for e in ev) if t is not None]
    last = next((e for e in reversed(ev) if e.get("event") in END), None)
    work = first["work"] if isinstance(first.get("work"), str) else None
    t_end = times[-1] if times else now
    up = proc(run_id) if last is None else None
    gone = up is False  # REQ-V350-01: no end event and its process is gone
    stale = up is None and last is None and bool(times) and now - t_end > STALE_S
    live = last is None and not stale and not gone
    steps = build_steps(ev, work, gate_reader)
    if live:
        steps = project(steps, now)
    for s in steps if not live else ():
        if s["state"] == "live":  # the step never got its closing event
            s["state"], s["note"] = "bad", "process gone" if gone else "no closing event"
    outcome = ({"pushed": "PR pushed", "escalated": "escalated", "stopped": "stopped"}[last["event"]] if last
               else "interrupted" if gone else "stale" if stale else "running")
    costs = [(ts(e.get("ts")), c) for e in ev if e.get("event") == "usage" and (c := num(e.get("total_cost_usd"))) is not None]
    halt = "reconcile halt" if not first and any(e.get("event") == "reconciled" for e in ev) else "?"  # resume.py held it before task_start
    return {"id": run_id, "feature": first.get("feature", halt), "n": first.get("n", "?"), "outcome": outcome, "live": live,
            "start": times[0] if times else None, "wall": (now if live else t_end) - (times[0] if times else now),
            "rounds": max([e["round"] for e in ev if isinstance(e.get("round"), int)]
                          + [s["round"] for s in steps if s["state"] != "todo" and isinstance(s["round"], int)] or [0]),
            "dispatches": sum(e.get("event") == "dispatch" for e in ev), "cost": sum(c for _, c in costs), "costs": costs,
            "steps": steps, "work": work, "models": models_of(setup.get("runners")), "config": setup.get("config"), "reason": str(last.get("reason", "")) if last and last["event"] != "pushed" else None,
            "released": any(e.get("event") == "reset" and e.get("row") == "release" for e in ev),  # route.release's last line
            "category": str(last["category"]) if last and last.get("category") else None, "action": str(last["action"]) if last and last.get("action") else None}


def unreadable_run(run_id, err):
    """A stub for a journal this board cannot model, so one poisoned journal never hides the others."""
    return {"id": run_id, "feature": "unreadable journal", "n": "?", "outcome": "unreadable", "live": False, "start": None,
            "wall": 0, "rounds": 0, "dispatches": 0, "cost": 0, "costs": [], "steps": [], "work": None, "models": {}, "config": None,
            "category": None, "action": None,
            "released": False, "reason": f"{type(err).__name__}: {err}"[:200]}


# --- the story lane (REQ-V350-02) ------------------------------------------------------------------------------------------

def cap_of(config):
    """organize.story_usd of a run's config file; 15 (core.load_config's default) when it cannot be read."""
    try:
        v = json.loads(Path(config).read_text()).get("organize", {}).get("story_usd", 15)
    except (OSError, TypeError, ValueError, AttributeError, RecursionError):
        return 15
    return v if type(v) in (int, float) else 15


def build_story(issue, js, runs):
    """js: [(run id, events)] of one issue's organizer journals, newest first; runs: the task runs, newest first."""
    ev = [e for _, j in reversed(js) for e in j]  # oldest first
    stages = [e for e in ev if e.get("event") == "organize_stage"]
    feature = next((e["feature"] for e in reversed(stages) if isinstance(e.get("feature"), str)), None)
    tail = next((e for e in reversed(ev) if e.get("event") in ("organize_stage", "organize_held")
                 or (e.get("event") == "organize_skip" and e.get("why") == "done")), {})
    stage = "done" if tail.get("event") == "organize_skip" else str(stages[-1].get("stage")) if stages else "spec"
    tasks = [r for r in runs if feature and r["feature"] == feature]
    org_costs = [c for e in ev if e.get("event") == "usage" and (c := num(e.get("total_cost_usd"))) is not None]
    config = next((r["config"] for r in tasks if r.get("config")), None) or next(
        (e["config"] for e in reversed(ev) if e.get("event") == "run_setup" and isinstance(e.get("config"), str)), None)
    times = [t for t in (ts(e.get("ts")) for e in ev) if t is not None]
    return {"issue": issue, "repo": next((str(e["repo"]) for e in reversed(stages) if e.get("repo")), ""), "feature": feature or "?",
            "stage": STAGE_OF.get(stage, stage), "step": str(stages[-1].get("step", "")) if stages else "",
            "held": str(tail.get("reason") or "held") if tail.get("event") == "organize_held" else None,
            "live": any(alive(rid) for rid, _ in js), "tasks": tasks, "spent": sum(org_costs) + sum(r["cost"] for r in tasks),
            "cap": cap_of(config) if config else 15, "start": times[0] if times else None, "last": times[-1] if times else None}


def build_stories(org, runs):
    """org: [(run id, events)] of organizer journals, newest first. One lane per issue, the newest first."""
    lanes = {}
    for rid, ev in org:
        issue = next((e.get("issue") for e in ev if e.get("event") in ORG and type(e.get("issue")) is int), None)
        if issue is not None:
            lanes.setdefault(issue, []).append((rid, ev))
    return [build_story(i, js, runs) for i, js in lanes.items() if any(e.get("event") == "organize_stage" for _, ev in js for e in ev)]


def summarize(runs, now, prs, escalated, stories=()):
    """The board: runs newest first, what waits on the operator, and today's totals (local day). An escalation is settled
    once a later run of the same task exists (REQ-V350-03): run ids start with their time."""
    day = datetime.fromtimestamp(now).date()
    today = lambda t: t is not None and datetime.fromtimestamp(t).date() == day
    rerun = lambda r: any(o["id"] > r["id"] and (o["feature"], o["n"]) == (r["feature"], r["n"]) for o in runs)
    waits = [r for r in runs if r["outcome"] == "escalated" and not r["released"] and not rerun(r) and escalated(r)]  # guard: ORCH_SELFTEST_ONLY=o8
    todays = [r for r in runs if today(r["start"])]
    return {"now": now, "runs": runs, "live": [r for r in runs if r["live"]], "escalations": waits, "prs": prs, "stories": list(stories),
            "cost_today": sum(c for r in runs for t, c in r["costs"] if today(t)), "runs_today": todays}


def collect(state, now):
    state, runs, org = Path(state), [], []
    for p in sorted((state / "journal").glob("*.jsonl"), reverse=True)[:MAX_FILES]:  # newest first: run ids start with their time
        if len(runs) >= MAX_RUNS:
            break
        try:
            ev = load_events(p)
            if any(e.get("event") in ORG for e in ev) and not any(e.get("event") == "task_start" for e in ev):
                org.append((p.stem, ev))  # REQ-V350-02: the organizer's, a story lane
            else:
                runs.append(build_run(p.stem, ev, now))
        except Exception as err:  # noqa: BLE001 - journal text is untrusted; the other runs must still render
            runs.append(unreadable_run(p.stem, err))
    escalated = lambda r: bool(r["work"]) and (Path(r["work"]) / "escalation.md").is_file()
    try:
        stories = build_stories(org, runs)
    except Exception:  # noqa: BLE001 - same: a poisoned organizer journal drops the lanes, never the board
        stories = []
    recent = [s for s in stories if s["live"] or s["held"] or (s["last"] or 0) > now - STORY_DAY_S]
    return {**summarize(runs, now, load_prs(state), escalated, recent), "models": load_models(state), "stories_older": len(stories) - len(recent)}
