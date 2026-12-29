#!/usr/bin/env python3
"""specter_run: run a spec's tasks through planner, builder and inspector agents. Exit: 0 done, 1 escalated, 2 bad input, 3 stopped.
The CLI only: the library is core.py."""
import sys
sys.dont_write_bytecode = True
import argparse
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import batch
from core import STATE, Journal, _show, _term_to_exit, load_config, preconditions, ready_tasks, touches
from halt import Halt
from spec_station import by_hand
from workspace import Workspace, box_refused


def plan(repo, feature, cfg):
    fails = preconditions(repo, feature)
    if fails:
        print("preconditions: FAIL", *[f"  - {f}" for f in fails], sep="\n")
        return 1
    base = f".specs/features/{feature}"
    ready = ready_tasks(_show(repo, f"{base}/tasks.md"))
    print("preconditions: ok")
    print("ready: " + (", ".join(map(str, ready)) or "none"))
    design, tasks_md = _show(repo, f"{base}/design.md"), _show(repo, f"{base}/tasks.md")
    for n in ready:
        print(f"  task {n}: touches: {touches(design, n) or 'none declared (runs alone)'}")
    first = batch.form(ready, lambda n: touches(design, n), cfg["max_agents"])  # v090 task 14: offline; the organizer runs it (v490)
    print(f"batch: {', '.join(map(str, first)) or 'none'} (max_agents {cfg['max_agents']}; worst case {len(first) * cfg['max_dispatches']} dispatches)")
    # #754: say which ready tasks name a guarded path (by-hand, or held for review: v450) before any dispatch. The run's own
    # guard (Workspace.guarded) on this checkout (tiers.py and the Gates rows as checked out, autonomy.md at HEAD), so plan and
    # the trust check agree on what is guarded.
    here = SimpleNamespace(base_wt=repo, sandbox=repo, base="HEAD", journal=SimpleNamespace(write=lambda *a, **k: None))
    try:
        lines = by_hand(tasks_md, design, lambda paths: Workspace.guarded(here, paths), lambda paths: Workspace.held(here, paths, cfg["runtime"]),
                        lambda paths: [p for p in paths if box_refused([p], extra=cfg.get("box_refuses", ()))])[0]
    except Halt as e:
        lines = [f"guard check skipped: {e.reason}"]
    for line in lines:
        if not line.startswith("Task ") or int(line.split()[1]) in ready:
            print(f"  warning: {line}")
    return 0


RUN_ID = re.compile(r"\d{8}T\d{6}-\d+")  # a journal's file name, so an id is never a path


def settle(run_id, note, state=STATE):
    """[REQ-V370-08] (#808): a task the maintainer finished by hand leaves Waiting on you. One `settled` line in the escalated run's
    own journal, read by the board only: never a `reset`, which resume would read as a cut and skip its platform checks. A
    `specter:escalated` label still holds the task until a maintainer removes it (docs/run-the-factory.md, Holds)."""
    import board_model
    path = Path(state) / "journal" / f"{run_id}.jsonl"
    ev = board_model.load_events(path) if RUN_ID.fullmatch(run_id) else []
    end = next((i for i in range(len(ev) - 1, -1, -1) if ev[i].get("event") in board_model.END), None)
    if end is None or ev[end]["event"] != "escalated":
        print(f"settle: {run_id} names no run that ended escalated: nothing written", file=sys.stderr)
        return 2
    if any(e.get("event") in ("reset", "settled") for e in ev[end:]):
        print(f"settle: {run_id} is already settled: nothing written")
        return 0
    first = next((e for e in ev if e.get("event") == "task_start"), {})
    if path.read_bytes()[-1:] != b"\n":  # a torn last line: start ours on a line of its own
        with open(path, "a") as f:
            f.write("\n")
    Journal(run_id, state).write("settled", feature=first.get("feature"), n=first.get("n"), repo=first.get("repo"), note=note)
    print(f"settled {run_id} ({first.get('feature')}, task {first.get('n')}): it leaves Waiting on you; a specter:escalated label "
          "still holds the task until a maintainer removes it")
    return 0


def main(argv=None, state=STATE):
    p = argparse.ArgumentParser(prog="specter_run.py", description=__doc__)
    p.add_argument("--config", type=Path, default=STATE / "config.json")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan", help="plan a feature").add_argument("feature")
    t = sub.add_parser("task", help="run one task of a feature")
    t.add_argument("feature")
    t.add_argument("n", type=int)
    t.add_argument("--sandbox", type=Path, required=True)
    t.add_argument("--plan", type=int, help="plan issue number: turns platform mode on (needs config platform, runtime container)")
    t.add_argument("--batch", help="the batch this run is one of: recorded on task_start")
    t.add_argument("--budget", type=float, help="the story's USD budget for this run, in place of organize.story_usd (the organizer passes it)")
    b = sub.add_parser("board", help="write ~/.specter-run/board.html")
    b.add_argument("--open", action="store_true")
    b.add_argument("--demo", action="store_true", help="write board-demo.html from a synthetic run instead")
    b.add_argument("--refresh-queue", action="store_true", help="first fetch the project board into queue.json (runs gh)")
    b.add_argument("--refresh-prs", action="store_true", help="first fetch the config repo's PRs that wait for a human into prs.json (runs gh)")
    v = sub.add_parser("serve", help="the control room: the board, live, health and STOP at http://127.0.0.1:<port>/")
    v.add_argument("--port", type=int, default=8765)
    v.add_argument("--detach", action="store_true", help="start it in its own session (pid file and log in ~/.specter-run); once only")
    v.add_argument("--stop", action="store_true", help="stop the one --detach started")
    v.add_argument("--repo", help="owner/name: a page of that repository only; it runs beside the page of them all, on a port of its own")
    k = sub.add_parser("cache", help="fill the config's gate_cache from the default branch's tip (or --ref), proven by an offline gate run")
    k.add_argument("--ref", help="a commit the maintainer trusts, instead of the tip of origin/<default branch>")
    s = sub.add_parser("settle", help="a task the maintainer finished by hand: its escalated run leaves Waiting on you")
    s.add_argument("run_id")
    s.add_argument("--note", required=True, help="why, e.g. 'landed by hand in #12'")
    args = p.parse_args(argv)
    if args.cmd == "settle":
        return settle(args.run_id, args.note, state)
    if args.cmd == "serve":
        import board_live
        import board_prs
        if args.repo is not None and not board_prs.REPO.fullmatch(args.repo):
            print("serve: --repo takes owner/name", file=sys.stderr)
            return 2
        return (board_live.stop(STATE, args.repo) if args.stop else board_live.detach(STATE, args.port, args.repo) if args.detach
                else board_live.serve(STATE, args.port, args.repo))
    _term_to_exit()
    if args.cmd == "board":
        import board, board_prs, board_queue
        rc = (args.refresh_queue and board_queue.refresh(STATE, board.write_file, args.config)) or \
            (args.refresh_prs and board_prs.refresh(STATE, board.write_file, args.config))
        if rc:
            return rc
        page = board.demo(STATE) if args.demo else STATE / "board.html"
        if not args.demo:
            board.write(STATE, args.config)
        print(page)
        if args.open:
            import webbrowser
            webbrowser.open(page.as_uri())
        return 0
    cfg = load_config(args.config, token=args.cmd != "cache")  # the fill dispatches no agent
    if args.cmd == "plan":
        return plan(Path.cwd(), args.feature, cfg)
    if getattr(args, "budget", None) is not None:
        cfg["story_usd"] = args.budget
    journal = Journal(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + f"-{os.getpid()}")
    if args.cmd == "cache":  # the maintainer's own command: the only path to the fill (fill_reach_test.py)
        import core, depcache
        return depcache.fill(cfg, Path.cwd(), args.ref, {**core.child_env(*core.GATES_ENV_EXTRA), "PYTHONDONTWRITEBYTECODE": "1"}, journal)
    from task import run_task
    plat = None
    if args.plan is not None:
        import platform_gh
        plat, rc = platform_gh.start(cfg, args.plan, journal)  # mints the token and reads the stop label before any dispatch
        if rc is not None:
            return rc
    try:
        return run_task(cfg, Path.cwd(), args.feature, args.n, args.sandbox.resolve(), journal, plat, batch=args.batch)
    finally:
        if plat:
            plat.close()


if __name__ == "__main__":
    sys.exit(main())
