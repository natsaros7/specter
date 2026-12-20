# v320 Gate runtime — Tasks

Deploy impact: specter's orchestrator and the operator's factory VM; no kit change. The operator builds
`specter-toolchain:0.1` and `specter-gate:0.2`, seeds the Maven caches for a JDK 25 project, and sets `gate_image` and
`gate_docker: true` in that project's run config; `specter-jdk` is created on first use. One config key (`gate_docker`,
default off). Projects running the factory: a diff that touches an `.sdkmanrc` is now guarded.

## ▶ Resume here (2026-12-21)

- **Goal.** #728 under v1 (#686): a factory task on `natsaros7/url-shortener`, on `factory`, in container runtime and
  platform mode, runs its gates green in the gate container, with the JDK from the repo's `.sdkmanrc`; the journal shows it.
- **How.** One branch `feat/v320-gate-runtime` from `main` (this spec branch merged in at the end); serial 1, 2, 3.
  Task 2 touches the trust layer and guarded paths: built by hand on deep, one deep review (working rule 3). Docker only
  on the `factory` profile, up for the work and stopped after (working rule 18); gates through `sh tests/gates.sh --docker`.
  One PR to `main` with spec, code and evidence, ready for the maintainer's merge.
- **Before task 3 (not tasks here).** url-shortener's setup PR merged (`.specs/`, a story `In progress` with a ready task,
  rows in Q14's form with the env script in `scripts/`); at the first run's base no live G4 row (#735 landed, or G4 moved
  below the first Gate/Command table with #735 as the reason); the factory App and `specter:*` labels there.
- **Decisions.** Q1 to Q5 by the maintainer; Q6 to Q14 by the planner on delegation; Q15 to Q17 reverse Q6, Q10 and Q11.
- **Gates.** `python3 kit/scripts/gates.py --specs .specs --head <sha> --base origin/main`, rc captured, output under
  `$TMPDIR`.

- [ ] 1 **Spike rootless DinD and the JDK prep on factory.** Live, by hand; numbers and flags into design.md — [REQ-V320-01]
  Goal: the sidecar flags, image tags, tree-volume recipe and timings that task 2 uses are measured, not guessed
  Done so far: steps 0 to 3a, 5 and G1 (design.md The spike); left: G3, times, pulls, what the gate reaches, then
  `docs/evals/2026-12-20-gate-docker-spike.md` and the tick
- [ ] 2 **Build: JDK, images, Docker for gates, docs.** One build, one deep review, one gate run · after: 1 — [REQ-V320-02] [REQ-V320-03] [REQ-V320-04] [REQ-V320-05] [REQ-V320-06]
  Goal: with `gate_docker: true` and a root `.sdkmanrc`, every gate run gets the repo's JDK and its own rootless daemon,
  and nothing of the sidecar survives the run; with the key off and no `.sdkmanrc`, the argv is today's
  Read: design.md JDK, Images, Docker for gates, Threat model, The spike, Q14 to Q17; `orchestrator/core.py#box_cmd`;
  `orchestrator/core.py#load_config`; `orchestrator/core.py#_box_kill`; `orchestrator/egress.py#start`;
  `orchestrator/gatebox.py#argv`; `orchestrator/gatebox.py#PREP`; `orchestrator/gatebox.py#refusal`;
  `orchestrator/gaterun.py#Gates`; `orchestrator/operations.py#tip_run`; `orchestrator/operations.py#cleanup`;
  `orchestrator/prepare.py#check_gates`; `orchestrator/workspace.py#GUARD_EXTRA`
  Do: red first: design.md Tests' cases fail on today's tree. Then `orchestrator/container/gate.Dockerfile` (both stages,
  the spike's pins), `orchestrator/toolchain.py` (`jdk`, `install`) called from `prepare` and `tip_run`, the mounts in
  `box_cmd` and `argv`, `PREP`'s guarded parts, the guard globs, `gate_docker` in `load_config`, `gatebox.sidecar` around
  `gatebox.run` in both callers with its `shortcut:` comments, `refusal` taking the key, `cleanup`'s volumes and `rm -fv`.
  Docs: the two guardrails rows, the `docs/factory-config.md` row, the README build and leftovers lines, one CHANGELOG
  entry. In the PR: the reserved items (design.md Trust)
  Verify: `sh tests/gates.sh --docker` exits 0, then `gates.py --head`; `docker build -f orchestrator/container/gate.Dockerfile`
  of both targets on `factory`, and `git diff --stat origin/main -- orchestrator/container/Dockerfile` empty
- [ ] 3 **url-shortener gates green; PR to main.** Live factory run and eval report · after: 2 — [REQ-V320-07]
  Goal: #728's Done when, with evidence a reviewer can check
  Read: design.md Depends on, The spike; requirements.md [REQ-V320-07]; `tests/live/factory/README.md` (its run steps
  only, applied to url-shortener: the factory never runs on specter)
  Do: check the preconditions above; build the images on `factory`, seed the Maven caches, write url-shortener's run
  config (`runtime: container`, `gate_image: specter-gate:0.2`, `gate_docker: true`, `platform.repo:
  natsaros7/url-shortener`); run one factory task to its green gates from `feat/v320-gate-runtime`. Write
  `docs/evals/<date>-url-shortener-gates.md` (journal lines, the green round's Gates block, the labelled lists after the
  run, times against the spike's), comment on #728. Then the PR to `main`, summary first, with the evidence and the
  reserved items; the maintainer merges it
  Verify: the journal shows `toolchain` with `25.0.4-tem` and the green round's `gate` rc 0, its Gates block in
  `kit/scripts/gates.py#gate_table`'s form with a `pass` line per row of url-shortener's first Gate/Command table;
  `python3 -B kit/scripts/spec_lint.py --specs .specs` and `--cites` exit 0
