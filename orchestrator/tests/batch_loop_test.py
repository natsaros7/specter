#!/usr/bin/env python3
"""v490 task 4 ([REQ-V490-04]): the task loop runs a batch. Fit, the members' clones, children at once, collect, signals, the
toolchain lock and story-end cleanup. Real git and real child processes (a fake `task` child), no Docker."""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import batch_run  # noqa: E402
import organize  # noqa: E402
import toolchain  # noqa: E402
import workspace  # noqa: E402
from platform_gh import Stop  # noqa: E402

GIB = 1 << 30
TASKS = "- [ ] 1 a · after: none — [REQ-F-01]\n- [ ] 2 b · after: none — [REQ-F-01]\n- [ ] 3 the story PR · after: 1, 2 — [REQ-F-01]\n"
DESIGN = "### Task 1\n- **Touches:** `a.txt`\n\n### Task 2\n- **Touches:** `b.txt`\n"
# the fake `task` child: records where it ran, sleeps, writes a journal named by its pid as specter_run.py does, exits as told
CHILD = r"""
import json, os, subprocess, sys, time
root, n, rc, nap = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
dirty = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True).stdout
t0 = time.time(); time.sleep(nap)
open(os.path.join(root, f"rec-{n}.json"), "w").write(json.dumps({"cwd": os.getcwd(), "head": head, "start": t0, "end": time.time(),
                                                                    "argv": sys.argv, "dirty": dirty}))
open(os.path.join(root, "journal", f"20260101T000000-{os.getpid()}.jsonl"), "w").write('{"event": "escalated"}\n')
print(f"task {n}: done rc {rc}", file=sys.stderr)
sys.exit(rc)
"""


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args], capture_output=True, text=True)


class FitTest(unittest.TestCase):
    def test_should_keep_the_members_that_fit_with_one_install_and_one_gate_round(self):
        # 4g boxes: k x (4 GiB + 128 MiB) + 1 GiB + 8 GiB; 18 GiB holds two, 22 GiB three, 13 GiB one
        self.assertEqual(batch_run.fit([1, 2, 3], "4g", 18 * GIB), [1, 2])
        self.assertEqual(batch_run.fit([1, 2, 3], "4g", 22 * GIB), [1, 2, 3])
        self.assertEqual(batch_run.fit([1, 2, 3], "4g", 13 * GIB), [1])
        self.assertEqual(batch_run.fit([1, 2], "512m", 4 * GIB), [1, 2])
        self.assertEqual(batch_run.fit([1, 2], "4g", 17 * GIB), [1])  # two need 17.25 GiB: the one install's 1 GiB counts
        self.assertEqual(batch_run.fit([1, 2], "512m", 3200 * batch_run.MIB), [1])  # two need 3328 MiB: each relay's 128 MiB counts

    def test_should_keep_one_member_when_the_memory_read_failed(self):
        self.assertEqual(batch_run.fit([1, 2, 3], "4g", None), [1])


class Base(unittest.TestCase):
    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        self.d, self.root, self.sb = d, d / "state", d / "sandbox"
        (self.root / "journal").mkdir(parents=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.sb)], check=True)
        (self.sb / ".specs/features/f").mkdir(parents=True)
        (self.sb / ".specs/features/f/tasks.md").write_text(TASKS)
        (self.sb / ".specs/features/f/design.md").write_text(DESIGN)
        git(self.sb, "add", "-A")
        git(self.sb, "commit", "-q", "-m", "tip")
        self.tip = git(self.sb, "rev-parse", "HEAD").stdout.strip()
        git(self.sb, "commit", "-q", "--allow-empty", "-m", "later")  # the sandbox sits past the tip: run_batch moves it
        self.events = []
        self.o = organize.Organizer.__new__(organize.Organizer)
        self.o.sandbox = self.sb
        self.o.cfg = {"max_agents": 2, "box_memory": "4g", "max_dispatches": 6, "path": "c.json"}
        self.o.plat = SimpleNamespace(owned=lambda: self.sb, check=lambda: None)
        self.o.journal = SimpleNamespace(path=self.root / "journal" / "org-1.jsonl", root=self.root,
                                         write=lambda ev, **kw: self.events.append((ev, kw)))
        self.moves = []
        self.o.move = lambda s, ref, sha: self.moves.append((ref, sha)) or git(self.sb, "checkout", "-q", "--detach", sha)
        for p in (mock.patch.object(workspace, "STATE", self.root),):
            p.start()
            self.addCleanup(p.stop)
        self.rcs, self.nap = {1: 0, 2: 0}, 0.6

    def argv(self, s, f, n, sandbox, batch=None):
        return [sys.executable, "-c", CHILD, str(self.root), str(n), str(self.rcs[n]), str(self.nap), str(sandbox), str(batch)]

    def rec(self, n):
        return json.loads((self.root / f"rec-{n}.json").read_text())


class RunBatchTest(Base):
    def run_batch(self, members=(1, 2)):
        with mock.patch.object(organize.Organizer, "child_argv", side_effect=self.argv), open(os.devnull, "w") as null, \
                contextlib.redirect_stderr(null):  # a child's stdout is our stderr: it needs a real file
            return self.o.run_batch(SimpleNamespace(n=7), "f", list(members), "refs/heads/orch/f/integration", self.tip)

    def test_should_run_the_members_at_once_each_on_its_own_clone_at_the_tip(self):
        out = self.run_batch()
        one, two = self.rec(1), self.rec(2)
        self.assertLess(max(one["start"], two["start"]), min(one["end"], two["end"]))  # the two runs overlap
        self.assertNotEqual(one["cwd"], two["cwd"])
        self.assertEqual((one["head"], two["head"], one["dirty"], two["dirty"]), (self.tip, self.tip, "", ""))  # checked out, not deleted
        self.assertEqual(self.moves, [("refs/heads/orch/f/integration", self.tip)])
        for n, r in ((1, one), (2, two)):
            self.assertEqual([str(Path(r["argv"][-2]).resolve()), r["argv"][-1]], [str(Path(r["cwd"]).resolve()), self.events[0][1]["id"]])
            self.assertTrue(Path(r["cwd"]).resolve().is_relative_to((self.root / "work").resolve()))
        self.assertEqual({n: rc for n, (rc, _, _) in out.items()}, {1: 0, 2: 0})
        self.assertEqual(out[1][2], "task 1: done rc 0")

    def test_should_keep_a_failed_members_clone_and_every_err_file_and_remove_the_rest(self):
        self.rcs = {1: 0, 2: 1}
        out = self.run_batch()
        self.assertEqual(out[2][0], 1)
        self.assertFalse(os.path.exists(self.rec(1)["cwd"]))
        self.assertTrue(os.path.isdir(self.rec(2)["cwd"]))
        home = Path(self.rec(2)["cwd"]).parent
        self.assertEqual(sorted(p.name for p in home.glob("*.err")), ["1.err", "2.err"])

    def test_should_journal_the_batch_and_each_child(self):
        self.run_batch()
        names = [e for e, _ in self.events]
        self.assertEqual((names[0], names[-1]), ("batch_start", "batch_end"))
        start, end = self.events[0][1], self.events[-1][1]
        self.assertEqual((start["members"], start["tip"], start["worst"]), ([1, 2], self.tip, 12))
        self.assertEqual(end["rcs"], {"1": 0, "2": 0})
        tasks = [kw for e, kw in self.events if e == "organize_task"]
        self.assertEqual(sorted(kw["n"] for kw in tasks), [1, 2])
        self.assertTrue(all(kw["batch"] == start["id"] and kw["run"] for kw in tasks))

    def test_should_give_a_second_batch_of_one_run_its_own_id_and_home(self):
        self.run_batch()
        self.run_batch()
        ids = [kw["id"] for e, kw in self.events if e == "batch_start"]
        self.assertEqual(ids, ["org-1-b1", "org-1-b2"])  # a reused id would find its home made and raise

    def test_should_terminate_every_child_on_a_signal_and_reraise(self):
        self.nap, seen, hit = 30, [], []
        real, real_wait = subprocess.Popen, subprocess.Popen.wait

        def popen(*a, **k):
            p = real(*a, **k)
            if a[0][0] == sys.executable:  # a child: the clones' git runs pass through Popen too
                seen.append(p)
            return p

        def wait(p, timeout=None):  # the first wait on a child is where the ^C lands
            if p in seen and not hit:
                hit.append(p)
                raise KeyboardInterrupt
            return real_wait(p, timeout=timeout)
        t0 = time.monotonic()
        with mock.patch.object(batch_run.subprocess, "Popen", side_effect=popen), mock.patch.object(real, "wait", wait):
            with self.assertRaises(KeyboardInterrupt):
                self.run_batch()
        self.assertEqual(len(seen), 2)
        self.assertTrue(all(p.poll() is not None for p in seen))  # every child reaped
        self.assertLess(time.monotonic() - t0, 20)


class LoopTest(Base):
    """run_tasks: one pass forms the batch, runs it and acts on every exit together."""
    def loop(self, exits, max_agents=2, mem=str(64 * GIB)):
        self.o.cfg["max_agents"] = max_agents
        self.o.budget, self.o.merged, self.o.task_prs = (lambda s, f: None), (lambda f: []), (lambda f: {})
        self.o.tip = lambda s, f: ("refs/heads/orch/f/integration", self.tip, TASKS)
        self.o.hold_line = lambda f, n, p, run=None: f"- task {n}"
        self.o.plat.find_comment, self.o.plat.post_comment = (lambda *a: None), (lambda *a, **k: None)
        self.o.docker = lambda *a, **k: SimpleNamespace(returncode=0, stdout=mem + "\n")
        calls = SimpleNamespace(batch=[], child=[], bar=0)
        self.o.run_batch = lambda s, f, members, ref, sha: calls.batch.append(members) or {n: exits[n] for n in members}
        self.o.child = lambda s, f, n, batch=None: calls.child.append((n, batch)) or exits[n]
        self.o.waiting = lambda f: {"number": 101}

        def bar(s, f):
            calls.bar += 1
            return 4
        self.o.bar_merge = bar
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                rc = self.o.run_tasks(SimpleNamespace(n=7), "f")
            except Stop as e:
                rc = ("stop", str(e))
        return rc, calls

    def test_should_batch_two_disjoint_ready_tasks_and_send_a_green_one_to_the_bar(self):
        rc, calls = self.loop({1: (0, None, ""), 2: (1, None, "escalated")})
        self.assertEqual((rc, calls.batch, calls.child, calls.bar), (4, [[1, 2]], [], 1))

    def test_should_stop_after_the_batch_when_any_member_stopped(self):
        rc, calls = self.loop({1: (0, None, ""), 2: (3, None, "stopped")})
        self.assertEqual((rc[0], calls.bar), ("stop", 0))

    def test_should_run_one_child_on_the_sandbox_when_the_memory_fits_one(self):
        rc, calls = self.loop({1: (0, None, "")}, mem=str(13 * GIB))
        self.assertEqual((calls.batch, calls.child), ([], [(1, "org-1-1")]))
        self.assertIn(("batch_cut", {"members": [1, 2], "kept": [1], "mem_total": 13 * GIB}), self.events)

    def test_should_run_one_child_when_docker_reports_no_memory_figure(self):
        rc, calls = self.loop({1: (0, None, "")}, mem="unknown")  # the read is not a number: one member, never a crash
        self.assertEqual((rc, calls.batch, calls.child), (4, [], [(1, "org-1-1")]))

    def test_should_run_todays_child_at_one_agent(self):
        rc, calls = self.loop({1: (0, None, "")}, max_agents=1)
        self.assertEqual((rc, calls.batch, calls.child), (4, [], [(1, None)]))
        argv = organize.Organizer.child_argv(self.o, SimpleNamespace(n=7), "f", 1, self.sb)
        self.assertEqual(argv[argv.index("--sandbox") + 1], str(self.sb))
        self.assertNotIn("--batch", argv)
        argv = organize.Organizer.child_argv(self.o, SimpleNamespace(n=7), "f", 2, self.d / "clone", "org-1-b1")
        self.assertEqual((argv[argv.index("--sandbox") + 1], argv[-2:]), (str(self.d / "clone"), ["--batch", "org-1-b1"]))


class ToolchainLockTest(unittest.TestCase):
    def test_should_never_run_two_installs_at_once(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        spans = []

        def run(cmd, **k):
            t0 = time.monotonic()
            time.sleep(0.3)
            spans.append((t0, time.monotonic()))
            return SimpleNamespace(returncode=0, stdout="miss\n", stderr="")
        with mock.patch.object(workspace, "STATE", d), mock.patch.object(toolchain.subprocess, "run", side_effect=run):
            ts = [threading.Thread(target=toolchain._install, args=("java x", f"n{i}", "v:/v", "s", "x", {})) for i in range(2)]
            for t in ts:
                t.start()
            for t in ts:
                t.join()
        (a0, a1), (b0, b1) = sorted(spans)
        self.assertLessEqual(a1, b0)


class CleanupTest(Base):
    def test_should_remove_the_kept_clones_of_the_storys_ended_runs_only(self):
        work = self.root / "work"
        for name in ("batch-20260101T000000-12-b1/2", "batch-20260101T000000-123-b1/2", "batch-20260101T000000-12-b2"):
            (work / name).mkdir(parents=True)  # 1-123 is another run's: the dash keeps it out of 1-12's reach
        self.o.story_runs = lambda s, f: (["20260101T000000-12"], [], set())
        self.o.docker = lambda *a, **k: SimpleNamespace(returncode=0, stdout="", stderr="")
        self.o.plat.heads = lambda prefix: []
        done, kept, failed = self.o.cleanup(SimpleNamespace(n=7), "f")
        self.assertEqual(([p.name for p in work.iterdir()], done["work dir"], failed), (["batch-20260101T000000-123-b1"], 2, []))


if __name__ == "__main__":
    unittest.main()
