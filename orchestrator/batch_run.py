"""Station: the batch ([REQ-V490-04], v490 task 4). Which ready tasks of a story run at once (batch.form on the design's Touches,
cut to the Docker VM's memory), and two or more of them run as one `task` child each, on its own clone of the sandbox at the
tip, every exit collected before the loop acts on any. Mixed into TaskLoop, whose run_tasks calls it."""
import sys
sys.dont_write_bytecode = True
import os
import shutil
import subprocess
import time

import batch
import core
from workspace import lock, repo_key

MIB = 1 << 20


def mem_bytes(size):
    """config.load_config's box_memory ("4g", "512m") in bytes."""
    return int(size[:-1]) * (1024 if size[-1] == "g" else 1) * MIB


def fit(members, box_memory, total):
    """The first k members (at least one) that fit total bytes: k boxes with their egress relays (128 MiB each), one toolchain
    install (1 GiB; the toolchain lock runs one at a time) and one gate round (the gate container and its docker sidecar,
    2 x box_memory; the gate lock runs one at a time). total None (the read failed): one."""
    box = mem_bytes(box_memory)
    return members[:max([k for k in range(1, len(members) + 1) if total and k * (box + 128 * MIB) + 1024 * MIB + 2 * box <= total] or [1])]


class BatchRun:
    """The batch's members, their clones and children; batch_dirs for story-end cleanup."""

    def batch_of(self, s, f, ready, sha):
        """This pass's members: ready[:1] at one agent, else batch.form on design.md's Touches at sha, cut by fit() to `docker
        info`'s MemTotal in the factory's Docker environment (a cut is journaled as batch_cut)."""
        if self.cfg.get("max_agents", 1) < 2 or len(ready) < 2:
            return ready[:1]
        design = core._git(self.plat.owned(), "show", f"{sha}:.specs/features/{f}/design.md").stdout
        members = batch.form(ready, lambda n: core.touches(design, n), self.cfg["max_agents"])
        if len(members) < 2:
            return members
        r = self.docker("info", "--format", "{{.MemTotal}}")
        total = int(r.stdout.strip()) if r is not None and r.returncode == 0 and r.stdout.strip().isdigit() else None
        kept = fit(members, self.cfg["box_memory"], total)
        if kept != members:
            self.journal.write("batch_cut", members=members, kept=kept, mem_total=total)
        return kept

    def run_batch(self, s, f, members, ref, sha):
        """{n: (exit code, the child's journal or None, its last stderr line)}: the sandbox moved to sha, one clone of it per member
        at STATE/work/batch-<id>/<n> (made under the sandbox lock, detached at sha, no hook, template or filter of the operator's),
        one child per member started together with its stderr in batch-<id>/<n>.err, every child reaped before this returns or
        raises (on any exception or signal: terminate, 30 s, kill). A clone whose child exited 0 is removed; the others and every
        .err file stay for the maintainer until story-end cleanup."""
        stem, work = self.journal.path.stem, self.journal.root / "work"
        bid = f"{stem}-b{len(list(work.glob(f'batch-{stem}-b*'))) + 1}"
        home = work / f"batch-{bid}"
        self.journal.write("batch_start", feature=f, members=members, tip=sha, id=bid, worst=len(members) * self.cfg.get("max_dispatches", 0))
        self.move(s, ref, sha)
        home.mkdir(parents=True)
        fd, why = lock(f"sandbox-{repo_key(self.sandbox)}", f"the sandbox {self.sandbox}")
        from task_loop import RELEASE, Held  # here: task_loop imports this module
        if why:
            raise Held(s.n, why, "infra", f"let that run end (or stop it), {RELEASE}")
        try:
            for n in members:
                r = core._git(self.sandbox, "clone", "-q", "--local", "--no-checkout", "--template=", str(self.sandbox), str(home / str(n)))
                r = r.returncode and r or core._git(home / str(n), "checkout", "-q", "--detach", sha)  # no checkout: every file reads deleted
                if r.returncode:
                    raise Held(s.n, f"cannot clone the sandbox for task {n}: {r.stderr.strip()[-200:]}", "infra", f"clean the sandbox, {RELEASE}")
        finally:
            os.close(fd)
        # shortcut: members' boxes share specter-box-m2, as v090's accepted design chose; the gate container never mounts it, so a
        # sibling's artifact can cost a fix round, never a verdict; give each member a copy of the volume when a batch shows it
        # shortcut: a batch can pass story_usd by its own spend (at most members x max_dispatches dispatches); check between dispatches
        # when a batch overruns
        procs, t0 = {}, time.monotonic()
        try:
            for n in members:
                with open(home / f"{n}.err", "w") as err:  # a file, not a pipe: no child blocks on a full pipe while another is waited on
                    argv = self.child_argv(s, f, n, home / str(n), bid)
                    procs[n] = subprocess.Popen(argv, cwd=home / str(n), stdout=sys.stderr, stderr=err)  # noqa: env - the env line.py allow-lists
            for p in procs.values():
                p.wait()
        except BaseException:  # a SIGTERM (exit 143) or ^C: no child runs on with no one to read its exit
            for p in procs.values():
                p.terminate()
            for p in procs.values():
                try:
                    p.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    pass
                finally:
                    p.kill()  # a no-op once it exited
                    p.wait()  # reaped either way: none left behind as a zombie
            raise
        out, wall = {}, round(time.monotonic() - t0)
        for n, p in procs.items():
            run, err = self.run_of(p.pid), (home / f"{n}.err").read_text(errors="replace")
            self.journal.write("organize_task", issue=s.n, n=n, rc=p.returncode, wall_s=wall, run=run and run.stem, batch=bid)
            out[n] = (p.returncode, run, (err.strip().splitlines() or [""])[-1])
            if p.returncode == 0:  # its PR is pushed and its work dir is the child's own
                shutil.rmtree(home / str(n), ignore_errors=True)
        self.journal.write("batch_end", id=bid, members=members, rcs={str(n): p.returncode for n, p in procs.items()}, wall_s=wall)
        return out

    def batch_dirs(self, runs):
        """The batch-<run>-* dirs of these organizer runs under STATE/work (the dash: run 1-12 never reaches run 1-123's)."""
        work = self.journal.root / "work"
        return sorted(p for r in runs for p in work.glob(f"batch-{r}-*"))
