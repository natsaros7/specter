"""Station: gates, the project's Gates on the committed head (gatebox's container, or gates.py on the host).
Named gaterun: kit/scripts/gates.py shares sys.path in tests/prop.py. Mixed into TaskRun."""
import sys
sys.dont_write_bytecode = True
import os
import re
import shutil
import signal
import subprocess
import time

import escalation
import gatebox
from halt import Halt
from core import _killpg, stop_requested
from workspace import lock

ENV_FAULTS = ("unable to resolve docker endpoint", "Cannot connect to the Docker daemon", "docker: command not found", "docker: not found",
              "command not found: docker", "permission denied while trying to connect to the Docker daemon",
              r'context "[^"]+": context not found', r'^(docker: )?error during connect: (Get|Post|Head|Delete) "')  # Docker's own wording: a gate failing with one is the host's fault, not the code's


# v420: the words Maven, the Maven wrapper (3.4, 3.3) and npm print when the gate cache lacks what a row needs (the spike's report,
# docs/evals/2026-12-26-gate-dep-cache-spike.md): a hold for a refill, not a fix round an agent cannot win
CACHE_MISS = (r"in offline mode and the artifact \S+ has not been downloaded from it before", r"^Failed to install the Maven distribution$",
              r"^(curl|wget): Failed to fetch \S*apache-maven-", r"^npm error code ENOTCACHED$", "^" + re.escape(gatebox.COPY_FAILED) + "$")
REFILL = "fill it with `specter_run.py cache` from the default branch, or `--ref <sha>` once a commit you trust holds the dependency"


def cache_miss(text):
    """The first line of gate output saying the gate cache lacks a dependency, or None."""
    return next((l.strip() for l in text.splitlines() if any(re.search(p, l.strip()) for p in CACHE_MISS)), None)


def env_fault(text):
    """The first line of gate output that matches a known container or runtime fault, or None."""
    return next((l.strip() for l in text.splitlines() if any(re.search(p, l.strip()) for p in ENV_FAULTS)), None)


def one_block(text):
    """True when the output ends in exactly one Gates block, its verdict line last: a green gates.py prints gate output only
    indented (GATES_PASS_OUTPUT, #770), so a second block or text after the verdict came from elsewhere. Gates.gates and the
    story's tip gate run (operations.py) both ask."""
    lines = text.rstrip().splitlines()
    return sum(l == "### Gates" for l in lines) == 1 and lines[-1].startswith("- verdict: ")


def verdict(rc, out, container=True):
    """rc (0 green, 1 red) when a finished gate run reads as the gates' own verdict; else the Halt for what ended it: a Docker
    fault in red output is the host's (`docker`), a gate cache miss in it `infra` (v420), a capped output (container only: a host
    run has no cap) is `gate-limit`, an rc other than 0 or 1 is `unexpected`, a green run not ending in exactly one Gates block is
    a tripwire. The task's station asks;
    the story's tip gates will (v090 task 16)."""
    fault = rc and env_fault(out.read_text(errors="replace"))
    if fault:  # agent-written output: quoted, stripped of control characters and capped, so it reads as evidence and not as our verdict
        line = escalation.clean(fault, 200)
        raise Halt(1, f"environment (gate output, quoted): {line!r} ({out.name})", kind="docker")
    miss = rc and cache_miss(out.read_text(errors="replace"))
    if miss:  # agent-written output too: a forged line turns a red into a hold, never into a green
        raise Halt(1, f"environment (gate cache miss, quoted): {escalation.clean(miss, 200)!r} ({out.name}); {REFILL}", kind="infra")
    capped = container and rc and out.stat().st_size >= gatebox.OUT_MAX
    if rc == -signal.SIGXFSZ or capped:  # guard: ORCH_SELFTEST_ONLY=o6b
        # the docker client is Go: it ignores SIGXFSZ, so a capped write is EFBIG and a plain rc 1 with the file at the cap
        raise Halt(1, f"gate output over {gatebox.OUT_MAX} bytes ({out.name})", kind="gate-limit")
    if rc not in (0, 1):
        raise Halt(1, f"gates exited {rc} (neither green nor red)", kind="unexpected")
    if rc == 0 and not one_block(out.read_text(errors="replace")):
        raise Halt(1, f"green gate output must end in exactly one Gates block ({out.name})", kind="tripwire")
    return rc


class Gates:
    """Hands the line the gate rc and its output file."""
    jdk = None  # the base's .sdkmanrc java id, once Prepare.jdk_prep installed it (container runtime)
    node = None  # the base's .nvmrc Node version, once Prepare.node_prep installed it (v420)

    def gates(self):
        out = self.reports / f"gate-{len(self.outputs)}.out"
        env = self.gates_env()
        if self.cfg["runtime"] == "container":
            rc = self.gate_container(out, env)
        else:
            rc = self.gates_host(out, env)
        self.outputs.append(out)  # a timed-out run's output is evidence too
        if rc is None:
            raise Halt(1, f"gates timed out after {self.cfg['timeout_s']}s", kind="gate-limit")
        self.verify("gates")  # gate commands run worker code: they may not touch the base, the sandbox or any ref either
        self.journal.write("gate", rc=rc, round=self.round, output=str(out))
        return verdict(rc, out, self.cfg["runtime"] == "container")

    def gate_container(self, out, env):
        """The Gates in a throwaway container on a fresh export of the head (gatebox); None on timeout."""
        c, n = self.cfg, len(self.outputs)
        dest = self.gatesdir / str(n)
        try:
            # origin/<default branch> = the task base (#657, v410); shortcut: a run without a platform has no trusted remote to ask, so main
            gatebox.export(self.sandbox, self.head, dest, base=self.base, branch=(self.plat and self.plat.default_branch()) or "main")
            name = f"specter-{self.journal.path.stem}-gates-{n}"
            cmd = gatebox.argv(name, c["gate_image"] or c["box_image"], c["box_memory"], c["gate_cpus"], self.base_wt, dest, c["timeout_s"],
                               cache=c.get("gate_cache"), scope=self.base if gatebox.takes_scope(self.base_wt) else None,  # v265
                               jdk=self.jdk, node=self.node, docker=bool(c.get("gate_docker")))
            fd = self.gate_lock()
            try:
                with gatebox.sidecar(name, c, env):
                    rc = gatebox.run(cmd, name, out, dest, c["timeout_s"], env)  # timeout_s counts from here, after the wait
            finally:
                os.close(fd)
            used = gatebox.disk_use(dest)
            if used > gatebox.EXPORT_MAX:  # after the run: the export is read-only since v262, so only the fetch can make it this big
                shutil.rmtree(dest, ignore_errors=True)
                raise RuntimeError(f"the export grew to {used} bytes (cap {gatebox.EXPORT_MAX}); removed")
            return rc
        except (OSError, RuntimeError) as e:
            if out.exists():
                self.outputs.append(out)
            raise Halt(1, f"gate container: {e}", kind="gate-limit" if "export grew" in str(e) else "infra")

    def gate_lock(self):
        """The fd that holds STATE/locks/gates.lock: one task gate container at a time on this host (REQ-V090-07), however many
        lines run; the story tip's gate run joins it in v090 task 16. STOP is read before the wait and again once the lock is
        held, so a STOP set during the wait starts no gate.
        gate_wait journals the seconds waited."""
        if stop_requested():
            raise Halt(3, "STOP file present")
        t = time.monotonic()
        fd, why = lock("gates.lock", "the gate lock", wait=True)
        if why:
            raise Halt(1, why, kind="infra")
        try:
            self.journal.write("gate_wait", seconds=round(time.monotonic() - t, 1))
            if stop_requested():
                raise Halt(3, "STOP file present")
        except BaseException:  # a failed journal write or the STOP: the lock goes with it
            os.close(fd)
            raise
        return fd

    def gates_host(self, out, env):
        """gates.py from the base (trusted) against the task worktree, on the host; None on timeout."""
        cmd = [sys.executable, "-I", "-B", str(self.base_wt / ".specs/kit/scripts/gates.py"), "--specs", str(self.task_wt / ".specs"),
               "--file", str(self.base_wt / ".specs/steering/spec-rules.md"), *(("--scope", self.base) if gatebox.takes_scope(self.base_wt) else ())]
        with open(out, "w") as f:
            # shortcut: bound before __init__ spawns, but a handler can still run between the fork and the pid store (orphaning the
            # gates), upgrade with a deferring signal handler or the container runtime
            p = subprocess.Popen.__new__(subprocess.Popen)
            try:
                p.__init__(cmd, cwd=self.task_wt, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, env=env, start_new_session=True)
                return p.wait(timeout=self.cfg["timeout_s"])
            except subprocess.TimeoutExpired:
                return None
            finally:
                if getattr(p, "pid", None) and p.returncode is None:  # spawned and not yet reaped
                    _killpg(p.pid, signal.SIGKILL)  # stragglers too, also on interrupt
                    p.wait()
