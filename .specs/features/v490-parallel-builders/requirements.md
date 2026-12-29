# v490 Parallel builders: up to three tasks of one story at once — Requirements

Status: Done 2026-12-29 (task PRs #925, #926, #927 and #933 to main; picks (a) to (c) by the coordinator on the maintainer's order of 2026-12-26, #332)
The maintainer's words on #332: "2. as you suggest". The three picks are the coordinating session's (design.md Decisions).
Tracker: #332 (slice 2 of parallel builders), part of #343, milestone 0.15.0.
Supersedes v090 tasks 16 to 21 (the `batch` command, its queue and its tick PR) for the factory's line; v090 tasks 14
and 15 (batch formation, the plan comment lock, the gate lock, `gaterun.verdict`) are built and reused here.
Size M to L: the ready rule in the kit and the orchestrator, who ticks, the merge order gated, the batch in the task
loop, and the docs. Every task touches `orchestrator/*` or `kit/scripts/*`: built by hand, one PR per task to `main`
through the bar, as specter builds now.

## Why

A story runs as the organizer's task loop (`orchestrator/task_loop.py#run_tasks`): one `task` child at a time at the
integration tip; the line driver merges its PR at the bar; the loop runs again. A median task takes 277 s, about 160 s
of it agents that could run side by side (#332, re-read of 12-26). `max_agents` exists (v090 task 14), but only `plan`
reads it, and on today's specs it would batch nothing:

- **No task can say "no prerequisites".** A task with no `after:` waits for every lower-numbered open task
  (`orchestrator/core.py#ready_tasks`), and `after:` takes only numbers (`kit/scripts/spec_graph.py` `AFTER`). On the
  pilot repository's 4-task property-test story, tasks 1 and 2 touch disjoint files, yet the ready set is {1}.
- **Adjacent ticks conflict.** Each task PR ticks its own line (v200), git conflicts on changed lines that touch, so
  `batch.form` keeps adjacent checkbox lines apart, and in factory specs every task is one line.
- **Nothing runs a batch, and nothing gates the merge order.** The bar checks gates at a PR's head, not at its merge
  onto a tip that moved: two PRs green alone can break the branch together (the R2 break, #240).

## Requirements

Terms: a **batch** is the set of ready tasks the loop runs at once (`batch.form`: Touches disjoint, at most
`max_agents`); a **member** is a task of a batch of two or more; the **tip** is `orch/<feature>/integration`'s head;
a task is **merged** when its `orch/<feature>/task-<n>` PR by the bot has merged into that branch.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V490-01] | **`after: none`.** A task line MAY say `after: none`: the task has no prerequisite, so it is ready while open whatever lower-numbered tasks are open. The kit's pattern (`spec_graph.AFTER`), the graph's states, the orchestrator's ready rule and resume's prerequisite set SHALL read it so; an `after:` that is neither `none` nor numbers stays unreadable (never ready). `spec_lint`'s platform task lines already pass it, unchanged. The spec station prompt SHALL ask for `after: none` or `after: N` on every task line but the story-PR task's. | Tests in the diff: `spec_graph` (state ready, no implicit edge, `after: nothing` unreadable) and a platform line with `after: none` (t27), in G3; `core.ready_tasks` and `resume.unmerged` cases, in G6; G3, G4 and G6 green |
| [REQ-V490-02] | **Done on merge; the organizer ticks** (pick (b)). The loop's ready set and its stage reading SHALL count a merged task as done whether or not its line is ticked at the tip, and the child's precheck SHALL accept a prerequisite that is merged. A child started with `--batch` SHALL carry no tick, and when `max_agents` is above 1 every child gets `--batch`; at 1 each task PR keeps v200's own tick. Before the story's close fills the story PR, the organizer SHALL tick every merged, unticked task in one commit on the tip, pushed with no force; its diff SHALL be checked first (the feature's tasks.md only, only those checkbox flips); a refused push SHALL hold the story naming both ways out (let the bot update the branch, or tick by hand). The `shortcut:` on integration rulesets SHALL name the bot's two direct updates (creation and the close tick). `batch.form` SHALL drop the adjacent-line rule. | Tests: the ready set with a merged, unticked prerequisite; precheck accepts it; a member's round writes no tick; the close tick commit flips exactly the merged lines and refuses any other diff; `form` batches adjacent lines; each new test file runs in G6's `batch` section; G6 green |
| [REQ-V490-03] | **The merge order is gated before the bar** (the R2 break). Before the organizer prints `bar-merge: #<pr>`, when the tip is not an ancestor of that PR's head, it SHALL build the merge of the head onto the tip as a local commit (never pushed) and gate it as the story tip is gated, under the gate lock. Green: print the line. A conflict or red: label the PR `specter:escalated` with one escalation comment saying to close it and delete its branch so the task reruns on the new tip, and go on with the line. When the tip is an ancestor of the head, no gate runs (the PR's own Gates block ran on that tree); a held PR released after another task merged is gated at any `max_agents`. A STOP during the gate lock's wait SHALL exit as a stop. | Tests: a PR built on the tip gates nothing; a PR whose merge onto a moved tip is green prints `bar-merge`; a conflict and a red merge each label and comment and print no `bar-merge`; a released PR over a moved tip is gated at `max_agents: 1`; the story tip gate run holds the gate lock; the test file runs in G6's `batch` section; G6 green |
| [REQ-V490-04] | **The loop runs a batch** (pick (c): one gate at a time). When no PR waits for the bar, `run_tasks` SHALL form the batch from the ready set (minus held tasks, the story-PR task and any task with an open PR) and the design's Touches; a batch of one runs as today. A batch of two or more SHALL make one local clone of the sandbox per member, detached at the tip, start one `task <feature> <n> --sandbox <clone> --plan <story> --batch <id>` child per member together, wait for every child, and treat each exit as today's single child does; a sibling's escalation SHALL not stop the others. The batch SHALL be cut to the members that fit the Docker VM's memory with one gate round, at least one. SIGTERM or Ctrl-C SHALL reach every child it started, and the loop SHALL reap each before it exits. Toolchain installs SHALL be serialized. Kept clones SHALL be removed by story-end cleanup. | Tests: two members' fake children run at once (their start and end times overlap); each runs on its own clone at the tip; one member's halt leaves the other's PR; a memory cut to one runs serially; a SIGTERM reaches every child; two toolchain installs never overlap; story-end cleanup removes the kept clones; with `max_agents: 1` the child's argv and the sandbox are today's; the test file runs in G6's `batch` section; G6 green |
| [REQ-V490-05] | **Docs and proof.** `docs/factory-config.md` (`max_agents` now runs batches), `orchestrator/README.md` (the batch, the order gate, the close tick), `README.md` (the orchestrator runs one task at a time by default), `docs/run-the-factory.md` and `docs/reference.md` (the ready rule and the `after:` grammar), `kit/playbooks/organize.md` (waves run at once up to `max_agents`), the kit's new-feature playbook (`after: none`) and CHANGELOG SHALL say what this spec built. v090's tasks 16 to 21 SHALL carry a note that v490 supersedes them. One selftest case SHALL run a fixture story with two `after: none` tasks and `max_agents: 2` through the organizer with fakes: two children at once, one order gate, both merged, the close tick commit. | G1 and G4 (docs check, citations) green; the selftest case in G6 green |
| [REQ-V490-06] | **Everything else stays.** `max_agents` defaults to 1, and with 1 the line runs as today: no clone, no `--batch`, the task's own tick, no order gate on a PR built on the tip. No new dependency; kit scripts stay Python 3.8 clean; orchestrator files stay within 400 lines; the bar, the trust check's tick rule for a task run alone, the gate container and the plan comment lock are reused, not changed. | Review of the diff; G1, G3, G4 and G6 green |

## Out of scope

- **A live batch on a real repository.** The first run with `max_agents: 2` on the pilot repository is the follow-up
  that proves the gain (#332); the factory does not run on specter.
- **Gate runs side by side.** One gate container at a time stays (pick (c), v090's safety requirement). Allowing two on the 18 GiB VM
  is a later choice, after a live batch shows the gate wait.
- **Batches across stories or repositories.** The organizer's lock keeps one story per sandbox; a batch stays inside one
  story.
- **v090 task 16's red-tip issue and evidence pause.** The story tip is gated at close (v260's story tip gate) and each merge
  order here; the evidence pause stays unbuilt, on #332.
- **The board grouping a batch's runs.** It already lists concurrent runs; a merged, unticked task shows as ready on the
  task graph until the close tick.
- **Writing `after: none` into existing specs.** Only new specs from the spec station get it; hand-written specs may
  add it.
