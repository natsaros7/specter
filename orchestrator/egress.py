"""The box egress allowlist, host side (v120): the per-run network and relay, and what they log.

    allow(raw)                       the `egress_allow` config value, validated, or the default
    start(cfg, run_id, reports)      the --internal network and the relay on it; Halt(1, kind="infra") if it does not come up
    Egress.check()                   Halt(1, kind="infra") unless the relay runs: called before every dispatch
    Egress.drain(journal, dispatch)  the relay's log lines since the last drain as one `egress` journal event
    Egress.stop(journal)             kill the relay, remove the network; a failure is a journal warning
"""
import sys
sys.dont_write_bytecode = True
import json
import os
import re
import shutil
import stat
import subprocess
import time
from pathlib import Path

from container.egress_relay import name_ok  # the relay's own rule, so the config accepts exactly what the relay can match
from halt import Halt
from core import GATES_ENV_EXTRA, _box_kill, child_env, die

DEFAULT = ["api.anthropic.com"]
RELAY = Path(__file__).parent / "container" / "egress_relay.py"  # the orchestrator's own copy, never one from a sandbox or worktree
LOG_MAX = 1_000_000  # read per drain
REFUSED_MAX = 20


def allow(raw):
    if not isinstance(raw, list) or not 1 <= len(raw) <= 10:
        die("egress_allow", "must be a list of 1 to 10 DNS names")
    for n in raw:
        if not (isinstance(n, str) and name_ok(n)):  # lowercase, no trailing dot, port, scheme, wildcard or IP literal
            die("egress_allow", "each entry must be a lowercase DNS name like api.anthropic.com (no wildcard, port, scheme or IP)")
    return list(raw)


def start(cfg, run_id, reports):
    """Create the network and the relay, wait for its ready line. On any failure remove what was made and raise Halt."""
    wait = float(os.environ.get("SPECTER_EGRESS_WAIT_S", 10))  # parsed before anything exists: a bad value leaks nothing
    if not 0 < wait <= 300:
        raise Halt(1, "egress proxy did not start: SPECTER_EGRESS_WAIT_S must be a number of seconds in (0, 300]", kind="infra")
    eg = Egress(run_id, Path(reports) / "egress")
    try:
        eg.eg_dir.mkdir(parents=True, exist_ok=True)
        eg.log.unlink(missing_ok=True)  # a stale ready line must not pass for this relay's
        (eg.eg_dir / RELAY.name).unlink(missing_ok=True)  # never copy through a planted link
        relay = shutil.copyfile(RELAY, eg.eg_dir / RELAY.name)  # the run's own copy: no checkout is mounted, wherever it lives (#752)
        eg.docker("network", "create", "--internal", "-o", "com.docker.network.bridge.inhibit_ipv4=true", "--label", f"specter-run={run_id}", eg.net)
        eg.docker("run", "-d", "--rm", "--init", "--name", eg.relay, "--label", f"specter-run={run_id}", "--network", eg.net,
                  "--user", f"{os.getuid()}:{os.getgid()}", "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                  "--memory", "128m", "--cpus", "0.5", "--pids-limit", "128", "--sysctl", "net.ipv4.ip_forward=0",
                  "-v", f"{eg.eg_dir}:{eg.eg_dir}", cfg["box_image"],
                  "python3", "-I", str(relay), "--log", str(eg.log), "--allow", *cfg["egress_allow"])
        eg.docker("network", "connect", "bridge", eg.relay)
        deadline = time.monotonic() + wait
        while not any(r.get("reason") == "ready" for r in eg.rows(eg.read()[0])):
            if time.monotonic() >= deadline:
                raise RuntimeError("the relay wrote no ready line")
            time.sleep(0.1)
    except BaseException as e:  # SIGTERM (SystemExit) too: start never returned, so run_task's finally has nothing to stop
        eg.down()
        if isinstance(e, (OSError, RuntimeError, subprocess.SubprocessError)):
            raise Halt(1, f"egress proxy did not start: {str(e)[:300]}", kind="infra") from e
        raise
    return eg


class Egress:
    def __init__(self, run_id, eg_dir):
        self.net, self.relay = f"specter-{run_id}-net", f"specter-{run_id}-egress"  # the relay's name is the proxy host boxes use
        self.eg_dir, self.log, self.off = eg_dir, eg_dir / "egress.jsonl", 0
        self.env = child_env(*GATES_ENV_EXTRA)  # the docker client's endpoint, no token

    def docker(self, *args):
        r = subprocess.run(["docker", *args], env=self.env, capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise RuntimeError(f"docker {' '.join(args[:2])}: {(r.stderr or r.stdout).strip()[:200]}")
        return r.stdout

    def check(self):
        try:
            up = self.docker("container", "inspect", "--format", "{{.State.Running}}", self.relay).strip() == "true"
        except (OSError, RuntimeError, subprocess.SubprocessError):
            up = False
        if not up:  # guard: ORCH_SELFTEST_ONLY=o6
            raise Halt(1, "egress proxy down", kind="infra")

    def down(self):
        """Kill the relay (confirmed gone), remove the network; the problems, empty when clean."""
        out = []
        try:
            _box_kill(self.relay, self.env)
        except RuntimeError as e:
            out.append(str(e))
        try:
            self.docker("network", "rm", self.net)
        except (OSError, RuntimeError, subprocess.SubprocessError) as e:
            out.append(str(e))
        return out

    def stop(self, journal):
        for p in self.down():
            journal.write("warning", message=f"egress cleanup: {p[:300]}; by hand: docker rm -f {self.relay}; docker network rm {self.net}")

    def read(self):
        """(the complete lines the relay wrote since the last read, a problem or None). Never follows a link; reads at most LOG_MAX."""
        try:
            fd = os.open(self.log, os.O_RDONLY | os.O_NOFOLLOW)
        except OSError as e:
            return [], f"is unreadable ({e.strerror}); its refusals for this dispatch are unrecorded"
        try:
            st = os.fstat(fd)
            if not stat.S_ISREG(st.st_mode):
                return [], "is not a regular file"
            data = os.pread(fd, LOG_MAX, self.off)
        finally:
            os.close(fd)
        problem = f"grew by more than {LOG_MAX} bytes in one dispatch; the rest is skipped" if st.st_size - self.off > LOG_MAX else None
        data = data[:data.rfind(b"\n") + 1]  # a half-written last line waits for the next read
        self.off = st.st_size if problem else self.off + len(data)
        return data.decode("utf-8", "replace").splitlines(), problem

    @staticmethod
    def rows(lines):
        out = []
        for line in lines:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r, dict):
                out.append(r)
        return out

    def drain(self, journal, dispatch):
        """One `egress` event for the dispatch that just ended: the allowed count and at most REFUSED_MAX (host, reason) pairs, deny and error
        verdicts both. Hosts and reasons are re-checked here, so a hostile name reads (invalid).
        shortcut: log offsets attribute lines to a dispatch only while one box runs at a time; key the log by box name for parallel batches."""
        lines, problem = self.read()
        if problem:
            journal.write("warning", message=f"egress log {problem}")
        allowed, refused = 0, []
        for r in self.rows(lines):
            if r.get("verdict") == "allow":
                allowed += 1
            elif r.get("verdict") in ("deny", "error"):
                host, why = r.get("host"), r.get("reason")
                pair = {"host": host if isinstance(host, str) and name_ok(host) else "(invalid)",
                        "reason": why if isinstance(why, str) and re.fullmatch(r"[a-z0-9 -]{1,40}", why) else "(invalid)"}
                if pair not in refused:
                    refused.append(pair)
        extra = {"truncated": True} if len(refused) > REFUSED_MAX else {}
        journal.write("egress", dispatch=dispatch, allowed=allowed, refused=refused[:REFUSED_MAX], **extra)
