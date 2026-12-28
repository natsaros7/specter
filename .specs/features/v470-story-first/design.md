# v470 Control room: stories first, runs inside them — Design

Three levels, one idea each: the stories, one story, one run. The third exists (v380) and does not change. The data is there
too: `board_story.build_stories` already joins the journals of an issue. What is missing is the stations of a story, who it
waits for, and a page that starts from it.

Settled while building, 2026-12-28:

- A task PR that needs a human makes its story wait, so the PR is counted once, with its story.
- A close pass that ended (`story_end`) reads as Your merge: nothing but the final review is left.
- A story quiet for a day leaves the front page for Older stories, unless it is held or a refresh knows its PR is still open.
- A stopped story ends under Finished today, with the `stopped` mark.
- `floor_test.py` changes in one line: `/` no longer follows the newest run.

Not on the trust layer: nothing here dispatches, merges or decides. `board_live.py` parses two new query values, so its review
looks at that parsing first.

## Approach

| Where | What |
|---|---|
| `orchestrator/board_stations.py` (new) | `stations(story)`, `waits(story)` and `section(story)`, pure, over the lane `build_story` returns ([REQ-V470-01], [REQ-V470-02]) |
| `orchestrator/board_story.py` | the lane gains its title (from `up_next`), its PR urls (`spec_pr_opened`, `story_pr_opened`) and its organizer costs with their times ([REQ-V470-01], [REQ-V470-02], [REQ-V470-05]) |
| `orchestrator/board_model.py` | `collect` drops a `cache` journal, and hands the organizer's costs to `summarize`, which counts today's cost; `board_stations.place` counts the waits once for the whole page ([REQ-V470-05]) |
| `orchestrator/board_prs.py` | `refresh` keeps the state of the story and spec PRs beside the waiting list in `prs.json` ([REQ-V470-06]) |
| `orchestrator/board_home.py` (new) | the front page: three sections of story cards, then the folds ([REQ-V470-02], [REQ-V470-08]) |
| `orchestrator/board_lane.py` (new) | the story page: the stations, the open one, the tasks on their time bars ([REQ-V470-03]) |
| `orchestrator/board_view.py` | the shell: top bar, CSP, the swap script, and which of the three pages it holds; the rail goes ([REQ-V470-04], [REQ-V470-08]) |
| `orchestrator/board_live.py` | `story` and `repo` in the query, checked, then only compared with the lanes ([REQ-V470-03]) |
| `orchestrator/board_style.py` | the story row of stations, sharing `.st`, `.star`, `.gh` and `.bar` with the floor and the trace ([REQ-V470-07]) |

## Stations

From the newest `organize_stage` of a pass that was not dry, or `organize_held` / `organize_skip` with `why: done`.

| Organizer stage | Spec | Your OK | Build | Final checks | Your merge |
|---|---|---|---|---|---|
| `spec`, `spec-revise` | at | todo | todo | todo | todo |
| `spec-review` | done | review | todo | todo | todo |
| `tasks`, `bar-merge` | done | done | at | todo | todo |
| `decision` | done | done | review | todo | todo |
| `close` | done | done | done | at | todo |
| `review` | done | done | done | done | review |
| done | done | done | done | done | dest |
| `stopped` | the station it stopped at reads `stopped`, the later ones `todo` | | | | |

`at` is `now` while a process of the story lives, else `todo` with `between runs`. A hold, or an escalated task still
waiting, turns the station the story is at `bad`.

| Station | Who | Time | Cost |
|---|---|---|---|
| Spec | Planner and its model | the planner's `dispatched` seconds | the organizer's `usage` before the first task |
| Your OK | you | from the first `spec-review` stage to the spec PR's merge when a refresh knows it, else to the first later stage, labelled `waited` | none |
| Build | the number of tasks | from the first task run's start to the last one's end | the task runs' |
| Final checks | project checks | the gate time of the `close` pass, when its journal holds a `tip_gates` | the organizer's `usage` after the last task |
| Your merge | you | the merge time, when a refresh knows it | none |

Organizer `usage` between tasks counts under Build, so the five costs add up to the story's spend.

## The three pages

**`/`** has a card per story in the approved mockup's order: title and issue, cost against the cap; the state chip; the five
stations; `Open the story`, and beside it the PR to read when the story waits. Under the cards come the folds.

**A story** repeats the same five stations, now buttons, and opens one below. Build draws each task with the trace's own bars
on the task's clock: Pass list, Build, Gates, Review, PR. Preflight and Verify show only when one of them failed; they are on
the run page. The last task, or the one with a red check, starts open. `Tool calls and replay` opens the run.

**A run** is v380's page with one line above the floor, back to its story.

A card and a story page draw the stations with one function, so they cannot disagree. The task bars take the timeline
`board_journey.follow` builds, without its tool calls: reading every stream of a story on each render would cost seconds.

## Trade-offs

| Option | Gains | Costs | Why not |
|---|---|---|---|
| **Three levels, the run page kept** | the first page answers one question; v380's work and its tests stay | two more render modules | taken |
| Smallest change: fix #899 and #900, keep the layout | a day less | the runs stay unlinked, which is the complaint | does not meet the goal |
| Put the story's stations above the followed run on one page | no navigation | more on the page that already holds too much | the opposite of the ask |
| A grid of issues by column, like the project board | familiar | says where a card is, not what happened in it; GitHub has one | no time, cost or runs |
| Approval times from the GitHub API at render | exact | a platform call per render, refused since v370 | a refresh keeps them, dated |

**Fit:** the maintainer watches the factory from this page; a second repository doubles the runs but not the reading ·
verdict: prio

**Reversibility:** a two-way door. The journals do not change, `prs.json` gains one key that older code ignores, and
`/?run=<id>` keeps its address.

What other tools do, read 2026-12-27: Temporal groups raw events into units with a summary and keeps the full history for
debugging ([its write-up](https://temporal.io/blog/the-dark-magic-of-workflow-exploration)); Jira lists agent sessions with
those that need input first
([its note](https://community.atlassian.com/forums/Jira-articles/One-place-to-see-what-your-agents-did-what-they-need-and-what-s/ba-p/3258811));
Buildkite cut repeated headers and shows a list beside one selected detail
([changelog](https://buildkite.com/resources/changelog/356-a-simpler-build-page-layout-with-a-new-list-view/)).

## Decisions

### Q1 What does the control room open on?
- a: the stories, those that wait on you first — a glance says whether you are needed
- b: the live story — shows movement, hides that another one waits
- recommended: a
- decided: a 2026-12-28 the maintainer (approved the mockup, #908)

### Q2 What happens to today's floor and trace?
- a: kept as the run's page, opened from its task — nothing is lost, and the first page stays short
- b: replaced by the story page — one page less, and the replay goes
- recommended: a
- decided: a 2026-12-28 the maintainer (approved the mockup, #908)

### Q3 Does the look change?
- a: no, the stars, ghost, hand font and palette stay — the maintainer's condition
- b: a plainer look — the first mockup, sent back
- recommended: a
- decided: a 2026-12-28 the maintainer ("keep the same look and feel and visual direction", #908)

## Tests

- `orchestrator/tests/story_view_test.py` (new, in G6 o8): stations per stage, dry passes, dead processes, one section per
  story, waits and counts, the story page, hostile titles and features, the 300 KB bound.
- `control_room_test.py` for the query values and the counts; `waiting_prs_test.py` for the refresh, against the fake `gh`.
- `floor_test.py` (but for the line above) and `journey_test.py` pass unchanged: the run page is the same.
- The look check lays out both new pages. The browser proof is run by hand, and its pictures go in the PR.

## Rollout / rollback

No flag. The served page changes when `serve` restarts; a revert restores the old page over the same journals.

## Spec and doc impact

- `orchestrator/README.md`, Control room; `docs/run-the-factory.md` where it opens the page; `docs/glossary.md`, control room;
  the gallery's board page (`docs/design/gallery/build.py`); `CHANGELOG.md`.
- The requirements of v370 (its 07) and v380 (its 05 and 07) that describe a page led by a run each get a dated note naming
  v470 when the page lands.
