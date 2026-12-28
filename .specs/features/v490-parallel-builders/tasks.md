# v490 Parallel builders — Tasks

Deploy impact: kit and orchestrator. Projects get `after: none` in the kit's task grammar (`spec_graph.py`,
`spec_lint.py`, the new-feature playbook) on upgrade. Specter's factory runs up to `max_agents` tasks of a story at once
when a run config sets it (default 1: no change), gates each merge order before the bar, and ticks merged tasks at the
story's close. No new config key. No installer change.

## ▶ Resume here (2026-12-28)

- **Goal.** #332 slice 2: the organizer's task loop runs a batch of up to 3 disjoint tasks at once, and the
  integration branch stays green between their merges.
- **How.** One PR per task to `main`, through the bar (`main_bar.py`), as specter builds now. Task 1 is
  `kit/scripts/*` (the trust row); tasks 2 to 4 touch `orchestrator/*` (guarded, and the trust layer: precheck, the tick
  rule, what reaches the bar). Each is built by hand on deep, reviewed deep and adversarially, and briefed by
  `inspection.py brief`. Waves: 1; then 2 and 3; then 4; then 5.
- **Order constraint.** Task 4 (the spawn) lands only after task 3 (the order gate), so no merged state runs a batch
  whose merge order is not gated.

- [ ] 1 **`after: none` in the ready rule.** The kit's `AFTER` pattern, the graph states, spec_lint's platform lines, the spec prompt · after: none — [REQ-V490-01] [REQ-V490-06]
  Touches: `kit/scripts/spec_graph.py` (`AFTER`), `kit/scripts/spec_lint.py` (the platform task line's `after:`),
  `orchestrator/prompts/spec.md` (the `after:` rule), `kit/playbooks/new-feature.md` (one line), `tests/spec_view_test.py`
  (the graph's states), `tests/sections/platform.sh` (t27: a platform line with `after: none` passes, `after: nothing`
  fails), `orchestrator/tests/resume_test.py` (one case; the file is at 400 lines, so the case replaces lines or moves to
  a new test file).
  Goal: a task line with `after: none` is ready while open, everywhere the ready rule is read
  Read: design.md `after: none`; `kit/scripts/spec_graph.py#parse`; `orchestrator/core.py#ready_tasks`, `#after`;
  `orchestrator/resume.py#unmerged`
  Do: red first: the graph, lint, ready-set and unmerged cases fail; then the pattern. Kit scripts: Python 3.8 clean
  Verify: the new tests exit 0; then the full gates
- [ ] 2 **Done on merge; the organizer ticks at close.** The merged set in the ready rule, precheck and stage; no tick under `--batch`; the close tick commit; `form` without the adjacent-line rule · after: none — [REQ-V490-02] [REQ-V490-06]
  Touches: `orchestrator/core.py` (`ready_tasks`; at the 400-line budget), `orchestrator/platform_gh.py` (the merged
  reader), `orchestrator/story_pr.py` (`merged`, `close`), `orchestrator/organize.py` (`tip_stage`; at 394 lines),
  `orchestrator/task_loop.py` (`run_tasks`), `orchestrator/prepare.py` (`precheck`), `orchestrator/build.py`
  (`write_tick` under `--batch`), `orchestrator/batch.py` (`form`, `checkbox_lines`), `orchestrator/tests/batch_test.py`,
  a new `orchestrator/tests/merged_test.py`, `orchestrator/README.md`.
  Goal: a merged task counts as done, members carry no tick, and the story PR's tip carries every tick
  Read: design.md Done on merge; `orchestrator/build.py#tick`, `#write_tick`, `#trust_check`; `orchestrator/story_pr.py#close`;
  `orchestrator/task_loop.py#move`; `orchestrator/publish.py#create_integration`
  Do: red first: the merged ready set, precheck, a `--batch` round, the close tick and its refusals, and `form` on adjacent
  lines fail; then the code
  Verify: `cd orchestrator && python3 tests/merged_test.py && python3 tests/batch_test.py` exits 0; `git grep -n -i <phrase> -- ':!.specs/features' ':!CHANGELOG.md' ':!docs/retro'`
  finds no living doc that still states the adjacent-line rule ("checkbox lines do not overlap"); then the full gates
- [ ] 3 **The merge order gated before the bar.** `bar_merge`: ancestor check, merge-tree and commit-tree, `tip_run` under the gate lock, a held PR on conflict or red · after: none — [REQ-V490-03] [REQ-V490-06]
  Touches: `orchestrator/task_loop.py` (a new `bar_merge`), `orchestrator/organize.py` (the `bar-merge` branch),
  `orchestrator/operations.py` (`tip_run` under the gate lock), `orchestrator/gaterun.py` (`gate_lock` callable with a
  journal), a new `orchestrator/tests/order_gate_test.py`, `orchestrator/README.md`.
  Goal: no PR reaches the bar whose merge onto the current tip was not gated green
  Read: design.md The merge order gated; `orchestrator/operations.py#tip_gates`, `#tip_run`, `#main_tree`;
  `orchestrator/task_loop.py#hold_line`; `orchestrator/gaterun.py#gate_lock`
  Do: red first: the ancestor case, a green moved tip, a conflict and a red merge, and the gate lock wait fail; then
  the code
  Verify: `cd orchestrator && python3 tests/order_gate_test.py` exits 0; then the full gates
- [ ] 4 **The batch in the task loop.** Form, fit, clones, N children at once, collect, signals; the owned-clone and toolchain locks · after: 2, 3 — [REQ-V490-04] [REQ-V490-06]
  Touches: `orchestrator/toolchain.py` (`prep`, `prep_node` under the toolchain lock),
  `orchestrator/task_loop.py` (`run_tasks`, `child`, a batch spawn and collect; split to a new module if it
  passes 400 lines), `orchestrator/platform_gh.py` (the owned-clone lock), `orchestrator/workspace.py` (`lock`, if a
  helper is needed), a new `orchestrator/tests/batch_loop_test.py`, `orchestrator/README.md`, `docs/factory-config.md`.
  Goal: with `max_agents: 2`, two disjoint ready tasks run at once, each on its own clone, and with 1 the line is today's
  Read: design.md The batch in the task loop, Shared state; `orchestrator/task_loop.py#child`, `#move`;
  `orchestrator/platform_gh.py#push`, `#fetch`; `orchestrator/batch.py#form`
  Do: red first: the overlap, clone, sibling-halt, memory-cut, SIGTERM and owned-lock cases fail; then the code
  Verify: `cd orchestrator && python3 tests/batch_loop_test.py` exits 0; `git grep -n -i <phrase> -- ':!.specs/features' ':!CHANGELOG.md' ':!docs/retro'` finds
  none of "only `plan` reads it", "nothing runs a batch" and "add a lock when runs go parallel"; then the full gates
- [ ] 5 **Docs and proof.** The docs, v090's superseded tasks, CHANGELOG, and one selftest case end to end · after: 4 — [REQ-V490-05]
  Touches: `kit/playbooks/organize.md`, `README.md` (the orchestrator's one-task line), `.specs/features/v090-orchestrator/tasks.md` (tasks 16 to 21: a superseded
  note), `CHANGELOG.md`, `orchestrator/tests/sections/batch.sh` (the end-to-end case), the fixture it needs under
  `orchestrator/tests/`.
  Goal: the docs say what runs, and one selftest proves a batch end to end with fakes
  Read: design.md Proof, Spec and doc impact; `orchestrator/tests/sections/batch.sh`; the organizer cases in G6 (o32)
  Do: red first: the selftest case fails before task 4's code is on the branch; then the docs
  Verify: `sh tests/gates.sh --docker --only G6` and G4 exit 0; `git grep -n -i <phrase> -- ':!.specs/features' ':!CHANGELOG.md' ':!docs/retro'` finds
  no doc saying the orchestrator "runs one task at a time" or "it runs one task at a time" without the default named
