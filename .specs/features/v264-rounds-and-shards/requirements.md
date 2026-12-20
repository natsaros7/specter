# v264 Stop doomed fix rounds, balance gate shards by time — Requirements

Status: Done 2026-12-18 (PR #680 merged to main at 1f57383: gates 5/5 and deep review clean at 85581b4; the maintainer, 2026-12-18: "go on with what you deemed medium")
Tracker: #678 (v264: stop doomed fix rounds, balance gate shards by time), from the #656 medium levers and #133;
milestone 0.15.0. Branch `perf/v264-rounds-shards`, one PR into `main`, merged after the v265 live run's measurement.
Size S.

## Why

Measured on `main` (d4bca0a):

- **A red round that fails like the one before never turns green.** Of 52 journaled runs with gates, 7 had two or more
  red rounds. They hold 11 pairs of consecutive red rounds with the same failure, and no round after any of them went
  green: 5 were followed by more red rounds and 6 came at the last round. The third round is the planner on Opus.
- **One unbalanced G6 shard and G3 in line set the round's length.** In `sh tests/gates.sh --docker` (113 s), G6's 31
  sections (309 s in all) ran in 4 round-robin shards of 97, 78, 56 and 78 s, and G3's 71 sections ran in line beside
  them for 91 s. Four sections carry two-fifths of G6 (o4 40 s, o17 31 s, o5 27 s, o6 21 s), and one carries a fifth of
  G3 (33b 18 s).
- **The shard counts ignore the CPUs.** G6 always takes 4 shards and G3 1, on a 4-CPU gate box and on a 10-CPU one.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V264-01] | **A repeated failure ends the task loop.** After a red gate round, `TaskRun.to_green` (`orchestrator/task.py#to_green`) SHALL compare the round's failure fingerprint (`orchestrator/escalation.py#fingerprint`: every error line, else the tail, with an absolute path's folders, `:line:col`, timings and hex hashes masked; counts and ids kept) with the previous red round's. When they match before the last round, it SHALL halt with exit 1, `kind: gates-repeat` (category "gates red the same way twice", rung build manager), and a reason naming the fix round, unless the red gate is a spec check (`orchestrator/escalation.py#spec_red`), which keeps its rounds. The kit's pipeline doc, routing doc and role cards SHALL say so. A green round in between SHALL clear the comparison. | G6 o4: a fixture red the same way twice runs builder, builder and no planner, exits 1 and escalates "gates red the same way after fix round 1" under the new category; the fingerprint masks run noise and keeps counts, ids and every error line; a fixture that fails differently each round, and o11's repeated citation failure, still get builder, builder, planner. The `if` carries an o4 guard. |
| [REQ-V264-02] | **Shards are balanced by measured time.** `tests/shard.sh` SHALL split the ids of an order file into N children, longest first onto the child with the fewest seconds so far, keep run order inside a child, refuse a count that is not a whole number from 1 and an order file with no ids (exit 2), start no child that gets no ids, give each child `GATES_PAR=0`, print each child's output whole, and exit with the worst rc. G6 (`orchestrator/selftest.sh`) and G3 (`tests/selftest.sh`) SHALL shard through it with their measured section seconds. | G3 34e: four ids in 3 children give `a`, `b c`, `d` and rc 3 from the failing child; 6 children over four ids start four; counts `0`, `abc` and empty, and an empty order file, exit 2. G3 fails when a section leaves a `__pycache__` in `$KIT/kit`. |
| [REQ-V264-03] | **The shard counts follow the CPUs.** `tests/gates.sh` SHALL export `GATES_SHARDS_G3` as a third of the CPUs (2 to 4) and `GATES_SHARDS_G6` as the rest (4 to 8), the CPUs being the cgroup quota, else `nproc`; a value the caller set SHALL win. G3 SHALL shard only when `GATES_PAR=1`, `SELFTEST_ONLY` is unset and its count is above 1. | The PR's evidence: `sh tests/gates.sh --docker` on the 10-CPU factory VM prints `G3 shard 1/3` to `3/3` and `G6 shard 1/7` to `7/7`, green, with the run's time. |

## Out of scope

- Measuring section seconds on every run and feeding them back: the weights are a `shortcut:` comment with its trigger.
- Starting the review beside G3 and G6, pass-list reuse, delta re-reviews (#656, #650).
- Gates by impact per task: v265 (#653).
