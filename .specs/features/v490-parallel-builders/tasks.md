# v490 Parallel builders — Tasks

Deploy impact: kit and orchestrator. Projects get `after: none` in the kit's task grammar (`spec_graph.py` and the
new-feature playbook; `spec_lint.py` already passes it) on upgrade. Specter's factory runs up to `max_agents` tasks of a
story at once when a run config sets it (default 1), gates each merge order before the bar, and ticks merged tasks at
the story's close. At 1 the one new behaviour is a gate on a held PR released after another task merged. No new config
key. No installer change.

## ▶ Resume here (2026-12-28)

- **Goal.** #332 slice 2: the organizer's task loop runs a batch of up to 3 disjoint tasks at once, and the
  integration branch stays green between their merges.
- **How.** One PR per task to `main`, through the bar (`main_bar.py`), as specter builds now. Task 1 is
  `kit/scripts/*` (the trust row); tasks 2 to 4 touch `orchestrator/*` (guarded, and the trust layer: precheck, the tick
  rule, what reaches the bar). Each is built by hand on deep, reviewed deep and adversarially, and briefed by
  `inspection.py brief`. One task at a time: each shares a file with the next (`orchestrator/tests/sections/batch.sh`,
  `task_loop.py`, `organize.py`).
- **Order constraint.** Task 4 (the spawn) lands only after task 3 (the order gate), so no merged state runs a batch
  whose merge order is not gated.
- **Retired phrases.** `git grep -n -i <phrase> -- ':!.specs/features' ':!CHANGELOG.md' ':!docs/retro'` is the
  living-docs grep each Verify step below names.

- [x] 1 **`after: none` in the ready rule.** The kit's `AFTER` pattern, the graph states, the spec prompt, the ready-rule tests · after: none — [REQ-V490-01] [REQ-V490-06]
  Touches: `kit/scripts/spec_graph.py` (`AFTER`), `orchestrator/prompts/spec.md` (the `after:` rule),
  `kit/playbooks/new-feature.md` (one line), `tests/spec_view_test.py` (the graph's states), `tests/sections/platform.sh`
  (t27: a platform line with `after: none` passes), a new `orchestrator/tests/ready_test.py` (`core.ready_tasks` and
  `resume.unmerged` with `after: none`; `resume_test.py` is at 400 lines), `orchestrator/tests/sections/batch.sh` (runs
  it).
  Goal: a task line with `after: none` is ready while open, everywhere the ready rule is read
  Read: design.md `after: none`; `kit/scripts/spec_graph.py#parse`; `orchestrator/core.py#ready_tasks`, `#after`;
  `orchestrator/resume.py#unmerged`
  Do: red first: the graph, ready-set and unmerged cases fail; then the pattern. Kit scripts: Python 3.8 clean
  Verify: `python3 tests/spec_view_test.py && (cd orchestrator && python3 tests/ready_test.py)` exits 0; then the full
  gates (t27 runs in G3)
  Built 2026-12-28 (#332): `spec_graph.AFTER` takes `none`; `core.ready_tasks`, `resume.unmerged`, `spec_lint` and
  `spec_view` ("no prerequisite") needed no change. spec_view_test 1 new, ready_test 4 (in section `batch`), t27 n; two
  mutants of the pattern (`nil`, any word) turn both suites red.
- [x] 2 **Done on merge; the organizer ticks at close.** The merged set in the ready rule, precheck and stage; `--batch` above 1; the close tick commit; `form` without the adjacent-line rule · after: 1 — [REQ-V490-02] [REQ-V490-06]
  Touches: `orchestrator/core.py` (`ready_tasks`; at the 400-line budget), `orchestrator/platform_gh.py` (the merged
  reader), `orchestrator/story_pr.py` (`close`; its `merged` moves to `task_loop.py`), `orchestrator/organize.py` (`tip_stage`; at 394 lines),
  `orchestrator/task_loop.py` (`run_tasks`, `child`'s `--batch` above 1), `orchestrator/prepare.py` (`precheck`),
  `orchestrator/build.py` (`write_tick` under `--batch`), `orchestrator/batch.py` (`form`, `checkbox_lines`),
  `orchestrator/publish.py` (the integration ruleset `shortcut:`), `orchestrator/tests/batch_test.py`, a new
  `orchestrator/tests/merged_test.py`, `orchestrator/tests/sections/batch.sh` (runs it), `orchestrator/README.md`,
  `docs/factory-config.md` (the adjacent-line phrase).
  Goal: a merged task counts as done, no two open PRs carry ticks, and the story PR's tip carries every tick
  Read: design.md Done on merge; `orchestrator/build.py#tick`, `#write_tick`, `#trust_check`; `orchestrator/story_pr.py#close`;
  `orchestrator/task_loop.py#move`; `orchestrator/publish.py#create_integration`
  Do: red first: the merged ready set, precheck, a `--batch` round, the close tick and its refusals (another diff, a
  refused push with both ways out), and `form` on adjacent lines fail; then the code
  Verify: `cd orchestrator && python3 tests/merged_test.py && python3 tests/batch_test.py` exits 0; the living-docs grep
  for "checkbox lines do not overlap" finds nothing; then the full gates
  Built 2026-12-28 (#332): `platform_gh.merged_tasks` (the one reader, behind `TaskLoop.merged`, which `story_pr` and
  `organize.tip_stage` share), `core.ready_tasks(text, merged)`, precheck reads it before its ready check (prerequisites
  only: a task's own merged PR stays resume's), `build.may_tick` (no tick and no tick pass under `--batch`),
  `TaskLoop.close_tick` (called first in `story_pr.close`; bytes end to end, the commit's blob checked before the push),
  a `--batch <journal>-<n>` id for every child above one agent, `workspace.bot_ident` (shared with `task.commit_ident`),
  and `batch.form` without `tasks_md`. merged_test 22 (in section `batch`); batch_test, route_test's run_tasks harness
  and the unreadable-word cases of task 1's review (#332) updated. `core.py` stays at 400 lines.
- [x] 3 **The merge order gated before the bar.** `bar_merge`: ancestor check, merge-tree and commit-tree, `tip_run` under the gate lock, a held PR on conflict or red · after: 2 — [REQ-V490-03] [REQ-V490-06]
  Touches: `orchestrator/task_loop.py` (a new `bar_merge`), `orchestrator/organize.py` (the `bar-merge` branch),
  `orchestrator/operations.py` (`tip_run` under the gate lock; `Halt` to `Stop` or `Held`), `orchestrator/gaterun.py`
  (`gate_lock` callable with a journal), a new `orchestrator/tests/order_gate_test.py`,
  `orchestrator/tests/sections/batch.sh` (runs it), `orchestrator/README.md`.
  Goal: no PR reaches the bar whose merge onto the current tip was not gated green
  Read: design.md The merge order gated; `orchestrator/operations.py#tip_gates`, `#tip_run`, `#main_tree`;
  `orchestrator/task_loop.py#hold_line`; `orchestrator/gaterun.py#gate_lock`; `tests/live/factory/line.py#drive`
  Do: red first: the ancestor case, a green moved tip, a conflict and a red merge, a released PR over a moved tip at
  `max_agents: 1`, the gate lock wait and a STOP during it fail; then the code
  Verify: `cd orchestrator && python3 tests/order_gate_test.py` exits 0; then the full gates
  Built 2026-12-28 (#332): `TaskLoop.bar_merge` (both callers: the organizer's `bar-merge` stage, then `run_tasks` when
  nothing passed, and a child's exit 0) and `TaskLoop.order_gate` (merge-tree, commit-tree with the factory's identity,
  a ref under `refs/specter/order/`, `tip_run`); `gaterun.gate_lock(journal)` as a module function, taken by `tip_run`
  (`Halt(3)` to `Stop`, any other to `Held` infra; `TipGatesTest` takes it under a temp STATE). order_gate_test 13 (in
  section `batch`); task 2's two re-review advisories folded in (the close tick checks its blob before `branch -f`; a
  red test for `keepends`). `organize.py` 398 lines and `operations.py` 397 after main's v500 and v510.
- [x] 4 **The batch in the task loop.** Form, fit, clones, N children at once, collect, signals; the toolchain lock; kept clones cleaned at story end · after: 3 — [REQ-V490-04] [REQ-V490-06]
  Touches: `orchestrator/task_loop.py` (`run_tasks`, `child`, a batch spawn and collect; split to a new module if it
  passes 400 lines), `orchestrator/toolchain.py` (`prep`, `prep_node` under the toolchain lock; its `shortcut:`),
  `orchestrator/operations.py` (story-end cleanup of the story's `batch-*` dirs), a new
  `orchestrator/tests/batch_loop_test.py`, `orchestrator/tests/sections/batch.sh` (runs it), `orchestrator/README.md`,
  `docs/factory-config.md`.
  Goal: with `max_agents: 2`, two disjoint ready tasks run at once, each on its own clone, and with 1 the line is today's
  Read: design.md The batch in the task loop, Shared state; `orchestrator/task_loop.py#child`, `#move`;
  `orchestrator/toolchain.py#prep`; `orchestrator/operations.py` (story-end cleanup); `orchestrator/batch.py#form`
  Do: red first: the overlap, clone, sibling-halt, memory-cut, SIGTERM, toolchain-lock and cleanup cases fail; then
  the code
  Verify: `cd orchestrator && python3 tests/batch_loop_test.py` exits 0; the living-docs grep finds none of "only `plan`
  reads it", "nothing runs a batch" and "add a lock when runs go parallel"; then the full gates
  Built 2026-12-29 (#332): a new `orchestrator/batch_run.py` (`BatchRun`, mixed into `TaskLoop`: `batch_of`, `fit`,
  `run_batch`, `batch_dirs`); `TaskLoop.child_argv` and `run_of` shared by `child` and the batch; `run_tasks` acts on every
  exit of a pass together. Fit counts one 1 GiB install, since the toolchain lock (`toolchain._install`,
  `STATE/locks/toolchain.lock`) runs one at a time (#332 advisory; design.md's Fit says so). batch_loop_test 14 (in section
  `batch`); 26 mutants, each red. Task 3's re-review advisories folded in: the conflict-line cap's red test, its two
  `shortcut:` comments, the line count above. `task_loop.py` 328 lines, `operations.py` 398, after the review's advisories.
- [x] 5 **Docs and proof.** The docs, v090's superseded tasks, CHANGELOG, and one selftest case end to end · after: 1, 4 — [REQ-V490-05]
  Touches: `kit/playbooks/organize.md`, `README.md` (the orchestrator's one-task line), `docs/run-the-factory.md` (the
  ready rule), `docs/reference.md` (the platform `after:` grammar), `.specs/features/v090-orchestrator/tasks.md` (tasks
  16 to 21: a superseded note), `CHANGELOG.md`, `orchestrator/tests/sections/batch.sh` (the end-to-end case), the
  fixture it needs under `orchestrator/tests/`.
  Goal: the docs say what runs, and one selftest proves a batch end to end with fakes
  Read: design.md Proof, Spec and doc impact; `orchestrator/tests/sections/batch.sh`; the organizer cases in G6 (o32)
  Do: red first: the selftest case fails before task 4's code is on the branch; then the docs
  Verify: `sh tests/gates.sh --docker --only G6` and G4 exit 0; the living-docs grep finds no doc saying the
  orchestrator "runs one task at a time" without the default named, and none saying a task is ready only when its
  `after:` tasks are ticked
  Built 2026-12-29 (#332): G6 section `batchrun` (in `sections/batch.sh`): one organize pass runs tasks 1 and 2 as one batch
  and names task 1's PR, a second pass order-gates task 2's PR over the moved tip, a third ticks both at close; red on
  task 3's tree (no batch). The fakes take two children at once: the fake docker keeps one file per egress relay and
  answers `docker info` from `$FAKE_DOCKER_LOG.mem`, the fake gh locks each call. Docs: the root README, `organize.md`,
  `run-the-factory.md` (the ready rule), `reference.md` (`after: none`), the operating model's status row; v090 tasks
  16 to 21 carry their superseded note; CHANGELOG. The deck and roadmap wait for the release refresh.
