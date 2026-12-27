# v420 Gate dependency caches — Design

Trust layer: the gate container's mounts, a new container that runs project code with network and writes what later
gates trust, and new guarded globs. Built by hand on deep, one deep review (working rule 3); the fill's network and
commit policy, the mount and the guard globs are reserved for the maintainer's merge.

One mechanism. A project's run config names its cache volume (`gate_cache`). `specter_run.py cache` fills it from a commit
the maintainer trusts by running that commit's own Gates rows once with network and saving the run's `~/.m2` and `~/.npm`,
then proves it by running the rows again offline from the cache, and only then writes the stamp. Every gate run mounts the
cache read-only and copies it in, as `/m2ro` is today. Node comes the way the JDK does: the root `.nvmrc`, installed once
into a volume, mounted read-only. The gate keeps `--network none`.

This design is written for the recommended option of each open question (Decisions, Q1 to Q12). A different pick changes
the section that names it.

## Depends on (by name, not re-specified)

| From | What this feature uses |
|---|---|
| `orchestrator/gatebox.py#argv`, `orchestrator/gatebox.py#PREP`, `orchestrator/gatebox.py#run`, `orchestrator/gatebox.py#export`, `orchestrator/gatebox.py#sidecar` | The gate's argv, its in-container copy, its run, the one-commit export and the networked sidecar; the fill reuses all five |
| `orchestrator/toolchain.py#jdk`, `orchestrator/toolchain.py#prep`, `orchestrator/toolchain.py#mount` | The pin-read, install-once, mount-read-only pattern that Node copies |
| `orchestrator/prepare.py#Prepare.jdk_prep`, `orchestrator/operations.py#Operations.tip_run` | The two places a run preps its toolchain before the first gate; they gain the Node prep and the stamp check |
| `orchestrator/gaterun.py#env_fault`, `orchestrator/gaterun.py#ENV_FAULTS` | Gate output lines that make a red the host's fault; the cache-miss lines join them as their own list |
| `orchestrator/core.py#load_config`, `orchestrator/core.py#box_cmd` | The config reader that gains the key; the box, which must never get the cache |
| `orchestrator/operations.py#Operations.cleanup`, `orchestrator/operations.py#LEFT` | The sweep that removes a run's volumes by name; the key may never match it |
| `orchestrator/platform_gh.py` `Platform.default_branch` (v410) | The default branch the fill reads by default |

## Approach

### The key and the mount ([REQ-V420-02], [REQ-V420-03], [REQ-V420-08], [REQ-V420-12], Q3, Q8, Q12)

`load_config`: `gate_cache`, a string matching `[a-z0-9][a-z0-9_.-]{1,63}`, not `core.BOX_M2`, not `toolchain.VOLUME` or
`toolchain.NODE_VOLUME`, not matched by `operations.LEFT`; set only with `runtime: container`. Anything else exits 2
naming `gate_cache`. No default: unset means no cache.

The volume's layout:

```
<gate_cache>/
  m2/            Maven's ~/.m2: repository/, wrapper/dists/
  npm/           npm's ~/.npm: _cacache/
```

The stamp lives on the host, not in the volume (The stamp check).

`gatebox.argv(..., cache=<name or None>, fill=False)` replaces `m2=`: with a name it adds `-v <name>:/home/agent/.m2:ro`; without `docker` it
also adds `-e npm_config_offline=true -e MAVEN_ARGS=--offline` (Q12; with `gate_docker` the gate has network and a task's new
dependency may still download). The mount point is `/home/agent/.m2` (`gatebox.CACHE_AT`) in a gate and in the fill alike: the box image makes that directory
empty and 0777, and Docker gives a fresh volume its mount point's mode, so the fill's host uid can write a new cache
(the spike: at a path the image lacks, the volume is root's, 755, and the write is refused). It works with `specter-gate`
and with `box_image` as the gate image alike; a gate's own HOME is `/tmp` (or the tree volume), so nothing else reads that path. `PREP`'s cache step becomes, in the lifted `ulimit -f` window as today:

```
mkdir -p "$HOME/.m2" "$HOME/.npm" && { [ ! -d /home/agent/.m2/m2 ] || cp -R /home/agent/.m2/m2/. "$HOME/.m2/"; } && { [ ! -d /home/agent/.m2/npm ] || cp -R /home/agent/.m2/npm/. "$HOME/.npm/"; }
```

Both callers pass `cache=c["gate_cache"]` (Q8: the key's presence decides; `runs_maven` and its tests go). `GATE_M2` goes.
The box argv is untouched: it mounts `specter-box-m2` and never the configured name; the o6 assertion reads the configured
name from the selftest config instead of the acme literal.

### The stamp check ([REQ-V420-03], [REQ-V420-07], Q7)

`orchestrator/depcache.py#check(cfg, base, env, journal)`, called from `Prepare.prepare` after `jdk_prep` and from
`tip_run` before its gate (container runtime only). Without `gate_cache` and without `gate_docker`, a Gates row at the base
that runs `mvn`, `mvnw` or `npm` as a command word (not a script named after one, re-review E) halts `infra` naming the key and the fill (`orchestrator/depcache.py#fetches`, #864 review:
the upgrade without the key would otherwise spend every fix round on an unreachable registry). With `gate_cache` set:

1. `docker volume inspect <name>` fails: halt `infra`, "gate cache `<name>` does not exist: fill it with `specter_run.py
   cache`" (inspect first: `docker run -v` would create an empty volume).
2. The stamp is a host file, `~/.specter-run/caches/<name>.json` (`core.STATE`), read by the orchestrator: no container
   reads or writes it. Missing or unparseable: halt `infra` with the same command. A fill deletes it before its networked
   run and writes it only after a green proof, so a stamp always describes a proven cache. A stamp whose `root` (the filled
   commit's root commits) differs from the base's halts `infra`: two configs naming one volume would let one project's gates
   resolve another's fill (#864 review).
3. The lock files at the base (`git ls-files` for `package-lock.json`, `pom.xml`, `.mvn/wrapper/maven-wrapper.properties`
   and `.nvmrc`, any depth) are read as git blob ids (`git ls-tree`, `orchestrator/depcache.py#lock_files`) and compared with the stamp's `files`. The journal gets `dep_cache` with
   `volume`, `commit`, `filled` and `stale` (the paths that differ, added or removed). Stale is a journal line, not a halt:
   a task that adds a dependency on a story branch makes every later base differ, and refilling from the default branch
   would not help.

The stamp: `{"volume": <name>, "commit": <sha>, "ref": <name>, "filled": <UTC ISO-8601>, "files": {<path>: <git blob id>},
"root": [<root commit>], "offline": <true unless gate_docker>}`.

Every gate and fill sets `MAVEN_OPTS` and `JAVA_TOOL_OPTIONS` to `-Duser.home=<its HOME>` (`/tmp`, or `/gates-tree` with
`gate_docker`; `JAVA_TOOL_OPTIONS` because a row's own `MAVEN_OPTS=-Xmx2g` replaces the gate's, re-review A): the JVM takes
`user.home` from the passwd entry, not `$HOME`, so under uid 1000 (the images' `agent`, home `/home/agent`) Maven would use the
mount point's root as its local repository, writing past `m2/` in the fill and reading the read-only mount in a gate. Probed
2026-12-26 in `specter-gate:0.2` with `--user 1000:1000 -e HOME=/tmp`: Maven 3.9.9 logs `Using local repository at
/home/agent/.m2/repository`, and `/tmp/.m2/repository` with the variable (#864 review).

### Cache misses ([REQ-V420-07], Q7)

`gaterun.CACHE_MISS`, a tuple of regexes from the spike's recorded wording (`docs/evals/2026-12-26-gate-dep-cache-spike.md`):
`in offline mode and the artifact \S+ has not been downloaded from it before` (Maven), `^Failed to install the Maven
distribution$` (wrapper 3.4), `^(curl|wget): Failed to fetch \S*apache-maven-` (wrapper 3.3), `^npm error code ENOTCACHED$` (npm). In `Gates.gates`, after the
`env_fault` check, a red run whose output matches one halts `infra` (cause environment), quoting the line (cleaned,
capped, as `env_fault` lines are) and naming `specter_run.py cache --ref <sha>` with a note that a dependency added by the
task enters the cache only from a commit the maintainer trusts. `tip_run` gets the same check through the same function.
The match runs on agent-written output: a forged line can only turn a red into a hold, never into a green.

### The fill ([REQ-V420-04], Q4, Q5, Q6)

`specter_run.py [--config <c>] cache [--ref <sha>]`, run from the sandbox checkout like `plan`. `depcache.fill`:

0. **Nothing mounts it, and the checkout is whole.** `docker ps -q --filter volume=<name>` lists a container: exit 1 naming
   it. That narrows the race with a live gate's copy, and does not close it: a run between gate rounds mounts nothing, and
   its next round can copy while the swap runs. So PREP's copy of each part ends in `|| { echo "<gatebox.COPY_FAILED>"; exit
   4; }`, and `CACHE_MISS` matches that line: both gate callers hold `infra`, no fix round (re-review B; the simpler of the
   two fixes it offered, since a moved-aside directory still breaks a path-walking `cp -R` in flight). A shallow checkout
   (`git rev-parse --is-shallow-repository`): exit 2, `git fetch --unshallow` first, since its root lookup returns the
   shallow boundary and every tip gate in the full clone would hold (re-review C). A stamp there whose `root` is not
   the commit's own: exit 1, the volume and stamp untouched; the stamp binds the volume to one repository (the coordinator,
   2026-12-27), and `check()` halts on the same mismatch.
1. **Which commit.** `--ref`, else the tip of origin's default branch (`git ls-remote --symref origin HEAD`, fetched with the
   operator's own git: no platform token, `orchestrator/depcache.py#resolve`). A ref that names no commit exits 2.
2. **Export** it twice with `gatebox.export` into `~/.specter-run/work/cache-<run id>/base` and `/tree`, the folder the VM
   shares: the base for gates.py and the table is that same commit (the fill trusts it whole), mounted apart as a gate run's is.
3. **Toolchains.** `toolchain.prep` (JDK) and `toolchain.prep_node` (Node) for that commit.
4. **The networked run.** The gate's own `gatebox.argv`, called with `fill=True` (no second container path, Q4 condition).
   `fill` changes exactly four things: the cache mount is read-write (`-v <name>:/home/agent/.m2` without `:ro`); without
   `gate_docker` the network is the default bridge (`--network bridge`) instead of `none`, and with it the run sits inside
   `gatebox.sidecar` exactly as a gate run does; no offline variables; `FILL_PREP` (PREP whose tail saves) instead of `PREP`. `PREP`
   seeds `$HOME/.m2` and `$HOME/.npm` from `/home/agent/.m2/m2` and `/home/agent/.m2/npm` (an incremental refill keeps what it had); gates.py
   runs every row (no `--scope`); then, whatever its exit code, the tail replaces `/home/agent/.m2/m2` and `/home/agent/.m2/npm` with the run's
   `$HOME/.m2` and `$HOME/.npm` (copied to `*.new`, then swapped with `mv`). The host stamp was deleted before this run. Under `timeout` like a
   gate run; the container killed by name on every way out.
5. **The proof.** A normal gate run (`--network none`, `cache=<name>` read-only, the offline variables), every row. With
   `gate_docker` the proof, like every such gate, has its sidecar's network and no offline variables, so it proves only that the
   rows pass: the fill says so instead of "proven offline", and the stamp records `"offline": false` (#864 review).
6. **The stamp**, only when step 5 is green: the orchestrator writes the host file (atomic replace); no container.
7. **Exit** 0 with both verdict lines, 1 naming the step that failed, 2 on bad input (no key, no commit). The journal records
   `toolchain` and a `cache` line per step; the work folder goes on every way out.

The fill runs project code with network and a writable cache, so where it runs from is the trust decision (Q6): the
default branch's tip, which the maintainer merged, or a commit the maintainer names by hand with `--ref`. It never runs on
a commit a task run made, never inside a task run (only `specter_run.py`'s `cache` branch calls `depcache.fill`, which a G6
`ast` test holds, [REQ-V420-13]), never on an integration branch by default, and never with a box. Outside the fill the
cache is never writable: gates mount it `:ro`, the box never mounts it. The networked container has the gate's limits
(`--cap-drop ALL`, the host's uid, `no-new-privileges`, memory, CPUs, pids) and no host mount but the export and the base.
`shortcut: one fill at a time per volume, add a lock when two operators or runs refill at once`.
`shortcut: the cache only grows across refills, add --clean when its size slows the per-run copy`.

### Node ([REQ-V420-06], Q1, Q2)

`toolchain.node(base)`: the base's root `.nvmrc`, a regular file; the first line that is not blank or `#`, stripped,
`re.fullmatch(r"v?([0-9]+\.[0-9]+\.[0-9]+)")`, the version without the `v`; no file: None; anything else ValueError naming
the file. `shortcut: root .nvmrc with an exact version only, read a nested pin or a range when a project needs one`.

`toolchain.prep_node(base, name, env, journal)`, the JDK's twin: when `specter-node` lacks `<v>/.specter-ok`, one
`specter-toolchain:0.2` container on the default bridge, the version its own argv item, under `timeout`:

```
A=$(uname -m); case $A in aarch64) A=arm64;; x86_64) A=x64;; *) exit 3;; esac; D=/opt/specter-node; F=node-v$1-linux-$A.tar.gz
rm -rf "$D/$1" && cd /tmp && curl -fsSLO "https://nodejs.org/dist/v$1/$F" && curl -fsSLO "https://nodejs.org/dist/v$1/SHASUMS256.txt"
&& grep " $F\$" SHASUMS256.txt | sha256sum -c - && mkdir "$D/$1" && tar -xzf "$F" -C "$D/$1" --strip-components 1 && touch "$D/$1/.specter-ok"
```

`gate.Dockerfile`'s toolchain stage makes `/opt/specter-node` owned by its non-root user, so a fresh volume takes that
owner (the spike: without it the install's `mkdir` is refused); the tag moves to `specter-toolchain:0.2`. `toolchain.mount_node(v)`: `-v specter-node:/opt/specter-node:ro` and
`PATH` with `/opt/specter-node/<v>/bin` first. Gate only: the box gets no Node (out of scope). Callers: `jdk_prep`'s
neighbour in `Prepare.prepare`, `tip_run`, and the fill. A failed install halts `infra` quoting the last line.
`SHASUMS256.txt` comes over the same TLS as the tarball, the trust sdkman's downloads get; `shortcut: Node's release is
checked against its SHASUMS256 only, verify the GPG signature when a pinned key is worth keeping`.

### Guards ([REQ-V420-09], Q11)

`GUARD_EXTRA` gains `*/mvnw`, `*/mvnw.cmd`, `*/.mvn/*`, `.nvmrc`, `*/.nvmrc`. The wrapper picks the distribution the cache
must hold and is the script the gate runs; `.nvmrc` picks the Node. `entry_scripts` still does not follow `cd`; the new globs
cover the nested wrapper without it.

### Migration ([REQ-V420-10], Q9)

- Selftests: `orchestrator/tests/gates_test.py` `MavenTest` becomes a cache test (`cache=` on and off, offline variables
  on and off with `docker`); `orchestrator/tests/operations_tip_test.py` and `orchestrator/tests/sections/container.sh`
  use a configured name; the `PREP` assertions take the new copy step.
- Acme: G5 keeps `specter-acme-m2` for itself (`tests/acme-build.sh`, `examples/acme-shop/scripts/mvnw-docker.sh`
  unchanged, its old layout untouched). The factory eval names its own cache (`"gate_cache": "specter-acme-cache"`) filled
  by `specter_run.py cache`; `examples/acme-shop/eval/sandbox.sh --container` leaves the rows as `./mvnw ...`.
- Box: `orchestrator/README.md` step 2 seeds `specter-box-m2` from the project's cache's `m2/` instead of the acme volume.

### The upgrade ([REQ-V420-14], Q9)

Q9 a drops the implicit acme volume, so every Maven project on the factory loses its cache at the upgrade. The step goes
into the CHANGELOG entry and, as a comment, into #863's 0.17.0 upgrade notes: set `gate_cache` in the run config, run
`specter_run.py cache` once, before the first gate. The first live gate after the upgrade confirms it (a `dep_cache`
journal line and a green offline Gates block), recorded on #863.

### Flow

```mermaid
sequenceDiagram
  participant M as Maintainer / operator agent
  participant F as specter_run.py cache
  participant N as fill container (network)
  participant G as gate container (--network none)
  participant V as gate_cache volume
  M->>F: cache [--ref sha] (onboarding, lock files changed, a held cache miss)
  F->>N: rows of the trusted commit, V read-write
  N->>V: save ~/.m2, ~/.npm (stamp removed)
  F->>G: rows again, V read-only, offline variables
  G-->>F: green
  F->>V: stamp (commit, lock-file hashes)
  Note over G,V: every task round and tip gate: stamp check, V read-only, copied into HOME
```

## The spike ([REQ-V420-01])

Done 2026-12-26: `docs/evals/2026-12-26-gate-dep-cache-spike.md` (a Maven-wrapper 3.4.0 backend and an npm frontend).

| What | Measured |
|---|---|
| Maven-wrapper project: cache size after a networked rows run; after `dependency:go-offline` alone; what the second lacks | rows: 119 s, 145 MB with the wrapper dist; `go-offline`: 33 s, 207 MB, yet offline every row fails on two compile artifacts it never fetched (Q5 a confirmed) |
| npm fixture with a `package-lock.json` (one real dependency, `npm ci` and `npm run build`): `npm/` size, offline result | a real frontend (546 packages): fill `npm ci` 44 s, lint 6 s, build 12 s, `~/.npm` 212 MB; offline `npm ci` 12 s, lint 10 s, build 17 s, all green |
| Per-run copy of `m2/` and `npm/` into `$HOME` on `factory` (volume to container layer) | 333 to 367 ms warm, 1034 ms cold, for 357 MB in 3712 files |
| Cache-miss wording: Maven offline, the wrapper without its distribution, npm `ENOTCACHED` (exact lines for `CACHE_MISS`) | recorded in the report; the four patterns in Cache misses |
| `MAVEN_ARGS=--offline` honoured through the script-only wrapper; `npm_config_offline=true` equal to `npm ci --offline` | yes ("in offline mode"); yes. Without the npm variable an offline `npm ci` hangs 141 s, then `Exit handler never called!` |
| Node tarball install into a volume from `specter-toolchain` on the default bridge: time, size, `node -v` in the gate | miss 3 s, hit 0 s, 202 MB; `v22.22.1`, npm 10.9.4, as the gate's host uid |

Two design changes came out of it: the cache mounts at `/home/agent/.m2` (a fresh volume at a path the image lacks is not
writable by the gate's uid), and the toolchain image needs `/opt/specter-node` owned by its user. A red row cuts a fill
short (the later phases resolve nothing), so a project whose rows need Docker fills with `gate_docker`, as it gates.

## Trade-offs

**Considered:**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **A per-project volume named by a key, filled by running the trusted commit's rows with network, proved offline, stamped; Node per `.nvmrc`** | one mechanism for Maven and npm; fills exactly what the gates use (plugin and wrapper downloads included); a fill that is not proven offline leaves no stamp, so a run refuses it before any dispatch | a fill costs two full gate runs; the per-run copy grows with the npm cache; a new subcommand and module | journal `dep_cache` (commit, stale files) and `toolchain` (node); the stamp is readable with one `docker run`; rollback: unset the key (no mount), revert the commit | — |
| Do nothing | no code | Maven gates on `factory` have an empty cache; npm gates cannot run at all; `gate_docker` downloads everything every run | none new | fails #861's Done when |
| Smallest change: the constant becomes a key, the fill a documented `docker run` | a few lines | the operator writes and runs the fill by hand per ecosystem; nothing checks the cache matches the code; no Node | a red gate with "could not resolve" looks like the agent's fault | leaves npm and Node unsolved, and misses blamed on code |
| Fill with per-ecosystem commands (`./mvnw dependency:go-offline`, `npm ci`) found in the tree | no Gates run needed; faster fill | `go-offline` misses artifacts a plugin resolves when it runs (to be measured in the spike); the commands guess where the projects are | a gate fails offline after a "successful" fill | Q5 b |
| Gates with open outbound and no cache | no fill | every run downloads; a project without `gate_docker` would need a new networked gate mode | network-dependent gate times and flakes | the gate stays at `--network none` (#861) |

**Fit:** the asking project's frontend and wrapper gates in the factory, and Maven gates that work on the profile the
factory uses · verdict: must.

**Reversibility and future look:** two-way for the key, the layout and Node (refill, re-pin, rebuild); the fill's trust
policy is the one-way part: once a cache filled from a commit is trusted by every later gate, the policy decides what
those gates run. Fitness functions: G6 asserts the box never names the configured cache, the gate's argv keeps
`--network none` without `gate_docker`, and a stamp is written only after a green offline run.

## Decisions

### Q1 Where does the gate's Node come from?
The issue asks to pick one. Node 22 is the line the asking project uses; on the Node.js release schedule it leaves
maintenance on 2027-04-30, four months from now, so a shared image starts an end-of-life clock for every project.
- a: The root `.nvmrc`, installed once into a `specter-node` volume by the toolchain container, read-only in the gate — each project picks and moves its Node; the JDK's pattern (v320 Q1); about 40 lines and a toolchain image bump.
- b: Node 22 LTS copied into `specter-gate` (a pinned `node:22` image by digest, tag `specter-gate:0.3`) — no code, one Dockerfile stage; one Node for every project, and the image owns its end of life.
- c: Each project builds its own `gate_image` `FROM specter-gate:0.2` with Node — no specter change; a hand-built image per project, and the docs carry the recipe.
- recommended: a
- decided: a 2026-12-26 by the coordinating session "Specter setup workflows" (chat relay, #861; not yet seen by the maintainer)

### Q2 Where is a project's Node pin read? (with Q1 a)
- a: The root `.nvmrc`, an exact `X.Y.Z` (an optional `v`) — as `.sdkmanrc`; a project with the pin elsewhere adds one file.
- b: The root's, else the single `*/.nvmrc` one level down — follows a `frontend/` layout; a second pin is ambiguous and halts.
- c: `engines.node` in `package.json` when it is an exact version — no new file; a range needs a resolver with network.
- recommended: a
- decided: a 2026-12-26 by the coordinating session "Specter setup workflows" (chat relay, #861; not yet seen by the maintainer)

### Q3 What shape does the config key take?
- a: One key, `gate_cache: "<volume>"`, one volume with `m2/` and `npm/` — one mount, one fill, one stamp; refreshing one ecosystem refills both.
- b: One key per ecosystem (`gate_m2`, `gate_npm`) — refresh each alone; two mounts, two stamps, more keys to document.
- c: An object, `gate_cache: {"volume": …, "fill": [command]}` — a project-declared fill; more to validate, and the fill command is project text run with network.
- recommended: a
- decided: a 2026-12-26 by the coordinating session "Specter setup workflows" (chat relay, #861; not yet seen by the maintainer)

### Q4 Who runs the fill?
- a: A new subcommand, `specter_run.py cache [--ref]`, run by the operator agent at onboarding and when asked — explicit, reuses the run's config and gate code; one more command in the docs.
- b: `orchestrator/onboard.py` — one onboarding command; onboard.py today only talks to GitHub with no checkout or Docker, and a refill is not onboarding.
- c: Automatically, in `prepare` when the stamp is missing or stale — no operator step; runs project code with network inside a task run, on a base that may hold unreviewed story code.
- d: A documented `docker run` only — no code; nothing verifies or stamps it.
- recommended: a
- decided: a 2026-12-26 by the coordinating session "Specter setup workflows" (chat relay, #861; not yet seen by the maintainer)

### Q5 What does the fill run?
Interlocks with Q12: with a, rows must not hard-code offline flags (`-o`, `--offline`), or the networked run cannot fetch.
- a: The commit's own Gates rows, once with network, saving `~/.m2` and `~/.npm`, then once offline as the proof — fills exactly what the gates need; costs two gate runs; a red default branch cannot be filled.
- b: Per-ecosystem commands found in the tree (`./mvnw -B dependency:go-offline` beside each wrapper, `npm ci` beside each lock file) — faster; `go-offline` is known to miss what plugins resolve at run time, and the proof run still decides.
- c: A command the project declares (Q3 c) — the project knows best; more project text run with network.
- recommended: a
- decided: a 2026-12-26 by the coordinating session "Specter setup workflows" (chat relay, #861; not yet seen by the maintainer)

### Q6 Which commit may fill the cache, and how is the fill contained?
The fill runs project code with network and writes what every later gate trusts.
- a: The default branch's tip by default, a commit the maintainer names with `--ref`; in a gate-shaped container (no capabilities, host uid, limits), never in a task run — trust follows the maintainer's merge.
- b: Any run's base, integration branches included — refills mid-story; agent-written code that no human merged writes the cache.
- c: The host, outside containers — no image needed; host-arch binaries (protoc, SWC) land in the cache and the host runs project code.
- recommended: a
- decided: a 2026-12-26 by the coordinating session "Specter setup workflows" (chat relay, #861; not yet seen by the maintainer)

### Q7 What happens when the cache does not match the code?
- a: The stamp's lock-file hashes against the base journal `stale`; a red gate with a cache-miss line halts `infra` naming the refill — no false stops, and a task that adds a dependency is held, not failed three times.
- b: Halt whenever a lock file differs from the stamp — catches every drift early; stops every task after one that touched a `pom.xml`.
- c: Nothing: a red gate is a red gate — no code; fix rounds an agent cannot win.
- recommended: a
- decided: a 2026-12-26 by the coordinating session "Specter setup workflows" (chat relay, #861; not yet seen by the maintainer)

### Q8 When is the cache mounted?
- a: Whenever `gate_cache` is set — the key says the project wants it; `runs_maven` goes; every round pays the copy.
- b: Only when a row names `mvn`, `mvnw`, `npm` or `npx` (today's `runs_maven`, widened) — skips the copy for other rows; a word list to keep in step with tools.
- recommended: a
- decided: a 2026-12-26 by the coordinating session "Specter setup workflows" (chat relay, #861; not yet seen by the maintainer)

### Q9 What is the key's default, and how does acme move?
- a: No default (no cache); acme's factory eval names its own `gate_cache`, filled by the new command; G5 keeps `specter-acme-m2` — one path for every project; a config that relied on the old volume must add the key.
- b: Default `specter-acme-m2` for one release, with a warning — nothing breaks at once; the shared name lives on, and its layout differs from the new one.
- recommended: a
- decided: a 2026-12-26 by the coordinating session "Specter setup workflows" (chat relay, #861; not yet seen by the maintainer)

### Q10 What happens to the box's cache?
- a: The box keeps `specter-box-m2`; the README seeds it from the project cache's `m2/`; a per-project box cache is a follow-up — no box change.
- b: A per-project `box_cache` key now — no cross-project jars in the box; another key and seeding step.
- recommended: a
- decided: a 2026-12-26 by the coordinating session "Specter setup workflows" (chat relay, #861; not yet seen by the maintainer)

### Q11 Are nested wrapper and Node pin files guarded?
Today `mvnw`, `mvnw.cmd` and `.mvn/*` are guarded only at the root, and `entry_scripts` reads `cd backend && ./mvnw` as the root's `mvnw`.
- a: Add `*/mvnw`, `*/mvnw.cmd`, `*/.mvn/*`, `.nvmrc`, `*/.nvmrc` to `GUARD_EXTRA` — a wrapper or Node change is a by-hand change wherever the wrapper lives; a task that bumps them is by hand.
- b: Leave as is — no change; a task can swap the nested wrapper the gate runs, or its distribution the cache lacks.
- recommended: a
- decided: a 2026-12-26 by the coordinating session "Specter setup workflows" (chat relay, #861; not yet seen by the maintainer)

### Q12 How do npm and Maven run offline from the copied cache?
npm needs a writable cache, so the cache is copied into `$HOME/.npm` as `~/.m2` is.
- a: Rows say it (`npm ci --offline`, `./mvnw -o`) — no gate change; the rows cannot also fill the cache (Q5 a).
- b: The gate sets `npm_config_offline=true` and `MAVEN_ARGS=--offline` when it has no network; rows stay plain (`npm ci`, `./mvnw`) — the same rows fill and gate; Maven before 3.9 ignores `MAVEN_ARGS` (harmless).
- c: `--prefer-offline` and no Maven flag — tolerant; a miss tries the network and fails slowly with resolver errors.
- recommended: b
- decided: b 2026-12-26 by the coordinating session "Specter setup workflows" (chat relay, #861; not yet seen by the maintainer)

## Tests

- Config (G6 config section): `gate_cache` bad type, bad name, `specter-box-m2`, `specter-jdk`, `specter-node`, a
  `LEFT`-shaped name, set with `runtime: host`; each exits 2 naming the key; a good name loads.
- Argv (`orchestrator/tests/gates_test.py`, `orchestrator/tests/gate_runtime_test.py`): `cache=None` equals today's argv
  without the acme mount; with a name, the `:ro` mount, and the offline variables only without `docker`; `--network none`
  without `docker` in every case.
- `PREP` (container section): copies each part that is there (a fresh fill volume has neither), nothing when not; the file-size limit still
  restored (the existing 12 MB case, its path renamed).
- Stamp check (new `orchestrator/tests/depcache_test.py`, fake docker): no volume, no stamp, bad JSON each halt `infra`
  with the command; a changed, added and removed lock file are listed as `stale`, unchanged ones are not; the inspect runs
  before any `docker run`.
- Fill (fake docker): the networked run's argv equals `gatebox.argv(...)`'s gate argv except the network (`bridge`, or the
  sidecar's), the cache mount without `:ro`, no offline variables and the `SAVE` tail (asserted item by item, so a second
  container path fails the test); no `--scope`; `SAVE` after a red run too; the proof run's argv is the plain gate argv;
  the host stamp deleted before the networked run, written only after a green proof, absent after a red one; `--ref`
  exported as given, else the default branch's tip.
- No task path to the fill (new `orchestrator/tests/fill_reach_test.py`, [REQ-V420-13]): `ast` over every
  `orchestrator/*.py` finds `depcache.fill` (attribute or `from depcache import fill`) only in `specter_run.py`'s `cache`
  branch, and an `argv(..., fill=)` call, a `FILL_PREP` name or a `from gatebox import FILL_PREP [as x]` nowhere outside
  `gatebox.py` and the body of `depcache.fill` (re-review D: `depcache.check` runs on every task path); a planted caller of
  each in a temp copy fails it.
- Cache misses (`orchestrator/tests/gates_test.py`): each `CACHE_MISS` line from the spike halts `infra` quoting it; a red
  without one returns 1 as today; a green with one is still green.
- Node (`orchestrator/tests/gate_runtime_test.py`): `.nvmrc` `22.22.1`, `v22.22.1`, a comment line first; `lts/*`, `22`, two
  versions, a symlink each halt `decision`; no file journals `none`; the install argv and the gate's mount only with a version.
- Guards (G6): `backend/mvnw`, `backend/.mvn/wrapper/maven-wrapper.properties`, `.nvmrc`, `frontend/.nvmrc` are guarded hits.
- Box (o6): with `gate_cache` set, no box argv names it.
- Live (task 7): [REQ-V420-05]'s report.

## Rollout / rollback

Opt-in per project: a config without `gate_cache` and a repo without `.nvmrc` get no cache and no Node (the one visible
change: no acme volume mounted, behaviour delta 1). To switch on: build `specter-toolchain:0.2`, add `gate_cache` to the
run config, run `specter_run.py cache`, add `.nvmrc` for Node. Rollback: remove the key (the gate mounts nothing), or
revert the commit; the volumes stay until removed by hand (`docker volume rm <name> specter-node`), never by `cleanup`.

## Spec and doc impact ([REQ-V420-11])

- `docs/run-the-factory.md` "Before the first run" (the toolchain tag) and "Onboard a repository" (a new step: set
  `gate_cache`, run `specter_run.py cache`, again when lock files change or a run holds on a cache miss).
- `docs/factory-config.md`: the `gate_cache` row; the `gate_image` and `gate_docker` rows' image tags if they move.
- `docs/guardrails.md` layer 1: the gate-container row (the configured cache, `specter-node` read-only, the offline
  variables, the fill's network and commit policy) and the box-cache row; its Gap column loses "cache name is acme's".
- `orchestrator/README.md` "Container runtime": the toolchain build line's tag, step 2's seeding source.
- `examples/acme-shop/eval/README.md`, `examples/acme-shop/README.md`: the factory eval's cache.
- `CHANGELOG.md`: one entry, with the upgrade step (set `gate_cache`, run `specter_run.py cache`), which #863's
  0.17.0 notes carry too.
- No `domains/` in specter's own `.specs/`; no kit change (nothing installed into projects changes).

## Touches

### Task 2
- **Touches:** new `docs/evals/<date>-gate-dep-cache-spike.md`, this design.md's spike table.

### Task 3
- **Touches:** `orchestrator/core.py` (`load_config`), `orchestrator/gatebox.py` (`GATE_M2`, `runs_maven`, `argv`, `PREP`),
  `orchestrator/gaterun.py` (`Gates.gate_container`), `orchestrator/operations.py` (`Operations.tip_run`),
  `orchestrator/workspace.py` (`GUARD_EXTRA`), `orchestrator/tests/gates_test.py`, `orchestrator/tests/gate_runtime_test.py`,
  `orchestrator/tests/operations_tip_test.py`, `orchestrator/tests/config_test.py`, `orchestrator/tests/sections/container.sh`,
  `orchestrator/tests/sections/config.sh`.

### Task 4
- **Touches:** new `orchestrator/depcache.py`, new `orchestrator/tests/depcache_test.py`, new `orchestrator/tests/fill_reach_test.py`,
  `orchestrator/gatebox.py` (`argv(fill=)`, `SAVE`), `orchestrator/specter_run.py`
  (the `cache` subcommand), `orchestrator/prepare.py` (`Prepare.prepare`), `orchestrator/operations.py` (`Operations.tip_run`),
  `orchestrator/gaterun.py` (`CACHE_MISS`, `Gates.gates`), `orchestrator/tests/gates_test.py`.

### Task 5
- **Touches:** `orchestrator/toolchain.py` (`node`, `prep_node`, `mount_node`, `IMAGE`), `orchestrator/container/gate.Dockerfile`
  (toolchain stage), `orchestrator/gatebox.py` (`argv`), `orchestrator/prepare.py`, `orchestrator/operations.py`,
  `orchestrator/tests/gate_runtime_test.py`.

### Task 6
- **Touches:** `docs/run-the-factory.md`, `docs/factory-config.md`, `docs/guardrails.md`, `orchestrator/README.md`,
  `examples/acme-shop/README.md`, `examples/acme-shop/eval/README.md`, `examples/acme-shop/eval/sandbox.sh`, `CHANGELOG.md`.

### Task 7
- **Touches:** new `docs/evals/<date>-gate-dep-cache.md`.

### Task 8
- **Touches:** a comment on #863 (no file); later, the confirming run's lines on #863.
