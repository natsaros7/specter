"""platform_gh.Platform: the token re-mint after REMINT_S on a patched clock, and the bot's own-item lookup (o13). Pure: no gh, no
git, no token command runs. Run: python3 platform_test.py"""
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
            self.assertNotIn("GH_TOKEN", platform_gh.os.environ)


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


if __name__ == "__main__":
    unittest.main()
