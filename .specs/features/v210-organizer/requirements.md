# v210 Work organizer: a picked card runs to a story PR — Requirements

Status: Proposed 2026-12-09 (spec for the maintainer's review; decisions Q1 to Q3 at the end of design.md)
Tracker: #331 (organizer) with #333 (intake), part of #343. Story branch `story/organizer/integration`: task PRs merge
into it at the bar, and the maintainer merges the final PR to `main`. Size M: 5 build tasks, a live proof and the story
PR. Tasks 1 to 4 touch `orchestrator/*` (guarded), so they are delivered by hand. Builds on v180 (#369, escalation
routing) and v200 (#368, integration-branch publishing): both must be on `main` before task 3.

## Why

Verified on `main` at `166a23b`:

- **The maintainer's target.** "i pick cards, factory does the rest, i merge" (#331, 2026-12-04). On 2026-12-09: "i
  want to put the software factory in use. not partially but in full". Picking a card is the trigger, nothing reaches
  the factory unless he picks it (follow-ups included), and factory PRs wait for him.
- **Today a human drives every task.** `orchestrator/specter_run.py#main` runs one task per call
  (`task <feature> <n> --sandbox <dir> --plan <issue>`). `tests/live/dogfood/README.md` sections 2 to 5 are the hand
  recipe: run `plan`, list the holds, start each task with a driver script, read the exit code, port or merge, start
  the next. Nothing reads the board or the tracker to decide what runs (`orchestrator/board_queue.py#refresh` is a
  display only).
- **Nobody writes the spec but a person.** v090 task 12 ("the triage stage: a planner drafts a spec PR from a goal, a
  human approves it") is unbuilt. `kit/playbooks/goal.md` and `new-feature.md` are followed by hand.
- **The seat is defined, not built.** `kit/roles/organizer.md` and `kit/playbooks/organize.md` say "Seat today:
  empty" and name "the organizer in code" as the next story.
- **The pieces it needs exist or are specified.** `ready_tasks` and `preconditions` (`orchestrator/specter_run.py`)
  decide what can run inside a feature. v180 answers manager-rung halts and releases a task at most once (its
  release and its once-per-task bound); its "Out of scope" says "The driver (today the session, later the organizer) starts the
  next run". v200 publishes task PRs into `orch/<story>/integration`, merges them at the bar by script, and opens the
  final story PR (#368 "Done when").
- **Slice 3 is unbuilt.** v090 tasks 14 to 21 are open, so the factory runs one task at a time per repo (O19, O20,
  O21). This story is serial.

## User story

As the maintainer, I want to pick a card on the tracker and get back a spec to approve and then one story PR to merge,
with every routine step in between (the spec, each task, each escalation a seat can settle, each merge at the bar)
carried by the factory, so that my touches per story are the pick, the spec approval, the halts my rung owns and the
final merge.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V210-01] | The organizer SHALL start work only on an open issue whose newest `labeled` event for `specter:pick` is by a login in `platform.maintainers` that is not the bot. A pick by any other actor, or with no actor, SHALL be ignored and journaled `pick_ignored`. It SHALL carry one story at a time per repo: the oldest valid pick whose story is neither done nor held. | G6 o30: a maintainer pick is chosen; a bot pick, a non-maintainer pick and an event with no actor each journal `pick_ignored` and start nothing; of two maintainer picks the older is chosen. Red on the base (no organizer). |
| [REQ-V210-02] | The organizer SHALL derive the story's stage only from the platform and the repo: the story marker comment on the picked issue, the spec PR, the integration branch tip, the task PRs and the holds. A run that stops at any point SHALL resume from the same stage on the next invocation. `--dry-run` SHALL print the stage and the next step and write nothing. | G6 o30: the same seeded state read twice gives the same stage and step; a `--dry-run` leaves `gh.log` with no write and the remote unchanged. |
| [REQ-V210-03] | A picked issue whose body has a line `Spec: <feature>`, naming a feature at `main`'s tip whose `preconditions` pass, SHALL skip the spec step and go to the tasks. | G6 o30: such an issue's stage is `tasks`; a `Spec:` line naming a missing feature, or one with `Status: Proposed`, holds the story with the reason. |
| [REQ-V210-04] | A picked issue with no spec SHALL get one planner dispatch on the deep runner (`runners.planner`), briefed with the planner card, `goal.md` and `new-feature.md`, and the issue's title and body masked through `scan_text` and fenced as unverified input. The organizer SHALL accept the result only when the change is exactly `requirements.md`, `design.md` and `tasks.md` in one new `.specs/features/<feature>/` folder with a kebab-case name. Any other change SHALL hold the story at rung `maintainer` and push nothing. A `spec_lint` FAIL SHALL get one fix dispatch with the lint output, then hold the story at rung `board`. | G6 o31 (fake planner `orchestrator/fakes/specwrite.py`): `good` passes; `extra` (a fourth file), `outside` (a file outside the folder) and `existing` (an edit to an existing feature) each hold at `maintainer` with nothing pushed; `lint` then `good` passes after one fix dispatch; `lint` twice holds at `board`; a planted injection line in the issue body shows masked in the prompt. |
| [REQ-V210-05] | An accepted spec SHALL be pushed as `orch/<feature>/spec` and opened as a PR into `orch/<feature>/integration`, which the organizer creates at `main`'s tip when it is missing. The story marker SHALL record the feature and the PR. | G6 o31: the fake remote holds both branches, the integration branch at `main`'s tip; `gh.log` holds one `pr create` with that base; the marker names the feature and the PR number. |
| [REQ-V210-06] | Tasks SHALL start only after the spec PR is merged by a login in `platform.maintainers` that is not the bot (decision Q1, option a). An open spec PR SHALL end the invocation with `waiting: spec approval`. A spec PR merged by anyone else SHALL hold the story at rung `maintainer`. A spec PR closed without a merge SHALL stop the story with a comment and start nothing. | G6 o31: each of the four PR states (open, merged by a maintainer, merged by the bot, closed) gives its outcome; only the maintainer merge reaches stage `tasks`. |
| [REQ-V210-07] | The organizer SHALL run the story's tasks one at a time, each as a child process `specter_run.py task <feature> <n> --sandbox <dir> --plan <picked issue>`, choosing the lowest-numbered task that `ready_tasks` offers at the integration tip and that is not held in this invocation. Before each task it SHALL move the sandbox to the tip v200's start check requires. After an exit 0 it SHALL merge that task's PR through v200's bar merge, then choose again. | G6 o32 (fake runners, fake gh): a two-task feature runs task 1, merges it at the bar, then task 2; the journal holds two `organize_task` lines with rc 0 and two bar merges; no task runs twice. |
| [REQ-V210-08] | After an exit 1, the organizer SHALL read that run's journal: with a `released` line it SHALL run the task once more at once; without one the task is held, and the organizer SHALL go on with any other ready task and never rerun a held task in the same invocation. When nothing is ready and holds remain, it SHALL post one comment on the picked issue listing each hold with its rung and end with `waiting: holds`. An exit 2, or a refused bar merge, SHALL hold the story. An exit 3 SHALL stop the organizer with exit 3. | G6 o32: a released run reruns once and the rerun's second halt is held (v180's bound); with task 1 merged, a held task 2 and a task 3 marked `after: 1` still runs task 3; the holds comment lists rung and item; exit 2 and a refused merge each hold the story; exit 3 ends with 3 and no further task. |
| [REQ-V210-09] | Before each step the organizer SHALL check the STOP file and the `specter:stop` label on the picked issue (exit 3), and the story budget: the cost lines of every journal for this feature plus the organizer's own, against `organize.story_usd` in the run config (default 15). At or over the budget it SHALL hold the story at rung `board` and dispatch nothing. | G6 o32: a STOP file and a stop label each exit 3 before the next child starts; seeded journals summing 15.0 hold the story with `over budget` and start no child. |
| [REQ-V210-10] | When every task of the feature is ticked at the integration tip, the organizer SHALL open the story PR through v200's story PR step, post one retro input comment on the picked issue, and end with `waiting: story PR`. It SHALL NOT push to or merge into the default branch. The retro input lists per task the runs, exit codes, fix rounds, cost, escalations by rung and releases, and for the story the lead time from pick to story PR, the maintainer's touches and the total cost, all read from the journals and the platform. | G6 o33: the story PR is opened once (a rerun finds it and opens none); the retro comment holds one row per task and the totals; `gh.log` holds no merge and no push to `main`. |
| [REQ-V210-11] | A held story SHALL carry the `specter:escalated` label on the picked issue and one comment with the reason, the rung and the one next action. The organizer SHALL skip a held story until a login in `platform.maintainers` that is not the bot removes that label (resume's actor rule). It SHALL never add `specter:pick` and never act on an issue without it, so a follow-up issue reaches the factory only when the maintainer picks it. | G6 o30: a held story is skipped; a removal by the bot keeps it skipped; a removal by a maintainer lets the next invocation continue from its stage. `git grep -n "specter:pick" orchestrator/` shows no write of the label. |
| [REQ-V210-12] | The orchestrator README, `kit/playbooks/organize.md`, `kit/roles/organizer.md`, the roster's "Seat today" column, `kit/docs/org-chart.html`, `kit/playbooks/goal.md` ("Until the code lands") and `tests/live/dogfood/README.md` (the hand driver) SHALL say what the code now does and what stays manual. | G4 green (`org_check.py`, `readme_check.py`); `git grep -n "the organizer in code" -- kit` finds nothing. |
| [REQ-V210-13] | A live run on the dogfood mirror SHALL carry one card the maintainer picked to an open story PR: a spec PR the maintainer merged, every task started by the organizer, each task PR merged into the integration branch at the bar, and the retro input comment. The controller SHALL start only `organize` (at the pick, after the spec merge, and after a cleared hold), never `task`. | The eval note under `docs/evals/` with the journals, the GitHub links and the count of controller commands by name, and its comment on #331. |
| [REQ-V210-14] | Behaviour outside these changes is unchanged. | G1 to G4 and G6 green; existing G6 cases pass unedited. |

## Out of scope

Stays manual in this story:

- **The pick** (by design) and **the spec approval** (Q1): the maintainer merges the spec PR. Reworking a spec from his
  review comments: he edits the PR himself, or closes it and the story stops.
- **Starting `organize`** (Q3): the session or the maintainer runs it once per wait point. No schedule.
- **Board-rung and maintainer-rung holds**, the organizer's own included: the session acting as Board, or the maintainer.
- **The retro itself**: the organizer posts the numbers; the session acting as organizer runs `retro.md`.
- **The final merge** to `main`.

Later stories, each its own spec:

- A local schedule (a launchd tick calling `organize`) and a per-day budget (the slice 3 `shortcut:`, decision 14).
- The deep planning proposal across stories and its mechanical checker (#331's parts a and b across features: O-R0).
- Parallel waves: slice 3 (#332) on the integration branch, after v200's amendment.
- Spec approval by rule (Q1 option c), and spec rework from review comments.
- The on-demand Board (next story 7) answering the organizer's board-rung holds.
- A Ready column or card moves on the project board (#339), epics spanning several features, triage of follow-ups into specs.
- Re-homing the scattered issues (operating model rollout step 0).
