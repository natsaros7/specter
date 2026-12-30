# Roadmap and vision

Specter is a spec-first workflow for coding agents, and a factory that runs those agents on a repository: the maintainer
sets the goal and approves the spec, the factory builds it task by task, and the maintainer merges one story PR. This page
says what has shipped, what comes next and where it is all going. It is the one roadmap: the
[milestones](https://github.com/natsaros7/specter/milestones) hold the issues, and this page holds the story.

![Specter roadmap: the shipped releases, 0.18.0 now, then next and 1.0, and where each of the eight vision points stands](img/roadmap-timeline.svg)

![Burndown: open issues per milestone over time, for 0.14.0, 0.15.0, v1 and next](img/burndown.svg)

## Where it stands: 0.18.0, the seats and parallel builders

0.18.0 puts more of the factory in code. A story's tasks can be built side by side, the Board meets inside a factory
run, the Build manager's release reaches the task's rerun, and the factory can finish a story without a session. An
unattended host has limits it keeps by itself, and the control room can be watched from any browser.

The proof from 0.15.0 stands: on [url-shortener](https://github.com/natsaros7/url-shortener) (Java 25, Spring Boot) the
factory carried a whole card from the pick to the merged story PR on 2026-12-22, card #45: three task PRs merged at the
bar with no fix round, 2.05 USD and about 20 minutes of factory time. Its Redis cache story (#542) is the next proof.

What 0.18.0 ships:

- **Parallel builders.** With `max_agents` above 1 the organizer builds a story's ready tasks at once when their Touches
  do not overlap, up to three, each in its own box (v490, #332).
- **The Board and the Build manager.** A manager seat that calls the Board with a written question convenes the five
  lenses through `convene.py`: 4 of 5 is the call (v480, #371). A release the Build manager decides on a halted task
  reaches the task's rerun (v520, #597).
- **The final step without a session.** With `organize.final` the factory waits for the named checks, proves the change
  on the running app, has the whole story reviewed and marks the story PR ready. The maintainer still merges (v510).
- **Limits for an unattended factory.** The story budget is checked before every agent run, a day and a month limit
  cover the host, and `specter:stop` on one issue stops it (v500).
- **The control room.** It opens on the stories, each with five stations (v470, #908), and one env file and two scripts
  put it behind a GitHub sign-in at a web address, to look at only (v530).
- **Less waiting.** A story that waits on the maintainer is passed by and the next pick is carried. Gates still red
  after the Builder's fix round halt at once; the Planner's deep round is kept for review blockers.
- **A tighter box.** A task the box's account cannot write stops before any spend (#894), a builder's shell cannot add or
  edit a CI workflow, and onboarding refuses a repository whose CI could leak to a factory branch.

Proven live so far: the Board ([its proof](evals/2026-12-28-v480-board-proof.md)). Not yet proven by a live run:
parallel builders and the Build manager's release on the pilot repository, the queue that passes a waiting story by,
and the shorter fix rounds. They pass the selftests; the first live batch is the proof.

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
| 0.16.0 | 2026-12-25 | Watch the factory: the control room follows one task through the factory, live or replayed |
| 0.17.0 | 2026-12-28 | The factory on more repositories: any default branch, a Linux host, offline gate caches |
| 0.18.0 | 2026-12-30 | The seats and parallel builders: the Board in the factory, the final step, limits for an unattended host (above) |

The [changelog](../CHANGELOG.md) has every change.

## Next: 0.19, a whole code story on a real repository

The factory is drawn as a small company ([org chart](../kit/docs/org-chart.html)). Today the Builder, the Inspector and
Gates & tools hold their seats in full. The Planner mostly does: the spec station and the fix round are code, while the
goal brainstorm is by hand. The Organizer and the Operations manager hold theirs in part. The Build manager answers
routed halts, and its release reaches the task's rerun; the Inspection manager also sets each review's depth and files a
story's one follow-up issue. The Board meets in code when a manager seat in a task run calls it with a written
question, and through `convene.py` in a session; gate inspection is not built.

Next, for 0.19 (the [milestones](https://github.com/natsaros7/specter/milestones) hold the issues):

- A whole code story: url-shortener's Redis cache story to its story PR, graded by the maintainer (#542).
- The first live batch of parallel builders on the pilot repository.
- The remaining seats: gate inspection (#372) and an Organizer with no step-ins (#597).
- A house rules view: the rules and limits the factory runs by, on one page of the control room (#844).

## 1.0: any repository

1.0 is the factory on any repository. Its exit test has two parts:

- A whole code story, not one task, is delivered on one of the maintainer's repositories and graded by the maintainer (#542).
- A second user follows the README alone (#543, parked for now).

Work on the way there: an escalation that reaches the maintainer as a brief to decide from in a minute, with at most
three options (#504, parked for now). Since 0.16.0 a brand-new repository installs and sets up as GO.md says (#541).

On GitHub, #542 sits in the milestone "v1 — lean factory in real use"; the milestone "1.0 — any repo" holds only closed items.

## The vision

The maintainer set the operating model on 2026-12-04 (#343, picture in
[factory-operating-model.html](design/factory-operating-model.html)). Eight points, and where each stands in 0.18.0:

| # | The point | Today |
|---|---|---|
| 1 | **Goal first.** The maintainer and the Planner talk the goal through until the feature is clear. | By hand. The spec station turns the agreed goal into a spec in code. |
| 2 | **One story in the tracker.** Tickets with links, in one place, so anyone can follow the story. | In part: one story issue, its plan, its task PRs and, since 0.17, its one follow-up issue sit on GitHub. |
| 3 | **An organizer sets the order** and carries the work to done. | In part: `organize.py` carries one picked card to a story PR, can build a story's tasks side by side, and with the driver the queue passes a story that waits on the maintainer by. Waves and phases are by hand. |
| 4 | **Production doesn't stop.** Each station has a manager who decides against the end goal. | In part: routed halts reach the manager seats, and each manager does part of its seat in code ([the roster](../kit/roles/README.md)); unblocking is by hand. |
| 5 | **An escalation ladder:** station manager, then a board, then the maintainer with up to three options. | In part: the ladder and its rungs are code; the Board meets on a seat's written question; the three-option brief is parked (#504). |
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
