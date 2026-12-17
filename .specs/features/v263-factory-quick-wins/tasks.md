# v263 Factory quick wins — Tasks

Deploy impact: orchestrator (next run). Operators add `gate_cpus` and the lean runner flags to their configs (README). No kit
change, no installer change.

- [x] 1 **Config: gate CPUs, cache TTL, lean runners, model check.** `core.load_config`, `core._runner`, `core.box_cmd`, example configs — [REQ-V263-01] [REQ-V263-02] [REQ-V263-03] [REQ-V263-05] #664
  Touches: `orchestrator/core.py`, `orchestrator/gaterun.py`, `orchestrator/operations.py`, `orchestrator/tests/operations_tip_test.py`, `orchestrator/config.example.json`, `orchestrator/config.container.example.json`, `orchestrator/tests/config_test.py`, `orchestrator/tests/sections/config.sh`, `orchestrator/tests/sections/container.sh`
- [x] 2 **Maven cache only for Maven rows.** `gatebox.runs_maven`, `gatebox.argv(m2=)` — [REQ-V263-04] #664
  Touches: `orchestrator/gatebox.py`, `orchestrator/gaterun.py`, `orchestrator/tests/gates_test.py`
- [x] 3 **Honest escalations.** `Dispatch.dispatch`, `retry_wait`, `Platform._go`, `task.halt_of` — [REQ-V263-06] [REQ-V263-07] #664
  Touches: `orchestrator/dispatch.py`, `orchestrator/platform_gh.py`, `orchestrator/task.py`, `orchestrator/tests/dispatch_test.py`, `orchestrator/tests/platform_test.py`, `orchestrator/tests/sections/config.sh`
- [x] 4 **Unknown selftest ids fail; docs.** `orchestrator/selftest.sh`, README, CHANGELOG — [REQ-V263-08] #664
  Touches: `orchestrator/selftest.sh`, `orchestrator/tests/sections/config.sh`, `orchestrator/README.md`, `CHANGELOG.md`
- [ ] 5 **Gate, review, PR.** `gates.py --head` green, deep review clean at the head · after: 1, 2, 3, 4 — [REQ-V263-01] [REQ-V263-02] [REQ-V263-03] [REQ-V263-04] [REQ-V263-05] [REQ-V263-06] [REQ-V263-07] [REQ-V263-08]
