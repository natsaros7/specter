# Glossary

The factory's terms, and the kit's few, in one line each. Look them up as you read; the whole picture is in
[`how-it-works.md`](how-it-works.md).

| Term | Meaning | Owner doc |
|---|---|---|
| a vNNN id | The internal id of a feature spec (`.specs/features/v290-*`). It is not a release number | [CHANGELOG](../CHANGELOG.md) |
| bar, the | The rule a task PR must meet before it merges into the story's integration branch: gates green at the head, a clean review at the head, an Evidence block and provenance | [roles README](../kit/roles/README.md) |
| Board (the role) | The role a manager or the Organizer convenes with a written question on a trade-off. It returns one call, or up to 3 options when it is split, and a split goes to the Maintainer | [roles README](../kit/roles/README.md) |
| Board, control room, project board | Three different things. The Board is a role that answers a written question on a trade-off. The control room is the local page `specter_run.py serve` shows. The project board is the GitHub Project the factory's issues sit on, with a column per status | [roles README](../kit/roles/README.md) |
| Builder | The role that builds one task: the failing test first, then the code, then the gate run. It runs on the light tier, or deep for a trust-layer task | [roles README](../kit/roles/README.md) |
| card | The issue a Maintainer labels `specter:pick` to start a story; the Organizer carries it from spec PR to story PR | [organize playbook](../kit/playbooks/organize.md) |
| cause | Why a halt happened: factory defect, environment, spec, correct stop or impossible task. It tells the reader whether to fix the work or the factory | [orchestrator README](../orchestrator/README.md) |
| control room | The local page `orchestrator/specter_run.py serve` shows at `http://127.0.0.1:8765/`. It opens on the stories, what waits on you first; a story opens on its tasks, and a task on its run: a floor of stations and a timeline of its agents' calls, live or replayed. It has a STOP button. With [a web address](run-the-factory.md#watch-from-any-browser) it opens from any browser after a sign-in, to look at only | [orchestrator README](../orchestrator/README.md#control-room-serve) |
| decision A | The rule for a trust-layer change: planned in the design, built by hand on deep (never by the factory), inspected deep and adversarially, recorded by the Board, merged at the bar and named first in the story PR. An unplanned one is a tripwire to the Maintainer | [escalate playbook](../kit/playbooks/escalate.md) |
| design ids (D7, O9, Q3) | Labels from design records: D7 is the R3 stop rule, O9 and O10 are the sandbox rulesets on `main` and tags, Q3 is the third open question of one feature design | [R3 run 1 report](evals/2026-12-03-specter-r3-run1.md) |
| Drift Register | The dated list in the specs of every place where the spec and the code disagree. Setup and "Refresh the specs" add to it | [spec-driven](../kit/docs/spec-driven.md) |
| driver, the | The script (`tests/live/factory/line.py`) that starts `organize.py` at each wait point and runs `merge_bar.py` on exit 4 | [orchestrator README](../orchestrator/README.md) |
| epic | The issue that holds a goal and its waves; a story is one slice of it | [new-feature playbook](../kit/playbooks/new-feature.md) |
| escalation | A halt that is posted and handed up the ladder instead of retried | [escalate playbook](../kit/playbooks/escalate.md) |
| Evidence (block, branch, per tier) | Three things: the PR section that proves the change, the `evidence` branch that holds its screenshots, and `tiers.py --evidence`, which reports per tier how much merged history earned | [final-pr playbook](../kit/playbooks/final-pr.md) |
| factory, the | The optional orchestrator, the ten roles and the rules that run a story from a picked card to a story PR | [how it works](how-it-works.md) |
| fix round | One attempt to fix a red gate or a complete review blocker. A task gets two; round 1 is the Builder's retry, round 2 the Planner's, for review blockers only | [review loop](../kit/docs/review-loop.md) |
| G1 Yoda to G6 MAGI | Specter's own gates: G1 Yoda (shell syntax), G2 Sherlock (example specs), G3 Culling Game (selftest), G4 Black Mirror (own specs and docs), G5 Capsule Corp (example build), G6 MAGI (orchestrator selftest) | [AGENTS.md](../AGENTS.md) |
| guarded path | A path whose change needs more care: the profile, the kit, agent files and the factory's own code. An unplanned edit is a tripwire. In the container runtime a task that names a gate script or toolchain pin (`scripts/`, `mvnw`, `.sdkmanrc`) changes it, unless a Gates row names that script, and its PR waits for the maintainer | [reference](reference.md) |
| `guarded-task` | A halt kind: a task whose Touches name the factory's own code. The factory never delivers its own trust layer; a person does | [roles README](../kit/roles/README.md) |
| halt | A task or story stopped by the orchestrator, with a kind, a cause and a rung | [lifecycle](lifecycle.md) |
| held | A halted item waiting at its rung for that rung's answer. The label `specter:escalated` marks it | [orchestrator README](../orchestrator/README.md) |
| Inspector | The role that reviews a diff in a fresh context. "Reviewer" is the older word for it | [roles README](../kit/roles/README.md) |
| integration branch | The branch `orch/<story>/integration` that task PRs merge into at the bar; the story PR takes it to `main` | [new-feature playbook](../kit/playbooks/new-feature.md) |
| Maintainer | The person who approves the spec, releases a tripwire and merges the story PR into `main` | [roles README](../kit/roles/README.md) |
| merge bar | The script `merge_bar.py` that applies the bar and merges a task PR. A script merges, never an agent | [roles README](../kit/roles/README.md) |
| orchestrator, the | The script in `orchestrator/` that runs one task through its stations. It is not an agent | [orchestrator README](../orchestrator/README.md) |
| Organizer | The role that carries a picked card to a story PR: it orders the work, runs the waves and their retros. `organize.py` does it one step per call | [roles README](../kit/roles/README.md) |
| pass list | The list of what done means for one task, written from the spec before any code and committed as `done-<n>.md`; the Builder may not edit it | [how it works](how-it-works.md) |
| plan issue | The issue passed with `--plan` that carries the run's status rows and comments | [orchestrator README](../orchestrator/README.md) |
| Planner | The role that writes the spec and the design, and takes the second fix round of a task. It runs on the deep tier | [roles README](../kit/roles/README.md) |
| project board | The GitHub Project where the factory's issues sit, one column per status. `track.py` moves an issue's label and column together | [reference](reference.md) |
| R0 to R3 | The eval stages: R0 dry run, R1 sandbox shadow runs, R2 real PRs on a sandbox repository, R3 real repositories | [README](../README.md) |
| round | See fix round. A review also has rounds, written `rounds: <n>` in its Review block | [review loop](../kit/docs/review-loop.md) |
| rung | One step of the escalation ladder: station manager (Build, Inspection, Operations), Board, Maintainer. A halt kind names its rung | [roles README](../kit/roles/README.md) |
| seat | A role slot an agent or a session fills. A seat is "in code" when the orchestrator dispatches an agent for it | [roles README](../kit/roles/README.md) |
| specter-run | The command that runs one task (`orchestrator/specter_run.py`); exit 0 done, 1 escalated, 2 bad input, 3 stopped | [orchestrator README](../orchestrator/README.md) |
| station | One stage of a task run: setup, pass list, build, gates, review, assemble, publish. A "station manager" is a role that answers halts of a station | [lifecycle](lifecycle.md) |
| story | One picked card: one feature, one integration branch, one story PR | [organize playbook](../kit/playbooks/organize.md) |
| tier (risk, model) | Two axes with one word. The risk tier (`### Risk tier`) says how much human review a change needs. The model tier (light, standard, deep) says which model does the work | [model routing](../kit/docs/model-routing.md) |
| tripwire | A hard stop only the Maintainer releases. Three unrelated things use the name: a guarded path changed with no task planning it, a pushed diff that carries a secret shape, and `scan_text.py` flagging agent-directed text | [guardrails](guardrails.md) |
| trust layer | The scripts that judge a change (`tiers.py`, `ready.py`, `provenance.py`, `sort_diff.py`) and the guarded paths they protect | [guardrails](guardrails.md) |

