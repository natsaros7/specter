# How the factory works

The orchestrator in [`orchestrator/`](../orchestrator/README.md) takes one task from a spec and ends at a pushed branch with a pull request, or at an escalation. It is a script, not an agent. It starts agents as separate headless runs and decides itself what happens next. The line is in [`orchestrator/task.py`](../orchestrator/task.py): `run_task` calls the stations in order and `TaskRun` carries what one station hands the next.

![The factory line: setup, pass list, build, gates, review, assemble and publish, with the fix-round loop, the escalation exit, the human merge, the recorder and the harness](img/factory-line.svg)

Who is who, and the same task as the Planner, Builder, Inspector and Gates & tools see it:

![Who is who in the factory: one human, deterministic scripts, three LLM agents and three bot identities that are not agents](overview/factory-cast.svg)

![One task through the factory, by role](overview/factory-flow.svg)

## The stations

The times come from one real task, E2 task 1 in the R2 run 1 report: 299 s of wall time in the report, 280 s of it from reconcile to the PR opened (journal), three agent dispatches on a small Java change. The five timed stations add up to 257 s; the other 23 s is setup, assemble, commits and the tier, which have no timing of their own. A bigger task takes longer. A fix round costs about one more build and gate run, plus a review when the gates are green.

| Station | What it does | Model | Hands on | Time |
|---|---|---|---|---|
| Setup (precheck, reconcile, prepare) | Checks the task exists and is ready. Reconciles it against the journal and the platform, so a rerun picks up a pushed branch or PR instead of redoing it. `plan` lists the ready tasks and what each touches. Prepares the worktrees, the base and the task copy. | none | a claimed task and clean worktrees | mostly in the 23 s; precheck and the token mint run before it |
| Pass list | Reads the spec and writes `done-<n>.md`, the list of what done means for this task. It is committed before any code and the builder may not edit it. | Opus | the pass list | 21 s |
| Build | Writes the failing test, then the code, in the box container. A fix round runs here again with the failure or the review blockers as input. | Sonnet; the second and last fix round is the planner, on Opus | a head commit | 134 s |
| Gates | Runs the project's gates from a trusted copy of the base in a second container with no network. | none (scripts) | gate output, green or red | 38 s |
| Review | A fresh-context reviewer reads the diff against the spec and the pass list and lists blockers and advisories. | Opus | a verdict | 55 s |
| Assemble | Builds the PR text from the gate output, the review, the risk tier and the readiness verdict, and screens it for text aimed at agents. | none | `pr.md` | in the 23 s |
| Publish | Pushes the `orch/<feature>/task-<n>` branch and opens the PR on the platform. | none | a PR | 9 s |

The Model column is the E2 run's, where the timings come from. Since v150 the shipped configs run the Builder on Haiku (light). The approved model (#343) puts the Inspector on standard, deep on the trust layer (today the code still runs the Inspector on Opus for every task, #370).

Gates run after every build; review runs only when they are green. A red gate or a review blocker spends one fix round, and the same counter covers both. After two fix rounds the task escalates instead of trying again (`Halt` in `task.py`). In the approved model it goes to the Build manager, then the Board; today the code still stops every halt for a maintainer (#369).

Every station writes to the recorder: the journal (one JSON line per event, the source of every number in the evals), the board, and the plan comment, which holds the task's status on the platform. That is what lets a later session see where a task stands.

## The harness

The harness is what the stations run inside. [`docs/guardrails.md`](guardrails.md) lists each check with the code that does it and the test that proves it.

| Part | What it does |
|---|---|
| Box container | Each agent runs in a throwaway container: non-root, no capabilities, no docker socket, no host shell, limited memory, CPU and processes. It mounts the run's folders and its own Maven cache volume, which is shared and writable across runs (#132). Network egress is open (#131). |
| Gate container | Gates run in another container with no network and one writable export. |
| Containment check | After every dispatch and gate run, `workspace.py:verify` checks that the agent changed nothing outside its worktree. |
| Trust check | The risk tier and the rules are read at the base commit, so a change cannot rewrite its own rules. |
| PR-text screening | Text that agents wrote is scanned before it is posted. A flagged line is replaced with a note that it was withheld. |
| Platform adapter | All GitHub writes go through one adapter. The token is minted on the host by `token_cmd` (the example signs with the App key kept in the Keychain), held in memory and never printed. Rulesets limit the bot's branch writes to `orch/*` and forbid merges and tags; it also adds labels. Writes to `refs/replace/` and approving another login's PR are not blocked by the platform, only by the code (see the gaps in the guardrails). |
| Resume reconciler | Before any dispatch it decides what a rerun does with the task, from the journal and the platform. |

## How a human stays in control

- **The merge.** The bot cannot merge into `main` or tag: the sandbox's O9 and O10 rulesets forbid it (live check of 2026-12-01), and another repository needs the same rulesets. A person reads the PR, with its tier and readiness verdict, and merges. In the approved model a script (never an agent) merges task PRs into the story's integration branch at the bar, and the Maintainer merges one final story PR; today the code still opens every task PR against `main` (#368, #335).
- **Escalation release.** When a task escalates, the orchestrator labels the PR `specter:escalated` (a ready PR can be labelled too, when a follow-up fails) and comments on it, or opens a labelled issue when there is no PR yet. Nothing is posted before the task is claimed. The label holds the task, open or closed; closing the issue does not release it. Today a maintainer (a login in `platform.maintainers` that is not the bot; the ladder of #343 is #369) releases it by removing the label; for a PR, also by closing it and deleting its branch. A missing actor escalates again. Nothing in the code removes the label.
- **STOP.** The file `~/.specter-run/STOP` is checked before every dispatch and every platform write. The label `specter:stop` is checked at the start and before every platform write, so mid-task it acts only at the push. A stop wins over everything else and the run exits 3 without escalating. Removing the stop label is not actor-checked yet (listed in the guardrails as a gap).
- **The rules.** The maintainer approves the spec and the autonomy profile. The orchestrator has no way to change either.

## Evidence

- [`docs/guardrails.md`](guardrails.md): every check, where it lives, what proves it, and the known gaps.
- [`docs/evals/`](evals/): the dated eval reports, from the first dry runs to the shadow runs on a sandbox.
- [Factory limits live check, 2026-12-01](evals/2026-12-01-factory-limits.md): the sandbox rulesets, tried against the real platform.
- The R2 run 1 report (`2026-12-01-acme-orchestrator-r2-run1.md`, in `docs/evals/` once its PR merges): the first real bot PRs on five goals, with the per-dispatch cost and the failures it found.

R3, on real repositories, has not started. The kit does not install the orchestrator.
