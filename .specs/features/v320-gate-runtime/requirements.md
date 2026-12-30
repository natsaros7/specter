# v320 Gate runtime: the JDK from `.sdkmanrc`, and Docker for gates in a rootless sidecar — Requirements

Status: Done 2026-12-23 (PR #749 to main; evidence `docs/evals/2026-12-22-url-shortener-gates.md`). Proposed
2026-12-20, lean cut 2026-12-21 (Q1 to Q5 decided by the maintainer, #728; Q6 to Q14 by the planner on
the maintainer's delegation; Q15 to Q17 reverse Q6, Q10 and Q11 on the maintainer's 12-21 word; see design.md Decisions)
Tracker: #728 (container runtime: per-project JDK and Docker for gates). Part of v1 (#686). G4's observability stack is
#735, after this story.
One branch `feat/v320-gate-runtime` from `main`, one PR to `main` with spec, code and evidence.
Size M: the spike (done in part), a second Dockerfile (two stages), one small module (`orchestrator/toolchain.py`), a sidecar in
`orchestrator/gatebox.py` wired into its two callers, one config key, one guard glob, and the threat model.
url-shortener's own setup PR, and G4 out of its first Gate/Command table at the first run's base, are preconditions, not tasks here.

## In short

| | Today (`b9d9893`) | After v320 |
|---|---|---|
| The JDK in the box and the gate | `specter-box:0.2`'s JDK 21, for every project | the `java=` of the base's root `.sdkmanrc`, installed once by an orchestrator prep step into the `specter-jdk` volume and mounted read-only; no `.sdkmanrc` keeps the image's JDK, journaled; a diff that touches an `.sdkmanrc` is guarded |
| Who downloads a JDK | nobody: the box reaches only `api.anthropic.com` | the prep step, a short container on the default bridge running sdkman; the box and the gate never get that egress |
| Docker in the gate | none: `--network none`, no socket, no docker CLI; a row naming `docker` is refused before a dispatch | with `gate_docker: true`, each gate run gets its own rootless Docker-in-Docker sidecar; the gate container keeps `--cap-drop ALL` and joins the sidecar's network namespace; the docker-word refusal is off |
| Stack gates (compose, fixed ports) | cannot run | run as plain Gates rows against the run's own daemon; port 8080 on `127.0.0.1` belongs to that run alone |
| url-shortener on the factory | G1 and G3 cannot run in the container runtime | G1 and G3 green in the gate container, shown in the journal (`docs/evals/`) |

## Why

Read at `b9d9893` (specter `main`, 2026-12-20) and `natsaros7/url-shortener` at `f16df91` and `47cd089`.

- **One JDK for every project.** The box and the gate share `specter-box:0.2`, `FROM eclipse-temurin:21.0.13_9-jdk-noble`
  with "No docker CLI, no socket" (`orchestrator/container/Dockerfile`); both gate callers use `box_image` when
  `gate_image` is unset (`orchestrator/config.py#load_config`, `orchestrator/gaterun.py#Gates`,
  `orchestrator/operations.py#tip_run`). url-shortener's `.sdkmanrc` holds `java=25.0.4-tem`; `--release 25` fails on
  JDK 21 (#728 body).
- **The maintainer chose `.sdkmanrc`, provisioned by specter** (#728, 21:00Z, corrected in its latest comment): "use an
  sdkman file when needed per app. so specter should do that automatically based on the specs", plus the option picked:
  an orchestrator prep step with egress installs that JDK into a cached volume, read-only in box and gate, so the agent
  never gets the download egress.
- **Nothing guards `.sdkmanrc` today.** It is in neither `orchestrator/workspace.py#GUARD_EXTRA` nor `kit/scripts/tiers.py#GUARDED`.
  A task that edits it would merge into `orch/<f>/integration` and set the JDK every later box and gate runs.
- **The gate has no Docker by design.** `orchestrator/gatebox.py#argv` runs `--network none`, `--cap-drop ALL`,
  `no-new-privileges`, the host's uid; `orchestrator/gatebox.py#PREP` copies the export into `$HOME/gates-tree`;
  `orchestrator/gatebox.py#refusal` refuses a row naming `docker` in container mode.
- **url-shortener needs Docker in its gates** (#728). G1 runs Testcontainers (`postgres:19.0`); G3 builds
  `services/link-service/Dockerfile` and runs `docker compose up` with fixed ports on `127.0.0.1` and bind mounts relative
  to the repo; `smoke.sh` calls port 8080. Its rows at `47cd089` pin host `JAVA_HOME` and `DOCKER_HOST` inline, which
  overrides the gate's env (Q14), and G3 starts with `nc -z`; the box image has no `nc` and no `jq`.
- **The maintainer chose the Docker shape** (#728, 20:45Z): a per-run rootless DinD sidecar, opt-in (`gate_docker: true`),
  the gate keeping `--cap-drop ALL` in the sidecar's network namespace; not the VM socket (VM root, every box's token) and
  not a host-side gate; open outbound for now; no silent rootful fallback; G1 and G3 only.
- **The pieces to reuse exist.** `orchestrator/egress.py#start` (labelled per-run network and container, removed on
  failure), `orchestrator/core.py#_box_kill`, `orchestrator/operations.py#cleanup` (containers and networks, no volumes).
- **Fresh JDK images lack `unzip`** (`99c898d`), which sdkman's installer needs: the prep step has its own small image.

## User story

As the maintainer, I want a factory task on a Java 25 repo with Testcontainers and compose gates to run its gates green
in the container runtime, with the JDK chosen from the repo's own `.sdkmanrc`, so that the system-design POCs are built by
the real factory without a hand-built image or a workaround in the repo.

## Requirements

Terms: **the prep step** is `orchestrator/toolchain.py`'s install, run by the orchestrator. **A gate run** is one gate
container (a task round's, or the story tip's). **The sidecar** is that gate run's rootless DinD container.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V320-01] | **The spike decided the flags before any code.** A live spike on `factory` showed rootless DinD with a gate-shaped container in its network namespace (`--cap-drop ALL`, host uid) running url-shortener's G1 and G3 green in Q14's form, and the prep step installing `25.0.4-tem` once; design.md The spike records the flags, tags, ownership recipe, constants, times, pulls and what the gate reaches. | `docs/evals/2026-12-20-gate-docker-spike.md` (in the PR to main) holds the commands and output; design.md's spike table is filled from it, with no `spike: pending` left |
| [REQ-V320-02] | **The JDK comes from the root `.sdkmanrc`.** In container runtime, before the first dispatch and before the tip gate, the orchestrator SHALL read the base's root `.sdkmanrc` (a regular file, never a link): exactly one `java=` line whose id (CR and whitespace stripped) fully matches `[0-9][0-9A-Za-z._]*-[a-z]+`, else halt `decision` naming the file. No file keeps the image's JDK and journals `toolchain` with `jdk: "image"`. `orchestrator/workspace.py#GUARD_EXTRA` SHALL hold `.sdkmanrc` and `*/.sdkmanrc`: a JDK change is a by-hand change. | G6: a valid id; a malformed file halts naming it; no file gives `image`; a diff touching `.sdkmanrc` is a guarded hit (the tripwire) |
| [REQ-V320-03] | **A prep step installs it once; box and gate mount it read-only.** When `specter-jdk` lacks `<id>/.specter-ok`, the prep step SHALL run `specter-toolchain:0.1` on the default bridge (never the box's network), the id its own argv item, the install under `timeout` and the client under a timeout after which the container is killed by name, writing `.specter-ok` last. Box (`orchestrator/core.py#box_cmd`) and gate (`orchestrator/gatebox.py#argv`) SHALL mount `specter-jdk` at `/opt/specter-jdk` read-only, set `JAVA_HOME=/opt/specter-jdk/<id>` and put its `bin` first on `PATH`. A failed or timed-out install SHALL halt `infra` quoting the last line. | G6 (fake docker): box and gate argv mount the volume `:ro` and set `JAVA_HOME` with an id, neither without; the live run's journal shows `toolchain` with `25.0.4-tem` |
| [REQ-V320-04] | **Opt-in Docker for gates through a rootless sidecar.** `gate_docker` (default `false`) SHALL need `runtime: container` and a `gate_image`, else `load_config` exits 2 naming the key. When on, each gate run, in both callers (`orchestrator/gaterun.py#Gates`, `orchestrator/operations.py#tip_run`), SHALL create `<name>-net` and `<name>-tree`, start the sidecar from the pinned `docker:29.10.2-dind-rootless` with the spike's flags under `timeout -k 10 <bound>`, its API only on port 2375 of `127.0.0.1`, wait (bounded) for `docker info`, and run the gate with `--network container:<sidecar>`, `DOCKER_HOST=tcp://127.0.0.1:2375`, `TESTCONTAINERS_RYUK_DISABLED=true` and the tree volume at the same path in both. In `finally` (also on a failed start) it SHALL `docker rm -fv` the sidecar, then remove the volume and the network; a failure halts `infra` naming the by-hand commands. `cleanup` SHALL also remove volumes and use `rm -fv`. With the key off, the gate argv SHALL be today's. | G6 (fake docker): argv unchanged with the key off; with it on, the sidecar, gate and teardown argv, teardown on a normal exit and on the gate's timeout; `docs/factory-config.md` has the row (G4) |
| [REQ-V320-05] | **The docker-word refusal goes when the gate has Docker.** With `gate_docker` on, `orchestrator/gatebox.py#refusal` in container mode SHALL refuse only a row it cannot parse; with it off, unchanged. | Read in review; the live run's G3 row passes the check |
| [REQ-V320-06] | **The threat model and the operator docs say what changed.** `docs/guardrails.md` layer 1 SHALL change the gate-container row (what a hostile diff reaches with the key on) and the box-mounts row (`specter-jdk` read-only); the orchestrator README SHALL give the two images' build lines and the leftovers line; `CHANGELOG.md` one entry. | `spec_lint --cites` 0 FAIL; `tests/docs_check.py` and `tests/org_check.py` exit 0 |
| [REQ-V320-07] | **url-shortener's G1 and G3 go green in the factory.** Once url-shortener's setup PR has merged with its rows in Q14's form and, at the first run's base, no live G4 row (either #735 has landed, or G4 is moved below its first Gate/Command table with #735 as the reason), a factory task on `natsaros7/url-shortener`, on `factory`, in container runtime and platform mode, with `gate_docker: true`, SHALL run every row of that first table green in the gate container (today S1, G1 and G3); after the run no labelled container, network or volume of it remains. No workaround inside url-shortener. | `docs/evals/<date>-url-shortener-gates.md`: the journal's `toolchain` line, the green round's Gates block (`kit/scripts/gates.py#gate_table`'s form: a `pass` line per row of the first table, `skipped (out of scope)` for a row outside a round's scope, `- verdict: ready (N passed)` or `ready (N passed, S out of scope)`), rc 0, the empty labelled lists |

## Out of scope

- **G4** (cAdvisor mounts the daemon host's `/`): #735.
- **A per-service `.sdkmanrc`** (Q15), **a lock on the JDK cache** (Q16), **a setup row or kit template comment** (Q17):
  each a `shortcut:` or deferred until a second repo or parallel runs need it.
- **Two runs in parallel**, and negative probes beyond the empty labelled lists.
- **An egress allowlist for gates** and **a registry mirror** (the `shortcut:` comments).
- **The gate-only Colima profile.** Only if rootless fails; it did not (the spike).
- **Other sdkman candidates** (`maven=`, `gradle=`): ignored.
- **url-shortener's setup.** That repo's PR, made in that repo's session.
- **Host runtime.** It keeps the host's JDK and Docker, as today.
- **A release.** The maintainer's.

## Open decisions

None. Q1 to Q5 are the maintainer's (#728, 2026-12-20); Q6 to Q14 the planner's on the maintainer's delegation; Q15 to
Q17 the controller's on the maintainer's 12-21 word.
