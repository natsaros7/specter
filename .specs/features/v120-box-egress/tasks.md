# v120 Box egress allowlist — Tasks

Deploy impact: specter-run only, container runtime. Every box joins a per-run internal Docker network and leaves it only
through a relay container that allows `api.anthropic.com` on port 443. Two Docker objects per run (`specter-<run>-net`,
`specter-<run>-egress`). A new config key, `egress_allow`. A task halts `infra` when the relay is down. A new journal
event, `egress`. The gate container, the host runtime and the kit are unchanged. Nothing is installed into projects.

## ▶ Resume here (2026-12-02)

- **Goal.** Close #131 before R3: boxes reach only the allowlist, a refused host is logged, and a live probe proves it.
- **Now.** Spec in review (draft PR "docs(spec): v120 box egress allowlist (#131)"). Task 1 waits on the maintainer's
  answers to O1 to O7 (design.md).
- **Gates.** Every task: `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured). One G6 section first:
  `SELFTEST_ONLY=<id> sh orchestrator/selftest.sh`. G5 is not touched.

- [ ] 1 DECISION: the maintainer answers O1 to O7 in design.md ("Open questions for the maintainer"). The answers go into
  design.md as a dated Decisions table, the losing options stay in Trade-offs, and Status becomes `In progress`. Nothing
  below starts before this is ticked — [REQ-V120-01] [REQ-V120-02] [REQ-V120-03] [REQ-V120-04] [REQ-V120-05] [REQ-V120-06] [REQ-V120-07] [REQ-V120-08]
  - Merged by: controller (spec text), after the maintainer's answers.
- [ ] 2 The relay and its config key, not yet wired. Trust layer (box isolation) — [REQ-V120-01] [REQ-V120-02] [REQ-V120-03] [REQ-V120-05]
  `orchestrator/container/egress_relay.py` (stdlib, Python 3.8+):
  - `serve(port, allow, log, connect=None, resolve=None, max_tunnels=32, idle_s=900, head_s=10)`, with `connect` and
    `resolve` injectable for the selftest; a `main()` taking `--port --log --allow NAME…`.
  - The status codes, host rule, `is_global` check, tunnel and log line as design.md "The relay" sets them.

  In `load_config`, `egress_allow` with the default `["api.anthropic.com"]` and its exit-2 cases. Add the key to
  `warn_unknown`'s list and to `config.container.example.json`.
  - Touches: `orchestrator/container/egress_relay.py` (new), `orchestrator/specter_run.py` (`load_config`),
    `orchestrator/config.container.example.json`, `orchestrator/tests/sections/egress.sh` (new),
    `orchestrator/tests/sections.order`, `orchestrator/tests/sections/config.sh`, `.specs/spec-kit.json` (hygiene
    pins, only if a pinned file grows).
  - Gate (G6 `egress` and o1, red first; G1 for hygiene): every relay case in design.md "Tests" (each refusal with zero
    `connect` calls, the byte-exact tunnel, 400, 405 and 503, `non-global address`, `(invalid)` in the log, JSON lines)
    and every bad `egress_allow` form exits 2 naming it. No Docker, no network.
  - Merged by: per O6 (recommended: controller at the orchestrator bar plus a `/claude-security` pass on the diff).
- [ ] 3 Wire it into the container runtime, failing closed. Trust layer (box isolation) · after: 2 — [REQ-V120-01] [REQ-V120-03] [REQ-V120-04] [REQ-V120-05] [REQ-V120-06] [REQ-V120-08]
  A new `orchestrator/egress.py` holds:
  - `start(cfg, run_id, reports) -> Egress`, which raises `Halt(1, "egress proxy did not start: …", kind="infra")` after
    removing what it made;
  - `Egress.check()`, which raises `Halt(1, "egress proxy down", kind="infra")`;
  - `Egress.drain(journal, dispatch)`, which journals the `egress` event (at most 20 refused pairs, `O_NOFOLLOW`,
    1 MB per read, a `warning` for a link or oversize log);
  - `Egress.stop(journal)`: `_box_kill`, then `docker network rm`, a `warning` on failure.

  `run_task` calls `start` after `resume` and before `claim`, and `stop` in a `finally` (container runtime only).
  `Dispatch.dispatch_once` calls `check` before the outbox is made and `drain` after `run_role`. `Dispatch.box` adds
  `network` and `proxy`. `box_cmd` emits `--network <net>`, `-e HTTPS_PROXY=http://<proxy>:3128`,
  `-e HTTP_PROXY=http://<proxy>:3128` and `-e CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`, and loses `bridge` and its
  `shortcut:`. The README's "Container runtime" gets the new prefix, a relay step and the egress sentence of "Not
  isolated" rewritten.
  - Touches: `orchestrator/egress.py` (new), `orchestrator/specter_run.py` (`box_cmd`), `orchestrator/dispatch.py`
    (`Dispatch.dispatch_once`, `Dispatch.box`), `orchestrator/task.py` (`run_task`), `orchestrator/tests/lib.sh` (fake
    docker: `network` subcommands, `run -d` writes the `ready` line to the `--log` path, and the switches
    `FAKE_DOCKER_EGRESS_FAIL`, `FAKE_DOCKER_EGRESS_NOREADY`, `FAKE_DOCKER_EGRESS_DOWN`, `FAKE_EGRESS_REFUSED`),
    `orchestrator/tests/sections/container.sh`, `orchestrator/README.md`.
  - Gate (G6 o6, red first; o7 unedited; G1):
    - the pinned box prefix and relay argv;
    - `network create --internal` comes before the relay, and `network connect bridge` after it;
    - no `bridge` in `box_cmd`'s source;
    - the three failure switches each halt `infra` with the dispatch count unchanged, and with the relay killed and the
      network removed;
    - SIGTERM mid-dispatch also kills the relay;
    - a planted refused host, and one with control characters, give the `egress` event with the clean host or `(invalid)`;
    - a symlinked log gives a `warning`.
  - Merged by: per O6 (recommended: controller at the orchestrator bar plus a `/claude-security` pass on the diff).
- [ ] 4 Live probe and close-out. `tests/live/egress/probe.sh` and a section in `tests/live/github/README.md` (or a new
  `tests/live/egress/README.md`) run the checks of design.md "Tests" (live) with `egress.start` and
  `specter_run.box_cmd`, print one dated line each, and clean up by name. The maintainer runs it on the factory host. The
  dated report goes into `docs/evals/<date>-box-egress.md`. In `docs/guardrails.md`, the two #131 gaps in section 1 go
  and a relay row is added (Proven by: G6 `egress`, G6 o6, live), and the known-gaps row closes. A line goes into the
  v090 #131 verdict, and Status becomes `Done`. Not a gate: run by hand, like `tests/live/github/` · after: 3 — [REQ-V120-07]
  - Touches: `tests/live/egress/probe.sh` (new), its README, `docs/evals/` (new report), `docs/guardrails.md`,
    `.specs/features/v090-orchestrator/design.md` (one line), this feature's `requirements.md` and `tasks.md`.
  - Gate: G1 (the script parses) and G4. The probe's own result: every check passes on the factory host. R3 does not
    start until it does.
  - Merged by: controller (test script and docs), after the maintainer has run the probe and dated the rows.
