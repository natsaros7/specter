# v420 Gate dependency caches: one read-only cache per project (Maven, npm) and a pinned Node — Requirements

Status: In progress 2026-12-26 (Q1 to Q12 decided 2026-12-26 by the coordinating session "Specter setup workflows" on the
recommendations, with four conditions folded in; the maintainer has not reviewed them yet; see design.md Decisions)
Tracker: #861. Branch `feat/861-gate-dep-caches` from `main`. Size M: one config key, a module that fills and checks the
cache (`orchestrator/depcache.py`), the gate's mount and copy, a Node pin read like `.sdkmanrc`, one subcommand, the
selftest migration, four docs. Trust layer throughout (`orchestrator/*` is guarded, the gate container is layer 1): built
by hand on deep, one deep review.

## In short

| | Today (`1bf39ee`) | After |
|---|---|---|
| Which cache a gate gets | one Docker volume for every project, named for the acme example, in a constant | the volume the project's config names; none named, none mounted |
| What it holds | Maven only (`repository/`, `wrapper/dists`) | Maven and the npm cache, and a stamp saying which commit filled it |
| Who fills it | nobody in the factory: by hand, or acme's own build script | one command, at onboarding and when the lock files change, from a commit the maintainer trusts |
| Node in the gate | none | the Node a project pins, installed once into a volume and mounted read-only (or one Node in the image: Q1) |
| A dependency the cache lacks | a red gate, then fix rounds an agent cannot win | a hold naming the refill command |
| The gate's network | `--network none` (open outbound with `gate_docker`) | unchanged |

## Why

Read at `1bf39ee` (specter `main`, 2026-12-26), and on this machine's Docker profiles the same day.

- **One cache, named for the example.** `orchestrator/gatebox.py` (line 29 at `1bf39ee`, `GATE_M2`, removed by this feature) is `specter-acme-m2`, with its own `shortcut:`
  saying to move it to a config key. `orchestrator/gatebox.py#argv` mounts it at `/m2ro` read-only when `m2` is true, and
  `orchestrator/gatebox.py#PREP` copies `/m2ro` into `$HOME/.m2` before the rows run. Both callers pass
  `m2=gatebox.runs_maven(...)` (`orchestrator/gaterun.py#Gates.gate_container`, `orchestrator/operations.py#Operations.tip_run`), and
  `orchestrator/gatebox.py` (lines 60-66 at `1bf39ee`, `runs_maven`, removed by this feature) is true only when a Gates row names `mvn` or `mvnw`. Checked: `rg GATE_M2` finds
  only `gatebox.py`; the literal `specter-acme-m2` is also in the comment on `orchestrator/core.py#BOX_M2`, five test files and the acme docs.
- **It is empty where the factory runs.** On the `factory` Colima profile the volume holds 4 KB (an empty directory,
  created 2026-12-11); on the `default` profile it holds 195 MiB (`repository/`, `wrapper/`, filled 2026-11-25 by acme's
  build). Checked with `du -sk` in a `--network none` container on each profile. So on the profile the factory uses, a
  Maven gate at `--network none` has nothing to resolve from.
- **A networked gate downloads everything, every run.** With `gate_docker` the gate joins its sidecar's network namespace,
  which has open outbound (`docs/guardrails.md` layer 1, the gate-container row). The cache is still mounted and copied
  (`argv` mounts it whatever `docker` is), but an empty cache gives the run nothing, so `./mvnw` fetches the Maven
  distribution and every dependency into a throwaway `~/.m2` on each gate run.
- **The acme precedent fills by running the build with network.** `examples/acme-shop/scripts/mvnw-docker.sh:14` mounts
  the volume read-write only with `ACME_M2_SEED=1` and runs `./mvnw "$@"` (acme's README runs `verify`) in
  `azul/zulu-openjdk:21` on the default bridge; every other run mounts it read-only and copies it in
  (`examples/acme-shop/scripts/mvnw-docker.sh:15`). It is not the gate image and not `dependency:go-offline`.
- **The wrapper keeps its distribution in the cache.** A script-only wrapper reads `MAVEN_USER_HOME`, default `$HOME/.m2`,
  and runs the distribution from `wrapper/dists/<name>/<hash of distributionUrl>` (`examples/acme-shop/mvnw:145`,
  `examples/acme-shop/mvnw:146`); acme's is 3.3.4, `only-script`
  (`examples/acme-shop/.mvn/wrapper/maven-wrapper.properties:1`). Offline, `mvnw` works only when that directory is in the cache.
- **The gate image has no Node.** `specter-gate:0.2` is the box plus the docker CLI, `nc` and `jq`
  (`orchestrator/container/gate.Dockerfile` (line 25 at `1bf39ee`)); the box is `eclipse-temurin:21.0.13_9-jdk-noble` with git, python3, curl
  and the Claude Code binary (`orchestrator/container/Dockerfile:3`). On `factory`: `java -version` 21.0.13, `javac` and
  `curl` present, no `node`, `npm` or `mvn`.
- **A pinned toolchain already has a shape.** v320 reads the base's root `.sdkmanrc` (`orchestrator/toolchain.py#jdk`),
  installs that JDK once into `specter-jdk` from a short container on the default bridge (`orchestrator/toolchain.py#prep`),
  and mounts it read-only in box and gate (`orchestrator/toolchain.py#mount`); `.sdkmanrc` is guarded
  (`orchestrator/workspace.py#GUARD_EXTRA`).
- **The box's cache is separate and must stay so.** The box mounts its own writable `specter-box-m2`
  (`orchestrator/core.py#box_cmd`, `orchestrator/core.py#BOX_M2`); guardrails layer 1 says the box never mounts the gates'
  cache, proven by a test that looks for the literal acme name (`orchestrator/tests/sections/container.sh` (line 41 at `1bf39ee`)).
- **The wrapper is guarded only at the root.** `GUARD_EXTRA` holds `mvnw`, `mvnw.cmd` and `.mvn/*`
  (`orchestrator/workspace.py#GUARD_EXTRA`); a project whose wrapper lives in `backend/` has neither guarded. And
  `orchestrator/gatebox.py#entry_scripts` reads `cd backend && ./mvnw ...` as the entry script `mvnw` at the root: it does
  not follow `cd`.
- **What the asking project needs** (#861): `npm run lint` and `npm run build` rows in a `frontend/` folder, and
  `cd backend && ./mvnw -B ...` rows from a script-only wrapper, all in the gate container at `--network none`.

## User story

As the maintainer of a Maven + npm project on the factory, I want its gates, backend and frontend, to pass in the gate
container with no network, from a cache I filled once from a commit I trust, so that the factory checks every task the way
my own build does, and a missing dependency stops the task with a clear next step instead of burning fix rounds.

## Decisions

Q1 to Q12 are decided (design.md `## Decisions`, every recommended option, Q12 `b`). The coordinator's conditions, folded
in: the fill runs only at the default branch's tip or at a `--ref` the maintainer names, never on a commit a task run made,
and the cache is never writable in a gate or a box ([REQ-V420-04], [REQ-V420-13]); the fill reuses the gate's own
`docker run` with the network switched on, no second container path ([REQ-V420-04]); the upgrade step goes into #863's
0.17.0 notes and the first live gate after the upgrade confirms it ([REQ-V420-14]).

## Requirements

Terms: **the cache** is the Docker volume a project's config names. **A fill** is one run of the fill command. **The
stamp** is the file a verified fill writes last into the cache. **A gate run** is one gate container (a task round's, or
the story tip's).

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V420-01] | **A spike measures the fill before the build.** On `factory`, by hand: a Maven-wrapper project and an npm fixture with a `package-lock.json` get a cache filled by a networked gate-image run, then pass their rows in a gate-shaped `--network none` container from it. The report records the volume's size, the per-run copy time, what `dependency:go-offline` alone leaves out, and the exact words Maven, `mvnw` and npm print on a cache miss. | `docs/evals/<date>-gate-dep-cache-spike.md` holds the commands and output; design.md's spike table is filled from it, with no `spike: pending` left |
| [REQ-V420-02] | **The cache is a config key, not a constant.** `gate_cache` (optional, no default) SHALL name a Docker volume: `[a-z0-9][a-z0-9_.-]{1,63}`, not `specter-box-m2`, not a toolchain volume, not a name the cleanup sweep would remove (`orchestrator/operations.py#LEFT`); it needs `runtime: container`. Else `load_config` exits 2 naming the key. `GATE_M2` and every literal `specter-acme-m2` outside the acme example and G5 are gone. | G6 (config section): each bad value exits 2 naming `gate_cache`; a good one loads; `rg 'specter-acme-m2' orchestrator/` finds nothing; `tests/docs_check.py` (G4) passes with the new row |
| [REQ-V420-03] | **Gates mount it read-only and copy it in.** With `gate_cache` set, both gate callers SHALL mount the cache read-only, and `PREP` SHALL copy its Maven part into `$HOME/.m2` and its npm part into `$HOME/.npm` before the rows run; on a gate run without `gate_docker` the gate SHALL set `npm_config_offline=true` and `MAVEN_ARGS=--offline`. Without the key, no cache mount and no offline variables. A missing volume or stamp at the run's start SHALL halt `infra` naming the fill command, before the first dispatch. The stamp is a host file (`~/.specter-run/caches/<volume>.json`), read and written by the orchestrator, never by a container. | G6 (fake docker): the argv with and without the key, with and without `gate_docker`; `PREP` copies both parts and only when mounted; a missing volume or stamp halts `infra` with the command in the line |
| [REQ-V420-04] | **One command fills it, only from the default branch's tip or a commit the maintainer names.** `specter_run.py cache` SHALL export the tip of `origin/<default branch>`, or the `--ref <sha>` the maintainer gives on the command line, and nothing else: never a commit a task run made, never from inside a task run. It SHALL run that commit's Gates rows once through `gatebox.argv`, the gate's own `docker run`, with only the network switched on (the default bridge, or the sidecar with `gate_docker`) and the cache read-write, saving that run's `$HOME/.m2` and `$HOME/.npm` into it; then run the rows again as a normal `--network none` gate run with the cache read-only; and write the stamp only when that second run is green. There is no second container path. It SHALL exit 0 then, else 1 with both verdict lines. Outside the fill the cache is never writable: every gate mounts it read-only, the box never mounts it. | G6 (fake docker): both runs' argv come from `gatebox.argv` and differ only in the network, the cache mount mode, the offline variables and the save step; the stamp written only on green, none on red; `--ref` used as given, else the default branch's tip; the live run in [REQ-V420-05] |
| [REQ-V420-05] | **A Maven-wrapper project and an npm project pass offline from it.** On `factory`, in container runtime and without `gate_docker`, a factory gate run on a Maven-wrapper project and one on a fixture with a `package-lock.json` whose rows are `npm ci` and `npm run build` (offline through `npm_config_offline`, which is `npm ci --offline`), each with its own `gate_cache` filled by `specter_run.py cache`, SHALL be green with `--network none` in the argv. | `docs/evals/<date>-gate-dep-cache.md`: the fill's output, each green Gates block, the gate argv showing `--network none` and the cache `:ro`, the volumes' sizes |
| [REQ-V420-06] | **The gate runs the Node the project pins.** In container runtime, before the first dispatch and before the tip gate, the orchestrator SHALL read the base's root `.nvmrc` (a regular file, never a link): its first line that is not blank or `#`, fully matching `v?[0-9]+\.[0-9]+\.[0-9]+`, else halt `decision` naming the file. It SHALL install that Node once into the `specter-node` volume from a short `specter-toolchain` container on the default bridge (the official linux tarball for the VM's architecture, checked against the release's `SHASUMS256.txt`, a `.specter-ok` marker last) and mount it read-only in the gate with its `bin` first on `PATH`. No `.nvmrc`: no Node, journaled `toolchain` with `node: "none"`. | G6 (fake docker): an id, a malformed file halting naming it, no file journaling `none`; the gate argv mounts `specter-node` `:ro` only with an id; the live run's journal shows the Node version |
| [REQ-V420-07] | **Stale and missing caches are named, not blamed on the code.** At the run's start the orchestrator SHALL journal `dep_cache` with the volume, the stamp's commit and the lock files (`package-lock.json`, `pom.xml`, `.mvn/wrapper/maven-wrapper.properties`, `.nvmrc`, any depth) whose hash at the base differs from the stamp's. A red gate run whose output holds a cache-miss line (the spike's wording for Maven, `mvnw` and npm) SHALL halt `infra` quoting that line and naming the fill command, not start a fix round. | G6: a changed lock file is listed, an unchanged one is not; each cache-miss line halts `infra` quoting it; a red gate without one goes to the fix round as today |
| [REQ-V420-08] | **The box never mounts a cache a gate reads.** The box SHALL keep its own `specter-box-m2` and never mount the configured `gate_cache`; no container but the fill writes to it. | G6 o6: with `gate_cache` set, no box argv names it (the check reads the configured name, not a literal) |
| [REQ-V420-09] | **The files that pick what the cache holds are guarded.** `GUARD_EXTRA` SHALL also hold `*/mvnw`, `*/mvnw.cmd`, `*/.mvn/*`, `.nvmrc` and `*/.nvmrc`: a wrapper or Node change is a by-hand change, as `.sdkmanrc` is. | G6: a diff touching `backend/.mvn/wrapper/maven-wrapper.properties` or `.nvmrc` is a guarded hit |
| [REQ-V420-10] | **The acme example and the selftests move to the key.** Acme's factory docs (eval README, container trial) SHALL name a `gate_cache` filled by `specter_run.py cache`; `examples/acme-shop/eval/sandbox.sh --container` SHALL leave the Maven rows as `./mvnw ...` (the gate supplies `--offline`, and a row's own `-o` would stop the fill). G5's `specter-acme-m2` stays G5's own, and `examples/acme-shop/scripts/mvnw-docker.sh` and `tests/acme-build.sh` stay unchanged. The selftests SHALL pass the key where they relied on the constant. | G6 and G3 green; `rg specter-acme-m2` hits only the acme example, `tests/acme-build.sh`, the CHANGELOG and dated reports |
| [REQ-V420-11] | **The docs say how a project sets this up.** `docs/run-the-factory.md` "Onboard a repository" SHALL have the fill step and when to run it again; `docs/factory-config.md` the `gate_cache` row; `docs/guardrails.md` layer 1 the gate-container row (the configured cache, the fill's trust, `specter-node` read-only) and the box-cache row; `orchestrator/README.md` the box-cache seeding from the project's cache; `CHANGELOG.md` one entry. A frontend note SHALL say that a build fetching at build time (web fonts, telemetry) fails at `--network none`. | `spec_lint --cites` 0 FAIL; `tests/docs_check.py` and `tests/org_check.py` exit 0 |
| [REQ-V420-13] | **No task-run code path reaches the fill.** Only `specter_run.py`'s `cache` subcommand SHALL call `depcache.fill`; no module a task run, a tip gate, the organizer or the spec station loads SHALL reference it. | G6: a test reads every `orchestrator/*.py` with `ast` and finds `depcache.fill` named only in `specter_run.py`'s `cache` branch; the same test fails on a planted caller |
| [REQ-V420-14] | **The upgrade says how to keep a Maven gate's cache.** #863's 0.17.0 upgrade notes SHALL carry the step (set `gate_cache`, run `specter_run.py cache` once before the first gate), posted as a comment on #863; the first live gate after the upgrade SHALL confirm it with a green offline gate from the filled cache. | the comment on #863; the confirming run's journal lines (`dep_cache`, the green Gates block), recorded on #863 when that run happens |
| [REQ-V420-12] | **Nothing else changes.** With `gate_cache` unset and no `.nvmrc`, a gate run's argv SHALL be today's minus the acme mount; `gate_docker`'s sidecar, the gate's `--network none`, and the box's argv are unchanged. | Existing G6 tests pass with only the acme-mount expectations edited; the argv test without the key equals today's minus `-v specter-acme-m2:/m2ro:ro` |

## Behaviour deltas — sign-off

| Delta | Impact | Decision |
|---|---|---|
| A config without `gate_cache` mounts no Maven cache (today: the acme volume, whenever a row names Maven) | a run config that relied on the shared volume must name it; on `factory` it was empty anyway | decided by the coordinating session 2026-12-26 (Q9); the maintainer's sign-off pending |
| The cache is mounted for every gate run when the key is set (today: only when a row names Maven) | a project that sets the key pays the copy on every round | decided by the coordinating session 2026-12-26 (Q8); the maintainer's sign-off pending |
| A red offline gate with a cache-miss line halts `infra` (today: a fix round) | a task that adds a dependency is held for a refill instead of failing three rounds | decided by the coordinating session 2026-12-26 (Q7); the maintainer's sign-off pending |

## Out of scope

- **Node, npm or a dependency cache in the agent box.** The box reaches only `egress_allow` hosts and has no Node; its
  builder leaves the frontend build to the gates (#759). A per-project box cache is a follow-up (Q10).
- **pnpm, Yarn, Gradle, pip.** npm and Maven only; the layout leaves room for a third directory.
- **A Node pin read from `engines` or a build-plugin property.** Only a root `.nvmrc` with an exact version (Q2).
- **Container images a gate pulls** (Testcontainers, compose): the sidecar's own shortcut, unchanged.
- **Refilling automatically**, a lock on concurrent fills, size caps on the cache: `shortcut:` comments.
- **The asking project's own setup** (its wrapper, `.nvmrc`, rows): that repository's session.
- **A release.** The maintainer's.

## Open decisions

None open. Q1 to Q12 are decided (design.md); the maintainer may still overturn any of them.
