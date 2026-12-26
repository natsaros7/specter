# Gate dependency cache spike on `factory` (v420 task 2, #861), 2026-12-26

**Result: done, the design holds with two changes.** Filling a cache by running a project's own rows with network, then
running them offline from a read-only copy, works for Maven (script-only wrapper 3.4.0, Maven 3.9.9) and npm (Node
22.22.1, npm 10.9.4). `dependency:go-offline` alone does not: offline, the compile row fails on two artifacts it never
fetched. The copy into a gate's HOME costs about a third of a second. The two changes: a fresh volume is writable by the
gate's host uid only when it is mounted on a directory the image already makes world-writable, and the toolchain image
needs a directory its user owns for Node.

Subject: a project that pins a Maven wrapper (`backend/mvnw`, 3.4.0 `only-script`) and an npm frontend (`frontend/`,
`package-lock.json` with 546 resolved packages, Next.js 16). Its rows: `./mvnw -B test-compile`, `./mvnw -B test`,
`./mvnw -B clean verify ...` in `backend/`. The frontend rows `npm ci`, `npm run lint` and `npm run build` are the
project's own scripts; it plans them as Gates rows. The subject was read only, exported to the spike folder. Every
container and volume was named `spike861-*` and removed after the spike; the factory's own gate containers in the same
VM were not touched.

| Number | Value |
|---|---|
| Maven fill, rows with network (3 rows) | 119 s in all (test-compile 32 s, test 38 s, verify 39 s); `~/.m2` 145 MB, wrapper dist `apache-maven-3.9.9` included |
| Maven fill, `dependency:go-offline` only | 33 s; `~/.m2` 207 MB |
| Offline from the rows cache | test-compile green in 5 s; test and verify red on Testcontainers (no Docker in a gate without `gate_docker`), with no resolution error |
| Offline from the `go-offline` cache | every row red in 1 to 2 s: `j2objc-annotations:3.0.0` and `google-http-client:2.2.1` never fetched |
| npm fill, rows with network | `npm ci` 44 s, lint 6 s, build 12 s; `~/.npm` 212 MB (`node_modules` 737 MB, not cached) |
| npm offline from the cache (`npm_config_offline=true`) | `npm ci` 12 s, lint 10 s, build 17 s, all green |
| Copy-in per gate round (m2 145 MB + npm 212 MB, 3712 files) | 1034, 367, 333 ms (first run cold) |
| Save into the volume (inside the fill container) | under 1 s each |
| Node 22.22.1 install into a volume (toolchain image, default bridge) | miss 3 s, hit 0 s; 202 MB |

## Cache-miss lines (exact)

Maven, `MAVEN_ARGS=--offline`, an artifact not in the cache (one line per artifact):

```
[ERROR] 	Cannot access central (https://repo.maven.apache.org/maven2) in offline mode and the artifact com.google.j2objc:j2objc-annotations:jar:3.0.0 has not been downloaded from it before.
```

The script-only wrapper 3.4.0 at `--network none` without its distribution in the cache (its Java installer, retrying):

```
Warning: repo.maven.apache.org, retrying in 1s
Warning: repo.maven.apache.org, retrying in 2s
Error: repo.maven.apache.org
Failed to install the Maven distribution
```

The 3.3.x wrapper (acme's) dies with `curl: Failed to fetch <distributionUrl>` or `wget: Failed to fetch <distributionUrl>`
instead (`examples/acme-shop/mvnw:199`); not run here.

npm, `npm_config_offline=true`, a package not in the cache:

```
npm error code ENOTCACHED
npm error request to https://registry.npmjs.org/zod-validation-error/-/zod-validation-error-4.0.2.tgz failed: cache mode is 'only-if-cached' but no cached response is available.
```

## What else it showed

- **`MAVEN_ARGS` passes through the wrapper.** With `MAVEN_ARGS=--offline` Maven reports "in offline mode". Without it, a
  `--network none` run from the rows cache is green as well (5 s); the variable makes a miss fail at once with the line
  above.
- **npm without the offline variable hangs, then crashes.** At `--network none` with an empty cache, plain `npm ci` ran
  141 s and ended in `npm error Exit handler never called!`. With `npm_config_offline=true` it fails in under a second
  with `ENOTCACHED`. Q12 b (the gate sets it) is the right default.
- **A red row cuts the fill short.** The verify row stopped at the failing tests, so whatever the later phases resolve
  was never fetched. A project whose rows need Docker must run its fill with `gate_docker`, like its gates; the fill uses
  the gate's own path, so it gets the sidecar. Not exercised here: the sidecar path is v320's and unchanged.
- **Volume permissions.** A new volume mounted at a path the image lacks (`/cache`) is root's, mode 755, and the gate's
  host uid cannot write it (`touch: cannot touch '/cache/x': Permission denied`). Mounted at `/home/agent/.m2`, which
  the box image makes 0777 and is empty, the volume takes that mode and the uid writes it. The fill mounts there; a gate
  mounts the same path read-only. The same holds for the toolchain image: a Node volume at `/opt/specter-node` is root's
  and the image's `sdk` user cannot write it (`mkdir: cannot create directory '/opt/specter-node/22.22.1': Permission
  denied`), so the toolchain stage creates that directory owned by `sdk` (tag `specter-toolchain:0.2`). The spike mounted
  the Node volume on the image's existing `sdk`-owned java directory instead.

## Transcript

Commands trimmed. `$S` is `~/.specter-run/work/spike861`, the VM-shared folder; `run NAME NET ARGS -- CMD` is a
gate-shaped `docker run` (`--rm --init`, `--user 502:20`, `--memory 4g --cpus 4 --pids-limit 1024`, `--cap-drop ALL`,
`no-new-privileges`, `HOME=/tmp`, the export read-only) of `specter-gate:0.2`, on `DOCKER_HOST` the `factory` profile.

```
run perm none -v spike861-perm:/cache            -- touch /cache/x            # Permission denied
run perm none -v spike861-perm:/home/agent/.m2   -- touch /home/agent/.m2/x   # ok
run mrows bridge -v spike861-m2rows:/home/agent/.m2 -- 'cp -R . $HOME/t; cd $HOME/t/backend; ./mvnw -B <row> (x3);
    cp -R $HOME/.m2/. /home/agent/.m2/m2/'
run mgo bridge -v spike861-m2go:/home/agent/.m2 -- '...; ./mvnw -B dependency:go-offline; cp -R $HOME/.m2/. /home/agent/.m2/m2/'
run off-<cache> none -e MAVEN_ARGS=--offline -v spike861-<cache>:/home/agent/.m2:ro -- 'cp -R /home/agent/.m2/m2/. $HOME/.m2/; ... rows'
run wmiss none -e MAVEN_ARGS=--offline -- './mvnw -B test-compile'                       # wrapper miss
docker run ... -v spike861-node:/opt/sdkman/candidates/java specter-toolchain:0.1 bash -c '<the design's Node script>' bash 22.22.1
run nfill bridge -v spike861-node:/opt/specter-node:ro -v spike861-npm:/home/agent/.m2 -- 'npm ci; npm run lint; npm run build;
    cp -R $HOME/.npm/. /home/agent/.m2/npm/'
run noff none -e npm_config_offline=true -v spike861-node:...:ro -v spike861-npm:/home/agent/.m2:ro -- 'cp ...; rows'
run nmiss none -e npm_config_offline=true ... -- 'npm ci'                               # ENOTCACHED
run nmiss2 none ... -- 'npm ci'                                                         # 141 s, Exit handler never called!
run copy none -v spike861-m2rows:/c/m:ro -v spike861-npm:/c/n:ro -- 'cp both into HOME' (x3)
```
