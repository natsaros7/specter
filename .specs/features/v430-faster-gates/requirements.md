# v430 Faster gates — Requirements

Status: Done 2026-12-26 (branches `perf/656-gates-bench` and `perf/656-g6-split`)
Tracker: #656, the measured list of 2026-12-25. Levers 4 and 9 here, and the G6 levers 1 and 6 (REQ-V430-04 and 05). Size S.

## Why

Measured at main (e5e4017) on the 10-CPU factory VM: `guards.py` runs one guard at a time after the G6 selftest. Each
selector runs once with nothing removed, then once per guard, so three guards in o5 add 4 x 41 s to a G6 lane of 86 s.
Heads that touched orchestrator code took 137 s and 206 s for G6, against 80 to 97 s for the others. `gates.py` runs the
rows outside its lanes first, so G1, G2 and G4 cost about 6 s before G3 and G6 start.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V430-01] | `guards.py` SHALL run up to `GUARDS_JOBS` runs at once (a whole number from 1; default 1, since runs at once are safe only when no guards command shares state outside the copy), each worker in a scratch copy of its own, with every selector's run with nothing removed started before any mutation. A mutated run's limit SHALL be max(`FLOOR_S`, 10 x that run's seconds) from its own start; a case red with nothing removed SHALL kill its mutated runs and FAIL as before. The result lines SHALL keep pick order and wording, and the project SHALL stay unwritten. TERM, Ctrl-C or HUP SHALL kill every run's process group and remove the copies. | G3 34d: with `GUARDS_JOBS=3`, two mutated cases that each wait for the other's mark both see it; a case red with nothing removed fails at once, its 60 s mutated run killed; with `GUARDS_JOBS` unset, a case that holds a lock outside the copy gets no false bite; TERM ends a hanging run with exit 143 and leaves no copy; the earlier 34d cases pass unchanged. |
| [REQ-V430-02] | Specter's G6 (`tests/gates.sh`) SHALL run the guards beside its selftest and print their lines after the selftest's. G6's exit code SHALL be the selftest's when it is red, else the guards'. | G3 34e: a stub selftest that waits for the guards' mark passes; a red guard makes G6 red; a red selftest is G6's exit code; the last two lines are the guards' count and `G6 rc=0`. |
| [REQ-V430-03] | `gates.py` SHALL start the `gates_parallel` lanes first and run the other rows beside them in table order. A red row outside the lanes SHALL stop the lanes (TERM to each lane's process tree): a lane still going reads `not run`, one that had ended keeps its result. | G3 34f: a row that waits for a lane's mark passes; a red row stops two 20 s lanes in under 15 s, neither lane's last command runs, both read `not run`; a lane that failed before the red row keeps its FAIL. |
| [REQ-V430-04] | G6's slowest sections SHALL run as parts of about 15 s or less, so the shards pack: o4, o5, o6, o17 and o31 become o4 to o4e, o5 to o5e, o6 and o6b, o17/o17e/o17j/o17t (each named by its first case letter) and o31 and o31l, each listed in `orchestrator/tests/sections.order` and each setting up its own fixtures, so a shard can run any part alone or after any other. The checks SHALL stay the same, and every guard marker that named one of the five SHALL name the part whose cases catch its mutation. `G6_WEIGHT` in `orchestrator/selftest.sh` SHALL list the seconds of every section that runs longer than its default of 4 s in a full sharded run. | Each part alone in the gate image exits 0 (5 to 16 s, 2026-12-26); the `fail "` and `assert ` counts of each section file are unchanged; `guards.py --only` on the 30 markers that named the five sections: all bite; G6 alone, the branch beside main on the same VM: the slowest shard ends sooner. |
| [REQ-V430-05] | `core._box_kill` SHALL wait `SPECTER_BOX_GONE_S` seconds for a killed box to stop (a number from 0 to 300, else the default 5; a shorter wait only halts sooner), read with the parser `SPECTER_RETRY_WAIT_S` uses (`orchestrator/knobs.py#seconds`). The selftest's lingering-box cases (o6b) SHALL set 0.5. | `orchestrator/tests/dispatch_test.py` BoxGone: 1 waits 1.0 s and 0 waits 0.0 s before the halt; `abc`, `-1`, `301`, `nan` and an empty value wait 5.0 s; o6b green. |

Out of scope: the other levers on #656 (pull-based shards, a scoped block at main).
