# v320 Gate runtime — Design

Two pieces, one spike first. **The JDK**: before the first dispatch, `prepare` resolves one sdkman java id from the
`.sdkmanrc` that covers the task's Touches at the base, and a prep container with egress installs it once into the shared
`specter-jdk` volume; box and gate mount that volume read-only and point `JAVA_HOME` at the id; `.sdkmanrc` becomes a
guarded path. **Docker for gates**: with `gate_docker: true`, every gate run starts its own rootless DinD sidecar on its
own bridge; the gate container keeps its limits, joins the sidecar's network namespace and runs its rows on a tree volume
both see at one path; everything goes on every way out, and is bounded without the orchestrator. Task 1 measures what the
design leaves to measurement on `factory` before any code.

Trust: tasks 2 to 4 touch `orchestrator/*` (guarded by `orchestrator/workspace.py#GUARD_EXTRA`), the gate container
and the box (the trust layer), and `kit/playbooks/setup.md` (kit). All of them: **built by hand on deep, reviewed deep**
(working rule 3). Reserved-list items for the maintainer's story-PR merge: the sidecar's flags, the gate's network change,
the `refusal` change, the JDK mount in box and gate, the prep container's network, the `.sdkmanrc` guard. If task 1 needs
`--privileged` or a VM sysctl, the maintainer hears it at task 1, not only here.

## Depends on (by name, not re-specified)

| From | What this story uses | Used by |
|---|---|---|
| `orchestrator/egress.py#start` | The pattern for a labelled per-run network and container: create, wait for ready, remove on any failure | task 4 |
| `orchestrator/core.py#_box_kill` | Kill by name and confirm; gains a wait for "No such container" | tasks 3, 4 |
| `orchestrator/core.py#box_cmd` | The box's docker argv; gains the JDK mount | task 3 |
| `orchestrator/gatebox.py#argv`, `orchestrator/gatebox.py#PREP` | The gate's docker argv and its in-container copy; gain the JDK, the sidecar network and the tree volume | tasks 3, 4 |
| `orchestrator/gatebox.py#refusal` | The container-mode docker-word check, as v310 (#733) left it | task 4 |
| `orchestrator/core.py#touches`, `orchestrator/dispatch.py#touched_paths` | A task's Touches tokens at the base | task 3 |
| `orchestrator/operations.py#by_hand` | The same token reading over a story's buildable tasks; the tip gate's union | task 3 |
| `orchestrator/workspace.py#GUARD_EXTRA` | Gains `.sdkmanrc` and `*/.sdkmanrc` (fnmatch `*` crosses `/`) | task 3 |
| `orchestrator/prepare.py#check_gates` | The fail-closed step before any dispatch; the JDK step sits beside it | tasks 3, 4 |
| `orchestrator/operations.py#tip_gates`, `orchestrator/operations.py#tip_run` | The story tip gate; `tip_run` gains the feature `tip_gates` already has | tasks 3, 4 |
| `orchestrator/operations.py#cleanup` | Sweeps an ended run's `specter-<run>-*` objects; gains volumes and `rm -fv` | task 4 |
| `orchestrator/operations.py#preflight` | Names a missing gate image and never builds it; unchanged | task 2 |
| v310 (#727) | Its narrowed `refusal`, `.specs/kit` link and recipe at `tests/live/factory/README.md` | all |
| #736 (PR #739) | The spec-sync hook skips checkouts without the kit, so a factory sandbox at an older base can commit | task 5 |
| url-shortener's setup PR (that repo, its own session) | `.specs/` with a Gates table (it keeps G4, which passes on the host today) and a story `In progress` with a ready task (`orchestrator/core.py#preconditions`) | task 5 |
| url-shortener's first-run prep PR (that repo) | At the first run's base, no live G4 row: either #735 has landed, or G4 is not in the first Gate/Command table of url-shortener's `.specs/steering/spec-rules.md`; it is moved below the table with #735 as the reason, in url-shortener's PR that prepares the first run (its rule: disable with a reason, never fake green); so no round and no tip runs G4, and the Gates block has no G4 line. `kit/scripts/gates.py#gate_rows` reads only the `#`, `Gate`, `Command` and `Runs on` cells, so a Status cell saying disabled is ignored and the row runs; a row with no code span (url-shortener's `CLAUDE.md` G2, "added in the v3 plan") raises ValueError and makes `gates.py` exit 2 (and `orchestrator/prepare.py#check_gates` refuse) if copied into the table as is | task 5 |
| url-shortener's rows in the host-path-exists form (Q14) (that repo, its first-run prep PR) | G1, G3 (and G4) source `scripts/gate-env.sh`, which pins a host `JAVA_HOME` or `DOCKER_HOST` only when that path exists and the socket override only when unset; host runs unchanged, so not a workaround; that session puts it to the maintainer | task 5 |
| The factory App and labels on url-shortener | The App installed, `platform.repo` set, the `specter:*` labels made (`precheck`, `orchestrator/prepare.py`) | task 5 |

## Approach

| Piece | Where | REQs |
|---|---|---|
| Spike | `factory` VM, by hand; `docs/evals/` | [REQ-V320-01] |
| Images | new `orchestrator/container/gate.Dockerfile`: stages `toolchain` and `gate` (`FROM specter-box:0.2`); the box's Dockerfile unchanged | [REQ-V320-03], [REQ-V320-04] |
| Which JDK | `toolchain.jdk` (new `orchestrator/toolchain.py`); `prepare` and `tip_run` call it; the guard globs | [REQ-V320-02] |
| Prep step and mounts | `toolchain.install`; `box_cmd`, `gatebox.argv` | [REQ-V320-03] |
| Sidecar | `orchestrator/gatebox.py` (a context manager), both callers; `gate_docker` in `load_config`; `_box_kill`, `cleanup` | [REQ-V320-04] |
| Refusal | `gatebox.gates` and `refusal` take the key | [REQ-V320-05] |
| Docs | `docs/guardrails.md`, `orchestrator/README.md`, `docs/factory-config.md`, `kit/playbooks/setup.md` | [REQ-V320-06] |
| Live proof | url-shortener, `factory`, platform mode; probes on a scratch copy | [REQ-V320-07] |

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
  O->>S: docker rm -fv, volume rm, network rm (every way out)
```

### The spike ([REQ-V320-01], Q4, Q9)

By hand on `factory` (Colima profile, up only for the spike, then stopped; working rule 18), against url-shortener at its
current head checked out under `~/.specter-run` (a path the VM sees). Images are built from a scratch copy of design.md
Images, not committed.

1. The VM: `docker version` (engine, API), `uname -r`, memory and CPUs, cgroup v2 (`stat -fc %T /sys/fs/cgroup`),
   `kernel.apparmor_restrict_unprivileged_userns` and `user.max_user_namespaces`, whether `newuidmap` works, and
   `/etc/subuid` inside the `docker:<v>-dind-rootless` image.
2. Sidecar: try the smallest flag set first (`--security-opt seccomp=unconfined --security-opt apparmor=unconfined
   --security-opt systempaths=unconfined`, `--device /dev/fuse`, `--device /dev/net/tun`), then `--privileged` only if
   needed. Record the exact `docker run` command and env that work, including how the daemon's API is forwarded out of
   rootlesskit's child namespace (`DOCKERD_ROOTLESS_ROOTLESSKIT_FLAGS=-p 127.0.0.1:2375:2375/tcp`, TLS off) and what the
   image's entrypoint adds on its own; show from another container on the VM that nothing answers on the sidecar's
   bridge address at 2375. Check that the image's `timeout` takes `-k`. If the working set needs `--privileged` or a VM
   sysctl, post it on #728 for the maintainer now; task 4 waits for the answer.
3. A gate-shaped container (the `gate` stage, `--cap-drop ALL`, `no-new-privileges`, host uid, `--network
   container:<sidecar>`): `./mvnw -B -ntp clean verify` with Testcontainers' Postgres ITs and
   `TESTCONTAINERS_RYUK_DISABLED=true`; then `scripts/stack-up.sh local && scripts/smoke.sh; scripts/stack-down.sh` with
   the tree on a volume at the same path in both. Run url-shortener's actual G1 and G3 rows at `47cd089` first and record
   the failure (inline `JAVA_HOME` and `DOCKER_HOST` point at host paths), then the same rows in the host-path-exists form (Q14),
   in a scratch copy, passing; record which the gate needs for `TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE`: an empty value (the script
   leaves it, `${VAR+x}`) or a value, and that Testcontainers reads empty as unset. Record the docker CLI, compose and buildx plugin sources that make
   `compose up --build` and `docker build` work, and the ownership recipe that lets the gate's uid write and the daemon
   read (the design's default: a one-shot `chmod 1777` of the fresh volume by a root container with `--cap-drop ALL`,
   `--network none`). Record how long the sidecar's removal takes with its inner images (the teardown's bound).
4. Two such pairs at once: no port or name clash, both green; memory of both pairs plus two boxes against the VM's.
5. The prep step with design.md's exact prep argv (below), not a looser one: `25.0.4-tem` into a `specter-jdk` that has never existed (its owner then comes from the image)
   (miss), again (hit), and two at once on an empty volume (the lock holds, both see a complete JDK). Record sdkman's
   version and whether its install output shows a checksum check; pin the installer if a pin exists, else the
   Dockerfile's `shortcut:` stands.
6. Times (sidecar ready, pulls, `docker build`, G1, G3, prep miss and hit), peak memory per gate run (sidecar plus gate),
   the pulls per run, and Docker Hub's `ratelimit-limit` and `ratelimit-remaining` (a `HEAD` on a registry manifest)
   before and after. From the gate: start a listener on the Mac's `127.0.0.1` and one on its LAN address, then probe both
   through `host.lima.internal` and the LAN address, the VM's gateway, and an egress relay's address on the default
   bridge (record what answers; no fix in this story, Q3).
7. Clean-up: nothing labelled remains; Colima `factory` stopped.

**Stop rules.** Step 2 fails with every flag set: stop; the maintainer creates the gate-only profile (Q4) and a new
decision here says how the gate reaches it; tasks 2 to 5 wait. Pulls per run times the expected gate runs per hour
exceed `ratelimit-limit`: Q9 is decided again (b or d) before task 4.

### Measured (task 1 fills this)

| What | Value |
|---|---|
| VM: engine, kernel, memory, cgroup v2, userns sysctls, subuid | not measured, task 1 |
| Sidecar command, env, flags; `docker:<v>-dind-rootless` tag; `timeout -k` | not measured, task 1 |
| API forward; nothing on the bridge address at 2375 | not measured, task 1 |
| Docker CLI, compose and buildx plugin sources and tags | not measured, task 1 |
| Tree volume ownership recipe; sidecar removal time | not measured, task 1 |
| Sidecar ready, pulls, build, G1, G3 (s) | not measured, task 1 |
| Prep miss and hit (s); two installs at once; sdkman version and checksum output | not measured, task 1 |
| Peak memory per gate run; two pairs plus boxes against the VM | not measured, task 1 |
| Pulls per run; `ratelimit-limit` and `ratelimit-remaining` | not measured, task 1 |
| What the gate reaches: Mac loopback and LAN listeners, VM gateway, a relay | not measured, task 1 |

### Images ([REQ-V320-03], [REQ-V320-04], Q8)

`orchestrator/container/Dockerfile` (the box) stays as it is, so every untargeted `docker build -t specter-box:0.2
orchestrator/container` (the README, the factory recipe, `preflight`) still builds the box. A second file,
`orchestrator/container/gate.Dockerfile`, holds two stages, each built with `-f` and `--target`:

- `toolchain`: `FROM ubuntu:24.04` (pinned like the box's base), `curl ca-certificates zip unzip tar bash`, a non-root
  user owning `/opt/sdkman` and `/opt/sdkman/candidates/java` (the volume's mount point, created in the image so a
  fresh `specter-jdk` takes that user as owner on first mount; sdkman's installer makes `candidates/` but not `java/`),
  sdkman installed there with `sdkman_auto_answer=true` and `sdkman_selfupdate_feature=false`.
  `docker build -f orchestrator/container/gate.Dockerfile --target toolchain -t specter-toolchain:0.1 orchestrator/container`.
  The installer is pinned if task 1 finds a pin; else `shortcut: sdkman installer fetched unpinned at build time, upgrade
  to a pinned release when a rebuild changes sdkman's version`.
- `gate`: `FROM specter-box:0.2`, the docker CLI and the compose and buildx plugins copied from pinned images (task 1 names
  them), and `netcat-openbsd` (G3's `nc -z` pre-check) and `jq` (`scripts/obs-check.sh`, G4 once #735 lands). The rest of
  what url-shortener's rows and scripts call is already in the box image: `bash`, `curl`, `grep`, `cut`, `head`, `tail`,
  `tr`, `date`, `dirname`, `seq`, `sleep`, `python3` (S1); `docker build` needs buildx, `compose up --wait` the plugin. `docker build -f orchestrator/container/gate.Dockerfile --target gate -t specter-gate:0.2 orchestrator/container`,
  after the box. The run config sets `gate_image` to it. No `/gates-tree` in the image: the volume mount makes it.

The prep step halts `infra` naming the toolchain build line when the image is missing; `preflight` keeps naming a missing
gate image and never builds it (v260 Q1 b). The README's build step lists both lines after the box's.

### Which JDK ([REQ-V320-02], Q6, Q7)

`toolchain.jdk(base_wt, paths)` returns `(id, source)` or `(None, None)`; about 30 lines, reads only under `base_wt`:

- For each path token (a Touches token with any `#symbol` cut, counted only when it holds no whitespace and either
  contains a `/` or exists at the base root, so a symbol like `load_config` or a command never pulls in the root's file;
  absolute, `..` and empty tokens skipped), start at the token
  itself when it is a directory in the base worktree, else at its directory, and walk up to the root; take the first
  `.sdkmanrc` that is a regular file (`os.lstat`, never followed) and whose `realpath` is under `base_wt`'s (one reached
  through a symlinked directory that leads out halts `decision`, naming it). No paths: the root's. Paths with no file
  above them add nothing.
- Parse: CR and surrounding whitespace stripped from each line; blank and `#` lines skipped; each other line `key=value`;
  exactly one `java=` line whose value `re.fullmatch`es `[0-9][0-9A-Za-z._-]*-[a-z]+` (so no `/`, and `$C/$1` in the prep
  script never leaves its directory); other keys ignored. Anything else halts `decision` (cause environment) with the file
  and the line.
- Two or more distinct ids halt `decision` (cause environment) naming each file and its id: one gate run has one
  `JAVA_HOME`.
- No file found: `(None, None)`; the caller journals `toolchain` with `jdk: "image"` and a `warning` naming the image JDK.

Callers: `prepare` (after `check_gates`, container runtime only), with `touched_paths()`; `tip_run(s, f, tip, base)`,
with the union of the story's buildable tasks' Touches read from the default branch's `.specs/features/<f>/design.md`
and `tasks.md`, the reading `orchestrator/operations.py#by_hand` does (no design there: no paths, so the root's file).

Guard: `orchestrator/workspace.py#GUARD_EXTRA` gains `".sdkmanrc"` and `"*/.sdkmanrc"`. A task that edits a pin hands off
as `guarded-task`; a JDK change is a by-hand change, effective for the tasks whose base carries it.

### Prep step and mounts ([REQ-V320-03], Q8, Q10)

`toolchain.install(ident, name, env)` returns `(hit, seconds)`; about 25 lines. The argv, exactly:

```
docker run --rm --init --name <name> --cap-drop ALL --security-opt no-new-privileges
  --memory 1g --pids-limit 256 -v specter-jdk:/opt/sdkman/candidates/java specter-toolchain:0.1
  bash -c '<script>' bash <id> <W>
```

`<name>` is `specter-<run>-toolchain` for a task run, `specter-<run>-toolchain-tip` for the tip. No `--network`: the default
bridge, which has outbound and is not the box's `--internal` network. It runs as the image's non-root user: a fresh named
volume takes that user's ownership from the image's directory on first mount, and a non-root `tar` never tries to restore
the archive's owners, which `--cap-drop ALL` would refuse. The script (a constant) takes the id as `$1` and `W =
PREP_TIMEOUT_S` (one install's bound, a constant, 900 until task 1 measures a miss) as `$2`: with
`C=/opt/sdkman/candidates/java` (the volume is sdkman's java candidates dir, so an install lands at the volume's
`/<id>/`), `flock -w $((W + 30)) $C/.lock`, then a hit when `$C/$1/.specter-ok` exists, else remove any partial `$C/$1`,
`timeout -k 10 "$W" bash -c '. /opt/sdkman/bin/sdkman-init.sh && sdk install java "$1"' bash "$1"` (`sdk` is a shell
function, so `timeout` runs a shell; coreutils `timeout` is in `ubuntu:24.04`), and `touch $C/$1/.specter-ok` last
(sdkman's own `current` link there is unused). It prints `hit` or `miss`. By construction a holder keeps the lock at most
`W + 10` plus a remove and a `touch`, so a waiter's `-w $((W + 30))` outlasts any holder, and the client's
`subprocess.run(timeout=2 * W + 60)` covers one wait plus one install of its own. And `finally` calls `_box_kill(<name>)` with confirm, so a killed client never leaves a container holding the lock. A non-zero
exit, a timeout or the lock's `-w` running out halts `infra` with the last output line quoted (`escalation.clean`).

Mounts, only when an id is resolved:

- `orchestrator/core.py#box_cmd`: `-v specter-jdk:/opt/specter-jdk:ro`, `-e JAVA_HOME=/opt/specter-jdk/<id>`, and the
  runner command wrapped `sh -c 'PATH="$JAVA_HOME/bin:$PATH"; export PATH; exec "$@"' sh ...` inside `timeout`, so `java`
  on `PATH` matches without knowing the image's `PATH`. The box dict carries `jdk` from `orchestrator/dispatch.py#box`;
  a station that resolved none (the spec station) passes none.
- `orchestrator/gatebox.py#argv` gains `jdk=None`: the same mount and `JAVA_HOME`. `PREP` stays one string; its new parts
  are env-guarded and expand to today's commands when their variables are unset: `PATH="${JAVA_HOME:+$JAVA_HOME/bin:}$PATH"`
  first (with the image's own `JAVA_HOME`, the same directory already first), and the copy target
  `${GATES_TREE:-$HOME/gates-tree}` (Sidecar).

### Sidecar ([REQ-V320-04], Q2, Q3, Q13)

`gatebox.sidecar(name, cfg, env)` (new), a context manager used only when `cfg["gate_docker"]`; it yields the gate's
extra argv. About 50 lines. For gate container `<name>`:

| Object | Name | Made by |
|---|---|---|
| Network | `<name>-net` | `docker network create --label specter-run=<run>` (a normal bridge, not `--internal`, not `bridge`) |
| Tree volume | `<name>-tree` | `docker volume inspect` must fail first (`create` succeeds on an existing name), then `docker volume create --label ...` and task 1's ownership recipe |
| Sidecar | `<name>-docker` | `docker run -d --init --name ... --label ... --network <name>-net <task 1's flags and env, the API forward to 127.0.0.1:2375> --memory <box_memory> --cpus <gate_cpus> --pids-limit 4096 -v <name>-tree:/gates-tree --entrypoint timeout <DIND> -k 10 <SIDECAR_WAIT_S + timeout_s + 40 + TEARDOWN_S> <the image's entrypoint and task 1's daemon args>` |

The `timeout` bounds the daemon as the box's and the gate's bound theirs, so a crashed or SIGKILLed orchestrator never
leaves a daemon a hostile diff controls running with open outbound. Its bound, `SIDECAR_WAIT_S + timeout_s + 40 + TEARDOWN_S`, never fires before the
orchestrator is done with the gate run: the sidecar's clock starts up to `SIDECAR_WAIT_S` before the gate's; the gate's
own bound is `timeout -k 10 <timeout_s + 30>`, so 40 s past `timeout_s`; `TEARDOWN_S` (a constant, task 1's sidecar
removal time plus margin) covers the teardown. So a slow run, green or red, ends as the orchestrator
decides, never as a lost daemon (`Cannot connect to the Docker daemon`, which `orchestrator/gaterun.py#env_fault` would
turn into a `docker` halt). Ready when `docker exec <name>-docker docker -H
tcp://127.0.0.1:2375 info` exits 0, polled for `SIDECAR_WAIT_S` (a constant, 60 until task 1 measures). The gate's extra
argv replaces `--network none` with `--network container:<name>-docker` and adds `-e DOCKER_HOST=tcp://127.0.0.1:2375 -e
TESTCONTAINERS_RYUK_DISABLED=true -e GATES_TREE=/gates-tree/t -v <name>-tree:/gates-tree` (plus the socket override, if
task 1 finds Testcontainers needs one; Q14: rows read these from the env). `PREP` copies into
`${GATES_TREE:-$HOME/gates-tree}`: the rows run on the volume, so compose's `../edge/nginx.conf` resolves to the same path
in the daemon. Ryuk is off because the whole daemon goes with the run.

Teardown (the context manager's exit, also on SystemExit from SIGTERM), in order:

1. The gate container: a foreground `--rm` client, so a normal exit returns after Docker removed it. On its timeout path
   `orchestrator/gatebox.py#run` kills it with today's stopped-is-enough confirm, so the exit calls `_box_kill(<name>,
   gone=True)`: `orchestrator/core.py#_box_kill` gains that flag, an inspect poll at a 2 s interval, bounded by
   `TEARDOWN_S`, until "No such container" (on a normal exit the first inspect already says so).
2. The sidecar, which runs without `--rm`: one synchronous `docker rm -fv <name>-docker` under a subprocess timeout of
   `TEARDOWN_S`. It returns once the container and its anonymous storage are gone; rc 0 or "No such container" counts as
   gone. One process instead of a poll matters under the corporate scanners.
3. `docker volume rm <name>-tree`, then `docker network rm <name>-net`.

On the crash path (the orchestrator SIGKILLed), the sidecar's own `timeout` stops it and it stays, stopped, until
`orchestrator/operations.py#cleanup`'s `rm -fv` sweep removes it with its storage. Every failure is collected; any failure raises `RuntimeError` naming the
leftovers and `docker rm -fv <name>-docker; docker volume rm <name>-tree; docker network rm <name>-net`, which both
callers already turn into an `infra` halt. During SIGTERM that turns the run's end from exit 143 into an `infra` halt: a
leftover is worth the louder end, and a G6 case pins it. An existing name fails the start the same way: nothing left over
poses as this run's. The start removes what it made on any failure, as `egress.start` does.

Callers: `orchestrator/gaterun.py#Gates` (`gate_container`) and `orchestrator/operations.py#tip_run` wrap their
`gatebox.run` in `with gatebox.sidecar(...) as extra:` and pass `extra` to `argv`; with the key off the context yields
nothing and argv keeps today's flags and mounts.

`orchestrator/operations.py#cleanup` (an ended run's sweep) adds `("volume", ("volume", "ls", ...), ("volume", "rm"))` to
its list and removes containers with `rm -fv`, so a SIGKILLed run's sidecar storage and tree volume go too.
`specter-jdk` does not start with `specter-<run>-`, so it stays.

Three `shortcut:` comments on `sidecar`: `open outbound for gates, upgrade to an allowlist when a private repo or a secret
reaches the gate`; `the sidecar's storage is not size-capped and lives on the VM disk, upgrade to a capped volume when a
gate fills it`; `gate images pulled per run, upgrade to a pull-through registry mirror when pulls pass a quarter of a gate
run or hit the rate limit` (Q9).

### Refusal ([REQ-V320-05], Q12)

`gates(text, container, guarded, docker=False)` and `refusal(..., docker=False)`: in container mode with `docker`, every
row is parsed (`_segments`; a ValueError refuses with "cannot parse") and nothing else is checked; without it, v310's
loop runs as is. Callers pass `cfg["gate_docker"]`: `orchestrator/prepare.py#check_gates` and
`orchestrator/operations.py#tip_run`. The check was a fast "this row will fail here" message, never the trust boundary
(indirection always got past it); with Docker in the gate its reason is gone, and its glued-flag gap with it.
url-shortener's rows name no `docker` word, so only G6 exercises this.

### `gate_docker` (Q2)

`orchestrator/core.py#load_config`: `gate_docker` in the known keys, a bool (default `false`); on with `runtime` other
than `container`, or without `gate_image`, exits 2 naming the key. `docs/factory-config.md` row (G4's docs check).

### Operator docs ([REQ-V320-06])

The orchestrator README's Container runtime section: the two build lines; seeding `specter-box-m2` and `specter-acme-m2`
for a JDK 25 project (first the JDK installed with the prep's own argv, so `specter-toolchain` creates `specter-jdk` and its user owns it;
then `./mvnw -B dependency:go-offline` in the box image with `specter-jdk:ro` mounted and `JAVA_HOME` set, the checkout
on a path the VM sees; mounting `specter-jdk` in the box image first would create the volume root-owned and every later
prep would fail); one line for #728's ask 3: "With `gate_docker`, stack gates (compose) are plain
Gates rows run in the gate container against that gate run's own daemon; its fixed ports (8080 on `127.0.0.1`) live in the
sidecar's network namespace, so two runs, or the maintainer's own stack on the VM, never clash"; the leftovers line
(`docker ps -a`, `docker network ls`, `docker volume ls` with `--filter label=specter-run`; remove one run's by name with
`docker rm -fv`, `docker volume rm`, `docker network rm`); and `docker volume rm specter-jdk` (no run up) to clear the JDK
cache. `kit/playbooks/setup.md` Phase 1's scan table gains the Toolchain row of Q11, which also flags a Gates row that pins
`JAVA_HOME`, `DOCKER_HOST` or `TESTCONTAINERS_*` unconditionally inline; `kit/templates/steering/spec-rules.md`'s Gates
comment (installed in every project) states Q14's rule generically: a Gates row that runs both on a developer's host and in a gate container pins a host value (a JDK path, a Docker socket, a Testcontainers setting) only when that host path exists, never as an unconditional inline assignment, which overrides the container's own env; the recommended form is a small POSIX `sh` env script the row sources (`. <script> && ...`) that sets each value only when its host path exists, and an override only when it is unset (`${VAR+x}`, so an empty value counts as set). The template names no project, script or socket path; url-shortener's `scripts/gate-env.sh` is this spec's example.

### Threat model ([REQ-V320-06])

What agent-written code in the gate reaches, per design:

| | Today | `gate_docker` off, after v320 | `gate_docker` on |
|---|---|---|---|
| Network | none | none | outbound from `<name>-net`: the internet and whatever the VM routes (its gateway, `host.lima.internal`, which under Lima's user-mode networking is the Mac's loopback, and the Mac's LAN; task 1 records which listeners answer, and if they do the guardrails row names "the Mac's localhost services") |
| A Docker daemon | none | none | the sidecar's, fully: any inner container, inner `--privileged` included, inside rootlesskit's user namespace (the sidecar's uid 1000); its API only on `127.0.0.1` of the sidecar's namespace |
| Files | the export copy, the base and the gates' Maven cache read-only | plus `specter-jdk` read-only | plus the tree volume (its own) |
| VM root | a container escape from a capless, network-less container | the same | one more hop: an escape from the sidecar (a kernel or user-namespace bug; with `--privileged`, if task 1 needs it, a local privilege escalation from uid 1000 in a privileged container) |
| Box tokens, the VM socket, other runs, relays, `~/.specter-run` beyond the read-only mounts | no | no | no: the VM socket is never mounted or on TCP; boxes sit on their own `--internal` networks; relays and the prep container on the default bridge and other runs on their own bridges are cut off from `<name>-net` by Docker's inter-bridge isolation (task 1 probes a relay); task 5 probes the rest |
| Resources | memory, CPU, pids; output and export caps | the same | the sidecar has memory, CPU and pids limits and a `timeout`; its disk is not capped (shortcut) |

The prep step runs no repo code: its one input is an id from the base's `.sdkmanrc`, a guarded file, validated and passed
as an argument. What it installs is downloaded through sdkman from the vendor; every later box and gate runs it. That is
the trust the box image's own JDK has today (a pulled base image); task 1 records whether sdkman checked a checksum. A
hostile diff cannot change the JDK for its own gates (`.sdkmanrc` is read at the base) or for later tasks (it is guarded):
a JDK change is a by-hand change.

`docs/guardrails.md` layer 1: the row "Gates run in a second container" names both modes and the sidecar's network; new
rows "Each gate run gets its own rootless Docker daemon (`gate_docker`)" (Where: `gatebox.sidecar`; Proven by: G6 and live
task 5; Gap: open outbound, uncapped disk and per-run pulls, by their `shortcut:` comments) and "The JDK is installed by
the orchestrator's prep step and mounted read-only; `.sdkmanrc` is guarded" (Where: `toolchain.install`,
`orchestrator/core.py#box_cmd`, `orchestrator/workspace.py#GUARD_EXTRA`; Gap: the volume is shared across runs and trusted
as downloaded); the row "Box mounts the run's folders" adds `specter-jdk` read-only.

## Decisions

### Q1 Where does a project's JDK come from?
The maintainer decided at 21:00Z on #728, replacing item 5 of the 20:45Z comment and the ADR draft's Decision 1 (and
corrected in #728's latest comment). The decision is the maintainer's line, "use an sdkman file when needed per app. so
specter should do that automatically based on the specs", plus option a. What a missing, malformed or mismatched file
does is the planner's (Q6, Q7, Q11).
- a: An orchestrator prep step with egress reads the app's `.sdkmanrc` and installs that JDK into a cached `specter-jdk` volume, mounted read-only in the box and the gate, so the agent never gets the download egress — no image per project; one small module and a prep image.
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
- a: The nearest `.sdkmanrc` at or above each Touches path, up to the root, read in the base worktree; no Touches means the root's; distinct ids halt; none found keeps the image's JDK, journaled as `jdk: "image"` and a `warning`, because setup has already flagged a Java build without one (Q11) — follows the repo's own layout; one rule for box, gate and tip; acme-shop (no file) runs as today.
- b: The root's `.sdkmanrc` only — simplest; a per-service pin is never read.
- c: A profile key naming the JDK — explicit; a second source of truth beside `.sdkmanrc`.
- d: No file halts too — never the image's JDK; every repo without one (acme-shop, specter) stops working.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

### Q7 What does a malformed `.sdkmanrc` or an unknown JDK do?
- a: A malformed file (no or two `java=` lines, an id outside the pattern) halts `decision` naming the file; an id sdkman does not know fails the prep step, which halts `infra` quoting sdkman's line — always a named cause; never JDK 21.
- b: Warn and keep the image's JDK — the run goes on and fails later on `--release 25`, with the cause (a broken pin) hidden behind a compiler error.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

### Q8 What runs the prep step?
- a: sdkman in a small `toolchain` stage (`curl`, `zip`, `unzip`, `tar`, `bash`) — reads `.sdkmanrc` ids as written, every vendor (`tem`, `zulu`, `amzn`, ...); one more image and sdkman's broker as a dependency.
- b: A direct Adoptium download — fewer moving parts; Temurin only, and a mapping from `25.0.4-tem` to Adoptium's build number that we would write and keep.
- c: sdkman installed into the box image — one image; the box image grows and every box carries a downloader.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

### Q9 How does a fresh sidecar get the gates' images (about 2 GB for url-shortener's G1 and G3)?
- a: Pull per gate run — full isolation, no code; slower every run and exposed to Docker Hub's anonymous pull limit (task 1 counts pulls); marked `shortcut: gate images pulled per run, upgrade to a pull-through registry mirror when pulls pass a quarter of a gate run or hit the rate limit`; task 1's budget check (pulls per run times gate runs per hour against `ratelimit-limit`) reopens this before task 4 if it does not fit.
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
- a: One Phase 1 scan row in `kit/playbooks/setup.md`, playbook text only: record each `.sdkmanrc`'s `java=` id as a Facts row (no new key); flag as a finding, with its open question, a Java build without one, a build whose Java release (`maven.compiler.release`, `<release>`, a toolchains file) is above the `.sdkmanrc` major, or two files that disagree — `.sdkmanrc` stays the one source of truth; the profile shows the pin.
- b: A `toolchain:` profile key the orchestrator reads — visible in the profile; two sources that can disagree.
- c: Nothing — no change; a repo without `.sdkmanrc`, or one whose pin is below its release, is found only when its gates fail.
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

### Q14 How do Gates rows that pin host values reach the gate container's env?
url-shortener's first Gates table at `47cd089` pins host values inline: `JAVA_HOME="$HOME/.sdkman/candidates/java/25.0.4-tem"`,
`DOCKER_HOST="unix://$HOME/.colima/factory/docker.sock"`, `TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE=/var/run/docker.sock`.
`gates.py` runs each row with `sh -c`, so an inline assignment overrides the gate container's env: G1 and G3 would point
at a JDK and a socket that do not exist there (`HOME=/tmp`). v310 removed the factory's row rewriting. The url-shortener
session measured that the host's ambient values are wrong: a non-interactive shell's `JAVA_HOME` is sdkman's `current`
(17), and the maintainer's zsh sets `DOCKER_HOST` to the stopped `default` Colima profile.
- a: A row pins a host value only when that host path exists; the recommended form is a sourced script (url-shortener's `scripts/gate-env.sh`): `JAVA_HOME` to `~/.sdkman/candidates/java/<java= of .sdkmanrc>` when that directory exists, `DOCKER_HOST` to the factory Colima socket when that socket exists, `TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE` only if unset (`${VAR+x}`: unset, not empty, so the gate can export an empty value); POSIX `sh` (the gate's `sh` is dash), sourced as `. scripts/gate-env.sh`, reading `.sdkmanrc` itself and guarded as `scripts/*`. The gate container exports its own (`JAVA_HOME` from the toolchain, `DOCKER_HOST=tcp://127.0.0.1:2375`, `TESTCONTAINERS_RYUK_DISABLED=true`, the socket override's value or its absence left to task 1); the kit's spec-rules template comment recommends the form in general words (no project, script or socket path) and setup flags an unconditional inline pin; url-shortener adopts it in its first-run prep PR — in the gate neither host path exists, so the gate's env wins; on the host the result is today's, so no workaround; each repo edits its rows once.
- b: Rows read the values as `${VAR:-<host default>}` — one expansion per value; measured to break host runs: the ambient `JAVA_HOME` (17) and `DOCKER_HOST` (the stopped `default` profile) are set, so `:-` keeps the wrong ones.
- c: The gate rewrites rows — no repo change; the pattern v310 removed, and the gate would run commands nobody reviewed.
- d: The gate container fakes the host layout (`specter-jdk` mounted at `$HOME/.sdkman/candidates/java/<id>`, a socket proxied to the sidecar at `$HOME/.colima/factory/docker.sock`) — no repo change; ties the gate to one operator's paths and Colima profile name, and the host-path check of a would then pick the fake.
- e: Rows drop the pins and rely on the shell — simplest rows; host runs pick the wrong JDK and daemon, as b.
- recommended: a
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

## Choices made here

| Choice | Why |
|---|---|
| Names `<gate name>-docker`, `-net`, `-tree` | Derived from the gate container's existing name: one prefix to find and remove per run |
| A second Dockerfile, not stages in the box's | An untargeted build of `orchestrator/container` keeps producing the box; no `preflight` change |
| `specter-toolchain:0.1`, `specter-gate:0.2` | `gate` is the box plus a docker client, so it carries the box's version |
| `gate_docker` needs `gate_image` | The box image has no docker CLI; without the check the first gate fails as `docker: not found` |
| The PATH shim in the box, `PREP` in the gate | Neither needs the image's `PATH`; a custom `box_image` keeps working |
| One `PREP` with env-guarded parts | One string to review; unset variables give today's commands |
| The prep runs as the toolchain image's non-root user | `tar` restores no owners, so `--cap-drop ALL` holds without `CAP_CHOWN` |
| JDK for the story tip from the union of Touches | One rule; a repo with one `.sdkmanrc` gets it whatever the tasks touch |
| No inner `docker ps` dump on red | The rows' own output says what failed; add it when a red gate cannot be read without it |
| Sidecar limits = the gate's | One knob; a gate run then takes up to twice `box_memory` (8g by default); task 1 checks two runs and their boxes against the VM, and the run config raises or lowers `box_memory` |
| No new config key for images, volume, timeouts or the sidecar tag | Constants beside `GATE_M2`; a key when a second project needs another value |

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

**Reversibility and future look:** two-way doors. `gate_docker` off restores today's gate flags and mounts; a repo without
`.sdkmanrc` runs on the image's JDK. An allowlist (Q3), a registry mirror (Q9) and G4 (#735) build on the per-run network
and sidecar without changing them.

## Tests

- G6, `toolchain.jdk` (pure): nearest wins; root covers nested; root `java=21…` plus `services/a` `java=25…`, with Touches `services/a/X.java` (`create`) and a symbol token, resolves to 25 with no halt; a directory token reads its own file; two ids halt naming
  both; malformed, second `java=`, bad id, `25-tem/../x`, a symlinked `.sdkmanrc` and one reached through a symlinked
  directory outside the base halt; a CRLF file parses; none gives `(None, None)`; no paths reads the root; `#symbol` and
  `..` tokens skipped.
- G6, guard: a diff touching `.sdkmanrc` or `services/a/.sdkmanrc` is a guarded hit (`Workspace.guarded`), the tripwire.
- G6, fake docker, prep: the exact argv (no `--network`, the volume rw, the id its own argv item, the image, `W` its own argv item after the id,
  `flock -w $((W + 30))` and `timeout -k 10 "$W"` in the script, the client's timeout `2 * W + 60`); the script run under
  `sh` with a fake `sdk` and a small `W`: a holder whose install hangs is ended by its `timeout`, and a waiter gets the lock
  within `W + 10`; a failed prep and a hung one (subprocess timeout, then `_box_kill`, confirmed) halt `infra` quoting the
  last line; `toolchain` journaled with id, source, hit, seconds, or `jdk: "image"` with a `warning`; the tip gate
  installs; box and gate argv carry the `:ro` mount, `JAVA_HOME` and the PATH shim only with an id.
- G6, fake docker, `gate_docker`: network, volume and sidecar argv, with `timeout -k 10 <SIDECAR_WAIT_S + timeout_s + 40 + TEARDOWN_S>` and the API forward; the gate argv
  on (no `--network none`; the env and volume) and off (today's flags and mounts; `PREP` whose guarded parts run today's
  copy when unset); teardown on green, red, timeout and SIGTERM: the sidecar argv has no `--rm`; the gate's inspect poll
  (stopped, then "No such container") on the timeout path; one `docker rm -fv <name>-docker` (rc 0 or "No such container"
  is gone); only then `volume rm` and `network rm`; a poll or `rm -fv` past `TEARDOWN_S` halts `infra`; a sidecar still running after kill, an existing name, a daemon never ready and
  a failed volume removal each halt `infra` naming the by-hand line; SIGTERM with a failing teardown ends `infra`; the tip
  gate uses the same context.
- G6, `cleanup`: an ended run's `specter-<run>-*` volumes are listed and removed; containers go with `rm -fv`;
  `specter-jdk` stays.
- G6, `refusal`: `docker run x` and `sh -c 'docker ps'` pass on, refused off; unparseable refused both; host unchanged.
- G6, `load_config`: `gate_docker` in host runtime and without `gate_image` exits 2; a non-bool exits 2.
- G4: `docs/factory-config.md` row, `spec_lint --cites` on guardrails and this spec, `org_check.py`.
- Live: task 1 (spike) and task 5 (url-shortener; probes on a scratch copy).

## Rollout / rollback

Specter only; the orchestrator is not installed into projects. Projects get one setup row on upgrade. The operator builds
`specter-toolchain:0.1` and `specter-gate:0.2`, seeds `specter-acme-m2` and `specter-box-m2` with the JDK 25 project's
dependencies (README), and sets `gate_image` and `gate_docker: true` in that project's run config. `specter-jdk` is made on
first use. Rollback: `gate_docker` off (or unset) and revert the task PR; a repo's `.sdkmanrc` removed returns it to the
image's JDK.

## Spec and doc impact

`docs/guardrails.md` (layer 1 rows), `docs/factory-config.md` (`gate_docker`), `orchestrator/README.md` (Container
runtime: build lines, seeding, ask 3, leftovers), `kit/playbooks/setup.md` (one row), `CHANGELOG.md` (task 5; the setup
row and the spec-rules template comment under "Kit, installed on upgrade"). No `domains/` file. `docs/overview/` refreshes with the maintainer's release.

## Tasks

Order: 1, 2, 3, 4, 5. The full task text is in tasks.md.

### Task 1
- **Touches:** `docs/evals/` (the spike report), `.specs/features/v320-gate-runtime/design.md` (Measured; the flags, tags
  and constants in Images, Prep step and Sidecar).

### Task 2
- **Touches:** new `orchestrator/container/gate.Dockerfile`, `orchestrator/README.md` (build lines).

### Task 3
- **Touches:** new `orchestrator/toolchain.py`, `orchestrator/prepare.py` (`prepare`), `orchestrator/dispatch.py` (`box`),
  `orchestrator/core.py` (`box_cmd`), `orchestrator/gatebox.py` (`argv`, `PREP`), `orchestrator/gaterun.py`
  (`gate_container`), `orchestrator/operations.py` (`tip_gates`, `tip_run`), `orchestrator/workspace.py` (`GUARD_EXTRA`),
  `orchestrator/tests/`, `docs/guardrails.md`, `orchestrator/README.md`, `kit/playbooks/setup.md`,
  `kit/templates/steering/spec-rules.md`.

### Task 4
- **Touches:** `orchestrator/core.py` (`load_config`, `_box_kill`), `orchestrator/gatebox.py` (`sidecar`, `argv`, `PREP`,
  `gates`, `refusal`), `orchestrator/gaterun.py` (`gate_container`), `orchestrator/operations.py` (`tip_run`, `cleanup`),
  `orchestrator/prepare.py` (`check_gates`), `docs/factory-config.md`, `docs/guardrails.md`, `orchestrator/README.md`,
  `orchestrator/tests/`.

### Task 5
- **Touches:** `docs/evals/` (the url-shortener report), `CHANGELOG.md`.
