# v350 Control room — Design

The model stays in `orchestrator/board_model.py` ([REQ-V350-01] [REQ-V350-02] [REQ-V350-03]); the served page, health and
control are one new module, `orchestrator/board_live.py` ([REQ-V350-04] [REQ-V350-05] [REQ-V350-06]); `board_view.py`
renders the story lane, the health panel and the stop form, and its script swaps the page in place.

## Decisions (the builder's, for review)

- **Live is a process check, not a clock.** `os.kill(pid, 0)` and `ps -o etime=` give alive and start time with no new
  state; the minute of slack covers interpreter start before the journal's name is made. A pid reused later started after
  the stamp, so it reads dead.
- **Story runs come from the organizer's own journals.** No new event: `organize_stage` already names issue, feature and
  stage, `organize_task` names the child run, and `organize_held` marks a hold.
- **Rendered per request, versioned by stat.** `/v` hashes names, sizes and mtimes of the newest journals, the live runs'
  reports, STOP and the last health snapshot, so an idle poll costs stat calls, not a render.
- **Health runs in one background thread every 10 s** (`docker version`, `docker ps`), so a slow docker never blocks a
  page. The docker it asks is the one in the server's environment, the same the runs use when started from the same shell.
- **Control is STOP only.** The orchestrator already halts at the next dispatch or platform write on STOP; the page adds
  no new way to act. The token lives in the served page only; the Host check stops DNS rebinding, the Origin check stops a
  cross-site form.

## Tests

`orchestrator/tests/control_room_test.py`, run by G6 o8 (`orchestrator/tests/sections/board.sh`): journals in a temp
state dir, a fake `docker` on PATH, the server on an ephemeral port in a thread.
