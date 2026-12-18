# v266 Workspace becomes an object the task run owns: Tasks

Deploy impact: orchestrator (next run). No kit change, no installer change, no config key. Build after v265 (#653) merges.

- [ ] 1 **Characterise the gaps.** `workspace_test.py` on today's classes, five guards · [REQ-V266-01] #682
  Touches: new `orchestrator/tests/workspace_test.py`, `orchestrator/tests/sections/line.sh`, `orchestrator/workspace.py`
- [ ] 2 **Introduce the object.** `Workspace(sandbox, work, journal)`, `open`, `commit(round)`, `cleanup`, the bridge · after: 1 — [REQ-V266-02] [REQ-V266-03] #682
  Touches: `orchestrator/workspace.py`, `orchestrator/task.py`, `orchestrator/spec_station.py`, `orchestrator/prepare.py`, `orchestrator/record.py`, `orchestrator/build.py`, `orchestrator/passlist.py`, `orchestrator/tests/workspace_test.py`
- [ ] 3 **Move the remaining writes, trim.** `review_tree`, `review_clean`, `expect`, `export`; `check_remote`, `gates_env`, `changed` out · after: 2 — [REQ-V266-03] [REQ-V266-05] #682
  Touches: `orchestrator/workspace.py`, `orchestrator/review.py`, `orchestrator/route.py`, `orchestrator/gaterun.py`, `orchestrator/prepare.py`, `orchestrator/publish.py`, `orchestrator/build.py`, `orchestrator/tests/workspace_test.py`
- [ ] 4 **Stations read `self.ws`; bridge gone.** every read moved, three stand-in fixtures, the `ast` check · after: 3 — [REQ-V266-04] #682
  Touches: `orchestrator/assemble.py`, `orchestrator/build.py`, `orchestrator/dispatch.py`, `orchestrator/escalate.py`, `orchestrator/gaterun.py`, `orchestrator/passlist.py`, `orchestrator/prepare.py`, `orchestrator/publish.py`, `orchestrator/record.py`, `orchestrator/review.py`, `orchestrator/route.py`, `orchestrator/spec_station.py`, `orchestrator/task.py`, `orchestrator/tests/sections/escalate.sh`, `orchestrator/tests/operations_test.py`, `orchestrator/tests/review_test.py`, `orchestrator/tests/workspace_test.py`
- [ ] 5 **Docs, gate, review, PR.** docstrings, README, guardrails, CHANGELOG; `gates.py --head` green, deep review clean at the head · after: 4 — [REQ-V266-01] [REQ-V266-02] [REQ-V266-03] [REQ-V266-04] [REQ-V266-05] [REQ-V266-06]
  Touches: `orchestrator/task.py`, `orchestrator/workspace.py`, `orchestrator/README.md`, `docs/guardrails.md`, `CHANGELOG.md`
