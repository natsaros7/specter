# v480 Board on demand — Tasks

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
- **Decisions.** Q1 a, Q2 b, Q3 b and Q4 b, decided 2026-12-28 by the coordinator on the maintainer's delegation (#76),
  Q2 and Q4 amended at the spec review (design.md Decisions). Every meeting's record shows its USD and seconds.
- **Gates.** Every task: its own check below, then `python3 kit/scripts/gates.py --specs .specs --head <sha> --base
  origin/main --scope origin/main`, rc captured, output under `$TMPDIR`; the gates line filled by `inspection.py
  gates-line`.

- [x] 1 **The kit tool.** `convene.py brief` and `call`, the card's Lenses table — [REQ-V480-01] [REQ-V480-02]
  Touches: new `kit/scripts/convene.py` (`brief` with `--card` and `--answer-path`, `call` with the hand-off), new
  `tests/convene_test.py`, `kit/roles/board.md` (Lenses table),
  `tests/sections/track.sh` (one line running the test), `docs/reference.md` (one line).
  Goal: a session convenes the Board on a question file and gets the record or the escalation to paste
  Read: design.md The kit tool, Q1, Q3; `kit/scripts/inspection.py` (`brief`'s shape, `opts`); `kit/playbooks/escalate.md`
  (the two templates); `docs/retro/board-brief.md` (the lens rows)
  Do: red first: the brief and call cases fail (no script); then the script. Trust layer: built by hand on deep; deep
  adversarial review. Python 3.8, at most 500 lines
  Verify: `python3 tests/convene_test.py` exits 0; the mutants the PR names each turn a case red; then the full gates
  through `gates.py --head`
  Built 2026-12-28 (#371): `kit/scripts/convene.py`, `tests/convene_test.py` (21 cases, G3 section 33f, listed in
  `tests/sections.order`), the Lenses table in `kit/roles/board.md`, `docs/reference.md`. 48 mutants red; green on
  Python 3.8. The json also carries `door`, which tasks 2 and 3 read. Deep review round 1 (BLOCKED): a `Reason:` line in
  backticks, as the brief itself showed it, was not read, so a maintainer lens's veto dropped and four votes became the
  call; a Reason line is now read with its decoration aside. Round 2 (BLOCKED): that fix counted any line labelled
  Reason, so a bulleted note beside the listed reason dropped the veto again; only a line naming a listed reason
  counts now. Also: an `--answer-path` without `{lens}` exits 2 (one
  answer counted five times), an `--out` naming a file exits 2, briefs and output are UTF-8 under any locale, a tie the
  recommendation did not break no longer claims it did, and a hand-off call says so.
- [x] 2 **The Board in the factory.** A seat's `board` call with a question convenes five lenses; the counted call or split · after: 1 — [REQ-V480-03] [REQ-V480-05]
  Touches: new `orchestrator/meeting.py`, `orchestrator/route.py` (`route`, `parse_call`'s `question`, the docstring's
  bounds), `orchestrator/dispatch.py` (a read-only `board` role set at every seat check: runner, cap, worktree, usage;
  the seat comment), new `orchestrator/prompts/lens.md`,
  `orchestrator/prompts/manager.md` (the question, hand-off options), `orchestrator/tests/route_test.py`, new
  `orchestrator/tests/meeting_test.py`. Shell (the controller): o23.
  Built also: `orchestrator/task.py` (the mixin), `orchestrator/kitload.py` (`KIT_SURFACE` names the Board card),
  `orchestrator/fakes/manager.py` (a lens answer, `boardq`), `orchestrator/tests/dispatch_test.py`,
  `orchestrator/tests/sections/escalate.sh` (o23 f); task 1's follow-ups in `kit/scripts/convene.py` and
  `tests/convene_test.py`; task 5's review wording in the eval.
  Goal: a Board-rung call from a seat is decided by the Board, and a split reaches the maintainer as ranked options
  Read: design.md Convene, Bounds, A split or a hand-off; `orchestrator/route.py`; `orchestrator/follow_up.py` (the child);
  `orchestrator/dispatch.py#dispatch_once`; `orchestrator/core.py#child_env`; `orchestrator/workspace.py#at_base`
  Do: red first: route_test's Board cases fail; then the mixin. Guarded: built by hand on deep; deep adversarial review
  Verify: `cd orchestrator && python3 tests/route_test.py && python3 tests/meeting_test.py` exits 0; o23 by the
  controller; then the full gates
  Built 2026-12-28 (#371): `meeting.Meeting.convene` (named `meeting`, since a `convene` module would be shadowed by
  the kit script on the path). route_test 3 new (the question); meeting_test 18 (the Board's hold, split, hand-off, a
  live release, each failure note, a child in `-I`, partial cost; split from route_test for the 400-line budget),
  dispatch_test 3 new (a lens on `runners.planner` at the cap, its worktree trip, its cost), convene_test 24, o23 f.
  41 mutants red; Python 3.8 green. Task 1's follow-ups: the record cuts at a word with `...`, the ask ends at its
  first paragraph, and a `maintainer` vote needs at least one listed reason (the round 3 reviewer's suggestion on
  #915, the coordinator's OK).
- [x] 3 **The call carried forward.** The next run reads it; `decision` goes to the build manager · after: 2 — [REQ-V480-04] [REQ-V480-06]
  Touches: `orchestrator/route.py` (`release` takes marker, note, rung and reset row and reads `own(h)`; `own(h)`; the
  live Board release check), `orchestrator/resume.py` (`history` returns the reset line with its run id and sha256),
  `orchestrator/escalate.py` (the second-halt rule before `routable`; `own(h)` in the release line it prints; the release
  call), `orchestrator/spec_station.py` (`StorySeat.own`), the run start in `orchestrator/task.py`
  (after the claim: read `board-call.md`, check the digest, before any dispatch), `orchestrator/dispatch.py`
  (`{board_call}`), `orchestrator/prompts/builder.md`, `planner-fix.md`, `passlist.md` and `inspector.md`,
  `orchestrator/tests/route_test.py`, `orchestrator/tests/resume_test.py`. Shell (the controller): o23.
  Built also: `orchestrator/meeting.py` (`board_release`, `carry`, `second_halt`; the task 2 review's advisories),
  `orchestrator/tests/meeting_test.py`, `orchestrator/tests/dispatch_test.py`, o22a and o22g (a spec decision now reaches
  the build seat).
  Goal: the next run reads the Board's call; a second halt goes to the maintainer; a `decision` halt has a convener
  Read: design.md A call, A live Board release, The next run, `decision` halts, Q2, Q4; `orchestrator/resume.py#history`;
  `orchestrator/route.py#released_once`; `orchestrator/escalate.py`
  Do: red first; guarded: built by hand on deep; deep adversarial review
  Verify: `cd orchestrator && python3 tests/route_test.py` exits 0; o23; then the full gates
  Built 2026-12-28 (#371): meeting_test 32 (14 new: the release with its file and digest, a masked, withheld or cut
  record, the carry and each digest refusal, a run id that leaves the work dir, a maintainer reset, the second halt, a
  decision's build seat, and the task 2 review's guards), route_test 37 (3 new), resume_test (the line), dispatch_test
  25 (1 new: the four prompts), o22a and o22g, o23 f and g. 42 mutants red. The spec review's round 3 advisories: the
  reset line, `own(h)` only where a seat acts, the second-halt rule off without a platform and off for a maintainer-rung
  halt. `release` takes no key argument (both write the same key) and names its note `said`, since a routed `note` would
  bind to it. The task 2 review's five advisories (#371) are in: the question note only on convene.py's own refusal of
  its shape, `unknown` cost with the reported count, and the guards' cases.
- [x] 4 **The seat on paper.** Roster, card, playbook, org chart · after: 3 — [REQ-V480-07]
  Touches: `kit/roles/README.md`, `kit/roles/board.md`, `kit/playbooks/escalate.md`, `docs/design/docs_diagrams.py`
  (ROSTER), `kit/docs/org-chart.html`, `orchestrator/README.md`, `CHANGELOG.md`.
  Goal: the docs say where the Board runs, and nothing still says "retros only"
  Read: design.md Spec and doc impact
  Do: edit; regenerate the chart (`python3 docs/design/docs_diagrams.py`)
  Verify: `sh tests/gates.sh --only G4` exits 0; `! grep -q "retros only" kit/roles/README.md kit/roles/board.md` exits 0
  Built 2026-12-28 (#371): the roster, the Board card's seat line and Inputs and outputs, the escalate playbook's step 4
  (`convene.py brief`, five fresh agents, `convene.py call`) and Until the code lands (the meeting, the carried call, a
  task's `decision` at the build manager), the org chart, the ladder, the roadmap, the operating model and the
  orchestrator README. The overview deck and `docs/overview/factory.html` follow at the 0.18 release refresh.
- [x] 5 **Proof.** The kit tool decides one real open question of this repo; the eval · after: 1 — [REQ-V480-08] [REQ-V480-09]
  Touches: new `docs/evals/<date>-v480-board-proof.md`.
  Goal: a real question decided by five lenses and a count, posted on its issue, with its USD and seconds
  Read: design.md What each step costs and saves
  Do: pick an open trade-off on the board (the coordinator names it); write the question file; run `brief`; dispatch five
  fresh agents; run `call`; post the output on the issue; write the eval
  Verify: the eval's table; the posted record or escalation on the issue
  Built 2026-12-28 (#371): `docs/evals/2026-12-28-v480-board-proof.md`. The coordinator named #893; five fresh
  lens agents voted A (change the docs) 5 to 0, and the record is posted on #893. 1.86 USD and 364 s for the five
  dispatches at list price; five hand steps remain, three of which the factory path removes.
