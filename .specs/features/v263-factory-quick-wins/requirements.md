# v263 Factory quick wins: gate CPUs, cache TTL, lean CLI, honest escalations — Requirements

Status: Done 2026-12-18 (one PR to main from perf/v263-quick-wins; the maintainer, 2026-12-18: "start building v263 quick
wins now")
Tracker: #664 (v263 factory quick wins), from the #663 sweep (#656 comment, #110 audit); milestone 0.15.0.
Branch `perf/v263-quick-wins`, one PR into `main`. Size S. It keeps `gatebox.argv`'s positional signature, because v265 task 4
adds a keyword `scope=` there (#653).

## Why

Measured on `main` (8540d50) over 87 journals, 66 task runs and 208 dispatches with usage (#663):

- **The gate box gets the agents' CPU quota.** `gaterun.gate_container` passes `box_cpus` to the gate box, and every
  config but one sets 2. Below 4 CPUs `tests/gates.sh` doesn't shard G6, so #662's speed-up doesn't happen there. The one
  config that sets 8 gives every agent box 8 CPUs and 8 GiB as well.
- **Cache writes are 61% of spend, all of them 1-hour writes** at 2x the input price. Our own cached prompts are almost
  never read again by another dispatch. The box CLI (2.1.332) reads `CLAUDE_CODE_PROMPT_CACHE_TTL`.
- **Every dispatch is offered 23 tools and 14 built-in skills**, about 6k tokens written on its first turn. 2 of 30
  builders slept on ScheduleWakeup or Monitor (433 s and 683 s). WebSearch and WebFetch sit outside the egress allowlist;
  no dispatch used them.
- **The Maven cache is copied into every gate box**, specter's too, though no specter row runs Maven.
- **The factory misreports three faults.** A runner's `model` key is never compared with the `--model` its `cmd` runs.
  A network retry at the 7-dispatch cap escalates as `decision` ("max_dispatches reached"), and a bad
  `SPECTER_RETRY_WAIT_S` as `unexpected`. A platform timeout or a failed token re-mint escalates as `unexpected`.
- **`ORCH_SELFTEST_ONLY="o5 o55"` runs o5 alone and passes**; the kit's runner refuses an unknown id.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V263-01] | **The gate box has its own CPU quota.** The config SHALL accept `gate_cpus` (a number above 0 and up to 64, default `box_cpus`), and both gate containers, the task's (`orchestrator/gaterun.py#gate_container`) and the story tip's (`orchestrator/operations.py#tip_gates`), SHALL run with it. The container example SHALL set `gate_cpus: 6`. | G6 o1 (`config_test.py`): default, explicit value and a bad value; o6: the gate argv carries `--cpus` from `gate_cpus`; o30 (`operations_tip_test.py`): the tip's too. |
| [REQ-V263-02] | **The box writes 5-minute cache entries.** Every agent box (`orchestrator/core.py#box_cmd`) SHALL set `CLAUDE_CODE_PROMPT_CACHE_TTL=5m`. | G6 o1 (`config_test.py`): the box argv has the variable. |
| [REQ-V263-03] | **Runners are offered only the tools they use.** The example configs SHALL give each runner `--tools` with the same tools as its `--allowedTools`, `--disable-slash-commands` and `--strict-mcp-config`. | G6 o1 (`config_test.py`): every example runner's `--tools` equals its `--allowedTools`, and both other flags are present. |
| [REQ-V263-04] | **The Maven cache is copied only where a Gates row runs Maven.** `gatebox.argv` SHALL take a keyword `m2` (default true) and mount the gates' Maven cache only when it is true; both gate containers SHALL pass whether a table row of the base's `spec-rules.md` names `mvn` or `mvnw` (true when the file can't be read). | G6 o7 (`gates_test.py`): rows with and without `./mvnw`, an unreadable file, and the argv with `m2=False`. |
| [REQ-V263-05] | **A runner's model is the model it runs.** When a runner's `cmd` holds `--model X` or `--model=X`, config loading SHALL refuse an X other than its `model` key. | G6 o1 (`config_test.py`): a mismatch dies naming the runner; a match and a `cmd` without `--model` load. |
| [REQ-V263-06] | **A network fault at the cap stays infra.** Superseded in part by v280 requirement 05 (honest escalation): retries run outside `max_dispatches`, so the network retry now runs once also at the cap; the wait fallback stands. ~~`Dispatch.dispatch` SHALL not retry when the next dispatch would pass `max_dispatches` (seats excepted): it SHALL re-raise the network Halt (`kind: infra`).~~ `SPECTER_RETRY_WAIT_S` that is not a number from 0 to 300 SHALL fall back to the default wait. | G6 o3 (`dispatch_test.py`): ~~a network fault at the cap raises `infra` with no second run;~~ under the cap it retries once; a bad wait sleeps the default. |
| [REQ-V263-07] | **Platform faults escalate as infra.** `Platform._go` SHALL raise `PlatformError` when the call cannot run or times out, and `run_task` SHALL map a `PlatformError` to a Halt of `kind: infra`. | G6 o13 (`platform_test.py`): a timeout and an OSError become `PlatformError`; `task.halt_of` maps it to `infra`, a Stop to code 3 and anything else to `unexpected`. |
| [REQ-V263-08] | **An unknown selftest id fails.** `orchestrator/selftest.sh` SHALL fail on an `ORCH_SELFTEST_ONLY` id not in `tests/sections.order`. | G6 o1: `ORCH_SELFTEST_ONLY="o1 o99"` fails naming o99. |

## Out of scope

- Pass list on Sonnet (#664 item 5): it sets the acceptance bar, so it needs an A/B on the acme fixtures first. That
  stays on #370 (inspector runner split).
- The M levers on #656 (review beside G3 and G6, pass-list reuse, shard balance, narrower re-reviews).
- Editing live configs: operators add `gate_cpus` and the runner flags themselves; the README says how.
