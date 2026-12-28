# v380 Follow a task through the factory — Requirements

Status: In progress 2026-12-23 (the floor and the trace, mocks A and B at #814; Up next is a follow-up)
Tracker: #814. Size L: a timeline of one run over the board's run model, each agent's tool calls with their times,
the run in its story, and a control room rebuilt around following that one task.

## Why

The maintainer, after the control room's at-a-glance pass (#801): "i want to see/follow a task through the factory.
visualization, observation monitoring is important". The control room lists runs and draws a run as seven small marks.
When nothing runs there is nothing to follow, and a finished run cannot be watched again. It also shows no timeline of
where the time went, no live record of what an agent did and when, and no thread from the story to the task's PR.

## User story

As the maintainer, I want to follow one task through the factory, live or replayed, station by station: who worked it,
how long, at what cost, what it produced and what its agent is doing, so that I can see how the factory works and where
it stalls without reading journals.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V380-01] | `board_journey.follow(run, state, lanes)` SHALL return the followed run as a timeline on its own clock: each step's station, round, state (`done`, `bad`, `now`, `todo`), start and end in seconds after the run's start (an agent's from its dispatch, a script's from the previous step's end; none for a `todo` step), who ran it with its model, its exact cost once it ended, its tool calls with their times, its gate rows, commit, JDK and the first lines of its report. It SHALL read the live work dir first, then the copies `record.keep` leaves under `runs/<id>/dispatch`, so a finished run replays after its work dir is gone. A file name SHALL match `[\w.-]{1,80}` before it is opened. The task's title comes from its `tasks.md` line as the prompts quote it. | test: a clean run's steps on its clock; a live run's open step `now`, the rest `todo`; a fix round on Build; tool calls and gate rows from the kept copies, no state path in them; the title from the task line |
| [REQ-V380-02] | `board_journey.spans(path, work, at=None)` SHALL return each tool call of an agent's stream-json output in order: the call's start (its `assistant` event's `timestamp`), its end (the `timestamp` of the `user` event whose `tool_result` names the call's `tool_use_id`; none while it runs or past `at`), the tool's name and its target with `work` cut off. A line that is not JSON or has no timestamp SHALL be skipped, never fatal. No tool result reaches a span. | test: a stream of three calls, the last without a result → three spans, the last open; `at` between the first call's start and end → one open span; no absolute path and no result text in any span; a missing file → no spans |
| [REQ-V380-03] | `board_journey.tokens(path, at=None)` SHALL return a running agent's input, cache-write and cache-read tokens so far from its stream's `assistant` events, counting each message id once. It SHALL NOT return output tokens or a dollar figure, neither of which a live stream gives exactly: an agent's exact cost arrives with its `usage` event when it ends. | test: a message repeated over 3 events counts once; two messages add up; no `output` and no `cost` key |
| [REQ-V380-04] | `board_journey.journey(run, lanes)` SHALL place the run in its story when a lane has the run's feature and repo: spec and spec approval `ok` once the lane is past them; a run with no PR (escalated, stopped, interrupted) `todo` at the bar, whatever the story did since; the task's PR (its `pr_opened` url) at the bar `live` while the lane's step is `bar-merge: #<that PR>`, `ok` once a later run of the feature (one of the lane's tasks) started after this run ended (the organizer dispatches the next task only after the bar merge) or the lane is past its tasks, else `todo`; the story's close `ok` at stage `done`, `live` at `close` or `review`, else `todo`. With no lane the story stations SHALL read "not organizer-driven", never guessed. | test: a lane at stage tasks with a later run of the feature → spec, approval and bar `ok`, close `todo`; an earlier run only → bar `todo`; the lane's step names the PR → bar `live`, another PR → `todo`; no lane or another repo's → "not organizer-driven"; an escalated run and its retry → bar `todo` |
| [REQ-V380-05] | The control room SHALL lead with the floor: the followed task's twelve stations in three zones, the story (Pick, Spec, Approval), this task's run (Preflight, Pass list, Build, Verify, Gates, Review, PR) and into the story (Merge at the bar, Close). The ghost SHALL sit on the open station (`aria-current="step"`). Each station shows who ran it (agent · model), how long and its cost. A red check's loop back to Build SHALL be drawn and labelled with the fix-round count. The top bar is one line: "Control room", the followed task (repo · story · task n: title), Docker and its containers, STOP, "Waiting on you · N" and the Stop form, with `board_live`'s token, Host, Origin and Sec-Fetch checks unchanged. The page holds at 1280 and 390 px wide, light and dark (`tests/look_check.py`). | test: twelve stations in three zones, one ghost; "Inspector · opus" and its duration and cost; a fix round labels the loop "1 fix round"; an escalated outcome escapes its reason and says what to do; look check green |
| [REQ-V380-06] | Under the floor the trace SHALL draw one row per run station on the run's real time axis, a tick per tool call, and a playhead with play, step back and step forward. The station under the playhead opens inline with its tool calls and what it produced. The timeline SHALL ride in the page as inert JSON (`<script type="application/json">`, `<` escaped) that the page's one hashed script replays client-side. While a run is live the playhead follows it unless the user moved it, and that choice survives the page's 2 s swap; **Back to live** follows it again. | test: the JSON parses and carries no raw `<`; one row and one tick per call; the range spans the run; the open station lists its calls relative to the work dir; o8: the ghost on Build in a live fix scene; by hand, `tests/control_room_proof.py` drags, steps, plays and swaps in Chromium |
| [REQ-V380-07] | The page SHALL follow the live run, else the newest; the rail lists today's runs (older ones folded) and the stories, each run a link `/?run=<id>`. The server SHALL take the id only when it matches `board_proc.RUN_ID` (else 400) and names an existing journal (else 404), and SHALL never build a path from it; the swap fetches the same query. Only the followed run is rendered: with 50 runs the page stays under 300 KB, and `/v` stays a stat of the journal dir. | test: `?run=` follows that run and marks it in the rail; a bad id → 400, an unknown one → 404; 50 runs → under 300 KB with one floor; the script swaps in the followed page |

## Out of scope

- A dollar figure for a running agent. Prices are not in the stream. A fit of list prices from 255 past agent results
  missed by 9% to 290%, so the board shows exact dollars per finished agent and tokens for the running one.
- Changes to how runs record: the stream already stamps every message, and the journal already stamps every event.
- Starting, stopping or retrying a task from the view (STOP stays as v370 made it).
- "Up next", the organizer's pick order in place of the project-board headline. It needs the pick split pure out of
  `organize.py`, whose guarded lines carry mutation markers; moved with the view it would widen this change into the
  organizer's trust. A follow-up on #814.
- Output tokens for a running agent (REQ-V380-03).

## Later

- 2026-12-28: v470 (#908) opens the page on the stories. REQ-V380-05's floor and REQ-V380-07's `/?run=<id>` are the run's own page, opened from its task; `/` follows no run, and the rail is gone. The static page still follows the live run, else the newest.
