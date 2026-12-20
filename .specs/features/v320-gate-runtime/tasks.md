# v320 Gate runtime — Tasks

Deploy impact: specter's orchestrator and the operator's factory VM; kit: one setup row on upgrade. The operator builds
`specter-toolchain:0.1` and `specter-gate:0.2`, seeds the Maven caches for a JDK 25 project, and sets `gate_image` and
`gate_docker: true` in that project's run config; `specter-jdk` is created on first use. No installer change, no new gate
row; one config key (`gate_docker`, default off).

## ▶ Resume here (2026-12-20)

- **Goal.** #728 under v1 (#686): a factory task on `natsaros7/url-shortener`, on `factory`, in container runtime and
  platform mode, runs G1 and G3 green in the gate container, with the JDK from the repo's `.sdkmanrc`; the journal shows it.
- **How.** Story branch `story/gate-runtime/integration` from `main` once v310 (#727) has merged (#736 first); task
  branches `story/gate-runtime/task-<n>`. Serial: 1, 2, 3, 4, 5. Tasks 2 to 4 touch the trust layer and guarded paths:
  built by hand on deep, reviewed deep (working rule 3). Docker only on the `factory` profile, up for the work and stopped
  after (working rule 18); gates through `sh tests/gates.sh --docker`.
- **Stop rule.** If task 1 finds rootless DinD failing on `factory` with every flag set, stop and ask the maintainer for
  the gate-only Colima profile (Q4); tasks 2 to 5 wait for a new decision here.
- **Decisions.** Q1 to Q5 by the maintainer (#728, 2026-12-20); Q6 to Q13 by the planner on the maintainer's delegation.
- **Gates.** Every task: its own check below, then `python3 kit/scripts/gates.py --specs .specs --head <sha> --base
  origin/story/gate-runtime/integration`, rc captured, output under `$TMPDIR`; the PR handed over with `handover.py`.

- [ ] 1 **Spike rootless DinD and the JDK prep on factory.** Live, by hand; numbers and flags into design.md — [REQ-V320-01]
  Goal: the sidecar flags, image tags, tree-volume recipe and timings that tasks 2 to 4 use are measured, not guessed
  Read: design.md The spike, Measured, Sidecar, Prep step, Q2 to Q4, Q9, Q10, Q13; #728's comments; url-shortener's
  `CLAUDE.md` Gates and `scripts/stack-up.sh`
  Do: steps 1 to 7 of design.md The spike on `factory`, url-shortener checked out under `~/.specter-run`; images built by
  hand from a scratch Dockerfile shaped like design.md Images (not committed). Write `docs/evals/<date>-gate-docker-spike.md`
  (every command, its output trimmed, the numbers, what the gate reached) and fill design.md's Measured table, the
  sidecar flags and tags, the ownership recipe and `SIDECAR_WAIT_S`. Take the stop rule if rootless fails
  Verify: `python3 -B kit/scripts/spec_lint.py --specs .specs` and `--cites` exit 0; no `specter-run` labelled container,
  network or volume left on `factory` (`docker ps -a`, `docker network ls`, `docker volume ls` with
  `--filter label=specter-run`, in the report); Colima `factory` stopped
- [ ] 2 **Toolchain and gate images.** Dockerfile stages; preflight builds `--target box` · after: 1 — [REQ-V320-03] [REQ-V320-04] [REQ-V320-06]
  Goal: `docker build --target <stage>` builds `specter-toolchain:0.1`, `specter-box:0.2` (unchanged content) and
  `specter-gate:0.2` from one Dockerfile, and the seat's default build still produces the box
  Read: design.md Images, Q8; `orchestrator/container/Dockerfile`; `orchestrator/operations.py#preflight`; the
  orchestrator README's Container runtime section
  Do: red first: a G6 case that the default box build's argv holds `--target box`. Then the three stages with task 1's
  pins, `--target box` in `preflight`, and the README build step with all three lines. In the PR: `docker run --rm
  specter-gate:0.2 docker version --format '{{.Client.Version}}'`, `docker compose version`, and `specter-toolchain:0.1`
  running `bash -c 'source /opt/sdkman/bin/sdkman-init.sh && sdk version'`, built on `factory`
  Verify: `sh tests/gates.sh --docker --only G6` and `--only G4` exit 0; then the full gates through `gates.py --head`
- [ ] 3 **JDK from .sdkmanrc, installed and mounted.** `toolchain.py`, prepare, box and gate mounts · after: 2 — [REQ-V320-02] [REQ-V320-03] [REQ-V320-06]
  Goal: a container task on a repo with `.sdkmanrc` runs its boxes and gates on that JDK, installed once by the prep
  step; a repo without one runs as today and the journal says `jdk: "image"`
  Read: design.md Which JDK, Prep step and mounts, Threat model, Q6, Q7, Q10, Q11; `orchestrator/core.py#touches`;
  `orchestrator/dispatch.py#touched_paths`; `orchestrator/dispatch.py#box`; `orchestrator/prepare.py#check_gates`;
  `orchestrator/core.py#box_cmd`; `orchestrator/gatebox.py#argv`; `orchestrator/gatebox.py#PREP`;
  `orchestrator/operations.py#tip_run`; `orchestrator/operations.py#by_hand`; `kit/playbooks/setup.md` Phase 1
  Do: red first: design.md Tests' `toolchain.jdk` cases and the prep, journal and argv cases fail on today's tree. Then
  `orchestrator/toolchain.py` (`jdk`, `install`), the step in `prepare` after `check_gates` (container runtime only), the
  `jdk` through `dispatch.box` to `box_cmd`, `argv(jdk=...)` and `PREP`'s `PATH` line, both gate callers, the tip's
  union. Docs: the prep-step guardrails row and the box-mounts row, the README's `specter-jdk` lines (seeding with the
  JDK, clearing the cache), the setup Toolchain row. In the PR: the `toolchain` journal line from a G6 run, the reserved
  items (the JDK mount in box and gate, the prep container's network)
  Verify: `sh tests/gates.sh --docker --only G6`, `--only G3` and `--only G4` exit 0; then the full gates through
  `gates.py --head`
- [ ] 4 **Rootless Docker sidecar for gates.** `gate_docker`, sidecar lifecycle, refusal off · after: 3 — [REQ-V320-04] [REQ-V320-05] [REQ-V320-06]
  Goal: with `gate_docker: true`, every gate run (task round and story tip) gets its own rootless daemon that its rows
  can use, and nothing of it survives the run; with it off, the gate argv is today's
  Read: design.md Sidecar, Refusal, `gate_docker`, Threat model, Measured, Q2, Q3, Q12, Q13; `orchestrator/egress.py#start`;
  `orchestrator/core.py#_box_kill`; `orchestrator/gatebox.py#refusal`; `orchestrator/gaterun.py#Gates`;
  `orchestrator/operations.py#tip_run`; `orchestrator/core.py#load_config`; `docs/factory-config.md`
  Do: red first: design.md Tests' `gate_docker`, `refusal` and `load_config` cases fail on today's tree. Then the key in
  `load_config` and its `docs/factory-config.md` row, `gatebox.sidecar` with both `shortcut:` comments, `argv` and
  `PREP`'s tree path, `gates`/`refusal` with `docker`, both callers and `check_gates`. Docs: the gate-container row and
  the sidecar row in `docs/guardrails.md`, the README's leftovers line (`docker rm -f <name>-docker; docker volume rm
  <name>-tree; docker network rm <name>-net`). In the PR: the reserved items (the sidecar's flags, the gate's network,
  `refusal`)
  Verify: `sh tests/gates.sh --docker --only G6`, `--only G3` and `--only G4` exit 0; then the full gates through
  `gates.py --head`
- [ ] 5 **url-shortener G1 and G3 green; story PR.** Live factory run, probes, eval report · after: 4 — [REQ-V320-07]
  Goal: #728's Done when, with evidence a reviewer can check
  Read: design.md Threat model, Measured; requirements.md [REQ-V320-07]; `tests/live/factory/README.md` (after v310)
  Do: build the three images on `factory`, seed the Maven caches, write url-shortener's run config (`runtime:
  container`, `gate_image: specter-gate:0.2`, `gate_docker: true`, `platform.repo: natsaros7/url-shortener`); run one
  factory task to its green gates. Then, from a gate row of a scratch branch run the same way, the probes of
  [REQ-V320-07]; after the run, the labelled lists empty. Write `docs/evals/<date>-url-shortener-gates.md` (journal
  lines, the gate block, the probes, times against task 1's), comment on #728, CHANGELOG (the story; the setup row under
  "Kit, installed on upgrade"). Then the story PR to `main`, summary first, with the reserved-list items; the maintainer
  merges it
  Verify: the journal shows `toolchain` with `25.0.4-tem` and `gate` rc 0 for G1 and G3; `python3 -B
  kit/scripts/spec_lint.py --specs .specs` and `--cites` exit 0; `sh tests/gates.sh --docker` exits 0 at the story tip
  through `gates.py --head`
