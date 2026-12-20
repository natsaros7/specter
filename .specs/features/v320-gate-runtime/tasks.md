# v320 Gate runtime — Tasks

Deploy impact: specter's orchestrator and the operator's factory VM; kit: one setup row on upgrade. The operator builds
`specter-toolchain:0.1` and `specter-gate:0.2`, seeds the Maven caches for a JDK 25 project, and sets `gate_image` and
`gate_docker: true` in that project's run config; `specter-jdk` is created on first use. No installer change, no new gate
row; one config key (`gate_docker`, default off). Projects running the factory: a diff that touches an `.sdkmanrc` is now
guarded.

## ▶ Resume here (2026-12-20)

- **Goal.** #728 under v1 (#686): a factory task on `natsaros7/url-shortener`, on `factory`, in container runtime and
  platform mode, runs G1 and G3 green in the gate container, with the JDK from the repo's `.sdkmanrc`; the journal shows it.
- **How.** Story branch `story/gate-runtime/integration` from `main` once v310 (#727) has merged (#736 first); task
  branches `story/gate-runtime/task-<n>`. Serial: 1, 2, 3, 4, 5. Tasks 2 to 4 touch the trust layer and guarded paths:
  built by hand on deep, reviewed deep (working rule 3). Docker only on the `factory` profile, up for the work and stopped
  after (working rule 18); gates through `sh tests/gates.sh --docker`.
- **Stop rules.** If task 1 finds rootless DinD failing on `factory` with every flag set, stop and ask the maintainer for
  the gate-only Colima profile (Q4); tasks 2 to 5 wait for a new decision here. If pulls per run times the expected gate
  runs per hour exceed Docker Hub's `ratelimit-limit`, Q9 is decided again (b or d) before task 4. If the working set needs
  `--privileged` or a VM sysctl, task 1 asks the maintainer on #728; task 4 waits for the answer.
- **Before task 5 (not tasks here).** url-shortener's setup PR merged (`.specs/`, a story `In progress` with a ready task);
  at the first run's base, no live G4 row: either #735 has landed, or G4 is not in the first Gate/Command table of url-shortener's `.specs/steering/spec-rules.md`; it is moved below the table with #735 as the reason, in url-shortener's PR that prepares the first run (its rule: disable with a reason, never fake green); the factory App installed there with the `specter:*` labels, and #736
  (PR #739) merged; url-shortener's rows take host values in the host-path-exists form (Q14).
- **Decisions.** Q1 to Q5 by the maintainer (#728, 2026-12-20); Q6 to Q14 by the planner on the maintainer's delegation.
- **Gates.** Every task: its own check below, then `python3 kit/scripts/gates.py --specs .specs --head <sha> --base
  origin/story/gate-runtime/integration`, rc captured, output under `$TMPDIR`; the PR handed over with `handover.py`.

- [ ] 1 **Spike rootless DinD and the JDK prep on factory.** Live, by hand; numbers and flags into design.md — [REQ-V320-01]
  Goal: the sidecar flags, image tags, tree-volume recipe and timings that tasks 2 to 4 use are measured, not guessed
  Read: design.md The spike, Measured, Images, Prep step, Sidecar, Threat model, Q2 to Q4, Q9, Q10, Q13; #728's comments;
  url-shortener at `47cd089`: `.specs/steering/spec-rules.md` §7 (its Gates rows), `scripts/stack-up.sh`, `smoke.sh`,
  `stack-down.sh` and `services/link-service/Dockerfile`; Q14
  Do: steps 1 to 7 of design.md The spike on `factory`, url-shortener checked out under `~/.specter-run`; images built by
  hand from a scratch copy of design.md Images (not committed); the prep with design.md's exact argv. Write
  `docs/evals/<date>-gate-docker-spike.md` (every command, its output trimmed, the numbers, what the gate reached) and
  fill design.md's Measured table, the sidecar's command, env and flags, the pinned sources, the ownership recipe, the
  sdkman pin or its `shortcut:`, and the constants (`SIDECAR_WAIT_S`, `PREP_TIMEOUT_S`, `TEARDOWN_S`). Take
  each stop rule whose condition holds, and post the result on #728
  Verify: `python3 -B kit/scripts/spec_lint.py --specs .specs` and `--cites` exit 0; no `specter-run` labelled container,
  network or volume left on `factory` (`docker ps -a`, `docker network ls`, `docker volume ls` with
  `--filter label=specter-run`, in the report); Colima `factory` stopped
- [ ] 2 **Toolchain and gate images.** A second Dockerfile; the box's untouched · after: 1 — [REQ-V320-03] [REQ-V320-04] [REQ-V320-06]
  Goal: `docker build -f orchestrator/container/gate.Dockerfile --target <stage>` builds `specter-toolchain:0.1` and
  `specter-gate:0.2` (`FROM specter-box:0.2`), and every untargeted build of `orchestrator/container` still builds the box
  Read: design.md Images, Q8; `orchestrator/container/Dockerfile`; the orchestrator README's Container runtime section
  Do: `orchestrator/container/gate.Dockerfile` with the two stages and task 1's pins (the docker CLI, compose and buildx
  plugins, `netcat-openbsd`, `jq`; sdkman pinned or its `shortcut:`); the README build step gains both lines after the box's. In the PR, built on
  `factory`: `docker run --rm specter-gate:0.2 docker version --format '{{.Client.Version}}'`, `docker compose version`,
  `docker buildx version`, `jq --version`, `command -v nc`, `specter-toolchain:0.1` running `bash -c 'source /opt/sdkman/bin/sdkman-init.sh && sdk
  version'`, and `git diff --stat origin/story/gate-runtime/integration -- orchestrator/container/Dockerfile` empty
  Verify: `sh tests/gates.sh --docker --only G1` and `--only G4` exit 0; then the full gates through `gates.py --head`
- [ ] 3 **JDK from .sdkmanrc, installed and mounted.** `toolchain.py`, prepare, box and gate mounts · after: 2 — [REQ-V320-02] [REQ-V320-03] [REQ-V320-06]
  Goal: a container task on a repo with `.sdkmanrc` runs its boxes and gates on that JDK, installed once by the prep
  step; a repo without one runs as today and the journal says `jdk: "image"`
  Read: design.md Which JDK, Prep step and mounts, Threat model, Q6, Q7, Q10, Q11; `orchestrator/core.py#touches`;
  `orchestrator/dispatch.py#touched_paths`; `orchestrator/dispatch.py#box`; `orchestrator/prepare.py#check_gates`;
  `orchestrator/core.py#box_cmd`; `orchestrator/gatebox.py#argv`; `orchestrator/gatebox.py#PREP`;
  `orchestrator/operations.py#tip_gates`; `orchestrator/operations.py#tip_run`; `orchestrator/operations.py#by_hand`;
  `orchestrator/workspace.py#GUARD_EXTRA`; `kit/playbooks/setup.md` Phase 1
  Do: red first: design.md Tests' `toolchain.jdk`, guard and prep cases fail on today's tree. Then
  `orchestrator/toolchain.py` (`jdk`, `install`, with the subprocess timeout and `_box_kill` in `finally`), the step in
  `prepare` after `check_gates` (container runtime only), the `jdk` through `dispatch.box` to `box_cmd`, `argv(jdk=...)`
  and `PREP`'s guarded `PATH` part, both gate callers, `tip_run` given the feature and installing for the tip's union,
  `.sdkmanrc` and `*/.sdkmanrc` in `GUARD_EXTRA`. Docs: the prep-step guardrails row and the box-mounts row, the README's
  `specter-jdk` lines (seeding with the JDK, clearing the cache), the setup Toolchain row (missing and mismatched pins, the
  found id in Facts, a row pinning `JAVA_HOME`, `DOCKER_HOST` or `TESTCONTAINERS_*` unconditionally inline), Q14's rule in
  `kit/templates/steering/spec-rules.md`'s Gates comment. In the PR: the `toolchain` journal line from a G6 run, the reserved items (the JDK mount in box and
  gate, the prep container's network, the guard)
  Verify: `sh tests/gates.sh --docker --only G6`, `--only G3` and `--only G4` exit 0; then the full gates through
  `gates.py --head`
- [ ] 4 **Rootless Docker sidecar for gates.** `gate_docker`, sidecar lifecycle, refusal off · after: 3 — [REQ-V320-04] [REQ-V320-05] [REQ-V320-06]
  Goal: with `gate_docker: true`, every gate run (task round and story tip) gets its own rootless daemon that its rows
  can use, and nothing of it survives the run; with it off, the gate argv is today's
  Read: design.md Sidecar, Refusal, `gate_docker`, Threat model, Measured, Q2, Q3, Q12, Q13; `orchestrator/egress.py#start`;
  `orchestrator/core.py#_box_kill`; `orchestrator/gatebox.py#refusal`; `orchestrator/gaterun.py#Gates`;
  `orchestrator/operations.py#tip_run`; `orchestrator/operations.py#cleanup`; `orchestrator/core.py#load_config`;
  `docs/factory-config.md`
  Do: red first: design.md Tests' `gate_docker`, `cleanup`, `refusal` and `load_config` cases fail on today's tree. Then
  the key in `load_config` and its `docs/factory-config.md` row, `_box_kill(gone=True)` (an inspect poll for the gate container's timeout path), `gatebox.sidecar` (no `--rm`; task 1's
  command and API forward, `timeout -k`, one synchronous `docker rm -fv` before volume and network) with its three `shortcut:`
  comments, `argv` and `PREP`'s guarded tree path, `gates`/`refusal` with `docker`, both callers and `check_gates`,
  `cleanup`'s volumes and `rm -fv`. Docs: the gate-container row and the sidecar row in `docs/guardrails.md`, the README's
  ask-3 line and leftovers line (`docker rm -fv <name>-docker; docker volume rm <name>-tree; docker network rm
  <name>-net`). In the PR: the reserved items (the sidecar's flags, the gate's network, `refusal`)
  Verify: `sh tests/gates.sh --docker --only G6`, `--only G3` and `--only G4` exit 0; then the full gates through
  `gates.py --head`
- [ ] 5 **url-shortener G1 and G3 green; story PR.** Live factory run, probes, eval report · after: 4 — [REQ-V320-07]
  Goal: #728's Done when, with evidence a reviewer can check
  Read: design.md Depends on, Threat model, Measured; requirements.md [REQ-V320-07]; `tests/live/factory/README.md`
  (after v310)
  Do: check the preconditions of design.md Depends on (url-shortener's setup PR merged, a ready task, G4 not in the first Gate/Command table at the run's base, the rows in the host-path-exists form (Q14),
  the App and labels, #736). Build the images on `factory`, seed the Maven caches, write url-shortener's run config
  (`runtime: container`, `gate_image: specter-gate:0.2`, `gate_docker: true`, `platform.repo: natsaros7/url-shortener`);
  run one factory task to its green gates. Then the probes of [REQ-V320-07], offline, on a scratch copy of url-shortener
  (a local clone whose Gates table gains a probe row; never pushed) run the same way; after each run, the labelled lists
  empty. Write `docs/evals/<date>-url-shortener-gates.md` (journal lines, the green round's Gates block, the probes, times
  against task 1's), comment on #728, CHANGELOG (the story; the setup row and the spec-rules template comment under "Kit, installed on upgrade"). Then the
  story PR to `main`, summary first, with the reserved-list items; the maintainer merges it
  Verify: the journal shows `toolchain` with `25.0.4-tem` and the green round's `gate` rc 0, and the green round's Gates block (`kit/scripts/gates.py#gate_table`'s form): a `pass` line for every row of url-shortener's first Gate/Command table at the run's base (today `- S1 …`, `- G1 …` and `- G3 …: pass (…)`); no G4 line while G4 is out of the table (`- G4 …: pass (…)` if #735 has landed); a row outside a task round's scope reads `skipped (out of scope)`; `- verdict: ready (N passed)` or `ready (N passed, S out of scope)`; rc 0; `python3 -B kit/scripts/spec_lint.py --specs .specs` and
  `--cites` exit 0; `sh tests/gates.sh --docker` exits 0 at the story tip through `gates.py --head`
