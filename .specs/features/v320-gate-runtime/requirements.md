# v320 Gate runtime: the JDK from `.sdkmanrc`, and Docker for gates in a rootless sidecar — Requirements

Status: Proposed 2026-12-20 (Q1 to Q5 decided by the maintainer, #728; Q6 to Q13 decided by the planner on the maintainer's
delegation; see design.md Decisions)
Tracker: #728 (container runtime: per-project JDK and Docker for gates). Part of v1 (#686). G4's observability stack is
#735, after this story.
Story branch `story/gate-runtime/integration`, cut from `main` once v310 (#727) has merged; #736 lands first.
Size L: one live spike, two Dockerfile stages, one small module (`orchestrator/toolchain.py`), a sidecar in
`orchestrator/gatebox.py` wired into its two callers, one config key, one setup row, and the threat model.

## In short

| | Today (`b9d9893`) | After v320 |
|---|---|---|
| The JDK in the box and the gate | `specter-box:0.2`'s JDK 21, for every project | the `java=` of the `.sdkmanrc` that covers the task's Touches, read at the base, installed once by an orchestrator prep step into the `specter-jdk` volume and mounted read-only; no `.sdkmanrc` keeps the image's JDK, journaled |
| Who downloads a JDK | nobody: the box reaches only `api.anthropic.com` | the prep step, a short container on the default bridge running sdkman; the box and the gate never get that egress |
| Docker in the gate | none: `--network none`, no socket, no docker CLI; a row naming `docker` is refused before a dispatch | with `gate_docker: true`, each gate run gets its own rootless Docker-in-Docker sidecar; the gate container keeps `--cap-drop ALL` and joins the sidecar's network namespace; the docker-word refusal is off |
| Stack gates (compose, fixed ports) | cannot run | run as plain Gates rows against the run's own daemon; port 8080 on `127.0.0.1` belongs to that run alone |
| Gate network | none | the sidecar's per-run bridge with open outbound (`shortcut:` in `orchestrator/gatebox.py`) |
| url-shortener on the factory | G1 and G3 cannot run in the container runtime | G1 and G3 green in the gate container, shown in the journal (`docs/evals/`) |

## Why

Read at `b9d9893` (specter `main`, 2026-12-20), the v310 story tip `0ff978a` where named, and `natsaros7/url-shortener`
at `f16df91`.

- **One JDK for every project.** The box and the gate share `specter-box:0.2`, `FROM eclipse-temurin:21.0.13_9-jdk-noble`
  with "No docker CLI, no socket" (`orchestrator/container/Dockerfile`); `gate_image` defaults to none
  (`orchestrator/core.py#load_config`) and both gate callers then use `box_image` (`orchestrator/gaterun.py#Gates`,
  `orchestrator/operations.py#tip_run`). url-shortener's `.sdkmanrc` holds `java=25.0.4-tem`; `--release 25` fails on
  JDK 21 in the box and in the gate (#728 body).
- **The maintainer chose `.sdkmanrc`, provisioned by specter** (#728, 21:00Z, replacing item 5 of 20:45Z): an
  orchestrator-owned prep step with egress installs the JDK into a cached `specter-jdk` volume; the box and the gate mount
  it read-only and set `JAVA_HOME`; no image per project or per JDK; never a silent fallback to JDK 21. The maintainer's words: "use an
  sdkman file when needed per app. so specter should do that automatically based on the specs".
- **The specs already name the app a task touches.** `orchestrator/core.py#touches` returns a task's `- **Touches:**`
  bullet and `orchestrator/dispatch.py#touched_paths` its backticked tokens, read at the base sha
  (`orchestrator/workspace.py#at_base`). A task's base worktree exists before any dispatch
  (`orchestrator/prepare.py#setup`), and `orchestrator/prepare.py#check_gates` already fails closed there.
- **The gate has no Docker by design.** `orchestrator/gatebox.py#argv` runs `--network none`, `--cap-drop ALL`,
  `no-new-privileges`, the host's uid, the base and the export read-only, the gates' Maven cache read-only
  (`orchestrator/gatebox.py#GATE_M2`); `orchestrator/gatebox.py#PREP` copies the export into `$HOME/gates-tree`, inside
  the container. `orchestrator/gatebox.py#refusal` refuses any row matching `\bdocker\b` in container mode (at `0ff978a`,
  PR #733: any word that is not a flag). A flag glued to its argument (`bash -c'docker …'`) or indirection gets past it;
  harmless while the gate has no Docker (#728, 20:41Z).
- **url-shortener needs Docker in its gates** (#728 body and hand-off comment). G1 `TZ=UTC ./mvnw -B -ntp clean verify`
  runs Testcontainers (Postgres ITs, `postgres:19.0`); G3 `scripts/stack-up.sh local && scripts/smoke.sh;
  scripts/stack-down.sh` builds `services/link-service/Dockerfile` (Maven inside the build) and runs `docker compose -p
  url-shortener up` with fixed ports on `127.0.0.1` and bind mounts relative to the repo (`../edge/nginx.conf`); `smoke.sh`
  calls port 8080 on `localhost`. Measured by hand on `factory`: G1 about 3 min, G3 plus G4 about 4 min; compose bind mounts fail
  with `not a directory` when the tree is on a path the daemon does not see (the VM mounts only the factory's folders,
  #438); from the host, Testcontainers works with `DOCKER_HOST` and `TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE`.
- **The maintainer chose the Docker shape** (#728, 20:45Z): a per-run rootless DinD sidecar (`docker:dind-rootless`),
  opt-in per project (`gate_docker: true`), the gate keeping `--cap-drop ALL` and joining the sidecar's network namespace.
  Rejected: the VM socket (a hostile diff gets VM root, every box's `CLAUDE_CODE_OAUTH_TOKEN` through `docker inspect`
  since `orchestrator/core.py#box_cmd` passes it with `-e`, and a writable `~/.specter-run` that leads to the Mac), and a
  host-side gate (the Mac user). Open outbound for gates for now; if rootless fails on `factory`, a gate-only Colima
  profile the maintainer creates runs rootful DinD, never a silent rootful fallback on `factory`; G1 and G3 only.
- **The pieces to reuse exist.** `orchestrator/egress.py#start` creates a labelled per-run network and container, waits
  for a ready line and removes both on any failure; `orchestrator/core.py#_box_kill` kills by name and confirms it gone;
  `orchestrator/core.py#BOX_M2` and `GATE_M2` are the cached-volume pattern; `orchestrator/operations.py#preflight` builds
  only the default box image and names a missing gate image without building it.
- **Fresh JDK images lack `unzip`** (`99c898d`: the JDK 21 images "no longer ship unzip"). sdkman's installer needs
  `zip`, `unzip`, `curl` and `tar`, so the prep step needs its own small image.
- **Setup does not look for a toolchain.** `kit/playbooks/setup.md` Phase 1's scan table has no row for one; the profile
  template (`kit/templates/steering/project-profile.md`) already has a Facts table.

## User story

As the maintainer, I want a factory task on a Java 25 repo with Testcontainers and compose gates to run its gates green
in the container runtime, with the JDK chosen from the repo's own `.sdkmanrc`, so that the system-design POCs are built by
the real factory without a hand-built image or a workaround in the repo.

## Requirements

Terms: **the prep step** is `orchestrator/toolchain.py`'s install, run by the orchestrator. **A gate run** is one gate
container (a task round's, or the story tip's). **The sidecar** is that gate run's rootless DinD container.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V320-01] | **The spike decides the flags before any code.** A live spike on the `factory` profile SHALL show rootless DinD with a gate-shaped container in its network namespace (`--cap-drop ALL`, host uid): the Testcontainers Postgres ITs green, `compose up` with the tree on a shared volume at the same path and port 8080 on `127.0.0.1` answering, two such runs in parallel, and the prep step installing `25.0.4-tem` into a volume (miss, hit, two at once). It SHALL record the sidecar's minimal flags, the pinned tags (`docker:<v>-dind-rootless`, the docker CLI and compose plugin sources), the tree volume's ownership recipe, the time of each step, peak memory, pulls per run, and what the gate reaches on the VM's gateway and `host.lima.internal`. If rootless DinD cannot run on `factory`, the story SHALL stop there and ask the maintainer for the gate-only profile; nothing falls back to rootful. | `docs/evals/<date>-gate-docker-spike.md` holds every command and its output, and the numbers; design.md's Measured section is filled from it in the same PR; Q4's stop is taken if rootless fails |
| [REQ-V320-02] | **The JDK comes from the `.sdkmanrc` that covers the task.** In container runtime, before the first dispatch, `prepare` SHALL resolve one sdkman java id: for each Touches path, the nearest `.sdkmanrc` in its directory or above, up to the repo root, read in the base worktree (a regular file, never a link); no Touches means the root's. Distinct ids, a file without exactly one valid `java=` line, or an id outside `[0-9][0-9A-Za-z._-]*-[a-z]+` SHALL halt `decision` (cause environment) naming the file. No `.sdkmanrc` found SHALL keep the image's JDK and journal `toolchain` with `jdk: "image"`. The story tip gate SHALL resolve from the union of its tasks' Touches the same way. | G6: nearest file wins; a root file covers a nested path; two ids halt naming both files; a malformed file, a second `java=` line, a bad id and a symlinked `.sdkmanrc` each halt naming the file; no file gives `image`; no Touches reads the root; the tip's union; host runtime resolves nothing |
| [REQ-V320-03] | **A prep step installs it once; box and gate mount it read-only.** The prep step SHALL run `specter-toolchain:0.1` (a `toolchain` stage of `orchestrator/container/Dockerfile`: sdkman, `curl`, `zip`, `unzip`, `tar`) on the default bridge, never on the box's network, with the id as an argument, never in a shell string; it SHALL install into `specter-jdk` at `/<id>/` under a lock in the volume, and count a hit only when `/<id>/.specter-ok`, written last, exists. Box (`orchestrator/core.py#box_cmd`) and gate (`orchestrator/gatebox.py#argv`) SHALL mount `specter-jdk` at `/opt/specter-jdk` read-only, set `JAVA_HOME=/opt/specter-jdk/<id>` and put its `bin` first on `PATH`. A failed install SHALL halt `infra` with the prep output's last line quoted. The journal SHALL show `toolchain` with the id, its source file, hit or miss and seconds. | G6 (fake docker): the prep argv (image, default network, the volume rw, the id as its own argv item); box and gate argv mount the volume `:ro` and set `JAVA_HOME`, and carry neither without an id; a failed prep halts `infra`; the `toolchain` event. Task 5's journal shows `25.0.4-tem` |
| [REQ-V320-04] | **Opt-in Docker for gates through a rootless sidecar.** `gate_docker` (default `false`) SHALL need `runtime: container` and a `gate_image`, else `load_config` exits 2 naming the key. When on, each gate run SHALL start, before its gate container and on a new labelled bridge, a sidecar from the pinned `docker:<v>-dind-rootless` with the flags task 1 recorded, nothing from the host or VM mounted but the run's tree volume, its daemon on `tcp://127.0.0.1:2375` only, under the gate's memory and CPU limits; and wait until that daemon answers. The gate container SHALL keep `--cap-drop ALL`, `no-new-privileges` and the host's uid, run `--network container:<sidecar>` with `DOCKER_HOST=tcp://127.0.0.1:2375` and `TESTCONTAINERS_RYUK_DISABLED=true`, and run its rows on that tree volume at the same path the sidecar sees. Both callers (`orchestrator/gaterun.py#Gates`, `orchestrator/operations.py#tip_run`) SHALL use it. On every way out (green, red, timeout, SIGTERM, an error) the sidecar SHALL be killed and confirmed gone, its storage with it, then the volume and the network removed; a leftover or a failed removal halts `infra` naming the by-hand commands. A sidecar, network or volume of that name existing before the start SHALL halt `infra`. `gate_docker` off SHALL leave today's argv unchanged. | G6 (fake docker): the sidecar, network and volume argv and names; the gate argv with the key on (no `--network none`, the env, the volume) and byte-for-byte today's with it off; teardown order on green, red, timeout and SIGTERM; a sidecar still running after kill, an existing name, a daemon that never answers and a failed volume removal each halt `infra`; `load_config` refuses the key in host runtime and without `gate_image`. `docs/factory-config.md` has the row (G4) |
| [REQ-V320-05] | **The docker-word refusal goes when the gate has Docker.** With `gate_docker` on, `orchestrator/gatebox.py#refusal` in container mode SHALL refuse only a row it cannot parse; with it off, it SHALL stay as v310 left it. `gates` and `refusal` SHALL take the key from both callers (`orchestrator/prepare.py#check_gates`, `orchestrator/operations.py#tip_run`). | G6: `docker run x` and `sh -c 'docker ps'` pass with the key on and are refused with it off; an unparseable row is refused either way; host mode unchanged |
| [REQ-V320-06] | **The threat model and the operator docs say what changed.** `docs/guardrails.md` layer 1 SHALL change the gate-container row and add rows for the sidecar and the prep step, each with what a hostile diff reaches (design.md Threat model) and its gap; the orchestrator README SHALL give the build lines of the three images, the Maven cache seeding for a JDK 25 project, and the leftovers line (sidecar, network, tree volume, `specter-jdk`); `kit/playbooks/setup.md` Phase 1 SHALL gain one Toolchain row. | `spec_lint --cites` 0 FAIL (guardrails is in `cite_docs`); `python3 -B tests/docs_check.py` and `python3 -B tests/org_check.py` exit 0; the reviewer reads the rows against design.md's Threat model |
| [REQ-V320-07] | **url-shortener's G1 and G3 go green in the factory.** A factory task on `natsaros7/url-shortener`, on the `factory` profile, in container runtime and platform mode, with `gate_docker: true`, SHALL run G1 and G3 green in the gate container, and the journal SHALL show the `toolchain` event and the green gate. Negative probes from a gate row SHALL show only the run's own containers in `docker ps`, no VM socket, no box, and no VM disk from an inner `docker run --privileged`; after the run no labelled container, network or volume of it remains. No change inside url-shortener. | `docs/evals/<date>-url-shortener-gates.md` with the journal lines, the gate block and the probe transcripts; the issue comment (working rule 7) |

## Out of scope

- **G4** (cAdvisor mounts the daemon host's `/`): #735.
- **An egress allowlist for gates.** Open outbound stays until a private repo or a secret reaches a gate (the `shortcut:`).
- **The gate-only Colima profile.** Only if task 1 finds rootless failing; the maintainer creates it and a new decision in
  this spec says how the gate reaches it.
- **Other sdkman candidates** (`maven=`, `gradle=` in `.sdkmanrc`): only `java` is read; the others are ignored.
- **A JDK bump inside a task.** `.sdkmanrc` is read at the base, so a task that raises it gates on the old JDK until it
  merges; such a change lands by hand.
- **A registry mirror or image cache for the sidecar** (Q9's upgrade), and inner `docker ps` and logs dumped on red.
- **Host runtime.** It keeps the host's JDK and Docker, as today.
- **A release.** The maintainer's, not a task.

## Open decisions

None. Q1 to Q5 in design.md are the maintainer's (#728, 2026-12-20); Q6 to Q13 were decided by the planner on the
maintainer's delegation.
