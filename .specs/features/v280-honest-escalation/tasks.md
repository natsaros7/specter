# v280 Honest escalation — Tasks

Deploy impact: orchestrator only. Specter's factory gets a cause on every escalation, story holds that reach the manager
seats, factory defects filed as issues, retries outside the AI-run budget, one reformat dispatch per format slip, and a
spec station that refuses tasks the box cannot run. No kit script, installer, config key or label changes.

## ▶ Resume here (2026-12-18)

- **Goal.** #686 v1: the manager seats are honest. Every stop reaches the right rung with a true cause, story holds can
  reach a seat, and no seat releases a factory defect (#687, #688, #689, #690, #654, #661).
- **How.** Story branch `story/honest-escalation/integration` from `main`; task branches
  `story/honest-escalation/task-<n>`. Every task touches `orchestrator/*` (guarded): built by hand on deep, reviewed deep.
  Shell is the controller's: each builder writes the exact lines into its PR, the controller pastes them. Waves: 1; then 2
  and 3; then 4 and 5; then 6. If v266 (#682) lands first, rebase on it: its Workspace object moves code these tasks edit.
- **Decisions.** D1 to D10 in design.md, decided 2026-12-18 by the planner on the maintainer's delegation (#686).
- **Gates.** Every task: its own check below, then `python3 kit/scripts/gates.py --specs .specs --head <sha> --base
  origin/story/honest-escalation/integration`, rc captured, output under `$TMPDIR`; the PR handed over with `handover.py`.

- [x] 1 **One map with a cause.** `KINDS` carries a cause; `Held` takes a kind; tip faults use the task rungs — [REQ-V280-01] [REQ-V280-02]
  Goal: a fault lands on one rung wherever it happens, and every stop says whose fault it was
  Read: design.md The map with a cause, D1 to D3; `orchestrator/escalation.py#rung`; `orchestrator/task_loop.py#Held`;
  `orchestrator/operations.py#tip_run`; `orchestrator/gaterun.py#gates`; `orchestrator/organize.py#hold`
  Do: red first: the new cases in `route_test.py`, `operations_test.py` and `operations_tip_test.py` fail (no cause, `Held`
  takes a rung, a tip timeout holds at the maintainer, a row-2 rerun ends `unexpected`); then the code. Resume rows carry
  their cause and `resume.resume` raises with it (design.md's resume paragraph). `dispatch.py`'s cap halt gets `cause="correct
  stop"` here; task 3 replaces its kind. List in the PR every decision site with the cause it got, and each rung that moved
  (design.md's hold table). Trust layer: built by hand on deep; deep review
  Verify: `python3 -B orchestrator/tests/route_test.py`, `operations_test.py`, `operations_tip_test.py` and
  `resume_test.py` exit 0; `sh
  tests/gates.sh --docker --only G6` exits 0 with the controller's o30 lines in; then the full gates through `gates.py
  --head`
- [x] 2 **Story holds reach a seat; defects filed.** `StorySeat`, release once per stage, no seat for a factory defect · after: 1 — [REQ-V280-03] [REQ-V280-04]
  Goal: a flaky tip gate or an infra hold is answered by its seat, and a factory bug becomes an issue, never a release
  Read: design.md A story hold reaches its seat, A factory defect is filed, D4, D5; `orchestrator/route.py#consult`;
  `orchestrator/route.py#route`; `orchestrator/route.py#released_once`; `orchestrator/spec_station.py#run`;
  `orchestrator/escalate.py#publish`; `orchestrator/fakes/manager.py`
  Do: red first: the story-seat cases (its own work dir, brief before the dispatch, fail closed on a setup error, the tip
  output kept), the `defect` marker case (row 8 still reachable) and the factory-defect cases fail; then the code, the
  manager prompt line and the docs
  (README Routing by rung, `kit/playbooks/escalate.md`'s factory paragraph, `docs/how-it-works.md`'s seats sentence).
  Name in the PR each `parse_call` and containment check left as it was. Trust layer: built by hand on deep; deep review
  Verify: `python3 -B orchestrator/tests/operations_test.py` and `route_test.py` exit 0; `python3 tests/org_check.py
  --root . --config orchestrator/config.example.json` exits 0; `sh tests/gates.sh --docker --only G6` exits 0; then the
  full gates through `gates.py --head`
- [x] 3 **Retries outside the cap.** Retries don't spend `max_dispatches`; the cap halts by role · after: 1 — [REQ-V280-05]
  Goal: a citation or network retry never costs the round-2 review, and a spent budget goes to the step's manager
  Read: design.md The budget, D6, D7; `orchestrator/dispatch.py#dispatch`; `orchestrator/dispatch.py#dispatch_once`;
  `orchestrator/passlist.py#pass_list`; `orchestrator/tests/dispatch_test.py`; v263 requirement 06 (superseded in part)
  Do: red first: the budget cases in `dispatch_test.py` fail (the cap counts retries; no `budget-*` kind); then the code
  and README's budget sentence. Every new guard line carries its `# guard: ORCH_SELFTEST_ONLY=o3` tag. Trust layer: built
  by hand on deep; deep review
  Verify: `python3 -B orchestrator/tests/dispatch_test.py` exits 0; `sh tests/gates.sh --docker --only G6` exits 0 with
  the controller's o22 lines in; then the full gates through `gates.py --head`
- [x] 4 **One reformat per format slip.** Review table and writer Behaviour get one reformat; incomplete blocker = advisory · after: 3 — [REQ-V280-06]
  Goal: a report's shape never halts a task whose gates and reviews were paid for
  Read: design.md One reformat, D8, D9; `orchestrator/review.py#parse_review`; `orchestrator/review.py#review`;
  `orchestrator/build.py#build`; `orchestrator/assemble.py#pr`; `kit/scripts/ready.py#check_review`
  Do: red first: the reformat, the lost-blocker and the advisory cases in `review_test.py` fail; then `prompts/reformat.md`
  and the code. A
  reformat is a retry dispatch (task 3) and runs in its outbox. Trust layer: built by hand on deep; deep review
  Verify: `python3 -B orchestrator/tests/review_test.py` exits 0, with the lost-blocker cases (a blocker reformatted
  away; a blocker kept but its Evidence blanked) both halting `review-shape`; `sh tests/gates.sh --docker --only G6` exits 0 with the
  controller's o5 and o14 lines in; then the full gates through `gates.py --head`
- [x] 5 **Spec station writes buildable tasks.** Design Touches for every buildable task; no gates-only task · after: 2 — [REQ-V280-07]
  Goal: the factory never starts a task whose Touches it cannot read or whose work it cannot do
  Read: design.md Tasks the factory can run, D10; `orchestrator/spec_station.py#write`; `orchestrator/spec_station.py#by_hand`;
  `orchestrator/core.py#touches`; `orchestrator/task_loop.py#story_task`; #654 and #661 (the runs)
  Do: red first: the `unbuildable` cases in `operations_test.py` fail (no function); then the check, the prompt bullets
  and `fakes/specwrite.py`'s design Touches. Trust layer: built by hand on deep; deep review
  Verify: `python3 -B orchestrator/tests/operations_test.py` exits 0; `sh tests/gates.sh --docker --only G6` exits 0 (o31
  runs the spec station with the fake); then the full gates through `gates.py --head`
- [x] 6 **Live proof on a scratch copy, then the story PR.** A card run with `line.py`; the story PR to `main` · after: 1, 2, 3, 4, 5 — [REQ-V280-08]
  Goal: the maintainer sees honest escalation on a real run before he merges
  Read: `docs/evals/2026-12-11-v210-organizer-live.md` (the eval layout); `tests/live/factory/README.md`
  Do: rebuild the scratch copy from the integration tip; the maintainer picks a small card; run `line.py` at each wait
  point. For the hold, lower `timeout_s` in the run config for the close stage only, so the tip gate times out: it holds at
  the build manager and the seat is consulted. Eval: the spec's design Touches per task, every `escalated` and
  `organize_held` line with its cause and rung, the seat's call; then `CHANGELOG.md` and the story PR, summary first, the
  eval as Evidence. The maintainer merges it
  Verify: `sh tests/gates.sh --docker` exits 0 at the story tip; the eval's tables; the story PR link
- [x] 7 **A path the box never writes (#830).** Found on a real-repo run after the story closed · after: 6 — [REQ-V280-09]
  Do: `orchestrator/workspace.py#box_refused` over `BOX_REFUSES`; `orchestrator/prepare.py#box_paths` before the preflight;
  `build` reads the dispatch's denied files (`stream.read_stdout` records `file`, `dispatch.usage` keeps them); the
  `box-path` kind in `orchestrator/escalation.py#KINDS`; the lifecycle, README and design rows
  Verify: `python3 -B orchestrator/tests/dispatch_test.py` exits 0; then the full gates through `gates.py --head`
- [x] 8 **Where a hold sits (#701 C and D).** Found in the v280 live run · after: 7 — [REQ-V280-10]
  Do: `orchestrator/organize.py#hold` journals `organize_held` after the seat's route; `orchestrator/escalate.py#publish`
  returns the issue it made and `post_escalation` journals `escalation_posted`; `orchestrator/task_loop.py#hold_line` reads
  it for a task held in the same pass; `tip` moves from `organize.py` into `TaskLoop` to make room
  Verify: `python3 -B orchestrator/tests/route_test.py` and `python3 -B orchestrator/tests/operations_test.py` exit 0; then
  the full gates through `gates.py --head`
- [x] 9 **The v280 review follow-ups (#701).** Found in the deep reviews of tasks 1 to 6a · after: 8 — [REQ-V280-11]
  Do: `orchestrator/task_loop.py#Held` takes `out`, `orchestrator/operations.py#tip_run` passes it and
  `orchestrator/escalation.py#story_brief` quotes it; `escalation.spec_red` reads the Gates block; the `Non-blocker` lookbehind in
  `orchestrator/review.py#complete_blockers`; `platform_gh.STOP` for `organize.LABELS` and `prepare`; G6 o31q with
  `orchestrator/fakes/specwrite.py` handing a seat's prompt to `fakes/manager.py`
  Verify: `python3 -B orchestrator/tests/operations_tip_test.py`, `route_test.py`, `review_test.py` and `onboard_test.py` exit 0;
  then the full gates through `gates.py --head`
- [x] 10 **Ignored files in the task worktree (#859).** Split out of task 9 · after: 9 — [REQ-V280-12]
  Do: `--ignored` on the task status in `orchestrator/workspace.py#Workspace`'s `snapshot`; `fakes/manager.py` mode `plantignored`;
  G6 o22f2
  Verify: `ORCH_SELFTEST_ONLY=o22 sh orchestrator/selftest.sh` exits 0; then the full gates through `gates.py --head`
