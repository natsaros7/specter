# v430 Faster gates — Requirements

Status: Done 2026-12-26 (branch `perf/656-gates-bench`)
Tracker: #656, the measured list of 2026-12-25. Levers 4 and 9 here; the G6 levers may add their REQs. Size S.

## Why

Measured at main (e5e4017) on the 10-CPU factory VM: `guards.py` runs one guard at a time after the G6 selftest. Each
selector runs once with nothing removed, then once per guard, so three guards in o5 add 4 x 41 s to a G6 lane of 86 s.
Heads that touched orchestrator code took 137 s and 206 s for G6, against 80 to 97 s for the others. `gates.py` runs the
rows outside its lanes first, so G1, G2 and G4 cost about 6 s before G3 and G6 start.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V430-01] | `guards.py` SHALL run up to `GUARDS_JOBS` runs at once (a whole number from 1; default: the CPUs), each worker in a scratch copy of its own, with every selector's run with nothing removed started before any mutation. A mutated run's limit SHALL be max(`FLOOR_S`, 10 x that run's seconds) from its own start; a case red with nothing removed SHALL kill its mutated runs and FAIL as before. The result lines SHALL keep pick order and wording, and the project SHALL stay unwritten. | G3 34d: with `GUARDS_JOBS=3`, two mutated cases that each wait for the other's mark both see it; a case red with nothing removed fails at once, its 60 s mutated run killed; the earlier 34d cases pass unchanged. |
| [REQ-V430-02] | Specter's G6 (`tests/gates.sh`) SHALL run the guards beside its selftest and print their lines after the selftest's. G6's exit code SHALL be the selftest's when it is red, else the guards'. | G3 34e: a stub selftest that waits for the guards' mark passes; a red guard makes G6 red; a red selftest is G6's exit code; the last two lines are the guards' count and `G6 rc=0`. |
| [REQ-V430-03] | `gates.py` SHALL start the `gates_parallel` lanes first and run the other rows beside them in table order. A red row outside the lanes SHALL stop the lanes (TERM to each lane's process tree), which read `not run`. | G3 34f: a row that waits for a lane's mark passes; a red row stops two 20 s lanes in under 15 s, neither lane's last command runs, both read `not run`. |

Out of scope: the other levers on #656 (section splits, pull-based shards, a scoped block at main).
