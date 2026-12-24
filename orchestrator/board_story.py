"""The board's story lanes (v370, REQ-V370-02): the organizer's journals grouped by issue, with the stage, the hold, the
feature's task runs and the spend against the story cap. Stdlib only; journal text is untrusted, as in board_model."""
import json
from pathlib import Path

from board_proc import alive, ts
from pick_order import TITLE_MAX, WHY
from stream import num

# a journal with one of these and no task_start is the organizer's (organize.py), never a task run
ORG = ("organize_stage", "organize_skip", "pick_ignored", "organize_held", "preflight_refused", "manager_failed", "release_failed",
       "story_released", "up_next")
STORY_DAY_S = 24 * 3600  # a lane neither live nor held shows for a day after its last event; older ones are counted only
# the story lane's stages, in order (organize.py#stage); bar-merge and decision are the task loop's own waits
STAGES = (("spec", "Spec"), ("spec-review", "Spec approval"), ("tasks", "Tasks"), ("close", "Close"), ("review", "Final review"),
          ("done", "Merged"))
STAGE_OF = {"bar-merge": "tasks", "decision": "tasks"}
OWN = ("organize_stage", "organize_held")  # the events of a pass that worked this story, not one that skipped it


def cap_of(config):
    """organize.story_usd of a run's config file; 15 (core.load_config's default) when it cannot be read."""
    try:
        v = json.loads(Path(config).read_text()).get("organize", {}).get("story_usd", 15)
    except (OSError, TypeError, ValueError, AttributeError, RecursionError):
        return 15
    return v if type(v) in (int, float) else 15


def build_story(issue, js, runs):
    """js: [(run id, events)] of one issue's organizer journals, newest first; runs: the task runs, newest first."""
    ev = [e for _, j in reversed(js) for e in j if e.get("issue") in (None, issue)]  # oldest first; another pick's skip is not ours
    stages = [e for e in ev if e.get("event") == "organize_stage"]
    feature = next((e["feature"] for e in reversed(stages) if isinstance(e.get("feature"), str)), None)
    tail = next((e for e in reversed(ev) if e.get("event") in ("organize_stage", "organize_held")
                 or (e.get("event") == "organize_skip" and e.get("why") == "done")), {})
    stage = "done" if tail.get("event") == "organize_skip" else str(stages[-1].get("stage")) if stages else "spec"
    repo = next((str(e["repo"]) for e in reversed(stages) if e.get("repo")), "")
    tasks = [r for r in runs if feature and r["feature"] == feature and r.get("repo") in (None, repo)]  # older task_start names no repo
    org_costs = [c for e in ev if e.get("event") == "usage" and (c := num(e.get("total_cost_usd"))) is not None]
    config = next((r["config"] for r in tasks if r.get("config")), None) or next(
        (e["config"] for e in reversed(ev) if e.get("event") == "run_setup" and isinstance(e.get("config"), str)), None)
    times = [t for t in (ts(e.get("ts")) for e in ev) if t is not None]
    return {"issue": issue, "repo": repo, "feature": feature or "?",
            "stage": STAGE_OF.get(stage, stage), "step": str(stages[-1].get("step", "")) if stages else "",
            "held": str(tail.get("reason") or "held") if tail.get("event") == "organize_held" else None,
            "live": any(alive(rid) for rid, j in js if any(e.get("event") in OWN for e in j)),  # a pass that only skipped it is not
            "tasks": tasks, "spent": sum(org_costs) + sum(r["cost"] for r in tasks),
            "cap": cap_of(config) if config else 15, "start": times[0] if times else None, "last": times[-1] if times else None}


def build_stories(org, runs):
    """org: [(run id, events)] of organizer journals, newest first. One lane per repo and issue (#45 of one repo is not #45 of
    another). A journal that names no repo (organize_skip) joins the newest lane with its issue: the organizer works one repo
    at a time. Task runs join by feature and, when their task_start names one, repo."""
    lanes, loose = {}, []
    for rid, ev in org:
        # the story the pass worked on: its stage, hold or release; a pass writes skips for earlier picks first (organize.py#choose)
        own = [e for e in ev if e.get("event") in ("organize_stage", "organize_held", "story_released")] or ev
        issue = next((e.get("issue") for e in own if e.get("event") in ORG and type(e.get("issue")) is int), None)
        repo = next((str(e["repo"]) for e in own if e.get("event") in ORG and e.get("repo")), None)
        if issue is not None:
            (lanes.setdefault((repo, issue), []) if repo else loose).append((rid, ev, issue))
        for other in {e.get("issue") for e in ev if type(e.get("issue")) is int} - {issue}:  # an earlier pick's skip (done: Merged)
            skip = (rid, [e for e in ev if e.get("issue") == other], other)
            (lanes.setdefault((repo, other), []) if repo else loose).append(skip)  # the pass's repo is the pick's repo
    for rid, ev, issue in loose:
        key = max((k for k in lanes if k[1] == issue and k[0]), key=lambda k: lanes[k][0][0], default=(None, issue))  # ids start with their time
        lanes.setdefault(key, []).append((rid, ev, issue))  # (None, issue): an organizer from before stages named the repo
    out = []
    for (_, issue), js in lanes.items():
        js = sorted(((rid, ev) for rid, ev, _ in js), reverse=True)
        if any(e.get("event") == "organize_stage" for _, ev in js for e in ev):
            out.append(build_story(issue, js, runs))
    return sorted(out, key=lambda s: s["last"] or 0, reverse=True)


def up_next(org):
    """REQ-V390-03: each repo's newest `up_next` (organize.py#choose), newest repo first; a row that is not one is dropped."""
    out = {}
    for _, ev in org:
        held = set()  # stage() may hold the carried story after choose() journaled it next, in the same pass
        for e in reversed(ev):
            if e.get("event") == "organize_held":
                held.add(e.get("issue"))
            if e.get("event") == "up_next" and isinstance(e.get("repo"), str) and isinstance(e.get("picks"), list) and e["repo"] not in out:
                rows = [p for p in e["picks"] if isinstance(p, dict) and type(p.get("issue")) is int and p.get("why") in WHY]
                out[e["repo"]] = {"repo": e["repo"], "at": ts(e.get("ts")), "picks": [
                    {"issue": p["issue"], "title": p["title"][:TITLE_MAX] if isinstance(p.get("title"), str) else "", "at": ts(p.get("at")),
                     "why": "held" if p["why"] == "next" and p["issue"] in held else p["why"]} for p in rows]}
    return list(out.values())
