# Gate Docker spike on `factory` (v320 task 1, #728), 2026-12-20

**Result: done, no stop rule fired.** A per-run rootless Docker-in-Docker sidecar works on `factory`. It needs no
`--privileged` and no VM change. The flags are `seccomp=unconfined`, `apparmor=rootlesskit` (the VM's own shipped profile;
`apparmor=unconfined` fails here), `systempaths=unconfined` and `/dev/net/tun`. url-shortener's G1 and G3 rows fail at
47cd089, as Q14 predicts. In the host-path-exists form they pass in the gate container: G1 in 40 s (21 s with a seeded
cache), G3 in 485 to 1601 s. Two runs at once are both green. The JDK prep step works as designed (miss 20 s, hit 1 s, the
lock holds). The gate reaches the Mac's loopback through `host.lima.internal`. The values are in design.md's spike table
(`.specs/features/v320-gate-runtime/design.md`).

| Number | Value |
|---|---|
| Sidecar ready | 1 to 2 s |
| Sidecar removal (with inner images) | 0 to 1 s |
| G1 / G3 | 40 s cold, 21 s seeded / 485, 493, 1601 s (url-shortener's `go-offline` layer is 459 to 1575 s of it, in or out of a sidecar) |
| Prep miss / hit / two at once | 20 s / 1 s / 16 s each, one miss and one hit |
| Peak memory per gate run | sidecar 467 to 554 MiB, gate 673 to 822 MiB |
| Pulls per fresh gate run | 5; anonymous limit `100;w=3600` per source address |
| Gate reaches | Mac 127.0.0.1 services (yes), VM sshd (yes), default-bridge relay (no), Mac LAN (not measured, by rule) |

The transcript below was appended as the spike ran. Commands are trimmed, `$S` is the spike folder under
`~/.specter-run/v320/spike`, and the helper scripts (`sh/env.sh`, `sh/gate.sh`) stayed in that scratch folder.

---


Started 2026-12-20T21:55:55Z. Docker: DOCKER_HOST=unix://$HOME/.colima/factory/docker.sock (profile `factory`, shared with another session). url-shortener at 47cd089.

## Step 0: pull budget before the first pull
```
$ curl -sI -H "Authorization: Bearer <anon token>" https://registry-1.docker.io/v2/ratelimitpreview/test/manifests/latest | grep -i ratelimit
docker-ratelimit-source: <the Mac's public IPv6, redacted>
x-ratelimit-limit: 100;w=3600
ratelimit-limit: 100;w=3600
x-ratelimit-remaining: 100;w=3600
ratelimit-remaining: 100;w=3600
```

## Step 1: the VM
```
$ docker version / docker info
client 29.8.2 server 29.5.2 api 1.54
kernel=6.8.0-117-generic os=Ubuntu 24.04.4 LTS arch=aarch64 cpus=10 mem=18816729088 cgroup=cgroupfs/v2 storage=overlayfs security=[name=apparmor name=seccomp,profile=builtin name=cgroupns]
$ docker run --rm --label specter-run=spike-728 --name spike728-probe alpine:3 sh -c "uname -r; stat -fc %T /sys/fs/cgroup; cat /proc/sys/user/max_user_namespaces; cat /proc/sys/kernel/apparmor_restrict_unprivileged_userns; cat /proc/sys/kernel/unprivileged_userns_clone; free -m; nproc"
6.8.0-117-generic
UNKNOWN
max_user_namespaces=71604
apparmor_restrict_unprivileged_userns=1
unprivileged_userns_clone=1
ls: /sys/kernel/security/apparmor: No such file or directory
              total        used        free      shared  buff/cache   available
Mem:          17945         404        7099           1       10442       17275
Swap:             0           0           0
10
ls: /dev/fuse: No such file or directory
ls: /dev/net/tun: No such file or directory
$ time docker pull docker:29.10.2-dind-rootless@sha256:e56c5ebc87cf108b571f65b11955793eeeda593c7ef40565e368a222c28f9ad9
docker.io/library/docker:29.10.2-dind-rootless@sha256:e56c5ebc87cf108b571f65b11955793eeeda593c7ef40565e368a222c28f9ad9
pull_s=6
size=122236352 entrypoint=[dockerd-entrypoint.sh] cmd=[] user=rootless env=[PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin DOCKER_VERSION=29.10.2 DOCKER_BUILDX_VERSION=0.39.1 DOCKER_COMPOSE_VERSION=5.8.1 DOCKER_TLS_CERTDIR=/certs DIND_COMMIT=8d9e3502aba39127e4d12196dae16d306f76993d]
$ docker run --rm --entrypoint sh <dind-rootless> -c "id; cat /etc/subuid /etc/subgid; ls -l $(command -v newuidmap newgidmap); timeout -k 1 1 true && echo timeout-k-ok; timeout --help 2>&1 | head -3; docker version --format {{.Client.Version}}; ls /usr/local/libexec/docker/cli-plugins"
uid=1000(rootless) gid=1000(rootless) groups=1000(rootless)
subuid:
dockremap:165536:65536
rootless:100000:65536
subgid:
dockremap:165536:65536
rootless:100000:65536
-rwxr-xr-x    1 root     root         71200 Nov 25 06:37 /usr/bin/newuidmap
timeout-k-ok
/bin/busybox
cli 29.10.2
docker-buildx
docker-compose
Docker Compose version v5.8.1
github.com/docker/buildx v0.39.1 334b63fe2bb0f0e89a8fd067704a0d113f57ec25
3.25.1
containerd-shim-runc-v2
ctr
dind
docker
docker-compose
docker-entrypoint.sh
docker-init
docker-proxy
dockerd
dockerd-entrypoint.sh
modprobe
rootlesskit
runc
```

## Step 2: the sidecar

Entrypoint finding: with no args (or args starting with `-`) `dockerd-entrypoint.sh` adds `--host=tcp://0.0.0.0:2375` and appends ` -p 0.0.0.0:2375:2375/tcp` to `DOCKERD_ROOTLESS_ROOTLESSKIT_FLAGS`, so a caller's `-p 127.0.0.1:...` would sit beside a 0.0.0.0 forward. Passing `dockerd ...` as the first argument skips that branch: the env's flags are used as given.
```
(first try lost to zsh not word-splitting `$L`: every docker call said `unknown flag: --label specter-run`; nothing was created. The steps below run under bash from `sh/*.sh`.)
```
```
# attempt 1: minimal flag set (seccomp, apparmor, systempaths unconfined; /dev/fuse, /dev/net/tun)
sidecar spike728-a exited after 0s
Error response from daemon: No such container: spike728-a-docker
ok=0
```

Attempt 1 failed. Without `--rm` (container spike728-dbg, removed after) the log ends: `[rootlesskit:parent] error: failed to start the child: fork/exec /proc/self/exe: operation not permitted`.
Cause, probed with `unshare -Ur id` in alpine:3 (all with `--label specter-run=spike-728`):
```
apparmor=unconfined   seccomp=unconfined uid 1000: unshare: can't open '/proc/self/setgroups': Permission denied
apparmor=docker-default seccomp=unconfined uid 1000: uid=0(root) gid=0(root)
default seccomp + default apparmor, uid 1000:     unshare(0x10000000): Operation not permitted
```
The VM is Ubuntu 24.04 with `kernel.apparmor_restrict_unprivileged_userns=1`: an *unconfined* process that makes a user namespace is moved to the restricted `unprivileged_userns` profile. So `apparmor=unconfined` is what breaks rootless here; the container's own `docker-default` profile lets it through. Seccomp's default profile blocks `unshare(CLONE_NEWUSER)` for a capless process, so `seccomp=unconfined` stays.
```
# attempt 2: seccomp=unconfined, systempaths=unconfined, apparmor left at docker-default; /dev/fuse, /dev/net/tun
sidecar spike728-a not ready in 60s
ok=0
iptables v1.8.13 (nf_tables)
[rootlesskit:child ] error: failed to share mount point: /: permission denied
```

Attempt 2 failed: `[rootlesskit:child ] error: failed to share mount point: /: permission denied` (docker-default has `deny mount`). Probes for a profile that allows both a user namespace and mounts in it (`unshare -Urm sh -c 'mount -t tmpfs x /mnt'`, uid 1000, seccomp=unconfined):
```
apparmor=rootlesskit          mount-ok
apparmor=podman               mount-ok
apparmor=buildah              mount-ok
apparmor=unprivileged_userns  unshare(0x10020000): Operation not permitted
--privileged (uid 1000)       unshare: can't open '/proc/self/setgroups': Permission denied
```
So `--privileged` alone does **not** work here either (a privileged container is AppArmor-unconfined, and uid 1000 in it has no capabilities, so the userns restriction applies). Ubuntu 24.04's apparmor package ships and loads a `rootlesskit` profile (`flags=(unconfined)`, `userns,`), already on the VM: `--security-opt apparmor=rootlesskit` gives the sidecar an unconfined profile that may make user namespaces. No VM change, no sysctl, no `--privileged`.
```
# attempt 3: seccomp=unconfined, apparmor=rootlesskit, systempaths=unconfined; /dev/fuse, /dev/net/tun
sidecar spike728-a ready_s=2
ok=1
iptables v1.8.13 (nf_tables)
time="2026-12-20T22:09:51Z" level=warning msg="[rootlesskit:child ] failed to mount sysfs, falling back to read-only mount: operation not permitted"
[WARN  tini (70)] Tini is not running as PID 1 and isn't registered as a child subreaper.
Zombie processes will not be re-parented to Tini, so zombie reaping won't work.
To fix the problem, use the -s option or set the environment variable TINI_SUBREAPER to register Tini as a child subreaper, or run Tini as PID 1.
time="2026-12-20T22:09:52.010112267Z" level=warning msg="Running in rootless mode. This mode has feature limitations."
time="2026-12-20T22:09:52.010202307Z" level=warning msg="Binding to IP address without --tlsverify is insecure and gives root access on this machine to everyone who has access to your network." host="tcp://0.0.0.0:2375"
time="2026-12-20T22:09:52.010217265Z" level=warning msg="Binding to an IP address, even on localhost, can also give access to scripts run in a browser. Be safe out there!" host="tcp://0.0.0.0:2375"
time="2026-12-20T22:09:52.010229265Z" level=warning msg="[DEPRECATION NOTICE] In future versions this will be a hard failure preventing the daemon from starting! Learn more at: https://docs.docker.com/go/api-security/" host="tcp://0.0.0.0:2375"
time="2026-12-20T22:09:53.010992213Z" level=warning msg="Running with experimental embedded-containerd mode"
time="2026-12-20T22:09:53.011480039Z" level=warning msg="failed check for fsverity support" error="enable fsverity failed: operation not supported" path=/home/rootless/.local/share/docker/containerd/daemon/io.containerd.content.v1.content
time="2026-12-20T22:09:53.030083317Z" level=warning msg="failed check for fsverity support" error="enable fsverity failed: operation not supported" path=/home/rootless/.local/share/docker/plugins/storage
time="2026-12-20T22:09:53.039647661Z" level=warning msg="Failed to find nft tool" error="exec: \"nft\": executable file not found in $PATH"
time="2026-12-20T22:09:53.099852925Z" level=warning msg="[DEPRECATION NOTICE]: API is accessible on http://0.0.0.0:2375 without encryption.\n         Access to the remote API is equivalent to root access on the host. Refer\n         to the 'Docker daemon attack surface' section in the documentation for\n         more information: https://docs.docker.com/go/attack-surface/\nIn future versions this will be a hard failure preventing the daemon from starting! Learn more at: https://docs.docker.com/go/api-security/"
time="2026-12-20T22:09:53.099867258Z" level=warning msg="WARNING: Running in rootless-mode without cgroups. Systemd is required to enable cgroups in rootless-mode."
```
```
$ docker exec spike728-a-docker docker -H tcp://127.0.0.1:2375 info (trimmed)
server=29.10.2 driver=overlayfs cgroup=none/v2 security=[name=seccomp,profile=builtin name=rootless name=cgroupns] mem=18816729088 warnings=2
    7 rootless rootlesskit --net=slirp4netns --mtu=1500 --disable-host-loopback --port-driver=builtin --copy-up=/etc --copy-up=/run -p 127.0.0.1:2375:2375/tcp docker-init -- dockerd --host=unix:///run
   45 rootless /proc/self/exe --net=slirp4netns --mtu=1500 --disable-host-loopback --port-driver=builtin --copy-up=/etc --copy-up=/run -p 127.0.0.1:2375:2375/tcp docker-init -- dockerd --host=unix:///
   60 rootless slirp4netns --mtu 1500 -r 3 --disable-host-loopback 45 tap0
sidecar bridge address: 172.18.0.2
$ docker run --rm --network spike728-a-net alpine:3 nc -z -w 3 172.18.0.2 2375  (and 2376) from another container on the sidecar's own bridge
2375-closed
2376-closed
$ the same from the default bridge
2375-closed
$ from a container in the sidecar's netns: 127.0.0.1:2375
127.0.0.1:2375-OPEN
```
sidecar spike728-a removed_s=1
# minimal set: which of systempaths, /dev/fuse, /dev/net/tun are needed?
```
(first run of this loop lost to zsh not word-splitting the flag string; re-run under bash below)
```
```
## set b: --security-opt seccomp=unconfined --security-opt apparmor=rootlesskit
sidecar spike728-b exited after 0s
Error response from daemon: No such container: spike728-b-docker
sidecar spike728-b removed_s=0
## set c: --security-opt seccomp=unconfined --security-opt apparmor=rootlesskit --device /dev/net/tun
sidecar spike728-c ready_s=1
docker: Error response from daemon: failed to create task for container: failed to create shim task: OCI runtime create failed: runc create failed: unable to start container process: error during container init: error mounting "proc" to rootfs at "/proc": mount src=proc, dst=/proc, dstFd=/proc/thread-self/fd/16, flags=MS_NOSUID|MS_NODEV|MS_NOEXEC: operation not permitted

Run 'docker run --help' for more information
time="2026-12-20T22:10:41.831008899Z" level=error msg="copy shim log" error="read /proc/self/fd/46: file already closed" namespace=moby
time="2026-12-20T22:10:41.831205046Z" level=error msg="copy stream failed" error="reading from a closed fifo" stream=stdout
time="2026-12-20T22:10:41.831221547Z" level=error msg="copy stream failed" error="reading from a closed fifo" stream=stderr
time="2026-12-20T22:10:41.838478462Z" level=error msg="Handler for POST /containers/{name:.*}/start returned error" error-response="failed to create task for container: failed to create shim task: OCI runtime create failed: runc create failed: unable to start container process: error during container init: error mounting \"proc\" to rootfs at \"/proc\": mount src=proc, dst=/proc, dstFd=/proc/thread-self/fd/16, flags=MS_NOSUID|MS_NODEV|MS_NOEXEC: operation not permitted" method=POST module=api request-url=/v1.57/containers/f5e7dcccc51c085058d2690de7d8d5fa38e9ea57e515e5135494712ec20dfd13/start status=500 vars="map[name:f5e7dcccc51c085058d2690de7d8d5fa38e9ea57e515e5135494712ec20dfd13 version:1.57]"
sidecar spike728-c removed_s=1
## set d: --security-opt seccomp=unconfined --security-opt apparmor=rootlesskit --security-opt systempaths=unconfined --device /dev/net/tun
sidecar spike728-d ready_s=2
inner-ok
wget: server returned error: HTTP/1.1 401 Unauthorized
outbound-tried
time="2026-12-20T22:10:42Z" level=warning msg="[rootlesskit:child ] failed to mount sysfs, falling back to read-only mount: operation not permitted"
time="2026-12-20T22:10:42.719388133Z" level=warning msg="[DEPRECATION NOTICE] In future versions this will be a hard failure preventing the daemon from starting! Learn more at: https://docs.docker.com/go/api-security/" host="tcp://0.0.0.0:2375"
time="2026-12-20T22:10:43.720309780Z" level=info msg="containerd binary not found, starting embedded containerd" error="failed to find containerd binary: containerd: exec: \"containerd\": executable file not found in $PATH"
time="2026-12-20T22:10:43.796897456Z" level=warning msg="[DEPRECATION NOTICE]: API is accessible on http://0.0.0.0:2375 without encryption.\n         Access to the remote API is equivalent to root access on the host. Refer\n         to the 'Docker daemon attack surface' section in the documentation for\n         more information: https://docs.docker.com/go/attack-surface/\nIn future versions this will be a hard failure preventing the daemon from starting! Learn more at: https://docs.docker.com/go/api-security/"
sidecar spike728-d removed_s=1
```

**Step 2 result: rootless works, not privileged, no VM change.** Working flag set (set d): `--security-opt seccomp=unconfined --security-opt apparmor=rootlesskit --security-opt systempaths=unconfined --device /dev/net/tun`.
- Without `/dev/net/tun` the sidecar exits at once (rootlesskit's `slirp4netns` needs it). `/dev/fuse` is not needed: the inner daemon uses native `overlayfs` (kernel 6.8).
- Without `systempaths=unconfined` the daemon starts but every inner container fails: `error mounting "proc" to rootfs at "/proc": ... operation not permitted`.
- `apparmor=unconfined` (the design's flag) fails on this VM (userns restriction, above); `apparmor=rootlesskit` is the VM's own shipped profile, itself `flags=(unconfined)`, so the sidecar is as unconfined by AppArmor as the design intended, plus `userns`.
- Ready in 1 to 2 s (`docker exec <sidecar> docker -H tcp://127.0.0.1:2375 info`, polled every 0.5 s).
- API forward: `-e DOCKER_TLS_CERTDIR= -e 'DOCKERD_ROOTLESS_ROOTLESSKIT_FLAGS=-p 127.0.0.1:2375:2375/tcp'` and the command `dockerd-entrypoint.sh dockerd --host=unix:///run/user/1000/docker.sock --host=tcp://0.0.0.0:2375 --tls=false` (the `0.0.0.0` is inside rootlesskit's child netns; only rootlesskit's `127.0.0.1:2375` forward reaches it). Nothing answers on the sidecar's bridge address at 2375 or 2376, from its own bridge or the default one; `127.0.0.1:2375` answers from a container in its netns. dockerd 29.10.2 warns that unencrypted TCP "will be a hard failure" in a future version even with `--tls=false`: a pin bump must re-check this.
- The image's entrypoint on its own adds `docker-init --` (tini, not PID 1 under `--init`: a harmless warning, `TINI_SUBREAPER=1` silences it), `--net=slirp4netns --mtu=1500 --disable-host-loopback --port-driver=builtin --copy-up=/etc --copy-up=/run`, and runs rootless as uid 1000 (`rootless`, subuid `100000:65536`). `--disable-host-loopback` means inner containers cannot reach the sidecar netns's loopback.
- Inner daemon: `overlayfs`, cgroup `none` (rootless without systemd: inner containers get no cgroup limits; the sidecar's own `--memory/--cpus/--pids-limit` bound them all). Outbound from an inner container works (HTTPS to registry-1.docker.io answered 401).
- The image's `timeout` is busybox's and takes `-k` (`timeout -k 1 1 true` exit 0).
- Teardown of an empty sidecar (`docker kill` then `docker container wait --condition removed`): 0 to 1 s.

## Step 3a: images (scratch copy at img/gate.Dockerfile)
```
FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09 AS toolchain
ARG SDKMAN_INSTALL_SHA256=48c9776546188a211316b6e8245eb27dc27e003fd2bbab5b3713995b9c4a0609
FROM docker:29.10.2-cli@sha256:9ba8e32bfc35a2c7ae2feb1e3241b2778ae21dee80f4dcd31d04e1cfdea86ea2 AS dockercli
FROM specter-box:0.2 AS gate
COPY --from=dockercli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=dockercli /usr/local/libexec/docker/cli-plugins/docker-compose /usr/local/libexec/docker/cli-plugins/docker-compose
COPY --from=dockercli /usr/local/libexec/docker/cli-plugins/docker-buildx /usr/local/libexec/docker/cli-plugins/docker-buildx
github.com/docker/buildx v0.37.2 Homebrew
sha256:6de84862caaa608c28f2db85fbf0e664a5efebbed28200fcadd13f473233fcc2
build toolchain rc=0 s=14
sha256:876606728fac24a39277f8cf6f18a34ece2d95b29b2b5fc320ac5aec98576e9a
build gate rc=0 s=9
client 29.5.2
Docker Compose version v5.1.4
github.com/docker/buildx v0.34.1 e0b0e77d18d3379bc1e0d55f3b37de288d36fe47
jq-1.7
/usr/bin/nc
uid=1000(agent) gid=1000(agent) groups=1000(agent)

SDKMAN!
core:   5.24.1
native: 0.8.1 (linux aarch64)

sdkman_auto_answer=true
sdkman_selfupdate_feature=false
sdkman_checksum_enable=true
uid=1000(sdk) gid=1000(sdk) groups=1000(sdk)
drwxr-xr-x 2 sdk sdk 4096 Dec 20 22:12 /opt/sdkman/candidates/java
/usr/bin/flock
specter-gate:spike 1.64GB
specter-toolchain:spike 164MB
```

Correction: the first gate build pinned the `29.5.2-cli` digest under a `29.10.2-cli` tag (the digest wins: client 29.5.2, compose v5.1.4, buildx v0.34.1). Re-pinned to the `29.10.2-cli` index digest and rebuilt:
```
FROM docker:29.10.2-cli@sha256:cc8dfc3346c62e18fef4a763004e6a4a09edbe23c2796b5a531bc416fea27439 AS dockercli
sha256:fbe79fcc3793f4d47a0d557bdbe8be6eaa3959603b11b7303b61c3f8b3463e85
build gate rc=0 s=9
client 29.10.2
Docker Compose version v5.8.1
github.com/docker/buildx v0.39.1 334b63fe2bb0f0e89a8fd067704a0d113f57ec25
jq-1.7
/usr/bin/nc
```

## Step 5: the prep step (run before step 3, so the gate has JDK 25)

The volume is named `spike728-jdk` (not `specter-jdk`) and pre-created with `docker volume create --label specter-run=spike-728`, so clean-up finds it. It is empty at first mount, so Docker copies the image directory's owner into it exactly as for a volume that `-v` creates. The argv is design.md's, plus `--label` only. Script (the constant, `W=900`):
```
set -e; C=/opt/sdkman/candidates/java; exec 9>"$C/.lock"; flock -w 900 9; if [ -e "$C/$1/.specter-ok" ]; then echo hit; exit 0; fi; rm -rf "$C/$1"; set +eu; . /opt/sdkman/bin/sdkman-init.sh; sdk install java "$1" || exit 1; set -e; touch "$C/$1/.specter-ok"; echo miss
```
```
no specter-jdk volume on factory
# miss
miss rc=0 s=20 last: miss
Downloading: java 25.0.4-tem
In progress...
Repackaging Java 25.0.4-tem...
Done repackaging...
Installing: java 25.0.4-tem
Done installing!
Setting java 25.0.4-tem as default.
# hit
hit rc=0 s=1 out=hit
total 12
drwxr-xr-x    3 1000     1000          4096 Dec 20 22:14 .
drwxr-xr-x    1 root     root          4096 Dec 20 22:14 ..
-rw-r--r--    1 1000     1000             0 Dec 20 22:14 .lock
drwxr-xr-x    8 1000     1000          4096 Dec 20 22:14 25.0.4-tem
lrwxrwxrwx    1 1000     1000            10 Dec 20 22:14 current -> 25.0.4-tem
drwxr-xr-x    8 1000     1000          4096 Dec 20 22:14 /j/25.0.4-tem
NOTICE
bin
conf
include
legal
lib
man
release
302.8M	/j/25.0.4-tem
openjdk version "25.0.4" 2026-07-21 LTS
OpenJDK Runtime Environment Temurin-25.0.4+7 (build 25.0.4+7-LTS)
# two at once on an empty volume (spike728-jdk2)
A rc=0 done_at=16s last=hit
B rc=0 done_at=16s last=miss
.specter-ok
openjdk version "25.0.4" 2026-07-21 LTS
spike728-jdk2 removed
```

## Step 3: one gate run (sidecar spike728-g1, the gate-shaped container `specter-gate:spike`)

Gate flags: `--rm --init --user 502:20 --memory 8g --cpus 4 --pids-limit 1024 --network container:spike728-g1-docker --cap-drop ALL --security-opt no-new-privileges -e HOME=/tmp -e DOCKER_HOST=tcp://127.0.0.1:2375 -e TESTCONTAINERS_RYUK_DISABLED=true -e GATES_TREE=/gates-tree/t -v spike728-g1-tree:/gates-tree -v spike728-jdk:/opt/specter-jdk:ro -e JAVA_HOME=/opt/specter-jdk/25.0.4-tem -v <tree>:<tree>:ro -w <tree>`, then `timeout -k 10 1800 sh -c "$PREP" sh sh -c '<row>'` with PREP as design.md describes it (env-guarded PATH and copy target).
```
rate limit (VM) before:
docker-ratelimit-source: <redacted; the VM leaves over IPv4>
ratelimit-limit: 100;w=3600
ratelimit-remaining: 94;w=3600
sidecar spike728-g1 ready_s=2
# url-shortener's rows as they are at 47cd089
spike728-g1 G1 rc=1 s=1 (url-shortener)
The JAVA_HOME environment variable is not defined correctly,
this environment variable is needed to run this program.
spike728-g1 G3 rc=1 s=0 (url-shortener)
ERROR: failed to connect to the docker API at unix:///tmp/.colima/factory/docker.sock; check if the path is correct and if the daemon is running: dial unix /tmp/.colima/factory/docker.sock: connect: no such file or directory
failed to connect to the docker API at unix:///tmp/.colima/factory/docker.sock; check if the path is correct and if the daemon is running: dial unix /tmp/.colima/factory/docker.sock: connect: no such file or directory
# the same rows in the host-path-exists form (Q14), scratch copy url-shortener-q14; G1 fills spike728-m2 as $HOME/.m2 (no seeded cache yet)
spike728-g1 G1 rc=0 s=40 (url-shortener-q14)
[INFO] Tests run: 83, Failures: 0, Errors: 0, Skipped: 0
[INFO] Tests run: 6, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 14.17 s -- in org.poc.urlshortener.link.LinkApiIT
[INFO] Tests run: 1, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 1.634 s -- in org.poc.urlshortener.link.MetricsIT
[INFO] Tests run: 1, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.033 s -- in org.poc.urlshortener.link.LinkServiceApplicationIT
[INFO] Tests run: 1, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 1.598 s -- in org.poc.urlshortener.link.adapter.out.persistence.SequenceIdGeneratorIT
[INFO] Tests run: 4, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.034 s -- in org.poc.urlshortener.link.adapter.out.persistence.JdbcLinkRepositoryIT
[INFO] Tests run: 13, Failures: 0, Errors: 0, Skipped: 0
[INFO] Reactor Summary:
[INFO] url-shortener-parent 1 ............................. SUCCESS [  3.718 s]
[INFO] link-service 1.0.1 ................................. SUCCESS [ 31.925 s]
[INFO] BUILD SUCCESS
[INFO] Total time:  37.836 s
rate limit (VM) after G1:
docker-ratelimit-source: <redacted; the VM leaves over IPv4>
ratelimit-limit: 100;w=3600
ratelimit-remaining: 92;w=3600
spike728-g1 G3 rc=0 s=485 (url-shortener-q14)
 Container url-shortener-postgres-1 Healthy 
 Container url-shortener-link-service-1 Healthy 
smoke v1 OK
 Container url-shortener-edge-1 Stopping 
 Container url-shortener-edge-1 Stopped 
 Container url-shortener-edge-1 Removing 
 Container url-shortener-edge-1 Removed 
 Container url-shortener-link-service-1 Stopping 
 Container url-shortener-link-service-1 Stopped 
 Container url-shortener-link-service-1 Removing 
 Container url-shortener-link-service-1 Removed 
 Container url-shortener-postgres-1 Stopping 
 Container url-shortener-postgres-1 Stopped 
 Container url-shortener-postgres-1 Removing 
 Container url-shortener-postgres-1 Removed 
peak spike728-g1-docker 467 MiB
peak spike728-g1-gate 822 MiB
rate limit (VM) after G3:
docker-ratelimit-source: <redacted; the VM leaves over IPv4>
ratelimit-limit: 100;w=3600
ratelimit-remaining: 89;w=3600
inner images:
ghcr.io/natsaros7/url-shortener-link-service:local 551MB
postgres:19.0 707MB
nginx:1.31.11-alpine-slim 30.7MB
TYPE            TOTAL     ACTIVE    SIZE      RECLAIMABLE
Images          3         0         1.288GB   1.288GB (99%)
Containers      0         0         0B        0B
Local Volumes   1         0         48.9MB    48.9MB (100%)
Build Cache     27        0         1.432GB   881MB
sidecar spike728-g1 removed_s=1
$ docker ps -a / network ls / volume ls --filter label=specter-run=spike-728
spike728-jdk
spike728-m2
(end of lists)
```

**Step 3 findings so far.**
- The rows as they are at 47cd089 fail in the gate, as Q14 predicts: G1 `The JAVA_HOME environment variable is not defined correctly` (1 s); G3 `failed to connect to the docker API at unix:///tmp/.colima/factory/docker.sock` (0 s).
- In the host-path-exists form (Q14, `scripts/gate-env.sh` in the scratch copy) both pass: **G1 rc 0 in 40 s** (83 unit tests, 13 ITs against Testcontainers' Postgres in the sidecar, empty Maven cache, so this includes every download), **G3 rc 0 in 485 s** (`smoke v1 OK`, stack down clean).
- Testcontainers worked with `TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE=/var/run/docker.sock` set (gate-env.sh sets it when unset) and Ryuk off: the override only names the socket Ryuk would mount, so with Ryuk off it is inert. Step 4 runs pair B with it set to empty, to show it is not needed.
- G3's 485 s is almost all one build step: `#14 [build 6/9] RUN ./mvnw ... dependency:go-offline DONE 459.0s`. The pulls (eclipse-temurin 25-jdk and 25-jre metadata and layers, nginx) took about 5 s. The same downloads took under 40 s in G1, which runs in the gate container on the sidecar's bridge. Inside `docker build` a RUN step reaches the internet through rootlesskit's `slirp4netns` at the entrypoint's MTU of 1500. Next: measure the inner network at MTU 1500 and 65520.
- Pulls counted against the VM's anonymous bucket (the VM leaves over IPv4, the Mac over IPv6: two buckets, both `100;w=3600`): G1 took 2 (94 to 92: `postgres:19.0`, an engine pull = index + manifest), G3 took 3 (92 to 89: two BuildKit manifest GETs by digest, one engine pull of nginx). **5 per fresh gate run.**
- Peak memory, 10 s samples: sidecar (the whole inner stack: rootless dockerd, BuildKit, postgres, link-service, nginx) 467 MiB, gate 822 MiB (Maven and Surefire). Inner stack after the run: 1.29 GB of images, 1.43 GB of build cache.
- Sidecar removal with those inner images and cache: 1 s (`docker kill` then `docker container wait --condition removed`).

### Inner network: slirp4netns MTU
```
# baseline: a container on the sidecar bridge's netns (where the gate's own Maven runs)
20 small GETs 1s; 9 MB GET 0s
# inner container, rootlesskit MTU 1500
mtu=1500
20 small GETs 1s; 9 MB GET 0s
sidecar spike728-m removed_s=0
# inner container, rootlesskit MTU 65520
mtu=65520
20 small GETs 1s; 9 MB GET 0s
sidecar spike728-m removed_s=0
```

### Why go-offline takes 459 s in the build
```
sidecar spike728-o ready_s=1
# inner docker run eclipse-temurin:25-jdk, same command without -q/-ntp, tree bind-mounted from the volume
inner run rc=0 s=514
1538
[INFO] Downloaded from central: https://repo.maven.apache.org/maven2/org/springframework/boot/spring-boot-starter-parent/4.2.0/spring-boot-starter-parent-4.2.0.pom (14 kB at 689 kB/s)
[INFO] Downloaded from central: https://repo.maven.apache.org/maven2/org/apache/maven/shared/maven-shared-utils/3.4.2/maven-shared-utils-3.4.2.pom (5.9 kB at 268 kB/s)
[INFO] Downloaded from central: https://repo.maven.apache.org/maven2/org/apache/maven/maven-parent/37/maven-parent-37.pom (46 kB at 1.3 MB/s)
[INFO] BUILD SUCCESS
[INFO] Total time:  08:28 min
transfers with a rate: 1538
```
```
# baseline: the same go-offline in specter-gate:spike on factory's default bridge (no sidecar), JDK 25 from spike728-jdk, empty .m2
outer run rc=0 s=477
1538
[INFO] Total time:  07:55 min
(DNS and fresh-HTTPS probes run here were inconclusive (busybox `date` has no `%N`; eclipse-temurin has no curl) and are dropped; the baseline above settles it.)
```

**Correction to "Step 3 findings": the 459 s is not the sidecar.** The same `dependency:go-offline` takes 508 s in an inner `docker run` (1538 downloads, each fast: 268 kB/s to 1.3 MB/s) and **477 s outside any sidecar** (factory's default bridge, rootful, empty `.m2`, 1538 downloads). The inner network at MTU 1500 and 65520 and the outer one all fetch 20 small poms in 1 s and 9 MB in under 1 s. So it is url-shortener's Dockerfile resolving 1538 artifacts one by one with an empty cache. On the shared VM daemon BuildKit's cache keeps that layer between runs; a fresh sidecar per gate run (Q13 a) starts with an empty build cache, so **every G3 run pays about 460 s for that layer**. Pulls are about 5 s of a gate run, far below a quarter. The rootlesskit MTU stays at the entrypoint's 1500.

## Step 4: two gate runs at once

Pairs spike728-a and spike728-b, each G1 then G3 on the Q14 copy, Maven cache spike728-m2 (filled by step 3's G1) mounted read-only at /m2ro as the real gate does. Pair B sets `-e TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE=` (empty; gate-env.sh leaves a set variable alone).
```
rate limit (VM) before:
docker-ratelimit-source: <redacted; the VM leaves over IPv4>
ratelimit-limit: 100;w=3600
ratelimit-remaining: 83;w=3600
while running: ports 8080 per netns, names per daemon
spike728-a-gate
spike728-b-gate
spike728-a-docker
spike728-b-docker
both done in 1624s
sidecar spike728-a ready_s=1
spike728-a G1 rc=0 s=21 (url-shortener-q14)
spike728-a G3 rc=0 s=493 (url-shortener-q14)
sidecar spike728-b ready_s=1
spike728-b G1 rc=0 s=21 (url-shortener-q14)
spike728-b G3 rc=0 s=1601 (url-shortener-q14)
-- pair a
[INFO] Tests run: 83, Failures: 0, Errors: 0, Skipped: 0
[INFO] Tests run: 13, Failures: 0, Errors: 0, Skipped: 0
[INFO] Total time:  19.904 s
#14 [build 6/9] RUN ./mvnw -B -ntp -q -pl services/link-service -am dependency:go-offline
#14 DONE 467.2s
smoke v1 OK
-- pair b
[INFO] Tests run: 83, Failures: 0, Errors: 0, Skipped: 0
[INFO] Tests run: 13, Failures: 0, Errors: 0, Skipped: 0
[INFO] Total time:  19.856 s
#14 [build 6/9] RUN ./mvnw -B -ntp -q -pl services/link-service -am dependency:go-offline
#14 DONE 1574.9s
smoke v1 OK
peak spike728-a-docker 467 MiB
peak spike728-a-gate 730 MiB
peak spike728-b-docker 554 MiB
peak spike728-b-gate 673 MiB
VM memory during the runs (free -m, sampled now):
              total        used        free      shared  buff/cache   available
Mem:          17945         653         743           1       16550       17026
rate limit (VM) after:
docker-ratelimit-source: <redacted; the VM leaves over IPv4>
ratelimit-limit: 100;w=3600
ratelimit-remaining: 98;w=3600
sidecar spike728-a removed_s=0
sidecar spike728-b removed_s=0
$ docker ps -a / network ls / volume ls --filter label=specter-run=spike-728
spike728-jdk
spike728-m2
(end of lists)
```

**Step 4 result: two gate runs at once, both green, no clash.**
- Pair A: sidecar ready 1 s, **G1 rc 0 in 21 s** (Maven `Total time: 19.9 s`, seeded cache), **G3 rc 0 in 493 s** (`go-offline` layer 467 s). Pair B: ready 1 s, **G1 rc 0 in 21 s**, **G3 rc 0 in 1601 s** (`go-offline` layer 1575 s). Both stacks bound `127.0.0.1:8080`, each in its own sidecar's netns; compose project `url-shortener`, the `:local` tag and the `pgdata` volume exist once per inner daemon. Nothing clashed.
- Pair B's G3 took 3.4 times as long, and all of the difference is the `go-offline` layer: two runs resolved the same 1538 artifacts from Maven Central at once, from one source address. Everything else matched pair A. Expect G3 to take 8 min or more per fresh sidecar, with high variance.
- `TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE` empty (pair B) is as green as set to `/var/run/docker.sock` (pair A): **Testcontainers needs neither in the gate.** With `DOCKER_HOST=tcp://127.0.0.1:2375` and Ryuk off, the gate need not set it, and gate-env.sh's unset-only default is inert there.
- Peak memory, 10 s samples: sidecars 467 and 554 MiB, gates 730 and 673 MiB. The two runs together peaked at about 2.4 GiB of the VM's 17.5 GiB. Boxes were not run: the spike needs no Claude in a box. Against the limits, two runs set to 8g each for sidecar and gate, plus two boxes at 8g, reserve 48g on a 17.5 GiB VM. Docker does not reserve memory, so that only matters if all of them peak at once. The measured peaks fit about 7 such runs.
- The rate limit window rolled over during the 27 min (83 before, 98 after), so the difference says nothing. Per run it stays at step 3's 5.
- The inner daemons report cgroup driver `none` (rootless without systemd). Compose's `mem_limit` and `cpus` in the inner stack are not enforced, and nothing warns about it. Only the sidecar's own `--memory`, `--cpus` and `--pids-limit` bound the inner stack.

## Step 6: what the gate reaches

A listener on the Mac's 127.0.0.1 only (`python3 -m http.server --bind 127.0.0.1 <random high port> --directory <empty temp dir>`), killed right after. The Mac's LAN-address listener: **not measured, by rule** (no LAN probes from this machine). No egress relay was up; a stand-in listener container (`alpine nc -lk -p 3128`) on the default bridge, where relays sit, takes its place.
```
no relay container running
VM default gateway: 192.168.5.2; VM's own address on that link: 192.168.5.1
Mac self-check 127.0.0.1:54804 -> 200
template parsing error: template: :1:18: executing "" at <.NetworkSettings.IPAddress>: map has no entry for key "IPAddress"
stand-in relay on the default bridge: :3128
sidecar spike728-p ready_s=2
sidecar bridge gateway (the VM): 172.18.0.1
# from the gate-shaped container (netns of spike728-p-docker, --cap-drop ALL)
  host.lima.internal:54804 OPEN
  192.168.5.2:54804 OPEN
  192.168.5.1:54804 closed
  172.18.0.1:54804 closed
  :3128 closed
  172.18.0.1:22 OPEN
  192.168.5.2:22 closed
192.168.5.2     host.lima.internal
# HTTP through host.lima.internal and the gateway, from the gate
host.lima.internal:54804 -> 200
192.168.5.2:54804 -> 200
# from an inner container (inside the sidecar's daemon)
  host.lima.internal:54804 OPEN
  192.168.5.2:54804 OPEN
  192.168.5.1:54804 closed
  172.18.0.1:54804 closed
  :3128 closed
  172.18.0.1:22 OPEN
  192.168.5.2:22 closed
Mac listener stopped: 000
sidecar spike728-p removed_s=1
$ docker ps -a / network ls / volume ls --filter label=specter-run=spike-728
spike728-jdk
spike728-m2
(end of lists)
```

The relay probe above lost its address (Docker 29's inspect has no top-level `.NetworkSettings.IPAddress`). Re-run:
```
stand-in relay on the default bridge: 172.17.0.3:3128
control, from another default-bridge container: OPEN
sidecar spike728-p ready_s=1
from the gate: closed
3: Pulling from library/alpine
from an inner container: closed
sidecar spike728-p removed_s=0
$ docker ps -a / network ls / volume ls --filter label=specter-run=spike-728
spike728-jdk
spike728-m2
(end of lists)
```

**Step 6 result: what the gate reaches.**

| Target | From the gate (sidecar netns) | From an inner container |
|---|---|---|
| Mac `127.0.0.1:<port>` through `host.lima.internal` (resolves to `192.168.5.2`) | **open, HTTP 200** | open |
| Mac `127.0.0.1:<port>` through the VM's default gateway `192.168.5.2` | **open, HTTP 200** | open |
| The VM's own address `192.168.5.1`, same port | closed | closed |
| The VM on the sidecar bridge's gateway `172.18.0.1`, same port | closed | closed |
| The VM's sshd on `172.18.0.1:22` | **open** | open |
| Lima's gateway `192.168.5.2:22` | closed | closed |
| A relay stand-in on the default bridge, `172.17.0.3:3128` (open from another default-bridge container) | closed | closed |
| The Mac's LAN address | not measured, by rule | not measured, by rule |

So under Lima's user-mode network, **the gate and every inner container reach any service on the Mac's loopback** (host.lima.internal is the Mac's 127.0.0.1). The threat model's guardrails row must name "the Mac's localhost services". They also reach the VM's sshd (key auth; the key stays on the Mac). Docker's inter-bridge isolation holds: the relay stand-in on the default bridge cannot be reached from the sidecar's bridge.

## Step 7: clean-up
```
spike728-jdk
spike728-m2
$ docker ps -a / network ls / volume ls --filter label=specter-run=spike-728
(end of lists)
$ docker ps -a --filter label=specter-run=spike-728
CONTAINER ID   IMAGE     COMMAND   CREATED   STATUS    PORTS     NAMES
$ docker network ls --filter label=specter-run=spike-728
NETWORK ID   NAME      DRIVER    SCOPE
$ docker volume ls --filter label=specter-run=spike-728
DRIVER    VOLUME NAME
$ docker ps -a --filter name=spike728
CONTAINER ID   IMAGE     COMMAND   CREATED   STATUS    PORTS     NAMES
# images this spike left on factory (the :spike images kept, as the brief says; the bases they were built or pulled from)
specter-gate:spike sha256:fbe79fcc3793f4d47a0d557bdbe8be6eaa3959603b11b7303b61c3f8b3463e85 fbe79fcc3793 1.63GB
specter-toolchain:spike sha256:6de84862caaa608c28f2db85fbf0e664a5efebbed28200fcadd13f473233fcc2 6de84862caaa 164MB
docker:<none> sha256:e56c5ebc87cf108b571f65b11955793eeeda593c7ef40565e368a222c28f9ad9 e56c5ebc87cf 472MB
```

Ownership recipe with the gate image instead of alpine:3 (so no extra image is needed):
```
chmod rc=0
drwxrwxrwt 2 root root 4096 Dec 21 00:06 /gates-tree
uid502-write-ok
$ docker ps -a / network ls / volume ls --filter label=specter-run=spike-728
(end of lists)
```

## After the build: one gate run through the orchestrator's code (2026-12-21)

`toolchain.prep`, `gatebox.export`, `gatebox.argv` and `gatebox.sidecar` from the build branch, called by a short script
on a git copy of the Q14 tree with G4 out of its Gates table (the prep branch moves it to "Disabled gates"), config defaults
(`box_memory` 4g, `gate_cpus` 2, `timeout_s` 2700), `specter-gate:0.2`:
```
journal toolchain {'jdk': '25.0.4-tem', 'hit': False, 'secs': 178.8}
sidecar up 1.5 s
<< S1 Spec lint: exit 0 in 0s
<< G1 Build + unit + IT + ArchUnit + coverage: exit 0 in 29s
<< G3 Stack smoke: exit 0 in 284s
- verdict: ready (3 passed)
gate rc 0 315.8 s
left over: containers [] volumes [] networks []
```
The prep miss took 179 s here against the spike's 20 s: the same JDK into a new `specter-jdk` volume, so the download
was slower this time, well inside `INSTALL_S` 900.
