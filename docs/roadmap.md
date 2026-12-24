# Roadmap and vision

Specter is a spec-first workflow for coding agents, and a factory that runs those agents on a repository: the maintainer
sets the goal and approves the spec, the factory builds it task by task, and the maintainer merges one story PR. This page
says what has shipped, what comes next and where it is all going. It is the one roadmap: the
[milestones](https://github.com/natsaros7/specter/milestones) hold the issues, and this page holds the story.

![Specter roadmap: the shipped releases, 0.15.0 now, then next and 1.0, and where each of the eight vision points stands](img/roadmap-timeline.svg)

![Burndown: open issues per milestone over time, for 0.14.0, 0.15.0 and v1](img/burndown.svg)

## Where it stands: 0.15.0, the lean factory on a real repository

0.15.0 is the first release in which the factory works on a real codebase that is not specter:
[url-shortener](https://github.com/natsaros7/url-shortener) (Java 25, Spring Boot). On 2026-12-22 it carried a whole
card there for the first time, from the pick to the merged story PR: card #45, property tests for two
validators. The spec PR was edited and merged by the maintainer; three task PRs merged at the bar, each with no fix
round; the maintainer merged the story PR. It cost 2.05 USD and about 20 minutes of factory time. The rest of the 88
minutes was the maintainer's spec review and one interrupted run, which held without pushing anything and delivered on
the rerun. A mutation check on the delivered tests caught both shifted bounds. Earlier that day, on story
`v2-redis-cache`, the factory delivered task 7, the Redis adapter, with no fix round for 1.41 USD, after its first runs
stopped, correctly, on files only the maintainer may change. The runs turned up four factory bugs, and specter fixed all
four by 2026-12-22, two of them on the day they were found; the bugs found since are tracked in the v1 milestone.

What 0.15.0 ships:

- **One-command onboarding.** `orchestrator/onboard.py` checks the factory's GitHub App, then creates the labels and the
  four rulesets. Every setup step is written for an agent ([run the factory](run-the-factory.md)). Only three one-time
  steps need the maintainer's own login.
- **Card to story PR, now on a real repository.** The path 0.14.0 built (a picked card, a spec, task PRs merged at the
  bar into an integration branch, one story PR the maintainer merges) now runs on a repository other than specter.
- **Honest escalation.** Every stop names its cause and goes to the seat that owns it. `plan` warns, before any spend,
  about a task that would touch a guarded path.
- **Gates by impact, in a container.** A gate run runs what the change can break, and a green run keeps each gate's
  output, so you can see which tests ran. The project's own JDK comes from `.sdkmanrc`, and Docker is available for
  Testcontainers and compose. Agents work in a throwaway box. Containers get copies, never a mount of a checkout.
- **Seamless upgrades.** `install.sh` upgrades an installed kit in place, with stubs at old paths and a contract the
  factory checks.
- **Review depth by risk.** A standard change gets a Sonnet review, a deep one an Opus review, and a re-review reads only
  the fix.
- **The control room.** `orchestrator/specter_run.py serve --detach` shows the factory live at `http://127.0.0.1:8765/`:
  each story's stage, tasks and spend against its cap, a run whose process is gone as interrupted, the line's health,
  and a button that stops the line. On main since 2026-12-23 it follows one task through the factory, live or replayed,
  on a floor of stations and a timeline of its agents' calls.

The factory never runs on specter itself. Specter is built by hand, and the factory's bugs come back as issues.

## Shipped

Dates are those of each release's note in the CHANGELOG; a release's git tag can be up to three days later.

| Release | Date | What it added |
|---|---|---|
| 0.6.0 | 2026-11-21 | Staged autonomy, slice 1: autonomy set per repository |
| 0.6.5 | 2026-11-22 | The acme-shop example gets real code to work on |
| 0.7.0 | 2026-11-22 | A risk tier and one readiness verdict for every change; reviews follow a contract |
| 0.8.0 | 2026-11-23 | Guardrails and evidence: merged history says which tier has earned more autonomy |
| 0.9.0 | 2026-11-24 | The review loop branches by the human-check value: required, spot or none |
| 0.10.0 | 2026-11-25 | Trust-layer hardening: "no human check" applies only to small changes |
| 0.11.0 | 2026-11-25 | A live test kit for hosted repositories, and more hardening |
| 0.12.0 | 2026-11-25 | Safe incremental upgrades and the platform layer's first slice |
| 0.13.0 | 2026-12-09 | The orchestrator's first slice, the container runtime and the board; the operating model in the kit |
| 0.14.0 | 2026-12-14 | Card to story PR: task PRs into an integration branch, the organizer, one look for every page |
| 0.15.0 | 2026-12-22 | The lean factory on a real repository (above) |

The [changelog](../CHANGELOG.md) has every change.

## Next: more seats, parallel builders, board v2

The factory is drawn as a small company ([org chart](../kit/docs/org-chart.html)). Today the Builder, the Inspector and
Gates & tools hold their seats in full. The Planner mostly does: the spec station and the fix round are code, while the
goal brainstorm is by hand. The Organizer and the Operations manager hold theirs in part. The Build and Inspection
managers answer routed halts only, the Board sits for retros only, and gate inspection is not built.

Next, in the [next milestone](https://github.com/natsaros7/specter/milestones):

- The remaining seats: a Build manager that assigns and unblocks, a Board on demand, gate inspection, and an Organizer
  that needs no step-ins.
- Parallel builders: up to three agents on one story, each in its own box (#332).
- Board v2: the control room brought to the board's v2 design (#216).

## 1.0: any repository

1.0 is the factory on any repository. Its exit test has two parts:

- A whole code story, not one task, is delivered on one of the maintainer's repositories and graded by the maintainer (#542).
- A second user follows the README alone (#543, parked for now).

Work on the way there: a fresh repository that installs and onboards end to end (#541), and an escalation that reaches
the maintainer as a brief to decide from in a minute, with at most three options (#504, parked for now).

On GitHub, #541 and #542 sit in the milestone "v1 — lean factory in real use"; the milestone "1.0 — any repo" holds only closed items.

## The vision

The maintainer set the operating model on 2026-12-04 (#343, picture in
[factory-operating-model.html](design/factory-operating-model.html)). Eight points, and where each stands in 0.15.0:

| # | The point | Today |
|---|---|---|
| 1 | **Goal first.** The maintainer and the Planner talk the goal through until the feature is clear. | By hand. The spec station turns the agreed goal into a spec in code. |
| 2 | **One story in the tracker.** Tickets with links, in one place, so anyone can follow the story. | In part: one story issue, its plan and its task PRs sit on GitHub; follow-ups still land as loose issues. |
| 3 | **An organizer sets the order** and carries the work to done. | In part: `organize.py` carries one picked card to a story PR. Waves and phases are by hand. |
| 4 | **Production doesn't stop.** Each station has a manager who decides against the end goal. | In part: routed halts reach the manager seats; most managers answer only those. |
| 5 | **An escalation ladder:** station manager, then a board, then the maintainer with up to three options. | In part: the ladder and its rungs are code; the Board sits for retros only; the three-option brief is parked (#504). |
| 6 | **A retro after every wave.** | By hand: [the retro ledger](retro/ledger.md). A retro gate is a parked follow-up (#508). |
| 7 | **A recurring issue becomes a rule:** a scripted gate, so it can't happen again. | Yes, by hand: each bug the url-shortener runs found became a fix and a test, all four by 2026-12-22. |
| 8 | **Self-improvement without rule bloat:** gate inspection keeps, loosens, merges or retires gates. | Not built: the gate inspection seat is empty. |

## How this page stays true

Each release updates this page, the [overview deck](overview/deck/specter-overview.html) and the
[roadmap picture](overview/roadmap.svg). The two pictures at the top are generated: the roadmap timeline from this
page's own tables and lists, the burndown from a snapshot of the milestones. `python3 docs/design/docs_diagrams.py snapshot`
refreshes both, and a gate fails when this page changes and its picture does not. Issues live in the milestones; the day-to-day order lives in the pinned plan
issue (#76).

Next: [the overview](overview/README.md): the pictures, the deck, and a run order for a demo.
