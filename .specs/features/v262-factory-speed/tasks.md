# v262 Factory speed — Tasks

Deploy impact: kit (`gates.py` on upgrade) and orchestrator (next run). No config key, no installer change.

- [x] 1 **Builder rules.** `SHELL_BOX`: task checks only, no Gates, no background — [REQ-V262-01] #660
  Touches: `orchestrator/dispatch.py`, `orchestrator/tests/sections/container.sh`
- [x] 2 **Gate box.** Export with the task base; copy in; `:ro` export — [REQ-V262-02] [REQ-V262-03] #657
  Touches: `orchestrator/gatebox.py`, `orchestrator/gaterun.py`, `orchestrator/tests/sections/container.sh`, `orchestrator/tests/sections/gates.sh`, `orchestrator/README.md`
- [x] 3 **G6 shards in a container.** `tests/gates.sh` defaults `GATES_PAR` — [REQ-V262-04] #659
  Touches: `tests/gates.sh`
- [x] 4 **Cheap rows first, seconds per row.** `gates.py#gate_table`, `#execute` — [REQ-V262-05] #658
  Touches: `kit/scripts/gates.py`, `tests/sections/quality.sh`
- [x] 5 **Gate, review, evidence, PR.** `gates.py --head` green, deep review clean at the head, a timed gate-box round · after: 1, 2, 3, 4 — [REQ-V262-01] [REQ-V262-02] [REQ-V262-03] [REQ-V262-04] [REQ-V262-05]
