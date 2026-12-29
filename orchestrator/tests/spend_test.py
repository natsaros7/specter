"""spend.py (v500, o3): what agent runs cost, the story, day and month limits, more budget and the allowance wait. Journals are files in a
temp dir; no run, no network. Run: python3 spend_test.py"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import spend  # noqa: E402

NOW = datetime(2026, 3, 10, 12, tzinfo=timezone.utc)
TODAY, YESTERDAY, FEBRUARY = "2026-03-10T01:00:00Z", "2026-03-09T23:59:59Z", "2026-02-28T23:59:59Z"
STORY = ("o/r", "f", 7)
START = {"event": "task_start", "repo": "o/r", "feature": "f"}


def usage(usd, ts=TODAY):
    return {"event": "usage", "total_cost_usd": usd, "ts": ts}


def run(cap, ts=TODAY):
    return {"event": "dispatch", "cap_usd": cap, "ts": ts}


class Root(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        (self.root / "journal").mkdir()

    def journal(self, name, *events, at=NOW):
        p = self.root / "journal" / f"{name}.jsonl"
        p.write_text("".join(json.dumps(e) + "\n" for e in events))
        os.utime(p, (at.timestamp(), at.timestamp()))
        return p


class Cost(unittest.TestCase):
    def test_should_count_the_cap_when_a_run_reported_no_cost(self):  # [REQ-V500-02]
        for events, want in (([run(2), usage(0.5)], 0.5), ([run(2)], 2), ([run(2), usage(None)], 2), ([run(2), run(1), usage(0.25)], 2.25),
                             ([run(2), usage(0)], 0), ([run(None)], 0), ([usage(1), usage(2)], 3),
                             ([run(2), usage(float("nan"))], 2), ([run(2), usage(-1)], 2)):
            self.assertEqual(spend.cost(events), want, events)

    def test_should_read_the_cap_from_either_form_of_the_flag(self):
        for cmd, want in ((["c", "--max-budget-usd", "1.5"], 1.5), (["c", "--max-budget-usd=2"], 2.0), (["c"], None), (["c", "--max-budget-usd"], None),
                          (["c", "--max-budget-usd", "0"], None), (["c", "--max-budget-usd", "x"], None)):
            self.assertEqual(spend.cap(cmd), want, cmd)


class Refuse(Root):
    def test_should_refuse_the_story_at_its_budget_and_not_just_under_it(self):  # [REQ-V500-01]
        self.journal("1", START, run(2), usage(3))
        self.journal("2", {"event": "organize_stage", "repo": "o/r", "issue": 7}, usage(1.99))
        self.assertIsNone(spend.refuse({"story_usd": 5}, self.root, STORY, NOW))
        self.journal("3", START, usage(0.01))
        self.assertEqual(spend.refuse({"story_usd": 5}, self.root, STORY, NOW), "story budget: 5.00 of 5 USD spent")

    def test_should_count_no_other_story_or_repository_for_the_story(self):
        self.journal("1", {**START, "repo": "o/x"}, usage(99))
        self.journal("2", {**START, "feature": "g"}, usage(99))
        self.journal("3", {"event": "organize_stage", "repo": "o/r", "issue": 8}, usage(99))
        self.assertIsNone(spend.refuse({"story_usd": 5}, self.root, STORY, NOW))

    def test_should_add_up_every_repository_for_the_day_and_the_month(self):  # [REQ-V500-03]
        self.journal("1", START, usage(4), usage(9, YESTERDAY), usage(100, FEBRUARY))
        self.journal("2", {**START, "repo": "o/x"}, usage(5.5), run(0.5))
        self.assertEqual(spend.host(self.root, NOW), (10.0, 19.0))
        self.assertEqual(spend.refuse({"day_usd": 10}, self.root, None, NOW), "day limit: 10.00 of 10 USD spent on this host (UTC)")
        self.assertEqual(spend.refuse({"month_usd": 19, "day_usd": 11}, self.root, None, NOW), "month limit: 19.00 of 19 USD spent on this host (UTC)")
        self.assertIsNone(spend.refuse({"day_usd": 11, "month_usd": 20}, self.root, None, NOW))
        self.assertIsNone(spend.refuse({"day_usd": 10}, self.root, None, NOW + timedelta(days=1)))  # a new day goes on by itself

    def test_should_skip_a_journal_older_than_the_month_and_count_one_that_runs_over_its_start(self):
        self.journal("old", START, usage(50, FEBRUARY), at=datetime(2026, 2, 28, tzinfo=timezone.utc))
        self.journal("over", START, usage(50, FEBRUARY), usage(1, "2026-03-01T00:00:00Z"))
        self.assertEqual(spend.host(self.root, NOW), (0, 1))

    def test_should_refuse_when_a_journal_cannot_be_read(self):
        (self.root / "journal" / "1.jsonl").mkdir()  # read_text raises an OSError, as root too
        with mock.patch.object(spend, "datetime", mock.Mock(wraps=datetime, now=lambda tz: NOW)):
            os.utime(self.root / "journal" / "1.jsonl", (NOW.timestamp(),) * 2)
            self.assertIn("the spend cannot be read", spend.refuse({"day_usd": 10}, self.root, None, NOW))
            self.assertIn("the spend cannot be read", spend.refuse({}, self.root, STORY, NOW))


class More(unittest.TestCase):
    def test_should_count_only_a_maintainers_labels_after_the_pick(self):  # [REQ-V500-05]
        ev = lambda who, at, name=spend.MORE, kind="labeled": {"event": kind, "label": {"name": name}, "created_at": at, "actor": who}  # noqa: E731
        since, human = "2026-03-01T00:00:00Z", lambda e: e["actor"] == "nik"
        one = [ev("nik", "2026-03-02T00:00:00Z")]
        self.assertEqual(spend.more(one, since, human), 1)
        self.assertEqual(spend.more(one + [ev("nik", "2026-03-03T00:00:00Z")], since, human), 2)
        for e in (ev("bot", "2026-03-02T00:00:00Z"), ev("mallory", "2026-03-02T00:00:00Z"), ev("nik", "2026-02-02T00:00:00Z"),
                  ev("nik", "2026-03-02T00:00:00Z", "other"), ev("nik", "2026-03-02T00:00:00Z", kind="unlabeled")):
            self.assertEqual(spend.more([e], since, human), 0, e)


class Allowance(Root):
    def test_should_wait_30_60_120_120_minutes_and_30_again_after_a_success(self):  # [REQ-V500-06]
        t = 1_800_000_000
        for minutes in (30, 60, 120, 120):
            self.assertIn("the Claude allowance is used up; next try at ", spend.used_up(self.root, t))
            self.assertIsNotNone(spend.waiting(self.root, t + minutes * 60 - 1))
            self.assertIsNone(spend.waiting(self.root, t + minutes * 60))
            t += minutes * 60
        spend.available(self.root)
        self.assertIsNone(spend.waiting(self.root, t))
        spend.used_up(self.root, t)
        self.assertIsNone(spend.waiting(self.root, t + 1800))

    def test_should_not_wait_when_the_file_is_torn(self):
        for text in ("", "{", '{"until": "x", "times": 1}', "[]", '{"until": 9e99}'):
            (self.root / spend.ALLOWANCE).write_text(text)
            self.assertIsNone(spend.waiting(self.root), text)

    def test_should_know_the_cli_s_own_limit_line_only(self):
        # captured from claude 2.1.332 against a local server that answered 429 with the plan's limit headers
        real = {"type": "result", "subtype": "success", "is_error": True, "api_error_status": 429, "api_error_type": "rate_limit_error",
                "api_error": "usage_limit_reached", "terminal_reason": "api_error", "total_cost_usd": 0,
                "result": "You've hit your 5-hour limit · resets 6:46am (UTC)"}
        self.assertTrue(spend.out_of_allowance(real))
        old = {k: v for k, v in real.items() if k != "api_error"}
        for said in ("You've hit your weekly limit · resets Mon", "You've hit your Opus limit · resets 1am", "Credit balance is too low",
                     "Out of usage credits", "You've hit your org's monthly spend limit"):
            self.assertTrue(spend.out_of_allowance({**old, "result": said}), said)
        for no in (None, "x", {}, {**real, "is_error": False}, {**old, "api_error_status": None}, {**old, "result": "API Error: 429 overloaded"},
                   {**old, "result": "The report quotes: You've hit your weekly limit"}, {"is_error": True, "result": real["result"]}):
            self.assertFalse(spend.out_of_allowance(no), no)


if __name__ == "__main__":
    unittest.main()
