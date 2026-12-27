"""platform_gh.Platform: the token re-mint after REMINT_S on a patched clock, and the bot's own-item lookup (o13). Pure: no gh, no
git, no token command runs. Run: python3 platform_test.py"""
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import platform_gh  # noqa: E402

BOT = "specter-bot"
CFG = {"runtime": "container", "platform": {"repo": "o/r", "token_cmd": ["mint"], "bot": BOT + "[bot]", "maintainers": ["alice"]}}


def made(tokens):
    """A Platform whose token_cmd answers from tokens, on a clock the case sets (clock[0], in seconds)."""
    clock, mints = [1000.0], []

    def run(cmd, **kw):
        mints.append(clock[0])
        return subprocess.CompletedProcess(cmd, 0, stdout=tokens[len(mints) - 1] + "\n", stderr="")
    with mock.patch.object(platform_gh.subprocess, "run", run), mock.patch.object(platform_gh.time, "monotonic", lambda: clock[0]):
        plat = platform_gh.Platform(CFG, 1, mock.Mock())
    plat_run = mock.patch.object(platform_gh.subprocess, "run", run)
    plat_clock = mock.patch.object(platform_gh.time, "monotonic", lambda: clock[0])
    return plat, clock, mints, (plat_run, plat_clock)


class TokenTest(unittest.TestCase):
    def tearDown(self):
        self.plat.close()

    def test_should_mint_once_when_called_again_before_the_remint_age(self):
        self.plat, clock, mints, patches = made(["t1", "t2"])
        with patches[0], patches[1]:
            clock[0] += platform_gh.REMINT_S
            self.assertEqual(self.plat.token(), "t1")
        self.assertEqual(len(mints), 1)

    def test_should_mint_again_when_the_token_is_older_than_the_remint_age(self):  # guard platform_gh.py token, o13
        self.plat, clock, mints, patches = made(["t1", "t2"])
        with patches[0], patches[1]:
            clock[0] += platform_gh.REMINT_S + 1
            self.assertEqual(self.plat.token(), "t2")
            self.assertEqual(self.plat.token(), "t2")
        self.assertEqual(len(mints), 2)

    def test_should_not_hold_the_token_in_the_environment_when_a_child_env_is_built(self):
        self.plat, _, _, patches = made(["t1"])
        with patches[0], patches[1]:
            self.assertEqual(self.plat._env()["GH_TOKEN"], "t1")
            self.assertNotIn("GH_TOKEN", os.environ)


class MintEnvTest(unittest.TestCase):
    def test_should_hand_token_cmd_the_key_source_names_and_nothing_else(self):  # #892: a key file or a systemd credential
        seen = {}

        def run(cmd, **kw):
            seen.update(kw["env"])
            return subprocess.CompletedProcess(cmd, 0, stdout="t\n", stderr="")
        extra = {"SPECTER_APP_KEY_FILE": "/k.pem", "CREDENTIALS_DIRECTORY": "/run/credentials/x", "AWS_SECRET_ACCESS_KEY": "s"}
        with mock.patch.dict(os.environ, extra), mock.patch.object(platform_gh.subprocess, "run", run):
            self.assertEqual(platform_gh.mint(["mint"], "/"), "t")
        self.assertEqual((seen["SPECTER_APP_KEY_FILE"], seen["CREDENTIALS_DIRECTORY"]), ("/k.pem", "/run/credentials/x"))
        self.assertNotIn("AWS_SECRET_ACCESS_KEY", seen)


def item(login, kind, marker="<!-- specter:bot obj=story key=5 -->"):
    return {"user": {"login": login, "type": kind}, "body": "text\n" + marker + "\n"}


class FindTest(unittest.TestCase):
    def setUp(self):
        self.plat = platform_gh.Platform.__new__(platform_gh.Platform)
        self.plat.bot = BOT

    def test_should_find_the_bots_own_item_when_the_login_has_the_bot_suffix(self):
        mine = item(BOT + "[bot]", "Bot")
        self.assertIs(self.plat._find([item("alice", "User"), mine], "story", "key=5"), mine)

    def test_should_skip_a_human_named_like_the_bot_when_the_marker_matches(self):
        self.assertIsNone(self.plat._find([item(BOT, "User")], "story", "key=5"))

    def test_should_skip_another_bot_when_the_marker_matches(self):
        self.assertIsNone(self.plat._find([item("other[bot]", "Bot")], "story", "key=5"))

    def test_should_skip_the_bots_item_when_its_marker_names_another_key(self):
        self.assertIsNone(self.plat._find([item(BOT + "[bot]", "Bot")], "story", "key=6"))

    def test_should_match_a_tail_when_the_lookup_spans_runs(self):
        it = item(BOT + "[bot]", "Bot", "<!-- specter:bot obj=escalation task=f/1 run=abc-1 -->")
        self.assertIs(self.plat._find([it], "escalation", "task=f/1", r" run=[\w-]+"), it)
        self.assertIsNone(self.plat._find([it], "escalation", "task=f/1"))


class DefaultBranchTest(unittest.TestCase):
    """v410: the default branch's name from the platform remote's HEAD, read once per Platform."""
    SHA = "a" * 40

    def ask(self, stdout, rc=0):
        """(plat, the ls-remote argvs it ran): a Platform whose git answers ls-remote with stdout and rc."""
        plat, calls = platform_gh.Platform.__new__(platform_gh.Platform), []
        plat.url, plat.dir = "https://github.com/o/r.git", Path("/nonexistent")

        def git(repo, *args, **kw):
            calls.append(args)
            return subprocess.CompletedProcess(args, rc, stdout=stdout, stderr="")
        plat.git, plat.owned = git, lambda: Path("/nonexistent/clone")
        return plat, calls

    def test_should_name_the_branch_when_head_points_at_master_or_main(self):
        for name in ("master", "main"):
            with self.subTest(name):
                plat, calls = self.ask(f"ref: refs/heads/{name}\tHEAD\n{self.SHA}\tHEAD\n")
                self.assertEqual(plat.default_branch(), name)
                self.assertEqual(calls, [("ls-remote", "--symref", plat.url, "HEAD")])

    def test_should_return_none_when_the_remote_names_no_default_branch(self):
        plat, _ = self.ask("")
        self.assertIsNone(plat.default_branch())

    def test_should_read_the_remote_once_when_asked_again(self):
        plat, calls = self.ask(f"ref: refs/heads/master\tHEAD\n{self.SHA}\tHEAD\n")
        self.assertEqual((plat.default_branch(), plat.default_branch()), ("master", "master"))
        self.assertEqual(len(calls), 1)

    def test_should_raise_platform_error_when_ls_remote_fails(self):
        plat, _ = self.ask("", rc=128)
        with self.assertRaises(platform_gh.PlatformError):
            plat.default_branch()


class FaultTest(unittest.TestCase):
    """A platform call that cannot run or times out is a PlatformError, and run_task escalates it as infra (v263)."""
    def test_should_raise_platform_error_when_the_call_times_out_or_cannot_run(self):
        plat = made(["tok"])[0]
        for exc in (subprocess.TimeoutExpired(["gh"], 600), OSError(2, "No such file")):
            with self.subTest(type(exc).__name__), mock.patch.object(platform_gh.subprocess, "run", side_effect=exc):
                with self.assertRaises(platform_gh.PlatformError):
                    plat._go(False, "x", ["gh"], "/", {})

    def test_should_escalate_a_platform_error_as_infra(self):
        import task
        h = task.halt_of(platform_gh.PlatformError("gh timed out"))
        self.assertEqual((h.code, h.kind), (1, "infra"))
        self.assertIn("gh timed out", h.reason)

    def test_should_keep_stop_halt_and_other_errors_as_before(self):
        import task
        from halt import Halt
        self.assertEqual(task.halt_of(platform_gh.Stop("STOP")).code, 3)
        given = Halt(1, "x", kind="review")
        self.assertIs(task.halt_of(given), given)
        self.assertEqual(task.halt_of(KeyError("k")).kind, "unexpected")


if __name__ == "__main__":
    unittest.main()
