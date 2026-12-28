# v470 Board on demand — Tasks

Deploy impact: kit and orchestrator. Projects get `kit/scripts/convene.py` (`brief`, `call`) and the Board card's Lenses
table on upgrade. Specter's factory convenes the Board on a seat's `board` call, carries the call into the next run, and
sends `decision` halts to the build manager first. No config key. No installer change.

## ▶ Resume here (2026-12-28)

- **Goal.** #597 seat 4: the Board meets on a written question, in a session with `convene.py` and in the factory on a
  seat's `board` call, and returns one call or up to 3 ranked options for the maintainer.
- **How.** One PR per task to `main`, through the bar (`main_bar.py`), as specter builds now. Task 1 is `kit/scripts/*`
  (the trust row): built by hand on deep, reviewed deep and adversarially, briefed by `inspection.py brief`. Tasks 2 and
  3 touch `orchestrator/*`, which is guarded: built by hand on deep, reviewed deep and adversarially. Waves: 1; then 2;
  then 3; then 4 and 5.
- **Decisions.** Q1 to Q4 open (design.md Decisions); the tasks build the recommended options until decided otherwise.
- **Gates.** Every task: its own check below, then `python3 kit/scripts/gates.py --specs .specs --head <sha> --base
  origin/main --scope origin/main`, rc captured, output under `$TMPDIR`; the gates line filled by `inspection.py
  gates-line`.

- [ ] 1 **The kit tool.** `convene.py brief` and `call`, the card's Lenses table — [REQ-V470-01] [REQ-V470-02]
  Touches: new `kit/scripts/convene.py`, new `tests/convene_test.py`, `kit/roles/board.md` (Lenses table),
  `tests/sections/track.sh` (one line running the test), `docs/reference.md` (one line).
  Goal: a session convenes the Board on a question file and gets the record or the escalation to paste
  Read: design.md The kit tool, Q1, Q3; `kit/scripts/inspection.py` (`brief`'s shape, `opts`); `kit/playbooks/escalate.md`
  (the two templates); `docs/retro/board-brief.md` (the lens rows)
  Do: red first: the brief and call cases fail (no script); then the script. Trust layer: built by hand on deep; deep
  adversarial review. Python 3.8, at most 500 lines
  Verify: `python3 tests/convene_test.py` exits 0; the mutants the PR names each turn a case red; then the full gates
  through `gates.py --head`
- [ ] 2 **The Board in the factory.** A seat's `board` call with a question convenes five lenses; the counted call or split · after: 1 — [REQ-V470-03] [REQ-V470-05]
  Touches: new `orchestrator/convene.py`, `orchestrator/route.py` (`route`, `parse_call`'s question), `orchestrator/dispatch.py`
  (the `board` role joins the seats), new `orchestrator/prompts/lens.md`, `orchestrator/prompts/manager.md` (the
  question), `orchestrator/tests/route_test.py`. Shell (the controller): o23.
  Goal: a Board-rung call from a seat is decided by the Board, and a split reaches the maintainer as ranked options
  Read: design.md The factory, Convene, A split; `orchestrator/route.py`; `orchestrator/follow_up.py` (the child);
  `orchestrator/dispatch.py#dispatch_once`
  Do: red first: route_test's Board cases fail; then the mixin. Guarded: built by hand on deep; deep adversarial review
  Verify: `cd orchestrator && python3 tests/route_test.py` exits 0; o23 by the controller; then the full gates
- [ ] 3 **The call carried forward.** The next run reads it; `decision` goes to the build manager · after: 2 — [REQ-V470-04] [REQ-V470-06]
  Touches: `orchestrator/route.py` (`release` under the `board` marker), `orchestrator/resume.py` (`history` reads the
  `board` reset row), the run's input setup (`board-call.md`), the prompt templates that list inputs,
  `orchestrator/escalation.py` (RUNGS), `orchestrator/tests/route_test.py`. Shell (the controller): o23.
  Goal: the next run reads the Board's call; a second halt goes to the maintainer; a `decision` halt has a convener
  Read: design.md A call, `decision` halts, Q2, Q4; `orchestrator/resume.py#history`; `orchestrator/escalate.py`
  Do: red first; guarded: built by hand on deep; deep adversarial review
  Verify: `cd orchestrator && python3 tests/route_test.py` exits 0; o23; then the full gates
- [ ] 4 **The seat on paper.** Roster, card, playbook, org chart · after: 3 — [REQ-V470-07]
  Touches: `kit/roles/README.md`, `kit/roles/board.md`, `kit/playbooks/escalate.md`, `docs/design/docs_diagrams.py`
  (ROSTER), `kit/docs/org-chart.html`, `orchestrator/README.md`, `CHANGELOG.md`.
  Goal: the docs say where the Board runs, and nothing still says "retros only"
  Read: design.md Spec and doc impact
  Do: edit; regenerate the chart (`python3 docs/design/docs_diagrams.py`)
  Verify: `sh tests/gates.sh --only G4` exits 0; `grep -c "retros only" kit/roles/README.md` prints 0
- [ ] 5 **Proof.** The kit tool decides one real open question of this repo; the eval · after: 1 — [REQ-V470-08] [REQ-V470-09]
  Touches: new `docs/evals/<date>-v470-board-proof.md`.
  Goal: a real question decided by five lenses and a count, posted on its issue, with the cost
  Read: design.md What each step costs and saves
  Do: pick an open trade-off on the board (the coordinator names it); write the question file; run `brief`; dispatch five
  fresh agents; run `call`; post the output on the issue; write the eval
  Verify: the eval's table; the posted record or escalation on the issue
