# How the factory works

The orchestrator in [`orchestrator/`](../orchestrator/README.md) takes one task from a spec and ends at a pushed branch with a pull request, or at an escalation. It is a script, not an agent. It starts agents as separate headless runs and decides itself what happens next. The line is in [`orchestrator/task.py`](../orchestrator/task.py): `run_task` calls the stations in order and `TaskRun` carries what one station hands the next.

![The factory line: setup, pass list, build, gates, review, assemble and publish, with the fix-round loop, the escalation exit, the human merge, the recorder and the harness](img/factory-line.svg)

Who is who, and the same task as the Foreman, Architect, Builder and Inspector see it:

![Who is who in the factory: one human, deterministic scripts, three LLM agents and three bot identities that are not agents](overview/factory-cast.svg)

![One task through the factory, by role](overview/factory-flow.svg)

## The stations

The times come from one real task, E2 task 1 in the R2 run 1 report: 280 s in all, three agent dispatches on a small Java change. A bigger task takes longer, and a task with a fix round takes about a build and a review longer. Setup and assemble have no timing of their own; together they are the roughly 23 s the other stations leave.

| Station | What it does | Model | Hands on | Time |
|---|---|---|---|---|
| Setup (precheck, reconcile, prepare) | Checks the task exists and is ready. Reconciles it against the journal and the platform, so a rerun neither repeats nor duplicates work. Prepares the worktrees, the base and the task copy. | none | a claimed task and clean worktrees | with assemble, about 23 s |
| Pass list | Reads the spec and writes `done.md`, the list of what done means for this task. It is committed before any code and the builder may not edit it. | Opus | the pass list | 21 s |
| Build | Writes the failing test, then the code, in the box container. A fix round runs here again with the failure or the review blockers as input. | Sonnet | a head commit | 134 s |
| Gates | Runs the project's gates from a trusted copy of the base in a second container with no network. | none (scripts) | gate output, green or red | 38 s |
| Review | A fresh-context reviewer reads the diff against the spec and the pass list and lists blockers and advisories. | Opus | a verdict | 55 s |
| Assemble | Builds the PR text from the gate output, the review, the risk tier and the readiness verdict, and screens it for text aimed at agents. | none | `pr.md` | see setup |
| Publish | Pushes the `orch/<feature>/task-<n>` branch and opens the PR on the platform. | none | a PR | 9 s |

Gates and review run after every build. A red gate or a review blocker spends one fix round, and the same counter covers both. After two fix rounds the task escalates instead of trying again (`Halt` in `task.py`).

Every station writes to the recorder: the journal (one JSON line per event, the source of every number in the evals), the board and the plan comment on the platform. That is what lets a later session see where a task stands.

## The harness

The harness is what the stations run inside. [`docs/guardrails.md`](guardrails.md) lists each check with the code that does it and the test that proves it.

| Part | What it does |
|---|---|
| Box container | Each agent runs in a throwaway container: non-root, no capabilities, no docker socket, limited memory, CPU and processes. It mounts only the run's folders. |
| Gate container | Gates run in another container with no network and one writable export. |
| Trust check | The risk tier and the rules are read at the base commit, so a change cannot rewrite its own rules. |
| PR-text screening | Text that agents wrote is scanned before it is posted. A flagged line is replaced with a note that it was withheld. |
| Platform adapter | All GitHub writes go through one adapter. Its App token comes from the Keychain and is never printed. The bot may write only `orch/*` branches, its own PRs, issues and comments. |
| Resume reconciler | Before any dispatch it decides what a rerun does with the task, from the journal and the platform. |

## How a human stays in control

- **The merge.** The bot cannot merge or tag; rulesets on the repository forbid it. A person reads the PR, with its tier and readiness verdict, and merges.
- **Escalation release.** When a task escalates, the orchestrator opens an issue with the label `specter:escalated` and holds the task. Only a login listed in `platform.maintainers` that is not the bot can release it, by closing the issue, deleting the branch or removing the label. A missing actor escalates again. Nothing in the code removes the label.
- **STOP.** The file `~/.specter-run/STOP` or the label `specter:stop` is checked before every dispatch and every platform write. A stop wins over everything else and the run exits 3 without escalating. Removing the stop label is not actor-checked yet (listed in the guardrails as a gap).
- **The rules.** The maintainer approves the spec and the autonomy profile. The orchestrator has no way to change either.

## Evidence

- [`docs/guardrails.md`](guardrails.md): every check, where it lives, what proves it, and the known gaps.
- [`docs/evals/`](evals/): the dated eval reports, from the first dry runs to the shadow runs on a sandbox.
- [Factory limits live check, 2026-12-01](evals/2026-12-01-factory-limits.md): the sandbox rulesets, tried against the real platform.
- The R2 run 1 report (`2026-12-01-acme-orchestrator-r2-run1.md`, in `docs/evals/` once its PR merges): the first real bot PRs on five goals, with the per-dispatch cost and the failures it found.

R3, on real repositories, has not started. The kit does not install the orchestrator.
