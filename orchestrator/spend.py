"""spend (v500): what the agent runs cost, read from the journals, and the limits that let the next one start. dispatch.py asks refuse()
before every agent run and organize.py before every step. A limit is a wait (exit 3), never a hold. The amounts are Claude Code's own
estimates (`total_cost_usd`), not a bill. Stdlib only, no agent text."""
import sys
sys.dont_write_bytecode = True
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

MORE = "specter:more-budget"  # each time a maintainer adds it to a picked issue, the story's budget grows by organize.more_usd
PICK = "specter:pick"  # the default organize.pick_label, and the start of every pick label
WAITS = (1800, 3600, 7200)  # seconds without an agent after the Claude allowance ran out: the first, second and every later time in a row
ALLOWANCE = "allowance.json"  # in the state directory: {"until": <epoch>, "times": <n>}
LIMIT = re.compile(r"You've hit your .{0,40}\blimit\b|Credit balance is too low|(?:Out of|Usage credits ran out|Usage limit reached)\b")


def limits(org, runners, die):
    """The validated organize.* money keys and pick label. A day or month limit needs a cap on every runner: a run that dies unreported
    counts at its cap, and without one it would count as free."""
    org = org or {}
    if not isinstance(org, dict):
        die("organize", "must be an object")
    out = {"story_usd": org.get("story_usd", 15), "day_usd": org.get("day_usd"), "month_usd": org.get("month_usd"), "more_usd": org.get("more_usd", 3)}
    for k, top in (("story_usd", 200), ("day_usd", 1000), ("month_usd", 10000), ("more_usd", 200)):
        v = out[k]
        if not (v is None and k in ("day_usd", "month_usd")) and (type(v) not in (int, float) or not 1 <= v <= top):
            die(f"organize.{k}", f"must be a number from 1 to {top} (USD)")
    if out["day_usd"] or out["month_usd"]:
        for role, r in runners.items():
            if cap(r["cmd"]) is None:  # guard: ORCH_SELFTEST_ONLY=o1
                die(f"runners.{role}.cmd", "a day or month limit needs --max-budget-usd <usd> on every runner")
    label = out["pick_label"] = org.get("pick_label", PICK)
    if not isinstance(label, str) or not re.fullmatch(PICK + r"[\w-]*", label, re.A):
        die("organize.pick_label", f"must be a label that starts with {PICK}")
    issue = out["control_issue"] = org.get("control_issue")
    if issue is not None and (type(issue) is not int or issue < 1):
        die("organize.control_issue", "must be an issue number")
    import final  # here: it imports core, which imports this module
    out["final"] = final.settings(org.get("final"), runners, die)
    return out


def cap(cmd):
    """The USD of the command's --max-budget-usd, None when it names none."""
    for i, a in enumerate(cmd):
        v = cmd[i + 1] if a == "--max-budget-usd" and i + 1 < len(cmd) else a.partition("=")[2] if a.startswith("--max-budget-usd=") else None
        if v is not None:
            return float(v) if re.fullmatch(r"\d+(\.\d+)?", v, re.A) and float(v) > 0 else None
    return None


def read(path):
    """The events of one journal; a torn line is skipped, an unreadable file raises OSError."""
    out = []
    for line in Path(path).read_text(errors="replace").splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if isinstance(e, dict):
            out.append(e)
    return out


def charges(events):
    """[(ts, usd)] of one journal: each reported cost, and the `cap_usd` of a run that ended, died or still runs without one. The runs
    of a journal are one after another, so a run is open from its `dispatch` line to a `usage` line with a cost, or the next run."""
    out, left = [], None
    usd = lambda v: v if type(v) in (int, float) and 0 <= v < float("inf") else None
    for e in events:
        if e.get("event") == "dispatch":
            out += [left] if left else []
            left = (e.get("ts"), usd(e.get("cap_usd"))) if usd(e.get("cap_usd")) else None
        elif e.get("event") == "usage" and usd(e.get("total_cost_usd")) is not None:
            out.append((e.get("ts"), e["total_cost_usd"]))
            left = None
    return out + ([left] if left else [])  # guard: ORCH_SELFTEST_ONLY=o3


def cost(events):
    return sum(usd for _, usd in charges(events))


def story_journals(root, repo, feature, issue):
    """(journal path, events) of each local journal of a task run of the feature or of an organizer run of the issue. The state directory
    is shared by every repo on the machine, so the event must name this platform repo: one that names none counts for no story."""
    out = []
    for j in sorted((Path(root) / "journal").glob("*.jsonl")):
        ev = read(j)
        if any(e.get("repo") == repo and (e.get("event") == "task_start" and e.get("feature") == feature
                                          or e.get("event") == "organize_stage" and e.get("issue") == issue) for e in ev):
            out.append((j, ev))
    return out


def host(root, now=None):
    """(today's USD, this month's) over every journal on the host, by UTC. A journal last written before the month began holds none of it."""
    now = now or datetime.now(timezone.utc)
    day, month, first = now.strftime("%Y-%m-%d"), now.strftime("%Y-%m"), now.replace(day=1, hour=0, minute=0, second=0, microsecond=0).timestamp()
    rows = [c for j in (Path(root) / "journal").glob("*.jsonl") if j.stat().st_mtime >= first for c in charges(read(j))]
    # a cost with no readable time counts today: never free
    return tuple(sum(usd for ts, usd in rows if not isinstance(ts, str) or ts.startswith(p)) for p in (day, month))


def refuse(cfg, root, story=None, now=None):
    """Why no agent may start now, or None. story: (repo, feature, issue), None for a run that belongs to none (offline)."""
    try:
        if story:
            spent = sum(cost(ev) for _, ev in story_journals(root, *story))
            if spent >= cfg.get("story_usd", 15):  # guard: ORCH_SELFTEST_ONLY=o3
                return f"story budget: {spent:.2f} of {cfg.get('story_usd', 15)} USD spent"
        if cfg.get("day_usd") or cfg.get("month_usd"):
            for spent, top, what in zip(host(root, now), (cfg.get("day_usd"), cfg.get("month_usd")), ("day", "month")):
                if top and spent >= top:  # guard: ORCH_SELFTEST_ONLY=o3
                    return f"{what} limit: {spent:.2f} of {top} USD spent on this host (UTC)"
    except OSError as e:
        return f"the spend cannot be read ({e.strerror or type(e).__name__})"  # fail closed
    return None


def waiting(root, now=None):
    """Why the Claude allowance keeps every agent waiting, or None."""
    a = _allowance(root)
    if a["until"] <= (now or time.time()):
        return None
    return "the Claude allowance is used up; next try at " + datetime.fromtimestamp(a["until"], timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _allowance(root):
    try:
        a = json.loads((Path(root) / ALLOWANCE).read_text())
        return {"until": float(a["until"]), "times": int(a["times"])}
    except (OSError, ValueError, KeyError, TypeError, OverflowError):
        return {"until": 0.0, "times": 0}  # none, or a torn file: the next run finds out for itself, at no cost


def used_up(root, now=None):
    """Record one more refusal for want of allowance; the reason to stop with."""
    n = _allowance(root)["times"]
    p, tmp = Path(root) / ALLOWANCE, Path(root) / f"{ALLOWANCE}.{os.getpid()}"
    tmp.write_text(json.dumps({"until": (now or time.time()) + WAITS[min(n, len(WAITS) - 1)], "times": n + 1}))
    tmp.replace(p)
    return waiting(root, now)


def available(root):
    """A run succeeded: the next refusal waits the shortest time again."""
    (Path(root) / ALLOWANCE).unlink(missing_ok=True)


def out_of_allowance(last):
    """True when the CLI's own closing result line (stream.last_result) says that a usage, credit or spend limit ended the run. An API error
    must be on the line: an agent's words alone never pause the factory. Captured from claude 2.1.332 against a 429 with the plan's
    limit headers: is_error true, api_error_status 429, api_error usage_limit_reached, result "You've hit your weekly limit · resets ..."."""
    if not isinstance(last, dict) or last.get("is_error") is not True:  # guard: ORCH_SELFTEST_ONLY=o3
        return False
    if last.get("api_error") == "usage_limit_reached":
        return True
    said = last.get("result")
    return type(last.get("api_error_status")) is int and isinstance(said, str) and bool(LIMIT.match(said))


def more(events, since, human):
    """How many times a maintainer added MORE after the pick; human: organize.Organizer.human."""
    ours = [e for e in events if e.get("event") == "labeled" and (e.get("label") or {}).get("name") == MORE and (e.get("created_at") or "") > since]
    return sum(map(human, ours))  # guard: ORCH_SELFTEST_ONLY=o3


def of_run(run):
    """The story a dispatching run belongs to: (repo, feature, issue), None offline."""
    plat = getattr(run, "plat", None)
    return (plat.repo, getattr(run, "story", None) or run.feature, plat.issue) if plat else None

