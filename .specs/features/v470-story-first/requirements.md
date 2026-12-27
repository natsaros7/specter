# v470 Control room: stories first, runs inside them — Requirements

Status: Proposed 2026-12-28 (spec only; no code yet)
Tracker: #908. Size L: the story lane grows stations, times and a wait; the page gets a front page of stories and a story
page; the run page stays as it is, one level down. Closes #899 and #900.

## Why

The maintainer, 2026-12-28, after watching two stories go through the factory: "this dashboard does not help me much. too
much info and with the separate runs not linked. i need maybe  a view of the story and then maybe digger deeper for the
details."

One story is many journals: one per organizer pass and one per task run. url-shortener story 44, two tasks, left 7. The page
leads with one run (v380) and lists runs and stories beside it, so a reader joins them by hand. Around the spec stage, when no
task has run yet, it also says the wrong thing (#899): nothing waits, 0.00 USD today, no runs.

The maintainer saw a clickable mockup with the measured times and costs of stories 40 and 44 and approved it on 2026-12-28.
The condition: "it needs to keep the same look and feel and visual direction we already had though".

## User story

As the maintainer, I want the control room to open on my stories (what waits on me, what is being worked on, what finished)
and to open one story with its tasks inside it, so that I know in a few seconds whether I am needed, and dig into a run only
when I choose to.

## Requirements

Terms: a **story** is a lane of `board_story.build_stories` (one repo and issue). Its five **stations** are Spec, Your OK,
Build, Final checks and Your merge. A **dry** pass is one whose `organize_stage` says `dry_run: true`.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V470-01] | **Five stations per story.** `board_story` SHALL give each story its five stations, in order, each with a state from the shared table (`done`, `now`, `review`, `todo`, `bad`, `stopped`, `dest`), who works it, its time and its cost. Organizer stages map to stations as design.md "Stations" says, `spec-revise` and `stopped` included. `now` SHALL need a live process of that story; a station the story is at with no process reads `todo` with the note `between runs`. Dry passes SHALL set no state and no time. A time the journals do not hold SHALL be left out, never guessed; a cost is the sum of `usage` events. | test: each stage value gives the stations design.md lists; a story at `tasks` with a dead process has no `now`; a dry pass after a real one changes nothing; story 44's shape (5 passes, one dry, and 2 task runs) gives 0.35 on Spec and 0.50 on Build; a lane with no spec times shows none |
| [REQ-V470-02] | **The front page is the stories.** `/` SHALL open on the stories in three sections, in this order: **Waiting on you**, **Working now**, **Finished today**. A story SHALL be in exactly one. It waits when it is held, at `spec-review`, `decision` or `review`, or when one of its task runs is an escalation that `summarize` still lists. Each story shows its title and issue number, one state line, its cost against the cap and its five stations with the ghost on a `now` station only. What waits says what to do and links its PR when a journal names one. | test: one fixture per section and per reason to wait; an escalated task puts its story under Waiting on you once, not twice; an empty section says so in one line; a title from `up_next`, else the feature's name, escaped and flagged as Up next does |
| [REQ-V470-03] | **One story, opened.** `/?story=<issue>&repo=<owner/name>` SHALL open one story: its title, cost, state line and stations, one station open below them (the one clicked, else the one the story is at, else Build). Build lists the story's tasks, each with its title, result, time and cost, and its steps as bars on its own clock, a red check and its fix round included. An issue that is not 1 to 9 digits or a repo that does not match `board_prs.REPO` SHALL get 400, a story no journal names 404, and neither SHALL ever become part of a path. | test: the page of each fixture story; the open station survives the 2 s swap; a red gate then a fix gives two Build bars, a `bad` and a `done` Gates bar and the words `1 fix round`; `story=../x`, `repo=a/../b` 400; an unknown issue 404 |
| [REQ-V470-04] | **The run page stays, one level down.** A run SHALL keep its page: `/?run=<id>` shows today's floor, trace, replay and tool calls unchanged, opened from its task, with a link back to its story. A task run that belongs to no story SHALL be listed on `/` under a fold **Runs without a story**, open while one of them is live. | test: v380's floor and trace cases pass unchanged; the run page links its story, and a run with no lane links `/`; a standalone live run opens the fold |
| [REQ-V470-05] | **The counts include story work.** Every number and wait on the page SHALL count story work (#899): the top bar's and the section's waiting count are the same number and include every story that waits; today's cost adds the organizer's `usage` events of today to the task runs'; `No runs yet` shows only when there is neither a story nor a run; a journal of a `cache` command SHALL never show as a run or an agent at work. | test: a story at `spec-review` with no PR list gives `Waiting on you · 1` in both places; 0.35 spent by the planner today and no task run gives `$0.35 today`; a journal holding only `run_setup` and `cache` events, its process alive, gives no run and no `Inspector is working` |
| [REQ-V470-06] | **A refresh knows the story's PRs.** `board --refresh-prs` SHALL also keep the state of each shown story's spec PR and story PR (open, draft, merged, closed, and when merged), in the same `gh` budget plus at most one read-only call per repository, so a story whose PR was merged since the last pass leaves Waiting on you. A render SHALL still make no platform call. An entry older than the story's newest stage event SHALL not override that event. | test: a merged story PR gives `dest` on Your merge and its merge time; a merged spec PR gives `done` on Your OK while no pass has run since; a draft story PR still waits; a refresh older than the last stage changes nothing; the fake `gh` logs one or two calls per repository |
| [REQ-V470-07] | **The same look, at both widths.** The page SHALL keep the specter look: the stars, the ghost, the hand font for station names, the palette and the pen lines come from `specter_style` and `board_style`, dark and light, and no new colour, mark or state word is added outside the one table. Nothing SHALL overflow or overlap at 1280 and 390 px (#900): on a phone the five stations keep one row with their names, and the times and notes of a task move under its row. Stop the line, the theme button, Docker and `as of` stay in the top bar. | `tests/look_check.py` audits the new page and lays it out at 1280 and 390, light and dark, with a long state line; `tests/control_room_proof.py` walks `/`, a story, a task and back, by hand |
| [REQ-V470-08] | **Nothing gets lost.** What the page showed before SHALL stay reachable from `/`: Up next, the PRs that wait and belong to no story, Line health, the Project board and How to read this page, folded under the stories. The static `board.html`, whose links have no server, SHALL show the stories and, under them, the followed run as today. With 50 runs and 20 stories a served page SHALL stay under 300 KB. | test: each fold is present with its content; a waiting PR of a story is not listed a second time; `board.html` holds the stories and one floor and links nothing to `?`; the size on a 50-run, 20-story state |

## Out of scope

- Approving a spec or merging a story from the page. It stays read-only but for STOP; an approval is a merge on GitHub.
- Work done outside the factory, such as a final review in a separate session: no journal holds it, so the page shows only
  that the story waits at Your merge.
- More than one repository side by side beyond naming the repo on each story; the house rules view (#844); alerts.
- A dollar figure for a running agent (v380's decision stands).
- #817's other notes, except the story spend it shares with [REQ-V470-05].
