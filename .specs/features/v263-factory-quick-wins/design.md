# v263 Factory quick wins — Design

## Approach

- **Gate CPUs** ([REQ-V263-01]): `core.load_config` validates `box_cpus` and `gate_cpus` in one loop and returns both.
  `gaterun.gate_container` and the story tip's `operations.tip_gates` pass `c["gate_cpus"]` where they passed `c["box_cpus"]`, and both pass `m2`. The default is `box_cpus`, so a
  config that sets neither runs as before. A fixed default of 6 would fail `docker run` on a VM with fewer CPUs.
- **Cache TTL** ([REQ-V263-02]): one more `-e` pair in `core.box_cmd`. Gate boxes run no agent, so they don't get it.
- **Lean runners** ([REQ-V263-03]): config only, in `orchestrator/config.example.json` and
  `config.container.example.json`. `--tools` takes the comma form and a flag follows it: the CLI declares it variadic, so a bare word after it would be read as a tool.
- **Maven cache** ([REQ-V263-04]): `gatebox.runs_maven(base)` reads the base's `spec-rules.md`, looks only at table
  rows (lines starting with `|`) for `\bmvnw?\b`, and returns true when the file can't be read. `argv(..., m2=True)`
  drops the `-v specter-acme-m2:/m2ro:ro` pair when `m2` is false; PREP already skips the copy when `/m2ro` is absent.
- **Model check** ([REQ-V263-05]): in `core._runner`, the value after `--model` (or after `--model=`) must equal
  `model`. Room in `core.py` (budget 400 lines) comes from dropping the `report` check: it only refused a value nobody
  reads. The key stays known, so old configs load without a warning.
- **Retry at the cap** ([REQ-V263-06]): `dispatch` re-raises when the fault isn't a network one, or when a non-seat
  role is at the cap. `retry_wait()` parses the variable and falls back to `RETRY_WAIT_S`.
- **Platform faults** ([REQ-V263-07]): `_go` catches `OSError` and `TimeoutExpired` around `subprocess.run` and raises
  `PlatformError` (its `finally` still journals `rc: error`). `task.halt_of(e)` holds `run_task`'s mapping, with
  `PlatformError` added as `infra`; `run_task` calls it. The wrappers that already catch `PlatformError` stay.
- **Selftest ids** ([REQ-V263-08]): after `selftest.sh` checks `$ids` against `sections.order`, every id in
  `ORCH_SELFTEST_ONLY` must be one of them.

## Decisions

- The pass-list model is out of scope (see requirements). No other model or effort changes.
- The live configs aren't edited by this PR. The README's container section gives the two additions an operator makes.

## Trade-offs

| Choice | Gain | Cost |
|---|---|---|
| `gate_cpus` defaults to `box_cpus` | no config breaks on a small VM | a config must set it to get the shards |
| 5-minute TTL | about −23% of list-price spend | a dispatch that idles over 5 minutes between turns rewrites its cache |
| `--tools` per runner | a smaller first turn, no sleeping tools, no WebSearch | a runner that needs a new tool must name it twice |
| No Maven cache copy without a Maven row | seconds per specter round | a gate row that runs Maven through a script needs `mvn` in the row |

## Tests

o1 (`config_test.py`: gate CPUs, TTL, example runners, model check; the unknown-id case), o3 (`dispatch_test.py`), o6
(gate argv `--cpus`, box argv), o7 (`gates_test.py`: `runs_maven`, `argv(m2=False)`), o13 (`platform_test.py`).

## Rollout / rollback

Orchestrator: next run. Operators add `gate_cpus` and the runner flags to their configs. Rollback: revert the commit.
No state, no migration.

## Tasks

### Task 1
- **Touches:** `orchestrator/core.py`, `orchestrator/gaterun.py`, `orchestrator/operations.py`, `orchestrator/tests/operations_tip_test.py`, `orchestrator/config.example.json`, `orchestrator/config.container.example.json`, `orchestrator/tests/config_test.py`, `orchestrator/tests/sections/config.sh`, `orchestrator/tests/sections/container.sh`

### Task 2
- **Touches:** `orchestrator/gatebox.py`, `orchestrator/gaterun.py`, `orchestrator/tests/gates_test.py`

### Task 3
- **Touches:** `orchestrator/dispatch.py`, `orchestrator/platform_gh.py`, `orchestrator/task.py`, `orchestrator/tests/dispatch_test.py`, `orchestrator/tests/platform_test.py`, `orchestrator/tests/sections/config.sh`

### Task 4
- **Touches:** `orchestrator/selftest.sh`, `orchestrator/tests/sections/config.sh`, `orchestrator/README.md`, `CHANGELOG.md`
