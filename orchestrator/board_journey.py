"""Follow one task through the factory (v380): the followed run as a timeline the page replays. Each step sits on the run's
clock, with its agent's tool calls and their times, its tokens so far and what it produced, and the story stations around
it. Stdlib only, read-only, never raises on odd input; board_floor.py draws it."""
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import board_model
from board_gates import gate_id, read_gate_rows
from board_proc import ts
from stream import STREAM_MAX

STORY = (("spec", "Spec"), ("approval", "Spec approval"), ("bar", "Merge at the bar"), ("close", "Story close"))
PAST = {"spec": ("spec-review", "tasks", "close", "review", "done"), "approval": ("tasks", "close", "review", "done")}
TOKENS = (("input", "input_tokens"), ("cache_write", "cache_creation_input_tokens"), ("cache_read", "cache_read_input_tokens"))
STATION = {"preflight": "preflight", "passlist": "passlist", "build": "build", "fix": "build", "verify": "verify", "gates": "gates",
           "review": "review", "pr": "pr"}  # board_model step kind -> floor station; a fix round is the Build station's
AGENTS = ("passlist", "build", "fix", "review")  # steps an agent works: they start at their dispatch line
STREAM = board_model.DISPATCH  # a step's stream name before its tools line names it
WHO = {"planner": "Planner", "builder": "Builder", "inspector": "Inspector", "preflight": "script", "verify": "script",
       "gates": "project checks", "pr": "script"}
CLOSE = ("preflight", "trust_check", "trust_check_error", "gate", "pr", "pushed", "dispatched", "dispatch_failed")
STATE = {"ok": "done", "bad": "bad", "live": "now", "todo": "todo"}
NAME = re.compile(r"[\w.-]{1,80}")  # a name from the journal becomes a file name only when it is this
REPORT_LINES, PROMPT_MAX = 8, 512_000
CLIP = 120
TARGET = ("file_path", "pattern", "path", "command", "url", "description", "prompt")  # what a call is about, first found wins


def clip(v, n=CLIP):
    v = " ".join(str(v).split())
    return v if len(v) <= n else v[:n - 1] + "…"


def pr_of(events):
    """The task's PR number, from its pr_opened url; None before it opened."""
    url = next((e.get("url") for e in events if e.get("event") == "pr_opened" and isinstance(e.get("url"), str)), "")
    m = re.search(r"/pull/(\d+)$", url)
    return int(m[1]) if m else None


def _stamp(s):
    """Epoch seconds of a stream timestamp (2026-12-22T20:34:44.288Z, with or without milliseconds or an offset); None when odd."""
    try:
        t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError):
        return None
    return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).timestamp()


def _stream(path, at):
    """(moment, event) of each stamped line of an agent's stream-json, up to `at`; [] when unreadable, None over STREAM_MAX."""
    try:
        if Path(path).stat().st_size > STREAM_MAX:
            return None  # stream.py's own read refusal: a live stdout has no write cap
        lines = Path(path).read_text(errors="replace").splitlines()
    except (OSError, TypeError):
        return []
    out = []
    for line in lines:
        try:
            e = json.loads(line)
        except (ValueError, RecursionError):
            continue  # a cut first line, a half-written last one, or a hostile one
        t = _stamp(e.get("timestamp")) if isinstance(e, dict) else None
        if t is not None and (at is None or t <= at):
            out.append((t, e))
    return out


def _blocks(e, kind):
    msg = e.get("message")
    content = msg.get("content") if isinstance(msg, dict) else None
    return [b for b in content if isinstance(b, dict) and b.get("type") == kind] if isinstance(content, list) else []


START = r"(?<![\w./-])"  # a path starts here: `/w/x` is not in `/a/w/x`
END = r"(?![\w.-])"  # a path ends here: `/w/x` is not `/w/xy`
# any home with a path under it; `/home/{id}` is a URL. shortcut: a route like `/home/feed/{id}` still folds to `~/{id}`,
# tell route words from user names if a page shows one
HOMES = re.compile(START + r"(?:/Users|/home)/[^/\s\"'`;|&(){}]+(?=/)")


def fold(text, work=None):
    """text with the run's work dir read as `.` (its files as relative paths) and every home folder as ~: the page, and any
    screenshot of it, names no one's machine."""
    w = (work or "").rstrip("/")
    if len(w) > 1:
        text = re.sub(START + re.escape(w) + END, ".", re.sub(START + re.escape(w) + "/", "", text))
    home = os.path.expanduser("~").rstrip("/")
    return HOMES.sub("~", re.sub(re.escape(home) + END, "~", text) if len(home) > 1 else text)  # own home: glued to -I or file:// too


def spans(path, work, at=None, events=None):
    """REQ-V380-02: [{start, end, name, target}] of each tool call, in order; end is None while the call runs (or past `at`).
    work: the run's work dir (task_start's), cut from targets: a copied stream's own folder says nothing of it.
    events: the stream already read (_stream), so a live step reads its file once for spans and tokens."""
    out, by_id = [], {}
    for t, e in (_stream(path, at) or []) if events is None else events:
        if e.get("type") == "assistant":
            for b in _blocks(e, "tool_use"):
                inp = b.get("input") if isinstance(b.get("input"), dict) else {}
                target = next((inp[k] for k in TARGET if isinstance(inp.get(k), str)), "")
                target = fold(target, work if isinstance(work, str) else None)
                out.append({"start": t, "end": None, "name": clip(b.get("name"), 40), "target": clip(target)})
                if isinstance(b.get("id"), str):
                    by_id[b["id"]] = out[-1]
        elif e.get("type") == "user":
            for b in _blocks(e, "tool_result"):
                s = by_id.get(b.get("tool_use_id")) if isinstance(b.get("tool_use_id"), str) else None
                if s is not None and s["end"] is None:
                    s["end"] = t
    return out


def tokens(path, at=None, events=None):
    """REQ-V380-03: a running agent's input and cache tokens so far, each message counted once (its usage repeats on every
    block's event). No output count (mid-stream it is far under the real one) and no dollars: the stream carries no price;
    the exact cost comes with the agent's usage event when it ends."""
    last = {}
    for _, e in (_stream(path, at) or []) if events is None else events:
        msg = e.get("message") if e.get("type") == "assistant" else None
        if isinstance(msg, dict) and isinstance(msg.get("usage"), dict):
            last[str(msg.get("id"))] = msg["usage"]
    return {k: sum(int(u[f]) for u in last.values() if isinstance(u.get(f), int)) for k, f in TOKENS}


def _same(lane, run):
    return lane.get("feature") == run.get("feature") and (None in (lane.get("repo") or None, run.get("repo")) or lane["repo"] == run["repo"])


def _bar(lane, run):
    if run.get("pr") is None:
        return "todo"  # no PR (escalated, stopped, interrupted): this run never reached the bar, whatever the story did since
    if lane["stage"] in ("close", "review", "done"):
        return "ok"
    if run.get("pr") is not None and re.match(rf"bar-merge: #{run['pr']}\b", str(lane.get("step", ""))):
        return "live"
    end = run.get("ended")
    later = end is not None and any(o is not run and o.get("id") != run.get("id") and (o.get("start") or 0) > end
                                    for o in lane.get("tasks") or ())
    return "ok" if later else "todo"  # the organizer dispatches the next task only after the bar merge (organize.py#run)


def journey(run, lanes):
    """REQ-V380-04: the run inside its story (spec, approval, the bar, the close), from the lane with its feature and repo.
    No lane, no story stations: they are never guessed."""
    lane = next((x for x in lanes if _same(x, run)), None)
    if lane is None:
        return {"run": run, "lane": None, "story": []}
    stage = lane.get("stage")
    state = {k: "ok" if stage in PAST[k] else "live" if stage == ("spec" if k == "spec" else "spec-review") else "todo" for k in PAST}
    state["bar"] = _bar(lane, run)
    state["close"] = "ok" if stage == "done" else "live" if stage in ("close", "review") else "todo"
    return {"run": run, "lane": lane, "story": [{"kind": k, "label": label, "state": state[k]} for k, label in STORY]}


# --- the followed run as a timeline (REQ-V380-01) ---------------------------------------------------------------------------

def _dirs(run, state):
    """Where a step's files are: the live work dir, then record.keep's copies under runs/<id>/dispatch, which outlive it."""
    out = [Path(run["work"]) / "reports"] if run.get("work") else []
    return out + ([Path(state) / "runs" / run["id"] / "dispatch"] if state and NAME.fullmatch(str(run["id"])) else [])


def _find(dirs, name):
    return next((d / name for d in dirs if NAME.fullmatch(name) and (d / name).is_file()), None)


def _end(s):
    return max((t for e in s["events"] if e.get("event") in CLOSE and (t := ts(e.get("ts"))) is not None), default=s["start"])


def _excerpt(path, run):
    """The first lines of an agent's report, the work dir and home cut out; agent text, so the page escapes it."""
    try:
        with open(path, "rb") as f:
            text = f.read(16_000).decode(errors="replace")
    except (OSError, TypeError):
        return []
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()][:REPORT_LINES]
    return [clip(fold(ln, run.get("work")), 160) for ln in lines]


def _step(s, start, run, dirs, calls_too=True):
    """One step as the page draws it, and its end (epoch, None while it runs)."""
    k, rel = s["kind"], lambda t: None if t is None or run["start"] is None else round(t - run["start"], 1)
    end = None if s["state"] in ("live", "todo") else (s["start"] + s["seconds"] if k in AGENTS and s["seconds"] is not None
                                                        and s["start"] is not None else _end(s))
    names = list(dict.fromkeys(e["dispatch"] for e in s["events"] if e.get("event") == "tools" and isinstance(e.get("dispatch"), str)))
    names = names or ([STREAM[k].format(r=s["round"] or 0)] if k in STREAM and s["state"] != "todo" else [])
    outs = [p for p in (_find(dirs, f"{n}.md.stdout") for n in names) if p] if calls_too else []
    live, calls, toks, warn = s["state"] == "live" and k in AGENTS, [], 0, []
    for p in outs:  # REQ-V390-04: a stream too big or broken is named on its step; the rest of the run still draws
        ev = _stream(p, None)
        if ev is None:
            warn.append(f"{p.name} is over the {STREAM_MAX >> 20} MB read cap: its calls are not drawn")
            continue
        try:
            calls, toks = calls + spans(p, run.get("work"), events=ev), toks + (sum(tokens(p, events=ev).values()) if live else 0)
        except Exception as err:  # noqa: BLE001 - agent output is untrusted
            warn.append(f"{p.name} unreadable ({type(err).__name__}): its calls are not drawn")
    if k in AGENTS and end is not None and end == s["start"]:  # no closing line (its process died): its last call, else the run's end
        last = max((c["end"] or c["start"] for c in calls), default=None)
        end = last if last is not None else (run["start"] + run["wall"] if run["start"] is not None else end)
    gates = s["gates"] or next((g for p in s["paths"] if (g := read_gate_rows(str(_find(dirs, Path(p).name) or ""))) is not None), None)
    model = next((e["model"] for e in s["events"] if e.get("event") == "dispatch" and isinstance(e.get("model"), str)), None)
    head = next((str(e["head"])[:7] for e in s["events"] if e.get("event") == "commit" and isinstance(e.get("head"), str)), None)
    jdk = next((e for e in s["events"] if e.get("event") == "toolchain" and isinstance(e.get("jdk"), str)), None)
    report = next((p for p in [*(x for x in s["paths"] if x.endswith(".md")), *(_find(dirs, f"{n}.report.md") for n in names)] if p), None)
    return {"k": STATION[k], "kind": k, "r": s["round"], "f": STATE[s["state"]],
            "s": None if s["state"] == "todo" else rel(s["start"] if k in AGENTS else start),
            "e": rel(end), "who": WHO.get(s["role"] or k, "script"), "model": model or (run.get("models") or {}).get(s["role"]),
            "cost": s["cost"], "tokens": toks if live else None, "note": s["note"], "warn": warn,
            "calls": [[rel(c["start"]), None if c["end"] is None else round(c["end"] - c["start"], 1), c["name"], c["target"]] for c in calls],
            "gates": [[gate_id(n), n[len(gate_id(n)):].strip(), st] for n, st in gates] if gates else None, "head": head,
            "jdk": (jdk["jdk"][:40] + (" cached" if jdk.get("hit") else "")) if jdk else None,
            "report": _excerpt(report, run) if report else []}, end


def _title(run, dirs):
    """The task's own words: its tasks.md line, as every agent's prompt quotes it (`- [ ] 9 **Title.** ...`)."""
    for d in dirs:
        for p in sorted(d.glob("*.prompt.md")) if d.is_dir() else ():
            try:
                with open(p, "rb") as f:
                    text = f.read(PROMPT_MAX).decode(errors="replace")
            except OSError:
                continue
            m = re.search(rf"^- \[[ xX]\] {re.escape(str(run['n']))} \*\*(.+?)\*\*", text, re.M)
            if m:
                return clip(m[1].rstrip(". "), 120)
    return None


def _story(run, lanes):
    """The five story stations: from the lane when the organizer drove the run, else said so, never guessed."""
    j = journey(run, lanes)
    if j["lane"] is None:
        return [{"k": k, "f": "todo", "note": "not organizer-driven"} for k in ("pick", "spec", "approval", "bar", "close")]
    st = {s["kind"]: STATE[s["state"]] for s in j["story"]}
    bar = {"now": f"#{run.get('pr')} waits for the bar", "done": "merged"}.get(st["bar"], "")
    early = [{"k": k, "f": st[k], "note": "earlier" if st[k] == "done" else ""} for k in ("spec", "approval")]
    return [{"k": "pick", "f": "done", "note": "earlier"}, *early, {"k": "bar", "f": st["bar"], "note": bar},
            {"k": "close", "f": st["close"], "note": ""}]


def follow(run, state, lanes=(), events=None, calls=True):
    """The followed run for the page; an unreadable stub when its files break the timeline: agent output is untrusted, and
    one poisoned stream must never take the page down."""
    try:
        return _follow(run, state, lanes, events, calls)
    except Exception as err:  # noqa: BLE001 - as board_model.collect: the page always renders
        return _follow(board_model.unreadable_run(str(run.get("id")), err), None)


def _follow(run, state, lanes=(), events=None, calls=True):
    """The followed run for the page: its steps on its own clock (seconds after its start), the story around it, its task's
    title. events: its journal, for the PR number; without them the steps' own events are read.
    calls=False (a story's page, v470) reads no agent stream: every stream of a story on each render would cost seconds."""
    dirs = _dirs(run, state)
    run = {**run, "pr": pr_of(events if events is not None else [e for s in run["steps"] for e in s["events"]])}
    steps, prev = [], run["start"]
    for s in run["steps"]:
        if s["kind"] in STATION:
            entry, end = _step(s, prev, run, dirs, calls)
            steps.append(entry)
            prev = end if end is not None else prev
    t0 = run["start"]
    return {"id": run["id"], "feature": run["feature"], "n": run["n"], "repo": run.get("repo"), "title": _title(run, dirs),
            "t0": t0, "t1": None if t0 is None else t0 + run["wall"], "live": run["live"], "outcome": run["outcome"],
            "reason": fold(run["reason"], run.get("work")) if isinstance(run.get("reason"), str) else run.get("reason"),
            "category": run.get("category"), "action": run.get("action"), "pr": run["pr"],
            "cost": run["cost"], "rounds": run["rounds"], "steps": steps, "story": _story(run, lanes)}
