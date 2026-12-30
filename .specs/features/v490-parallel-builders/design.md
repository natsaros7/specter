# v490 Parallel builders — Design

The organizer's task loop runs up to `max_agents` ready tasks of one story at once. It runs each as today's `task`
child, on its own local clone of the sandbox. Their PRs merge into the integration branch one at a time, through the
line driver's exit 4 and the bar, as now. Before each merge, the organizer gates that PR's merge onto the current tip.
A task counts as done once its PR has merged, so batch members carry no tick, and the organizer writes the missing ticks
in one commit when the story closes. Specs gain `after: none`, so tasks can say they need no earlier task. With
`max_agents: 1`, the default, the line runs as today.

Trust: tasks 1 to 4 change the ready rule (`kit/scripts/*`, the trust row), the child's precheck and the tick rule
(trust layer), and what reaches the bar (`orchestrator/*`, guarded). Each is built by hand on deep and reviewed deep
and adversarially.

## Depends on (by name, not re-specified)

- v090 task 14: `orchestrator/batch.py#form`, the Touches rule and `max_agents` (1 to 3, default 1) in
  `orchestrator/config.py#load_config`.
- v090 task 15: `record.py#plan_comment` under its lock, `gaterun.py#gate_lock` (one gate container at a time on the
  host), `gaterun.verdict`, and `task --batch <id>` (journaled on `task_start`).
- v200: the task PR into `orch/<feature>/integration`, its own tick (`orchestrator/build.py#write_tick`, `tick`), and
  resume's prerequisite check (`orchestrator/resume.py#unmerged`). Also the rule that a DECISION task is ticked by a
  maintainer's commit or PR into the integration branch.
- v210: `orchestrator/task_loop.py#run_tasks` (one child, exit 4, holds), `organize.py#tip_stage`, the line driver
  (`tests/live/factory/line.py`: organize, then on exit 4 the bar, then organize again), and the story close
  (`orchestrator/story_pr.py#close`).
- v260: the story tip gate (`orchestrator/operations.py#tip_gates`, `tip_run`, `main_tree`): `git merge-tree` in the owned
  clone, then the default branch's Gates on an export, in the gate container.

## Approach

### `after: none` ([REQ-V490-01])

The kit's pattern becomes `after:\s*(none|\d+(?:\s*,\s*\d+)*)\s*(?:—|$)`. Every reader goes through it or
reads digits out of its group, so `none` yields an empty set everywhere:

| Reader | Today | With `after: none` |
|---|---|---|
| `spec_graph.parse` / states | an `after:` that does not match is unreadable: waiting, no edges | `after = []`: no edge, no implicit edge; ready while open |
| `core.ready_tasks` (via `core.after`) | no `after:`: waits for every lower open task | `re.findall(r"\d+", "none")` is empty, so it is never blocked: no code change |
| `resume.unmerged` | `pre` = the named tasks, else every lower task | `pre` is empty: no prerequisite to check (no code change) |
| `spec_lint` platform task lines (its own `after:` pattern) | digits only; text with no digits names no task and passes | `after: none` names no task and passes the same way: no change (`spec_lint.py` is pinned at 991 lines) |
| `task_loop.story_task` | the story-PR task's `after:` names every other task | unchanged: `none` names none, so a story-PR task cannot use it |

The spec station prompt (`orchestrator/prompts/spec.md`) gains one rule: every task line but the story-PR task's carries
`· after: none` or `· after: N, N` before its ` — [REQ…]` tail, and a task names only the tasks whose change it builds on.
The kit's new-feature playbook says the same in one line. `spec_graph.py` is a kit script: Python 3.8 clean, as now.

### Done on merge; the organizer ticks ([REQ-V490-02])

**The merged set.** One reader returns the numbers of merged tasks for a feature: the bot's PRs from
`orch/<f>/task-<n>` into `orch/<f>/integration` in state MERGED. It was the organizer's own; it lives in
`platform_gh.py#merged_tasks`, so the child's precheck can call it too, and the organizer reads it through
`task_loop.py#merged`. The bot check is `Platform.is_our_bot` on the author.

**The ready rule.** `core.ready_tasks(tasks_md, merged=())` counts a task in `merged` as done, and does not list it as
open. `core.py` is at the 400-line budget, so the change replaces lines and adds none. Callers:

- `run_tasks` passes the merged set.
- `organize.tip_stage` reads "every task but the story-PR task ticked" as "ticked or merged".
- The child's precheck (`orchestrator/prepare.py`) passes the merged set when it has a platform. It reads this before its
  ready check, so a member whose prerequisite was merged in this batch's wave is not refused.
- `specter_run.py#plan` stays offline and reads ticks only.

**No tick in a member's PR.** `build.py` skips `write_tick` when the run was started with `--batch`. Its trust check is
unchanged: tasks.md is not a hit while it equals the base, and any edit of it by a worker halts, as today. A task run
alone (no `--batch`) writes its own tick, as v200 does.

**The close tick.** `story_pr.close` first reads the tip. When a merged task is unticked there, it writes one commit on
the tip, before `tip_gates`, so the gated and filled tip carries the ticks:

1. Under the sandbox lock (as `task_loop.move` takes it), detach the sandbox at the tip.
2. Apply `build.tick(text, n)` for each merged, unticked task. A DECISION task never has a PR, so it is never merged.
3. Check the result before writing. Exactly those lines differ, each only in its checkbox character, and every
   `tick` returned text. Otherwise hold the story (`unexpected`, nothing pushed).
4. Write the feature's tasks.md, and commit it with the identity and safe config the task line commits with
   (`workspace.py`).
5. Point `orch/<f>/integration` at the new commit, and push it with `Platform.push`: no force, so a tip that moved is
   refused. The sandbox lock is held from step 1 to here. A refusal holds the story at `infra`, with the action "let the
   factory bot update `orch/<f>/integration`, or tick these lines by a commit or PR into it, then remove the label".

The commit is journaled as `close_ticked` (tasks, head). It is the bot's second direct update of the integration
branch, after its creation (`publish.py#create_integration`); a maintainer ticks a DECISION task the same way. Task 2
rewrites the `shortcut:` there: a ruleset that allows updates only through a merged PR must let the factory bot through
for exactly these two updates, and the close tick's check (step 3) is what keeps the second one a tick.

**`batch.form`.** `form` drops the adjacent-checkbox rule (`checkbox_lines` and its check), since members no longer
tick. Its docstring and `orchestrator/README.md` say why. When `max_agents` is above 1, every child gets `--batch`, a batch of
one included, so no two open PRs carry ticks; at 1 no child gets it and each PR ticks its own line, as today.

### The merge order gated before the bar ([REQ-V490-03])

A new `TaskLoop.bar_merge(s, f)` replaces the bare `bar-merge` print. It is called from the organizer's `bar-merge`
stage and from `run_tasks` after children exit. For each waiting PR (open, not a draft, not labelled), in task order:

1. Fetch its head into the owned clone (`Platform.fetch` of `refs/heads/orch/<f>/task-<n>`) and read the tip.
2. When the tip is an ancestor of the head (`git merge-base --is-ancestor`), the merge is the head's own tree. Its PR's
   Gates block ran on that tree, and the bar checks it: print `bar-merge: #<pr> feature=<f>`, return 4. A PR built on
   the current tip takes this branch, as every PR does today. A held PR released after another task merged does not, at
   any `max_agents`: it is gated here, where today it reaches the bar ungated.
3. Otherwise, inside `main_tree(journal.root / "work" / <run> / "base")` (the trusted default tip, at the place
   `tip_gates` uses, so the gate output outlives the platform's temp dir), run `git merge-tree --write-tree <tip> <head>`.
   Exit 1 is a conflict, once both commits resolve. Then `git commit-tree <tree> -p <tip> -p <head>`, with the factory's
   identity (`workspace.ident`, as `-c` options), builds a local merge commit. It is never pushed; a ref under
   `refs/specter/order/` keeps it during the run. `tip_run(s, commit, base)` gates it.
4. Green (rc 0): print the line, return 4. The line driver runs organize and then the bar one after the other, and merges
   only the PR organize printed, so the factory moves no tip in between. `shortcut: a push to the integration branch from
   outside the line between the order gate and the bar's merge lands an ungated tree, which the story tip gate at close
   catches; print the gated tip on the bar-merge line and have line.py refuse a moved base when such a push is found.`
5. A conflict or red (rc 1): label the PR `specter:escalated` and post one escalation comment on it. The comment's marker
   is `escalation`, key `task=<f>/<n> run=<organizer run>`, so `hold_line` finds it. It gives the reason (the conflict,
   or the first gate error lines), `- rung:` from kind `decision` with cause `spec`, and the action: "close this PR,
   delete its branch and remove the label; the next run reruns the task on the new tip". Then try the next waiting PR.
6. No waiting PR passed: return None. The caller goes on with `run_tasks`, which lists the labelled PR among the holds.

A Docker fault or a refused gate inside `tip_run` holds the story, as it does at close. `tip_run` takes the gate lock
(`gaterun.gate_lock`, made callable with the organizer's journal), as v090 task 15 left for this step. Its `Halt` maps to
the organizer's own exits: `Halt(3)` (STOP) to `Stop`, any other to `Held` (`infra`). So an order gate,
a story tip gate and every child's gate container run one at a time (pick (c)). `organize.py` is at 394 lines: its
`bar-merge` branch changes from two lines to two lines.

### The batch in the task loop ([REQ-V490-04])

`run_tasks` keeps its pass:

1. STOP and the budget.
2. The tip.
3. The holds.
4. The ready set, minus held tasks, the story-PR task, tasks with an open PR and merged tasks.

A waiting PR goes to `bar_merge` first. Then:

- **Form.** `batch.form(ready, touches, cfg["max_agents"])`. Touches is `core.touches` on design.md at the tip
  (`git show <sha>:.specs/features/<f>/design.md`).
- **Fit.** A batch of two or more is cut to the members that fit the Docker VM. The VM must hold
  `members × (box_memory + 128 MiB)` (each box and its egress relay) plus 1 GiB (a toolchain install on a cache miss, at
  `--memory 1g`; the toolchain lock runs one at a time) plus `2 × box_memory` (a gate round: the gate container and its
  docker sidecar; the gate lock runs one at a time). `MemTotal` comes from one `docker info` read per pass, in the factory's Docker
  environment. A failed read leaves one member. The cut is journaled as `batch_cut` (members, MemTotal).
- **One member.** It runs as today: `move`, then `child(s, f, n)` on the sandbox, with `--batch` when `max_agents` is above 1.
- **Two or more.** Journal `batch_start` (feature, members, tip, worst case = members × `max_dispatches`). `move` to the
  tip (under the sandbox lock, as `move` takes it), then under the sandbox lock again make one clone per member at `STATE/work/batch-<id>/<n>/`. Each is a
  `git clone --local --no-checkout` of the sandbox, then `git checkout -q --detach <tip>` in it (without that step every
  file reads as deleted and precheck refuses the tree), both with git's safe config (no hook, template or filter of the
  operator's). Release the lock. Each clone has its own git common dir, so each child takes its
  own sandbox lock (`workspace.repo_key`).
- **Spawn.** Start every child at once: the argv `child()` builds, with `--sandbox <clone> --batch <id>` and the clone as cwd.
  Each child's stdout goes to our stderr, as now, and its stderr to `batch-<id>/<n>.err`. A file, not a pipe, so no child
  blocks on a full pipe while another is waited on.
- **Collect.** Wait for every child (blocking waits, no polling). Journal `organize_task` per child as today, plus
  `batch`, then `batch_end` (members, exit codes, wall seconds). Then act on all the exits together:
  - Any 3: `Stop`, after every child was reaped.
  - Any exit other than 0, 1 or 3: the first is held as today (`decision`, cause `spec`).
  - Each 1 is held, or rerun once in a later batch when its run says released (today's `again` rule, per task).
  - Each 0 expects its PR. One or more 0 exits go to `bar_merge`; if none of their PRs is open, hold `unexpected` as today.
- **Clones.** A clone whose child exited 0 is removed. Its PR is pushed and its work dir is the child's own. Any other
  clone and every `.err` file are kept for the maintainer until the story ends: story-end cleanup
  (`operations.py`, which removes ended runs' work dirs) also removes the `batch-*` dirs its journals name.
- **Signals.** As `child()` does for one child: on any exception or signal, terminate every child started, wait up to 30 s
  each, then kill, then re-raise. A child's escalation ends only its own line. Its siblings have their own clones, boxes
  and relays.

**Shared state.**

| What | With 2 or 3 children | Answer |
|---|---|---|
| The plan comment | two rows at once | `record.plan_comment`'s lock (v090 task 15) |
| Gate containers | memory, v090's safety requirement | the gate lock (v090 task 15); `tip_run` joins it here |
| The owned clone (`Platform.owned`) | none | per process: each child's `Platform` makes its own under a `mkdtemp` (`platform_gh.py`) |
| Egress relays | one relay's log attributes by offset | one relay per run already (`specter-<run>-egress`) |
| The toolchain volumes (`specter-jdk`, `specter-node`) | each child's preflight installs on a miss, outside the gate lock (`prepare.py`); a miss removes any partial install first, so two at once can delete each other's | `toolchain.prep` and `prep_node` hold a blocking `flock` on `STATE/locks/toolchain.lock`; this retires the `shortcut:` in `toolchain.py` ("add a lock when runs go parallel") |
| The box's Maven cache (`specter-box-m2`, mounted read-write in every box, `core.py#box_cmd`) | Maven's local repository has no lock across processes: one member's box can read a sibling's installed SNAPSHOT or a half-written file | `shortcut: members' boxes share specter-box-m2, as v090's accepted design chose; the gate container never mounts it, so a sibling's artifact can cost a fix round, never a verdict; give each member a copy of the volume when a batch shows it` |
| Journals, work dirs, container and network names, `board.html` | names per PID and run id; the board is written atomically | unchanged |
| The story budget | spent during a batch | checked before each pass; `shortcut: a batch can pass story_usd by its own spend (at most members × max_dispatches dispatches); check between dispatches when a batch overruns` |

## Decisions

### Qa How does a task say it needs no earlier task?
- a: An explicit `after: none` that the ready rule reads. One word in the kit's pattern; a spec says what it means.
- b: A task with no `after:` needs nothing. This changes every existing spec's meaning: v110's open tasks would all
  turn ready at once.
- c: Keep the rule; only tasks that name a ticked task can batch. On today's factory specs that batches nothing (#332).
- recommended: a
- decided: a 2026-12-26 coordinator, on the maintainer's order "2. as you suggest" (#332)

### Qb Two ticks on adjacent lines conflict: what changes?
- a: Keep each PR's own tick, and the rule that adjacent lines never share a batch. In factory specs every task is one
  line, so tasks 1 and 2 never batch.
- b: A task counts as done once its PR has merged into the integration branch, members carry no tick, and the organizer
  writes the tick (v200 Q1's option (b)).
- recommended: b
- decided: b 2026-12-26 coordinator, on the same order (#332)

### Qc Gate containers in a batch?
- a: One at a time (O17, v090's safety requirement), as the gate lock does now.
- b: Two at once on the 18 GiB VM. Gate rounds take about 100 s, and the memory sum only fits at `box_memory: 3g`.
- recommended: a
- decided: a 2026-12-26 coordinator, on the same order (#332)

## Choices made here

| Choice | Why | Alternatives weighed |
|---|---|---|
| The organizer ticks once, at the story's close, not after each merge | No commit lands between members' merges, so the order gate's trees stay as gated; one push per story | A tick commit after every bar merge: a push per task, and each one changes the next order gate's tree |
| The order gate is the exit-4 handshake itself, with no draft queue | The organizer prints `bar-merge` only after the merge result is green, and the driver merges only that PR; v090's queue (drafts, `--undo`, promotion) guarded a `main` that humans merged into | v090 task 18's draft-and-ready queue: more state for the same guarantee on a branch only the factory merges into |
| The batch runs in `run_tasks`, not a `batch` command | The loop already owns the tip, the holds, STOP, the budget and the sandbox lock; a second command would repeat them (#332, point 1) | v090 task 17's `batch` command, its repository lock and liveness check |
| No cache of order-gate results | A green order gate is followed by its merge at once; a rerun gates again only after a refused bar | A tree-sha cache (v090's `order_gates`): `shortcut: no order-gate cache; add one keyed by tree sha when a rerun's gate shows in wall time` |
| A child's stderr goes to a file | Several pipes read in turn can deadlock | One reader thread per child |
| The memory cut shrinks the batch; it never refuses | A batch of one is today's line, so a small VM loses throughput, not the story | v090's refusal (exit 2) |

## Trade-offs

| Option | Gains | Costs | Ops impact |
|---|---|---|---|
| **This design: N `task` children from `run_tasks`, each on its own clone; the merge order gated in the exit-4 handshake; done on merge, ticked at close** | About 15 % per story with 2 builders, 20 to 25 % with 3 (#332's numbers); every slice 1 and 2 invariant holds per child | One order gate per extra member (~100 s, serialized); a clone per member | `organize_task`, `batch_start`/`batch_end`, `batch_cut` and `close_ticked` in the journal; a held order gate is a labelled PR with one comment |
| v090 slice 3 as written (a `batch` command, a repository queue, a tick PR) | Covers PRs into `main` that humans merge | Duplicates the loop; its queue and tick PR guard a flow the integration branch replaced | More state to reconcile on every run |
| Stay serial | No code | No throughput | None |

## Tests

- **Task 1:** a `spec_graph` test (a task with `after: none` is ready while a lower task is open; no edge; `after: nothing`
  stays unreadable). A platform line with `after: none` passes `spec_lint` (t27). `core.ready_tasks` and `resume.unmerged`
  cases.
- **Task 2:** `ready_tasks` with a merged, unticked prerequisite. Precheck with a fake platform that reports it merged. A
  `--batch` build round writes no tick. The close tick: exactly the merged lines flipped, and a refusal when the
  result differs elsewhere or the push is refused. `form` puts adjacent lines in one batch.
- **Task 3:** a PR built on the tip runs no gate; a PR on a moved tip, green, prints `bar-merge`; a conflict and a red
  result each label, comment and print nothing; at `max_agents: 1` a held PR released after another task merged is gated;
  `tip_run` waits on a held gate lock, and a STOP during that wait exits as `Stop`.
- **Task 4:** fake children that record start and end times overlap. Each runs on its own clone at the tip. One member's
  exit 1 leaves the other's PR. A memory cut to one runs one child on the sandbox. A SIGTERM terminates every child. Two
  toolchain installs never overlap. At `max_agents: 1` the child's argv and sandbox are today's. Story-end cleanup removes
  the story's kept clones.
- **Task 5:** one selftest case. A fixture story whose tasks 1 and 2 say `after: none` with disjoint Touches, and whose
  task 3 is the story PR. It runs with `max_agents: 2` through the organizer and a fake line driver. Expected: two
  children at once, one order gate, two merges, then the close tick commit.
- Each test is red first, and a mutant of the code it guards turns it red.

## Everything else stays ([REQ-V490-06])

With `max_agents: 1` no clone is made, no child gets `--batch`, a task PR carries its own tick, and `bar_merge` takes its
ancestor branch for every PR built on the current tip, which runs no gate. The one new behaviour at 1 is a gate on a held
PR released after another task merged (step 2 above). The bar, the trust check's tick rule for a task run alone, the gate container and
the plan comment lock are called, not changed. No dependency is added; kit scripts stay Python 3.8 clean; `core.py` and
`organize.py` stay within 400 lines (task 2 replaces lines there), and `task_loop.py` splits before it passes 400.

## Rollout / rollback

Two-way. `max_agents` stays 1 unless a run config sets it; with 1, `after: none`, the merged-set read and the order gate on
a released PR over a moved tip are live; the first two are no-ops on a story whose tasks run one at a time. Rollback: revert the task's PR; ticks written at close are plain
commits on an integration branch.

## Proof ([REQ-V490-05])

The selftest case of task 5, in G6. The live run with `max_agents: 2` on the pilot repository is the follow-up named in
requirements.md's Out of scope.

## Spec and doc impact ([REQ-V490-05])

- `docs/factory-config.md`: `max_agents` runs batches; the memory cut.
- `docs/run-the-factory.md` ("A task is ready when its `after:` tasks are ticked"): ticked, or merged; `after: none`.
- `docs/reference.md` (the platform task grammar `after: N`): `after: none`.
- `orchestrator/README.md`: the batch, the order gate, the close tick; `form` without the adjacent-line rule.
- `kit/playbooks/organize.md`: waves run at once up to `max_agents`.
- `kit/playbooks/new-feature.md`: `after: none`.
- v090 `tasks.md`: tasks 16 to 21 carry "Superseded by v490" (the evidence pause stays on #332).
- `README.md` (the orchestrator "runs one task at a time"): one task at a time by default, up to three of a story when
  configured.
- CHANGELOG.

**Retired phrases.** A task that makes a sentence false greps the living docs (everything but `.specs/features/`,
`CHANGELOG.md` and `docs/retro/`) for it in its Verify step, not only the files it edits. Each sentence is named in its
task: the adjacent-line rule (task 2), "only `plan` reads it", "nothing runs a batch" and the toolchain `shortcut:`
(task 4), and "runs one task at a time" about the orchestrator and "ready when its `after:` tasks are ticked" (task 5). The kit's own one-task-at-a-time rule for a
session (`next-task.md`, `spec-rules.md`) is about a person's work and stays.
