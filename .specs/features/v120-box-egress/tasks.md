# v120 Box egress allowlist — Tasks

Deploy impact: specter-run only, container runtime. Every box joins a per-run internal Docker network and leaves it only
through a relay container that allows `api.anthropic.com` on port 443. Two Docker objects per run (`specter-<run>-net`,
`specter-<run>-egress`), both for offline and platform container runs; the network has no bridge address. A new config key, `egress_allow`. A task halts `infra` when the relay is down. A new journal
event, `egress`. The gate container, the host runtime and the kit are unchanged. Nothing is installed into projects.

## ▶ Resume here (2026-12-02)

- **Goal.** Close #131 before R3: boxes reach only the allowlist and no VM address, a refused host is logged, and a live
  probe proves it.
- **Now.** O1 to O7 answered (a) on 2026-12-02. Review fix wave on PR #289 added B1 (the relay for every container run,
  `box_cmd` requires `network`) and B2 (the network's own gateway answered on port 22; `inhibit_ipv4` closed it in the
  2026-12-02 pre-check; IPv6 off by sysctl). O8 stays closed unless a rerun fails.
  Next: task 2.
- **Gates.** Every task: `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured). One G6 section first:
  `ORCH_SELFTEST_ONLY=<id> sh orchestrator/selftest.sh`. G5 is not touched.

- [x] 1 DECISION: the maintainer answers O1 to O7 in design.md ("Open questions for the maintainer"). The answers go into
  design.md as a dated Decisions table, the losing options stay in Trade-offs, and Status becomes `In progress`. Nothing
  below starts before this is ticked — [REQ-V120-01] [REQ-V120-02] [REQ-V120-03] [REQ-V120-04] [REQ-V120-05] [REQ-V120-06] [REQ-V120-07] [REQ-V120-08]
  - Merged by: controller (spec text), after the maintainer's answers.
- [x] 2 The relay and its config key, not yet wired. Trust layer (box isolation) — [REQ-V120-01] [REQ-V120-02] [REQ-V120-03] [REQ-V120-05]
  `orchestrator/container/egress_relay.py` (stdlib, Python 3.8+):
  - `serve(port, allow, log, connect=None, resolve=None, max_tunnels=32, idle_s=900, head_s=10)`, with `connect` and
    `resolve` injectable for the selftest; a `main()` taking `--port --log --allow NAME…`.
  - The strict-ASCII head, status codes, host rule, the port as the string `443`, the normalised name with the constant
    443, each global address in order, the tunnel and the log line, as design.md "The relay" sets them.
  - `# guard: ORCH_SELFTEST_ONLY=egress` markers on the host equality, the port check, the `is_global` check and the
    method check.

  `orchestrator/egress.py` (new) starts here with `allow(raw)`, the `egress_allow` validator (default
  `["api.anthropic.com"]`, the exit-2 cases). `load_config` gains one call to it and the key in `warn_unknown`'s list;
  `specter_run.py` grows by those lines only, and its pin in `.specs/spec-kit.json` follows. The key goes into
  `config.container.example.json`.
  - Touches: `orchestrator/container/egress_relay.py` (new), `orchestrator/egress.py` (new, `allow` only),
    `orchestrator/specter_run.py` (`load_config`), `orchestrator/config.container.example.json`,
    `orchestrator/tests/sections/egress.sh` (new), `orchestrator/tests/sections.order`,
    `orchestrator/tests/sections/config.sh`, `.specs/spec-kit.json` (hygiene pins).
  - Gate (G6 `egress` and o1, red first; G1 for hygiene; `guards.py` on the new markers): every relay case in design.md
    "Tests" (each refusal with zero `connect` calls, `0443`, the non-ASCII head, the byte-exact tunnel with
    `connect("allowed.test", 443)`, 400, 405 and 503, `non-global address`, the address order, `(invalid)` in the log,
    JSON lines) and every bad `egress_allow` form exits 2 naming it. No Docker, no network.
  - Merged by: controller at the orchestrator bar (gates at head, clean deep-tier review at head, Evidence checked) plus
    a `/claude-security` pass on the diff (O6).
- [x] 3 Wire it into the container runtime, failing closed. Trust layer (box isolation) · after: 2 — [REQ-V120-01] [REQ-V120-03] [REQ-V120-04] [REQ-V120-05] [REQ-V120-06] [REQ-V120-08]
  First, before any code: the pre-check of design.md "The network's own gateway". It was run by the controller on
  2026-12-02 on engine 29.5.2. The controller or the maintainer reruns it only if the engine changed; a dispatched
  builder never runs docker commands. Its output goes into the PR's Evidence before the builder starts. If it fails,
  stop and raise O8.

  `orchestrator/egress.py` gains:
  - `start(cfg, run_id, reports) -> Egress`, which raises `Halt(1, "egress proxy did not start: …", kind="infra")` after
    removing what it made. It runs the relay file from `Path(__file__).parent / "container" / "egress_relay.py"`, puts
    `--label specter-run=<run>` on the network and the relay, and `-o com.docker.network.bridge.inhibit_ipv4=true` on
    the network;
  - `Egress.check()`, which raises `Halt(1, "egress proxy down", kind="infra")`;
  - `Egress.drain(journal, dispatch)`, which journals the `egress` event (at most 20 refused pairs, `O_NOFOLLOW`,
    1 MB per read, a `warning` for a link or oversize log);
  - `Egress.stop(journal)`: `_box_kill`, then `docker network rm`, a `warning` on failure.

  `run_task` calls `start` for every container-runtime task right after `TaskRun(...)`, inside the `try` and before the
  `if plat:` block, and `stop` in a `finally`. `Dispatch.dispatch_once` calls `check` before the outbox is made, and
  `drain` in a `finally` around `run_role`. `Dispatch.box` adds `network` and `proxy`. `box_cmd` reads both with no
  default (`KeyError`) and emits `--network <net>`, `-e HTTPS_PROXY=http://<proxy>:3128`,
  `-e HTTP_PROXY=http://<proxy>:3128`, `-e CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` and
  `--sysctl net.ipv6.conf.all.disable_ipv6=1 --sysctl net.ipv6.conf.default.disable_ipv6=1`; it loses `bridge` and its
  `shortcut:`. The relay gets `--sysctl net.ipv4.ip_forward=0`. A `# guard: ORCH_SELFTEST_ONLY=o6` marker on `check`
  (none in `box_cmd`, a single `return`; the `KeyError` case and the pinned prefix guard it). The README's "Container
  runtime" gets the new prefix, a relay step, the cleanup line for a leaked relay and network (by run id and label,
  never by pattern), and the egress sentence of "Not isolated" rewritten.
  - Touches: `orchestrator/egress.py`, `orchestrator/specter_run.py` (`box_cmd`), `orchestrator/dispatch.py`
    (`Dispatch.dispatch_once`, `Dispatch.box`), `orchestrator/task.py` (`run_task`), `orchestrator/tests/lib.sh` (fake
    docker: `network` subcommands, `run -d` writes the `ready` line to the `--log` path, and the switch files
    `$FAKE_DOCKER_LOG.egress-fail`, `.egress-noready`, `.egress-down`, `.egress-refused`, since `egress.py`'s docker
    client gets no test environment), `orchestrator/tests/sections/container.sh` (o6: the box prefix, the drivers' box
    dicts, the record parser), `orchestrator/README.md`, `.specs/spec-kit.json` (hygiene pins).
  - Gate (G6 o6, red first; o6's gate-container assertion and o7 unedited; G1; `guards.py` on the new markers):
    - the pinned box prefix (the network, both `disable_ipv6` sysctls) and relay argv (`ip_forward=0`);
    - the offline "container green" run (`plat=None`) makes the network and the relay;
    - a box dict without `network` or `proxy` raises `KeyError` in `box_cmd`;
    - `network create` carries `--internal`, `inhibit_ipv4` and the label, and comes before the relay;
      `network connect bridge` comes after it;
    - the three failure switch files each halt `infra` with the dispatch count unchanged, and with the relay killed and
      the network removed;
    - SIGTERM mid-dispatch also kills the relay;
    - a failed dispatch is drained too;
    - a planted refused host, and one with control characters, give the `egress` event with the clean host or `(invalid)`;
    - a symlinked log gives a `warning`.
  - Merged by: controller at the orchestrator bar plus a `/claude-security` pass on the diff (O6).
- [x] 4 Live probe and close-out. `tests/live/egress/probe.sh` and a section in `tests/live/github/README.md` (or a new
  `tests/live/egress/README.md`) run the checks of design.md "Tests" (live), the run network's own gateway (with the
  `.1` fallback) and the IPv6 checks included,
  with `egress.start` and `specter_run.box_cmd`. They print one dated line each and clean up by name. The maintainer runs
  it on the factory host. The dated report goes into `docs/evals/<date>-box-egress.md`. In `docs/guardrails.md`, the two
  #131 gaps in section 1 go and a relay row is added (Proven by: G6 `egress`, G6 o6, live), and the known-gaps row
  closes. A line goes into the v090 #131 verdict, and Status becomes `Done`. Not a gate: run by hand, like
  `tests/live/github/` · after: 3 — [REQ-V120-07]
  - Touches: `tests/live/egress/probe.sh` (new), its README, `docs/evals/` (new report), `docs/guardrails.md`,
    `.specs/features/v090-orchestrator/design.md` (one line), this feature's `requirements.md` and `tasks.md`.
  - Gate: G1 (the script parses) and G4. The probe's own result: every check passes on the factory host. R3 does not
    start until it does.
  - Merged by: controller (test script and docs), after the maintainer has run the probe and dated the rows.
