"""Factory board: one self-contained HTML page of the journals' runs. Stdlib only; never runs gh or touches the network.
board_model.py reads the journals into runs and steps, board_view.py renders them; this file writes the page."""
import os
import time
from pathlib import Path

import board_journey
import board_model
import board_next
import board_queue
import board_story
import board_view


def _asked(p, now, state_dir, repo=None):
    """A journal the query names: its run; None for an organizer's (no task_start), so the page follows the default."""
    try:
        ev = board_model.load_events(p)
        if not any(e.get("event") == "task_start" for e in ev) or repo and not board_story.of_repo(ev, repo):
            return None
        return board_model.brief_task(board_model.build_run(p.stem, ev, now), state_dir)
    except Exception as err:  # noqa: BLE001 - journal text is untrusted; as collect, a stub instead of a dead page
        return None if repo else board_model.unreadable_run(p.stem, err)


def followed(b, state_dir, run=None):
    """REQ-V380-07: the run the page follows, as a timeline: the one asked for (by its journal's name, even past the newest
    MAX_RUNS), else the live one, else the newest; None with no run."""
    r = next((x for x in b["runs"] if x["id"] == run), None) if run else None
    if r is None and run:
        p = next((p for p in (Path(state_dir) / "journal").glob("*.jsonl") if p.stem == run), None)  # never a path from the id
        r = _asked(p, b["now"], state_dir, b.get("only")) if p else None
    r = r or next((x for x in b["runs"] if x["live"]), None) or (b["runs"][0] if b["runs"] else None)
    # a journal from before run_setup names no models: config.json fills them in
    return board_journey.follow({**r, "models": r["models"] or b["models"]}, state_dir, b["lanes"]) if r else None


def lane(b, story):
    """REQ-V470-03: the lane (issue, repo) names, by comparison only; None when no journal does."""
    return next((s for s in b["lanes"] if (s["issue"], s["repo"]) == story), None)


def model(state_dir, now=None, config=None, run=None, story=None, served=False, repo=None):
    """The board's data: the journals' runs and story lanes, and the queue's parts when config.json has a queue; for one story
    ((issue, repo)) its tasks' timelines without their tool calls; for a run asked for, or the static page, the followed run.
    repo: that repository's only, without the queue: a project board may hold any repository's items (REQ-V530-05)."""
    b = board_model.collect(state_dir, now or time.time(), repo)
    b = {**b, **board_queue.parts(None if repo else board_queue.load(state_dir, config), bool(b["runs"])), "only": repo,
         "next_rail": board_next.block(b["up_next"], b["now"]),
         "state": str(state_dir), "run": run}
    if story:
        s = lane(b, story)
        tasks = sorted(s["tasks"], key=lambda r: r["start"] or 0) if s else ()
        return {**b, "lane": s, "timelines": [board_journey.follow({**r, "models": r["models"] or b["models"]}, state_dir, calls=False) for r in tasks]}
    return {**b, "follow": followed(b, state_dir, run) if run or not served else None}


def render(state_dir, now=None, config=None):
    return board_view.render(model(state_dir, now, config))


def write_file(path, text):
    """Atomic: a reader (the browser's refresh) never sees half a page; no tmp file is left on failure."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        tmp.write_text(text)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def write(state_dir, config=None):
    """config: the --config file the queue section is read from; None (the journal's own renders) reads state_dir/config.json."""
    write_file(Path(state_dir) / "board.html", render(state_dir, config=config))


# --- board --demo: a synthetic run in progress, so the design can be reviewed without spending on a real run ----------

DEMO_GATES = {
    "gate-0.out": [("G1 Shell syntax", "ok"), ("G2 Example specs lint and citations", "ok"),
                   ("G3 Selftest: installer, hook, citations, drift, report, uninstall", "bad"),
                   ("G4 Specter's own specs and README", "todo"), ("G6 Orchestrator selftest", "todo")],
    "gate-ok.out": [("G1 Shell syntax", "ok"), ("G2 Example specs lint and citations", "ok"), ("G3 Selftest", "ok"),
                    ("G4 Specter's own specs and README", "ok"), ("G6 Orchestrator selftest", "ok")],
}


def _demo_events(t0, plan):
    """Journal events from (event, seconds after t0, fields) rows, stamped like Journal.write does."""
    return [{**f, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0 + dt)), "event": k} for k, dt, f in plan]


def _demo_runs(now):
    def gen(dt, role, secs, cost, rnd=None, tok=(48_000, 6_100)):
        return [("dispatch", dt, {"role": role}),
                ("dispatched", dt + secs, {"role": role, "rc": 0, "seconds": secs, "timed_out": False, "report_exists": True}),
                ("usage", dt + secs, {"role": role, "input_tokens": tok[0], "output_tokens": tok[1], "total_cost_usd": cost})] \
            + ([("commit", dt + secs + 1, {"round": rnd})] if rnd is not None else [])
    live = [("task_start", 0, {"feature": "pay-204-refund-idempotency", "n": 2, "work": "/demo/work/live"})] \
        + gen(1, "inspector", 41.2, 0.38, 0) + gen(44, "builder", 196.4, 0.71, 0, (212_000, 18_400)) \
        + [("trust_check", 243, {"files": 4, "guarded": []}), ("gate", 371, {"rc": 1, "round": 0, "output": "gate-0.out"}),
           ("dispatch", 373, {"role": "builder"})]
    pushed = [("task_start", 0, {"feature": "pay-201-ledger-export", "n": 1, "work": "/demo/work/done"})] \
        + gen(1, "inspector", 33.0, 0.29, 0) + gen(36, "builder", 241.7, 0.88, 0, (260_000, 22_000)) \
        + [("trust_check", 280, {"files": 6, "guarded": []}), ("gate", 402, {"rc": 0, "round": 0, "output": "gate-ok.out"}),
           ("gates_green", 402, {"round": 0})] + gen(404, "inspector", 88.5, 0.64, None, (140_000, 9_000)) \
        + [("review", 493, {"round": 0, "blockers": 0, "advisories": 2}), ("pr", 497, {"path": "/demo/runs/done/pr.md", "ready_rc": 0}),
           ("pushed", 498, {"branch": "orch/pay-201-ledger-export/task-1"})]
    escalated = [("task_start", 0, {"feature": "pay-198-currency-rounding", "n": 3, "work": "/demo/work/esc"})] \
        + gen(1, "inspector", 29.8, 0.27, 0) + [("dispatch", 33, {"role": "builder"}),
           ("dispatched", 2733, {"role": "builder", "rc": -9, "seconds": 2700, "timed_out": True, "report_exists": False}),
           ("escalated", 2734, {"reason": "timeout after 2700s (builder)", "round": 0})]
    plans = [("20261129T141200-4242", now - 380, live), ("20261129T120500-4100", now - 7200, pushed),
             ("20261129T093000-3990", now - 18000, escalated)]
    gates = lambda p: DEMO_GATES.get(p) if isinstance(p, str) else None
    return [board_model.build_run(rid, _demo_events(t0, plan), now, gate_reader=gates, proc=lambda *_: None) for rid, t0, plan in plans]


def _demo_stories(now, runs):
    """Four stories round the demo's runs: one at Build, a task of one escalated, one whose spec waits, one merged."""
    def lane(issue, title, feature, rows):
        stage = lambda st: {"issue": issue, "repo": "example/shop", "stage": st, "step": st, "feature": feature}
        out = [("up_next", 0, {"repo": "example/shop", "picks": [{"issue": issue, "title": title, "at": None, "why": "next"}]})]
        for name, dt, f in rows:
            out.append(("organize_stage", dt, stage(f)) if name == "stage" else (name, dt, f))
        return _demo_events(0, out)
    spec = lambda t, usd, pr: [("stage", t, "spec"), ("dispatch", t, {"role": "planner", "model": "claude-opus-5-5"}),
                               ("dispatched", t + 92, {"role": "planner", "rc": 0, "seconds": 92}),
                              ("usage", t + 92, {"role": "planner", "total_cost_usd": usd}),
                               ("spec_pr_opened", t + 95, {"url": f"https://github.com/example/shop/pull/{pr}"}), ("stage", t + 96, "spec-review")]
    org = [("20261129T141100-1", lane(204, "Refunds are idempotent per request id", "pay-204-refund-idempotency",
                                         spec(now - 1500, 0.41, 209) + [("stage", now - 385, "tasks")])),
           ("20261129T140000-1", lane(207, "Partial captures settle before the daily cut-off", "pay-207-partial-captures", spec(now - 900, 0.38, 213))),
           ("20261129T120400-1", lane(201, "Export the ledger as CSV", "pay-201-ledger-export", spec(now - 9000, 0.35, 203) + [
               ("stage", now - 7230, "tasks"), ("story_pr_opened", now - 6700, {"issue": 201, "url": "https://github.com/example/shop/pull/212"}),
               ("stage", now - 6600, "close"),
               ("tip_gates", now - 6470, {"rc": 0}), ("stage", now - 6460, "review"), ("organize_skip", now - 3600, {"issue": 201, "why": "done"})])),
           ("20261129T092900-1", lane(198, "Currency rounding follows the minor-unit table", "pay-198-currency-rounding",
                                         spec(now - 19000, 0.33, 199) + [("stage", now - 18060, "tasks")]))]
    return board_story.build_stories(org, runs, proc=lambda rid: rid.endswith("141100-1"))


def _demo_queue(now):
    gh = "https://github.com/example/shop/"
    rows = [(204, "pay: refunds are idempotent per request id", "In progress", [gh + "pull/212"]),
            (206, "pay: settle partial captures before the daily cut-off", "In progress", []),
            (201, "pay: export the ledger as CSV", "In review", [gh + "pull/117"]),
            (198, "pay: currency rounding follows the minor-unit table", "Waiting on Nikos", []),
            (190, "ops: the sandbox registry needs a pull-through cache", "Blocked", []),
            (210, "pay: chargeback webhook retries with backoff", "Backlog", []),
            (211, "pay: reconcile payouts against the bank statement", "Backlog", []),
            (214, "docs: ADR for the outbox retention window", "Backlog", [])]
    rows += [(150 + i, f"done item {i}", "Done", []) for i in range(23)]
    items = [{"number": n, "title": t, "url": f"{gh}issues/{n}", "status": s, "milestone": "1.4.0 — payments hardening", "prs": p}
             for n, t, s, p in rows]
    return {"owner": "example", "project": 3, "fetched": now - 1500, "total": len(items), "items": items}


def demo_model(now):
    """The demo page's data; look_check draws one of its stories from it too."""
    models = {"planner": "claude-opus-5-5", "builder": "claude-sonnet-5-5", "inspector": "claude-opus-5-5"}
    prs = [{"number": 117, "title": "feat(pay): export the ledger as CSV", "url": "https://example.invalid/pr/117", "author": "specter-factory"}]
    runs = _demo_runs(now)
    lanes = _demo_stories(now, runs)
    b = board_model.summarize(runs, now, prs, escalated=lambda r: True, stories=lanes, costs=[c for s in lanes for c in s["costs"]])
    return {**b, "follow": board_journey.follow(b["live"][0], None, b["lanes"]), "models": models, "demo": True, **board_queue.parts(_demo_queue(now), True)}


def demo(state_dir, now=None):
    """Write board-demo.html from synthetic runs; reads no state and writes nothing else."""
    out = Path(state_dir) / "board-demo.html"
    write_file(out, board_view.render(demo_model(now or time.time())))
    return out
