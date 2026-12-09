# v210 Work organizer: a picked card runs to a story PR — Design

Trust-layer work. Task 1 decides who can start factory work. Task 2 adds an agent seat whose output becomes a spec, the
document every later review judges against. Task 3 drives the bar merge and reruns. Tasks 1 to 4 touch `orchestrator/*`,
which is guarded (`orchestrator/workspace.py` `GUARD_EXTRA`). **The factory cannot deliver them.** Each one is built by
hand on `story/organizer/task-<n>`, as a PR into `story/organizer/integration`.

| Task | Layer | Build tier | Review |
|---|---|---|---|
| 1 Pick and stage | **trust layer** (who starts work) | deep | deep, adversarial |
| 2 Spec station | **trust layer** (a new writing seat) | deep | deep, adversarial |
| 3 Task loop | **trust layer** (merges at the bar, reruns) | deep | deep, adversarial |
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
| v200 (#368) | Task PRs into `orch/<story>/integration`, with `<story>` the feature name; the start check's required sandbox tip; the bar merge of a task PR by script; a merged task ticked on the integration branch (the O3 amendment); the final story PR per `kit/playbooks/final-pr.md` | tasks 2 to 4 |

If v200 lands with one of these missing, the task that needs it waits; this story does not build it. The interface is
posted on #368.

## Approach ([REQ-V210-01] to [REQ-V210-14]; [REQ-V210-14]: everything else unchanged, every gate green)

The organizer is a **reconciler command**, `python3 orchestrator/organize.py [--config F] --sandbox <dir> [--dry-run]`.
Each invocation reads the state from the platform and the repo, carries the one picked story as far as it can, and
exits when the story waits on a person, is held, is done, or the budget or STOP says so. It keeps no state of its own
beyond journals (decision 1 of v090: no daemon). It is a new module with its own `main`, because
`orchestrator/specter_run.py` is pinned at 448 lines and may only shrink.

| Where | What |
|---|---|
| `orchestrator/organize.py` (new) | Pick, stage, the step loop, holds, budget ([REQ-V210-01] [REQ-V210-02] [REQ-V210-03] [REQ-V210-07] [REQ-V210-08] [REQ-V210-09] [REQ-V210-11]) |
| `orchestrator/spec_station.py` (new), `orchestrator/prompts/spec.md` (new) | The planner writes the spec; containment, lint, the spec PR, the approval read ([REQ-V210-04] [REQ-V210-05] [REQ-V210-06]) |
| `orchestrator/organize.py` (`close`) | The story PR through v200 and the retro input ([REQ-V210-10]) |
| README, cards, playbooks, org chart, dogfood recipe | Say what the code does ([REQ-V210-12]) |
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
   spec (deep) ──►  spec approval                  │                    v200 story PR,         story PR
   checks, push,                          task loop: ready_tasks at the  retro input comment
   spec PR into                           integration tip, one child
   orch/<f>/integration                   `specter_run.py task` at a time
                                                   │
                           rc 0: v200 bar merge, next │ rc 1 + released: rerun once
                           rc 1 held: next ready task, else exit `waiting: holds`
                           rc 2 or a refused merge: hold the story │ rc 3: exit 3
```

### Stages

| Stage | Read from | Next step |
|---|---|---|
| `spec` | no marker feature, no `Spec:` line | spec station (task 2) |
| `spec-review` | marker names the spec PR, PR open | exit 0, `waiting: spec approval` |
| `tasks` | spec PR merged by a maintainer, or a valid `Spec:` line | task loop (task 3) |
| `close` | every task of the feature ticked at the integration tip | story PR and retro input (task 4) |
| `review` | the story PR is open | exit 0, `waiting: story PR` |
| `held` | `specter:escalated` on the picked issue | skip; the next pick is tried |
| `done` | the story PR is merged or the issue is closed | none (a closed issue is never listed) |

The story marker is one bot comment on the picked issue, found and edited in place through
`Platform.find_comment` and `Platform.post_comment` with `obj=story key=<issue>`. It names the feature, the spec PR and
the story PR once known. A lost marker is rebuilt from the branches (`orch/<f>/spec`) and PRs, so it is a cache, not the
truth ([REQ-V210-02]).

### Trust analysis

- **Who starts work.** Only a `specter:pick` label whose newest `labeled` event is by a listed maintainer who is not the
  bot ([REQ-V210-01]). The check is resume's rule (`orchestrator/resume.py#human`), applied to `labeled` instead of
  `unlabeled`: no actor fails closed. The organizer never writes the pick label ([REQ-V210-11]), so the factory cannot
  pick for itself, and the follow-ups it files stay out until the maintainer picks them (#331, 2026-12-04).
- **Untrusted input.** The issue's title and body are text anyone with issue rights can write. They reach the planner
  only masked through `scan_text`, fenced and marked unverified, the same way `orchestrator/escalation.py#section`
  quotes agent text. Nothing the organizer decides is read from that text, except a `Spec:` line, which must name a
  feature that already exists on `main` with `Status: In progress` and passing `preconditions`: a spec the maintainer
  already merged.
- **The spec seat's reach.** The planner writes into a fresh worktree of `main`'s tip in its box (the base read-only,
  the spec worktree and its outbox read-write; `Dispatch.box` mounts no more). After it exits, `Workspace.verify` runs
  every invariant, and the change must be exactly three new files in one new feature folder ([REQ-V210-04]). A spec
  cannot widen the factory's authority: a task that names a guarded path still halts as `guarded-task` in `run_task`,
  and `preconditions` still blocks an unticked DECISION task.
- **The approval.** Tasks start only after the maintainer merges the spec PR ([REQ-V210-06]): the merge is the approval,
  as v090's approval requirement already treats a spec merge ("approved needs no new marker"). The actor is read from the PR's
  `mergedBy` (`Platform.prs`); anyone else holds the story at `maintainer`.
- **Merges.** The organizer merges only task PRs into `orch/<f>/integration`, only through v200's bar merge (gates and
  review at the head, provenance; the script refuses otherwise). It never pushes to or merges into the default branch
  ([REQ-V210-10]). Its pushes are `orch/<f>/spec` and the creation of `orch/<f>/integration` at `main`'s tip, through
  `Platform.push` (no force, the bot's `orch/**` ruleset).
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
  (only if a list or `mergedBy` field is missing: controller edits by hand (a managed rule)).
- **Command.** `organize.py` loads the config with `specter_run.load_config`, requires `platform` and
  `"runtime": "container"` (as `task --plan` does; else exit 2), opens its own journal and a `Platform` for each picked
  issue it reads. The labels `specter:pick`, `specter:escalated`, `specter:follow-up` and `specter:stop` must exist (else
  exit 2 with the `gh label create` lines, `Platform.missing_labels`).
- **`picked()`.** One REST list of open issues labelled `specter:pick`; per issue, `Platform.events` and the newest
  `labeled` event for that label through the same actor test as `Resume.human`. Ignored picks journal `pick_ignored`
  (issue, actor or none). Valid picks are ordered by that event's time.
- **`stage()`.** The table above, from the marker, the `Spec:` line ([REQ-V210-03]), `Platform.prs` for
  `orch/<f>/spec` and the story PR, and `ready_tasks`/`task_items` on the integration tip's `tasks.md`.
- **Holds ([REQ-V210-11]).** `hold(story, reason, rung, action)` adds `specter:escalated` to the picked issue and posts
  one comment with marker `obj=organize key=<issue>`: reason, `- rung: <rung>` (with ` (until the seat exists: the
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
  `Status: In progress`, open choices written as unticked DECISION tasks. It is agent-facing text, so the maintainer
  runs `/writing-for-agents` on it once, with task 5's cards (a planned touch).
- **`accept`** ([REQ-V210-04]): `Workspace.verify` with every invariant; the change from the base is exactly three
  added files `.specs/features/<f>/{requirements,design,tasks}.md`, `<f>` matching `FEATURE` and absent at the base;
  else a hold at `maintainer` and no push. Then `spec_lint` through `Workspace.kit` on the worktree: a FAIL gets one fix
  dispatch with the lint output (`tail_text`), a second FAIL holds at `board`.
- **`open_spec_pr`** ([REQ-V210-05]): commit as the bot (the identity `TaskRun.commit_ident` gives), create `orch/<f>/integration` at `main`'s tip
  when `Platform.remote_sha` finds none, push `orch/<f>/spec`, `gh pr create --base orch/<f>/integration` with a body
  through `pr_text` (the issue link, the three files, `waiting for the maintainer's merge`) and marker
  `obj=spec key=<f> head=<sha>`. A rerun finds the PR by its head branch and opens none. The marker comment gains the
  feature and the PR.
- **`approval`** ([REQ-V210-06]): `Platform.prs` on `--head orch/<f>/spec` with `state,mergedBy`: open → `waiting:
  spec approval`; merged by a maintainer who is not the bot → stage `tasks`; merged by anyone else → hold at
  `maintainer`; closed unmerged → a comment `spec PR closed: story stopped`, the pick left for the maintainer to remove.
- **Fake.** `fakes/specwrite.py <mode>` reads `REPORT:` from its prompt and writes into its cwd. Modes: `good`, `extra`,
  `outside`, `existing`, `lint` (a requirements.md with no REQ), `none` (no report). The controller passes it as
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

- **Touches:** `orchestrator/organize.py` (`run_tasks`, `child`, `held_after`, `budget`), `orchestrator/specter_run.py`
  (`load_config`: `"organize"` in the known top-level keys, one word), `orchestrator/config.example.json` and
  `orchestrator/config.container.example.json` (`"organize": {"story_usd": 15}`), `orchestrator/tests/sections/organize.sh`
  (o32: controller edits by hand (a managed rule)), `orchestrator/tests/sections.order` (o32 after o31: controller edits
  by hand (a managed rule)).
- **Needs on `main` first:** v180 and v200. The session merges `main` into `story/organizer/integration` (a merge: a
  shared branch) before this task starts.
- **Loop ([REQ-V210-07]):** fetch; move the sandbox to the tip v200's start check requires (a detached checkout of
  `origin/orch/<f>/integration` unless v200 says otherwise); `ready_tasks` on the tip's `tasks.md`, minus this
  invocation's held set; take the lowest. Run `[sys.executable, specter_run.py, --config, F, task, <f>, <n>, --sandbox,
  S, --plan, <issue>]` as a child, inheriting the environment the hand driver passes. Journal `organize_task` (n, rc,
  wall time, child journal stem). The child's journal is the file whose stem ends in `-<child pid>`.
- **Exit codes ([REQ-V210-08]):** 0 → v200's bar merge of the PR whose head is `orch/<f>/task-<n>`, then loop; refused →
  hold the story (rung `inspection manager`: the decision rights give it a disputed task PR). 1 → `released` in the
  child journal: rerun once now; else add n to the held set and loop. 2 → hold the story with the child's last stderr
  line through `escalation.clean`. 3 → exit 3. Nothing ready and the held set not empty → one comment
  (`obj=organize key=<issue>-holds`, edited in place) listing each held task, its item link and rung (read from that
  task's escalated item), then exit 1 `waiting: holds`.
- **Budget ([REQ-V210-09]):** before every child and every dispatch, sum `total_cost_usd` of the `usage` lines over the
  journals whose `task_start` names this feature, plus the organizer journals whose story is this one (the dogfood
  recipe's cost sum, as a function). At or over `organize.story_usd` (number, 1 to 200, default 15: the R3 per-run cap)
  → hold at `board`, `over budget: <sum> of <cap> USD`. `shortcut: the story budget reads local journals only, read the
  plan comment's cost lines when runs span machines`.
- **STOP:** `Platform.check` (the STOP file and the stop label) before every step.
- **Test first, G6 o32 (controller edits by hand (a managed rule)):** the cases of [REQ-V210-07] to [REQ-V210-09] with
  the fake runners and the fake gh; the bar merge and the story tip come from v200's fakes as they land. Red on the base.

**Trade-offs (task 3):**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **One child process per task, exit codes as the contract** | The same call the hand driver makes; one journal per run as today; a crash in a task cannot take the organizer down | A process start per task (seconds) | `organize_task` lines point at each child journal; the factory board shows the runs as today | — |
| Call `run_task` in-process | No process start | One `Platform` and journal per run must be rebuilt; a hang or crash stops the organizer | One journal mixes concerns | Couples the organizer to `TaskRun` internals |
| Skip held tasks for the whole story | Simpler | A held task 2 would stop a task 3 marked `after: 1`: the line stops (#343 G3) | — | Breaks "production does not stop" |

**Fit:** the controller out of the loop for routine steps · verdict: must.
**Reversibility:** two-way door: remove the pick and the hand recipe works as before. Fitness: controller commands per
story in the live run (target: `organize` only).

### Task 4: story PR and retro input

- **Touches:** `orchestrator/organize.py` (`close`, `retro_input`), `orchestrator/tests/sections/organize.sh` (o33:
  controller edits by hand (a managed rule)), `orchestrator/tests/sections.order` (o33 after o32: controller edits by
  hand (a managed rule)).
- **`close` ([REQ-V210-10]):** every task of the feature ticked at the integration tip → v200's story PR step (it finds an
  open one first, so a rerun opens none). The marker gains the story PR.
- **`retro_input`:** one comment (`obj=organize key=<issue>-retro`, edited in place) built from the journals and the
  platform, no agent: a table with a row per task (runs, exit codes, fix rounds, cost, escalations by rung, releases),
  then the lead time from the pick event to the story PR, the maintainer's touches (the pick, the spec merge, each
  maintainer label removal on this story's items) and the total cost. It is the input the session acting as organizer
  takes into `retro.md`; it decides nothing.
- **Test first, G6 o33 (controller edits by hand (a managed rule)):** a seeded finished story opens one story PR, a rerun
  opens none, the retro comment has its rows and totals, `gh.log` holds no merge and no push to `main`. Red on the base.

**Fit:** the wave retro input and the scoreboard numbers the organizer card owns · verdict: prio.
**Reversibility:** two-way. `shortcut: the retro input is one story's numbers; the cross-story scoreboard comes with the
planning proposal story`.

### Task 5: docs, cards and playbooks

- **Touches:** `orchestrator/README.md` (a new "Organizer" section: the command, stages, holds, budget, exit codes),
  `kit/playbooks/organize.md` and `kit/playbooks/goal.md` ("Until the code lands"), `kit/roles/organizer.md` and
  `kit/roles/planner.md` ("Seat today"), `kit/roles/README.md` (roster column), `kit/docs/org-chart.html` (organizer node
  from empty to partial), `tests/live/dogfood/README.md` (section 4: `organize` replaces the hand driver; sections 2, 3
  and 5 say which checks it now makes).
- Wording: "Seat today: in code for a picked card in a specter-run (v210): serial tasks, the spec PR, the story PR and
  the retro numbers; the session still orders stories, runs the retro and acts in this seat everywhere else."
- **Test:** G4 and the `git grep` of [REQ-V210-12].

### Task 6: live proof (no code)

- **Touches:** `docs/evals/2026-12-<dd>-v210-organizer-live.md` (new), a comment on #331.
- On the dogfood mirror (`natsaros7/specter-dogfood`), container runtime (Colima up only for the run), the real seats
  and the bot:
  1. The maintainer files a small card (one or two tasks, `.md` or `.py` only, no guarded path, no `.sh`) and adds
     `specter:pick`.
  2. The controller runs `organize`. Expected: a spec PR into `orch/<f>/integration`, exit `waiting: spec approval`.
  3. The maintainer merges the spec PR. The controller runs `organize` again. Expected: every task run by the
     organizer, each task PR merged at the bar into the integration branch, the story PR open, the retro comment.
  4. A halt on the way is answered by the ladder (v180); a held task gets one more `organize` after its hold clears.
- Recorded: each `organize` invocation and its exit, the journals, the PR and issue links, the controller's commands by
  name (expected: only `organize`), the maintainer's touches, cost and wall time. A run that needed a `task` command
  does not satisfy [REQ-V210-13]: the note says why, and the run repeats on a fresh card after the fix.

### Task 7: the story PR

The final PR to `main`, summary first. The maintainer merges it. Under "Where to look": `picked` in `organize.py` (who can
start work), `accept` in `spec_station.py` (what the spec seat may write), and the bar-merge call in `run_tasks`.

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
first production use; R3's next run can then be driven by `organize` on picked cards. Rollback: revert the story merge,
or remove every `specter:pick` label: the hand recipe in `tests/live/dogfood/README.md` still works.

## Spec and doc impact

- `orchestrator/README.md`, `kit/playbooks/organize.md`, `kit/playbooks/goal.md`, `kit/roles/organizer.md`,
  `kit/roles/planner.md`, `kit/roles/README.md`, `kit/docs/org-chart.html`, `tests/live/dogfood/README.md` (task 5); a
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

## Decisions for the maintainer

| # | Question | Options | Recommendation | Why |
|---|---|---|---|---|
| Q1 | Do you approve the spec before the build starts? (#333's Q4) | (a) Always: you merge every factory spec PR into the integration branch, and the merge is the approval (one touch per story); (b) never: the spec PR merges at the bar after a deep inspector review, and you see it only in the final PR; (c) by rule: (a) when the spec plans a guarded path or the story is larger than S, otherwise (b) | **(a)** | No factory spec has been written yet, and your merge is the only check that the planner read the card right. It builds nothing extra: (b) and (c) need a spec review station. It keeps your touches at three or fewer (pick, spec merge, final merge; G2). Move to (c) once three factory specs merge unchanged, as its own story. Two-way door |
| Q2 | How do you pick a card? | (a) Add the `specter:pick` label (REST, actor-checked like resume's label rule; shows on the board card; works from a phone); (b) move the card to a new Ready column on the project board (GraphQL, the shared budget; who moved it is not in the REST events; `track.py`, `board_queue` and `--audit` change; the mirror may have no board); (c) type `organize --issue <n>` | **(a)** | The only option whose actor the code can check today, at REST cost. The card still sits on the board with the label visible. (b) can come with the board work (#339) and map onto the same `picked()` |
| Q3 | Who starts `organize`, and may it run unattended yet? | (a) A command per wait point (after your pick, after your spec merge, after a cleared hold), started by the session or you; no schedule in this story; (b) also a launchd tick every N minutes on the dogfood mirror now; (c) a tick on specter too | **(a)** | v090 decision 14 allows a local scheduled run "once trusted": the live proof is that evidence. A tick also needs a per-day budget (the slice 3 `shortcut:`) and Colima up and down per tick (#327). Do the tick as the next story, on the mirror first, once task 6 passes |
