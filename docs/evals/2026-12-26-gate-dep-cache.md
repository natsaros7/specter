# 2026-12-26 v420 live proof: gate dependency caches on factory (#861)

[REQ-V420-05] (`.specs/features/v420-offline-caches/requirements.md`). The branch `feat/861-gate-dep-caches` at `d10d0984`, run
by hand on the `factory` Colima profile, beside live factory gate containers that were left alone. The volumes made here are
named `spike861-*`, and so are the gate-run containers; the fill's own `--rm` containers take the code's names
(`specter-<run id>-cache-fill`, `-proof`, `-node`). The constant `specter-node` volume did not exist before. It was removed
afterwards, as were the `spike861-*` volumes and the `specter-toolchain:0.2` tag.

## Subject

Two fixtures cut from one private project that pins a Maven wrapper (`backend/mvnw`, Maven 3.9.9) and has an npm frontend
(`frontend/package-lock.json`, 546 packages). Each is a local clone whose default branch (`master`, on a local bare origin)
carries one commit that sets its Gates rows. Its root `.sdkmanrc` is removed, so the live `specter-jdk` volume is never mounted
and the gate image's JDK 21 compiles:

| Fixture | Gates rows | Pins |
|---|---|---|
| Maven | G1 `python3 .specs/kit/scripts/spec_lint.py`, G2 `cd backend && ./mvnw -B test-compile` | the wrapper |
| npm | G1 `node --version`, G2 `cd frontend && npm ci`, G3 `cd frontend && npm run build` | root `.nvmrc` `22.22.1` |

Its test rows need Docker (Testcontainers), so they are left out: a fill without `gate_docker` stops at a red row (see the
spike, `docs/evals/2026-12-26-gate-dep-cache-spike.md`).

Config: `orchestrator/config.container.example.json` with `gate_image: specter-gate:0.2`, `gate_cpus: 4` and
`gate_cache: spike861-mvn-cache` or `spike861-npm-cache`. The state folder is a `spike861` folder under `~/.specter-run`
(written `<state>` below), so no stamp, journal or work folder lands in the factory's own.

## The fill

`cd <sandbox> && python3 <specter>/orchestrator/specter_run.py --config <config> cache` (no `--ref`: origin's default branch).

```
cache fill: rc 0, - verdict: ready (2 passed)
cache proof: rc 0, - verdict: ready (2 passed)
cache: spike861-mvn-cache filled from origin/master (7c001ae1b923) and proven offline
```

```
cache fill: rc 0, - verdict: ready (3 passed)
cache proof: rc 0, - verdict: ready (3 passed)
cache: spike861-npm-cache filled from origin/master (da60e6903e08) and proven offline
```

| Fixture | Whole command | Fill (networked) | Proof (offline) | Toolchain |
|---|---|---|---|---|
| Maven | 54 s | 33 s | 7 s | `jdk: image`, `node: none` |
| npm | 113 s | 61 s | 40 s | `node: 22.22.1`, `hit: false`, 3.0 s |

The stamp `<state>/caches/spike861-mvn-cache.json` records the commit, `origin/master`, the fill time and five lock files as
git blob ids (two `pom.xml` below the root, the root `pom.xml`, the wrapper properties, `package-lock.json`).

## The offline gate run

`gate.py` in the scratch folder (not committed) builds one gate run through `orchestrator/gatebox.py#argv`, the call
`orchestrator/gaterun.py#Gates` and `orchestrator/operations.py` make, after `orchestrator/depcache.py#check` and
`orchestrator/toolchain.py#prep_node`, and runs it with `gatebox.run`. The npm argv (the PREP script elided):

```
docker run --rm --init --name spike861-gate-npm --user 502:20 --memory 4g --cpus 4 --pids-limit 1024 --network none
  --cap-drop ALL --security-opt no-new-privileges -e HOME=/tmp -e GATES_PASS_OUTPUT=1
  -e npm_config_offline=true -e MAVEN_ARGS=--offline
  -v <state>/work/spike861-gate-npm/base:<same>:ro -v <state>/work/spike861-gate-npm/tree:<same>:ro
  -v spike861-npm-cache:/home/agent/.m2:ro -w <state>/work/spike861-gate-npm/tree
  -v specter-node:/opt/specter-node:ro -e NODE_HOME=/opt/specter-node/22.22.1
  specter-gate:0.2 timeout -k 10 2730 sh -c '<PREP>' sh python3 -I -B <base>/.specs/kit/scripts/gates.py --specs .specs
  --file <base>/.specs/steering/spec-rules.md
```

The Maven argv is the same with `spike861-mvn-cache` and no Node mount.

```
### Gates
- G1 Spec lint: pass (spec-lint: 0 FAIL across 4 feature(s))
- G2 Compile (main and test): pass ([INFO] Finished at: 2026-12-26T10:03:55Z)
- started at: 7c001ae
- commit: 7c001ae
- verdict: ready (2 passed)
```

```
### Gates
- G1 Node: pass (v22.22.1)
- G2 Install: pass (found 0 vulnerabilities)
- G3 Build: pass (ƒ  (Dynamic)  server-rendered on demand)
- started at: da60e69
- commit: da60e69
- verdict: ready (3 passed)
```

The journal: `dep_cache` with `stale: []` for each, and `toolchain` `node: 22.22.1`, `hit: true`, 0.7 s on the npm run.

## A miss, on purpose

The npm fixture against the Maven fixture's cache (`gate.py ... spike861-mvn-cache`), whose `npm/` is empty:

```
- G1 Node: pass (v22.22.1)
- G2 Install: FAIL (exit 1)
- G3 Build: not run
- verdict: not ready (1 failed, 1 not run)
```

`gaterun.cache_miss` returns `npm error code ENOTCACHED`, the line both gate callers quote in their `infra` hold, and
`dep_cache` lists `stale: [".nvmrc"]`, the one lock file that differs from that cache's fill.

## Volumes

| Volume | `m2/` | `npm/` |
|---|---|---|
| `spike861-mvn-cache` | 137 MB | 4 KB |
| `spike861-npm-cache` | 4 KB | 212 MB |
| `specter-node` | 202 MB (`22.22.1`) | |

`specter-toolchain:0.2` built from `orchestrator/container/gate.Dockerfile` in 22 s; its `/opt/specter-node` is owned by `sdk`,
so the fresh `specter-node` volume took that owner and the install wrote into it.

## Not shown

- A run of `specter_run.py task` end to end: the gate run above calls the same `gatebox.argv`, and the selftests (G6 o6, o7,
  o30) cover the callers' wiring with a fake docker.
- A fill with `gate_docker` (the sidecar path), so the subject's Testcontainers rows were not filled.
- A Maven miss in a live run: the spike recorded its line (`... in offline mode and the artifact ... has not been downloaded
  from it before`), which `CACHE_MISS` matches (`orchestrator/tests/depcache_test.py`).
