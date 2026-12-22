# v370 Control room: the factory, live, at a local address — Requirements

Status: In progress 2026-12-22 (no decision here is the maintainer's by rule)
Tracker: #784. Size M: the board model's truth fixes, a served page, a health panel, STOP from the page.

## Why

The first whole card on a real repo ran while the maintainer watched a board that lied: organizer runs showed as seven
live tasks, three settled escalations still waited on him, the cast named the wrong models, and the page was a file that
reloaded itself. There was no place to see whether the VM, the containers and the driver were alive, what the agent was
doing, or to stop the line.

## User story

As the maintainer, I want one always-on local page that shows the story and the task moving station by station, the
health of the line, and a stop switch, so that I can watch a run and step in without a terminal.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V370-01] | A run whose id ends in `-<pid>` SHALL read live only while that process runs and started no later than a minute after the id's time. A run with no end event whose process is gone SHALL read `interrupted`, its open step bad with the note `process gone`. An id with no pid keeps the four-hour stale rule. | `orchestrator/tests/control_room_test.py`: own pid live; dead pid interrupted; a reused pid (started after the stamp) not live; `r1` stale after 4 h |
| [REQ-V370-02] | A journal with an `organize_stage` event SHALL be a story run, never a task run; journals of only `organize_skip` or `pick_ignored` SHALL be dropped. Story runs SHALL group by repo and issue (a journal that names no repo joins the newest lane of its issue) into a story lane: stages spec, spec approval, tasks, close, final review; the current stage from the newest `organize_stage`; held when the newest organizer event is `organize_held`; live while an organizer process is alive; the feature's task runs as chips; spend as the feature's task runs plus the issue's organizer runs, against `organize.story_usd` of the config the newest `run_setup` names (15 when unreadable). | test: three organizer journals and two task runs make one lane with stage tasks, 2 chips, spend and cap; #45 of another repo is its own lane; a skip-only journal is gone |
| [REQ-V370-03] | An escalation SHALL leave Waiting on you once a later run of the same feature and task exists. The cast SHALL show the models of the newest run's `run_setup`, else config.json. | test: escalated then rerun → not waiting; the cast reads the run's models |
| [REQ-V370-04] | `specter_run.py serve [--port P]` SHALL serve on 127.0.0.1 only: `/` the board rendered per request, `/v` a version that changes when a journal, a live agent's output, STOP or the health changes. The page SHALL poll `/v` every 2 s and swap in the new page with no reload, keeping scroll, the selected run and an open panel. `--detach` SHALL start it in its own session with a pid file and a log, print the URL and do nothing more when one already serves; `--stop` SHALL stop it. | test: `/` 200 with the board, `/v` changes after a journal line; `serve --detach` twice → one server, `--stop` → gone |
| [REQ-V370-05] | The served page SHALL show a health panel: docker reachable with its server version, the running containers (name, image, up for), each live run's process, its last activity (the newest of its journal and its reports' `*.stdout`) marked `quiet` past 10 minutes, the STOP state, and the live agent's last five tool calls (tool name and its path, pattern or command, clipped to 120 characters; never a tool result). | test: a fake docker and a stream-json file render the panel; a 20-minute-old activity reads quiet; a tool result's text never appears |
| [REQ-V370-06] | POST `/stop` SHALL write the STOP file and POST `/go` remove it, each only with the token of this server start (compared in constant time), a `Host` of 127.0.0.1 or localhost at the served port, and an `Origin`, when sent, of the same; anything else SHALL get 403 and change nothing. GET SHALL change nothing. | test: no token, a wrong Host, a foreign Origin → 403 and no STOP; the right form → 303 and STOP present, then gone after `/go` |
| [REQ-V370-07] | The page SHALL read at a glance (#801): a top line saying in plain words which run is at which step and who works it, or that nothing runs; a fold explaining story, task, run, the steps, the marks and when the maintainer acts; the selected run with its live agent's latest calls first, then line health in one line with the STOP form, then Waiting on you, then the story lanes; the rail listing today's and live runs with older ones folded; tool targets relative to the run's work dir; an escalation dated by when it escalated; a quiet live run named quiet in the top line; the state words `failed` and `delivered`; a fold's open state kept across the live swap. | test: the top line names the live run's step and agent; the run, health, waiting and lane panels come in that order; the explainer is present; a three-day-old run sits in the older fold; a `<work>/base/src/B.java` target reads `base/src/B.java`; an escalation carries the time it escalated; a quiet second live run reads quiet in the top line |
| [REQ-V370-08] | A task the maintainer finished by hand SHALL leave Waiting on you (#808). `specter_run.py settle <run-id> --note <why>` SHALL append one `settled` line, with the run's feature, task, repo and the note, to that run's own journal, only when the run ended `escalated` and no `reset` or `settled` follows that line yet; it SHALL exit 2 and write nothing for an id that is not a run id or has no journal, or a run that did not end escalated, and exit 0 writing nothing when the run is already settled. It SHALL never write a `reset`: resume and the platform hold stay as they were. The board SHALL read a `reset` or `settled` after a run's end line as settled, and SHALL date an escalation and end a finished run's duration at its end line. | `orchestrator/tests/control_room_view_test.py`: escalated, then `settle` → not waiting, the line is `settled` with the note; `settle` twice → one line; a pushed run, an unknown id and a path → exit 2, no line; resume's history is the same before and after a settle; a torn last line → the settled line still reads; an escalation followed by later lines is dated and timed by its own line |

## Out of scope

- Starting a task or a story from the page: the token stays in the keychain and the driver stays a command.
- Starting at login (a LaunchAgent): `--detach` survives the app that started it; login start is a later step if needed.
- Remote viewing: loopback only.
