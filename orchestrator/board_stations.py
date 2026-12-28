"""A story's five stations and who it waits for (v470, REQ-V470-01, -02): board_story's lanes in, plain dicts out. Pure: a PR's
state comes in from the last `board --refresh-prs`; what no journal or refresh says is left out, never guessed. Stdlib only."""
from datetime import datetime

from board_story import STORY_DAY_S

STATIONS = (("spec", "Spec"), ("ok", "Your OK"), ("build", "Build"), ("final", "Final checks"), ("merge", "Your merge"))
KEYS = [k for k, _ in STATIONS]
AT = {"spec": "spec", "spec-revise": "spec", "spec-review": "ok", "tasks": "build", "close": "final", "review": "merge", "done": "merge"}
ASKS = ("spec-review", "review")  # the stages that are the maintainer's own


def at(s):
    """The station the story is at; a stopped one stopped at its spec PR, or before it had one."""
    return ("ok" if s["spec_pr"] else "spec") if s["stage"] == "stopped" else AT.get(s["stage"], "spec")


def settle(s, prs):
    """REQ-V470-06: the lane as the last refresh knows its two PRs. prs: {url: {"state", "merged", "fetched"}}. A merge newer than the
    story's newest stage moves it on; an older entry only lends its merge time."""
    spec, story = prs.get(s["spec_pr"]) or {}, prs.get(s["story_pr"]) or {}
    newest = max((t for t, _ in s["marks"] if t is not None), default=None)
    fresh = lambda p: p.get("state") == "merged" and None not in (p.get("fetched"), newest) and p["fetched"] > newest
    out = {**s, "ok_at": spec.get("merged"), "merged_at": story.get("merged"), "moved": False,
           "open": any(p.get("state") in ("open", "draft") for p in ((spec,) if at(s) == "ok" else (story,)))}
    if s["stage"] == "spec-review" and fresh(spec):
        out.update(stage="tasks", moved=True)
    elif s["stage"] == "review" and fresh(story):
        out.update(stage="done", ended=story.get("merged") or story["fetched"], held=None)
    return out


def waits(s):
    """Why the story waits for its maintainer: held, spec, decision, review, task (an escalated one) or pr (a task's PR); None when it
    does not. s["esc"] and s["prs"]: what summarize still lists for it."""
    if s["held"]:
        return "held"
    if s["stage"] in ("done", "stopped"):
        return None
    if s["esc"]:
        return "task"
    if s["stage"] in ASKS:
        return "spec" if s["stage"] == "spec-review" else "review"
    return "decision" if s["decision"] else "pr" if s["prs"] else None


def section(s, now):
    """REQ-V470-02: wait, work, done or older: exactly one. A lane quiet for a day is older, unless it is held or its PR is still open."""
    today = lambda t: t is not None and datetime.fromtimestamp(t).date() == datetime.fromtimestamp(now).date()
    recent = s["live"] or (s["last"] or 0) > now - STORY_DAY_S
    if s["stage"] in ("done", "stopped") and not s["held"]:
        return "done" if today(s["ended"] or s["last"]) else "older"
    if waits(s):
        return "wait" if recent or s["held"] or s["open"] or s["esc"] or s["prs"] else "older"
    return "work" if recent else "older"


def _states(s):
    """Each station's state: done before the one the story is at, to do after it."""
    here, why = KEYS.index(at(s)), waits(s)
    f = ["done"] * here + ["todo"] * (len(KEYS) - here)
    if s["stage"] == "done":
        f[here] = "dest"
    elif s["stage"] == "stopped":
        f[here] = "stopped"
    else:
        f[here] = "bad" if why in ("held", "task") else "review" if why else "now" if s["live"] else "todo"
    return f, here


def _phase(s):
    """The organizer's own costs by station: before the first task, after the last one once the tasks are done, else Build."""
    starts = [r["start"] for r in s["tasks"] if r["start"] is not None]
    ends = [r["start"] + r["wall"] for r in s["tasks"] if r["start"] is not None]
    past = s["stage"] in ("close", "review", "done")
    out = {"spec": [], "build": [r["cost"] for r in s["tasks"] if r["cost"]], "final": []}
    for t, c in s["costs"]:
        out["spec" if not starts or t is None or t < min(starts) else "final" if past and t > max(ends) else "build"].append(c)
    return {k: sum(v) if v else None for k, v in out.items()}


def stations(s):
    """REQ-V470-01: the five stations as the page draws them: state, who works it, its seconds and its cost (None: not journaled),
    since (the start of an open one), and note, the word a time cannot say."""
    f, here = _states(s)
    cost, tasks = _phase(s), [r for r in s["tasks"] if r["start"] is not None]
    first = next((t for t, st in s["marks"] if st == "spec-review" and t is not None), None)
    later = next((t for t, st in s["marks"] if first is not None and t is not None and t >= first and st not in ("spec", "spec-revise", "spec-review")), None)
    done_ok, close, gated = s["ok_at"] or later, s["close_at"], s["gated"]
    entered = next((t for t, _ in reversed(s["marks"]) if t is not None), None)
    out = {k: {"k": k, "label": label, "f": f[i], "who": "", "s": None, "since": None, "cost": cost.get(k), "note": ""}
           for i, (k, label) in enumerate(STATIONS)}
    out["spec"].update(who="Planner", model=s["spec_model"], s=s["spec_s"])
    out["ok"].update(who="you", s=None if None in (first, done_ok) else max(done_ok - first, 0), at=done_ok)
    if tasks:
        t0, t1 = min(r["start"] for r in tasks), max(r["start"] + r["wall"] for r in tasks)
        out["build"].update(s=t1 - t0)
    n = len({r["n"] for r in s["tasks"]})
    out["build"].update(who=f"{n} task{'' if n == 1 else 's'}" if n else "Builder")
    if close is not None and gated and gated[0] is not None and gated[0] >= close:
        out["final"].update(s=gated[0] - close, rc=gated[1])
    out["final"].update(who="project checks")
    out["merge"].update(who="you", at=s["merged_at"])
    cur = out[KEYS[here]]
    if cur["f"] == "now" and cur["s"] is None:
        cur["since"] = entered
    elif cur["f"] == "todo":
        cur["note"] = "between runs"
    elif cur["k"] == "ok" and cur["f"] == "review":
        cur.update(s=None, at=first)
    return [out[k] for k in KEYS]


def mine(s, r):
    """r is one of the story's task runs."""
    return any(r["id"] == t["id"] for t in s["tasks"])


def owns(s, p):
    """A waiting PR belongs to the story: its spec or story PR, one of its task runs', or a hand PR into its integration branch."""
    into = p.get("why") == f"into orch/{s['feature']}/integration" and (not s["repo"] or f"/{s['repo']}/" in p["url"])
    return bool(p["url"]) and (p["url"] in (s["spec_pr"], s["story_pr"]) or into or any(r.get("pr_url") == p["url"] for r in s["tasks"]))


def place(b, prs, now):
    """REQ-V470-02 and -05: each lane settled by the last PR refresh, given what waits in it, its stations and its one section; and the
    one waiting count: the stories that wait, then the escalations and the PRs that belong to no story."""
    lanes = []
    for s in b["lanes"]:
        s = settle(s, prs)
        held = lambda r: r["prestart"] and r["feature"] == s["feature"] and r["repo"] in (None, s["repo"])  # held before its task_start (v370)
        s["esc"] = [r for r in b["escalations"] if mine(s, r) or held(r)]
        s["prs"] = [p for p in b["prs"] if s["stage"] != "done" and owns(s, p)]
        lanes.append({**s, "why": waits(s), "section": section(s, now), "stations": stations(s)})
    asks = [s for s in lanes if s["section"] == "wait"]
    gone = [s["story_pr"] for s in lanes if s["stage"] == "done"]
    esc = [r for r in b["escalations"] if not any(r in s["esc"] for s in asks)]
    rest = [p for p in b["prs"] if p["url"] not in gone and not any(p in s["prs"] for s in asks)]
    return {**b, "lanes": lanes, "stories": [s for s in lanes if s["section"] != "older"], "stories_older": sum(s["section"] == "older" for s in lanes),
            "loose_esc": esc, "loose_prs": rest, "waits": len(asks) + len(esc) + len(rest),
            "loose": [r for r in b["runs"] if not any(mine(s, r) for s in lanes)]}
