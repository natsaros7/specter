# v210 Work organizer: a picked card runs to a story PR — Tasks

Deploy impact: specter-run. `python3 orchestrator/organize.py --sandbox <dir>` carries one card the maintainer picked
(label `specter:pick`) from a factory-written spec PR, through his merge of it, each task run and merged into
`orch/<feature>/integration` at the bar, to the story PR he merges (tasks 1 to 4). Installed into projects on upgrade:
the organizer and planner cards, the roster, the organize and goal playbooks and the org chart (task 5).

## ▶ Resume here (2026-12-09)

- **Goal.** #331 with #333: "i pick cards, factory does the rest, i merge". The controller starts `organize` at the wait
  points and never a task.
- **How.** Story branch `story/organizer/integration`. Tasks 1 to 4 touch guarded `orchestrator/*`, so they are
  delivered by hand on `story/organizer/task-<n>`. Every `.sh` edit (the `organize` G6 section, `sections.order`, the
  fake `gh`) is made by the session: controller edits by hand (a managed rule). The session merges each task PR into
  the story branch at the bar; the maintainer merges the story PR to `main`.
- **Needs.** v180 (#369) and v200 (#368) on `main` before task 3; merge `main` into the story branch first.
- **Decisions.** Q1 to Q3 in design.md are open. The tasks build the recommended options unless the maintainer picks
  another.
- **Gates.** Every task: `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured). One G6 section first:
  `ORCH_SELFTEST_ONLY=<id> sh orchestrator/selftest.sh`.

- [ ] 1 Pick and stage: `orchestrator/organize.py` with its own `main`; only a maintainer's `specter:pick` (newest
  `labeled` event, resume's actor rule) starts a story, oldest first, one per repo; the stage read from the platform
  and the repo; a `Spec:` line skips the spec step; holds on the picked issue released only by a maintainer;
  `--dry-run` writes nothing; test first in G6 o30 (controller edits by hand (a managed rule)). **Trust layer**: built
  on deep; deep adversarial review; the session merges into the story branch — [REQ-V210-01] [REQ-V210-02]
  [REQ-V210-03] [REQ-V210-11] [REQ-V210-14]
- [ ] 2 The spec station: one deep planner dispatch writes exactly one new feature folder from the masked card; scripted
  containment, `spec_lint` with one fix dispatch; `orch/<f>/spec` pushed and opened as a PR into `orch/<f>/integration`
  (created at `main`'s tip); tasks wait for the maintainer's merge of it; test first in G6 o31 with the Python fake
  planner (controller edits by hand (a managed rule)). **Trust layer**: built on deep; deep adversarial review; the
  session merges into the story branch · after: 1 — [REQ-V210-04] [REQ-V210-05] [REQ-V210-06] [REQ-V210-14]
- [ ] 3 The task loop: one child `specter_run.py task` at a time at the integration tip; exit 0 merges through v200's
  bar merge; a released run reruns once, a held task is skipped while the line goes on, then one holds comment; exit 2
  or a refused merge holds the story; STOP, the stop label and the story budget (`organize.story_usd`, default 15)
  before each step; test first in G6 o32 (controller edits by hand (a managed rule)). Needs v180 and v200 on `main`.
  **Trust layer**: built on deep; deep adversarial review; the session merges into the story branch · after: 1, 2
  — [REQ-V210-07] [REQ-V210-08] [REQ-V210-09] [REQ-V210-11] [REQ-V210-14]
- [ ] 4 Story PR and retro input: all tasks ticked at the tip opens the story PR through v200 once, posts the retro
  numbers from the journals, and never touches `main`; test first in G6 o33 (controller edits by hand (a managed
  rule)). Orchestrator (guarded, no trust behaviour); standard build, deep review; the session merges into the story
  branch · after: 3 — [REQ-V210-10] [REQ-V210-14]
- [ ] 5 Say what the code does: the orchestrator README, the organize and goal playbooks, the organizer and planner
  cards, the roster, the org chart and the dogfood recipe's driver section; the maintainer runs `/writing-for-agents`
  on the cards and task 2's prompt; G4. Kit and docs; standard review; the session merges into the story branch
  · after: 2, 3, 4 — [REQ-V210-12] [REQ-V210-14]
- [ ] 6 Live proof on the dogfood mirror: one card the maintainer picked carried to an open story PR, the controller
  starting only `organize`; eval note and a comment on #331. Docs; standard review; the session merges into the story
  branch · after: 5 — [REQ-V210-13]
- [ ] 7 The final story PR to `main`, summary first; the maintainer merges it (#331) · after: 1, 2, 3, 4, 5, 6
  — [REQ-V210-14]
