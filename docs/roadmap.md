# Roadmap and vision

Specter is a spec-first workflow for coding agents, and a factory that runs those agents on a repository: the maintainer
sets the goal and approves the spec, the factory builds it task by task, and the maintainer merges one story PR. This page
says what has shipped, what comes next and where it is all going. It is the one roadmap: the
[milestones](https://github.com/natsaros7/specter/milestones) hold the issues, and this page holds the story.

![Specter roadmap: the shipped releases, 0.16.0 now, then next and 1.0, and where each of the eight vision points stands](img/roadmap-timeline.svg)

![Burndown: open issues per milestone over time, for 0.14.0, 0.15.0 and v1](img/burndown.svg)

## Where it stands: 0.16.0, watch the factory

0.16.0 makes the factory something you can watch. The control room follows one task through it: a floor of twelve
stations from the story's pick to its close, who ran each (agent and model), how long it took and what it cost, and under
it a trace that puts every tool call of the task's agents on the run's real time. It works on a live run and on any past
one that still has its journal, so a demo can replay a task the factory ran before.

The proof from 0.15.0 stands: on [url-shortener](https://github.com/natsaros7/url-shortener) (Java 25, Spring Boot) the
factory carried a whole card from the pick to the merged story PR on 2026-12-22, card #45: three task PRs merged at the
bar with no fix round, 2.05 USD and about 20 minutes of factory time. The bugs its runs found are fixed, or tracked in
the v1 milestone.

What 0.16.0 ships:

- **Follow one task.** `orchestrator/specter_run.py serve --detach` serves the control room at `http://127.0.0.1:8765/`.
  The floor shows where the task is, the trace replays its tool calls with a playhead, and on a live run the playhead
  follows it. `?run=<id>` opens any run that has a journal.
- **Up next.** The rail opens with the organizer's own pick order: the story it carries next, and a one-word reason why
  each other pick waits.
- **One theme picker.** Every page specter ships follows the system's light or dark setting, and one click switches it.
- **One docs path.** The README gives one reading order, every stop names the next, and the overview has a run order
  for a demo.
- **Fewer surprises.** A task that must write a CI workflow stops before any spend, a killed run's containers
  are removed at story end, and a brand-new repository installs and sets up as GO.md says.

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
| 0.15.0 | 2026-12-22 | The lean factory on a real repository: url-shortener, a whole card to a merged story PR |
| 0.16.0 | 2026-12-25 | Watch the factory: the control room follows one task (above) |

The [changelog](../CHANGELOG.md) has every change.

## Next: 0.17, a whole code story on a real repository

The factory is drawn as a small company ([org chart](../kit/docs/org-chart.html)). Today the Builder, the Inspector and
Gates & tools hold their seats in full. The Planner mostly does: the spec station and the fix round are code, while the
goal brainstorm is by hand. The Organizer and the Operations manager hold theirs in part. The Build and Inspection
managers answer routed halts only, the Board sits for retros only, and gate inspection is not built.

Next, for 0.17 (the [milestones](https://github.com/natsaros7/specter/milestones) hold the issues):

- A whole code story: url-shortener's Redis cache story to its story PR, graded by the maintainer (#542).
- The remaining seats: a Build manager, a Board on demand, gate inspection, an Organizer with no step-ins (#597).
- Parallel builders: up to three agents on one story, each in its own box (#332).
- Offline gate caches: each project's dependencies cached once, so a gate never waits on the network (#861).

Already on `main` for 0.17: the factory runs on a repository whose default branch is not `main` (#839). The control
room lists the PRs waiting for you from a real refresh (#845). The gates are faster (#656): a docs-only change clears
them in 12 s instead of 101 s, and a code change that touches guarded lines in 112 s instead of 199 s. The bar into the
default branch is one command, so a move of the base costs one gate run instead of a rebase, a gate run and a new review.

## 1.0: any repository

1.0 is the factory on any repository. Its exit test has two parts:

- A whole code story, not one task, is delivered on one of the maintainer's repositories and graded by the maintainer (#542).
- A second user follows the README alone (#543, parked for now).

Work on the way there: an escalation that reaches the maintainer as a brief to decide from in a minute, with at most
three options (#504, parked for now). Since 0.16.0 a brand-new repository installs and sets up as GO.md says (#541).

On GitHub, #542 sits in the milestone "v1 — lean factory in real use"; the milestone "1.0 — any repo" holds only closed items.

## The vision

The maintainer set the operating model on 2026-12-04 (#343, picture in
[factory-operating-model.html](design/factory-operating-model.html)). Eight points, and where each stands in 0.16.0:

| # | The point | Today |
|---|---|---|
| 1 | **Goal first.** The maintainer and the Planner talk the goal through until the feature is clear. | By hand. The spec station turns the agreed goal into a spec in code. |
| 2 | **One story in the tracker.** Tickets with links, in one place, so anyone can follow the story. | In part: one story issue, its plan and its task PRs sit on GitHub; follow-ups still land as loose issues. |
| 3 | **An organizer sets the order** and carries the work to done. | In part: `organize.py` carries one picked card to a story PR, and the control room shows its pick order. Waves and phases are by hand. |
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
