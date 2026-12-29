#!/usr/bin/env python3
"""v490 task 3 ([REQ-V490-03]): the merge order gated before the bar. Real git in temp repositories; the gate container is
mocked (tip_run), and tip_run's own gate lock is tested with gatebox mocked."""
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import gaterun  # noqa: E402
import operations  # noqa: E402
import organize  # noqa: E402
from halt import Halt  # noqa: E402
from platform_gh import Stop  # noqa: E402
from task_loop import Held  # noqa: E402

TASKS = "- [x] 1 a — [REQ-F-01]\n- [ ] 2 b — [REQ-F-01]\n- [ ] 3 c — [REQ-F-01]\n- [ ] 4 the story PR · after: 2, 3 — [REQ-F-01]\n"
BOT = {"login": "app/specter-bot", "type": "Bot"}


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args], capture_output=True, text=True)


class Plat:
    """The owned clone is the bare remote itself: fetch(ref) copies a ref under refs/specter/, as Platform.fetch does."""
    def __init__(self, bare, prs):
        self.bare, self.rows, self.labels, self.posted, self.repo, self.issue, self.bot_user_id, self.bot = bare, prs, [], [], "o/r", 7, None, "x"
        self.order = []

    def owned(self):
        return self.bare

    def fetch(self, ref):
        r = git(self.bare, "rev-parse", "--verify", "-q", ref)
        if r.returncode:
            return None
        git(self.bare, "update-ref", f"refs/specter/{ref}", r.stdout.strip())
        return r.stdout.strip()

    def prs(self, fields, *args):
        return self.rows

    def is_our_bot(self, user):
        return user == BOT

    def add_label(self, n, label):
        self.labels.append((n, label))
        self.order.append("label")

    def find_comment(self, n, obj, key):
        return next(({"body": t} for m, o, k, t in self.posted if (m, o, k) == (n, obj, key)), None)

    def post_comment(self, n, obj, key, text, found=None):
        self.posted.append((n, obj, key, text))
        self.order.append("comment")

    def check(self):
        pass


def pr(n, number):
    return {"number": number, "state": "OPEN", "isDraft": False, "labels": [], "headRefName": f"orch/f/task-{n}", "author": BOT, "url": f"u/{number}"}


class OrderGateTest(unittest.TestCase):
    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        self.d, self.bare, self.w = d, d / "remote.git", d / "work"
        subprocess.run(["git", "init", "-q", "--bare", str(self.bare)], check=True)
        git(self.bare, "symbolic-ref", "HEAD", "refs/heads/main")
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.w)], check=True)  # the host's init.defaultBranch must not decide it
        (self.w / ".specs/features/f").mkdir(parents=True)
        (self.w / ".specs/features/f/tasks.md").write_text(TASKS)
        (self.w / "shared.txt").write_text("one\n")
        self.commit("base")
        self.push("main", "orch/f/integration")
        git(self.w, "checkout", "-q", "-b", "t2")
        self.commit("task 2", {"b.txt": "b\n"})
        self.push("orch/f/task-2")
        self.head2 = self.sha()
        git(self.w, "checkout", "-q", "-B", "integration", "main")
        self.events, self.printed = [], io.StringIO()
        self.o = organize.Organizer.__new__(organize.Organizer)
        self.o.plat = Plat(self.bare, [pr(2, 102)])
        self.o.cfg, self.o.dry, self.o.sandbox = {"max_agents": 1}, False, d / "sandbox"
        self.o.journal = SimpleNamespace(path=d / "org-1.jsonl", root=d / "state", write=lambda ev, **kw: self.events.append((ev, kw)))

    def commit(self, msg, files=None):
        for name, text in (files or {}).items():
            (self.w / name).write_text(text)
        git(self.w, "add", "-A")
        git(self.w, "commit", "-q", "-m", msg)

    def push(self, *branches):
        for b in branches:
            git(self.w, "push", "-q", "-f", str(self.bare), f"HEAD:refs/heads/{b}")

    def sha(self, rev="HEAD"):
        return git(self.w, "rev-parse", rev).stdout.strip()

    def move_tip(self, files):
        self.commit("task 3", files)
        self.push("orch/f/integration")
        return self.sha()

    def bar(self, rc=0, text="### Gates\n- verdict: ready\n"):
        runs = []

        def tip_run(s, tip, base):
            runs.append((tip, base))
            return rc, text
        with mock.patch.object(organize.Organizer, "tip_run", side_effect=tip_run, autospec=False), contextlib.redirect_stdout(self.printed):
            out = self.o.bar_merge(SimpleNamespace(n=7), "f")
        return out, runs

    def test_should_gate_nothing_when_the_pr_is_built_on_the_tip(self):
        out, runs = self.bar()
        self.assertEqual((out, runs), (4, []))
        self.assertEqual(self.printed.getvalue(), "bar-merge: #102 feature=f\n")

    def test_should_gate_the_merge_onto_a_moved_tip_and_print_the_line_when_green(self):
        tip = self.move_tip({"c.txt": "c\n"})
        out, runs = self.bar()
        self.assertEqual((out, len(runs)), (4, 1))
        merge = runs[0][0]
        self.assertEqual(git(self.bare, "rev-parse", f"{merge}^1", f"{merge}^2").stdout.split(), [tip, self.head2])
        self.assertEqual(git(self.bare, "ls-tree", "--name-only", merge).stdout.split(), [".specs", "b.txt", "c.txt", "shared.txt"])
        self.assertEqual(git(self.bare, "rev-parse", "refs/specter/order/2").stdout.strip(), merge)  # kept during the run, never pushed
        self.assertEqual(git(self.bare, "branch", "--contains", merge).stdout.strip(), "")
        self.assertEqual(self.printed.getvalue(), "bar-merge: #102 feature=f\n")
        self.assertEqual(self.o.plat.labels, [])

    def test_should_label_comment_and_print_nothing_on_a_conflict(self):
        git(self.w, "checkout", "-q", "t2")
        self.commit("task 2 edits shared", {"shared.txt": "two\n"})
        self.push("orch/f/task-2")
        git(self.w, "checkout", "-q", "integration")
        self.move_tip({"shared.txt": "three\n"})
        out, runs = self.bar()
        self.assertEqual((out, runs, self.printed.getvalue()), (None, [], ""))
        self.assertEqual(self.o.plat.labels, [(102, "specter:escalated")])
        (n, obj, key, text), = self.o.plat.posted
        self.assertEqual((n, obj, key), (102, "escalation", "task=f/2 run=org-1"))
        self.assertIn("conflicts", text)
        self.assertIn("- rung: build manager (until the seat exists: the session acting in it)", text)  # [REQ-V520-02]
        self.assertNotIn("rung: board", text)
        self.assertIn("close this PR, delete its branch and remove the label; the next run reruns the task on the new tip", text)
        self.assertIn("CONFLICT (content): Merge conflict in shared.txt", text)
        self.assertEqual(self.o.plat.order, ["comment", "label"])  # a failed post leaves the PR unlabelled, so the next pass posts again
        self.o.plat._list, self.o.plat._find = (lambda path: [{"body": text, "html_url": "https://x/102#c"}]), (lambda items, *a: items[0])
        self.assertEqual(self.o.hold_line("f", 2, {"number": 102}), "- task 2: https://x/102#c (rung build manager)")  # the holds comment

    def test_should_cap_the_conflict_lines_of_the_comment(self):
        git(self.w, "checkout", "-q", "t2")
        self.commit("task 2 edits many", {f"f{i:02}.txt": "two\n" for i in range(20)})
        self.push("orch/f/task-2")
        git(self.w, "checkout", "-q", "integration")
        self.move_tip({f"f{i:02}.txt": "three\n" for i in range(20)})
        self.bar()
        self.assertEqual(self.o.plat.posted[0][3].count("CONFLICT ("), 15)

    def test_should_cut_a_conflict_line_over_a_long_file_name(self):
        name = "d" * 230 + ".txt"  # a path an agent chose: its CONFLICT line runs past 200 characters
        git(self.w, "checkout", "-q", "t2")
        self.commit("task 2 edits a long name", {name: "two\n"})
        self.push("orch/f/task-2")
        git(self.w, "checkout", "-q", "integration")
        self.move_tip({name: "three\n"})
        self.bar()
        lines = [l for l in self.o.plat.posted[0][3].splitlines() if l.startswith("CONFLICT")]
        self.assertEqual([len(l) for l in lines], [200])

    def test_should_hold_infra_and_print_nothing_when_the_head_branch_is_gone(self):
        self.o.plat.rows = [pr(6, 106)]  # no orch/f/task-6 on the remote
        with self.assertRaises(Held) as e:
            self.bar()
        self.assertEqual((e.exception.kind, self.printed.getvalue()), ("infra", ""))

    def test_should_label_comment_and_print_nothing_on_a_red_merge(self):
        self.move_tip({"c.txt": "c\n"})
        out, runs = self.bar(1, "FAIL: test_x broke\nGATE FAILED: G6\n### Gates\n- verdict: not ready\n")
        self.assertEqual((out, len(runs), self.printed.getvalue()), (None, 1, ""))
        self.assertEqual(self.o.plat.labels, [(102, "specter:escalated")])
        self.assertIn("FAIL: test_x broke", self.o.plat.posted[0][3])
        self.assertIn("\n- rung: build manager (until the seat exists: the session acting in it)\n", self.o.plat.posted[0][3])

    def test_should_try_the_next_waiting_pr_after_a_held_one(self):
        git(self.w, "checkout", "-q", "t2")
        self.commit("task 2 edits shared", {"shared.txt": "two\n"})
        self.push("orch/f/task-2")
        git(self.w, "checkout", "-q", "integration")
        self.move_tip({"shared.txt": "three\n"})
        self.commit("task 3 PR", {"d.txt": "d\n"})
        self.push("orch/f/task-3")
        self.o.plat.rows = [pr(3, 103), pr(2, 102), {**pr(1, 101), "isDraft": True}, {**pr(0, 100), "labels": [{"name": "specter:escalated"}]}]
        out, runs = self.bar()
        self.assertEqual((out, runs, self.printed.getvalue()), (4, [], "bar-merge: #103 feature=f\n"))
        self.assertEqual(self.o.plat.labels, [(102, "specter:escalated")])

    def test_should_gate_a_released_pr_over_a_moved_tip_at_one_agent_from_the_organizers_bar_stage(self):
        self.move_tip({"c.txt": "c\n"})
        s = SimpleNamespace(n=7, m={"feature": "f"}, found=None, ev=[], at="")  # ev, at: the pick events spend.more reads
        self.o.plat.missing_labels = lambda labels: []
        for name, value in (("preflight", None), ("choose", s), ("stage", ("bar-merge", "bar-merge: #102 feature=f")), ("save", None),
                            ("story_pr", None)):
            patch = mock.patch.object(organize.Organizer, name, return_value=value)
            patch.start()
            self.addCleanup(patch.stop)
        with mock.patch.object(organize.Organizer, "run_tasks", return_value=1) as loop:
            out, runs = self.bar_via_run()
            self.assertEqual((out, len(runs), loop.call_count), (4, 1, 0))
            self.o.plat.rows = []  # nothing waits any more: the line goes on with the task loop
            self.assertEqual(self.bar_via_run()[0], 1)
            self.assertEqual(loop.call_count, 1)

    def bar_via_run(self):
        runs = []
        with mock.patch.object(organize.Organizer, "tip_run", side_effect=lambda s, tip, base: runs.append(tip) or (0, "")), \
                contextlib.redirect_stdout(self.printed):
            return self.o.run(), runs

    def test_should_send_a_task_that_exited_0_to_the_order_gate(self):
        self.o.budget, self.o.move = (lambda s, f: None), (lambda *a: None)
        self.o.merged = lambda f: []
        self.o.child = lambda s, f, n, batch=None: (0, None, "")
        with mock.patch.object(organize.Organizer, "bar_merge", return_value=4) as gate, contextlib.redirect_stdout(self.printed):
            self.o.plat.rows = []
            with mock.patch.object(organize.Organizer, "waiting", return_value=pr(2, 102)):
                self.assertEqual(self.o.run_tasks(SimpleNamespace(n=7), "f"), 4)
        gate.assert_called_once()
        self.assertNotIn("bar-merge", self.printed.getvalue())  # the gate prints the line, not the loop

    def test_should_go_on_with_the_loop_when_the_order_gate_held_the_childs_pr(self):
        self.o.budget, self.o.move, self.o.merged = (lambda s, f: None), (lambda *a: None), (lambda f: [])
        self.o.hold_line = lambda f, n, p, run=None: f"- task {n}"
        kids = []
        self.o.child = lambda s, f, n, batch=None: kids.append(n) or (0, None, "")
        held = {**pr(2, 102), "labels": [{"name": "specter:escalated"}]}
        with mock.patch.object(organize.Organizer, "bar_merge", return_value=None), \
                mock.patch.object(organize.Organizer, "waiting", return_value=pr(2, 102)), \
                mock.patch.object(organize.Organizer, "task_prs", side_effect=[{}, {2: held}]), contextlib.redirect_stdout(self.printed):
            self.assertEqual(self.o.run_tasks(SimpleNamespace(n=7), "f"), 1)  # the next pass holds it: no exit 4
        self.assertEqual(kids, [2])


class TipRunLockTest(unittest.TestCase):
    """tip_run's gate container runs under the gate lock; a STOP during the wait is a stop, a lock fault holds the story."""
    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        self.base = d / "work" / "org-1" / "base"
        (self.base / ".specs/steering").mkdir(parents=True)
        (self.base / ".specs/steering/spec-rules.md").write_text("| # | Gate | Command |\n|---|---|---|\n| G1 | a | `true` |\n")
        self.events, self.seen = [], []
        self.o = organize.Organizer.__new__(organize.Organizer)
        self.o.cfg = {"gate_image": "g", "box_image": "b", "box_memory": "1g", "gate_cpus": 1, "timeout_s": 5}
        self.o.plat = SimpleNamespace(owned=lambda: d)
        self.o.journal = SimpleNamespace(path=d / "org-1.jsonl", root=d, write=lambda ev, **kw: self.events.append((ev, kw)))
        for name, value in (("gates", (["true"], None)), ("export", None), ("argv", []), ("disk_use", 0), ("sidecar", contextlib.nullcontext())):
            patch = mock.patch.object(operations.gatebox, name, return_value=value)
            patch.start()
            self.addCleanup(patch.stop)
        for mod, name in ((operations.toolchain, "prep"), (operations.toolchain, "prep_node"), (operations.depcache, "check")):
            patch = mock.patch.object(mod, name, return_value=None)
            patch.start()
            self.addCleanup(patch.stop)
        self.lockfile = d / "gates.lock"

    def run_gate(self, *a, **k):
        self.seen.append(("run", self.held()))
        (self.base.parent / "gates-abcdef012345.out").write_text("FAIL: x\n### Gates\n- verdict: not ready\n")
        return 1

    def held(self):
        try:
            os.fstat(self.fd)
            return True
        except (OSError, AttributeError):
            return False

    def take(self, journal):
        self.seen.append(("lock", journal))
        self.fd = os.open(self.lockfile, os.O_CREAT | os.O_RDWR)
        return self.fd

    def test_should_run_the_gate_container_under_the_gate_lock_and_release_it(self):
        with mock.patch.object(operations, "gate_lock", side_effect=self.take), mock.patch.object(operations.gatebox, "run", side_effect=self.run_gate):
            rc, _ = self.o.tip_run(SimpleNamespace(n=7), "abcdef0123456789", self.base)
        self.assertEqual((rc, self.seen), (1, [("lock", self.o.journal), ("run", True)]))
        self.assertFalse(self.held())

    def test_should_stop_on_a_stop_during_the_gate_locks_wait(self):
        with mock.patch.object(gaterun, "lock", side_effect=lambda *a, **k: (os.open(self.lockfile, os.O_CREAT | os.O_RDWR), None)), \
                mock.patch.object(gaterun, "stop_requested", side_effect=[False, True]), \
                mock.patch.object(operations.gatebox, "run", side_effect=self.run_gate):
            with self.assertRaises(Stop):
                self.o.tip_run(SimpleNamespace(n=7), "abcdef0123456789", self.base)
        self.assertEqual([e for e, _ in self.events], ["gate_wait"])  # the organizer's journal took the wait
        self.assertEqual(self.seen, [])  # no gate container ran

    def test_should_hold_the_story_on_a_gate_lock_fault(self):
        with mock.patch.object(operations, "gate_lock", side_effect=Halt(1, "the gate lock: cannot open", kind="infra")), \
                mock.patch.object(operations.gatebox, "run", side_effect=self.run_gate), self.assertRaises(Held) as e:
            self.o.tip_run(SimpleNamespace(n=7), "abcdef0123456789", self.base)
        self.assertEqual((e.exception.kind, self.seen), ("infra", []))


if __name__ == "__main__":
    unittest.main()
