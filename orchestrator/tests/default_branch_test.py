"""v400: the start check (prepare.precheck) and the story PR (StoryPR.story_pr) on the platform's default branch, whatever its
name, and on a remote that names none (o24). A fake platform; the sandbox is a scratch git repo. Run: python3 default_branch_test.py"""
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
import prepare  # noqa: E402
import story_pr  # noqa: E402


class Plat:
    """The platform calls precheck and story_pr make: refs is the remote's {full ref: sha}, default its HEAD's branch or None."""
    def __init__(self, default, refs=None, prs=()):
        self.default, self.refs, self.open, self.repo, self.calls = default, refs or {}, list(prs), "o/r", []

    def default_branch(self):
        return self.default

    def remote_sha(self, ref):
        return self.refs.get(ref)

    def fetch(self, ref):
        return self.refs.get(f"refs/heads/{self.default}" if ref == "HEAD" else ref)

    def missing_labels(self, names):
        return []

    def prs(self, fields, *args):
        self.calls.append(("prs",) + args)
        return self.open

    def owned(self):
        return Path("/nonexistent")

    def _body(self, text, obj, key):
        return Path("/nonexistent/body.md")

    def gh(self, *args, **kw):
        self.calls.append(args)
        return subprocess.CompletedProcess(args, 0, stdout="https://github.com/o/r/pull/5\n", stderr="")


class PrecheckTest(unittest.TestCase):
    def setUp(self):
        self.sb = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.sb, True)
        git = lambda *a: subprocess.run(["git", "-C", str(self.sb), *a], capture_output=True, text=True, check=True).stdout.strip()
        git("init", "-q")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "base")
        self.head = git("rev-parse", "HEAD")
        for name, value in (("preconditions", []), ("ready_tasks", [1]), ("_show", ""), ("unmerged", [])):
            patch = mock.patch.object(prepare, name, return_value=value)
            patch.start()
            self.addCleanup(patch.stop)

    def check(self, plat):
        """(precheck's return, its stderr) for task f/1 with no integration branch on the remote."""
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            return prepare.precheck(self.sb, "f", 1, plat), err.getvalue()

    def test_should_start_the_first_task_when_the_sandbox_is_at_the_default_branch_whatever_its_name(self):
        for name in ("master", "main"):
            with self.subTest(name):
                self.assertEqual(self.check(Plat(name, {f"refs/heads/{name}": self.head})), (None, ""))

    def test_should_refuse_naming_the_default_branch_when_the_sandbox_is_off_its_tip(self):
        for name, refs in (("master", {"refs/heads/master": "f" * 40, "refs/heads/main": self.head}), ("main", {"refs/heads/main": "f" * 40})):
            with self.subTest(name):
                rc, err = self.check(Plat(name, refs))
                self.assertEqual(rc, 2)
                self.assertIn(f"the sandbox's HEAD is not {name} (", err)

    def test_should_read_the_default_branch_and_stop_on_its_failure_when_the_integration_branch_exists(self):
        """A later task: the name is read in the start check (the gate export reuses it), so a failed read stops before any spend."""
        plat = Plat("master", {"refs/heads/orch/f/integration": self.head})
        asked = mock.Mock(side_effect=plat.default_branch)
        plat.default_branch = asked
        self.assertEqual(self.check(plat), (None, ""))
        self.assertEqual(asked.call_count, 1)
        plat.default_branch = mock.Mock(side_effect=prepare.PlatformError("git ls-remote failed: exit 128"))
        rc, err = self.check(plat)
        self.assertEqual(rc, 2)
        self.assertIn("git ls-remote failed: exit 128", err)

    def test_should_refuse_when_the_remote_names_no_default_branch(self):
        rc, err = self.check(Plat(None, {"refs/heads/main": self.head}))
        self.assertEqual(rc, 2)
        self.assertIn("the platform remote has no default branch", err)


class StoryPRTest(unittest.TestCase):
    def seat(self, plat):
        """A StoryPR on plat whose integration branch is one commit ahead of the default branch."""
        sp = story_pr.StoryPR()
        sp.plat, sp.journal, sp.save, sp.ours = plat, mock.Mock(), mock.Mock(), lambda p: True
        sp.draft, sp.screen = lambda s, f, tip: "body", lambda s, text: text
        return sp

    def run_seat(self, plat):
        s = SimpleNamespace(n=100, m={})
        with mock.patch.object(story_pr.core, "_git", return_value=subprocess.CompletedProcess([], 0, stdout="1\n", stderr="")):
            self.seat(plat).story_pr(s, "f")
        return s.m, [c for c in plat.calls if c[:2] == ("pr", "create")]

    def test_should_open_the_story_pr_into_the_default_branch_whatever_its_name(self):
        for name in ("master", "main"):
            with self.subTest(name):
                m, creates = self.run_seat(Plat(name, {f"refs/heads/{name}": "a" * 40, "refs/heads/orch/f/integration": "b" * 40}))
                self.assertEqual(m, {"story_pr": "5"})
                self.assertEqual(len(creates), 1)
                self.assertEqual(creates[0][creates[0].index("--base") + 1], name)

    def test_should_find_an_open_story_pr_only_when_its_base_is_the_default_branch(self):
        prs = [{"number": 7, "state": "OPEN", "baseRefName": "main"}, {"number": 8, "state": "OPEN", "baseRefName": "master"}]
        for name, want in (("master", "8"), ("main", "7")):
            with self.subTest(name):
                m, creates = self.run_seat(Plat(name, {f"refs/heads/{name}": "a" * 40}, prs))
                self.assertEqual((m, creates), ({"story_pr": want}, []))

    def test_should_open_none_and_ask_nothing_when_the_remote_names_no_default_branch(self):
        plat = Plat(None, {"refs/heads/main": "a" * 40, "refs/heads/orch/f/integration": "b" * 40})
        m, _ = self.run_seat(plat)
        self.assertEqual((m, plat.calls), ({}, []))


if __name__ == "__main__":
    unittest.main()
