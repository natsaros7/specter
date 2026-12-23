# v380 Follow a task through the factory — Design

Two new modules. `orchestrator/board_journey.py` turns one run into a timeline from what the factory already records:
the journal stamps every event (`orchestrator/core.py#Journal`) and each agent's stream-json output stamps every message.
`orchestrator/board_floor.py` draws that timeline as the floor and the trace. `board_model.py` stays the one place that
turns a journal into steps, `board_view.py` is the page shell around the floor, and `board_live.py` stays the server.

Timeline ([REQ-V380-01]): `follow` walks `board_model.build_run`'s steps, so live and replay never disagree on a step's
state. Times are seconds after the run's start, so the page needs no clock maths beyond adding `t0`. An agent step
starts at its dispatch; a script step has no start of its own and starts where the previous one ended. The work dir is
deleted once a run ends, so each file is looked up in the work dir, then in `record.keep`'s copies under
`runs/<id>/dispatch` (the stream, prompt, report and `gate-0.out`). Every name is checked against one pattern before a
path is built from it.

Call spans ([REQ-V380-02]): a `tool_use` block's `id` and the later `tool_result`'s `tool_use_id` pair a call with its
answer. The `assistant` event's `timestamp` is the call's start and the `user` event's is its end. Targets lose the
work dir prefix taken from `task_start`'s `work`, so a copied stream leaks no absolute path either.

Tokens, not dollars ([REQ-V380-03]): every `assistant` event of one message repeats that message's `usage`, so a sum per
event would count a message up to eight times (task 9's review: 46 events, 15 messages). `tokens` keeps the last usage
per message id, and only the input and cache counts. Pricing them was tried and dropped. The fit assumed standard cache
ratios and solved two prices per model over 255 past results. The worst error was 9% (sonnet), 13% (opus) and 290%
(haiku, with a negative output price), so a live dollar figure would mislead.

Story context ([REQ-V380-04]): the lanes come from `board_story.py`, as the board already reads them; `journey` adds no
new source. A run whose feature has no lane says "not organizer-driven" on its story stations.

The floor and the trace ([REQ-V380-05], [REQ-V380-06]): the server renders the whole page for the moment it serves, so
it reads without script. The trace's replay is client-side over the timeline embedded as inert JSON: the CSP hashes only
`<script>` with no attributes, so the JSON block never runs, and its `<`, `>` and `&` are escaped. All the logic is the
one static script in `board_view.SCRIPT`. The follow, the playhead and the open station live in `sessionStorage`, so
they survive the swap that replaces the body when `/v` changes.

Which run ([REQ-V380-07]): the query id is only compared, never joined into a path: `board_proc.RUN_ID` first, then the
stems of the journal dir's own listing. Rendering only the followed run took the served page from 2.1 MB to about
150 KB on a state dir with a day of runs.

## Trade-offs

| Choice | Took | Gave up |
|---|---|---|
| Replay in the browser over embedded JSON | one request per page, scrubbing with no server round trip, the static `board.html` still replays | the timeline's weight in every page (one run, so tens of KB) |
| Render only the followed run | a page under 300 KB however many runs a day has | the other runs' detail is one click away, not on the page |
| No live dollar figure | no number that can be off by 290% | the running agent shows tokens; its price lands when it ends |

## Decisions

- Accepted 2026-12-22: no live dollar figure; tokens for the running agent, exact cost per finished agent (the price fit above).
- Accepted 2026-12-22: the timeline reuses `board_model.build_run` instead of a second step model.
- Accepted 2026-12-23: the floor (mock A) leads and the trace (mock B) sits under it; the constellation and the step drawer go.
- Accepted 2026-12-23: Up next waits for its own change, since it moves guarded organizer lines (see Out of scope).
