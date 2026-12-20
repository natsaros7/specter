"""Gate policy and the gate container. In runtime container the project's Gates run in a throwaway container on a clean
export of the committed head, never on the host in the worktree an agent wrote; the orchestrator reads only the container's
output. In runtime host they run on the host, so only an allowlist of row shapes may run there.

    rows(text)                         the Gates table's commands (the kit's reading)
    gates(text, container, guarded)    (commands, refusal): rows and refusal together, a refused table as the reason
    refusal(cmds, container, guarded)  why the rows may not run in this runtime, or None
    export(sandbox, head, dest)        dest gets exactly head's tracked tree
    argv(...) / run(...)               the gate container's docker command, and running it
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
from pathlib import Path

from core import _box_kill, _git, _killpg
from kitload import kit

GATE_M2 = "specter-acme-m2"  # shortcut: the gates' cache is Maven's and named for acme-shop, upgrade to a config key for another build tool
OUT_MAX = 10_000_000  # the gate container's output, all the orchestrator reads from it
# shortcut: checked after the run, so a gate can fill the disk before the halt, and a directory it made unreadable is neither
# counted nor removed; upgrade to a size-capped volume
EXPORT_MAX = 4_000_000_000
OPS = {"&&", "||", ";", "|", "&"}
# The cache is mounted read-only and copied per run: a plugin or test a run executes cannot poison the next run's gates.
# /m2ro is absent only under the selftest's fake docker. safe.directory: the bind mount's files can show another owner in the
# container (Colima), and git then refuses the export, so gates.py could not name the commit.
# Under the selftest's fake docker the container's processes inherit run()'s file-size limit (a real container does not; there
# only the docker client's output cap applies). The copy lifts that limit (run() leaves the hard limit raisable) and puts it
# back, hard and soft, before the gates start, unconditionally so a fake gate cannot lift it; the && chain fails closed.
# The rows run on a copy of the export in the container's own home (v262): the bind mount crosses the VM boundary, and the same
# selftest sections ran 1.4x slower on it (#656). The copy is made in the lifted window too; the export itself is mounted read-only.
PREP = ('mkdir -p "$HOME/.m2" && lim=$(ulimit -f) && ulimit -f unlimited && { [ ! -d /m2ro ] || cp -R /m2ro/. "$HOME/.m2/"; } '
        '&& rm -rf "$HOME/gates-tree" && cp -R . "$HOME/gates-tree" && ulimit -f "$lim" && cd "$HOME/gates-tree" '
        '&& printf "[safe]\\n\\tdirectory = %s\\n" "$PWD" > "$HOME/.gitconfig" && exec "$@"')


def rows(text):
    """The commands of the first Gate/Command table: the kit's reading (gates.gate_rows, the one the gate container runs).
    ValueError on a row that reading refuses; [] when there is no table."""
    return [cmd for _, cmd in kit("gates").gate_rows(text) or []]



def runs_maven(base):
    """True when a Gates row of the base's spec-rules.md names mvn or mvnw, or when that can't be read (it fails safe: the cache
    is mounted, as before v263)."""
    try:
        return any(re.search(r"\bmvnw?\b", c) for c in rows((Path(base) / ".specs/steering/spec-rules.md").read_text()))
    except (OSError, ValueError):
        return True


def gates(text, container, guarded):
    """(commands, why): the Gates table's commands and refusal's verdict on them; a row the kit refuses (a repeated label, a Command
    cell without exactly one code span) is the refusal, never an internal error."""
    try:
        cmds = rows(text)
    except ValueError as e:
        return [], f"gates: {e}"
    return cmds, cmds and refusal(cmds, container, guarded) or None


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


def refusal(cmds, container, guarded):
    """Why these Gates rows may not run, or None. Container: the gate container has no docker, so a row with a word (not a
    flag) naming docker is refused. Host: every segment must be `sh|bash|python3 <guarded path> ...` or `mkdir -p <dir>...`, nothing else.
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
            if any(re.search(r"\bdocker\b", t) for w in segs for t in w if not t.startswith("-")):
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


def export(sandbox, head, dest, base=None):
    """dest (new) gets head's tracked files and a .git, nothing else: an ignored or untracked file the agent planted never
    reaches the gates. The .git lets gates.py name the commit it checked, which ready.py requires. Without base it holds one
    commit. With base (a task's gate round) it holds head's history and origin/main names base, so a gate that diffs against
    origin/main (specter's guards, the release check) sees the task's own change, not every file (#657). The fetch is as deep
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
    for args in steps + ([("update-ref", "refs/remotes/origin/main", base)] if base else []):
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


def argv(name, image, memory, cpus, base, export_dir, timeout_s, m2=True, scope=None):
    """docker run for one gate run: no network, no capabilities, the host's uid, no writable mount (PREP copies the export into the
    container and the rows run there, `--specs .specs` from the copy), the trusted gates.py and Gates table from the base read-only,
    and `timeout` inside so it ends even without the orchestrator. m2: mount the gates' Maven cache (PREP copies it in only when mounted)."""
    return ["docker", "run", "--rm", "--init", "--name", name, "--user", f"{os.getuid()}:{os.getgid()}",
            "--memory", memory, "--cpus", str(cpus), "--pids-limit", "1024", "--network", "none",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "-e", "HOME=/tmp",
            "-v", f"{base}:{base}:ro", "-v", f"{export_dir}:{export_dir}:ro", *(("-v", f"{GATE_M2}:/m2ro:ro") if m2 else ()), "-w", str(export_dir),
            image, "timeout", "-k", "10", str(timeout_s + 30), "sh", "-c", PREP, "sh",
            "python3", "-I", "-B", f"{base}/.specs/kit/scripts/gates.py", "--specs", ".specs",
            "--file", f"{base}/.specs/steering/spec-rules.md"] + (["--scope", scope] if scope else [])  # a task round: its rows only (v265)


def takes_scope(base):
    """True when the base's gates.py (the one a round runs) knows --scope and its ready.py (the one assemble runs) knows --scoped.
    An older gates.py exits 2 on --scope, and an older ready.py refuses every scoped block, so False means every row, as before
    v265. False too when either can't be read. One probe for the rounds and assemble, so the two never disagree."""
    kit = Path(base) / ".specs/kit/scripts"
    try:
        return all(flag in (kit / name).read_text(errors="replace") for name, flag in (("gates.py", "--scope"), ("ready.py", "--scoped")))
    except OSError:
        return False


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
