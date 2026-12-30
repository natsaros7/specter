"""The board's story lanes (v370, REQ-V370-02): the organizer's journals grouped by issue, with the stage, the hold, the
feature's task runs, the spend against the story cap and what board_stations.py needs for the five stations (v470). Stdlib
only; journal text is untrusted, as in board_model."""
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
STAGE_OF = {"bar-merge": "tasks", "decision": "tasks", "final": "close"}
OWN = ("organize_stage", "organize_held")  # the events of a pass that worked this story, not one that skipped it


def cap_of(config):
    """organize.story_usd of a run's config file; 15 (config.load_config's default) when it cannot be read."""
    try:
        v = json.loads(Path(config).read_text()).get("organize", {}).get("story_usd", 15)
    except (OSError, TypeError, ValueError, AttributeError, RecursionError):
        return 15
    return v if type(v) in (int, float) else 15


def _dry(ev):
    """A dry pass (--dry-run) reads the story and moves nothing: its stage and its hold say nothing about it (REQ-V470-01)."""
    return any(e.get("event") == "organize_stage" and e.get("dry_run") is True for e in ev)


def _spec(ev):
    """(seconds or None, model or None) of the planner's dispatches in the organizer's own journals."""
    secs = [n for e in ev if e.get("event") == "dispatched" and e.get("role") == "planner" and (n := num(e.get("seconds"))) is not None]
    model = next((e["model"] for e in ev if e.get("event") == "dispatch" and e.get("role") == "planner" and isinstance(e.get("model"), str)), None)
    return sum(secs) if secs else None, model


def _url(ev, name):
    return next((e["url"] for e in reversed(ev) if e.get("event") == name and isinstance(e.get("url"), str)
                 and e["url"].startswith("https://")), None)


def build_story(issue, js, runs, proc=alive):
    """js: [(run id, events)] of one issue's organizer journals, newest first; runs: the task runs, newest first; None when only dry
    passes read it."""
    js = [(rid, j) for rid, j in js if not _dry(j)]
    ev = [e for _, j in reversed(js) for e in j if e.get("issue") in (None, issue)]  # oldest first; another pick's skip is not ours
    stages = [e for e in ev if e.get("event") == "organize_stage"]
    if not stages:
        return None
    feature = next((e["feature"] for e in reversed(stages) if isinstance(e.get("feature"), str)), None)
    tail = next((e for e in reversed(ev) if e.get("event") in ("organize_stage", "organize_held", "story_end")
                 or (e.get("event") == "organize_skip" and e.get("why") == "done")), {})
    stage = str(stages[-1].get("stage"))
    if tail.get("event") == "organize_skip":
        stage = "done"
    elif tail.get("event") == "story_end" and stage == "close":  # the close pass ends with it: what is left is the final review
        stage = "review"
    repo = next((str(e["repo"]) for e in reversed(stages) if e.get("repo")), "")
    tasks = [r for r in runs if feature and r["feature"] == feature and r.get("repo") in (None, repo)]  # older task_start names no repo
    costs = [(ts(e.get("ts")), c) for e in ev if e.get("event") == "usage" and (c := num(e.get("total_cost_usd"))) is not None]
    config = next((r["config"] for r in tasks if r.get("config")), None) or next(
        (e["config"] for e in reversed(ev) if e.get("event") == "run_setup" and isinstance(e.get("config"), str)), None)
    times = [t for t in (ts(e.get("ts")) for e in ev if e.get("event") != "organize_skip") if t is not None]
    marks = [(ts(e.get("ts")), str(e.get("stage"))) for e in stages]
    closes = [t for t, st in marks if st == "close" and t is not None]
    gated = next((e for e in reversed(ev) if e.get("event") == "tip_gates"), None)
    secs, model = _spec(ev)
    after = ev[ev.index(stages[-1]):]
    done = next((ts(e.get("ts")) for e in after if e.get("event") == "organize_skip" and e.get("why") == "done"), None)
    return {"issue": issue, "repo": repo, "feature": feature or "?", "title": "",
            "stage": STAGE_OF.get(stage, stage), "decision": stage == "decision", "step": str(stages[-1].get("step", "")),
            "held": str(tail.get("reason") or "held") if tail.get("event") == "organize_held" else None,
            "live": any(proc(rid) for rid, j in js if any(e.get("event") in OWN for e in j)),  # a task run is a live pass's child
            "tasks": tasks, "costs": costs, "spent": sum(c for _, c in costs) + sum(r["cost"] for r in tasks),
            "cap": cap_of(config) if config else 15, "start": times[0] if times else None, "last": times[-1] if times else None,
            "marks": marks, "ended": done, "spec_s": secs, "spec_model": model,
            "spec_pr": _url(ev, "spec_pr_opened"), "story_pr": _url(ev, "story_pr_opened"),
            "close_at": closes[-1] if closes else None, "gated": gated and (ts(gated.get("ts")), gated.get("rc"))}


def of_repo(ev, repo):
    """REQ-V530-05: whether a journal is of repo alone. One that names no repository, or two, is of none: showing less is a nuisance,
    another project's text is a leak."""
    return {e.get("repo") for e in ev if e.get("repo")} == {repo}


def build_stories(org, runs, proc=alive):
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
        story = build_story(issue, js, runs, proc)
        if story:
            out.append(story)
    said = titles(org)
    for s in out:
        s["title"] = said.get((s["repo"], s["issue"]), "")
    return sorted(out, key=lambda s: s["last"] or 0, reverse=True)


def titles(org):
    """(repo, issue) -> the issue's title as the newest pick order that names it carried it: untrusted, cut at the journal."""
    out = {}
    for _, ev in org:
        for e in reversed(ev):
            if e.get("event") == "up_next" and isinstance(e.get("repo"), str) and isinstance(e.get("picks"), list):
                for p in e["picks"]:
                    if isinstance(p, dict) and type(p.get("issue")) is int and isinstance(p.get("title"), str) and p["title"].strip():
                        out.setdefault((e["repo"], p["issue"]), p["title"][:TITLE_MAX])
    return out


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
