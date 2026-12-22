# v370 Control room — Design

The model stays in `orchestrator/board_model.py` ([REQ-V370-01] [REQ-V370-02] [REQ-V370-03]); the served page, health and
control are one new module, `orchestrator/board_live.py` ([REQ-V370-04] [REQ-V370-05] [REQ-V370-06]); `board_view.py`
renders the story lane, the health panel and the stop form, and its script swaps the page in place.

Readable at a glance ([REQ-V370-07]): `board_view.header` writes the top line from the live step's label and role and
carries the `explain` fold; `run_section` takes the run's watch entry, so the agent's calls sit with their run; the health
panel keeps one summary line and the STOP form outside a `Details` fold. The words come from the one table in
`kit/scripts/specter_style.py#STATES`, so every page says `failed` and `delivered`. The script records each `details[id]`
open state in sessionStorage and reapplies it after a swap.

Settled by hand ([REQ-V370-08]): a seat's release already ends a run's journal with a `reset` line after `escalated`
(`orchestrator/route.py#Route.release`), which the board reads. `settle` writes a `settled` line instead, into the escalated
run's own journal, and the board reads either after the run's end line as settled. A `reset` was the first choice and was
dropped in review: resume cuts its history at the last `reset`, so a hand-written one would turn rows 7, 8a and 14a (a
merged bot PR, a hold cleared by a non-maintainer) into a fresh run and lift the release bound on an unverified line.
`settled` reaches no reader but the board, so resume and the `specter:escalated` hold stay exactly as they were. A finished
run's duration and its escalation's date end at its end line, so a settle a day later stretches neither. A page button
was left out: it would need the Stop form's token, Host and Origin checks, and the driving agent already runs commands.

The project board ([REQ-V370-09]): it is the maintainer's planning board, read by `board --refresh-queue`; the organizer
picks only `specter:pick` issues (`orchestrator/organize.py`), so the rail entry is named for what it is and the explainer
says the factory takes no work from it. `board_view.header` adds that term only when `board_queue.parts` gave a rail entry.

Before a task started ([REQ-V370-10]): resume writes `reconciled` before `task_start`, and a halt row, or a failed egress
start, goes to `escalate`, which writes the brief to `work/<run-id>/escalation.md`, the only place that names the task.
The board reads the task from the brief's first line rather than from a new journal field: resume counts a journal as the
task's history when any line names its feature, task and repo, so a named `escalated` line would join resume's reading.
A row-2 hold adds no wait while an older escalation of its task waits: an organizer pass retries a held task, and each
retry's row 2 says what that escalation says. Other halt rows (9, 10, the unexpected ones) ask something new and wait. A
journal gone unparsable is kept as unreadable, since something wrote it; an empty one never had a line. `board_model.py`
was at 396 of its 400 lines, so the gate-output readers moved to `orchestrator/board_gates.py`, re-exported unchanged.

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
