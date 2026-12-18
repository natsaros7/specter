# v264 Stop doomed fix rounds, balance gate shards by time — Tasks

Deploy impact: orchestrator and gates (next run). Kit: the pipeline and routing docs and three role cards say when the deep round is skipped (an upgrade brings them). No installer change, no config key.

- [x] 1 **Stop a repeated failure.** `escalation.fingerprint`, `TaskRun.to_green`, the `fx` fixture — [REQ-V264-01] #678
  Touches: `orchestrator/escalation.py`, `orchestrator/task.py`, `orchestrator/tests/lib.sh`, `orchestrator/tests/sections/line.sh`, `orchestrator/tests/sections/escalate.sh`, `orchestrator/tests/sections/publish.sh`, `kit/docs/pipeline.md`, `kit/docs/model-routing.md`, `kit/roles/build-manager.md`, `kit/roles/builder.md`, `kit/roles/planner.md`, `docs/ui/SPECTER_UI_BRIEF.md`
- [x] 2 **Balanced, CPU-sized shards.** `tests/shard.sh`, the counts in `tests/gates.sh`, both selftests, the 15b bytecode writer — [REQ-V264-02] [REQ-V264-03] #678
  Touches: `tests/shard.sh`, `tests/gates.sh`, `tests/selftest.sh`, `orchestrator/selftest.sh`, `tests/sections/quality.sh`, `tests/sections/upgrade.sh`
- [ ] 3 **Docs, gate, review, PR.** README, CHANGELOG; `gates.py --head` green, deep review clean at the head · after: 1, 2 — [REQ-V264-01] [REQ-V264-02] [REQ-V264-03]
  Touches: `orchestrator/README.md`, `CHANGELOG.md`
