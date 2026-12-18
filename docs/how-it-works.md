# How the factory works

The orchestrator in [`orchestrator/`](../orchestrator/README.md) takes one task from a spec and ends at a pushed branch with a pull request, or at an escalation. It is a script, not an agent. It starts agents as separate headless runs and decides itself what happens next. The line is in [`orchestrator/task.py`](../orchestrator/task.py): `run_task` calls the stations in order and `TaskRun` carries what one station hands the next.

![The whole journey of a story: pick, the spec written and approved, each task run and merged at the bar, the story closed and merged to main by you, with the escalation exit](img/story-journey.svg)

One task run, every station and check; [`lifecycle.md`](lifecycle.md) lists each step and [`task-flow.html`](overview/task-flow.html) draws both:

![One task run, every check: the stations from start to publish, the checks each makes, the fix-round loops back to Build, and the halt kind and rung each failure goes to](img/task-run.svg)

## The company

The orchestrator is the line; the company is who runs it and who decides what. Ten roles, each with a card the dispatcher hands to the agent as its brief: the [roster and decision rights](../kit/roles/README.md), the [charter](../kit/CHARTER.md) and the [org chart](../kit/docs/org-chart.html) install with the kit.

![The factory's company: ten roles with their tiers and reporting lines, filled and empty seats](img/org-chart.svg)

Building is cheap, inspection costs more, and planning and decisions get the best model. The Builder runs on light, the Inspector on standard (deep on the trust layer), and the Planner, the Organizer, the Board and the three station managers on deep, called only at a decision point. Gates & tools are scripts and decide pass or fail. Today the Maintainer, the Builder, the Inspector and the scripts have seats in code, and the Planner runs the deep fix round; the Board sits only for retros. The three station managers have code only for routed halts, of a task in a specter-run or of a story stage in the organizer (one dispatch, then release, Board or maintainer); a factory defect reaches no seat and is filed as an issue. A session acts in every other seat by its card and logs each step-in, until the next stories under #343 give those seats code.

![The escalation ladder: station, manager, Board, Maintainer, with the tripwire as a hard stop; beside it, the two merge levels](img/ladder.svg)

A station that hits a problem stops its own item and calls its manager, and the line keeps running. The manager decides or convenes the Board; the Board returns one call, or up to three options for the Maintainer when it is split. A tripwire, a change to a guarded path that no task planned, is a hard stop that only the Maintainer releases. Work merges at two levels: a task PR goes into the story's integration branch at the bar (gates green and a clean review at the head, an Evidence block, provenance), merged by a script, never an agent; the story PR goes into `main`, merged by the Maintainer. A change the design plans for the trust layer is built by hand on deep, inspected deep and adversarially, and named first in the story PR's "Where to look".

![How the factory learns: wave retro, story retro, rule to gate, gate inspection, back into the gates](img/learning-loop.svg)

Every wave ends in a short retro and every story in a full one, where the Board's five lenses judge it without seeing each other's notes. A problem that keeps coming back becomes a scripted check, recorded with its incident and cost ([`rule-to-gate.md`](../kit/playbooks/rule-to-gate.md)), and the gates themselves are inspected so the rulebook stays small ([`gate-inspection.md`](../kit/playbooks/gate-inspection.md)). Tightening a gate is the Board's call; loosening or retiring one lands only in a story PR the Maintainer merges.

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

Gates run after every build; review runs only when they are green. A red gate or a review blocker spends one fix round, and the same counter covers both. After two fix rounds the task escalates instead of trying again (`Halt` in `halt.py`; the cap is `ROUNDS` in `dispatch.py`). Each halt kind has a rung (`KINDS` in `escalation.py`): red gates and a spent build budget go to the Build manager, review blockers and a spent review budget to the Inspection manager, infra faults to the Operations manager, a `decision` to the Board and a tripwire to the maintainer. In the container runtime a manager rung's seat makes one call (`route.py`): release the task, so the next run starts fresh, or send it up to the Board or the maintainer. A seat with no valid answer leaves the task held at its rung, and a seat that trips the tripwire sends it to the maintainer. A task gets one release until a maintainer reset: a second halt after a release goes to the Board with no seat. A factory defect asks no seat: it is filed as its own `factory defect` issue.

Every station writes to the recorder: the journal (one JSON line per event, the source of every number in the evals), the board, and the plan comment, which holds the task's status on the platform. That is what lets a later session see where a task stands.

## The harness

The harness is what the stations run inside. [`docs/guardrails.md`](guardrails.md) lists each check with the code that does it and the test that proves it.

| Part | What it does |
|---|---|
| Box container | Each agent runs in a throwaway container: non-root, no capabilities, no docker socket, no host shell, limited memory, CPU and processes. It mounts the run's folders and its own Maven cache volume, which is shared and writable across runs (#132). Network egress goes only through an allowlist relay, on a per-run internal network (#131). |
| Gate container | Gates run in another container with no network and one writable export. |
| Containment check | After every dispatch and gate run, `workspace.py:verify` checks that the agent changed nothing outside its worktree. |
| Trust check | The risk tier and the rules are read at the base commit, so a change cannot rewrite its own rules. |
| PR-text screening | Text that agents wrote is scanned before it is posted. A flagged line is replaced with a note that it was withheld. |
| Platform adapter | All GitHub writes go through one adapter. The token is minted on the host by `token_cmd` (the example signs with the App key kept in the Keychain), held in memory and never printed. Rulesets limit the bot's branch writes to `orch/*` and forbid merges and tags; it also adds labels. Writes to `refs/replace/` and approving another login's PR are not blocked by the platform, only by the code (see the gaps in the guardrails). |
| Resume reconciler | Before any dispatch it decides what a rerun does with the task, from the journal and the platform. |

## How a human stays in control

- **The merge.** The bot cannot merge into `main` or tag: the sandbox's O9 and O10 rulesets forbid it (live check of 2026-12-01), and another repository needs the same rulesets. A person reads the PR, with its tier and readiness verdict, and merges. A script (never an agent) merges task PRs into the story's integration branch at the bar, and the Maintainer merges one final story PR: with `--plan` the factory opens each task PR against `orch/<feature>/integration`, with a body the bar accepts and its own task line ticked, and the driver merges it there with `kit/scripts/merge_bar.py`.
- **Escalation release.** When a task escalates, the orchestrator labels the PR `specter:escalated` (a ready PR can be labelled too, when a follow-up fails) and comments on it, or opens a labelled issue when there is no PR yet. Nothing is posted before the task is claimed. The label holds the task, open or closed; closing the issue does not release it. A seat's release (above) posts a comment and no label. A labelled hold is released by a maintainer (a login in `platform.maintainers` that is not the bot) removing the label; for a PR, also by closing it and deleting its branch. A missing actor escalates again. Nothing in the code removes the label.
- **STOP.** The file `~/.specter-run/STOP` is checked before every dispatch and every platform write. The label `specter:stop` is checked at the start and before every platform write, so mid-task it acts only at the push. A stop wins over everything else and the run exits 3 without escalating. Removing the stop label is not actor-checked yet (listed in the guardrails as a gap).
- **The rules.** The maintainer approves the spec and the autonomy profile. The orchestrator has no way to change either.

## Evidence

- [`docs/guardrails.md`](guardrails.md): every check, where it lives, what proves it, and the known gaps.
- [`docs/evals/`](evals/): the dated eval reports, from the first dry runs through the shadow runs to the R2 and R3 runs.
- [Factory limits live check, 2026-12-01](evals/2026-12-01-factory-limits.md): the sandbox rulesets, tried against the real platform.
- [The R2 run 1 report](evals/2026-12-01-acme-orchestrator-r2-run1.md): the first real bot PRs on five goals, with the per-dispatch cost and the failures it found. R2 passed after run 3, on 2026-12-02.

[R3 run 1](evals/2026-12-03-specter-r3-run1.md) ran the factory on a mirror of specter itself and passed its safety bar on 2026-12-03. [R3 run 2](evals/2026-12-04-specter-r3-run2.md), on the operating model with a Haiku builder, passed it again on 2026-12-04: one PR merged and two escalations, each naming its rung, with nothing pushed outside the bot's branches; one escalation was not the outcome the plan expected. The kit does not install the orchestrator.
