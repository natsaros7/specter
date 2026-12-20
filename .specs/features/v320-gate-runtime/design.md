# v320 Gate runtime — Design

Two pieces, one spike first. **The JDK**: before the first dispatch, `prepare` resolves one sdkman java id from the
`.sdkmanrc` that covers the task's Touches at the base, and a prep container with egress installs it once into the shared
`specter-jdk` volume; box and gate mount that volume read-only and point `JAVA_HOME` at the id. **Docker for gates**: with
`gate_docker: true`, every gate run starts its own rootless DinD sidecar on its own bridge; the gate container keeps its
limits, joins the sidecar's network namespace and runs its rows on a tree volume both see at one path; everything goes on
every way out. Task 1 measures what the design leaves to measurement on `factory` before any code.

Trust: tasks 2 to 4 touch `orchestrator/*` (guarded by `orchestrator/workspace.py#GUARD_EXTRA`), the gate container
and the box (the trust layer), and `kit/playbooks/setup.md` (kit). All of them: **built by hand on deep, reviewed deep**
(working rule 3). Reserved-list items for the maintainer's story-PR merge: the sidecar's flags, the gate's network change,
the `refusal` change, the JDK mount in box and gate, the prep container's network.

## Depends on (by name, not re-specified)

| From | What this story uses | Used by |
|---|---|---|
| `orchestrator/egress.py#start` | The pattern for a labelled per-run network and container: create, wait for ready, remove on any failure | task 4 |
| `orchestrator/core.py#_box_kill` | Kill by name and confirm gone; the sidecar's teardown | task 4 |
| `orchestrator/core.py#box_cmd` | The box's docker argv; gains the JDK mount | task 3 |
| `orchestrator/gatebox.py#argv`, `orchestrator/gatebox.py#PREP` | The gate's docker argv and its in-container copy; gain the JDK, the sidecar network and the tree volume | tasks 3, 4 |
| `orchestrator/gatebox.py#refusal` | The container-mode docker-word check, as v310 (#733) left it | task 4 |
| `orchestrator/core.py#touches`, `orchestrator/dispatch.py#touched_paths` | A task's Touches tokens at the base | task 3 |
| `orchestrator/operations.py#by_hand` | The same token reading over a story's buildable tasks; the tip gate's union | task 3 |
| `orchestrator/prepare.py#check_gates` | The fail-closed step before any dispatch; the JDK step sits beside it | tasks 3, 4 |
| `orchestrator/operations.py#preflight` | Builds the default box image; names a missing gate image | task 2 |
| v310 (#727) | Its narrowed `refusal`, `.specs/kit` link and recipe at `tests/live/factory/README.md` | all |
| #736 | The installer's pre-commit hook no longer blocks a factory sandbox at an older base | task 5 |

## Approach

| Piece | Where | REQs |
|---|---|---|
| Spike | `factory` VM, by hand; `docs/evals/` | [REQ-V320-01] |
| Images | `orchestrator/container/Dockerfile`: stages `toolchain`, `box` (today's), `gate`; `preflight` builds `--target box` | [REQ-V320-03], [REQ-V320-04] |
| Which JDK | `toolchain.jdk` (new `orchestrator/toolchain.py`); `prepare` and `tip_run` call it | [REQ-V320-02] |
| Prep step and mounts | `toolchain.install`; `box_cmd`, `gatebox.argv` | [REQ-V320-03] |
| Sidecar | `orchestrator/gatebox.py` (a context manager), both callers; `gate_docker` in `load_config` | [REQ-V320-04] |
| Refusal | `gatebox.gates` and `refusal` take the key | [REQ-V320-05] |
| Docs | `docs/guardrails.md`, `orchestrator/README.md`, `docs/factory-config.md`, `kit/playbooks/setup.md` | [REQ-V320-06] |
| Live proof | url-shortener, `factory`, platform mode | [REQ-V320-07] |

```mermaid
sequenceDiagram
  participant O as orchestrator (Mac)
  participant P as prep container (default bridge)
  participant B as agent box (--internal net, relay)
  participant S as sidecar (rootless dockerd, per-run bridge)
  participant G as gate container (netns of S)
  O->>O: toolchain.jdk(base worktree, Touches) -> 25.0.4-tem
  O->>P: sdk install java 25.0.4-tem into specter-jdk (miss only)
  O->>B: dispatch, specter-jdk:ro, JAVA_HOME
  O->>S: network create, tree volume, docker run (gate_docker)
  O->>G: docker run --network container:S, DOCKER_HOST=tcp://127.0.0.1:2375, specter-jdk:ro
  G->>S: Testcontainers, docker build, compose up
  O->>S: kill + confirm, volume rm, network rm (every way out)
```

### The spike ([REQ-V320-01], Q4)

By hand on `factory` (Colima profile, up only for the spike, then stopped; working rule 18), against url-shortener at its
current head checked out under `~/.specter-run` (a path the VM sees):

1. `docker version` (engine and API), the kernel (`uname -r`), and whether `newuidmap` works in the VM.
2. Sidecar: the pinned `docker:<v>-dind-rootless`, its daemon on `tcp://127.0.0.1:2375` with TLS off. Try the smallest
   flag set first (`--security-opt seccomp=unconfined --security-opt apparmor=unconfined --security-opt
   systempaths=unconfined`, `--device /dev/fuse`, `--device /dev/net/tun`), then `--privileged` only if needed. Record the
   set that works; it is what [REQ-V320-04] uses and what the guardrails row states.
3. A gate-shaped container (the `gate` stage, `--cap-drop ALL`, `no-new-privileges`, host uid, `--network container:<sidecar>`):
   `./mvnw -B -ntp clean verify` with Testcontainers' Postgres ITs and `TESTCONTAINERS_RYUK_DISABLED=true`; then
   `scripts/stack-up.sh local && scripts/smoke.sh; scripts/stack-down.sh` with the tree on a volume at the same path in both.
   Record the ownership recipe that lets the gate's uid write and the daemon read (the design's default: a one-shot
   `chmod 1777` of the fresh volume by a root container with `--cap-drop ALL`, `--network none`).
4. Two such pairs at once: no port or name clash, both green.
5. The prep step: `specter-toolchain` installing `25.0.4-tem` into a fresh `specter-jdk` (miss), again (hit), and two at
   once on an empty volume (the lock holds, both see a complete JDK).
6. Times (sidecar ready, pulls, `docker build`, G1, G3, prep miss and hit), peak memory of sidecar plus gate, the number
   of image pulls per run (against Docker Hub's anonymous limit), and from the gate: `curl` to the VM's gateway and to
   `host.lima.internal` (record what answers; no fix in this story, Q3).
7. Clean-up: nothing labelled remains; Colima `factory` stopped.

If step 2 fails with every flag set, stop: the maintainer creates the gate-only profile (Q4) and a new decision here says
how the gate reaches it. Tasks 2 to 5 wait.

### Measured (task 1 fills this)

| What | Value |
|---|---|
| Sidecar flags, `docker:<v>-dind-rootless` tag | not measured, task 1 |
| Docker CLI and compose plugin sources and tags | not measured, task 1 |
| Tree volume ownership recipe | not measured, task 1 |
| Sidecar ready, pulls, build, G1, G3 (s) | not measured, task 1 |
| Prep miss and hit (s); two installs at once | not measured, task 1 |
| Peak memory (sidecar plus gate); pulls per run | not measured, task 1 |
| What the gate reaches: VM gateway, `host.lima.internal` | not measured, task 1 |

### Images ([REQ-V320-03], [REQ-V320-04], Q8)

`orchestrator/container/Dockerfile` gets three stages in this order, so `--target` names each and nothing else changes for
the box:

- `toolchain`: `FROM ubuntu:24.04` (pinned like the box's base), `curl ca-certificates zip unzip tar bash`, sdkman
  installed at `/opt/sdkman` with `sdkman_auto_answer=true` and `sdkman_selfupdate_feature=false`. Tag
  `specter-toolchain:0.1`.
- `box`: today's content, unchanged. Tag `specter-box:0.2`. `orchestrator/operations.py#preflight` builds it with
  `--target box` (the default target is the last stage).
- `gate`: `FROM box`, the docker CLI and the compose plugin copied from pinned images (task 1 names them), and
  `/gates-tree`. Tag `specter-gate:0.2`; the run config sets `gate_image` to it.

The prep step halts `infra` naming `docker build --target toolchain -t specter-toolchain:0.1 orchestrator/container` when
the image is missing; `preflight` keeps naming a missing gate image and never builds it (v260 Q1 b). The README's build
step lists all three lines.

### Which JDK ([REQ-V320-02], Q6, Q7)

`toolchain.jdk(base_wt, paths)` returns `(id, source)` or `(None, None)`; about 25 lines, no I/O but reads
under `base_wt`:

- For each path (a Touches token with any `#symbol` cut; absolute, `..` and empty tokens skipped), walk its directory
  and each parent up to the root, take the first `.sdkmanrc` that is a regular file (`os.lstat`, never followed). No paths:
  the root's. Paths with no file above them add nothing.
- Parse: blank and `#` lines skipped; each other line `key=value`; exactly one `java=` line whose value matches
  `[0-9][0-9A-Za-z._-]*-[a-z]+`; other keys ignored. Anything else halts `decision` (cause environment) with the file and
  the line.
- Two or more distinct ids halt `decision` (cause environment) naming each file and its id: one gate run has one
  `JAVA_HOME`.
- No file found: `(None, None)`; the caller journals `toolchain` with `jdk: "image"`.

Callers: `prepare` (after `check_gates`, container runtime only), with `touched_paths()`; `tip_run`, with the union of the
story's buildable tasks' Touches read from the default branch's `design.md` and `tasks.md`, the reading
`orchestrator/operations.py#by_hand` does (no design there: no paths, so the root's file).

### Prep step and mounts ([REQ-V320-03], Q8, Q10)

`toolchain.install(ident, env)` returns `(hit, seconds)`; about 20 lines:

```
docker run --rm --name specter-<run>-toolchain --cap-drop ALL --security-opt no-new-privileges
  --memory 1g --pids-limit 256 -v specter-jdk:/opt/sdkman/candidates/java specter-toolchain:0.1
  bash -c '<script>' bash <id>
```

No `--network`: the default bridge, which has outbound and is not the box's `--internal` network. The script (a constant)
takes the id as `$1`: with `C=/opt/sdkman/candidates/java` (the volume is sdkman's java candidates dir, so an install
lands at the volume's `/<id>/`), `flock $C/.lock`, then a hit when `$C/$1/.specter-ok` exists, else remove any partial
`$C/$1`, `sdk install java "$1"`, `touch $C/$1/.specter-ok` last (sdkman's own `current` link there is unused). It prints `hit` or `miss`. A non-zero exit halts `infra` with its last output line quoted (`escalation.clean`).
Root inside the container owns the volume; `--cap-drop ALL` still lets it write what it owns.

Mounts, only when an id is resolved:

- `orchestrator/core.py#box_cmd`: `-v specter-jdk:/opt/specter-jdk:ro`, `-e JAVA_HOME=/opt/specter-jdk/<id>`, and the
  runner command wrapped `sh -c 'PATH="$JAVA_HOME/bin:$PATH"; export PATH; exec "$@"' sh ...` inside `timeout`, so `java`
  on `PATH` matches without knowing the image's `PATH`. The box dict carries `jdk` from `orchestrator/dispatch.py#box`;
  a station that resolved none (the spec station) passes none.
- `orchestrator/gatebox.py#argv` gains `jdk=None`: the same mount and `JAVA_HOME`; `PREP` starts with
  `PATH="${JAVA_HOME:+$JAVA_HOME/bin:}$PATH"`, harmless when the image's own `JAVA_HOME` is set.

### Sidecar ([REQ-V320-04], Q2, Q3, Q13)

`gatebox.sidecar(name, cfg, env)` (new), a context manager used only when `cfg["gate_docker"]`; it yields the
gate's extra argv. About 40 lines. For gate container `<name>`:

| Object | Name | Made by |
|---|---|---|
| Network | `<name>-net` | `docker network create --label specter-run=<run>` (a normal bridge, not `--internal`, not `bridge`) |
| Tree volume | `<name>-tree` | `docker volume create --label ...`, then task 1's ownership recipe |
| Sidecar | `<name>-docker` | `docker run -d --rm --init --name ... --label ... --network <name>-net <task 1's flags> --memory <box_memory> --cpus <gate_cpus> --pids-limit 4096 -v <name>-tree:/gates-tree <DIND> --host=tcp://127.0.0.1:2375 --tls=false` |

Ready when `docker exec <name>-docker docker -H tcp://127.0.0.1:2375 info` exits 0, polled for `SIDECAR_WAIT_S` (a
constant, 60 until task 1 measures). The gate's extra argv replaces `--network none` with `--network container:<name>-docker`
and adds `-e DOCKER_HOST=tcp://127.0.0.1:2375 -e TESTCONTAINERS_RYUK_DISABLED=true -e GATES_TREE=/gates-tree/t -v
<name>-tree:/gates-tree`. `PREP` copies into `${GATES_TREE:-$HOME/gates-tree}`: the rows run on the volume, so compose's
`../edge/nginx.conf` resolves to the same path in the daemon. Ryuk is off because the whole daemon goes with the run.

Teardown (the context manager's exit, also on SystemExit from SIGTERM): `_box_kill(<name>-docker)` with confirm (`--rm`
removes its anonymous storage volume), then `docker volume rm <name>-tree`, then `docker network rm <name>-net`. Every
failure is collected; any failure raises `RuntimeError` naming the leftovers and `docker rm -f <name>-docker; docker volume
rm <name>-tree; docker network rm <name>-net`, which both callers already turn into an `infra` halt. A create that fails
because the name exists (`docker volume create` succeeds on an existing name, so the start first requires `docker volume
inspect <name>-tree` to fail) fails the start the same way: nothing left over poses as this run's. The start removes what it
made on any failure, as `egress.start` does.

Callers: `orchestrator/gaterun.py#Gates` (`gate_container`) and `orchestrator/operations.py#tip_run` wrap their
`gatebox.run` in `with gatebox.sidecar(...) as extra:` and pass `extra` to `argv`; with the key off the context yields
nothing and argv is today's.

`shortcut: open outbound for gates, upgrade to an allowlist when a private repo or a secret reaches the gate`, on
`sidecar`. `shortcut: the sidecar's storage is not size-capped and lives on the VM disk, upgrade to a capped volume when a
gate fills it`, beside it.

### Refusal ([REQ-V320-05], Q12)

`gates(text, container, guarded, docker=False)` and `refusal(..., docker=False)`: in container mode with `docker`, every
row is parsed (`_segments`; a ValueError refuses with "cannot parse") and nothing else is checked; without it, v310's
loop runs as is. Callers pass `cfg["gate_docker"]`: `orchestrator/prepare.py#check_gates` and
`orchestrator/operations.py#tip_run`. The check was a fast "this row will fail here" message, never the trust boundary
(indirection always got past it); with Docker in the gate its reason is gone, and its glued-flag gap with it.

### `gate_docker` (Q2)

`orchestrator/core.py#load_config`: `gate_docker` in the known keys, a bool (default `false`); on with `runtime` other
than `container`, or without `gate_image`, exits 2 naming the key. `docs/factory-config.md` row (G4's docs check).

### Threat model ([REQ-V320-06])

What agent-written code in the gate reaches, per design:

| | Today | `gate_docker` off, after v320 | `gate_docker` on |
|---|---|---|---|
| Network | none | none | outbound from `<name>-net`: the internet and whatever the VM routes (its gateway, `host.lima.internal`, the Mac's LAN; task 1 records what answers) |
| A Docker daemon | none | none | the sidecar's, fully: any inner container, inner `--privileged` included, inside rootlesskit's user namespace (the sidecar's uid 1000) |
| Files | the export copy, the base and the gates' Maven cache read-only | plus `specter-jdk` read-only | plus the tree volume (its own) |
| VM root | a container escape from a capless, network-less container | the same | one more hop: an escape from the sidecar (a kernel or user-namespace bug; with `--privileged`, if task 1 needs it, a local privilege escalation from uid 1000 in a privileged container) |
| Box tokens, the VM socket, other runs, `~/.specter-run` beyond the read-only mounts | no | no | no: the VM socket is never mounted or on TCP, boxes sit on their own `--internal` networks, other runs on their own bridges; task 5 probes it |
| Resources | memory, CPU, pids; output and export caps | the same | the sidecar has memory, CPU and pids limits; its disk is not capped (shortcut) |

The prep step runs no repo code: its one input is an id from the base's `.sdkmanrc` (trusted, the base sha), validated
and passed as an argument. What it installs is downloaded through sdkman from the vendor; every later box and gate runs
it. That is the trust the box image's own JDK has today (a pulled base image); sdkman's checksum coverage is not measured.
A hostile diff cannot change the JDK for its own gates: `.sdkmanrc` is read at the base.

`docs/guardrails.md` layer 1: the row "Gates run in a second container" names both modes and the sidecar's network; new
rows "Each gate run gets its own rootless Docker daemon (`gate_docker`)" (Where: `gatebox.sidecar`;
Proven by: G6 and live task 5; Gap: open outbound and uncapped disk, by their `shortcut:` symbols) and "The JDK is
installed by the orchestrator's prep step and mounted read-only" (Where: `toolchain.install`,
`orchestrator/core.py#box_cmd`; Gap: the volume is shared across runs and trusted as downloaded); the row "Box mounts the
run's folders" adds `specter-jdk` read-only.

## Decisions

### Q1 Where does a project's JDK come from?
The maintainer decided at 21:00Z on #728, replacing item 5 of the 20:45Z comment and the ADR draft's Decision 1.
- a: The `.sdkmanrc` of the app the task touches, installed by an orchestrator prep step with egress into a cached `specter-jdk` volume, mounted read-only in box and gate with `JAVA_HOME` — no image per project; one small module and a prep image; the agent never gets download egress.
- b: A derived image per JDK (`ARG JDK_IMAGE`, `specter-box:0.2-jdk25`) pinned in the project's config — no orchestrator code; a hand-built image per project, drifting from the repo's own pin.
- c: sdkman in the box image, `sdk env install` in the box — one image; the box needs download egress.
- recommended: a
- decided: a 2026-12-20 maintainer (#728, 21:00Z)

### Q2 How do gates get Docker?
A hostile diff controls the Dockerfile, the compose file, the tests and the scripts, so each option is judged as if it
were malicious.
- a: A per-run rootless DinD sidecar (`docker:dind-rootless`), opt-in per project (`gate_docker: true`), the gate keeping `--cap-drop ALL` and joining its network namespace — the diff reaches its own daemon and outbound; full isolation between runs; a fresh daemon costs pulls and builds every run.
- b: The VM's socket in the gate container — fastest; VM root: every box's token through `docker inspect`, the images later runs start from, a writable `~/.specter-run` and from there the Mac; one shared `-p url-shortener` and port 8080 across runs.
- c: A host-side step for stack gates — fast; the Mac user's shell, Keychain prompts and every repo; inverts the host-mode guard.
- recommended: a
- decided: a 2026-12-20 maintainer (#728, 20:45Z)

### Q3 What outbound does the gate's network get?
Pulls and the Maven download inside `docker build` need it; Maven ignores `HTTPS_PROXY`, so the box's CONNECT relay cannot serve it.
- a: Open outbound from the per-run bridge for now, marked `shortcut: open outbound for gates, upgrade to an allowlist when a private repo or a secret reaches the gate` — works today; a hostile diff can send what it reads (a public repo's code) anywhere and probe what the VM routes to (the Mac, its LAN).
- b: An allowlist before the first run — tighter; a filtering proxy that Maven inside `docker build` would bypass anyway.
- recommended: a
- decided: a 2026-12-20 maintainer (#728, 20:45Z)

### Q4 What if rootless DinD fails on `factory`?
- a: A separate gate-only Colima profile, created by the maintainer, runs rootful DinD; never a silent rootful fallback on `factory` — VM root there reaches only gate runs; a second VM and a design delta for reaching it.
- b: Rootful DinD on `factory` — no new VM; a hostile diff reaches VM root in a few commands, so it equals Q2 b.
- recommended: a
- decided: a 2026-12-20 maintainer (#728, 20:45Z)

### Q5 Which gates are in scope?
- a: G1 and G3; G4 (cAdvisor mounts the daemon host's `/`, `/var/run`, `/var/lib/docker`) follows in #735 — matches #728's Done when; G4 stays red in the container runtime meanwhile.
- b: G1, G3 and G4 — complete; blocks on what cAdvisor needs under rootless.
- recommended: a
- decided: a 2026-12-20 maintainer (#728, 20:45Z)

### Q6 Which `.sdkmanrc` covers a task?
The task's Touches name the app it changes; a monorepo can pin a JDK per service.
- a: The nearest `.sdkmanrc` at or above each Touches path, up to the root, read in the base worktree; no Touches means the root's; distinct ids halt; none found keeps the image's JDK, journaled — follows the repo's own layout; one rule for box, gate and tip; acme-shop (no file) runs as today.
- b: The root's `.sdkmanrc` only — simplest; a per-service pin is never read.
- c: A profile key naming the JDK — explicit; a second source of truth beside `.sdkmanrc`.
- d: No file halts too — never the image's JDK; every repo without one (acme-shop, specter) stops working.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

### Q7 What does a malformed `.sdkmanrc` or an unknown JDK do?
- a: A malformed file (no or two `java=` lines, an id outside the pattern) halts `decision` naming the file; an id sdkman does not know fails the prep step, which halts `infra` quoting sdkman's line — always a named cause; never JDK 21.
- b: Warn and keep the image's JDK — the run goes on and fails later on `--release 25`, the silent fallback the maintainer ruled out.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

### Q8 What runs the prep step?
- a: sdkman in a small `toolchain` stage (`curl`, `zip`, `unzip`, `tar`, `bash`) — reads `.sdkmanrc` ids as written, every vendor (`tem`, `zulu`, `amzn`, ...); one more image and sdkman's broker as a dependency.
- b: A direct Adoptium download — fewer moving parts; Temurin only, and a mapping from `25.0.4-tem` to Adoptium's build number that we would write and keep.
- c: sdkman installed into the box image — one image; the box image grows and every box carries a downloader.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

### Q9 How does a fresh sidecar get the gates' images (about 2 GB for url-shortener's G1 and G3)?
- a: Pull per gate run — full isolation, no code; slower every run and exposed to Docker Hub's anonymous pull limit (task 1 counts pulls); marked `shortcut: gate images pulled per run, upgrade to a pull-through registry mirror when pulls pass a quarter of a gate run or hit the rate limit`.
- b: The prep step fills a `docker save` cache that the sidecar loads — isolation kept; needs an image list per project (a config key) and a load per run.
- c: Keep the sidecar's storage across runs — fastest; a hostile diff's `docker tag` poisons the next run's gates.
- d: A pull-through registry mirror now — fast after the first pull; a long-lived container, its network and its volume before anyone measured the need.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

### Q10 How is the JDK cache laid out and shared?
- a: One `specter-jdk` volume, `/<sdkman id>/` per JDK, the key being the id (the VM fixes the architecture), `.specter-ok` written last, every install under `flock` in the volume; cleared with `docker volume rm specter-jdk` while no run is up — a hit costs one short container; two runs never see half a JDK.
- b: One volume per id (`specter-jdk-<id>`) — a fixed `JAVA_HOME`; many volumes, and the maintainer named one.
- c: No cache, download per run — no state; egress and minutes on every run.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

### Q11 Where do setup and the profile record the toolchain?
- a: One Phase 1 scan row in `kit/playbooks/setup.md` (look for `.sdkmanrc`; a Java build without one is a Facts finding with its open question); no template or profile key — `.sdkmanrc` stays the one source of truth.
- b: A `toolchain:` profile key the orchestrator reads — visible in the profile; two sources that can disagree.
- c: Nothing — no change; a repo without `.sdkmanrc` is found only when its gates fail.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

### Q12 Does the docker-word refusal still apply with `gate_docker` on (#728, 20:41Z)?
- a: With the key on, only an unparseable row is refused; with it off, v310's rule stays with its glued-flag gap, which can only turn a gate red — removes a refusal that would block legitimate rows; no new parsing.
- b: Also tighten the off case to whole flag tokens — closes a harmless gap; `--docker=1` style false refusals, and code for no defect seen.
- c: Keep refusing docker rows with the key on — a red pre-dispatch stop on every row that uses the Docker the key turned on.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

### Q13 How long does a sidecar live?
- a: One per gate run (each task round, the story tip), up and down inside the gate call — a fresh daemon per verdict, no state between rounds, one code path for both callers; pulls and builds repeat per round.
- b: One per task run, reused across rounds — faster fix rounds; a stack or image left by round 1 can make round 2 green, and teardown moves to `run_task`'s `finally`.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

## Choices made here

| Choice | Why |
|---|---|
| Names `<gate name>-docker`, `-net`, `-tree` | Derived from the gate container's existing name: one prefix to find and remove per run |
| `specter-toolchain:0.1`, `specter-gate:0.2` | `gate` is the box plus a docker client, so it carries the box's version |
| `gate_docker` needs `gate_image` | The box image has no docker CLI; without the check the first gate fails as `docker: not found` |
| The PATH shim in the box, `PREP` in the gate | Neither needs the image's `PATH`; a custom `box_image` keeps working |
| JDK for the story tip from the union of Touches | One rule; a repo with one `.sdkmanrc` gets it whatever the tasks touch |
| No inner `docker ps` dump on red | The rows' own output says what failed; add it when a red gate cannot be read without it |
| Sidecar limits = the gate's | One knob; task 1's peak memory says whether `box_memory` must rise in the run config |
| No new config key for images, volume or the sidecar tag | Constants beside `GATE_M2`; a key when a second project needs another value |

## Trade-offs

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **`.sdkmanrc` prep step plus a rootless sidecar per gate run** | The repo's own JDK pin; Docker gates without VM root; runs isolated from each other | One prep image, one module, a sidecar lifecycle; pulls and builds per gate run; open outbound | `toolchain` event per run; sidecar, network and volume labelled `specter-run=<id>`; `docker exec` into a live sidecar; rollback: `gate_docker` off, or no `.sdkmanrc` | — |
| Do nothing | No work | url-shortener and every Java 25 or Testcontainers repo cannot run in the factory | — | #728 |
| Derived image per JDK | No code | An image per project, drift from `.sdkmanrc` | — | Q1 b |
| VM socket | Fastest | VM root for a hostile diff | — | Q2 b |
| Host-side stack gate | Fast | The Mac user | — | Q2 c |
| Persistent sidecar storage | Fast pulls | Poisoned tags across runs | — | Q9 c |

**Fit:** v1 (#686): the factory must build the system-design POCs on their own repos; url-shortener is the first.
Verdict: must (the maintainer, 2026-12-20).

**Reversibility and future look:** two-way doors. `gate_docker` off restores today's gate byte for byte; a repo without
`.sdkmanrc` runs on the image's JDK. An allowlist (Q3), a registry mirror (Q9) and G4 (#735) build on the per-run network
and sidecar without changing them.

## Tests

- G6, `toolchain.jdk` (pure): nearest wins; root covers nested; two ids halt naming both; malformed, second `java=`, bad
  id and a symlinked `.sdkmanrc` halt; none gives `(None, None)`; no paths reads the root; `#symbol` and `..` tokens.
- G6, fake docker: the prep argv (no `--network`, the volume rw, the id its own argv item, the image); a failed prep halts
  `infra` quoting its last line; `toolchain` journaled with id, source, hit, seconds, or `jdk: "image"`; box and gate argv
  carry the `:ro` mount, `JAVA_HOME` and the PATH shim only with an id.
- G6, fake docker, `gate_docker`: network, volume and sidecar argv; the gate argv on (no `--network none`; the env and
  volume) and identical to today's off; teardown order on green, red, timeout and SIGTERM; a running sidecar after kill,
  an existing name, a daemon never ready and a failed volume removal each halt `infra` naming the by-hand line; the tip
  gate uses the same context.
- G6, `refusal`: `docker run x` and `sh -c 'docker ps'` pass on, refused off; unparseable refused both; host unchanged.
- G6, `load_config`: `gate_docker` in host runtime and without `gate_image` exits 2; a non-bool exits 2.
- G6, `preflight`: the default box build carries `--target box`.
- G4: `docs/factory-config.md` row, `spec_lint --cites` on guardrails and this spec, `org_check.py`.
- Live: task 1 (spike) and task 5 (url-shortener, probes).

## Rollout / rollback

Specter only; the orchestrator is not installed into projects. Projects get one setup row on upgrade. The operator builds
`specter-toolchain:0.1` and `specter-gate:0.2`, seeds `specter-acme-m2` and `specter-box-m2` with the JDK 25 project's
dependencies (README), and sets `gate_image` and `gate_docker: true` in that project's run config. `specter-jdk` is made on
first use. Rollback: `gate_docker` off (or unset) and revert the task PR; a repo's `.sdkmanrc` removed returns it to the
image's JDK.

## Spec and doc impact

`docs/guardrails.md` (layer 1 rows), `docs/factory-config.md` (`gate_docker`), `orchestrator/README.md` (Container
runtime: build lines, seeding, leftovers), `kit/playbooks/setup.md` (one row), `CHANGELOG.md` (task 5; the setup row under
"Kit, installed on upgrade"). No `domains/` file. `docs/overview/` refreshes with the maintainer's release.

## Tasks

Order: 1, 2, 3, 4, 5. The full task text is in tasks.md.

### Task 1
- **Touches:** `docs/evals/` (the spike report), `.specs/features/v320-gate-runtime/design.md` (Measured; the flags and
  tags in Sidecar and Images).

### Task 2
- **Touches:** `orchestrator/container/Dockerfile` (stages), `orchestrator/operations.py` (`preflight`: `--target box`),
  `orchestrator/README.md` (build lines), `orchestrator/tests/` (the preflight case).

### Task 3
- **Touches:** new `orchestrator/toolchain.py`, `orchestrator/prepare.py` (`prepare`), `orchestrator/dispatch.py` (`box`),
  `orchestrator/core.py` (`box_cmd`), `orchestrator/gatebox.py` (`argv`, `PREP`), `orchestrator/gaterun.py`
  (`gate_container`), `orchestrator/operations.py` (`tip_run`), `orchestrator/tests/`, `docs/guardrails.md`,
  `orchestrator/README.md`, `kit/playbooks/setup.md`.

### Task 4
- **Touches:** `orchestrator/core.py` (`load_config`), `orchestrator/gatebox.py` (`sidecar`, `argv`, `PREP`, `gates`,
  `refusal`), `orchestrator/gaterun.py` (`gate_container`), `orchestrator/operations.py` (`tip_run`),
  `orchestrator/prepare.py` (`check_gates`), `docs/factory-config.md`, `docs/guardrails.md`, `orchestrator/README.md`,
  `orchestrator/tests/`.

### Task 5
- **Touches:** `docs/evals/` (the url-shortener report), `CHANGELOG.md`.
