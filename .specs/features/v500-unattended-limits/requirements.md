# v500 Limits for an unattended factory — Requirements

Status: Done 2026-12-29 (one PR to main; spec approved by the maintainer in #928)

Tracker: none yet (story issue after approval). Size M: the spend ledger, day and month limits, the wait when the Claude
allowance is used up, the pick label as a setting, the stop for the whole factory.

## Why

The maintainer wants the factory on a server to run while his laptop is closed (approved 2026-12-29 in his project thread,
with the limits 5 USD per story, 10 USD per day and 30 USD per month). Verified on main 2026-12-29 (`66cbce9`):

- `orchestrator/task_loop.py#TaskLoop.budget` checks `organize.story_usd` before a task, never inside one. One task may run
  7 capped dispatches, one manager seat and five Board lenses, plus retries. With per-run caps of 2, 1.5 and 1 USD
  (planner, builder, inspector) that is 9 + 2 + 10 USD, so a story just under 5 USD can end near 26 USD.
- No day or month limit exists: `rg -i "day_usd|month_usd"` over `orchestrator/` finds nothing.
- `TaskLoop.cost` adds up reported costs only. A dispatch that was killed, or that reported nothing, counts as free.
- A used-up Claude allowance has no rule of its own. `orchestrator/dispatch.py#NET_ERROR` retries a 429 once after 20 s; then
  the task escalates and waits for a person, though waiting for the reset is all it needs.
- `orchestrator/organize.py#PICK` is a constant, so two machines on one repository need a patched checkout to use two labels.
- `specter:stop` stops one story (`orchestrator/platform_gh.py#Platform.check`), and a running agent goes on to its end. The
  stop for the whole line is a file on the host.

## User story

As the maintainer, I want firm limits and one switch on GitHub, so that I can leave the factory running and stop it from my phone.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V500-01] | **Every agent run is checked against the story budget first.** Before each dispatch of a story (the spec station, a task's agents, a retry, a manager seat, a Board lens) the system SHALL add up the story's spend and start nothing when it is at or over the story's budget. A run already started may finish, so a story passes its budget by at most one agent run. | `spend_test.py`: a story at the budget refuses each of the five kinds of dispatch; just under it, exactly one more runs. G6: a task whose second dispatch crosses the budget ends with no third. |
| [REQ-V500-02] | **A run with no reported cost counts at its cap.** A dispatch that ended or died without a cost SHALL count as its runner's `--max-budget-usd`. With `day_usd` or `month_usd` set, `load_config` SHALL refuse a runner whose `cmd` has no such flag. | `spend_test.py`: a journal with a `dispatch` line and no cost adds the cap; a live dispatch counts too; the config without the flag exits 2 naming the runner. |
| [REQ-V500-03] | **A day limit and a month limit cover the whole host.** `organize.day_usd` and `organize.month_usd` (optional) SHALL be checked at the same place, over every journal on the host, all repositories, by UTC day and calendar month. | `spend_test.py`: spend of two repositories adds up; yesterday's and last month's do not count; a journal that cannot be read refuses the dispatch. |
| [REQ-V500-04] | **A money limit is a wait, not a hold.** At a limit the run SHALL stop with exit 3, ask no seat, set no `specter:escalated`, and leave one comment on the story's issue (edited in place) with the limit, the spend and what lets it go on. A later pass SHALL go on by itself once there is budget. | G6: a story at each limit has one comment after three passes, no label and no dispatch; the next pass on a new day goes on. |
| [REQ-V500-05] | **A label adds budget to one story.** Each time a login in `platform.maintainers` adds `specter:more-budget` to the picked issue after its pick, the story's budget SHALL grow by `organize.more_usd` (default 3). Nobody else's label counts, the bot's included. | `spend_test.py`: one, then two maintainer events add 3 and 6; a bot's, another login's and one before the pick add 0. |
| [REQ-V500-06] | **A used-up Claude allowance is a wait.** When a failed run's result says that the session, weekly, model, usage-credit or spend limit is reached, the system SHALL stop with exit 3 and start no agent on the host for 30 minutes, then 60, then 120 at most, until a run succeeds. No retry, no seat, no escalation. | `dispatch_test.py`: each message stops the run; the same words in an agent's report or in a successful run do not; the waits are 30, 60, 120, 120. |
| [REQ-V500-07] | **The pick label is a setting.** `organize.pick_label` (default `specter:pick`) SHALL name the label the organizer picks by. An open issue that also carries another label starting with `specter:pick` SHALL be skipped before any spend and journaled. | G6: with `specter:pick-vps` set, an issue with only `specter:pick` is not picked, one with both is skipped, one with only `specter:pick-vps` is. |
| [REQ-V500-08] | **One issue stops the whole factory.** `organize.control_issue` names an issue. While it carries `specter:stop`, no dispatch and no platform write SHALL start, and `control.py` SHALL end the running driver and its agent, then exit 3. Anyone who can label may stop; only a maintainer's removal of the label SHALL start it again. | G6: the label ends a hanging fake agent and its box; a removal by another login keeps the stop, a maintainer's lifts it; an unreadable issue starts nothing; a `STOP` file made by hand stays. |
| [REQ-V500-09] | **The control issue shows that the factory is alive.** `control.py` SHALL keep one bot comment there: the time of the last check, running, waiting or stopped, and today's and this month's spend, rewritten at most every 10 minutes. | `control_test.py`: two passes within 10 minutes write once; a state change writes at once; no path, token or agent text is in it. |
| [REQ-V500-10] | **Without the new settings only the story check changes.** With none of the new keys set, the picks, the stop and the holds stay as they are; REQ-V500-01, 02, 04 and 06 apply to every run. | The other G6 sections pass unedited, but for the over-budget case of o32, which now waits. |

## Behaviour deltas — sign-off

| Delta | Impact | Decision |
|---|---|---|
| An over-budget story waits instead of being held at the Board (amends requirement 09 of v210) | no label to remove; `specter:more-budget` or a higher `story_usd` lets it go on | with this spec's approval |
| A task stopped at a limit before its push starts over later | its spend so far is lost, and still counts | with this spec's approval |

## Out of scope

- The before-and-after proof, the story's final review and marking the story PR ready: the next story.
- The systemd units and anything else on a server.
- Limits in money billed: `total_cost_usd` is Claude Code's own estimate.

## Open decisions

- None.
