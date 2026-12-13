# v260 Operations manager — Tasks

Deploy impact: kit and orchestrator. Projects get `track.py --stale` and `--status` on upgrade. Specter's factory gets
the operations manager's story start and story end in `orchestrator/operations.py`, and one optional config key,
`organize.status_issue`. No installer change.

## ▶ Resume here (2026-12-13)

- **Goal.** #597 seat 1: the organizer calls the operations manager at story start (floor preflight, card and spec
  guards) and at story end (the tip gated at its head, cleanup, the digest); #583, #584, #554 and #555 close with it.
- **How.** Story branch `story/operations-manager/integration`, cut from `main` once v250 is there; task branches
  `story/operations-manager/task-<n>`. Tasks 1, 3 and 4 touch `orchestrator/*`, which is guarded: built by hand. Task 4
  is trust layer (a gate claim): built on deep, reviewed deep and adversarially. Task 3 removes things on the
  maintainer's machine: built on deep, reviewed deep. Task 1: standard build, deep review. Task 2: standard. Shell is
  the controller's: each builder writes the exact lines into its PR, the controller pastes them. Waves: 1 and 2 in
  parallel (disjoint files); then 3; then 4; then 5 and 6.
- **Decisions.** Q1 to Q3 in design.md wait for the maintainer; the tasks build the recommended options (Q1 b, Q2 c,
  Q3 b). Q3 a drops task 4.
- **Gates.** Every task: its own check below, then `python3 kit/scripts/gates.py --head <sha> --base
  origin/story/operations-manager/integration`, rc captured, output under `$TMPDIR`; the PR handed over with v250's
  handover script.

- [ ] 1 **Story start.** Floor preflight, card guard, spec guard: one line, never a hold — [REQ-V260-01] [REQ-V260-02] [REQ-V260-03] [REQ-V260-04]
  Touches: new `orchestrator/operations.py` (`preflight`, `card_guarded`), `orchestrator/organize.py` (`run`, `choose`,
  `spec_step`), `orchestrator/spec_station.py` (`run`, `open_pr`, `AllGuarded`), new `orchestrator/tests/operations_test.py`.
  Shell, the controller: `orchestrator/tests/sections/organize.sh`, one line at o30's head running
  `python3 -B "$O/tests/operations_test.py"`, one o30 case (a card naming only `orchestrator/escalation.py`; the preflight
  refusal before any gh write) and one o31 case (a spec whose every task is guarded; one of two guarded).
  Goal: the two floor faults of 12-12 (#583, #584) refuse before anything is spent
  Read: design.md Story start, Q1, Q2; `orchestrator/organize.py#run`; `orchestrator/organize.py#choose`;
  `orchestrator/workspace.py#guarded`; `orchestrator/spec_station.py#open_pr`; the o30 and o31 sections
  Do: red first: `operations_test.py` fails (no module); then the station and the three call sites. Every new guard
  line carries its `# guard: ORCH_SELFTEST_ONLY=o30` or `o31` tag. Standard build; deep review
  Verify: `python3 -B orchestrator/tests/operations_test.py` exits 0 with one line per case; `sh tests/gates.sh --docker
  --only G6` exits 0 with the controller's lines in; then the full gates through `gates.py --head`
- [ ] 2 **Stale work and the status digest in the kit.** `track.py --stale DURATION` and `--status [--since ISO]`, REST only — [REQ-V260-05] [REQ-V260-06]
  Touches: `kit/scripts/track.py` (docstring, `main`, two read functions), `tests/track_test.py`, `docs/reference.md`
  (two lines). No shell: G3 section 32 already runs `tests/track_test.py`.
  Goal: one command each answers "what has gone quiet" and "where are we", in any repo, under an App token too
  Read: design.md The kit modes; `kit/scripts/track.py` (`gh`, `check_labels`, LABELS); `tests/track_test.py` (the fake gh)
  Do: red first: the new cases fail on today's `track.py` (unknown arguments); then the modes. Stay under 500 lines and
  Python 3.8. Kit, standard build; standard review
  Verify: `python3 tests/track_test.py` exits 0; `python3 kit/scripts/track.py --status --repo natsaros7/specter` run
  once by hand prints the four sections (transcript in the PR); then the full gates through `gates.py --head`
- [ ] 3 **Story end.** Cleanup, the digest, the seat on paper · after: 1, 2 — [REQ-V260-08] [REQ-V260-09] [REQ-V260-10]
  Touches: `orchestrator/operations.py` (`story_end`), `orchestrator/organize.py` (`FIELD` gains `cleaned`, `marker`,
  stage `review`, `main` reads `organize.status_issue`), `orchestrator/story_pr.py` (`close`: the call after the fill),
  `orchestrator/tests/operations_test.py`, `orchestrator/README.md`, `orchestrator/config.example.json`,
  `kit/roles/README.md`, `kit/roles/operations-manager.md`, `kit/playbooks/organize.md`, `kit/playbooks/escalate.md`,
  `kit/docs/org-chart.html`, `docs/design/docs_diagrams.py` and the org chart it renders, `CHANGELOG.md`.
  Shell, the controller: `orchestrator/tests/sections/taskloop.sh`, one o32 case (two ended runs and one live run; a
  second invocation removes and posts nothing; `status_issue` set and unset).
  Goal: a story ends with nothing of its runs left on the floor and the maintainer told where things stand
  Read: design.md Story end (Cleanup, Digest); `orchestrator/task_loop.py#journals`; `orchestrator/story_pr.py#close`;
  `orchestrator/workspace.py` `_cleanup`; working rules 18 and 20 in `docs/retro/ledger.md`
  Do: red first: the cleanup and digest cases in `operations_test.py` fail; then `story_end` and its two call sites;
  then the docs. The maintainer runs `/writing-for-agents` on the card. Deep build (it removes things); deep review
  Verify: `python3 -B orchestrator/tests/operations_test.py` exits 0; the REQ-V260-10 greps; `sh tests/gates.sh --docker
  --only G4` and `--only G6` exit 0; then the full gates through `gates.py --head`
- [ ] 4 **The story's tip gated at its exact head.** merge-tree first, then the gate container on a fresh export of the integration tip; the block on the story PR · after: 3 — [REQ-V260-07]
  Touches: `orchestrator/operations.py` (`tip_gates`), `orchestrator/story_pr.py` (`close`: the first call),
  `orchestrator/gaterun.py` (the one-block check becomes a module function `Gates.gates` calls),
  `orchestrator/tests/operations_test.py`. Shell, the controller: `orchestrator/tests/sections/taskloop.sh`, one o32 case
  (green tip, same tip again, red tip, a tip that conflicts with the default branch).
  Goal: the story PR reaches "waiting: final review" gated at its head, with no hand gate run
  Read: design.md Gate run at the tip, Q3; `orchestrator/gaterun.py#gate_container`; `orchestrator/prepare.py#check_gates`;
  `orchestrator/gatebox.py`; v250's head-run requirement for the merge-tree refusal
  Do: red first: the o32 case fails (no gate comment); then `tip_gates`. Name in the PR each `Gates.gates` check the
  move touches and show o6 unchanged. Trust layer: built by hand on deep; deep adversarial review
  Verify: `sh tests/gates.sh --docker --only G6` exits 0 with o6 and o32 green; then the full gates through `gates.py --head`
- [ ] 5 **Live proof against 12-12.** The v210 card flow on the dogfood mirror with `line.py` only; the image removed and a guarded card picked on purpose; step-ins counted by name · after: 4 — [REQ-V260-11]
  Touches: new `docs/evals/<date>-v260-operations-live.md`; the dogfood mirror (rebuilt from the integration tip as in
  `tests/live/dogfood/README.md` section 1).
  Goal: the step-ins the operations manager owns go from 2 to 0, shown on the mirror
  Read: docs/evals/2026-12-11-v210-organizer-live.md (setup, step-in table, controller commands); `tests/live/dogfood/README.md`
  Do: remove `specter-box:0.2` from the factory profile; the maintainer picks a card naming only a guarded path, then a
  buildable one, and merges its spec PR; run `line.py` at each wait point and nothing else. Eval in the v210 layout,
  each step-in named with who and why. About 2.5 USD of runs
  Verify: the eval's step-in table; the preflight and card-guard transcripts; the gate comment, cleanup counts and digest
  linked from the mirror
- [ ] 6 **The story PR to `main`, summary first.** The live eval as Evidence; Q1 to Q3 as decided; the maintainer merges it · after: 1, 2, 3, 4, 5 — [REQ-V260-12]
