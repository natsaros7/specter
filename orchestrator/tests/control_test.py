"""control.py and the control issue (v500, o13): who can stop and who can lift it, what the pass ends, and the status comment. GitHub is
a stub, the organizer a real process holding the real lock. Run: python3 control_test.py"""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
ORCH = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ORCH))
import control  # noqa: E402
import platform_gh  # noqa: E402
import spend  # noqa: E402

NOW = datetime(2026, 3, 10, 12, tzinfo=timezone.utc)
CFG = {"runtime": "container", "control_issue": 9, "platform": {"repo": "o/r", "token_cmd": ["mint"], "bot": "b[bot]", "maintainers": ["nik", "b[bot]"]}}
NIK, MAL, BOT = {"login": "nik", "type": "User"}, {"login": "mallory", "type": "User"}, {"login": "b[bot]", "type": "Bot"}


def ev(kind, who, name="specter:stop"):
    return {"event": kind, "label": {"name": name}, "actor": who}


def plat(cls=control.Switch, events=(), cfg=CFG):
    with mock.patch.object(platform_gh, "mint", lambda *a: "t"):
        p = cls(cfg, 9, mock.Mock())
    p.events, p.stopped, p.comments, p.writes = lambda n: list(events), lambda: False, [], 0

    def post(number, obj, key, text, found=None):
        p.writes += 1
        p.comments[:] = [{"id": 1, "body": f"{text}\n\n<!-- specter:bot obj={obj} {key} -->\n"}]
    p.find_comment, p.post_comment = lambda *a: p.comments[0] if p.comments else None, post
    return p


class Line(unittest.TestCase):
    def test_should_stop_for_any_labeler_and_lift_only_for_a_maintainer(self):  # [REQ-V500-08]
        for events, want in (((), False), ([ev("labeled", MAL)], True), ([ev("labeled", NIK), ev("unlabeled", MAL)], True),
                             ([ev("labeled", NIK), ev("unlabeled", BOT)], True), ([ev("labeled", NIK), ev("unlabeled", None)], True),
                             ([ev("labeled", MAL), ev("unlabeled", NIK)], False), ([ev("labeled", NIK), ev("unlabeled", NIK), ev("labeled", NIK)], True),
                             ([ev("labeled", NIK, "other")], False),
                             ([ev("labeled", NIK), ev("unlabeled", MAL), ev("labeled", MAL), ev("unlabeled", NIK)], False)):
            p = plat(events=events)
            self.addCleanup(p.close)
            self.assertEqual(p.line_stopped(), want, events)

    def test_should_read_nothing_when_no_control_issue_is_set(self):  # [REQ-V500-10]
        p = plat(cfg={**CFG, "control_issue": None})
        self.addCleanup(p.close)
        p.events = mock.Mock(side_effect=AssertionError)
        self.assertFalse(p.line_stopped())

    def test_should_refuse_a_write_when_the_line_is_stopped_or_cannot_be_read(self):
        p = plat(platform_gh.Platform, [ev("labeled", MAL)])
        self.addCleanup(p.close)
        p.journal.root = "/nonexistent"
        with self.assertRaises(platform_gh.Stop):
            p.check()
        p.events = mock.Mock(side_effect=platform_gh.PlatformError("x"))
        with self.assertRaises(platform_gh.PlatformError):
            p.check()


class Pass(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name) / ".specter-run"
        (self.root / "journal").mkdir(parents=True)
        self.home = d.name

    def go(self, p, now=NOW):
        self.addCleanup(p.close)
        with contextlib.redirect_stdout(io.StringIO()):
            return control.pass_once(p.cfg if hasattr(p, "cfg") else CFG, p, self.root, now)

    def organizer(self):
        """A process that holds an organizer lock and unwinds on SIGTERM, as organize.py does."""
        code = ("import sys, time; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1]); import core, workspace\n"
                "core._term_to_exit(); fd, why = workspace.lock('organize-x', 'x'); print('held', flush=True); time.sleep(60)")
        p = subprocess.Popen([sys.executable, "-c", code, str(ORCH)], stdout=subprocess.PIPE, text=True, env={**os.environ, "HOME": self.home})
        self.addCleanup(p.stdout.close)
        self.addCleanup(p.wait)
        self.addCleanup(p.kill)
        self.assertEqual(p.stdout.readline(), "held\n")
        return p

    def test_should_end_the_running_organizer_when_stopped_and_only_then(self):
        o = self.organizer()
        p = plat()
        self.assertEqual(self.go(p), 0)
        self.assertIn("- state: running\n", p.comments[0]["body"])
        time.sleep(0.2)
        self.assertIsNone(o.poll())
        (self.root / "STOP").touch()  # a STOP file lets the running agent finish, as before
        self.assertEqual(self.go(p), 3)
        time.sleep(0.2)
        self.assertIsNone(o.poll())
        p.events = lambda n: [ev("labeled", MAL)]
        self.assertEqual(self.go(p), 3)
        self.assertEqual(o.wait(10), 143)
        self.assertTrue((self.root / "STOP").exists())

    def test_should_signal_nobody_when_a_dead_organizers_pid_is_left_in_the_lock(self):
        (self.root / "locks").mkdir()
        (self.root / "locks" / "organize-x").write_text(f"{os.getpid()}\n")
        self.assertEqual(control.running(self.root), [])

    def test_should_write_once_in_ten_minutes_and_at_once_on_a_change(self):  # [REQ-V500-09]
        p = plat()
        for minutes, want in ((0, 1), (9, 1), (10, 2), (11, 2)):
            self.go(p, NOW + timedelta(minutes=minutes))
            self.assertEqual(p.writes, want, minutes)
        p.events = lambda n: [ev("labeled", NIK)]
        self.assertEqual((self.go(p, NOW + timedelta(minutes=12)), p.writes), (3, 3))

    def test_should_say_the_spend_and_no_path_or_agent_text(self):
        (self.root / "journal" / "1.jsonl").write_text(
            '{"event": "task_start", "repo": "o/secret", "sandbox": "/home/x"}\n'
            '{"event": "usage", "ts": "2026-03-10T00:00:00Z", "total_cost_usd": 1.25, "says": "AGENT"}\n'
            '{"event": "usage", "ts": "2026-03-02T00:00:00Z", "total_cost_usd": 2}\n')
        os.utime(self.root / "journal" / "1.jsonl", (NOW.timestamp(),) * 2)
        p = plat()
        self.go(p)
        body = p.comments[0]["body"]
        self.assertIn("- last check: 2026-03-10T12:00:00Z\n- spent today: 1.25 USD, this month: 3.25 USD", body)
        for no in ("AGENT", "secret", "/home", str(self.root), self.home):
            self.assertNotIn(no, body)

    def test_should_say_what_it_waits_for(self):
        spend.used_up(self.root)
        p = plat()
        self.assertEqual(self.go(p), 0)
        self.assertIn("- state: waiting (the Claude allowance is used up; next try at ", p.comments[0]["body"])

    def test_should_end_nothing_and_exit_1_when_github_cannot_be_read(self):
        with mock.patch.object(control.config, "load_config", lambda *a, **k: CFG), \
                mock.patch.object(control, "Switch", side_effect=platform_gh.PlatformError("x")), \
                mock.patch.object(control.os, "kill", side_effect=AssertionError), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(control.main([]), 1)


if __name__ == "__main__":
    unittest.main()
