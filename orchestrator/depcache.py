"""A project's gate dependency cache (v420, #861): one Docker volume, named by the run config's gate_cache, holding m2/ (Maven's
~/.m2 with the wrapper's dists) and npm/ (~/.npm). Every gate mounts it read-only and copies it in (gatebox.PREP); only the fill,
`specter_run.py cache`, writes it.

    name_ok(name, runtime)                    the gate_cache value is a volume this key may name
    check(cfg, base, env, journal)            at a run's start: the volume and its stamp are there; journal the stale lock files
    fill(cfg, sandbox, ref, env, journal)     specter_run.py cache: fill from a trusted commit, prove offline, then stamp
    lock_files(repo, rev)                     {path: blob id} of the files that pick what the cache must hold
"""
import sys
sys.dont_write_bytecode = True
import json
import os
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import core
import gatebox
import toolchain
from gaterun import REFILL, one_block

LOCKS = ("pom.xml", "package-lock.json", ".nvmrc")
WRAPPER = ".mvn/wrapper/maven-wrapper.properties"
WANT = "must be a Docker volume name like specter-cache-shop (not the box's, a toolchain's or a run's), with runtime container"


def name_ok(name, runtime):
    """True for a volume name gate_cache may hold: runtime container, Docker's shape, never the box's own cache (an agent could plant
    a jar the gates run), a toolchain volume, or a name operations' cleanup sweeps as a run's (it would remove the cache)."""
    from operations import LEFT  # here: operations imports this module
    return (runtime == "container" and isinstance(name, str) and bool(re.fullmatch(r"[a-z0-9][a-z0-9_.-]{1,63}", name))
            and name not in (core.BOX_M2, toolchain.VOLUME, toolchain.NODE_VOLUME) and not LEFT.match(name))


def _docker(args, env):
    try:
        return subprocess.run(["docker", *args], env=env, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        return subprocess.CompletedProcess(args, 1, "", str(e))


def stamp_path(state, name):
    """The stamp: a host file, so no container reads or writes it. It exists only after a fill whose offline proof was green."""
    return Path(state) / "caches" / f"{name}.json"


def lock_files(repo, rev="HEAD"):
    """{path: git blob id} at rev of every pom.xml, package-lock.json, .nvmrc and Maven wrapper properties, at any depth."""
    r = core._git(repo, "ls-tree", "-r", "-z", rev)
    if r.returncode:
        raise RuntimeError(f"git ls-tree {rev} failed: {r.stderr.strip()[-200:]}")
    entries = (e.partition("\t") for e in r.stdout.split("\0") if e)
    return {path: meta.split()[2] for meta, _, path in entries
            if path.rsplit("/", 1)[-1] in LOCKS or path == WRAPPER or path.endswith("/" + WRAPPER)}


def check(cfg, base, env, journal, state=core.STATE):
    """With gate_cache: RuntimeError naming the fill when the volume or its stamp is missing (inspect only: `docker run -v` would
    create an empty volume); else journal dep_cache with the lock files that differ from the fill's. Stale is a line, not a halt:
    a story's own dependency change makes every later base differ, and a refill from the default branch would not help."""
    name = cfg.get("gate_cache")
    if not name:
        if not cfg.get("gate_docker") and fetches(base):  # an offline gate with no cache: every such row fails, a fix round each
            raise RuntimeError(f"a Gates row runs Maven or npm but the config names no gate_cache: set it, then {REFILL}")
        return
    if _docker(["volume", "inspect", name], env).returncode:
        raise RuntimeError(f"gate cache {name} does not exist: {REFILL}")
    try:
        st = json.loads(stamp_path(state, name).read_text())
        files, commit, root = dict(st["files"]), st["commit"], st["root"]
    except (OSError, ValueError, KeyError, TypeError):
        raise RuntimeError(f"gate cache {name} has no stamp from a proven fill: {REFILL}") from None
    if root != roots(base):  # two configs naming one volume: one project's gates would resolve the other's fill
        raise RuntimeError(f"gate cache {name} was filled from another repository (root {root}): name a volume of this project's own and "
                           f"{REFILL}")
    now = lock_files(base)
    journal.write("dep_cache", volume=name, commit=commit, filled=st.get("filled"),
                  stale=sorted(p for p in set(now) | set(files) if now.get(p) != files.get(p)))


def roots(repo, rev="HEAD"):
    """The root commits of rev: what ties a stamp to one repository whatever its remote is called."""
    return core._git(repo, "rev-list", "--max-parents=0", rev).stdout.split()


def fetches(base):
    """True when a Gates row of the base's spec-rules.md runs mvn, mvnw or npm as a command word (not a script named after one);
    False when there is no readable table (the gate's own check names that)."""
    try:
        return any(re.search(r"(?:^|[\s;&|(/])(mvnw?|npm)(?=\s|$)", c) for c in gatebox.rows((Path(base) / ".specs/steering/spec-rules.md").read_text()))
    except (OSError, ValueError):
        return False


def resolve(sandbox, ref):
    """(sha, label) of the commit to fill from: ref as the maintainer gave it, else the tip of origin/<default branch>, fetched with
    the operator's own git (their credentials: this is the maintainer's command); sha None when it names no commit."""
    if not ref:
        def git(*a):
            return subprocess.run(["git", "-C", str(sandbox), *a], capture_output=True, text=True,  # noqa: env - the maintainer's fetch, their credentials
                                  timeout=600)
        m = re.search(r"^ref: refs/heads/(\S+)\tHEAD$", git("ls-remote", "--symref", "origin", "HEAD").stdout, re.M)
        if not m or git("fetch", "-q", "--no-tags", "origin", f"+refs/heads/{m[1]}:refs/remotes/origin/{m[1]}").returncode:
            return None, "origin's default branch"
        ref = f"refs/remotes/origin/{m[1]}"
    r = core._git(sandbox, "rev-parse", "--verify", "-q", f"{ref}^{{commit}}")
    return (r.stdout.strip() or None) if r.returncode == 0 else None, ref.replace("refs/remotes/", "")


def kept(out, runs):
    """A red step's output, moved into the run's own folder before the work dir goes (#885): where it is now, or why it is lost."""
    try:
        runs.mkdir(parents=True, exist_ok=True)
        return Path(shutil.move(str(out), str(runs / out.name)))
    except OSError as e:
        return f"lost, it could not be kept in {runs} ({e})"


def fill(cfg, sandbox, ref, env, journal, state=core.STATE):
    """specter_run.py cache, the only caller (fill_reach_test.py): 0 when the cache is filled and proven, 1 when a step failed, 2 on
    bad input. The commit's own rows run once through gatebox.argv(fill=True), the gate's docker run with the network on and the cache
    writable, which saves the run's ~/.m2 and ~/.npm into it; then once as a plain gate (offline unless gate_docker). It refuses while a
    container mounts the volume (a live gate's copy would lose files under the swap) or its stamp names another repository's root
    commits. The stamp goes first and comes back only after a
    green proof. shortcut: one fill at a time per volume, add a lock when two operators refill at once (the mount check narrows it).
    shortcut: the cache only grows across refills, add --clean when its size slows the per-run copy."""
    name, docker = cfg.get("gate_cache"), bool(cfg.get("gate_docker"))
    if not name:
        print("cache: the config names no gate_cache: nothing to fill")
        return 2
    if core._git(sandbox, "rev-parse", "--is-shallow-repository").stdout.strip() == "true":  # its roots are the shallow boundary
        print(f"cache: {sandbox} is a shallow clone, whose root commits the stamp cannot name: `git fetch --unshallow` first")
        return 2
    sha, label = resolve(sandbox, ref)
    if not sha:
        print(f"cache: {label} names no commit")
        return 2
    live = _docker(["ps", "-q", "--filter", f"volume={name}"], env)
    if live.returncode or live.stdout.strip():
        print(f"cache: {name} is mounted by running containers ({' '.join(live.stdout.split()) or live.stderr.strip()}): refill when they end")
        return 1
    run, stamp = journal.path.stem, stamp_path(state, name)
    try:
        theirs = json.loads(stamp.read_text()).get("root")
    except (OSError, ValueError, AttributeError):
        theirs = None
    if theirs and theirs != roots(sandbox, sha):  # the volume is another repository's: refilling it would hand its gates this one's
        print(f"cache: {name} is stamped for another repository (root {theirs}): name a volume of this project's own")
        return 1
    work, runs = Path(state) / "work" / f"cache-{run}", Path(state) / "runs" / run  # runs/<run>: a red step's output stays (#885)
    try:
        stamp.unlink()
    except FileNotFoundError:
        pass
    try:
        work.mkdir(parents=True)
        base, tree = work / "base", work / "tree"  # two exports: the gate mounts the trusted base and the tree it copies apart
        gatebox.export(sandbox, sha, base)
        gatebox.export(sandbox, sha, tree)
        jdk, node = toolchain.prep(base, f"specter-{run}-cache-toolchain", env, journal), toolchain.prep_node(base, f"specter-{run}-cache-node", env, journal)
        for step in ("fill", "proof"):
            n, out = f"specter-{run}-cache-{step}", work / f"{step}.out"
            cmd = gatebox.argv(n, cfg["gate_image"] or cfg["box_image"], cfg["box_memory"], cfg["gate_cpus"], base, tree, cfg["timeout_s"], cache=name,
                               jdk=jdk, node=node, docker=docker, fill=step == "fill")
            with gatebox.sidecar(n, cfg, env):
                rc = gatebox.run(cmd, n, out, tree, cfg["timeout_s"], env)
            text = out.read_text(errors="replace")
            print(f"cache {step}: rc {rc}, " + next((l for l in reversed(text.splitlines()) if l.startswith("- verdict: ")), "no verdict line"))
            journal.write("cache", step=step, rc=rc, volume=name, commit=sha)
            if step == "fill" and rc not in (0, 1):  # 3: the save failed; None: timed out
                print(f"cache: the fill did not finish (rc {rc}): no stamp; its output: {kept(out, runs)}")
                return 1
        if rc != 0 or not one_block(text):
            print(f"cache: the proof is not green: no stamp. A row that needs what no row fetched, or a red {label}, leaves it so; "
                  f"its output: {kept(out, runs)}")
            return 1
        tmp = stamp.with_suffix(".tmp")
        stamp.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(json.dumps({"volume": name, "commit": sha, "ref": label, "filled": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                   "files": lock_files(sandbox, sha), "root": roots(sandbox, sha), "offline": not docker}, indent=1) + "\n")
        os.replace(tmp, stamp)
        print(f"cache: {name} filled from {label} ({sha[:12]}) " + ("(gate_docker: the proof had network, and so do the gates: they fetch "
                                                                     "what the cache lacks, which only speeds them up)" if docker else "and proven offline"))
        return 0
    except (OSError, RuntimeError, ValueError) as e:
        print(f"cache: {e}")
        return 1
    finally:
        shutil.rmtree(work, ignore_errors=True)
