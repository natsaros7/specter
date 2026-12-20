# v200 Integration-branch publishing — Tasks

Deploy impact: specter-run. With `--plan`, every factory PR targets the story's integration branch
`orch/<feature>/integration` (created by the bot at the run's base when absent), ticks its own task line, and carries a
body the merge bar accepts; the driver merges it there with `merge_bar.py` (tasks 1 to 3). A ticked prerequisite blocks a
dependant only while its PR is open (#407, task 4). Installed into projects on upgrade: the auto-merge template never runs
for an integration head (#376, task 5), and the doc text (task 7).

## ▶ Resume here (2026-12-09)

- **Goal.** #368: a factory run opens its task PRs against the integration branch, they merge at the bar by script, and
  the final PR follows `kit/playbooks/final-pr.md`. Folds in #407 and #376; amends slice 3 (#332).
- **How.** Story branch `story/integration-publishing/integration`. Tasks 1 to 4 touch guarded `orchestrator/*`, so they
  are delivered by hand on `story/integration-publishing/task-<n>`. Every `.sh` edit (G6 sections, G3's `ready.sh`) is made
  by the session: controller edits by hand (a managed rule). The session merges each task PR into the story branch at the
  bar; the maintainer merges the story PR to `main`.
- **Decisions.** Q1 to Q3 in design.md are open. Tasks 2 and 3 build the recommended options unless the maintainer picks
  another; task 1 does not depend on them.
- **Gates.** Every task: `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured). One G6 section first:
  `ORCH_SELFTEST_ONLY=<id> sh orchestrator/selftest.sh`.

- [x] 1 PRs into the integration branch: the base check against `orch/<feature>/integration` (else `main`), the branch
  created at the run's base when absent (`integration_created`), every PR's base the integration branch; test first in
  G6 o24 (controller edits by hand (a managed rule)). **Trust layer**: built on deep; deep adversarial review; the session
  merges into the story branch — [REQ-V200-01] [REQ-V200-02] [REQ-V200-10]
- [x] 2 The task PR ticks its own line: the orchestrator writes the flip before each round's commit (platform mode), the
  trust check accepts `tasks.md` only as exactly that text; builder and inspector prompt lines; test first in G6 o25
  (controller edits by hand (a managed rule)). **Trust layer**: built on deep; deep adversarial review; the session merges
  into the story branch · after: 1 — [REQ-V200-03] [REQ-V200-10]
- [x] 3 A body the bar accepts: the summary-first block, Evidence, Gates and Review between the `pr_body:fill` markers
  with Readiness after them, `VERDICT: CLEAN` and the gates line on the ready path (Q2's `shortcut:` at that line), and
  the base's `pr_body.check` with the head on the exact posted text before the push (a finding opens a draft); test first in G6 o19 (controller edits by
  hand (a managed rule)). **Trust layer**: built on deep; deep adversarial review; the session merges into the story
  branch · after: 1 — [REQ-V200-04] [REQ-V200-10]
- [x] 4 #407: a ticked prerequisite blocks only while its `orch/` PR is open and none is merged; test first in G6 o17j
  (controller edits by hand (a managed rule)). **Trust layer**: built on deep; deep adversarial review; the session merges
  into the story branch · after: 1 — [REQ-V200-05] [REQ-V200-10]
- [x] 5 #376: the auto-merge template's job `if:` skips a head ending in `/integration`, and review-loop.md says so; test
  first in G3 14b (controller edits by hand (a managed rule)). Kit, trust-adjacent: standard build, deep review; the
  session merges into the story branch — [REQ-V200-06] [REQ-V200-10]
- [x] 6 The slice 3 amendment: an amendment block in v090 design.md "Slice 3" (tip, queue and lock per integration
  branch, members tick their own lines, no tick PR, adjacent checkbox lines overlap, the bar merges) and one line on v090
  tasks 17, 18, 19 and 21; G4. Spec; standard review; the session merges into the story branch · after: 2 — [REQ-V200-07]
- [x] 7 Say what the code does: the orchestrator README, README.md, how-it-works, review-loop.md's "Today" sentence,
  final-pr.md, the R3 recipe (section 1 deletes the scratch copy's `orch/*/integration` branches; sections 4 and 5, the port
  into a specter story branch), who ticks a DECISION task, CHANGELOG.md; the maintainer runs `/writing-for-agents` on task 2's prompt
  lines; G4 and the grep of REQ-V200-08. Kit and docs; standard review; the session merges into the story branch · after:
  1, 2, 3, 4, 5 — [REQ-V200-08]
- [x] 8 Live proof on a scratch copy of specter: a fixture feature's task 1 PR into `orch/<fixture>/integration`, merged by
  `merge_bar.py` (exit 0); task 2 ready from the merged tick, run and merged the same way; the final story PR from
  `final-pr.md` with `pr_body.py check` exit 0; eval note and a comment on #368. Docs; standard review; the session merges
  into the story branch · after: 1, 2, 3, 7 — [REQ-V200-09]
- [x] 9 The final story PR to `main`, summary first; the maintainer merges it (#368) · after: 1, 2, 3, 4, 5, 6, 7, 8 —
  [REQ-V200-10]
