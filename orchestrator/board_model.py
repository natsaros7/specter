"""Factory board data model: journals in, plain dicts out. Stdlib only, read-only, never raises on odd input.
A run is a list of steps (kind, state, agent, timing, cost, gate rows, raw events); board_view.py turns it into HTML."""
import json
import re
from datetime import datetime
from pathlib import Path

import board_prs
import board_stations
import board_story
from board_gates import gate_id, parse_gate_rows, read_gate_rows  # noqa: F401 - board_view and the tests import them from here
from board_proc import alive, ts
from core import ALIASES
from stream import USAGE, num

END = ("pushed", "escalated", "stopped")
STALE_S = 4 * 3600  # a run id with no pid (a test or demo id) reads stale after the longest runner timeout
ROLE_OF = {"passlist": "inspector", "build": "builder", "fix": "planner", "review": "inspector"}
LABEL = {"passlist": "Pass list", "build": "Build", "fix": "Planner fix", "verify": "Verify", "gates": "Gates",
         "review": "Review", "pr": "PR", "preflight": "Preflight", "escalated": "Escalated", "stopped": "Stopped"}
# mirrors task.ROUNDS without importing it (o6 fails when they drift): fix rounds by index, and which one the Planner takes
FIX_ROLE, ROUNDS = {2: "planner"}, 3
# shortcut: the board reads the newest 50 journals only, to keep each render fast, so the escalations still waiting and today's
# totals see only those runs; upgrade to paging, or a cached summary, when a day runs more than 50 tasks
MAX_RUNS = 50
FILL = ("cache", "toolchain", "run_setup")  # all that `specter_run.py cache` journals (depcache.fill); a task's own goes on to preflight
MAX_FILES = 4 * MAX_RUNS  # the organizer writes a small journal per pass (a skip, a stage): read past them to fill MAX_RUNS task runs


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


DISPATCH = {"passlist": "passlist", "build": "builder-{r}", "fix": "planner-fix-{r}", "review": "review-{r}"}  # a step's dispatch name


def _report(work, s):
    name = DISPATCH.get(s["kind"])
    return f"{work}/reports/{name.format(r=s['round'])}.md" if work and name else None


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
        return ("review", r) if s["state"] == "ok" else None if FIX_ROLE.get(r + 1) else _next_round(r)  # red gates never reach the deep round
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
    t_end = (ts(last.get("ts")) if last else None) or (times[-1] if times else now)  # a finished run ends at its end line
    up = proc(run_id, first["lstart"] if isinstance(first.get("lstart"), str) else None) if last is None else None
    gone = up is False  # REQ-V370-01: no end event and its process is gone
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
    return {"id": run_id, "feature": first.get("feature", "?"), "n": first.get("n", "?"), "outcome": outcome, "live": live,
            "start": times[0] if times else None, "wall": (now if live else t_end) - (times[0] if times else now),
            "rounds": max([e["round"] for e in ev if isinstance(e.get("round"), int)]
                          + [s["round"] for s in steps if s["state"] != "todo" and isinstance(s["round"], int)] or [0]),
            "dispatches": sum(e.get("event") == "dispatch" for e in ev), "cost": sum(c for _, c in costs), "costs": costs,
            "steps": steps, "work": work, "models": models_of(setup.get("runners")), "config": setup.get("config"),
            "repo": str(first["repo"]) if first.get("repo") else None, "prestart": not first,  # no task_start: resume held it, or it failed first
            "hold": not first and any(e.get("event") == "reconciled" and e.get("row") == 2 for e in ev),  # an earlier escalation's label
            "reason": str(last.get("reason", "")) if last and last["event"] != "pushed" else None, "ended": ts(last.get("ts")) if last else None,
            "released": bool(last) and any(e.get("event") in ("reset", "settled") for e in ev[ev.index(last):]),  # a release or a settle
            "category": str(last["category"]) if last and last.get("category") else None,
            "action": str(last["action"]) if last and last.get("action") else None,
            "ask": board_prs.ask(ev),  # REQ-V400-03: its PR, when it waits for a human
            "pr_url": next((e["url"] for e in ev if e.get("event") == "pr_opened" and isinstance(e.get("url"), str)), None)}


def unreadable_run(run_id, err):
    """A stub for a journal this board cannot model, so one poisoned journal never hides the others."""
    return {"id": run_id, "feature": "unreadable journal", "n": "?", "outcome": "unreadable", "live": False, "start": None,
            "wall": 0, "rounds": 0, "dispatches": 0, "cost": 0, "costs": [], "steps": [], "work": None, "models": {}, "config": None, "repo": None,
            "category": None, "action": None, "ended": None, "prestart": False, "hold": False,
            "released": False, "reason": f"{type(err).__name__}: {err}"[:200]}


def brief_task(r, state):
    """REQ-V370-10: a journal from before its task started names the task only in the escalation.md escalate wrote for it."""
    md = Path(state) / "work" / r["id"] / "escalation.md"
    if not r["prestart"] or not md.is_file():
        return r
    with open(md, "rb") as f:
        m = re.match(r"# Escalation: (\S+) task (\d+)\n", f.read(500).decode(errors="replace"))
    return {**r, "work": str(md.parent), **({"feature": m[1], "n": int(m[2])} if m else {})}


def shown(runs):
    """REQ-V370-10: what the rail and the story lanes list; a journal from before its task started is no run, unless still starting."""
    return [r for r in runs if r["live"] or not r["prestart"]]


def summarize(runs, now, prs, escalated, stories=(), costs=(), states=None):
    """The board: runs newest first, the story lanes placed (place), what waits on the operator, and today's totals (local day): the
    task runs' costs plus the organizer's own (costs: [(epoch, usd)]). An escalation is settled
    once a later run of the same task exists (REQ-V370-03): run ids start with their time."""
    day = datetime.fromtimestamp(now).date()
    today = lambda t: t is not None and datetime.fromtimestamp(t).date() == day
    same = lambda o, r: ((o["feature"], o["n"]) == (r["feature"], r["n"])
                         and (None in (o.get("repo"), r.get("repo")) or o.get("repo") == r.get("repo")))  # one ~/.specter-run, many repos
    rerun = lambda r: any(o["id"] > r["id"] and same(o, r) and not o["prestart"] for o in runs)  # a held retry is no run of the task
    esc = [r for r in runs if r["outcome"] == "escalated" and not r["released"] and not rerun(r) and escalated(r)]  # guard: ORCH_SELFTEST_ONLY=o8
    waits = [r for r in esc if not r["hold"] or not any(o["id"] < r["id"] and same(o, r) for o in esc)]  # a row-2 hold repeats an older wait
    rail = shown(runs)
    b = {"now": now, "runs": rail, "live": [r for r in rail if r["live"]], "escalations": waits, "prs": prs, "lanes": list(stories),
         "cost_today": sum(c for t, c in [x for r in runs for x in r["costs"]] + list(costs) if today(t)),
         "runs_today": [r for r in rail if today(r["start"])]}
    return board_stations.place(b, states or {}, now)


def collect(state, now, repo=None):
    """repo: the board of that repository only (REQ-V530-05), cut before anything is counted; None: every repository's."""
    state, runs, org = Path(state), [], []
    for p in sorted((state / "journal").glob("*.jsonl"), reverse=True)[:MAX_FILES]:  # newest first: run ids start with their time
        try:
            ev = load_events(p)
            if not ev and p.read_text(errors="replace").strip():
                raise ValueError("no line of it parses")  # a journal gone bad stays visible; an empty file has nothing to show
            if ev and all(e.get("event") in FILL for e in ev):
                continue  # REQ-V470-05: the cache command's own journal: no agent, no task
            if repo and not board_story.of_repo(ev, repo):
                continue
            if any(e.get("event") in board_story.ORG for e in ev) and not any(e.get("event") == "task_start" for e in ev):
                org.append((p.stem, ev))  # REQ-V370-02: the organizer's, a story lane
            elif ev and len(runs) < MAX_RUNS:  # past them, the organizer's journals still count: a story may wait longer than 50 runs
                runs.append(brief_task(build_run(p.stem, ev, now), state))
        except Exception as err:  # noqa: BLE001 - journal text is untrusted; the other runs must still render
            runs += [unreadable_run(p.stem, err)] if len(runs) < MAX_RUNS and not repo else []  # whose it is, nobody can say
    escalated = lambda r: bool(r["work"]) and (Path(r["work"]) / "escalation.md").is_file()
    try:
        stories = board_story.build_stories(org, shown(runs))
    except Exception:  # noqa: BLE001 - same: a poisoned organizer journal drops the lanes, never the board
        stories = []
    try:
        nexts = board_story.up_next(org)
    except Exception:  # noqa: BLE001 - and the pick order
        nexts = []
    costs = [(ts(e.get("ts")), c) for _, ev in org for e in ev if e.get("event") == "usage" and (c := num(e.get("total_cost_usd"))) is not None]
    prs, fetched = board_prs.waiting(state, runs, now, repo)
    return {**summarize(runs, now, prs, escalated, stories, costs, board_prs.states(state)), "prs_fetched": fetched, "models": load_models(state),
            "up_next": nexts}
