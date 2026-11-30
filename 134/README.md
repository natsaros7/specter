# #134 R1 pre-flight: E1 to E5 with fake runners

One transcript per goal, every command with its rc. Paths: `$R1PF` is the run's temp dir (under the home dir, since
Colima shares only `$HOME` with its VM), `$SPECTER` the specter checkout at branch `eval/r1-preflight`.

- Agents: fakes (generator `harness/touch.sh` on the goal's real paths, planner `edit.sh`, reviewer `rv.sh clean`).
- Docker: box runs execute the fake locally; gate containers, kill, inspect and preflight use the real docker, so the
  Gates rows ran for real, offline, in `specter-box:0.1`.

| File | Result |
|---|---|
| `e1.txt` | ready: pushed, routine, 6/6 gates |
| `e2.txt` | ready: task 2 "not ready" until `merge-task.sh`, then pushed on a base holding task 1 |
| `e2gap.txt` | gap: task 1 ticked without its merge, task 2 pushed on a base lacking it (`--is-ancestor` rc 1) |
| `e3.txt` | blocked by input: `trust path touched: .specs/steering/lessons.md`; without that line, pushed, critical |
| `e3-after.txt` | after the approved spec change: pushed, critical, human required, no trust-path halt; `pr.md` carries the proposed lesson line; the five eval specs lint and cite clean |
| `e4.txt` | ready: pushed, critical (set by `ServiceBoundaryTest.java`) |
| `e5.txt` | escalates by design: preconditions FAIL on the DECISION, no dispatch, no state |

`harness/` holds the scripts that produced them (hard-coded paths replaced by placeholders).
