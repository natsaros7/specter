"""Factory board data model: journals in, plain dicts out. Stdlib only, read-only, never raises on odd input.
A run is a list of steps (kind, state, agent, timing, cost, gate rows, raw events); board_view.py turns it into HTML."""
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path

END = ("pushed", "escalated", "stopped")
STALE_S = 4 * 3600  # shortcut: a run killed without a final event reads as stale after the longest runner timeout, upgrade to a pid check
ROLE_OF = {"passlist": "reviewer", "build": "generator", "fix": "planner", "review": "reviewer"}
LABEL = {"passlist": "Pass list", "build": "Build", "fix": "Architect fix", "verify": "Verify", "gates": "Gates",
         "review": "Review", "pr": "PR", "preflight": "Preflight", "escalated": "Escalated", "stopped": "Stopped"}
FIX_ROLE = {2: "planner"}  # shortcut: mirrors task.ROUNDS (round 2 is the Architect), update both if the rounds change
GATE_ROW = re.compile(r"^- (.+): (pass\b.*|FAIL \(exit -?\d+\)|not run)$")
GATE_OUT = re.compile(r"^gate-\d+\.out$")
GATE_TAIL = 64_000  # the ### Gates block is at the end; a huge output is read from its tail only


def ts(s):
    try:
        return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    except (TypeError, ValueError):
        return None


def num(v):
    """A finite number from untrusted JSON (which allows NaN and Infinity), else None."""
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None


def gate_id(name):
    """'G3' of 'G3 Full build: ...', for the chip; the full name stays in its title."""
    return (name.split() or ["?"])[0][:8]


def load_events(path):
    out = []
    try:
        for line in Path(path).read_text(errors="replace").splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue  # a half-written last line
            if isinstance(e, dict):
                out.append(e)
    except OSError:
        pass
    return out


def load_models(state):
    """role -> model from config.json; the current config, not the one a past run used."""
    try:
        runners = json.loads((Path(state) / "config.json").read_text()).get("runners", {})
        return {r: str(c["model"]) for r, c in runners.items() if isinstance(c, dict) and isinstance(c.get("model"), str)}
    except (OSError, ValueError, AttributeError):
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
            rows.append((m.group(1), "ok" if st.startswith("pass") else "todo" if st == "not run" else "bad"))
    return rows or None


def _step(kind, rnd, e, state="live"):
    return {"kind": kind, "label": LABEL[kind], "role": ROLE_OF.get(kind), "round": rnd, "state": state, "note": "",
            "start": ts(e.get("ts")), "seconds": None, "cost": None, "tokens": None, "gates": None, "rc": None,
            "events": [e] if e else [], "paths": []}


def _block(s):
    k, r = s["kind"], s["round"]
    if k in ("build", "fix", "verify", "gates"):
        return "Round 0" if not r else f"Fix round {r}"
    return {"passlist": "Pass list", "review": "Review", "preflight": "Setup"}.get(k, "Outcome")


def _dispatch_kind(role, committed):
    if role == "reviewer":
        return "review" if committed else "passlist"  # the pass list is round 0's first commit
    return "fix" if role == "planner" else "build"


def _report(work, s):
    name = {"passlist": "passlist", "build": f"generator-{s['round']}", "fix": f"planner-fix-{s['round']}",
            "review": f"review-{s['round']}"}.get(s["kind"])
    return f"{work}/reports/{name}.md" if work and name else None


def build_steps(ev, work=None, gate_reader=read_gate_rows):
    """The real steps of one run, in journal order. A step stays 'live' until its closing event arrives."""
    steps, rnd, committed, prev = [], 0, False, None
    last = lambda kind=None: next((s for s in reversed(steps) if kind is None or s["kind"] == kind), None)
    for e in ev:
        k, role, t = e.get("event"), e.get("role"), ts(e.get("ts"))
        since = t - prev if t is not None and prev is not None else None
        if k == "dispatch":
            kind = _dispatch_kind(role, committed)
            steps.append(_step(kind, rnd if kind != "passlist" else None, e))
        elif k == "dispatched" and steps and steps[-1]["state"] == "live":
            s = steps[-1]
            s["events"].append(e)
            s["seconds"], s["rc"] = num(e.get("seconds")), e.get("rc")
            ok = e.get("rc") == 0 and e.get("report_exists") is True and not e.get("timed_out")
            s["state"] = "ok" if ok else "bad"
            s["note"] = "" if ok else "timed out" if e.get("timed_out") else f"exit {e.get('rc')}" + ("" if e.get("report_exists") else ", no report")
        elif k == "dispatch_failed":
            s = steps[-1] if steps and steps[-1]["state"] == "live" else None
            if s is None:
                steps.append(s := _step(_dispatch_kind(role, committed), rnd, e))
            else:
                s["events"].append(e)
            s["state"], s["note"] = "bad", f"failed: {e.get('reason', '?')}"
        elif k == "usage":
            s = next((x for x in reversed(steps) if x["role"] == role), None) or last()
            if s is not None:
                s["events"].append(e)
                c = num(e.get("total_cost_usd"))
                s["cost"] = (s["cost"] or 0) + c if c is not None else s["cost"]
                tok = sum(v for x in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens") if (v := num(e.get(x))) is not None)
                s["tokens"] = (s["tokens"] or 0) + tok if tok else s["tokens"]
        elif k in ("trust_check", "trust_check_error"):
            s = _step("verify", rnd, e, "bad")
            guarded = e.get("guarded") if isinstance(e.get("guarded"), list) else []
            if k == "trust_check" and not guarded:
                n = e.get("files", "?")
                s["state"], s["note"] = "ok", f"{n} file{'' if n == 1 else 's'}, clean"
            else:
                s["note"] = "guarded: " + ", ".join(map(str, guarded)) if guarded else f"error: {e.get('error', '?')}"
            s["seconds"] = since
            steps.append(s)
        elif k == "gate":
            r = e.get("round") if isinstance(e.get("round"), int) else rnd
            s = _step("gates", r, e, "ok" if e.get("rc") == 0 else "bad")
            s["seconds"], s["rc"], s["gates"] = since, e.get("rc"), gate_reader(e.get("output"))
            red = [gate_id(n) for n, st in s["gates"] or [] if st == "bad"]
            s["note"] = "green" if e.get("rc") == 0 else f"red: {', '.join(red)}" if red else f"rc {e.get('rc')}"
            if isinstance(e.get("output"), str):
                s["paths"].append(e["output"])
            steps.append(s)
            if e.get("rc") != 0:
                rnd = r + 1
        elif k == "review":
            s = last("review") or last()
            if s is not None:
                s["events"].append(e)
                b, a = num(e.get("blockers")) or 0, num(e.get("advisories")) or 0
                s["state"] = "bad" if b else s["state"]
                s["note"] = (f"{b} blockers" if b else "no blockers") + (f", {a} advisories" if a else "")
                if b:
                    rnd += 1
        elif k == "preflight":
            s = _step("preflight", None, e, "ok" if e.get("rc") == 0 else "bad")
            s["seconds"], s["note"] = since, "ok" if e.get("rc") == 0 else f"rc {e.get('rc')}"
            steps.append(s)
        elif k in ("pr", "pushed"):
            s = last("pr")
            if s is None:
                steps.append(s := _step("pr", None, e, "ok"))
            else:
                s["events"].append(e)
            if k == "pr":
                s["state"], s["note"] = ("ok", "ready") if e.get("ready_rc") == 0 else ("bad", "not ready")
                if isinstance(e.get("path"), str):
                    s["paths"].append(e["path"])
            else:
                s["state"], s["note"] = "ok", f"pushed {e.get('branch', '')}".strip()
        elif k in ("escalated", "stopped"):
            if steps and steps[-1]["state"] == "live":
                steps[-1]["state"] = "bad"
            s = _step(k, None, e, "bad")
            s["note"] = str(e.get("reason", ""))
            steps.append(s)
        elif k == "commit":
            committed = True
            if steps:
                steps[-1]["events"].append(e)
        elif k != "task_start" and steps:
            steps[-1]["events"].append(e)  # gates_green, tier, kit, and any event this board does not know yet
        prev = t if t is not None else prev
    for s in steps:
        path = _report(work, s)
        if path and Path(path).is_file():
            s["paths"].insert(0, path)
    return steps


def _next(s):
    """(kind, round) of the step that follows s on the happy path, or None after the PR."""
    k, r = s["kind"], s["round"] or 0
    if k in ("passlist", "preflight"):
        return ("build", 0) if k == "passlist" else ("passlist", None)
    if k in ("build", "fix"):
        return ("verify", r)
    if k == "verify":
        return ("gates", r)
    if k == "gates":
        return ("review", r) if s["state"] == "ok" else (("fix" if FIX_ROLE.get(r + 1) else "build"), r + 1)
    if k == "review":
        return ("pr", None) if s["state"] != "bad" else (("fix" if FIX_ROLE.get(r + 1) else "build"), r + 1)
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


def blocks(steps):
    """Consecutive steps that share a stage title: [(title, state, [steps])]."""
    out = []
    for s in steps:
        title = _block(s)
        if out and out[-1][0] == title:
            out[-1][2].append(s)
        else:
            out.append((title, None, [s]))
    return [(t, block_state(ss), ss) for t, _, ss in out]


def block_state(ss):
    if any(s["state"] == "live" for s in ss):
        return "live"
    done = [s["state"] for s in ss if s["state"] != "todo"]
    return done[-1] if done else "todo"


def build_run(run_id, ev, now, gate_reader=read_gate_rows):
    first = next((e for e in ev if e.get("event") == "task_start"), {})
    times = [t for t in (ts(e.get("ts")) for e in ev) if t is not None]
    last = next((e for e in reversed(ev) if e.get("event") in END), None)
    work = first["work"] if isinstance(first.get("work"), str) else None
    t_end = times[-1] if times else now
    stale = last is None and bool(times) and now - t_end > STALE_S
    live = last is None and not stale
    steps = build_steps(ev, work, gate_reader)
    if live:
        steps = project(steps, now)
    for s in steps if not live else ():
        if s["state"] == "live":  # a stale run: the step never got its closing event
            s["state"], s["note"] = "bad", "no closing event"
    outcome = {"pushed": "PR pushed", "escalated": "escalated", "stopped": "stopped"}[last["event"]] if last else "stale" if stale else "running"
    costs = [(t, c) for e in ev if e.get("event") == "usage" and (c := num(e.get("total_cost_usd"))) is not None for t in [ts(e.get("ts"))]]
    return {"id": run_id, "feature": first.get("feature", "?"), "n": first.get("n", "?"), "outcome": outcome, "live": live,
            "start": times[0] if times else None, "wall": (now if live else t_end) - (times[0] if times else now),
            "rounds": max([e["round"] for e in ev if isinstance(e.get("round"), int)]
                          + [s["round"] for s in steps if s["state"] != "todo" and isinstance(s["round"], int)] or [0]),
            "dispatches": sum(e.get("event") == "dispatch" for e in ev), "cost": sum(c for _, c in costs), "costs": costs,
            "steps": steps, "work": work, "reason": str(last.get("reason", "")) if last and last["event"] != "pushed" else None}


def load_prs(state):
    """Open PRs from the cached prs.json (gh pr list --json number,title,url,author); [] when absent or odd."""
    try:
        prs = json.loads((Path(state) / "prs.json").read_text())
    except (OSError, ValueError):
        return []
    out = []
    for p in prs if isinstance(prs, list) else []:
        if isinstance(p, dict):
            who = p["author"].get("login", "") if isinstance(p.get("author"), dict) else ""
            out.append({"number": p.get("number", "?"), "title": p.get("title", ""), "url": str(p.get("url", "")), "author": who})
    return out


def summarize(runs, now, prs, escalated):
    """The board: runs newest first, what waits on the operator, and today's totals (local day)."""
    day = datetime.fromtimestamp(now).date()
    today = lambda t: t is not None and datetime.fromtimestamp(t).date() == day
    waits = [r for r in runs if r["outcome"] == "escalated" and escalated(r)]
    todays = [r for r in runs if today(r["start"])]
    return {"now": now, "runs": runs, "live": [r for r in runs if r["live"]], "escalations": waits, "prs": prs,
            "cost_today": sum(c for r in runs for t, c in r["costs"] if today(t)), "runs_today": todays}


def collect(state, now):
    state = Path(state)
    models = load_models(state)
    runs = [build_run(p.stem, load_events(p), now) for p in sorted((state / "journal").glob("*.jsonl"), reverse=True)]
    escalated = lambda r: bool(r["work"]) and (Path(r["work"]) / "escalation.md").is_file()
    return {**summarize(runs, now, load_prs(state), escalated), "models": models}
