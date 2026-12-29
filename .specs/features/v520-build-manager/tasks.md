# v520 Build manager — Tasks

Deploy impact: kit and orchestrator. Projects get the build manager's card, the roster row and the wording of
`parallel.md`, `next-task.md` and `escalate.md` on upgrade. Specter's factory carries the build manager's release into
the task's rerun, names the build manager on the order gate's hold, and lists under-specified tasks in the retro input.
No config key. No installer change.

## ▶ Resume here (2026-12-29)

- **Goal.** #597 seat 3: the build manager's work reaches the line. Batches, the fix-round cap and routed halts already
  run in code (design.md "Done already"); this story closes the three gaps in requirements.md's Why.
- **How.** One PR per task to `main`, through the bar (`main_bar.py`), as specter builds now. Tasks 1 and 2 touch
  `orchestrator/*`, which is guarded: built by hand on deep, reviewed deep and adversarially, briefed by
  `inspection.py brief`. Task 3 edits `kit/playbooks/parallel.md`, a trust-layer file: built by hand on deep, reviewed
  deep, recorded by the Board, named first under "Where to look". One task at a time: tasks 1 and 2 share `orchestrator/README.md`.
- **Decisions.** Q1 a, Q2 b, Q3 a and Q4 a, the coordinator's picks of 2026-12-29 (not the maintainer's words; design.md
  Decisions). Q3's reading goes on the card as the coordinator's, open to the maintainer's correction.
- **Gates.** Every task: its own check below, then `python3 kit/scripts/gates.py --specs .specs --head <sha> --base
  origin/main --scope origin/main`, rc captured, output under `$TMPDIR`; the gates line filled by `inspection.py
  gates-line`.

- [x] 1 **A seat's release reaches the rerun.** The record file and its digest row, the carry, the second-halt rule kept, the prompts' words · after: none — [REQ-V520-01] [REQ-V520-05]
  Touches: `orchestrator/route.py` (`release`, `NOTE_CARRIED`), `orchestrator/meeting.py` (`carry`, `second_halt`, the
  label), `orchestrator/escalate.py` (the release line), `orchestrator/prompts/manager.md` (the `release` line),
  `orchestrator/prompts/inspector.md` (a carried release settles only a two-way door inside the spec, cannot lower the bar),
  `orchestrator/tests/meeting_test.py`,
  `orchestrator/tests/dispatch_test.py`, `orchestrator/tests/sections/escalate.sh` (o22 runs release_test.py; o23a's and
  o23g's release lines), `orchestrator/tests/release_test.py` (new: meeting_test.py has no room), `orchestrator/README.md` (the `release` bullet).
  Goal: a rerun after the build manager's release gives its builder, fix, pass-list and inspector agents the seat's record
  Read: design.md A seat's release reaches the rerun, Q2; `orchestrator/route.py#release`, `#route`, `#released_once`;
  `orchestrator/meeting.py#board_release`, `#carry`, `#second_halt`; `orchestrator/resume.py#history`
  Do: red first: the release file and row, the carry and its label, the digest refusal, the pre-change row, both resets,
  both second-halt cases, an inspection seat's release (no file, `NOTE_RELEASED`) and the inspector's bar line fail; then
  the code; the build manager's note and release line only, the other seats keep "starts fresh". Guarded: built by hand on deep; deep adversarial review
  Verify: `cd orchestrator && python3 -B tests/release_test.py && python3 -B tests/meeting_test.py && python3 -B
  tests/dispatch_test.py && python3 -B tests/route_test.py` exits 0; then the full gates through `gates.py --head`
  Built 2026-12-29 (#597): `route.Route.route` keeps the build manager's quoted record and Decided by line (`seat_record`;
  none for another seat or a withheld record); `Route.release` writes it with `Route.keep_record`, which the Board's release
  now shares, posts `NOTE_CARRIED` and puts run and sha256 on the reset row; `Route.release_line` finds a live one;
  `meeting.Meeting.carry` proves either carry (`CARRIES`) and `second_halt` acts on the Board's only; `escalate.released_by`
  prints the line. `release_test.py` (9 tests) runs from o22; o23a's rerun now carries the record; 15 mutants, each red.
- [x] 2 **The order gate's hold names the build manager; the retro lists under-specified tasks.** One rung line; one retro line · after: 1 — [REQ-V520-02] [REQ-V520-03] [REQ-V520-05]
  Touches: `orchestrator/task_loop.py` (`order_gate`), `orchestrator/story_pr.py` (`retro_input`),
  `orchestrator/tests/order_gate_test.py`, `orchestrator/tests/inspection_test.py` (a retro input class),
  `orchestrator/README.md` (the order gate's hold and the retro input).
  Goal: a batch hold says the build manager decides it, and the retro hears which task needed the Planner's fix round
  Read: design.md The order gate's hold names the build manager, The retro hears which task was under-specified, Q1;
  `orchestrator/task_loop.py#order_gate`, `#hold_line`; `orchestrator/story_pr.py#retro_input`; `orchestrator/core.py#run_role`
  Do: red first: the rung line on a conflict and a red merge, `hold_line`'s rung, and the four retro cases fail; then the
  code. Guarded: built by hand on deep; deep adversarial review
  Verify: `cd orchestrator && python3 -B tests/order_gate_test.py && python3 -B tests/inspection_test.py` exits 0; then
  the full gates through `gates.py --head`
  Built 2026-12-29 (#597): `task_loop.py#order_gate` writes `escalation.RUNG.format(escalation.BUILD, escalation.SEAT)`;
  `story_pr.py#retro_input` adds the under-specified line below its table (a `dispatch` with role `planner` in any of the
  task's runs). order_gate_test checks both holds' rung and `hold_line`; inspection_test gains `RetroInputTest` (2 tests,
  the first of `retro_input`); 6 mutants, each red. Task 1's review advisory folded in: release_test checks manager.md.
- [x] 3 **Docs and proof.** The seat's line in the roster and the card, the playbooks, the org chart, the operating model page, CHANGELOG · after: 1, 2 — [REQ-V520-04]
  Touches: `kit/roles/README.md` (Seat today), `kit/roles/build-manager.md` (seat line; shell blocks per Q3, marked as the coordinator's reading),
  `kit/playbooks/parallel.md`, `kit/playbooks/next-task.md` (the "Until the code for that seat lands" line),
  `kit/playbooks/escalate.md` (Until the code lands), `docs/img/org-chart.svg` and `kit/docs/org-chart.html` (regenerated
  by `docs/design/docs_diagrams.py`), `docs/design/src/factory-operating-model.html`,
  `docs/design/factory-operating-model.html`, `docs/overview/deck/specter-overview.html` (one sentence), `docs/guardrails.md` (the prompt row), `CHANGELOG.md`.
  Goal: the docs say what the seat does in code and by hand, and what waits for the first live batch
  Read: design.md Spec and doc impact, Rollout, Proof; `kit/playbooks/parallel.md` (Changing this file);
  `docs/design/docs_diagrams.py` (the roster it reads)
  Do: docs only, from the code tasks 1 and 2 merged; trust-layer file `parallel.md`: built by hand on deep, deep review, recorded by the Board,
  first under "Where to look"; the final PR quotes one carried record from task 1's fixture and #597's seat row is
  updated by the coordinator after the merge
  Verify: `sh tests/gates.sh --only G4` exits 0; `grep -q "open to the maintainer's correction" kit/roles/build-manager.md`
  exits 0; `! grep -q "routed halts only" kit/roles/README.md
  kit/roles/build-manager.md` exits 0; then the full gates through `gates.py --head`
  Built 2026-12-29 (#597): the roster, the card (seat line; the shell-blocks line marked as the coordinator's reading),
  `next-task.md`, `escalate.md`, the guardrails prompt row, the operating model page, the deck sentence and CHANGELOG; the
  org chart regenerated. The `parallel.md` line is the Board's record (5 of 5 for A, on #597). Task 2's review advisory
  folded in: `RetroInputTest` puts task 4's planner run between two builder runs, so a mutant reading only a task's
  first or last run goes red. Review r1's blocker fixed: the card and design.md Q3 a say what the code does with a shell write.
