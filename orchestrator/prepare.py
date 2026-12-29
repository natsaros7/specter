"""Station: precheck (input and platform preconditions, before anything is created) and prepare (worktrees and
invariants, the preflight command, the Gates rows this runtime may run). Mixed into TaskRun."""
import sys
sys.dont_write_bytecode = True
import os
import re
import signal
import subprocess
from pathlib import Path

import depcache
import gatebox
import escalation
import toolchain
from halt import Halt
from platform_gh import STOP, PlatformError, merged_tasks
from record import FOLLOW_UP
from resume import ESCALATED, unmerged
from core import BOX_TOKEN, _git, _killpg, _show, preconditions, ready_tasks
from workspace import _manifest, box_refused


def integration(feature):
    """The story's integration branch: every factory PR targets it, and the bar merges into it (v200)."""
    return f"orch/{feature}/integration"


def precheck(sandbox, feature, n, plat):
    """Exit 2 on bad input, failed preconditions included (one stderr line), before anything is created; None when the task may start."""
    def bad(msg):
        print(f"task: {msg}", file=sys.stderr)
        return 2
    if not sandbox.is_dir() or _git(sandbox, "rev-parse", "--git-dir").returncode:
        return bad(f"sandbox: {sandbox} is not a git repository")
    if _git(sandbox, "status", "--porcelain").stdout.strip():
        return bad("sandbox: the working tree must be clean")
    fails = preconditions(sandbox, feature)
    if fails:
        return bad("preconditions failed: " + "; ".join(fails))
    try:
        # v490: a merged prerequisite is done, ticked or not; the task's own merged PR stays resume's (it exits 0, writing nothing)
        merged = [m for m, _ in merged_tasks(plat, feature) if m != n] if plat else ()
    except PlatformError as e:
        return bad(str(e))
    if n not in ready_tasks(_show(sandbox, f".specs/features/{feature}/tasks.md"), merged):
        return bad(f"task {n} is not ready (ticked, blocked by after:, or missing)")
    if plat:
        branch = integration(feature)
        try:
            default = plat.default_branch()  # every task: the gate export reuses the cached name, and a failed read stops here
            tip = plat.remote_sha(f"refs/heads/{branch}")
            if tip is None:  # the story's first task: publish creates the branch at this base, the default branch's tip
                branch = default
                tip = branch and plat.remote_sha(f"refs/heads/{branch}")
        except PlatformError as e:
            return bad(str(e))
        if not branch:
            return bad("the platform remote has no default branch")
        if tip != _git(sandbox, "rev-parse", "HEAD").stdout.strip():  # guard: ORCH_SELFTEST_ONLY=o24
            return bad(f"the sandbox's HEAD is not {branch} ({tip}): fetch the sandbox and check it out")
        try:
            miss = plat.missing_labels((ESCALATED, FOLLOW_UP, STOP))
        except PlatformError as e:
            return bad(str(e))
        if miss:
            return bad("create the missing label(s), then rerun:\n" + "\n".join(f"gh label create {m} --repo {plat.repo}" for m in miss))
        try:
            wait = unmerged(plat, feature, n, _show(sandbox, f".specs/features/{feature}/tasks.md"))
        except PlatformError as e:
            return bad(str(e))
        if wait:
            return bad(f"ticked prerequisite {', '.join(f'task {m} (open PR #{p})' for m, p in wait)}: merge it at the bar, then rerun (#157)")
    return None


def run_setup(cfg):
    """What this run runs with, for the journal: runtime, each runner's model, cmd and env names (never a value), images, the config
    path and hash, and specter's own commit. An argument holding the box token's value, and the value of a NAME=value argument
    (`env API_KEY=...`), are redacted."""
    tok = os.environ.get(BOX_TOKEN)
    hide = lambda a: "[redacted]" if tok and tok in a else re.sub(r"^([A-Za-z_]\w*)=.*", r"\1=[redacted]", a, flags=re.S)
    here = _git(Path(__file__).parent, "describe", "--always", "--dirty", "--abbrev=40", "--exclude=*")  # no tags: the full sha
    return {"runtime": cfg["runtime"], "config": cfg.get("path"), "config_sha256": cfg.get("sha256"), "box_image": cfg["box_image"], "gate_image": cfg["gate_image"],
            "specter": here.stdout.strip() if here.returncode == 0 else None,
            "runners": {r: {"model": c["model"], "cmd": [hide(a) for a in c["cmd"]], "env_pass": c["env_pass"]} for r, c in cfg["runners"].items()}}


class Prepare:
    """Hands the line a workspace at the base, its invariants recorded."""

    def prepare(self):
        """Worktrees and invariants, the preflight command, the Gates rows this runtime may run: before any dispatch."""
        self.setup()
        self.box_paths()
        self.preflight()
        self.check_gates()
        self.jdk, self.node = self.jdk_prep(), self.node_prep()
        self.cache_check()

    def setup(self):
        self.journal.write("run_setup", **run_setup(self.cfg))
        self.check_remote()
        self.base = _git(self.sandbox, "rev-parse", "HEAD").stdout.strip()
        for d in (self.reports, self.outbox, self.inputs, self.gatesdir):
            d.mkdir(parents=True, exist_ok=d == self.reports)  # egress.start made reports/egress already; the other three still fail on a reused run id
        for wt in (self.base_wt, self.task_wt):
            r = _git(self.sandbox, "worktree", "add", "--detach", str(wt), self.base)
            adm = _git(wt, "rev-parse", "--absolute-git-dir").stdout.strip() if not r.returncode else ""
            self.adm[wt.name] = adm
            head = _git(wt, "rev-parse", "HEAD", adm=adm).stdout.strip() if adm else None
            if head != self.base:
                raise Halt(1, f"cannot create a worktree at the base: {r.stderr.strip() or head}", kind="infra")
        self.head = self.base
        self.inv = {"gitdir": self.gitstate(), "refs": _git(self.sandbox, "for-each-ref").stdout,
                    "sandbox": _git(self.sandbox, "status", "--porcelain", "--ignored").stdout, "base": _manifest(self.base_wt),
                    "taskgit": self.taskgit(), "work": ["base", "gates", "inputs", "outbox", "reports", "task"]}
        self.mark_start()

    def box_paths(self):
        """#830: a task whose Touches (its declared writes) name a path the box never writes stops here, before any dispatch spends
        on it. Not its text: a Verify line may name a workflow it only reads; a write the Touches miss halts in build instead."""
        hit = [p for p in dict.fromkeys(self.touched_paths()) if box_refused([p], extra=self.cfg.get("box_refuses", ()))]
        if hit:
            raise Halt(1, f"task {self.n} names {', '.join(f'`{p}`' for p in hit)}: the box never writes it (its agent asks for "
                          "a grant a headless run never gets), so a human lands this file", kind="box-path")

    def preflight(self):
        cmd = self.cfg.get("preflight")
        if not cmd:
            return
        out = self.reports / "preflight.out"
        with open(out, "w") as f:
            p = subprocess.Popen.__new__(subprocess.Popen)
            try:
                p.__init__(cmd, cwd=self.task_wt, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, env=self.gates_env(), start_new_session=True)
                rc = p.wait(timeout=120)
            except (OSError, subprocess.TimeoutExpired) as e:
                rc = str(e)
            finally:
                if getattr(p, "pid", None):
                    _killpg(p.pid, signal.SIGKILL)  # a hung grandchild too
                    p.wait()
        self.journal.write("preflight", cmd=cmd, rc=rc, output=str(out))
        if rc != 0:
            raise Halt(1, f"environment: preflight failed (output in {out.name})", kind="preflight")

    def check_gates(self):
        """Fail closed on Gates rows this runtime cannot run safely (gatebox.refusal), before any dispatch."""
        cmds, why = gatebox.gates(self.at_base(".specs/steering/spec-rules.md"), self.cfg["runtime"] == "container",
                                  lambda paths: self.guarded(paths, entry=False),  # explicit guards only: the entry guard is the trust check's
                                  self.cfg.get("gate_docker"))
        if not cmds and not why:
            raise Halt(1, "gates: no Gate/Command table with a command at base", kind="decision", cause=escalation.IMPOSSIBLE)
        if why:
            raise Halt(1, why, kind="decision", cause=escalation.IMPOSSIBLE)

    def jdk_prep(self):
        """The base's .sdkmanrc java id, installed for the box and the gate (container runtime), or None: the image's JDK."""
        if self.cfg["runtime"] != "container":
            return None
        try:
            return toolchain.prep(self.base_wt, f"specter-{self.journal.path.stem}-toolchain", self.gates_env(), self.journal)
        except ValueError as e:
            raise Halt(1, str(e), kind="decision", cause=escalation.ENVIRONMENT)
        except (OSError, RuntimeError) as e:
            raise Halt(1, f"toolchain: {e}", kind="infra")

    def node_prep(self):
        """v420: the base's .nvmrc Node, installed for the gate (container runtime), or None: no Node."""
        if self.cfg["runtime"] != "container":
            return None
        try:
            return toolchain.prep_node(self.base_wt, f"specter-{self.journal.path.stem}-node", self.gates_env(), self.journal)
        except ValueError as e:
            raise Halt(1, str(e), kind="decision", cause=escalation.ENVIRONMENT)
        except (OSError, RuntimeError) as e:
            raise Halt(1, f"toolchain: {e}", kind="infra")

    def cache_check(self):
        """v420: the project's gate cache is there and stamped by a proven fill for this repository, or, with no gate_cache, no Gates row
        fetches with Maven or npm into an offline gate. Container runtime only: a host-mode gate has the network."""
        if self.cfg["runtime"] != "container":
            return
        try:
            depcache.check(self.cfg, self.base_wt, self.gates_env(), self.journal)
        except (OSError, RuntimeError) as e:
            raise Halt(1, f"gate cache: {e}", kind="infra")
