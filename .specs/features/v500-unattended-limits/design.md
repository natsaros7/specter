# v500 Limits for an unattended factory — Design

Spending and stopping are trust questions: every task is reviewed deep.

## Approach

| Where | What | Serves |
|---|---|---|
| `orchestrator/spend.py` (new) | Pure reader of `~/.specter-run/journal/`: a story's spend, the host's day and month spend, `refuse(cfg, ...)` naming the limit reached or None. Fails closed on a journal it cannot read | [REQ-V500-01] [REQ-V500-02] [REQ-V500-03] |
| `orchestrator/dispatch.py` (`dispatch_once`) | Asks `spend.refuse` and the allowance wait right after its STOP check, so the spec station, task roles, retries, seats and lenses share one check. A refusal is `Halt(3)`, which reaches no seat | [REQ-V500-01] [REQ-V500-04] [REQ-V500-06] |
| `orchestrator/core.py` (`run_role`, `load_config`) | The `dispatch` line gets `cap_usd`, read from the runner's `--max-budget-usd`; the new keys and their checks | [REQ-V500-02] [REQ-V500-03] |
| `orchestrator/task_loop.py` (`budget`) | Uses `spend.refuse`; at a limit it posts the one comment and stops instead of raising `Held` | [REQ-V500-04] |
| `orchestrator/organize.py` | The pick label from the config; the two-label skip in `picked`; the budget from the issue's label events, handed to the task child as `--budget` | [REQ-V500-05] [REQ-V500-07] |
| `orchestrator/platform_gh.py` (`check`) | Reads the control issue beside the story's issue; unreadable raises, as today | [REQ-V500-08] |
| `orchestrator/control.py` (new) | One pass per call, for a timer: reads the control issue, ends the driver, writes the status comment | [REQ-V500-08] [REQ-V500-09] |
| `orchestrator/onboard.py` | Creates the configured pick label and `specter:more-budget` | [REQ-V500-05] [REQ-V500-07] |

**The story's spend.** `story_journals` already finds a story's journals by repository, feature and issue; the filter moves to
`spend.py` unchanged. The current run's own journal is among them, so a task sees its own spend as it grows. Each `dispatch`
line is paired with its `usage` line; one with no cost counts at `cap_usd`. Journals written before this change have no
`cap_usd` and keep their reported cost.

**A limit inside a task.** `Halt(3)` ends the run as a STOP does: clean up, exit 3, nothing posted by the task. The organizer
posts the comment. Resume already treats a stopped run with no push as a fresh task, so no new row is needed. A
manager seat refused for money leaves its hold standing: the hold has its own cause.

**The allowance.** Only a failed dispatch is read, and only the CLI's own result line with `is_error` true, never the report: an
agent must not be able to pause the factory by writing the words. The messages come from
[Claude Code's error reference](https://code.claude.com/docs/en/errors.md) and are matched before `NET_ERROR`, whose 429 rule would
retry. The wait is one file in `~/.specter-run/` with the time to try again and the step (30, 60, 120 minutes); a successful
dispatch removes it. The exact JSON shape is captured from the pinned CLI in task 3, before the pattern is written.

**The stop.** `control.py` sends SIGTERM to the organizer that holds the organizer lock (its pid is in the lock file), which already unwinds: it
ends its task child, which kills the box by name. The driver gets exit 3 or 143 and ends. The label, not a file, is the state: `Platform.check` reads it
before each write and `organize.py` before each pass, so a stop holds even when the timer of `control.py` is dead. `control.py`
never touches the `STOP` file, so a stop made by hand needs a hand to lift it.

## Trade-offs

**Considered:**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Check the journals before every dispatch (the approach above)** | one place, every kind of run, survives a reboot | a scan of the journals per dispatch; a limit can cut a task short | the reason is in the journal and on the issue | — |
| Do nothing: keep the check between tasks | none | a 5 USD story can reach about 26 USD | a surprise on the bill | the maintainer asked for firm limits |
| Refuse when spend plus the next run's cap is over the limit | never passes the limit by a whole run | a 5 USD story would stop at 3 USD before a planner run | more waits for the maintainer | he approved "about 7 USD at worst" |
| A running total in one file | no scan | a second truth that a crash leaves wrong | needs repair by hand | the journals already hold it |

**Fit:** the maintainer's step to a factory without a laptop · verdict: must

**Reversibility and future look:** two-way door: the new keys are optional, and removing them restores the day before, except for the
story check. Journals must be kept for a calendar month; nothing prunes them today.

## Tests

- `spend_test.py`: each limit just under, at and over; two repositories; the day and month edge in UTC; no cost; a torn line; an unreadable file.
- `control_test.py`: the label set, removed by a maintainer, by another login and by the bot; GitHub down; no organizer running.
- G6 with fakes: the limit inside a task, the comment written once, the allowance wait, both pick labels, a hanging agent ended by the stop.
- Guards (`# guard:`) on every new refusal, so removing one turns a case red.

## Rollout / rollback

Off by default but for the story check, the no-cost rule and the allowance wait ([REQ-V500-10]). A host switches the rest on in its config. Rollback: remove the keys.

## Spec and doc impact

- `docs/factory-config.md`, `docs/run-the-factory.md`, `docs/guardrails.md`, `orchestrator/README.md`, `CHANGELOG.md`.
- `.specs/features/v210-organizer/requirements.md`: its requirement 09 gets an amended line.
