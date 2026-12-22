# v360 The tier rates the worker's change — Requirements

Status: In progress 2026-12-22 (no decision here is the maintainer's by rule)
Tracker: #781. Size S: one method in the review station, one git helper argument, one test, one CHANGELOG entry.

## Why

On the url-shortener rehearsal (card url-shortener#45) every task rated critical: the tier event's `set_by` named
`.specs/features/value-object-property-tests/done-1.md`, the factory's own pass list, while the task changed one
domain-tier test file. `kit/scripts/tiers.py` puts a path no glob matches in the last row, by design (fail closed), and a
project's autonomy profile has no reason to list the factory's bookkeeping. So every review went deep on the planner's
model, whatever the task touched.

## User story

As the maintainer, I want a factory task's risk tier to come from the files the worker changed, so that review depth
and cost follow the real risk and not the factory's own pass list and tick.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V360-01] | The task review's tier (`orchestrator/review.py#tier`) SHALL be rated on the task's change without the orchestrator's own writes: the pass list `.specs/features/<f>/done-<n>.md` and the tick in `.specs/features/<f>/tasks.md`. Both are already checked by `build()` in the same round (the pass list unchanged since round 0, the tasks.md change only the orchestrator's tick, `orchestrator/build.py`). The range's base SHALL stay the task's base, so the `none` label rule of `tiers.py` holds. When neither file changed, the range SHALL be the head's, as today. | G6 o5: a profile whose rows list `edited.txt` but no `.specs/` glob, a task that edits `edited.txt`: the PR's Risk tier is the `edited.txt` row and `set by` names `edited.txt` |
| [REQ-V360-02] | No kit file changes: `tiers.py`, `ready.py` and the merge bar still rate the whole PR. | The diff touches no path under `kit/` |

## Out of scope

- The story PR's tier and the merge bar's: they rate the PR as GitHub shows it, pass lists included. The maintainer merges
  every story PR by hand, which is what its `human: required` asks.
- A project's own rows for `.specs/`: a project may still list them in its profile.
