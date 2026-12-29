# How the factory works

You pick a story and approve its spec. The factory builds each task, checks it and opens a pull request into the story's branch; a script merges it there at the bar. You merge the story PR into `main`.

The orchestrator is a script, not an agent: it starts agents as separate headless runs and decides itself what happens next. `orchestrator/task.py#run_task` calls the stations in order, and `orchestrator/task.py#TaskRun` carries what one station hands the next. Terms are in the [glossary](glossary.md).

![The whole journey of a story: pick, the spec written and approved, each task run and merged at the bar, the story closed and merged to main by you, with the escalation exit](img/story-journey.svg)

## Where you act

You act at four points, and nowhere else unless a run stops.

- **Approve the spec.** Nothing is built from a spec you have not approved. You approve it by merging the spec PR. To send it back, submit a "Request changes" review on that PR: the factory revises the same spec on the same PR (at most two revisions, then the story waits for you). To stop the story, close the PR.
- **Release a stop or decide an escalation.** A halt that reaches the Maintainer waits for you, and a tripwire only you release.
- **Merge the story PR.** A script merges task PRs into the story's integration branch at the bar; only you merge into `main`.
- **STOP.** The file `~/.specter-run/STOP` or the label `specter:stop` halts the run before the next dispatch and the next platform write. A stop wins over everything else and the run exits 3 without escalating.

An agent, or the driver `line.py`, restarts the organizer at each wait point (the pick, the spec merge, a cleared hold). It takes one step per call and keeps no daemon. When the risk tier asks for a person on a change (`required`, `spot` or `none` in `### Risk tier`), the rule is in [`review-loop.md`](../kit/docs/review-loop.md) step 5.

## One task run

A task run ends at a pushed branch with a PR, or at a halt. Every check and where it lives is in [`lifecycle.md`](lifecycle.md); [`task-flow.html`](overview/task-flow.html) draws the story and the task.

![One task run, every check: the stations from start to publish, the checks each makes, the fix-round loops back to Build, and the halt kind and rung each failure goes to](img/task-run.svg)

- **Setup.** Checks the task is ready, reconciles it with the journal and the platform so a rerun picks up where it stopped, and prepares the worktrees. No agent.
- **Pass list.** The Inspector writes what done means for this task from the spec. It is committed before any code and the Builder may not edit it.
- **Build.** The Builder writes the failing test, then the code, in a box container. A fix round runs here again with the failure as input.
- **Gates.** The project's gates run from a trusted copy of the base in a second container with no network (with `gate_docker` on, the gate reaches the network: see [guardrails](guardrails.md#1-agent-box-and-gate-container)). No agent.
- **Review.** The Inspector reads the diff against the spec and the pass list in a fresh context and lists blockers and advisories.
- **Assemble.** Builds the PR text from the gate output, the review, the risk tier and the readiness verdict, and screens it for text aimed at agents.
- **Publish.** Pushes `orch/<feature>/task-<n>` and opens the PR on the platform.

Gates run after every build, and review runs only when they are green. A red gate or a review blocker spends one fix round, and a task gets two: the Builder's retry, then the Planner's for review blockers (gates still red after the retry halt). Every station writes to the journal (one JSON line per event), the board and the plan comment. The models per station are in [`orchestrator/config.example.json`](../orchestrator/config.example.json), the tiers in [`model-routing.md`](../kit/docs/model-routing.md).

## When a run stops

Exit codes of `specter-run`: 0 done, 1 escalated, 2 bad input, 3 stopped. The organizer adds 4: a task PR waits for the bar.

A halt has a kind, a cause and a rung; each kind maps to one rung in `orchestrator/escalation.py#KINDS`. [The rung table](../orchestrator/README.md#routing-by-rung-v180-routepy-story-holds-and-factory-defects-v280) says which seat answers each and what a release does.

- **Fix rounds spent.** A gate still red after the Builder's retry (or after round 2) goes to the Build manager, and a complete review blocker to the Inspection manager, each with both rounds' outputs. No agent retries it until the manager acts. The same failure twice in a row is named `gates-repeat`.
- **A disputed finding.** It goes to the Inspection manager, and the Board settles it if it stays disputed.
- **An unplanned edit to a guarded path.** A tripwire: a hard stop for that task, released only by the Maintainer. A factory defect asks no seat and is filed as its own issue.
- **A gate script or toolchain pin the task names.** One (`scripts/`, `mvnw`, `.sdkmanrc`) that the task names, and no Gates row names, is built in the container runtime: gates and review as usual, then a draft PR that waits for the Maintainer (`maintainer-review`).
- **A manager rung.** Only in a platform run in the container runtime does that manager's seat answer, with one call: release, Board or Maintainer. Anywhere else, or when the seat gives no valid answer, the item is held at its rung for a person.

A task is released once; a second halt after a release goes to the Board. A held item stays held until a maintainer removes the `specter:escalated` label, and nothing in the code removes it.

## The company

The orchestrator is the line; the company is who runs it and who decides what. Ten roles, each with a card the dispatcher hands to the agent as its brief: the [roster and decision rights](../kit/roles/README.md), the [charter](../kit/CHARTER.md) and the [org chart](../kit/docs/org-chart.html) install with the kit.

![The factory's company: ten roles with their tiers and reporting lines, filled and empty seats](img/org-chart.svg)

Building is cheap, inspection costs more, and planning and decisions get the best model. The Builder runs on light, the Inspector on standard (deep on the trust layer), and the Planner, the Organizer, the Board and the three station managers on deep, called only at a decision point. Gates & tools are scripts and decide pass or fail. Today the Maintainer, the Builder, the Inspector and the scripts hold their seats in full. The Planner does the spec station and the deep fix round (the goal brainstorm is by hand). The Organizer carries one picked card to a story PR (`organize.py`). The Operations manager runs story start and story end in code. The Build, Inspection and Operations managers answer routed halts of a task in a specter-run or of a story stage in the organizer (one dispatch, then release, Board or maintainer). The Board meets in code when a seat in a task run calls it with a written question, and its call carries into the next run; retros are by hand; a factory defect reaches no seat and is filed as an issue. A session acts in every other seat by its card and logs each step-in, until the next stories under #343 give those seats code.

![The escalation ladder: station, manager, Board, Maintainer, with the tripwire as a hard stop; beside it, the two merge levels](img/ladder.svg)

A station that hits a problem stops its own item and calls its manager, and the line keeps running. The manager decides or convenes the Board; the Board returns one call, or up to three options for the Maintainer when it is split. Work merges at two levels: a task PR goes into the story's integration branch at the bar (gates green and a clean review at the head, an Evidence block, provenance), merged by a script, never an agent; the story PR goes into `main`, merged by the Maintainer. A change the design plans for the trust layer is built by hand on deep, inspected deep and adversarially, and named first in the story PR's "Where to look".

![How the factory learns: wave retro, story retro, rule to gate, gate inspection, back into the gates](img/learning-loop.svg)

Every wave ends in a short retro and every story in a full one, where the Board's five lenses judge it without seeing each other's notes. A problem that keeps coming back becomes a scripted check ([`rule-to-gate.md`](../kit/playbooks/rule-to-gate.md)), and the gates themselves are inspected so the rulebook stays small ([`gate-inspection.md`](../kit/playbooks/gate-inspection.md)). Tightening a gate is the Board's call; loosening or retiring one lands only in a story PR the Maintainer merges.

## Links

- [`review-loop.md`](../kit/docs/review-loop.md): the stages of a change, hand by hand, in the kit.
- [`lifecycle.md`](lifecycle.md): every step and check, the source of both pictures.
- [`task-flow.html`](overview/task-flow.html): the story and one task, drawn.
- [`guardrails.md`](guardrails.md): every check, the code that does it and the test that proves it, and the known gaps.
- [`run-the-factory.md`](run-the-factory.md): run the factory on your own repository, step by step.
- [`factory-config.md`](factory-config.md): every config key.
- [`evals/`](evals/): the dated eval reports, from the first dry runs to the R3 runs.
