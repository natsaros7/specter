# v320 Gate runtime — Design

One run decides it: a factory task on url-shortener runs its gates green in the factory's gate container, with the JDK
from the repo's root `.sdkmanrc` and Docker for the gates. **JDK**: the orchestrator reads the base's root `.sdkmanrc`,
installs that JDK once into the `specter-jdk` volume from a toolchain container with egress, and box and gate mount the
volume read-only. **Docker**: with `gate_docker: true`, each gate run gets its own rootless DinD sidecar; the gate keeps
its limits, joins the sidecar's network namespace and runs on a tree volume both see; everything goes in `finally`.
Lean cut of 2026-12-21 (the maintainer: "simplify"): what is not needed for that run is a `shortcut:` or out of scope.

Trust: the build touches `orchestrator/*` (guarded, `orchestrator/workspace.py#GUARD_EXTRA`) and the gate container and
box (the trust layer): built by hand on deep, one deep review (working rule 3). Reserved for the maintainer's merge: the
sidecar's flags, the gate's network, the `refusal` change, the JDK mount, the prep container's network, the `.sdkmanrc`
guard.

## Depends on (by name, not re-specified)

| From | What this story uses |
|---|---|
| `orchestrator/egress.py#start` | The pattern for a labelled per-run network and container, removed on any failure |
| `orchestrator/core.py#_box_kill`, `orchestrator/core.py#box_cmd` | Kill by name and confirm; the box's argv, which gains the JDK mount |
| `orchestrator/gatebox.py#argv`, `orchestrator/gatebox.py#PREP`, `orchestrator/gatebox.py#run` | The gate's argv, its in-container copy and its run; gain the JDK, the sidecar network and the tree volume |
| `orchestrator/gatebox.py#refusal`, `orchestrator/gatebox.py#entry_scripts` | The container-mode docker-word check; the guard on each row's entry script (#743), which does not cover a sourced `. <path>` |
| `orchestrator/gaterun.py#Gates`, `orchestrator/operations.py#tip_run`, `orchestrator/operations.py#cleanup` | The two gate callers; the ended-run sweep, which gains volumes and `rm -fv` |
| url-shortener (that repo, its session) | `.specs/` set up with a story `In progress` and a ready task; G4 not in the first Gate/Command table of its `.specs/steering/spec-rules.md` (moved below it with #735 as the reason) until #735 lands; its rows in Q14's form; the factory App and `specter:*` labels there |
| `tests/live/factory/README.md` | Its run steps only, applied to url-shortener; the factory never runs on specter (the maintainer, 2026-12-20) |

## Approach

Spike [REQ-V320-01]; JDK [REQ-V320-02], [REQ-V320-03]; Docker for gates [REQ-V320-04], refusal [REQ-V320-05];
docs [REQ-V320-06]; the live run on url-shortener [REQ-V320-07] (task 3).

### JDK ([REQ-V320-02], [REQ-V320-03], Q1, Q7, Q8, Q15, Q16)

`toolchain.jdk(base_wt)`: the base's root `.sdkmanrc`, a regular file (never a link). CR and surrounding whitespace
stripped, blank and `#` lines skipped, other keys ignored; exactly one `java=` line whose value `re.fullmatch`es
`[0-9][0-9A-Za-z._]*-[a-z]+`. No file: `None`, and the caller journals `toolchain` with `jdk: "image"`. Anything else halts
`decision` (cause environment) naming the file and line. `shortcut: root .sdkmanrc only, read a per-service pin when a
repo has two JDKs`.

`toolchain.install(ident, name, env)`, when the volume lacks `<id>/.specter-ok`, the argv exactly:

```
docker run --rm --init --name <name> --cap-drop ALL --security-opt no-new-privileges --memory 1g --pids-limit 256
  -v specter-jdk:/opt/sdkman/candidates/java specter-toolchain:0.1 bash -c '<script>' bash <id> <W>
```

The default bridge (no `--network`), which has outbound and is not the box's `--internal` network. It runs as the image's
non-root user, which owns `/opt/sdkman/candidates/java` in the image, so a new `specter-jdk` takes that owner and `tar`
restores no owners. The script: remove any partial `<id>/`, `timeout -k 10 "$W" bash -c '. "$SDKMAN_DIR/bin/sdkman-init.sh"
&& sdk install java "$1"'` (`sdk` is a shell function), then `touch <id>/.specter-ok`. `W` is `PREP_TIMEOUT_S` (900; a miss took 20 s);
the client runs under `subprocess.run(timeout=W + 60)` and `finally` calls `_box_kill(<name>)`. A failure or timeout
halts `infra` quoting the last line. The journal shows `toolchain` with the id, hit or miss and seconds.
`shortcut: one install at a time (the orchestrator runs one task at a time), add a lock when runs go parallel`.

Callers: `prepare` after `check_gates` (container runtime only) and `tip_run` before its gate. Mounts, only with an id:
`box_cmd` adds `-v specter-jdk:/opt/specter-jdk:ro`, `-e JAVA_HOME=/opt/specter-jdk/<id>` and wraps the runner in `sh -c
'PATH="$JAVA_HOME/bin:$PATH"; export PATH; exec "$@"' sh ...`; `gatebox.argv(jdk=...)` adds the mount and `JAVA_HOME`,
and `PREP` starts with `PATH="${JAVA_HOME:+$JAVA_HOME/bin:}$PATH"` (unset: today's command).

Guard: `GUARD_EXTRA` gains `".sdkmanrc"` and `"*/.sdkmanrc"`; a JDK change is a by-hand change.

### Images ([REQ-V320-03], [REQ-V320-04])

`orchestrator/container/Dockerfile` (the box) is untouched, so every `docker build -t specter-box:0.2
orchestrator/container` still builds the box. `orchestrator/container/gate.Dockerfile`, built with `-f` and `--target`:

- `toolchain`: `FROM ubuntu:24.04`, `curl ca-certificates zip unzip bash`, a non-root user owning `/opt/sdkman` and
  `/opt/sdkman/candidates/java`, `ENV SDKMAN_DIR=/opt/sdkman`, sdkman installed there with auto-answer on and self-update
  off, checksums on; the base pinned by digest and the installer by `SDKMAN_INSTALL_SHA256` (the spike's values: core
  5.24.1). Tag `specter-toolchain:0.1`.
- `gate`: `FROM specter-box:0.2`, the docker CLI and the compose and buildx plugins copied from the pinned
  `docker:29.10.2-cli` (pinned by its index digest; client 29.10.2, compose v5.8.1, buildx v0.39.1), `netcat-openbsd` (G3's `nc -z`) and `jq` (G4's `obs-check.sh`). Tag `specter-gate:0.2`;
  the run config sets `gate_image` to it.

### Docker for gates ([REQ-V320-04], Q2, Q3, Q9, Q13)

`gatebox.sidecar(name, cfg, env)`, a context manager around `gatebox.run` in `orchestrator/gaterun.py#Gates`
(`gate_container`) and `orchestrator/operations.py#tip_run`; with `gate_docker` off it yields nothing and the argv is
today's. With it on, for gate container `<name>`:

1. `docker network create --label specter-run=<run> <name>-net` (a normal bridge); `docker volume create --label ...
   <name>-tree` after `docker volume inspect` fails (create succeeds on an existing name), then a short `--network none
   --cap-drop ALL --user 0` container of the gate image runs `chmod 1777 /gates-tree` (the spike's recipe, there with
   `alpine:3`), so the gate's host uid can write it.
2. The sidecar `<name>-docker`, without `--rm`, `<DIND>` being `docker:29.10.2-dind-rootless@sha256:e56c5ebc…` (the
   full digest in the spike report):

   ```
   docker run -d --init --name <name>-docker --label specter-run=<run> --network <name>-net
     --security-opt seccomp=unconfined --security-opt apparmor=rootlesskit --security-opt systempaths=unconfined
     --device /dev/net/tun -e DOCKER_TLS_CERTDIR= -e DOCKERD_ROOTLESS_ROOTLESSKIT_FLAGS=-p 127.0.0.1:2375:2375/tcp
     --memory <box_memory> --cpus <gate_cpus> --pids-limit 4096 -v <name>-tree:/gates-tree
     --entrypoint timeout <DIND> -k 10 <SIDECAR_WAIT_S + timeout_s + 40 + TEARDOWN_S>
     dockerd-entrypoint.sh dockerd --host=unix:///run/user/1000/docker.sock --host=tcp://0.0.0.0:2375 --tls=false
   ```

   `dockerd …` is passed explicitly: with no arguments the entrypoint adds its own forward from port 2375 on `0.0.0.0`. That
   `0.0.0.0` is inside rootlesskit's child namespace; only the `127.0.0.1` forward reaches it. Why each flag: The spike.
   The bound never fires before the orchestrator has finished the gate run (readiness, the
   gate's own `timeout_s + 40`, teardown), and still ends a daemon a hostile diff controls if the orchestrator dies.
3. Ready when `docker exec <name>-docker docker -H tcp://127.0.0.1:2375 info` exits 0, polled for `SIDECAR_WAIT_S`.
4. The gate argv replaces `--network none` with `--network container:<name>-docker` and adds `-e
   DOCKER_HOST=tcp://127.0.0.1:2375 -e TESTCONTAINERS_RYUK_DISABLED=true -e GATES_TREE=/gates-tree/t -v
   <name>-tree:/gates-tree` (no socket override: G1 went green without one). `PREP` copies into `${GATES_TREE:-$HOME/gates-tree}`, so
   compose's `../edge/nginx.conf` resolves to the same path in the daemon.
5. `finally` (also on SIGTERM, and on a failed start): `docker rm -fv <name>-docker` (rc 0 or "No such container" is
   gone), then `docker volume rm <name>-tree` and `docker network rm <name>-net`, each under `TEARDOWN_S`. On the gate's
   timeout path `gatebox.run` kills the gate first. Any failure raises `RuntimeError` naming the by-hand commands, which
   both callers turn into an `infra` halt (on SIGTERM too: an `infra` end, not 143). A crashed run's stopped sidecar and
   its volumes go in `cleanup`'s sweep, which gains volumes and removes containers with `rm -fv`.

`load_config`: `gate_docker` is a bool, default `false`; on without `runtime: container` or without `gate_image` exits 2
naming the key. With the key on, `refusal` in container mode refuses only an unparseable row (Q12); callers pass it from
`orchestrator/prepare.py#check_gates` and `tip_run`.

Shortcuts on `sidecar`: `open outbound for gates, upgrade to an allowlist when a private repo or a secret reaches the gate`;
`gate images pulled per run, add a registry mirror when pulls slow a gate run or near the limit`; `the sidecar's storage is
not size-capped and lives on the VM disk, upgrade to a capped volume when a gate fills it`; `dockerd 29.10.2 still serves
TCP without TLS (it warns this becomes a hard failure), re-check on every pin bump`. Constants: `SIDECAR_WAIT_S` 60
(ready in 1 to 2 s), `TEARDOWN_S` 30 (removed in about 1 s); constants, not keys, until a second project needs another
value. The sidecar's limits equal the gate's, so a gate run takes up to twice `box_memory`.

### Threat model ([REQ-V320-06])

With `gate_docker` on, agent-written code in the gate reaches: outbound from `<name>-net` (the internet, and what the VM
routes: the Mac's loopback listeners answer through `host.lima.internal`, and the VM's sshd on the bridge gateway; the Mac's
LAN was not measured; `shortcut: the gate reaches the Mac's loopback listeners, upgrade with a VM firewall drop for specter
networks before gate_docker runs on a Mac that serves anything sensitive on loopback`); the sidecar's daemon, fully
(any inner container, inner `--privileged` included, inside rootlesskit's user namespace), its API only on `127.0.0.1` of
the sidecar's namespace; the tree volume, the export, the base and the Maven cache (the last two read-only) and
`specter-jdk` read-only. VM root needs one more hop: an escape from the sidecar, which runs as uid 1000 with no
capabilities outside its user namespace but with seccomp, AppArmor and `/proc` masking off: a kernel privilege
escalation from uid 1000 with the whole syscall surface (no `--privileged`, no VM change). Not reached: the VM socket (never mounted or on TCP), boxes and their tokens
(`--internal` networks), relays and other runs (other bridges). With the key off, the gate is today's plus `specter-jdk`
read-only. The JDK comes from the guarded root `.sdkmanrc` at the base, so a diff changes it neither for its own gates nor
for later tasks; what sdkman downloads is trusted like the box image's own JDK. A row's sourced env script (Q14) is not an
entry script, so `orchestrator/gatebox.py#entry_scripts` does not guard it: it must live in a guarded home (`scripts/` is
one, `GUARD_EXTRA`), and an edit to it is a by-hand change.

### The spike ([REQ-V320-01], done)

Run by hand on `factory` against url-shortener at `47cd089` (report: `docs/evals/2026-12-20-gate-docker-spike.md`, in the
PR to main). The gate-shaped container ran url-shortener's rows as they are (failed: inline host `JAVA_HOME` and
`DOCKER_HOST`) and G1 and G3 in Q14's form (green, also two runs at once); the toolchain container installed `25.0.4-tem` once.

| What | Measured |
|---|---|
| VM | Colima `factory`: Ubuntu 24.04.4, kernel 6.8, aarch64, 10 CPUs, 18 GB, cgroup v2, `apparmor_restrict_unprivileged_userns=1` |
| Sidecar | `docker:29.10.2-dind-rootless` by digest; the flags and command in Docker for gates (set d); inner daemon `overlayfs`, cgroup `none` (the sidecar's limits bound every inner container); inner outbound works |
| Why those flags | `apparmor=unconfined` fails: the VM moves an unconfined process that makes a user namespace to a restricted profile, and `--privileged` fails the same way; the VM's shipped `rootlesskit` profile (`flags=(unconfined)` plus `userns`) works. No `/dev/net/tun`: the sidecar exits. No `systempaths=unconfined`: inner containers cannot mount `/proc`. `/dev/fuse`: not needed |
| Sidecar ready, removed | 1 to 2 s; about 1 s |
| Images | toolchain 164 MB (built in 14 s), gate 1.64 GB (9 s on top of the box) |
| Prep (`25.0.4-tem`, 303 MB) | miss 20 s, hit 1 s; sdkman core 5.24.1, checksums on |
| G1 in the gate | BUILD SUCCESS, 83 unit tests and 13 ITs (Testcontainers Postgres), 40 s with a cold Maven cache, 21 s seeded |
| G3, peak memory per gate run | green in 485, 493 and 1601 s; 459 to 1575 s of it is url-shortener's `dependency:go-offline` image layer, as slow outside any sidecar (477 s), and a fresh sidecar has no build cache, so every G3 run pays it: `shortcut: every gate run starts with an empty build cache, add a shared BuildKit cache when G3's minutes slow the task loop`. Peak: sidecar 467 to 554 MiB, gate 673 to 822 MiB |
| Pulls | `ratelimit-limit` 100 per hour (anonymous, per IP); per run: 5, so 20 fresh gate runs an hour fit; the VM and the Mac leave from separate addresses |
| What the gate reaches beyond the internet | the Mac's `127.0.0.1` listeners (HTTP 200 through `host.lima.internal`, 192.168.5.2) and the VM's sshd on the bridge gateway; not a relay on the default bridge; inner containers the same; the Mac's LAN not measured |

## Decisions

### Q1 Where does a project's JDK come from?
The maintainer's line (#728, 21:00Z, corrected in its latest comment): "use an sdkman file when needed per app. so specter should do that automatically based on the specs", plus option a.
- a: An orchestrator prep step with egress reads the app's `.sdkmanrc` and installs that JDK into a cached `specter-jdk` volume, read-only in box and gate — no image per project; the agent never gets the download egress.
- b: A derived image per JDK pinned in the project's config — no code; a hand-built image per project.
- decided: a 2026-12-20 maintainer (#728, 21:00Z)

### Q2 How do gates get Docker?
- a: A per-run rootless DinD sidecar, opt-in (`gate_docker: true`), the gate keeping `--cap-drop ALL` and joining its network namespace — a hostile diff reaches its own daemon and outbound; runs isolated.
- b: The VM's socket in the gate — fastest; VM root, every box's token, a writable `~/.specter-run`.
- c: A host-side stack gate — fast; the Mac user.
- decided: a 2026-12-20 maintainer (#728, 20:45Z)

### Q3 What outbound does the gate's network get?
- a: Open outbound for now, `shortcut: open outbound for gates, upgrade to an allowlist when a private repo or a secret reaches the gate` — works today; a diff can send a public repo's code anywhere.
- b: An allowlist first — tighter; Maven inside `docker build` bypasses a proxy anyway.
- decided: a 2026-12-20 maintainer (#728, 20:45Z)

### Q4 What if rootless DinD fails on `factory`?
- a: A gate-only Colima profile the maintainer creates runs rootful DinD; never a silent rootful fallback on `factory` — VM root there reaches only gates.
- b: Rootful DinD on `factory` — no new VM; equals Q2 b.
- decided: a 2026-12-20 maintainer (#728, 20:45Z)

### Q5 Which gates are in scope?
- a: G1 and G3; G4 in #735 — matches #728's Done when.
- b: G1, G3 and G4 — blocks on cAdvisor under rootless.
- decided: a 2026-12-20 maintainer (#728, 20:45Z)

### Q6 Which `.sdkmanrc` covers a task?
- a: The nearest at or above each Touches path — per-service pins; a lookup and a token filter.
- b: The root's only — simplest; a per-service pin is not read.
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

### Q7 What does a malformed `.sdkmanrc` or an unknown JDK do?
- a: A malformed file halts `decision` naming it; an id sdkman does not know fails the prep, which halts `infra` quoting sdkman — always a named cause.
- b: Warn and keep the image's JDK — the run fails later behind a compiler error.
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

### Q8 What runs the prep step?
- a: sdkman in a small `toolchain` image — every vendor, ids as written; sdkman's broker as a dependency.
- b: A direct Adoptium download — Temurin only, an id mapping to keep.
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

### Q9 How does a fresh sidecar get the gates' images?
- a: Pull per gate run, `shortcut: gate images pulled per run, add a registry mirror when pulls slow a gate run or near the limit` — isolation, no code; Docker Hub's anonymous limit.
- b: Keep the sidecar's storage across runs — fast; a diff's `docker tag` poisons the next run.
- c: A pull-through mirror now — fast; a long-lived service nobody measured a need for.
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

### Q10 How is the JDK cache shared?
- a: One `specter-jdk` volume, `/<id>/` with `.specter-ok`, installs under `flock` — two runs never see half a JDK.
- b: The same volume, no lock — less code; parallel installs of one id could collide.
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

### Q11 Where do setup and the kit record the toolchain?
- a: A setup row (record the `java=` id, flag missing or mismatched pins and unconditional host pins) and a kit template comment — projects learn the rule.
- b: Nothing in the kit — no kit change; each repo fixes its own rows.
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

### Q12 Does the docker-word refusal apply with `gate_docker` on (#728, 20:41Z)?
- a: Off with the key on (only an unparseable row is refused); unchanged off — the check was never the trust boundary.
- b: Keep it on — refuses the rows the key exists for.
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

### Q13 How long does a sidecar live?
- a: One per gate run — a fresh daemon per verdict, one code path for both callers.
- b: One per task run — faster rounds; round 1's leftovers can make round 2 green.
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

### Q14 How do Gates rows that pin host values reach the gate's env?
url-shortener's rows at `47cd089` pin `JAVA_HOME`, `DOCKER_HOST` and the socket override inline, which overrides the gate's env (`sh -c`); the host's ambient values are wrong (sdkman `current` is 17; zsh `DOCKER_HOST` names a stopped profile).
- a: A row pins a host value only when its host path exists, through a sourced POSIX `sh` script in a guarded home (url-shortener's `scripts/gate-env.sh`: `JAVA_HOME` from `.sdkmanrc` if that directory exists, `DOCKER_HOST` to the factory socket if it exists, the socket override only if unset, `${VAR+x}`); url-shortener adopts it in its first-run prep PR — in the gate neither path exists, so the gate's env wins; host runs unchanged.
- b: `${VAR:-<host default>}` — measured to keep the wrong ambient values on the host.
- c: The gate rewrites rows — the pattern v310 removed.
- decided: a 2026-12-20 planner (maintainer's delegation, #728)

### Q15 Which `.sdkmanrc` covers a task (lean cut)?
`shortcut: root .sdkmanrc only, read a per-service pin when a repo has two JDKs`; url-shortener has one pin.
- a: The nearest at or above each Touches path — per-service pins; a lookup and a token filter.
- b: The root's only — simplest; a per-service pin is not read.
- reverses: Q6
- decided: b 2026-12-21 controller (the maintainer's word, 12-21: "simplify")

### Q16 How is the JDK cache shared (lean cut)?
`shortcut: one install at a time (the orchestrator runs one task at a time), add a lock when runs go parallel`.
- a: One `specter-jdk` volume, `/<id>/` with `.specter-ok`, installs under `flock` — two runs never see half a JDK.
- b: The same volume, no lock — less code; parallel installs of one id could collide.
- reverses: Q10
- decided: b 2026-12-21 controller (the maintainer's word, 12-21: "simplify")

### Q17 Where do setup and the kit record the toolchain (lean cut)?
url-shortener fixes its own rows (Q14); a kit rule waits for a second repo.
- a: A setup row (record the `java=` id, flag missing or mismatched pins and unconditional host pins) and a kit template comment — projects learn the rule.
- b: Nothing in the kit — no kit change; each repo fixes its own rows.
- reverses: Q11
- decided: b 2026-12-21 controller (the maintainer's word, 12-21: "simplify")

## Trade-offs

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Root `.sdkmanrc` prep plus a rootless sidecar per gate run** | The repo's own pin; Docker gates without VM root; runs isolated | A prep image, one module, a sidecar lifecycle; pulls per gate run; open outbound | `toolchain` event per run; objects labelled `specter-run=<id>`; `docker exec` into a live sidecar; rollback: `gate_docker` off | — |
| Do nothing | No work | url-shortener and every Java 25 or Testcontainers repo cannot run in the factory | — | #728; the other options are in Q1 and Q2 |

**Fit:** v1 (#686): the factory builds the system-design POCs on their own repos; url-shortener is the first. Verdict:
must (the maintainer, 2026-12-20). **Reversibility:** `gate_docker` off restores today's gate flags and mounts; no
`.sdkmanrc` keeps the image's JDK.

## Tests

G6 with the fake docker, only these:
- `gate_docker` off: the gate argv keeps today's flags and mounts.
- On: the network, volume, sidecar (no `--rm`, `timeout -k 10`, the forward) and gate argv; teardown (`rm -fv`, then
  volume and network) on a normal exit and on the gate's timeout.
- `.sdkmanrc`: a valid id mounts `specter-jdk:ro` and sets `JAVA_HOME` in box and gate; a malformed file halts; no file
  keeps the image JDK and journals `jdk: "image"`; a diff touching `.sdkmanrc` is a guarded hit (the tripwire).

G4: `docs/factory-config.md` row, `spec_lint --cites`, `org_check.py`. Live: the spike and task 3.

## Rollout, rollback and doc impact

Specter only. The operator builds `specter-toolchain:0.1` and `specter-gate:0.2`, seeds the Maven caches for a JDK 25
project after the first prep, and sets `gate_image` and `gate_docker: true` in url-shortener's run config. Rollback:
`gate_docker` off, or revert the PR. Docs: `docs/guardrails.md` (two rows), `docs/factory-config.md` (`gate_docker`),
`orchestrator/README.md` (build lines, seeding, leftovers: `docker ps -a`, `docker network ls`, `docker volume ls` with
`--filter label=specter-run`, then `docker rm -fv`, `docker volume rm`, `docker network rm`; `docker volume rm
specter-jdk` clears the JDK cache), `CHANGELOG.md` (one entry). No `domains/` file, no kit change (Q17).

## Tasks

Order: 1, 2, 3. The full task text is in tasks.md.

### Task 1
- **Touches:** `docs/evals/` (the spike report), `.specs/features/v320-gate-runtime/design.md` (the spike's table).

### Task 2
- **Touches:** new `orchestrator/toolchain.py`, new `orchestrator/container/gate.Dockerfile`, `orchestrator/prepare.py`
  (`prepare`, `check_gates`), `orchestrator/dispatch.py` (`box`), `orchestrator/core.py` (`box_cmd`, `load_config`),
  `orchestrator/gatebox.py` (`sidecar`, `argv`, `PREP`, `gates`, `refusal`), `orchestrator/gaterun.py`
  (`gate_container`), `orchestrator/operations.py` (`tip_run`, `cleanup`), `orchestrator/workspace.py` (`GUARD_EXTRA`),
  `orchestrator/tests/`, `docs/guardrails.md`, `docs/factory-config.md`, `orchestrator/README.md`, `CHANGELOG.md`.

### Task 3
- **Touches:** `docs/evals/` (the url-shortener report).
