"""Done on merge (section batch, v490 task 2): a task whose PR merged into the integration branch counts as done in the ready rule,
the child's precheck and the organizer's stage; a `--batch` run carries no tick; the organizer ticks merged lines in one commit at
close. Git runs in temp repositories; the platform is a fake. Run: python3 merged_test.py"""
import contextlib
import io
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
import build  # noqa: E402
import core  # noqa: E402
import organize  # noqa: E402
import platform_gh  # noqa: E402
import prepare  # noqa: E402
import story_pr  # noqa: E402
import task_loop  # noqa: E402
from task_loop import Held  # noqa: E402

TASKS = "- [ ] 1 a — [REQ-F-01]\n- [ ] 2 b · after: 1 — [REQ-F-01]\n- [ ] 3 c — [REQ-F-01]\n- [ ] 4 the story PR · after: 1, 2, 3 — [REQ-F-01]\n"
BOT = {"login": "app/specter-bot", "type": "Bot"}


def row(n, state="MERGED", author=BOT, f="f"):
    return {"number": 100 + n, "state": state, "title": f"task {n}", "headRefName": f"orch/{f}/task-{n}", "author": author}


class Plat:
    """prs() answers the merged-task read; is_our_bot is the bot check; push and fetch work on a local bare repository."""
    def __init__(self, rows=(), bare=None, fail=None):
        self.rows, self.bare, self.fail, self.calls, self.repo, self.bot_user_id, self.bot = list(rows), bare, fail, [], "o/r", None, "x"

    def prs(self, fields, *args):
        self.calls.append(args)
        if self.fail and self.fail != "push":
            raise platform_gh.PlatformError(self.fail)
        return self.rows

    def is_our_bot(self, user):
        return (user or {}).get("type") == "Bot" and (user or {}).get("login") == BOT["login"]

    def owned(self):
        return self.bare

    def fetch(self, ref):
        r = git(self.bare, "rev-parse", "--verify", "-q", ref)
        if r.returncode:
            return None
        git(self.bare, "update-ref", f"refs/specter/{ref}", r.stdout.strip())
        return r.stdout.strip()

    def push(self, sandbox, branch):
        if self.fail == "push":
            raise platform_gh.PlatformError("git push of x failed: rejected")
        r = git(sandbox, "push", "-q", str(self.bare), f"refs/heads/{branch}:refs/heads/{branch}")
        if r.returncode:
            raise platform_gh.PlatformError(f"git push of {branch} failed: {r.stderr.strip()}")


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args], capture_output=True, text=True)


class ReadyTest(unittest.TestCase):
    def test_should_count_a_merged_task_as_done_and_list_it_no_more(self):
        self.assertEqual(core.ready_tasks(TASKS, merged=[1]), [2])
        self.assertEqual(core.ready_tasks(TASKS, merged=[1, 2]), [3])  # 3 has no after: its lower tasks are done once merged
        self.assertEqual(core.ready_tasks(TASKS), [1])

    def test_should_read_only_the_bots_merged_task_prs_into_the_integration_branch(self):
        rows = [row(1), row(2, "OPEN"), row(3, author={"login": "app/specter-bot"}), row(5, f="g"), {**row(6), "headRefName": "orch/f/task-6x"}]
        p = Plat(rows)
        self.assertEqual([n for n, _ in platform_gh.merged_tasks(p, "f")], [1])
        self.assertIn(("--base", "orch/f/integration", "--limit", "1000"), p.calls)


class PrecheckTest(unittest.TestCase):
    def setUp(self):
        self.sb = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.sb, True)
        git(self.sb, "init", "-q")
        git(self.sb, "commit", "-q", "--allow-empty", "-m", "base")
        for name, value in (("preconditions", []), ("_show", TASKS)):
            patch = mock.patch.object(prepare, name, return_value=value)
            patch.start()
            self.addCleanup(patch.stop)

    def check(self, plat, n=2):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), mock.patch.object(Plat, "default_branch", create=True, side_effect=platform_gh.PlatformError("past ready")):
            return prepare.precheck(self.sb, "f", n, plat), err.getvalue()

    def test_should_accept_a_task_whose_prerequisite_is_merged_but_unticked(self):
        self.assertEqual(self.check(Plat([row(1)])), (2, "task: past ready\n"))  # it got past the ready check to the platform reads

    def test_should_refuse_it_while_the_prerequisite_is_not_merged(self):
        self.assertIn("task 2 is not ready", self.check(Plat([row(1, "OPEN")]))[1])

    def test_should_leave_the_tasks_own_merged_pr_to_resume(self):
        self.assertEqual(self.check(Plat([row(1)]), n=1), (2, "task: past ready\n"))  # resume, past precheck, exits 0 on it

    def test_should_stop_on_a_failed_merged_read(self):
        self.assertEqual(self.check(Plat(fail="gh pr list failed")), (2, "task: gh pr list failed\n"))


class BatchTickTest(unittest.TestCase):
    def test_should_tick_only_a_platform_run_that_is_not_in_a_batch(self):
        for plat, batch, want in ((object(), None, True), (object(), "b1", False), (None, None, False)):
            with self.subTest(batch=batch, plat=plat):
                self.assertEqual(bool(build.Build.may_tick(SimpleNamespace(plat=plat, batch=batch))), want)


class StageTest(unittest.TestCase):
    def test_should_close_when_every_task_but_the_story_pr_is_ticked_or_merged(self):
        org = organize.Organizer.__new__(organize.Organizer)
        org.plat = Plat([row(1), row(2)])
        text = TASKS.replace("- [ ] 3", "- [x] 3")
        with mock.patch.object(organize.Organizer, "tip", return_value=("r", "sha", text)):
            self.assertEqual(org.tip_stage(SimpleNamespace(m={}), "f")[0], "close")
            org.plat.rows = [row(1)]
            self.assertNotEqual(org.tip_stage(SimpleNamespace(m={}), "f")[0], "close")

    def test_should_tick_the_merged_tasks_before_the_close_reads_the_tip(self):
        seen = []

        class Stop(Exception):
            pass

        def tip(s, f):
            seen.append("tip")
            raise Stop
        o = SimpleNamespace(pr=lambda *a: {"number": 9}, close_tick=lambda s, f: seen.append("tick"), tip=tip)
        with self.assertRaises(Stop):
            story_pr.StoryPR.close(o, SimpleNamespace(n=7, m={"story_pr": 9}), "f")
        self.assertEqual(seen, ["tick", "tip"])


class LoopTest(unittest.TestCase):
    def loop(self, text, rows, max_agents=1):
        loop, runs = task_loop.TaskLoop(), []
        loop.plat = SimpleNamespace(check=lambda: None, find_issue=lambda *a: None, find_comment=lambda *a: None, post_comment=lambda *a: None,
                                    prs=Plat(rows).prs, is_our_bot=Plat().is_our_bot)
        loop.cfg, loop.journal = {"max_agents": max_agents}, SimpleNamespace(path=Path("org-1.jsonl"))
        loop.budget, loop.tip, loop.task_prs, loop.move = (lambda s, f: None), (lambda s, f: ("r", "sha", text)), (lambda f: {}), (lambda *a: None)
        loop.hold_line = lambda f, n, p, run=None: f"- task {n}"
        loop.child = lambda s, f, n, batch=None: runs.append((n, batch)) or (1, None, "escalated")
        with contextlib.redirect_stdout(io.StringIO()):
            loop.run_tasks(SimpleNamespace(n=7), "f")
        return runs

    def test_should_run_the_task_after_a_merged_one_not_the_merged_one(self):
        self.assertEqual(self.loop(TASKS, [row(1)])[0], (2, None))

    def test_should_give_every_child_a_batch_id_above_one_agent(self):
        n, bid = self.loop(TASKS, [], max_agents=2)[0]
        self.assertEqual(n, 1)
        self.assertTrue(bid and bid.startswith("org-1"), bid)

    def test_should_pass_the_batch_id_to_the_child_only_when_given(self):
        class Spawned(Exception):
            pass
        loop, seen = task_loop.TaskLoop(), []
        loop.cfg, loop.sandbox = {"path": "c.json"}, Path("sb")

        def popen(argv, **kw):
            seen.append(argv)
            raise Spawned
        with mock.patch.object(task_loop.subprocess, "Popen", side_effect=popen):
            for batch in ("org-1-2", None):
                with self.assertRaises(Spawned):
                    loop.child(SimpleNamespace(n=7), "f", 2, batch=batch)
        self.assertEqual(seen[0][-2:], ["--batch", "org-1-2"])
        self.assertNotIn("--batch", seen[1])


class CloseTickTest(unittest.TestCase):
    """The organizer's close tick: one commit on the integration tip, pushed with no force, its diff checked first."""
    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        self.bare, self.sb = d / "remote.git", d / "sandbox"
        subprocess.run(["git", "init", "-q", "--bare", str(self.bare)], check=True)
        subprocess.run(["git", "init", "-q", str(self.sb)], check=True)
        (self.sb / ".specs/features/f").mkdir(parents=True)
        (self.sb / ".specs/features/f/tasks.md").write_text(TASKS.replace("- [ ] 3", "- [x] 3"))
        (self.sb / "README.md").write_text("x\n")
        git(self.sb, "add", "-A")
        git(self.sb, "commit", "-q", "-m", "tip")
        git(self.sb, "push", "-q", str(self.bare), "HEAD:refs/heads/orch/f/integration")
        self.tip = git(self.sb, "rev-parse", "HEAD").stdout.strip()
        self.events = []
        self.loop = task_loop.TaskLoop()
        self.loop.sandbox = self.sb
        self.loop.journal = SimpleNamespace(path=Path("org-1.jsonl"), write=lambda ev, **kw: self.events.append((ev, kw)))
        self.lock = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.lock, True)
        patch = mock.patch.object(task_loop, "lock", return_value=(_fd(self.lock), None))
        patch.start()
        self.addCleanup(patch.stop)

    def remote(self):
        return git(self.bare, "rev-parse", "refs/heads/orch/f/integration").stdout.strip()

    def test_should_tick_every_merged_unticked_task_in_one_pushed_commit(self):
        self.loop.plat = Plat([row(1), row(2)], self.bare)
        self.loop.close_tick(SimpleNamespace(n=7), "f")
        head = self.remote()
        self.assertEqual(git(self.bare, "rev-parse", f"{head}^").stdout.strip(), self.tip)
        self.assertEqual(git(self.bare, "diff", "--name-only", self.tip, head).stdout.split(), [".specs/features/f/tasks.md"])
        text = git(self.bare, "show", f"{head}:.specs/features/f/tasks.md").stdout
        self.assertEqual(text, TASKS.replace("- [ ] 1", "- [x] 1").replace("- [ ] 2", "- [x] 2").replace("- [ ] 3", "- [x] 3"))
        self.assertIn(("close_ticked", {"tasks": [1, 2], "head": head}), self.events)

    def test_should_push_nothing_when_no_merged_task_is_unticked(self):
        self.loop.plat = Plat([row(3)], self.bare)  # 3 is ticked already
        self.loop.close_tick(SimpleNamespace(n=7), "f")
        self.assertEqual(self.remote(), self.tip)

    def test_should_hold_and_push_nothing_when_the_result_differs_beyond_the_ticks(self):
        self.loop.plat = Plat([row(1)], self.bare)
        with mock.patch.object(task_loop.build, "tick", side_effect=lambda t, n: t.replace("- [ ] 1", "- [x] 1").replace(" a ", " A ")):
            with self.assertRaises(Held) as e:
                self.loop.close_tick(SimpleNamespace(n=7), "f")
        self.assertEqual((e.exception.kind, self.remote()), ("unexpected", self.tip))

    def retip(self, data):
        (self.sb / ".specs/features/f/tasks.md").write_bytes(data)
        git(self.sb, "-c", "core.autocrlf=false", "commit", "-q", "-am", "tip 2")  # a host's autocrlf=input would drop the CRs
        git(self.sb, "push", "-q", str(self.bare), "HEAD:refs/heads/orch/f/integration")
        self.tip = git(self.sb, "rev-parse", "HEAD").stdout.strip()

    def test_should_flip_only_the_checkbox_bytes_of_a_crlf_tasks_md_that_is_not_utf8(self):
        data = TASKS.replace("\n", "\r\n").encode().replace(b" c ", b" c \xff ")
        self.retip(data)
        blob = lambda rev: subprocess.run(["git", "-C", str(self.bare), "cat-file", "blob", f"{rev}:.specs/features/f/tasks.md"], capture_output=True).stdout
        self.assertEqual(blob(self.tip), data)
        self.loop.plat = Plat([row(1)], self.bare)
        self.loop.close_tick(SimpleNamespace(n=7), "f")
        self.assertEqual(blob(self.remote()), data.replace(b"- [ ] 1", b"- [x] 1"))

    def test_should_hold_and_push_nothing_when_a_filter_rewrites_the_checked_bytes_on_commit(self):
        data = TASKS.replace("\n", "\r\n").encode()
        self.retip(data)
        (self.sb / ".gitattributes").write_text("* text\n")  # the CRLF tasks.md is committed already: only a new add normalizes it
        git(self.sb, "add", ".gitattributes")
        git(self.sb, "commit", "-q", "-m", "attrs")
        git(self.sb, "push", "-q", str(self.bare), "HEAD:refs/heads/orch/f/integration")
        self.tip = git(self.sb, "rev-parse", "HEAD").stdout.strip()
        tip = subprocess.run(["git", "-C", str(self.bare), "cat-file", "blob", f"{self.tip}:.specs/features/f/tasks.md"], capture_output=True).stdout
        self.assertEqual(tip, data)
        self.loop.plat = Plat([row(1)], self.bare)
        with self.assertRaises(Held) as e:
            self.loop.close_tick(SimpleNamespace(n=7), "f")
        self.assertEqual((e.exception.kind, self.remote()), ("unexpected", self.tip))
        local = git(self.sb, "rev-parse", "--verify", "-q", "refs/heads/orch/f/integration").stdout.strip()
        self.assertIn(local, ("", self.tip))  # the refused commit moved no local branch either

    def test_should_hold_when_a_tick_changes_a_line_end(self):
        self.retip(TASKS.replace("\n", "\r\n").encode())
        self.loop.plat = Plat([row(1)], self.bare)
        with mock.patch.object(task_loop.build, "tick", side_effect=lambda t, n: t.replace("- [ ] 1 a — [REQ-F-01]\r\n", "- [x] 1 a — [REQ-F-01]\n")):
            with self.assertRaises(Held) as e:
                self.loop.close_tick(SimpleNamespace(n=7), "f")
        self.assertEqual((e.exception.kind, self.remote()), ("unexpected", self.tip))

    def test_should_commit_on_the_tip_from_a_sandbox_left_at_an_older_commit(self):
        self.retip(TASKS.encode())
        git(self.sb, "reset", "-q", "--hard", "HEAD~1")
        self.loop.plat = Plat([row(1)], self.bare)
        self.loop.close_tick(SimpleNamespace(n=7), "f")
        self.assertEqual(git(self.bare, "rev-parse", f"{self.remote()}^").stdout.strip(), self.tip)

    def test_should_commit_as_the_bot(self):
        self.loop.plat = Plat([row(1)], self.bare)
        self.loop.plat.bot_user_id, self.loop.plat.bot = 42, "specter-bot"
        self.loop.close_tick(SimpleNamespace(n=7), "f")
        self.assertEqual(git(self.bare, "log", "-1", "--format=%ae", self.remote()).stdout.strip(), "42+specter-bot[bot]@users.noreply.github.com")

    def test_should_hold_and_push_nothing_when_a_tick_adds_a_line_or_flips_another(self):
        self.loop.plat = Plat([row(1)], self.bare)
        for bad in (lambda t, n: t.replace("- [ ] 1", "- [x] 1") + "- [ ] 5 e\n", lambda t, n: t.replace("- [ ] ", "- [x] ")):
            with mock.patch.object(task_loop.build, "tick", side_effect=bad), self.assertRaises(Held) as e:
                self.loop.close_tick(SimpleNamespace(n=7), "f")
            self.assertEqual((e.exception.kind, self.remote()), ("unexpected", self.tip))

    def test_should_hold_and_push_nothing_while_the_sandbox_is_locked(self):
        self.loop.plat = Plat([row(1)], self.bare)
        with mock.patch.object(task_loop, "lock", return_value=(None, "the sandbox is held by run r")), self.assertRaises(Held) as e:
            self.loop.close_tick(SimpleNamespace(n=7), "f")
        self.assertEqual((e.exception.kind, self.remote()), ("infra", self.tip))

    def test_should_hold_with_both_ways_out_when_the_push_is_refused(self):
        self.loop.plat = Plat([row(1)], self.bare, fail="push")
        with self.assertRaises(Held) as e:
            self.loop.close_tick(SimpleNamespace(n=7), "f")
        self.assertEqual(e.exception.kind, "infra")
        self.assertIn("let the factory bot update orch/f/integration", e.exception.action)
        self.assertIn("tick these lines by a commit or PR into it", e.exception.action)


def _fd(d):
    import os
    return os.open(str(d / "l"), os.O_CREAT | os.O_RDWR)


if __name__ == "__main__":
    unittest.main()
