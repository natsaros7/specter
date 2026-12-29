"""The JDK a project pins in its root `.sdkmanrc` (container runtime, v320): read at the base, installed once into the
`specter-jdk` volume by a short container on the default bridge (the only one with egress), and mounted read-only in the box
(core.box_cmd) and the gate (gatebox.argv). No file keeps the image's JDK. The Node of a root `.nvmrc` (v420) comes the same way
into `specter-node`, for the gate only: no file, no Node.

    jdk(base) / node(base)                         the java id or Node version, None, or ValueError naming the file
    prep(...) / prep_node(base, name, env, journal) the id once it is in its volume, or None
    mount(ident) / PATH_FIRST, mount_node(v) / NODE_PATH_FIRST   the docker args and the shell prefixes that put them first
"""
import sys
sys.dont_write_bytecode = True
import os
import re
import subprocess
import time
from pathlib import Path

import escalation

IMAGE = "specter-toolchain:0.2"  # orchestrator/container/gate.Dockerfile, --target toolchain (0.2: /opt/specter-node, v420)
VOLUME = "specter-jdk"
NODE_VOLUME = "specter-node"  # the .nvmrc Node (v420)
INSTALL_S = 900  # one install's bound; the spike's miss took 20 s
# A hit is a check in the volume; a miss removes any partial install, then marks the finished one last. The id is $1, never shell text.
SCRIPT = ('C=/opt/sdkman/candidates/java; if [ -e "$C/$1/.specter-ok" ]; then echo hit; exit 0; fi; rm -rf "$C/$1" && '
          '. /opt/sdkman/bin/sdkman-init.sh && sdk install java "$1" && touch "$C/$1/.specter-ok" && echo miss')
PATH_FIRST = 'PATH="$JAVA_HOME/bin:$PATH"; export PATH; '
# Node's official linux tarball for the VM's architecture, checked against the release's SHASUMS256.txt (fetched over the same TLS: the
# trust sdkman's downloads get). shortcut: Node's release is checked against its SHASUMS256 only, verify the GPG signature when a pinned
# key is worth keeping. The version is $1, never shell text.
NODE_SCRIPT = ('A=$(uname -m); case $A in aarch64) A=arm64;; x86_64) A=x64;; *) echo "no Node build for $A"; exit 3;; esac; '
               'D=/opt/specter-node; F=node-v$1-linux-$A.tar.gz; if [ -e "$D/$1/.specter-ok" ]; then echo hit; exit 0; fi; '
               'rm -rf "$D/$1" && cd /tmp && curl -fsSLO "https://nodejs.org/dist/v$1/$F" && curl -fsSLO "https://nodejs.org/dist/v$1/SHASUMS256.txt" '
               '&& grep " $F\\$" SHASUMS256.txt | sha256sum -c - && mkdir "$D/$1" && tar -xzf "$F" -C "$D/$1" --strip-components 1 '
               '&& touch "$D/$1/.specter-ok" && echo miss')
NODE_PATH_FIRST = 'PATH="$NODE_HOME/bin:$PATH"; export PATH; '


def node(base):
    """The Node version of base's root .nvmrc (`22.22.1` or `v22.22.1`, its first line that is not blank or `#`), or None when there
    is none; ValueError naming the file otherwise. shortcut: root .nvmrc with an exact version only, read a nested pin or a range
    when a project needs one"""
    f = Path(base) / ".nvmrc"
    if f.is_symlink():
        raise ValueError(".nvmrc at the base is a symlink: want a plain file")
    if not f.is_file():
        return None
    first = next((l.strip() for l in f.read_text(errors="replace").splitlines() if l.strip() and not l.strip().startswith("#")), "")
    m = re.fullmatch(r"v?([0-9]+\.[0-9]+\.[0-9]+)", first)
    if not m:
        raise ValueError(f".nvmrc at the base: want one exact Node version like 22.22.1, found {escalation.clean(repr(first), 60)}")
    return m[1]


def jdk(base):
    """The `java=` id of base's root .sdkmanrc, or None when there is none; ValueError naming the file when it does not hold
    exactly one id sdkman could name (so `$C/$1` never leaves its directory; `+` is sdkman's own, as in 21.0.13.1+2-tem). Other keys are ignored.
    shortcut: root .sdkmanrc only, read a per-service pin when a repo has two JDKs"""
    f = Path(base) / ".sdkmanrc"
    if f.is_symlink():
        raise ValueError(".sdkmanrc at the base is a symlink: want a plain file")
    if not f.is_file():
        return None
    ids = [v.strip() for k, _, v in (l.partition("=") for l in f.read_text(errors="replace").splitlines()) if k.strip() == "java"]
    if len(ids) != 1 or not re.fullmatch(r"[0-9][0-9A-Za-z._+]*-[a-z]+", ids[0]):
        raise ValueError(f".sdkmanrc at the base: want one java=<sdkman id> line like java=25.0.4-tem, found {escalation.clean(repr(ids), 120)}")
    return ids[0]


def prep(base, name, env, journal):
    """The id once `specter-jdk` holds it (one container, `name`: a hit only checks), or None: the image's JDK. ValueError: a
    malformed file; RuntimeError: the install failed or timed out (the container then killed by name)."""
    ident = jdk(base)
    if not ident:
        journal.write("toolchain", jdk="image", warning="no .sdkmanrc at the base root: the image's JDK")
        return None
    hit, secs = _install(f"java {ident}", name, f"{VOLUME}:/opt/sdkman/candidates/java", SCRIPT, ident, env)
    journal.write("toolchain", jdk=ident, hit=hit, secs=secs)
    return ident


def prep_node(base, name, env, journal):
    """prep's twin for the root .nvmrc's Node, into `specter-node`, or None: no Node (v420)."""
    v = node(base)
    if not v:
        journal.write("toolchain", node="none")
        return None
    hit, secs = _install(f"node {v}", name, f"{NODE_VOLUME}:/opt/specter-node", NODE_SCRIPT, v, env)
    journal.write("toolchain", node=v, hit=hit, secs=secs)
    return v


def _install(what, name, vol, script, ident, env):
    """(hit, seconds) of one install container on the default bridge (the only one with egress), under the toolchain lock (a batch's
    members never fill one volume at once); RuntimeError on a failure, a timeout or a lock that cannot be taken."""
    from workspace import lock  # here: workspace imports core, which imports this module
    fd, why = lock("toolchain.lock", "the toolchain lock", wait=True)
    if why:
        raise RuntimeError(why)
    try:
        return _run(what, name, vol, script, ident, env)
    finally:
        os.close(fd)


def _run(what, name, vol, script, ident, env):
    from core import _box_kill  # here: core imports this module
    cmd = ["docker", "run", "--rm", "--init", "--name", name, "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--memory", "1g",
           "--pids-limit", "256", "-v", vol, IMAGE, "timeout", "-k", "10", str(INSTALL_S), "bash", "-c", script, "bash", ident]
    t, r = time.time(), None
    try:
        r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=INSTALL_S + 60)
    except subprocess.TimeoutExpired:
        pass
    finally:
        if r is None:  # timed out or interrupted: the container may still be writing into the volume
            _box_kill(name, env)
    if r is None:
        raise RuntimeError(f"the install of {what} timed out after {INSTALL_S + 60}s")
    last = ((r.stdout + r.stderr).strip().splitlines() or ["no output"])[-1]
    if r.returncode:
        raise RuntimeError(f"the install of {what} exited {r.returncode}: {escalation.clean(last, 200)!r}")
    return r.stdout.strip().endswith("hit"), round(time.time() - t, 1)


def mount(ident):
    """docker run args that give a box or gate the JDK read-only, or none."""
    return ["-v", f"{VOLUME}:/opt/specter-jdk:ro", "-e", f"JAVA_HOME=/opt/specter-jdk/{ident}"] if ident else []


def mount_node(v):
    """docker run args that give the gate the .nvmrc Node read-only, or none."""
    return ["-v", f"{NODE_VOLUME}:/opt/specter-node:ro", "-e", f"NODE_HOME=/opt/specter-node/{v}"] if v else []
