# v320 Gate runtime: the JDK from `.sdkmanrc`, and Docker for gates in a rootless sidecar — Requirements

Status: Proposed 2026-12-20 (Q1 to Q5 decided by the maintainer, #728; Q6 to Q14 decided by the planner on the maintainer's
delegation; see design.md Decisions; review 1 fixes on top of `cfbdea2`)
Tracker: #728 (container runtime: per-project JDK and Docker for gates). Part of v1 (#686). G4's observability stack is
#735, after this story.
Story branch `story/gate-runtime/integration`, cut from `main` once v310 (#727) has merged; #736 lands first.
Size L: one live spike, a second Dockerfile (two stages), one small module (`orchestrator/toolchain.py`), a sidecar in
`orchestrator/gatebox.py` wired into its two callers, one config key, one guard glob, one setup row, and the threat model.
url-shortener's own setup PR, and G4 out of its first Gate/Command table at the first run's base, are preconditions, not tasks here.

## In short

| | Today (`b9d9893`) | After v320 |
|---|---|---|
| The JDK in the box and the gate | `specter-box:0.2`'s JDK 21, for every project | the `java=` of the `.sdkmanrc` that covers the task's Touches, read at the base, installed once by an orchestrator prep step into the `specter-jdk` volume and mounted read-only; no `.sdkmanrc` keeps the image's JDK, journaled as a warning; a diff that touches an `.sdkmanrc` is guarded |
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
- **The maintainer chose `.sdkmanrc`, provisioned by specter** (#728, 21:00Z, replacing item 5 of 20:45Z; corrected in
  #728's latest comment). The decision is the maintainer's line, "use an sdkman file when needed per app. so specter should
  do that automatically based on the specs", plus the option picked: an orchestrator prep step with egress reads the
  app's `.sdkmanrc` and installs that JDK into a cached `specter-jdk` volume, mounted read-only in the box and the gate, so
  the agent never gets the download egress. What a missing or mismatched file does is the planner's choice on the
  maintainer's delegation (design.md Q6, Q7, Q11).
- **The specs already name the app a task touches.** `orchestrator/core.py#touches` returns a task's `- **Touches:**`
  bullet and `orchestrator/dispatch.py#touched_paths` its backticked tokens, read at the base sha
  (`orchestrator/workspace.py#at_base`). A task's base worktree exists before any dispatch
  (`orchestrator/prepare.py#setup`), and `orchestrator/prepare.py#check_gates` already fails closed there.
- **Nothing guards `.sdkmanrc` today.** It is in neither `orchestrator/workspace.py#GUARD_EXTRA` nor `kit/scripts/tiers.py#GUARDED`.
  A task that edits it would merge at the bar into `orch/<f>/integration`, and the next task's base (the sandbox `HEAD`,
  `orchestrator/prepare.py#setup`) would carry an id the prep step downloads and every later box and gate runs.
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
  only the default box image and names a missing gate image without building it. `orchestrator/core.py#_box_kill`'s
  confirm accepts a stopped container (`--rm` removes it later, asynchronously), and
  `orchestrator/operations.py#cleanup` removes an ended run's `specter-<run>-*` containers (`rm -f`, which leaves anonymous
  volumes) and networks, but no volumes. The untargeted build `docker build -t specter-box:0.2 orchestrator/container`
  is written in the orchestrator README and in the factory recipe, so the box's Dockerfile must keep building the box.
- **url-shortener is not set up for specter yet.** At `f16df91` it has no `.specs/`: no `spec-rules.md`, so
  `orchestrator/prepare.py#check_gates` would halt "no Gate/Command table", and no story with a ready task
  (`orchestrator/core.py#preconditions`). Its `CLAUDE.md` lists G4 as active; a G4 row in the Gates table would run in a
  round whose scope includes it, and always at the story tip, and be red under Q5. url-shortener's setup PR keeps G4 (it
  passes on the host today); unless #735 has landed, the PR that prepares the first run moves G4 below the table with #735
  as the reason. `kit/scripts/gates.py#gate_rows` reads only the `#`, `Gate`, `Command` and `Runs on` cells, so a Status cell saying disabled is ignored and the row runs; a row with no code span (url-shortener's `CLAUDE.md` G2, "added in the v3 plan") raises ValueError and makes `gates.py` exit 2 (and `orchestrator/prepare.py#check_gates` refuse) if copied into the table as is.
- **url-shortener's Gates rows pin host values** (its `main` at `47cd089`, `.specs/steering/spec-rules.md` §7). The first
  table holds S1 (`spec_lint.py --cites`), G1, G3 and G4. G1 sets `JAVA_HOME="$HOME/.sdkman/candidates/java/25.0.4-tem"`,
  `DOCKER_HOST="unix://$HOME/.colima/factory/docker.sock"` and `TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE=/var/run/docker.sock`
  inline; G3 and G4 set the same `DOCKER_HOST` and start with `nc -z 127.0.0.1 8080`. `gates.py` runs a row with `sh -c`,
  so an inline assignment overrides the gate container's env, and in the gate (`HOME=/tmp`) both paths do not exist. Its
  scripts call `bash`, `docker build`, `docker compose ... up -d --wait`, `curl`, `grep`, `cut`, `head`, `tail`, `tr`,
  `date`, `dirname`, `seq`, `sleep` and, for G4, `jq` (`scripts/stack-up.sh`, `smoke.sh`, `stack-down.sh`, `obs-check.sh`);
  the box image has no `nc` and no `jq`.
- **One G1 plus G3 run pulls about four Docker Hub images** into a fresh daemon: `postgres:19.0`, `eclipse-temurin:25-jdk`
  and `eclipse-temurin:25-jre` (`services/link-service/Dockerfile`), `nginx:1.31.11-alpine-slim`. Docker Hub announced an
  unauthenticated limit of 10 pulls per hour per IP from April 2025; behind a corporate NAT that IP is shared. Not
  measured: task 1.
- **Fresh JDK images lack `unzip`** (`99c898d`: the JDK 21 images "no longer ship unzip"). sdkman's installer needs
  `zip`, `unzip`, `curl` and `tar`, so the prep step needs its own small image.
- **Setup does not look for a toolchain.** `kit/playbooks/setup.md` Phase 1's scan table has no row for one; the profile
  template (`kit/templates/steering/project-profile.md`) already has a Facts table.
- **Ask 3 is answered only in this spec.** #728 asks where compose-based gates run and how their ports avoid clashes; the
  operator reads the orchestrator README, not the spec.

## User story

As the maintainer, I want a factory task on a Java 25 repo with Testcontainers and compose gates to run its gates green
in the container runtime, with the JDK chosen from the repo's own `.sdkmanrc`, so that the system-design POCs are built by
the real factory without a hand-built image or a workaround in the repo.

## Requirements

Terms: **the prep step** is `orchestrator/toolchain.py`'s install, run by the orchestrator. **A gate run** is one gate
container (a task round's, or the story tip's). **The sidecar** is that gate run's rootless DinD container.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V320-01] | **The spike decides the flags before any code.** A live spike on the `factory` profile SHALL show rootless DinD with a gate-shaped container in its network namespace (`--cap-drop ALL`, host uid): the Testcontainers Postgres ITs green, `compose up` with the tree on a shared volume at the same path and port 8080 on `127.0.0.1` answering, two such runs in parallel, and the prep step installing `25.0.4-tem` into a volume (miss, hit, two at once). It SHALL record the list in design.md The spike: the VM's rootless prerequisites, the sidecar's exact command, env and minimal flags, the API's port forward and that nothing answers on the sidecar's bridge address, the pinned sources (`docker:<v>-dind-rootless`, docker CLI, compose and buildx plugins, sdkman's version and checksum output), the tree volume's ownership recipe, the exact prep argv, times, memory per gate run against the VM's size, pulls per run with Docker Hub's `ratelimit-limit` and `ratelimit-remaining`, and what the gate reaches (the VM's gateway, the Mac's loopback and LAN listeners through `host.lima.internal`, an egress relay). If rootless DinD cannot run on `factory`, the story SHALL stop and ask the maintainer for the gate-only profile; nothing falls back to rootful. If the working set needs `--privileged` or a VM sysctl, task 1 SHALL ask the maintainer then, and task 4 waits. If pulls per run times the expected gate runs per hour exceed the limit, Q9 SHALL be decided again before task 4. | `docs/evals/<date>-gate-docker-spike.md` holds every command and its output, and the numbers; design.md's Measured section is filled from it in the same PR; each stop or ask is taken when its condition holds, and posted on #728 |
| [REQ-V320-02] | **The JDK comes from the `.sdkmanrc` that covers the task.** In container runtime, before the first dispatch, `prepare` SHALL resolve one sdkman java id: for each Touches path (a token that holds no whitespace and either contains a `/` or exists at the base root; symbols and commands are not paths), the nearest `.sdkmanrc` in its directory or above, up to the repo root, read in the base worktree (a regular file, never a link, whose resolved path is under the base worktree; a directory token starts at itself); no Touches means the root's. Distinct ids, a file without exactly one `java=` line, or an id (CR and surrounding whitespace stripped) that does not fully match `[0-9][0-9A-Za-z._-]*-[a-z]+` SHALL halt `decision` (cause environment) naming the file. No `.sdkmanrc` found SHALL keep the image's JDK and journal `toolchain` with `jdk: "image"` plus a `warning`. The story tip gate SHALL resolve from the union of its tasks' Touches the same way. `orchestrator/workspace.py#GUARD_EXTRA` SHALL hold `.sdkmanrc` and `*/.sdkmanrc`, so a diff that touches one is guarded: a JDK change is a by-hand change. | G6: nearest file wins; a root file covers a nested path; root `java=21…` plus `services/a` `java=25…`, with Touches `services/a/X.java` (`create`) and a symbol token, resolves to 25 with no halt; a directory token reads its own file; two ids halt naming both files; a malformed file, a second `java=` line, a bad id, `25-tem/../x`, a symlinked `.sdkmanrc` and one reached through a symlinked directory outside the base each halt naming the file; a CRLF file parses; no file gives `image` and a warning; no Touches reads the root; the tip's union; host runtime resolves nothing; a diff touching `.sdkmanrc` or `services/a/.sdkmanrc` is a guarded hit (the tripwire case) |
| [REQ-V320-03] | **A prep step installs it once; box and gate mount it read-only.** The prep step SHALL run `specter-toolchain:0.1` (the `toolchain` stage of a second Dockerfile, `orchestrator/container/gate.Dockerfile`: sdkman, `curl`, `zip`, `unzip`, `tar`; the box's `orchestrator/container/Dockerfile` unchanged) on the default bridge, never on the box's network, with the id as an argument, never in a shell string, bounded by a timeout after which it is killed by name and confirmed gone; it SHALL install into `specter-jdk` at `/<id>/` under a lock in the volume, with the install itself bounded by `timeout` at `W` (the prep timeout, passed next to the id) and the lock waited on for `W + 30`, so a waiter outlasts any holder by construction; the client allows `2 * W + 60`, and count a hit only when `/<id>/.specter-ok`, written last, exists. Both the task run (`prepare`) and the story tip gate (`orchestrator/operations.py#tip_run`, given the feature) SHALL install before their first box or gate. Box (`orchestrator/core.py#box_cmd`) and gate (`orchestrator/gatebox.py#argv`) SHALL mount `specter-jdk` at `/opt/specter-jdk` read-only, set `JAVA_HOME=/opt/specter-jdk/<id>` and put its `bin` first on `PATH`. A failed or timed-out install, or a lock not got in time, SHALL halt `infra` with the prep output's last line quoted. The journal SHALL show `toolchain` with the id, its source file, hit or miss and seconds. | G6 (fake docker): the prep argv (image, default network, the volume rw, the id as its own argv item, `W` after it, `flock -w` and the install's `timeout`); a holder that hangs is ended and the waiter gets the lock within `W + 10`; box and gate argv mount the volume `:ro` and set `JAVA_HOME`, and carry neither without an id; a failed prep and a hung prep (killed by name, confirmed gone) halt `infra`; the tip gate installs; the `toolchain` event. Task 5's journal shows `25.0.4-tem` |
| [REQ-V320-04] | **Opt-in Docker for gates through a rootless sidecar.** `gate_docker` (default `false`) SHALL need `runtime: container` and a `gate_image`, else `load_config` exits 2 naming the key. When on, each gate run SHALL start, before its gate container and on a new labelled bridge, a sidecar from the pinned `docker:<v>-dind-rootless` with the flags task 1 recorded, under `timeout -k 10 <SIDECAR_WAIT_S + timeout_s + 40 + TEARDOWN_S>` (design.md Sidecar: never before the orchestrator's own gate timeout plus teardown) so it ends without the orchestrator, nothing from the host or VM mounted but the run's tree volume, its API reachable only on port 2375 of `127.0.0.1` in its own network namespace (the rootlesskit port forward task 1 recorded), under the gate's memory and CPU limits; and wait until that daemon answers. The gate container SHALL keep `--cap-drop ALL`, `no-new-privileges` and the host's uid, run `--network container:<sidecar>` with `DOCKER_HOST=tcp://127.0.0.1:2375` and `TESTCONTAINERS_RYUK_DISABLED=true`, and run its rows on that tree volume at the same path the sidecar sees. Both callers (`orchestrator/gaterun.py#Gates`, `orchestrator/operations.py#tip_run`) SHALL use it. On every way out (green, red, timeout, SIGTERM, an error) the sidecar SHALL be killed, and both it and the gate container confirmed removed within `TEARDOWN_S` (the sidecar, started without `--rm`, by one synchronous `docker rm -fv`; the gate container, a foreground `--rm` client, by an inspect poll until "No such container" on its timeout path; rc 0 or "No such container" counts as gone; a crashed run's stopped sidecar goes in `cleanup`'s `rm -fv`), its storage with it; only then the volume and the network removed; a leftover or a failed removal halts `infra` naming the by-hand commands (on SIGTERM too, so such a run ends `infra`, not 143). A sidecar, network or volume of that name existing before the start SHALL halt `infra`. `orchestrator/operations.py#cleanup` SHALL also remove an ended run's `specter-<run>-*` volumes and remove containers with `rm -fv`. With `gate_docker` off, the gate argv SHALL keep today's flags and mounts; `PREP` differs only by env-guarded parts that expand to today's commands when their variables are unset. | G6 (fake docker): the sidecar, network and volume argv and names, the `timeout -k` and the port forward; the gate argv with the key on (no `--network none`, the env, the volume) and with it off (today's flags and mounts, one `PREP` whose guarded parts run today's copy when unset); teardown order on green, red, timeout and SIGTERM, with no `--rm` on the sidecar, one `docker rm -fv` for it and the gate's inspect poll on its timeout path before the volume and network go, and either past `TEARDOWN_S` halting `infra`; a sidecar still running after kill, an existing name, a daemon that never answers and a failed volume removal each halt `infra`; `cleanup` lists and removes volumes and uses `rm -fv`; `load_config` refuses the key in host runtime and without `gate_image`. `docs/factory-config.md` has the row (G4) |
| [REQ-V320-05] | **The docker-word refusal goes when the gate has Docker.** With `gate_docker` on, `orchestrator/gatebox.py#refusal` in container mode SHALL refuse only a row it cannot parse; with it off, it SHALL stay as v310 left it. `gates` and `refusal` SHALL take the key from both callers (`orchestrator/prepare.py#check_gates`, `orchestrator/operations.py#tip_run`). | G6: `docker run x` and `sh -c 'docker ps'` pass with the key on and are refused with it off; an unparseable row is refused either way; host mode unchanged |
| [REQ-V320-06] | **The threat model and the operator docs say what changed.** `docs/guardrails.md` layer 1 SHALL change the gate-container row and add rows for the sidecar and the prep step, each with what a hostile diff reaches (design.md Threat model) and its gap; the orchestrator README SHALL give the build lines of the two new images, the Maven cache seeding for a JDK 25 project, one line on where stack gates run and why their ports never clash (#728 ask 3), and the leftovers line (`docker rm -fv` sidecar, network, tree volume, clearing `specter-jdk`); the kit's spec-rules template (`kit/templates/steering/spec-rules.md`), installed in every project, SHALL state in its Gates comment, naming no project, script or socket path, that a row pins a host value only when its host path exists and sources a small env script that does so (Q14; url-shortener's `scripts/gate-env.sh` is the example); `kit/playbooks/setup.md` Phase 1 SHALL gain one Toolchain row: record each `.sdkmanrc`'s `java=` id in the profile's Facts table (no new key), and flag as a finding a Java build without one, a build whose Java release (`maven.compiler.release`, `<release>`, a toolchains file) is above the `.sdkmanrc` major, or two files that disagree, or a Gates row that pins `JAVA_HOME`, `DOCKER_HOST` or `TESTCONTAINERS_*` unconditionally inline. | `spec_lint --cites` 0 FAIL (guardrails is in `cite_docs`); `python3 -B tests/docs_check.py` and `python3 -B tests/org_check.py` exit 0; the reviewer reads the rows against design.md's Threat model |
| [REQ-V320-07] | **url-shortener's G1 and G3 go green in the factory.** Once url-shortener's setup PR has merged, its rows take host values in the host-path-exists form (Q14), and, at the first run's base, there is no live G4 row: either #735 has landed, or G4 is not in the first Gate/Command table of url-shortener's `.specs/steering/spec-rules.md`; it is moved below the table with #735 as the reason, in url-shortener's PR that prepares the first run (its rule: disable with a reason, never fake green) (design.md Depends on), a factory task on `natsaros7/url-shortener`, on the `factory` profile, in container runtime and platform mode, with `gate_docker: true`, SHALL run every row of url-shortener's first Gate/Command table green in the gate container (today S1, G1 and G3), and the journal SHALL show the `toolchain` event and the green gate. Negative probes, run offline on a scratch copy of url-shortener (a local clone whose Gates table gains a probe row, never pushed), SHALL show only the run's own containers in `docker ps`, no VM socket, no box, no egress relay, and no VM disk from an inner `docker run --privileged`; after each run no labelled container, network or volume of it remains. No workaround inside url-shortener (#728 Out of scope). | `docs/evals/<date>-url-shortener-gates.md` with the journal lines, the green round's Gates block (`kit/scripts/gates.py#gate_table`'s form): a `pass` line for every row of url-shortener's first Gate/Command table at the run's base (today `- S1 …`, `- G1 …` and `- G3 …: pass (…)`); no G4 line while G4 is out of the table (`- G4 …: pass (…)` if #735 has landed); a row outside a task round's scope reads `skipped (out of scope)`; `- verdict: ready (N passed)` or `ready (N passed, S out of scope)`; rc 0 and the probe transcripts; the issue comment (working rule 7) |

## Out of scope

- **G4** (cAdvisor mounts the daemon host's `/`): #735.
- **An egress allowlist for gates.** Open outbound stays until a private repo or a secret reaches a gate (the `shortcut:`).
- **The gate-only Colima profile.** Only if task 1 finds rootless failing; the maintainer creates it and a new decision in
  this spec says how the gate reaches it.
- **Other sdkman candidates** (`maven=`, `gradle=` in `.sdkmanrc`): only `java` is read; the others are ignored.
- **A JDK bump by the factory.** `.sdkmanrc` is guarded ([REQ-V320-02]): a JDK change is a by-hand change, and it takes
  effect for the tasks whose base carries it.
- **url-shortener's setup.** Its `.specs/`, its rows in the host-path-exists form (Q14), its Gates table (before the first run, unless #735 has landed, G4 moved below
  the first Gate/Command table with #735 as the reason), and its first story are that
  repo's PR, made in that repo's session.
- **A registry mirror or image cache for the sidecar** (Q9's upgrade), and inner `docker ps` and logs dumped on red.
- **Host runtime.** It keeps the host's JDK and Docker, as today.
- **A release.** The maintainer's, not a task.

## Open decisions

None. Q1 to Q5 in design.md are the maintainer's (#728, 2026-12-20); Q6 to Q14 were decided by the planner on the
maintainer's delegation.
