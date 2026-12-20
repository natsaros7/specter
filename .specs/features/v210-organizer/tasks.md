# v210 Work organizer: a picked card runs to a story PR — Tasks

Deploy impact: specter-run. `python3 tests/live/factory/line.py` drives `orchestrator/organize.py`, which carries one
card the maintainer picked (label `specter:pick`) from a factory-written spec PR, through his merge of it, each task run
and merged into `orch/<feature>/integration` at the bar (by the driver, with the caller's login; `orchestrator/` still
merges nothing), to a draft story PR ready for the final review (tasks 1 to 4). Installed into projects on upgrade:
the organizer and planner cards, the roster, the organize and goal playbooks and the org chart (task 5).

## ▶ Resume here (2026-12-09)

- **Goal.** #331 with #333: "i pick cards, factory does the rest, i merge". The controller starts `line.py` at the wait
  points and never a task.
- **How.** Story branch `story/organizer/integration`. Tasks 1 to 4 touch guarded `orchestrator/*`, so they are
  delivered by hand on `story/organizer/task-<n>`. Every `.sh` edit (the `organize` G6 section, `sections.order`, the
  fake `gh`) is made by the session: controller edits by hand (a managed rule). The session merges each task PR into
  the story branch at the bar; the maintainer merges the story PR to `main`.
- **Needs.** v180 (#369) and v200 (#368, spec PR #457) on `main` before task 3; merge `main` into the story branch
  first. v200's answers on #368 (2026-12-09) are folded in: no merge code in `orchestrator/`, the final PR code is ours.
- **Decisions.** Q1 to Q3 in design.md are open. The tasks build the recommended options unless the maintainer picks
  another.
- **Gates.** Every task: `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured). One G6 section first:
  `ORCH_SELFTEST_ONLY=<id> sh orchestrator/selftest.sh`.

- [x] 1 Pick and stage: `orchestrator/organize.py` with its own `main`; only a maintainer's `specter:pick` (newest
  `labeled` event, resume's actor rule) starts a story, oldest first, one per repo; the stage read from the platform
  and the repo; a `Spec:` line in a maintainer's issue skips the spec step, frozen in the bot's marker on first read; holds on the picked issue released only by a maintainer;
  `--dry-run` writes nothing; test first in G6 o30 (controller edits by hand (a managed rule)). **Trust layer**: built
  on deep; deep adversarial review; the session merges into the story branch — [REQ-V210-01] [REQ-V210-02]
  [REQ-V210-03] [REQ-V210-11] [REQ-V210-14]
- [x] 2 The spec station: one deep planner dispatch writes exactly one new feature folder from the masked card; scripted
  containment after every dispatch (the lint fix included), `spec_lint` last with one fix dispatch; `orch/<f>/spec` pushed and opened as a PR into `orch/<f>/integration`
  (created at `main`'s tip); tasks wait for the maintainer's merge of it; test first in G6 o31 with the Python fake
  planner (controller edits by hand (a managed rule)). **Trust layer**: built on deep; deep adversarial review; the
  session merges into the story branch · after: 1 — [REQ-V210-04] [REQ-V210-05] [REQ-V210-06] [REQ-V210-14]
- [x] 3 The task loop and the driver: one child `specter_run.py task` at a time at the integration tip; exit 0 (or an
  open, non-draft, unlabelled task PR) ends `organize` with exit 4 and the PR, while a draft or labelled task PR counts
  as held; `tests/live/factory/line.py` runs the unchanged `merge_bar.py`
  on it with the caller's login, only from a `--clone` at the default branch's tip with a clean tree, and loops; a
  refusal (or an audit still failing after its exit 3) labels and comments the task PR and stops; it starts
  `organize` with the run's env names (box token, docker, `env_pass`) and never a gh token; `line.py` joins
  `GUARD_EXTRA`; a released run reruns once,
  a held task is skipped while the line goes on, then one holds comment; the story-PR task is never started; exit 2 holds the story; an unticked DECISION task waits for the maintainer's tick; STOP, the stop label
  and the story budget (`organize.story_usd`, default 15) before each step; o13 unedited; test first in G6 o32
  (controller edits by hand (a managed rule)). Needs v180 and v200 on `main`.
  **Trust layer**: built on deep; deep adversarial review; the session merges into the story branch · after: 1, 2
  — [REQ-V210-07] [REQ-V210-08] [REQ-V210-09] [REQ-V210-11] [REQ-V210-14]
- [x] 4 Story PR and retro input: a merged spec (or a `Spec:` story's first task merge) opens one draft story PR (integration to `main`) with section 1 from
  the spec PR; all tasks ticked at the tip fills its scripted sections (3, 4, 6, cost) and posts the retro numbers;
  opened only once the integration branch is ahead of `main`; filled when every task but the story-PR task is ticked;
  never marks it ready, merges or pushes to `main`; test first in G6 o33 (controller edits by hand (a managed
  rule)). Orchestrator (guarded, no trust behaviour); standard build, deep review; the session merges into the story
  branch · after: 3 — [REQ-V210-10] [REQ-V210-14]
- [x] 5 Say what the code does: the orchestrator README, the organize, goal and final-pr playbooks, the organizer and
  planner cards, the roster, the org chart and the run recipe's driver section; the maintainer runs `/writing-for-agents`
  on the cards and task 2's prompt; G4. Kit and docs; standard review; the session merges into the story branch
  · after: 2, 3, 4 — [REQ-V210-12] [REQ-V210-14]
- [x] 6 Live proof on a scratch copy of specter: one card the maintainer picked carried to a story PR ready for the final
  review, the controller starting only `line.py`; eval note and a comment on #331. Docs; standard review; the session merges into the story
  branch · after: 5 — [REQ-V210-13]
- [x] 7 The final story PR to `main`, summary first; the maintainer merges it (#331) · after: 1, 2, 3, 4, 5, 6
  — [REQ-V210-14]
