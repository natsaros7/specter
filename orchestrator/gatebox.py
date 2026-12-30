"""Gate policy and the gate container. In runtime container the project's Gates run in a throwaway container on a clean
export of the committed head, never on the host in the worktree an agent wrote; the orchestrator reads only the container's
output. In runtime host they run on the host, so only an allowlist of row shapes may run there.

    rows(text)                         the Gates table's commands (the kit's reading)
    gates(text, container, guarded)    (commands, refusal): rows and refusal together, a refused table as the reason
    refusal(cmds, container, guarded)  why the rows may not run in this runtime, or None
    export(sandbox, head, dest)        dest gets exactly head's tracked tree
    argv(...) / run(...)               the gate container's docker command, and running it
    sidecar(name, cfg, env)            gate_docker's per-run rootless Docker daemon around one gate run
"""
import sys
sys.dont_write_bytecode = True
import os
import posixpath
import re
import resource
import shlex
import signal
import subprocess
import time
from contextlib import contextmanager

import toolchain
from core import _box_kill, _git, _killpg
from kitload import contract, kit

# The project's gate_cache (v420) mounts here: the images make this one directory empty and 0777, and Docker gives a fresh volume
# its mount point's mode, so the fill's host uid can write a new cache (elsewhere the volume is root's, 755: the spike). A gate's
# own HOME is /tmp or the tree volume, and argv sets the JVM's user.home to it too: the JVM reads the passwd entry, not $HOME, so
# under uid 1000 (the images' agent, home /home/agent) Maven would use this path's root as its local repository (#864 review).
# JAVA_TOOL_OPTIONS as well as MAVEN_OPTS: a row's own MAVEN_OPTS (-Xmx2g) replaces the gate's (re-review A).
CACHE_AT = "/home/agent/.m2"
# A failed cache copy is no red: a refill may be swapping the cache under it (re-review B). PREP prints this and exits 4, and
# gaterun.CACHE_MISS matches it, so both gate callers hold infra instead of starting a fix round the agent cannot win.
COPY_FAILED = "specter: the gate cache copy failed (a refill swapping it?): rerun once no specter_run.py cache runs"
OFFLINE = ("-e", "npm_config_offline=true", "-e", "MAVEN_ARGS=--offline")  # a miss fails at once (npm without it hangs, then crashes)
OUT_MAX = 10_000_000  # the gate container's output, all the orchestrator reads from it
# shortcut: checked after the run, so a gate can fill the disk before the halt, and a directory it made unreadable is neither
# counted nor removed; upgrade to a size-capped volume
EXPORT_MAX = 4_000_000_000
OPS = {"&&", "||", ";", "|", "&"}
DIND = "docker:29.10.2-dind-rootless@sha256:e56c5ebc87cf108b571f65b11955793eeeda593c7ef40565e368a222c28f9ad9"
API = "tcp://127.0.0.1:2375"  # the sidecar's daemon, forwarded by rootlesskit inside its own network namespace only
WAIT_S = 60  # the sidecar's daemon answered in 1 to 2 s in the spike
# The cache is mounted read-only and copied per run: a plugin or test a run executes cannot poison the next run's gates. Each part
# (m2/: ~/.m2 with the wrapper's dists, npm/: ~/.npm) is copied only when there: a gate without gate_cache, and a fresh fill, have
# none. safe.directory: the bind mount's files can show another owner in the container (Colima), and git then refuses the export,
# so gates.py could not name the commit.
# Under the selftest's fake docker the container's processes inherit run()'s file-size limit (a real container does not; there
# only the docker client's output cap applies). The copy lifts that limit (run() leaves the hard limit raisable) and puts it
# back, hard and soft, before the gates start, unconditionally so a fake gate cannot lift it; the && chain fails closed.
# The rows run on a copy of the export in the container's own home (v262): the bind mount crosses the VM boundary, and the same
# selftest sections ran 1.4x slower on it (#656). The copy is made in the lifted window too; the export itself is mounted read-only.
# exec 2>&1 first: docker keeps no order between a container's stdout and stderr, so a green run's kept output (stderr, #770)
# landed after or inside its Gates block and one_block halted it as tripwire (#773). One pipe keeps the order gates.py wrote.
PREP = ('exec 2>&1 && mkdir -p "$HOME/.m2" "$HOME/.npm" && lim=$(ulimit -f) && ulimit -f unlimited '
        f'&& for d in m2 npm; do [ ! -d {CACHE_AT}/$d ] || cp -R {CACHE_AT}/$d/. "$HOME/.$d/" || {{ echo "{COPY_FAILED}"; exit 4; }}; done '
        '&& rm -rf "$HOME/gates-tree" && cp -R . "$HOME/gates-tree" && ulimit -f "$lim" && cd "$HOME/gates-tree" '
        '&& printf "[safe]\\n\\tdirectory = %s\\n" "$PWD" > "$HOME/.gitconfig" && exec "$@"')
# The fill (v420, depcache.fill) runs the rows as a gate does, then, whatever they returned, swaps the run's ~/.m2 and ~/.npm in as
# the cache's m2/ and npm/; the copy goes to *.new first so a failed copy leaves the old part. A failed save exits 3.
FILL_PREP = PREP[:-len('exec "$@"')] + (f'{{ "$@"; rc=$?; for d in m2 npm; do rm -rf {CACHE_AT}/$d.new && cp -R "$HOME/.$d" {CACHE_AT}/$d.new '
                                        f'&& rm -rf {CACHE_AT}/$d && mv {CACHE_AT}/$d.new {CACHE_AT}/$d || exit 3; done; exit "$rc"; }}')


def rows(text):
    """The commands of the first Gate/Command table: the kit's reading (gates.gate_rows, the one the gate container runs).
    ValueError on a row that reading refuses; [] when there is no table."""
    return [cmd for _, cmd in kit("gates").gate_rows(text) or []]



def gates(text, container, guarded, docker=False):
    """(commands, why): the Gates table's commands and refusal's verdict on them; a row the kit refuses (a repeated label, a Command
    cell without exactly one code span) is the refusal, never an internal error."""
    try:
        cmds = rows(text)
    except ValueError as e:
        return [], f"gates: {e}"
    return cmds, cmds and refusal(cmds, container, guarded, docker) or None


def _segments(cmd):
    """The word lists between the shell's control operators (&&, ||, ;, |, &)."""
    lex = shlex.shlex(cmd, posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    seg = []
    for tok in lex:
        if tok in OPS:
            yield seg
            seg = []
        else:
            seg.append(tok)
    yield seg


def _rel(path):
    return not path.startswith(("-", "/", "~")) and ".." not in path.split("/")


def _script(w):
    """The repo script a segment `sh|bash|python3 <path> ...` runs, or None."""
    return posixpath.normpath(w[1]) if w[0] in ("sh", "bash", "python3") and len(w) > 1 and _rel(w[1]) else None


def entry_scripts(cmds):
    """The repo scripts the rows start: `sh|bash|python3 <path>` and `./<path>`; an unparseable row names none (refusal refuses it)."""
    out = set()
    for cmd in cmds:
        try:
            segs = [w for w in _segments(cmd) if w]
        except ValueError:
            continue
        out |= {p for w in segs for p in (_script(w), posixpath.normpath(w[0]) if "/" in w[0] and _rel(w[0]) else None) if p}
    return sorted(out)


def row_names(cmds):
    """[REQ-V450-01] The last path component of every word of every row, with quotes, `$(...)` and shell operators split off. A held
    path whose name one of them matches, or that sits in a folder of that name, is the judge's, whatever form the row runs it in
    (`"$PWD/x"`, `cd -P api && ./mvnw`, a loop over `scripts/test-*.sh`, `run-parts scripts/gates.d`). It over-matches on
    purpose: a word that only looks like a name keeps a path hard, as before."""
    words = (w.rstrip("/").rsplit("/", 1)[-1] for cmd in cmds for w in re.split(r"[\s()<>=,;|&`'\"]+", cmd))
    return sorted({w for w in words if w not in ("", ".", "..")})


def refusal(cmds, container, guarded, docker=False):
    """Why these Gates rows may not run, or None. Container: without gate_docker (docker) the gate container has no docker, so a
    row with a word (not a flag) naming docker is refused; with it, only an unparseable row is. Host: every segment must be
    `sh|bash|python3 <guarded path> ...` or `mkdir -p <dir>...`, nothing else.
    guarded(paths) returns the subset a worker may not edit.
    shortcut: host mode is detection-only for build tools: a guarded script that runs a build tool on the host still runs
    worker files (pom.xml plugins, Makefiles); upgrade by using runtime container, where the gates run in the gate container."""
    if container:
        for cmd in cmds:
            try:
                segs = list(_segments(cmd))
            except ValueError:
                return f"gates: cannot parse the command {cmd!r}"
            # a word naming docker refuses (`docker`, `sudo docker`, `sh -c "docker run"`); a flag (`--docker`) does not
            if not docker and any(re.search(r"\bdocker\b", t) for w in segs for t in w if not t.startswith("-")):
                return (f"gates: runtime container runs every Gates row inside the gate container, which has no docker; this row "
                        f"needs it: {cmd!r} (use rows that run directly, e.g. a sandbox from eval/sandbox.sh --container)")
        return None
    paths = {}
    for cmd in cmds:
        try:
            segs = list(_segments(cmd))
        except ValueError:
            return f"gates: cannot parse the command {cmd!r}"
        for w in filter(None, segs):
            plain = not any(ch in t for t in w for ch in "`$()")  # no substitution or subshell
            if plain and w[0] == "mkdir" and w[1:2] == ["-p"] and len(w) > 2 and all(map(_rel, w[2:])):
                continue
            if plain and _script(w):
                paths[_script(w)] = cmd
                continue
            return (f"gates: runtime host runs only `sh|bash|python3 <guarded script> ...` and `mkdir -p <dir>` on the host, where a "
                    f"build tool or interpreter would run files a worker can edit; refused {' '.join(w)!r} in {cmd!r} "
                    f"(use runtime container, whose gate container runs any row)")
    bad = sorted(set(paths) - set(guarded(list(paths)))) if paths else []
    if bad:
        return (f"gates: row runs repo script(s) {', '.join(bad)} that are not guarded, so a worker could edit what the host "
                f"runs (guard them in GUARD_EXTRA or use runtime container): {paths[bad[0]]!r}")
    return None


def export(sandbox, head, dest, base=None, branch="main"):
    """dest (new) gets head's tracked files and a .git, nothing else: an ignored or untracked file the agent planted never
    reaches the gates. The .git lets gates.py name the commit it checked, which ready.py requires. Without base it holds one
    commit. With base (a task's gate round) it holds head's history and origin/<branch> (the default branch's name, v410) names
    base, with origin/HEAD pointing at it, so a gate that diffs against origin/<branch> or origin/HEAD (specter's guards, the
    release check) sees the task's own change, not every file (#657). The fetch is as deep
    as the task's own commits plus one, so a big repo pays for the task, not its history. Raises RuntimeError when git fails."""
    dest.mkdir()  # fails if it exists: nothing left over may pose as the export
    depth = "1"
    if base:
        n = _git(sandbox, "rev-list", "--count", f"{base}..{head}")
        if n.returncode:
            raise RuntimeError(f"export: git rev-list failed: {n.stderr.strip()[-200:]}")
        depth = str(int(n.stdout.strip()) + 1)  # head's commits since base, and base itself
    fetch = ("fetch", "-q", "--no-tags", "--depth", depth, f"file://{sandbox}", head) + ((base,) if base else ())
    steps = [("init", "-q"), fetch, ("-c", "advice.detachedHead=false", "checkout", "-q", "--detach", head)]
    ref = f"refs/remotes/origin/{branch}"
    for args in steps + ([("update-ref", ref, base), ("symbolic-ref", "refs/remotes/origin/HEAD", ref)] if base else []):
        r = _git(dest, *args)
        if r.returncode:
            raise RuntimeError(f"export: git {' '.join(a for a in args if not a.startswith(('-', 'file:')))} failed: {r.stderr.strip()[-200:]}")


def disk_use(root):
    """Bytes of disk under root (allocated blocks, symlinks not followed)."""
    total = 0
    for dirpath, dirs, files in os.walk(root):
        for n in dirs + files:
            try:
                total += os.lstat(os.path.join(dirpath, n)).st_blocks * 512
            except OSError:
                pass
    return total


def argv(name, image, memory, cpus, base, export_dir, timeout_s, cache=None, scope=None, jdk=None, docker=False, fill=False, node=None):
    """docker run for one gate run: no network, no capabilities, the host's uid, no writable mount (PREP copies the export into the
    container and the rows run there, `--specs .specs` from the copy), the trusted gates.py and Gates table from the base read-only,
    and `timeout` inside so it ends even without the orchestrator. cache: the project's gate_cache volume, read-only at CACHE_AT (PREP
    copies it in), and without docker the OFFLINE variables (v420).
    jdk, node: the .sdkmanrc JDK and the .nvmrc Node first (toolchain). docker: sidecar(name)'s network namespace and daemon, and HOME on its tree volume, so
    PREP's copy (and every compose bind mount) is at the same path in the gate and in the daemon. fill (depcache.fill only): the same
    run with the network on (the default bridge, or the sidecar's), the cache writable, no OFFLINE, and FILL_PREP's save tail."""
    home = "/gates-tree" if docker else "/tmp"
    return ["docker", "run", "--rm", "--init", "--name", name, "--user", f"{os.getuid()}:{os.getgid()}", "--memory", memory, "--cpus", str(cpus),
            "--pids-limit", "1024", "--network", f"container:{name}-docker" if docker else "bridge" if fill else "none",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "-e", f"HOME={home}", "-e", f"MAVEN_OPTS=-Duser.home={home}",
            "-e", f"JAVA_TOOL_OPTIONS=-Duser.home={home}", "-e", "GATES_PASS_OUTPUT=1",  # #770: a green run's output records what it ran (older kits ignore it)
            *(("-e", f"DOCKER_HOST={API}", "-e", "TESTCONTAINERS_RYUK_DISABLED=true", "-v", f"{name}-tree:/gates-tree") if docker else ()),
            *(OFFLINE if cache and not docker and not fill else ()),
            "-v", f"{base}:{base}:ro", "-v", f"{export_dir}:{export_dir}:ro", *(("-v", f"{cache}:{CACHE_AT}" + ("" if fill else ":ro")) if cache else ()),
            "-w", str(export_dir), *toolchain.mount(jdk), *toolchain.mount_node(node), image, "timeout", "-k", "10", str(timeout_s + 30), "sh", "-c",
            (toolchain.PATH_FIRST if jdk else "") + (toolchain.NODE_PATH_FIRST if node else "") + (FILL_PREP if fill else PREP), "sh",
            "python3", "-I", "-B", f"{base}/.specs/kit/scripts/gates.py", "--specs", ".specs",
            "--file", f"{base}/.specs/steering/spec-rules.md"] + (["--scope", scope] if scope else [])  # a task round: its rows only (v265)


def takes_scope(base):
    """True when the base kit is contract 2 or later: its gates.py knows --scope and its ready.py --scoped (v265). Contract 1
    (v0.14.0) runs every row. One read for the rounds and assemble, so the two never disagree."""
    return contract(base) >= 2


def run(cmd, name, out, cwd, timeout_s, env):
    """The gate container's exit code, or None on timeout. Its output goes to out (created here), capped at OUT_MAX bytes:
    past that a client that honours SIGXFSZ dies of it; a Go one (real docker) exits 1
    with the file at the cap. The container is killed by name and confirmed gone on every way out (RuntimeError when it is not)."""
    cap = lambda: resource.setrlimit(resource.RLIMIT_FSIZE, (OUT_MAX, resource.RLIM_INFINITY))  # hard stays open for PREP's copy
    with open(out, "x") as f:
        p = subprocess.Popen.__new__(subprocess.Popen)  # bound before __init__ spawns, so the finally finds the pid
        try:
            p.__init__(cmd, cwd=cwd, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, env=env,
                       start_new_session=True, preexec_fn=cap)
            return p.wait(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            return None
        finally:
            if getattr(p, "pid", None):
                try:
                    _box_kill(name, env)
                finally:
                    if p.returncode is None:
                        _killpg(p.pid, signal.SIGKILL)
                        p.wait()


@contextmanager
def sidecar(name, cfg, env):
    """With cfg["gate_docker"], gate container `name`'s own rootless Docker daemon (`<name>-docker`, on `<name>-net`, the tree
    volume `<name>-tree` at /gates-tree): started and answering before the body, then removed with its storage, the volume and
    the network on every way out. RuntimeError when it cannot start or something is left over. Without the key, nothing.
    shortcut: open outbound for gates, upgrade to an allowlist when a private repo or a secret reaches the gate
    shortcut: gate images pulled per run, add a registry mirror when pulls slow a gate run or near the limit
    shortcut: every gate run starts with an empty build cache, add a shared BuildKit cache when G3's minutes slow the task loop
    shortcut: the gate reaches the Mac's loopback listeners (host.lima.internal), upgrade with a VM firewall drop for specter
    networks before gate_docker runs on a Mac that serves anything sensitive on loopback"""
    if not cfg.get("gate_docker"):
        yield
        return
    side, vol, net, label = f"{name}-docker", f"{name}-tree", f"{name}-net", f"specter-run={name}"

    def dk(*args):
        try:
            return subprocess.run(["docker", *args], env=env, capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired) as e:
            return subprocess.CompletedProcess(args, 1, "", str(e))
    try:
        # seccomp, AppArmor's own rootlesskit profile and systempaths let rootlesskit make its user namespace and mount /proc
        # for inner containers; no --privileged. `dockerd` as the first argument stops the entrypoint adding a 0.0.0.0 forward.
        # Its timeout outlasts the gate's own (timeout_s + 40), the wait and the teardown, so it never ends before the orchestrator.
        for args in (("network", "create", "--label", label, net), ("volume", "create", "--label", label, vol),
                     ("run", "-d", "--init", "--name", side, "--label", label, "--network", net, "--security-opt", "seccomp=unconfined",
                      "--security-opt", "apparmor=rootlesskit", "--security-opt", "systempaths=unconfined", "--device", "/dev/net/tun",
                      "-e", "DOCKER_TLS_CERTDIR=", "-e", "DOCKERD_ROOTLESS_ROOTLESSKIT_FLAGS=-p 127.0.0.1:2375:2375/tcp",
                      "--memory", cfg["box_memory"], "--cpus", str(cfg["gate_cpus"]), "--pids-limit", "4096", "-v", f"{vol}:/gates-tree",
                      "--entrypoint", "timeout", DIND, "-k", "10", str(cfg["timeout_s"] + 150), "dockerd-entrypoint.sh", "dockerd",
                      "--host=unix:///run/user/1000/docker.sock", "--host=tcp://0.0.0.0:2375", "--tls=false")):
            r = dk(*args)
            if r.returncode:
                raise RuntimeError(f"gate sidecar: docker {args[0]} {args[1]} failed: {r.stderr.strip()[-200:]}")
        deadline = time.monotonic() + WAIT_S
        while dk("exec", side, "docker", "-H", API, "info").returncode:
            if time.monotonic() > deadline:
                raise RuntimeError(f"gate sidecar {side}: no Docker answered in {WAIT_S}s")
            time.sleep(1)
        r = dk("exec", "-u", "0", side, "chmod", "1777", "/gates-tree")  # a fresh volume is root's; the gate runs as the host's uid
        if r.returncode:
            raise RuntimeError(f"gate sidecar {side}: cannot open the tree volume: {r.stderr.strip()[-200:]}")
        yield
    finally:  # the gate container too: a timed-out one is only confirmed stopped, and it holds the volume until removed
        left = [obj for obj, args in ((name, ("rm", "-f", name)), (side, ("rm", "-fv", side)), (vol, ("volume", "rm", vol)),
                                      (net, ("network", "rm", net)))
                if (r := dk(*args)).returncode and not re.search(r"no such|not found|already in progress", r.stderr, re.I)]
        if left:
            text = (f"gate sidecar: left over {', '.join(left)}; remove by hand: docker rm -fv {side} {name}; "
                    f"docker volume rm {vol}; docker network rm {net}")
            if sys.exc_info()[1] is None:
                raise RuntimeError(text)
            print(text, file=sys.stderr)  # the body's own error (a halt, a stop) is the one the caller must see
