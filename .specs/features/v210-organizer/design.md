# v210 Work organizer: a picked card runs to a story PR — Design

Trust-layer work. Task 1 decides who can start factory work. Task 2 adds an agent seat whose output becomes a spec, the
document every later review judges against. Task 3 drives the bar merge and reruns. Tasks 1 to 4 touch `orchestrator/*`,
which is guarded (`orchestrator/workspace.py` `GUARD_EXTRA`). **The factory cannot deliver them.** Each one is built by
hand on `story/organizer/task-<n>`, as a PR into `story/organizer/integration`.

| Task | Layer | Build tier | Review |
|---|---|---|---|
| 1 Pick and stage | **trust layer** (who starts work) | deep | deep, adversarial |
| 2 Spec station | **trust layer** (a new writing seat) | deep | deep, adversarial |
| 3 Task loop and driver | **trust layer** (the driver merges at the bar; reruns) | deep | deep, adversarial |
| 4 Story PR and retro input | orchestrator (guarded, no trust behaviour) | standard | deep |
| 5 Docs, cards, playbooks | kit and docs | standard | standard |
| 6 Live proof | docs (eval note) | session | standard |

**`.sh` files.** The new G6 section (`orchestrator/tests/sections/organize.sh`), `sections.order` entries and any change
to the fake `gh` (`orchestrator/fakes/gh`) are shell or extensionless files that the account's managed rule keeps from
agents (v160 task 10). Every step that edits one is marked **controller edits by hand (a managed rule)**. The session
writes those red tests first, and the builder never opens them. The new fake planner is Python for that reason.

Merge split (#343, decision A): the session merges each task PR into the story branch at the bar
(`kit/scripts/merge_bar.py`). The maintainer merges the story PR to `main`.

## Depends on (by name, not re-specified)

| From | What this story calls | Used by |
|---|---|---|
| v180 (#369) | A manager-rung halt is answered by its seat; a valid `release` journals `released` and the next run starts fresh; one release per task (v180's release and bound requirements) | task 3 |
| v200 (#368, spec PR #457) | Task PRs into `orch/<feature>/integration`, and the bot creates that branch only when it is missing (its task 1); `precheck` wants the sandbox `HEAD` at the integration tip when the branch exists, else at `main`'s tip, with a clean tree (v200's first requirement); the tick rides in the task PR, so it lands with the bar merge (its task 2, **only if the maintainer picks v200's Q1 (a)**); the bot writes the review and gates blocks `merge_bar.py` checks (**v200's Q2 (a)**; under (b) each task PR needs a session review first) | tasks 2 to 4 |
| `kit/scripts/merge_bar.py` (unchanged) | The bar: exit 0 merged, 1 refused, 2 bad input, 3 merged or possibly merged (never retry; `--audit` until 0); run from a clone of the base with the caller's login | the driver (task 3) |

v200 answered the interface on #368 (2026-12-09). Two answers shape this design: `orchestrator/` keeps no code that
merges, so the bar merge runs in a driver outside it (Q3); and v200 builds no code for the final PR, so this story
builds the story PR opener (task 4). If v200's Q1 lands as (b), the ticks need a platform read and task 3 waits for
v200's update of that point.

## Approach ([REQ-V210-01] to [REQ-V210-14]; [REQ-V210-14]: everything else unchanged, every gate green)

The organizer is a **reconciler command**, `python3 orchestrator/organize.py [--config F] --sandbox <dir> [--dry-run]`.
Each invocation reads the state from the platform and the repo, carries the one picked story as far as it can, and
exits when the story waits on a person, is held, is done, or the budget or STOP says so. It keeps no state of its own
beyond journals (decision 1 of v090: no daemon). It is a new module with its own `main`, because
`orchestrator/specter_run.py` is pinned at 448 lines and may only shrink. It never merges: when a task PR waits for the
bar it exits 4. The **driver** `python3 tests/live/factory/line.py --config F --sandbox <dir> --clone <dir>` runs
`organize`, and on each exit 4 runs `merge_bar.py` with the caller's login from a separate clone, then `organize`
again (decision Q3). The process that runs agents holds no merge credential; the process that merges runs no agent.

| Where | What |
|---|---|
| `orchestrator/organize.py` (new) | Pick, stage, the step loop, holds, budget ([REQ-V210-01] [REQ-V210-02] [REQ-V210-03] [REQ-V210-07] [REQ-V210-08] [REQ-V210-09] [REQ-V210-11]) |
| `orchestrator/spec_station.py` (new), `orchestrator/prompts/spec.md` (new) | The planner writes the spec; containment, lint, the spec PR, the approval read ([REQ-V210-04] [REQ-V210-05] [REQ-V210-06]) |
| `tests/live/factory/line.py` (new) | The driver: `organize`, then `merge_bar.py` on each exit 4 ([REQ-V210-07] [REQ-V210-08]) |
| `orchestrator/organize.py` (`story_pr`, `close`) | The draft story PR, its scripted sections and the retro input ([REQ-V210-10]) |
| README, cards, playbooks, org chart, run recipe | Say what the code does ([REQ-V210-12]) |
| `docs/evals/` (new note) | The live proof ([REQ-V210-13]) |

### The flow

```
maintainer adds specter:pick ──► organize (one invocation; STOP, stop label, budget before every step)
                                    │
                    oldest valid pick (actor-checked), not held, not done
                                    │
          ┌──────── stage from the platform and the repo (story marker comment on the issue) ────────┐
          │                │                        │                         │                       │
       no spec      spec PR open             spec merged by a            all tasks ticked        story PR open
          │                │                 maintainer, or `Spec:`       at the tip                  │
   planner writes   exit: waiting:            line on the issue               │                exit: waiting:
   spec (deep) ──►  spec approval                  │                    fill story PR,         final review
   checks, push,                          task loop: ready_tasks at the  retro input comment
   spec PR into                           integration tip, one child
   orch/<f>/integration                   `specter_run.py task` at a time
                                                   │
             rc 0: exit 4 `bar-merge: #<pr>` ──► line.py runs merge_bar.py (caller's login), then organize again
             rc 1 + released: rerun once │ rc 1 held: next ready task, else exit `waiting: holds`
             rc 2: hold the story │ rc 3: exit 3 │ merge_bar refused: the driver stops
```

### Stages

`stage()` checks the rows in this order, first match wins: `held`, `stopped`, `done`, `spec-review` (and the spec PR's
other states, [REQ-V210-06]), `spec`, `review`, `close`, `decision`, `bar-merge`, `tasks`. An unapproved spec PR answers
before the rows that read the integration tip, so a spec merged by anyone else never counts as a feature. `close` and
`review` come before the loop, and the loop never sees a story whose only open task is the story-PR task.

| Stage | Read from | Next step |
|---|---|---|
| `spec` | no feature in the marker, no valid `Spec:` line in a maintainer's issue | spec station (task 2) |
| `spec-review` | marker names the spec PR, PR open | exit 0, `waiting: spec approval` |
| `tasks` | spec PR merged by a maintainer (or his release of the merged-by-other hold), or the frozen `Spec:` feature | open the draft story PR once the integration branch is ahead of the default branch (task 4), then the task loop (task 3) |
| `bar-merge` | a task PR from `orch/<f>/task-<n>` is open, not a draft and not labelled `specter:escalated` | exit 4, `bar-merge: #<pr>` (a draft or labelled task PR is a held task instead) |
| `decision` | `preconditions` at the integration tip name an unticked DECISION task | exit 0, `waiting: decision task <n>`, one comment (`obj=organize key=<issue>-decision`, edited in place) at rung `board`: the session acting as Board answers it or sends it up to the maintainer; a maintainer login ticks it by a commit or PR into `orch/<f>/integration` (v200's rule), or in the spec PR before he merges it |
| `close` | every task ticked at the integration tip except the story-PR task | fill the story PR, retro input (task 4) |
| `review` | the story PR's scripted sections are filled | exit 0, `waiting: final review` |
| `held` | `specter:escalated` on the picked issue, not removed by a maintainer since (the actor test on `unlabeled`) | skip; the next pick is tried |
| `stopped` | the marker says `stopped` (a spec PR closed unmerged) and no maintainer pick is newer | skip; a newer pick clears the frozen feature and restarts at `spec` |
| `done` | the story PR is merged or the issue is closed | none (a closed issue is never listed) |

The story marker is one bot comment on the picked issue, found and edited in place through
`Platform.find_comment` and `Platform.post_comment` with `obj=story key=<issue>`; `_find` accepts only the bot's own
comments, so it cannot be forged. It names the feature (frozen once written), the spec PR, the story PR and `stopped`
once known. The spec PR and story PR markers carry `issue=<n>`. There is no rebuild: a missing marker while such a PR
names the issue holds the story at `maintainer` ([REQ-V210-02]).

### Trust analysis

- **Who starts work.** Only a `specter:pick` label whose newest `labeled` event is by a listed maintainer who is not the
  bot ([REQ-V210-01]). The check is resume's rule (`orchestrator/resume.py#human`), applied to `labeled` instead of
  `unlabeled`: no actor fails closed. The organizer never writes the pick label ([REQ-V210-11]), so the factory cannot
  pick for itself, and the follow-ups it files stay out until the maintainer picks them (#331, 2026-12-04).
- **Untrusted input.** The issue's title and body are text anyone with issue rights can write. They reach the planner
  only masked through `scan_text`, fenced and marked unverified, the same way `orchestrator/escalation.py#section`
  quotes agent text. Nothing the organizer decides is read from that text, except a `Spec:` line, honoured only in an
  issue whose author is a listed maintainer who is not the bot, and only on first read: the feature is then frozen in
  the bot's marker, so a later body edit cannot switch the story ([REQ-V210-03]). It must name a feature that already
  exists on `main` with `Status: In progress` and passing `preconditions`: a spec the maintainer already merged.
- **The spec seat's reach.** The planner writes into a fresh worktree of `main`'s tip in its box (the base read-only,
  the spec worktree and its outbox read-write; `Dispatch.box` mounts no more). After **every** dispatch, the lint fix
  included, `Workspace.verify` runs every invariant and the change must be exactly three new files in one new feature
  folder whose name has no `orch/<f>/` ref on the remote; `spec_lint` runs last ([REQ-V210-04]). A spec
  cannot widen the factory's authority: a task that names a guarded path still halts as `guarded-task` in `run_task`,
  and `preconditions` still blocks an unticked DECISION task.
- **The approval.** Tasks start only after the maintainer merges the spec PR ([REQ-V210-06]): the merge is the approval,
  as v090's approval requirement already treats a spec merge ("approved needs no new marker"). The actor is read from the PR's
  `mergedBy` (`Platform.prs`); anyone else holds the story at `maintainer`.
- **Merges.** The organizer merges nothing: `orchestrator/` keeps its no-merge source grep (G6 o13) unedited. The
  driver runs the unchanged `merge_bar.py` (provenance and the PR body check at the head; it refuses otherwise) only on
  a PR whose head is `orch/<f>/task-<n>` and whose base is `orch/<f>/integration`, read back by the driver before the
  call, never on the story PR, and only on a PR of the story's own feature. It runs `merge_bar.py` (and so
  `provenance.py` and `pr_body.py`) only from `--clone`, a clone at the default branch's tip with a clean tree: on a
  scratch copy of specter `kit/scripts/*` is not guarded, so a copy in the sandbox or on the integration branch may hold agent-written
  code, and the maintainer's login never runs it. The driver runs no agent and starts `organize` with `ENV_ALLOW`, `BOX_TOKEN`, `GATES_ENV_EXTRA` and every runner's `env_pass` (the names `run_role` passes), never a `TOKEN_VARS` name, with `GH_CONFIG_DIR` set to a fresh empty dir, so the organize process gets what `load_config` and
  the runs need (the box token, the docker endpoint) and cannot read the caller's gh login. `line.py` itself is added to
  `GUARD_EXTRA`, so no factory task can change the one file that merges. `shortcut: anyone with write access can edit
  the bot's marker comment, as they can push to orch/** (v200's ruleset shortcut); pin the marker's content in the
  journal when the ruleset narrows`. Nothing pushes to or
  merges into the default branch ([REQ-V210-10]); the maintainer merges the story PR. The organizer's pushes are
  `orch/<f>/spec` and the creation of `orch/<f>/integration` at `main`'s tip, through `Platform.push` (no force, the
  bot's `orch/**` ruleset).
- **Loops and spend.** It reruns only a task whose run journaled `released` (v180's bound makes that once per task) and
  never a held one ([REQ-V210-08]). The story budget is checked before every dispatch-bearing step ([REQ-V210-09]).
- **Fail closed.** An unreadable label list, events list or PR list holds nothing open: the organizer exits 1 with the
  reason and starts nothing.

## Tasks

Touches per task, in the orchestrator's `- **Touches:**` form. Each code task is test first: the named G6 case is red on
the base and green after. No task changes `orchestrator/specter_run.py` beyond one word in `load_config`'s known keys
(task 3; the line stays under 160 characters and the pin's line count is unchanged) or `orchestrator/board_view.py`
(423, pinned). New lines stay at or under 160 characters. New trust lines carry a `# guard: ORCH_SELFTEST_ONLY=<id>`
comment, so `guards.py` reruns their case when they change. G6 ids o30 to o33 are left clear of v200's.

### Task 1: pick and stage (trust layer)

- **Touches:** `orchestrator/organize.py` (new: `main`, `picked`, `stage`, `Story`, the hold read),
  `orchestrator/tests/sections/organize.sh` (new, o30: controller edits by hand (a managed rule)),
  `orchestrator/tests/sections.order` (o30 after o23: controller edits by hand (a managed rule)), `orchestrator/fakes/gh`
  (only if a list, an issue's `user.login` or `mergedBy` is missing: controller edits by hand (a managed rule)).
- **Command.** `organize.py` loads the config with `specter_run.load_config`, requires `platform` and
  `"runtime": "container"` (as `task --plan` does; else exit 2), opens its own journal and a `Platform` for each picked
  issue it reads. The labels `specter:pick`, `specter:escalated`, `specter:follow-up` and `specter:stop` must exist (else
  exit 2 with the `gh label create` lines, `Platform.missing_labels`). Exit codes: 0 waiting on a person or nothing
  picked, 1 held or waiting on holds, 2 bad input, 3 stopped, 4 a task PR waits for the bar merge (task 3).
- **`picked()`.** One REST list of open issues labelled `specter:pick`; per issue, `Platform.events` and the newest
  `labeled` event for that label through the same actor test as `Resume.human`. Ignored picks journal `pick_ignored`
  (issue, actor or none). Valid picks are ordered by that event's time.
- **`stage()`.** The table above, from the marker, the `Spec:` line ([REQ-V210-03]: the issue's `user.login` must pass
  the maintainer test; the first valid read writes the feature into the marker and later reads use the marker only),
  `Platform.prs` for
  `orch/<f>/spec` and the story PR, and `ready_tasks`/`task_items` on the integration tip's `tasks.md`.
- **Holds ([REQ-V210-11]).** `hold(story, reason, rung, action)` adds `specter:escalated` to the picked issue and posts
  one comment with marker `obj=organize key=<issue>`: reason (screened through `scan_text` and fenced, as a task run's posted
  brief is; the full reason stays in the journal), `- rung: <rung>` (with ` (until the seat exists: the
  session acting in it)` for `board`), and one next action. A held issue is skipped. Its release is the label removal by
  a maintainer, read with the actor test on `unlabeled` events.
- **`--dry-run`** prints `story #<n>: stage <s>; next: <step>` and writes nothing to the platform or the remote.
- In this task every stage after `stage` prints its next step and exits 0: the steps land in tasks 2 to 4.
- **Test first, G6 o30 (controller edits by hand (a managed rule)):** the cases of [REQ-V210-01], [REQ-V210-02],
  [REQ-V210-03] and [REQ-V210-11] with the fake gh seeding issues, events and comments. Red on the base.

**Trade-offs (task 1):** the pick signal is Q2.

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **A reconciler command that exits at each wait point** | No daemon (v090 decision 1); any invocation resumes; one place to stop (STOP, stop label, unpick) | Someone starts it at each wait point (Q3) | `organize_*` journal lines and the story marker; revert = the hand recipe again | — |
| A loop that polls until the story PR | One command per story | A long-lived process the laptop must keep; waits of hours on the maintainer | A process to find and kill | It is a daemon by another name; a schedule (later) gives the same with a clean exit |
| A committed driver script (`one.sh`) | Smallest | Shell (agents cannot edit it), no platform state, no picks | Logs only | It is today's hand recipe |

**Fit:** the trigger the maintainer chose (#331, 2026-12-04) · verdict: must.
**Reversibility:** two-way door. Remove the pick labels and nothing starts. Fitness: picks ignored in the live run
(target: only the planted ones).

### Task 2: the spec station (trust layer)

- **Touches:** `orchestrator/spec_station.py` (new: `SpecRun`, `accept`, `open_spec_pr`, `approval`),
  `orchestrator/prompts/spec.md` (new), `orchestrator/fakes/specwrite.py` (new), `orchestrator/organize.py` (the `spec`
  and `spec-review` stages), `orchestrator/tests/sections/organize.sh` (o31: controller edits by hand (a managed rule)),
  `orchestrator/tests/sections.order` (o31 after o30: controller edits by hand (a managed rule)).
- **`SpecRun`** mixes in `Workspace` and `Dispatch` as `TaskRun` does, with `feature` set to `spec` and `n` to
  the issue number for names only. It overrides `spec()` and `task_line()` (no feature exists yet) and the box: the base
  read-only, the spec worktree and the outbox read-write. It starts the egress relay first, as `run_task` does in
  container mode. One `dispatch` with role `planner` and template `spec`; `max_dispatches` is 2 for this run (the write
  and one lint fix).
- **The prompt.** `spec.md` opens with the goal and the seat's authority (write one new feature folder; never write
  elsewhere), carries the planner card (`{role}`), `goal.md` and `new-feature.md` at the base, the issue's title and body
  masked and fenced as unverified, a `REPORT: {report}` line and the output contract: one new folder, three files,
  `Status: In progress`, open choices written as unticked DECISION tasks, a last task that is only the story PR (its
  line names the story PR and its `after:` names every other task), and a `## Final PR section 1` in the report
  with the five parts `goal.md` step 1 asks for (working backwards: the definition of done). It is agent-facing text, so the maintainer
  runs `/writing-for-agents` on it once, with task 5's cards (a planned touch).
- **`accept`** ([REQ-V210-04]), run after **every** dispatch (the write and the lint fix): `Workspace.verify` with every
  invariant; the change from the base is exactly three added files `.specs/features/<f>/{requirements,design,tasks}.md`,
  `<f>` matching `FEATURE`, absent at the base, and with no `refs/heads/orch/<f>/` on the remote (`Platform.git
  ls-remote`, a read); else a hold at `maintainer` and no push. Only then `spec_lint` through `Workspace.kit` on the
  worktree: a FAIL gets one fix dispatch with the lint output (`tail_text`), whose result goes through `accept` again
  from the top; a second FAIL holds at `board`.
- **`open_spec_pr`** ([REQ-V210-05]): commit as the bot (the identity `TaskRun.commit_ident` gives), create `orch/<f>/integration` at `main`'s tip
  when `Platform.remote_sha` finds none, push `orch/<f>/spec`, `gh pr create --base orch/<f>/integration` with a body
  through `pr_text` (the issue link, the three files, the report's `## Final PR section 1` quoted through
  `escalation.section` between `<!-- story:section1 -->` markers, `waiting for the maintainer's merge`) and marker
  `obj=spec key=<f> issue=<n> head=<sha>`. A rerun finds the bot's open spec PR whose marker names the issue and opens none. The marker comment gains the
  feature and the PR.
- **`approval`** ([REQ-V210-06], in `organize.py`, beside the stage it answers): `Platform.prs` on `--head orch/<f>/spec`
  with `state,mergedBy,mergedAt,closedAt`; after the merged-by-other hold, a maintainer's `unlabeled` event newer than
  `mergedAt` (read from the issue's events, never the marker) is the approval: open → `waiting:
  spec approval`; merged by a maintainer who is not the bot → stage `tasks`; merged by anyone else → hold at
  `maintainer`, and the hold comment says a maintainer's removal of the label approves the merged spec; closed unmerged
  → the marker records `stopped` with a comment `spec PR closed: story stopped; pick again to restart`.
- **Fake.** `fakes/specwrite.py <mode>` reads `REPORT:` from its prompt and writes into its cwd. Modes: `good`, `inject` (a
  planted injection line in section 1), `extra`, `outside`, `existing`, `taken`, `lint` (a requirements.md with no REQ), `none` (no
  report); two modes joined by a comma answer the write and the fix dispatch (`lint,outside`). The controller passes it as
  `/usr/bin/env python3 $F/specwrite.py <mode>`.
- **Test first, G6 o31 (controller edits by hand (a managed rule)):** the cases of [REQ-V210-04] to [REQ-V210-06]. Red
  on the base.

**Trade-offs (task 2):** whether the maintainer approves the spec is Q1.

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **A separate spec station: one planner dispatch, scripted checks, a spec PR** | Reuses `Dispatch`, the box and `verify`; the checks are scripts; the spec is reviewable as a PR | A second small run type beside `TaskRun` | `dispatched` role `planner` in the organizer's journal; the spec PR is the record; revert = specs by hand | — |
| Model the spec as task 0 of a bootstrap feature run by `run_task` | No new run type | A feature must exist before its spec; guards forbid REQ and Status edits by a worker, which is exactly what a spec is | — | Fights the trust rules it relies on |
| The session writes the spec by hand, the organizer starts at `tasks` | No new seat in code | "factory does the rest" includes the spec (#331, Q4 note) | — | Leaves the slowest manual step in place; still supported through `Spec:` |

**Fit:** "the factory writes the spec too" (#331, 2026-12-04) · verdict: must.
**Reversibility:** two-way door. A `Spec:` line bypasses the station. Fitness: specs the maintainer merges unchanged
(input to Q1's later option c).

### Task 3: the task loop (trust layer)

- **Touches:** `orchestrator/organize.py` (`run_tasks`, `child`, `held_after`, `budget`; built as the mixin `orchestrator/task_loop.py`, with
  `Held` and `story_task`, since organize.py would pass its 400-line budget), `tests/live/factory/line.py`
  (new: `drive`, `main`, `check_clone`), `orchestrator/workspace.py` (`GUARD_EXTRA` gains `tests/live/factory/line.py`),
  `orchestrator/fakes/gh` (only if PR `isDraft` or labels are missing from its lists: controller edits by hand (a
  managed rule)), `orchestrator/specter_run.py` (`load_config`: `"organize"` in the known top-level keys, one word), `orchestrator/config.example.json` and
  `orchestrator/config.container.example.json` (`"organize": {"story_usd": 15}`), `orchestrator/tests/sections/organize.sh`
  (o32: controller edits by hand (a managed rule)), `orchestrator/tests/sections.order` (o32 after o31: controller edits
  by hand (a managed rule)).
- **Needs on `main` first:** v180 and v200. The session merges `main` into `story/organizer/integration` (a merge: a
  shared branch) before this task starts.
- **Loop ([REQ-V210-07]):** fetch; move the sandbox to the tip v200's start check requires (a detached checkout of
  `origin/orch/<f>/integration` unless v200 says otherwise); `ready_tasks` on the tip's `tasks.md`, minus this
  invocation's held set and minus the story-PR task, which the loop never starts (an agent would be sent to "write
  the final PR"); take the lowest. No candidate and no holds means `close` (task 4). Run `[sys.executable, specter_run.py, --config, F, task, <f>, <n>, --sandbox,
  S, --plan, <issue>]` as a child, inheriting the environment the hand driver passes. Journal `organize_task` (n, rc,
  wall time, child journal stem). The child's journal is the file whose stem ends in `-<child pid>`.
- **Exit codes ([REQ-V210-08]):** 0 → exit 4 and print `bar-merge: #<pr>`, the PR whose head is `orch/<f>/task-<n>`
  (from the child's `pr_opened` line, else `Platform.prs --head`), printed as the last stdout line with the feature (`bar-merge: #<pr> feature=<f>`). A task PR found
  open, not a draft and not labelled `specter:escalated` before choosing a task exits 4 the same way, so a rerun never
  starts a second task past an unmerged one. A draft or labelled task PR (v200's draft path for a held task, or a
  refusal the driver labelled) puts its task in the held set instead, so the line goes on. 1 → `released` in the
  child journal: rerun once now; else add n to the held set and loop. 2 → hold the story with the child's last stderr
  line through `escalation.clean`, rung `board`. 3 → exit 3. Nothing ready and the held set not empty → one comment
  (`obj=organize key=<issue>-holds`, edited in place) listing each held task, its item link and rung (read from that
  task's escalated item), then exit 1 `waiting: holds`.
- **Budget ([REQ-V210-09]):** before every child and every dispatch, sum `total_cost_usd` of the `usage` lines over the
  journals whose `task_start` names this feature, plus the organizer journals whose story is this one (the run
  recipe's cost sum, as a function). At or over `organize.story_usd` (number, 1 to 200, default 15: the R3 per-run cap)
  → hold at `board`, `over budget: <sum> of <cap> USD`. `shortcut: the story budget reads local journals only, read the
  plan comment's cost lines when runs span machines`.
- **STOP:** `Platform.check` (the STOP file and the stop label) before every step.
- **The driver (`line.py`, decision Q3).** At start it refuses (exit 2, before anything runs) unless `--clone` is a git
  clone of `platform.repo` whose `HEAD` equals `origin/<default branch>` after a fetch, with an empty `git status
  --porcelain`, and is neither the sandbox nor a worktree of it. `drive(organize, merge)` loops: run `organize.py` with
  the same `--config` and `--sandbox`, env `ENV_ALLOW`, `BOX_TOKEN`, `GATES_ENV_EXTRA` and every runner's `env_pass` (the names `run_role` passes), never a `TOKEN_VARS` name, with `GH_CONFIG_DIR` set to a fresh empty dir (names read from the config's runners), stdout to its own
  file; on exit 4 read the PR number and the feature from its last line (`bar-merge: #<pr> feature=<f>`), check with `gh pr view` (the caller's login) that the PR is
  open, its head is `orch/<f>/task-<n>` for the story's feature and its base `orch/<f>/integration`, re-check the
  clone's `HEAD` and tree, then run `<clone>/kit/scripts/merge_bar.py <pr> --repo <platform.repo>` from the clone (add
  `--skip-track` when the config has no `queue`). Merge exit 0 → loop. Exit 1 or 2, or exit 3 whose `--audit` (up to
  five times, 30 s apart) still fails → comment the refusal on the task PR, add `specter:escalated` to it, add one line
  on the picked issue (rung `inspection manager`: the decision rights give it a disputed task PR; until the seat exists,
  the session), and stop with exit 1. Any other `organize` exit ends the driver with that code. It is Python under
  `tests/live/`, beside the recipe it replaces, so o13's grep (which covers `orchestrator/`) needs no exception; it is
  trust-layer code and goes into `GUARD_EXTRA` (`orchestrator/workspace.py`). `shortcut: the driver lives under
  tests/live/ while the factory runs on a scratch copy; move it beside the tick when the schedule story lands`.
- **Test first, G6 o32 (controller edits by hand (a managed rule)):** the cases of [REQ-V210-07] to [REQ-V210-09] with
  the fake runners and the fake gh, and `drive` called with stub commands from a Python heredoc in the section (exit 4
  then 0; a merge exit 1 labels and comments; a merge exit 3 then audits; a `--clone` off the default tip, a dirty
  clone and a PR of another feature each refuse before any merge; the env handed to the organize command holds
  `CLAUDE_CODE_OAUTH_TOKEN` and the test's `DOCKER_*` names, no `GH_TOKEN` or `GITHUB_TOKEN`, and an empty
  `GH_CONFIG_DIR`), and a held task 2 whose labelled draft PR is open
  while task 3 (`after: 1`) runs, and an unticked DECISION task that ends with `waiting: decision task <n>`, one comment
  and no child, and a feature whose only open task is its story-PR task that starts no child and reaches `close`. o13
  passes unedited. Red on the base.

**Trade-offs (task 3):**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **One child process per task, exit codes as the contract** | The same call the hand driver makes; one journal per run as today; a crash in a task cannot take the organizer down | A process start per task (seconds) | `organize_task` lines point at each child journal; the factory board shows the runs as today | — |
| Call `run_task` in-process | No process start | One `Platform` and journal per run must be rebuilt; a hang or crash stops the organizer | One journal mixes concerns | Couples the organizer to `TaskRun` internals |
| Skip held tasks for the whole story | Simpler | A held task 2 would stop a task 3 marked `after: 1`: the line stops (#343 G3) | — | Breaks "production does not stop" |

**Fit:** the controller out of the loop for routine steps · verdict: must.
**Reversibility:** two-way door: remove the pick and the hand recipe works as before. Fitness: controller commands per
story in the live run (target: `line.py` only).

### Task 4: story PR and retro input

- **Touches:** `orchestrator/organize.py` (`story_pr`, `close`, `retro_input`; built as the mixin `orchestrator/story_pr.py`, as task 3's
  loop is, for organize.py's 400-line budget), `orchestrator/fakes/gh` (`pr edit --body-file`: controller edits by hand (a managed
  rule)), `orchestrator/tests/sections/taskloop.sh` (o33:
  controller edits by hand (a managed rule)), `orchestrator/tests/sections.order` (o33 after o32: controller edits by
  hand (a managed rule)).
- **`story_pr` ([REQ-V210-10]):** at each invocation from stage `tasks` on, find an open PR with head
  `orch/<f>/integration` and base the default branch; if none and the integration branch is ahead of the default
  branch (`git rev-list --count` on the fetched refs is above 0: after the spec merge, or after the first task merge for
  a `Spec:` story), `gh pr create --draft` with the `final-pr.md` template, section 1 copied from the spec PR body's
  markers (already masked; a `Spec:` story with no spec PR gets `pr_body.py skeleton`'s five
  parts with the spec's User story, masked, under For you, #806), the two fill marker
  lines kept, and marker `obj=story-pr key=<f> issue=<n>`; otherwise do nothing. The marker gains the story PR.
- **`close`:** every task ticked at the integration tip except the story-PR task → `Platform` edits the story PR body (`gh pr edit
  --body-file`, through `pr_text`): section 3 lists the merged task PRs in task order, section 4 links the release and
  hold records on the picked issue, section 6 lists the `shortcut:` lines the integration branch adds over `main`
  (`git diff` of the fetched refs), and a cost and wall-time line. Sections 2 and 5, the gates, the review and `pr
  ready` stay with the session's final review (`final-pr.md` steps 5 and 6).
- **The story-PR task.** The highest-numbered task whose line contains `story PR` and whose `after:` names every other
  task (v180 task 6 and this spec's task 7 have that shape). It cannot be ticked before the final merge, so `close`
  skips it; with no such task every task must be ticked. The ticks of tasks merged in the story come with their task
  PRs (v200); a DECISION task is ticked by the maintainer (stage `decision`).
- **`retro_input`:** one comment (`obj=organize key=<issue>-retro`, edited in place) built from the journals and the
  platform, no agent: a table with a row per task (runs, exit codes, fix rounds, cost, escalations by rung, releases),
  then the lead time from the pick event to the story PR, the maintainer's touches (the pick, the spec merge, each
  maintainer label removal on this story's items) and the total cost. It is the input the session acting as organizer
  takes into `retro.md`; it decides nothing.
- **Test first, G6 o33 (controller edits by hand (a managed rule)):** a merged spec PR opens one draft story PR with its
  section 1, a rerun opens none; a `Spec:` story opens none while its integration branch is missing or at the default
  tip (the fake gh refuses a create whose head and base are one commit), and opens one after its first task merge; a seeded story whose only unticked task is its story-PR task fills sections 3, 4 and 6 and the cost line, and one
  with another unticked task stays in the loop; the retro comment
  has its rows and totals; `gh.log` holds no merge, no `pr ready` and no push to `main`. Red on the base.

**Fit:** v200 leaves the final PR code to the Organizer (#368); the retro numbers the organizer card owns · verdict: must
(the story PR), prio (the retro input).
**Reversibility:** two-way. `shortcut: the retro input is one story's numbers; the cross-story scoreboard comes with the
planning proposal story`.

### Task 5: docs, cards and playbooks

- **Touches:** `orchestrator/README.md` (a new "Organizer" section: the command, stages, holds, budget, exit codes),
  `kit/playbooks/organize.md`, `kit/playbooks/goal.md` and `kit/playbooks/final-pr.md` ("Until the code lands"), `kit/roles/organizer.md` and
  `kit/roles/planner.md` ("Seat today"), `kit/roles/README.md` (roster column), `kit/docs/org-chart.html` (organizer node
  from empty to partial), `tests/live/factory/README.md` (section 4: `line.py` replaces the hand driver; sections 2, 3
  and 5 say which checks it now makes).
- Wording: "Seat today: in code for a picked card in a specter-run (v210): serial tasks, the spec PR, the story PR and
  the retro numbers; the session still orders stories, runs the retro and acts in this seat everywhere else."
- **Test:** G4 and the `git grep` of [REQ-V210-12].

### Task 6: live proof (no code)

- **Touches:** `docs/evals/2026-12-<dd>-v210-organizer-live.md` (new), a comment on #331.
- On a scratch copy of specter, container runtime (Colima up only for the run), the real seats
  and the bot:
  1. The maintainer files a small card (one or two tasks, `.md` or `.py` only, no guarded path, no `.sh`) and adds
     `specter:pick`.
  2. The controller runs `line.py`. Expected: a spec PR into `orch/<f>/integration` with the section 1 draft, exit
     `waiting: spec approval`.
  3. The maintainer merges the spec PR. The controller runs `line.py` again. Expected: the draft story PR, every task
     run by the organizer, each task PR merged at the bar by the driver, the story PR's scripted sections filled, the
     retro comment, exit `waiting: final review`.
  4. A halt on the way is answered by the ladder (v180); a held task gets one more `line.py` after its hold clears.
  5. The session runs the final review (`final-pr.md` steps 5 and 6); the maintainer merges or closes the scratch copy's story
     PR.
- Recorded: each `organize` invocation and its exit, the journals, the PR and issue links, the controller's commands by
  name (expected: only `line.py`, then the final review), the maintainer's touches, cost and wall time. A run that needed a `task`, `organize` or `merge_bar.py` command
  does not satisfy [REQ-V210-13]: the note says why, and the run repeats on a fresh card after the fix.

### Task 7: the story PR

The final PR to `main`, summary first. The maintainer merges it. Under "Where to look": `picked` in `organize.py` (who can
start work), `accept` in `spec_station.py` (what the spec seat may write), and `drive` in `tests/live/factory/line.py`
(the only code that merges, with the caller's login).

## Trade-offs

Per task above, and Q1 to Q3 below. For the story:

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Serial organizer for one picked card: spec, tasks, story PR** | Meets "i pick cards, factory does the rest, i merge" with today's slice limits; every guard of `run_task` unchanged | No parallel waves, no cross-story ranking yet | Story marker + journals; unpick or STOP to halt; one revert per task | — |
| Organizer with the deep cross-story proposal first (#331 part a) | The ranked list the 12-03 comment asked for | The maintainer's pick already orders the work; a proposal with nothing to run proves nothing | A proposal to score | Later story: O-R0 needs a running line to score against |
| Wait for slice 3 and build waves too | Parallel tasks | Slice 3 tasks 14 to 21 are unbuilt and need v200's amendment first | — | Twice the size; serial first is the brief's order |

**Fit:** the maintainer's 2026-12-09 goal ("put the software factory in use ... in full") · verdict: must (1 to 3), prio
(4, 5, 6).

**Reversibility and future look:** two-way doors. The schedule (Q3 later) calls the same command. The planning proposal
writes picks' order, not code. Waves swap the loop's "lowest ready task" for slice 3's batch formation.

## Proof

| Claim | Fake run (gate) | Live run |
|---|---|---|
| Only a maintainer's pick starts work | G6 o30 | Task 6 step 1 |
| The factory writes the spec, confined to one new folder | G6 o31 | Task 6 step 2 |
| Nothing builds before the maintainer merges the spec | G6 o31 | Task 6 steps 2 and 3 |
| The organizer runs the tasks and merges them at the bar | G6 o32 | Task 6 step 3 |
| Escalations climb the ladder and the line goes on | G6 o32 | Task 6 step 4, when a halt occurs |
| The story ends in a PR the maintainer merges, with retro numbers | G6 o33 | Task 6 step 3 |

## Tests

- Tasks 1 to 4: G6 o30 to o33 in the new `organize` section. Task 5: G4. Task 6: the live run, by hand, not a gate.
- Every task: `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured). One section first:
  `ORCH_SELFTEST_ONLY=o30 sh orchestrator/selftest.sh`.

## Rollout / rollback

The organizer stays in specter-run. Projects get the card, playbook and org-chart text on upgrade. The live proof is the
first production use; R3's next run can then be driven by `line.py` on picked cards. Rollback: revert the story merge,
or remove every `specter:pick` label: the hand recipe in `tests/live/factory/README.md` still works.

## Spec and doc impact

- `orchestrator/README.md`, `kit/playbooks/organize.md`, `kit/playbooks/goal.md`, `kit/roles/organizer.md`,
  `kit/roles/planner.md`, `kit/roles/README.md`, `kit/docs/org-chart.html`, `tests/live/factory/README.md` (task 5); a
  new eval note (task 6).
- v090 task 12's triage stage is delivered in part (a planner drafts a spec PR from a card, a human approves it). Its
  line is not ticked here: the CI trigger and R3 in it stay open.

## Calls I made (logged, within policy)

| # | Call | Why |
|---|---|---|
| C1 | A new module with its own `main`, not a `specter_run.py` subcommand | `specter_run.py` is pinned at 448 lines |
| C2 | Each task runs as a child `specter_run.py task` | It is the hand driver's call; exit codes and per-run journals stay the interface |
| C3 | Story = feature; the picked issue is the plan issue | One home per story (#343 G4); the plan comment rows already live there |
| C4 | Serial, one story per repo at a time, oldest pick first | O19 to O21 and slice 3 unbuilt |
| C5 | The cross-story planning proposal is a later story | The pick orders the work now; O-R0 needs a running line to score |
| C6 | Story budget `organize.story_usd`, default 15 USD, from local journals | goal.md's appetite, at the R3 per-run cap; a `shortcut:` names the limit |
| C7 | The organizer's own holds use `specter:escalated` on the picked issue, released by a maintainer only | Reuses resume's actor rule; no new label semantics |
| C8 | No automatic spec rework from review comments | Smallest complete; the maintainer edits the PR or closes it |
| C9 | Retro input is scripted numbers; the retro stays with the session | The card owns the retro; numbers need no agent |
| C10 | No schedule in this story: the driver is started at each wait point | v090 decision 14 allows a local schedule "once trusted"; the live proof is that evidence; a tick also needs a per-day budget and Colima per tick (#327) |
| C11 | The story PR opens as a draft when the spec merges; the organizer fills only its scripted sections; the session runs the final review | `final-pr.md` names the Organizer as owner and v200 builds no final PR code; prose sections 2 and 5 and the review need a deep seat, a later story |

## Decisions for the maintainer

| # | Question | Options | Recommendation | Why |
|---|---|---|---|---|
| Q1 | Do you approve the spec before the build starts? (#333's Q4) | (a) Always: you merge every factory spec PR into the integration branch, and the merge is the approval (one touch per story); (b) never: the spec PR merges at the bar after a deep inspector review, and you see it only in the final PR; (c) by rule: (a) when the spec plans a guarded path or the story is larger than S, otherwise (b) | **(a)** | No factory spec has been written yet, and your merge is the only check that the planner read the card right. It builds nothing extra: (b) and (c) need a spec review station. It keeps your touches at three or fewer (pick, spec merge, final merge; G2). Move to (c) once three factory specs merge unchanged, as its own story. Two-way door |
| Q2 | How do you pick a card? | (a) Add the `specter:pick` label (REST, actor-checked like resume's label rule; shows on the board card; works from a phone); (b) move the card to a new Ready column on the project board (GraphQL, the shared budget; who moved it is not in the REST events; `track.py`, `board_queue` and `--audit` change; a scratch copy may have no board); (c) type `organize --issue <n>` | **(a)** | The only option whose actor the code can check today, at REST cost. The card still sits on the board with the label visible. (b) can come with the board work (#339) and map onto the same `picked()` |
| Q3 | How is a task PR merged between tasks, now that `orchestrator/` keeps no code that merges (G6 o13; v200's answer on #368)? | (a) A driver outside `orchestrator/`, `tests/live/factory/line.py`, alternates `organize` (the bot's token) and the unchanged `merge_bar.py` (your gh login, from a separate clone): one command carries the story to the next wait point; (b) `organize` calls `merge_bar.py` itself: one process, but a rule change on your reserved list (an exception in o13's grep and in "the orchestrator never merges"), and your login inside the process that runs agents; (c) no driver: `organize` exits at each task PR and the session runs `merge_bar.py` and `organize` again, two commands per task | **(a)** | Keeps the no-merge guarantee in letter and spirit: the process that merges runs no agent, and the one that runs agents holds no merge credential. About 60 lines of Python, no rule change, and the launchd tick of a later story calls the same driver. (c) is (a) typed by hand per task, so the controller stays in the loop. Two-way door |
