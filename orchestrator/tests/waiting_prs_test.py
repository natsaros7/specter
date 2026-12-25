"""v400 Waiting PRs (#845): `board --refresh-prs` writes the PRs that wait for a human (REQ-V400-01), the pane dates them and
greys a stale list (REQ-V400-02), and a delivered run at a human tier shows its PR from its own journal (REQ-V400-03).
Run: python3 waiting_prs_test.py"""
import json
import time
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import control_room_test as crt  # noqa: E402
from control_room_test import journal, stamp  # noqa: E402
import board  # noqa: E402
import board_prs  # noqa: E402
import board_view  # noqa: E402

TIER = "### Risk tier\n- tier: {t} (reviewer: standard, human: {h})\n"


def pr(n, head, base="main", body="", draft=False, title=None):
    return {"number": n, "title": title or f"pr {n}", "url": f"https://github.com/o/r/pull/{n}", "author": {"login": "factory[bot]"},
            "headRefName": head, "baseRefName": base, "isDraft": draft, "body": body}


LIST = [pr(1, "orch/f/task-1", "orch/f/integration", TIER.format(t="standard", h="spot")),
        pr(2, "orch/f/task-2", "orch/f/integration", TIER.format(t="low", h="none")),
        pr(3, "orch/f/task-3", "orch/f/integration", TIER.format(t="low", h="none") + "- human: none → spot (size)\n"),
        pr(4, "orch/f/integration", "main"), pr(5, "fix-ci", "orch/f/integration"),
        pr(6, "orch/f/task-6", "orch/f/integration", TIER.format(t="high", h="required"), draft=True), pr(7, "docs/typo")]


class Tmp(crt.Tmp):
    def setUp(self):
        super().setUp()
        self.cfg = self.state / "config.json"
        self.cfg.write_text(json.dumps({"platform": {"repo": "o/r"}}))

    def refresh(self, out=LIST, rc=0):
        done = subprocess.CompletedProcess([], rc, json.dumps(out), "boom")
        with mock.patch.object(board_prs.subprocess, "run", return_value=done) as run:
            got = board_prs.refresh(self.state, board.write_file, self.cfg)
        return got, run

    def saved(self):
        return json.loads((self.state / "prs.json").read_text())


class Refresh(Tmp):  # REQ-V400-01
    def test_should_keep_only_the_prs_that_wait_for_a_human_and_say_why(self):
        rc, run = self.refresh()
        self.assertEqual(rc, 0)
        self.assertEqual(run.call_count, 1)
        cmd = run.call_args[0][0]
        self.assertEqual(cmd[:5], ["gh", "pr", "list", "--repo", "o/r"])
        got = [(p["number"], p["why"]) for p in self.saved()["repos"]["o/r"]["prs"]]
        self.assertEqual(got, [(1, "human spot"), (3, "human spot"), (4, "story PR"), (5, "into orch/f/integration")])
        self.assertNotIn("body", json.dumps(self.saved()))

    def test_should_keep_the_other_repositories_entries(self):
        (self.state / "prs.json").write_text(json.dumps({"repos": {"o/other": {"fetched": 1.7e9, "prs": []}}}))
        self.refresh()
        self.assertEqual(sorted(self.saved()["repos"]), ["o/other", "o/r"])

    def test_should_drop_the_old_bare_list_on_the_first_refresh(self):  # rv845 BLOCKER
        (self.state / "prs.json").write_text(json.dumps([{"number": 3, "title": "gone", "url": "https://github.com/x/gone/pull/3"}]))
        self.refresh([])
        self.assertEqual(sorted(self.saved()["repos"]), ["o/r"])
        self.assertIn("PRs as of", board_view.render(board.model(self.state, self.now)))

    def test_should_date_the_list_from_before_the_gh_call(self):  # a PR opened while gh ran is not taken as dropped
        clock = [1.8e9]
        done = subprocess.CompletedProcess([], 0, "[]", "")
        def run(*a, **k):
            clock[0] += 5
            return done
        with mock.patch.object(board_prs.subprocess, "run", side_effect=run), mock.patch.object(board_prs.time, "time", lambda: clock[0]):
            board_prs.refresh(self.state, board.write_file, self.cfg)
        self.assertEqual(self.saved()["repos"]["o/r"]["fetched"], 1.8e9)

    def test_should_leave_the_file_when_gh_fails(self):
        (self.state / "prs.json").write_text("kept")
        rc, _ = self.refresh(rc=1)
        self.assertEqual((rc, (self.state / "prs.json").read_text()), (1, "kept"))

    def test_should_refuse_without_a_repository(self):
        self.cfg.write_text(json.dumps({"platform": {"repo": "--evil"}}))
        rc, run = self.refresh()
        self.assertEqual((rc, run.call_count), (2, 0))


def tier_run(state, rid, t, human, url="https://github.com/o/r/pull/9", draft=False):
    journal(state, rid, [("task_start", t, {"feature": "f", "n": 9, "repo": "o/r"}),
                         ("tier", t + 5, {"rc": 0, "tier": {"tier": "standard", "reviewer": "standard", "human": human}}),
                         ("pushed", t + 9, {"branch": "orch/f/task-9"}),
                         ("pr_opened", t + 10, {"feature": "f", "n": 9, "repo": "o/r", "draft": draft, "url": url})])


class Command(Tmp):  # REQ-V400-01: `specter_run.py board --refresh-prs`
    def test_should_refresh_first_and_stop_on_its_failure(self):
        import specter_run
        with mock.patch.object(board_prs, "refresh", return_value=1) as r, mock.patch.object(board, "write") as w:
            rc = specter_run.main(["--config", str(self.cfg), "board", "--refresh-prs"])
        self.assertEqual((rc, r.call_args[0][2], w.call_count), (1, self.cfg, 0))


class Journal(Tmp):  # REQ-V400-03
    def prs(self):
        return board.model(self.state, self.now)["prs"]

    def test_should_show_a_delivered_runs_pr_at_a_human_tier_before_any_refresh(self):
        tier_run(self.state, f"{stamp(self.now - 600)}-1", self.now - 600, "spot")
        got = self.prs()
        self.assertEqual([(p["number"], p["why"], p["url"]) for p in got], [(9, "human spot", "https://github.com/o/r/pull/9")])

    def test_should_take_the_last_tier_line(self):  # review.py writes one per review round
        ev = [{"event": "tier", "tier": {"human": "spot"}}, {"event": "tier", "tier": {"human": "none"}},
              {"event": "pr_opened", "url": "https://github.com/o/r/pull/9", "ts": "2026-12-25T10:00:00Z"}]
        self.assertIsNone(board_prs.ask(ev))
        self.assertIsNotNone(board_prs.ask(ev[1:2] + ev[0:1] + ev[2:]))

    def test_should_list_a_journaled_pr_only_within_a_week_unless_a_refresh_holds_it(self):  # #852
        day = 86400
        tier_run(self.state, f"{stamp(self.now - 8 * day)}-1", self.now - 8 * day, "spot")
        self.assertEqual(self.prs(), [])  # eight days old, no refresh: an old journal, never a live ask
        tier_run(self.state, f"{stamp(self.now - day)}-2", self.now - day, "spot", url="https://github.com/o/r/pull/10")
        self.assertEqual([p["number"] for p in self.prs()], [10])
        (self.state / "prs.json").write_text(json.dumps({"repos": {"o/r": {"fetched": self.now - 9 * day, "prs": [
            {"number": 9, "title": "t", "url": "https://github.com/o/r/pull/9", "author": "u", "why": "human spot"}]}}}))
        self.assertEqual(sorted(p["number"] for p in self.prs()), [9, 10])  # a refresh holds the old one: listed

    def test_should_not_show_a_pr_at_human_none_or_a_draft(self):
        tier_run(self.state, f"{stamp(self.now - 600)}-1", self.now - 600, "none")
        tier_run(self.state, f"{stamp(self.now - 500)}-2", self.now - 500, "required", draft=True)
        self.assertEqual(self.prs(), [])

    def test_should_drop_it_once_a_newer_refresh_does_not_list_it_and_keep_it_for_an_older_one(self):
        tier_run(self.state, f"{stamp(self.now - 600)}-1", self.now - 600, "spot")
        for fetched, want in ((self.now - 60, []), (self.now - 3600, [9])):
            (self.state / "prs.json").write_text(json.dumps({"repos": {"o/r": {"fetched": fetched, "prs": []}}}))
            self.assertEqual([p["number"] for p in self.prs()], want)

    def test_should_show_the_same_url_once_from_the_refresh(self):
        tier_run(self.state, f"{stamp(self.now - 600)}-1", self.now - 600, "spot")
        self.refresh([pr(9, "orch/f/task-9", "orch/f/integration", TIER.format(t="standard", h="spot"))])
        self.assertEqual([(p["number"], p["source"]) for p in self.prs()], [(9, "refresh")])


class Pane(Tmp):  # REQ-V400-02
    def page(self):
        return board_view.render(board.model(self.state, self.now))

    def test_should_say_how_old_the_list_is_and_how_to_refresh_it(self):
        self.assertIn("board --refresh-prs", self.page())
        self.assertIn("PRs never fetched", self.page())
        self.refresh()
        page = self.page()
        self.assertIn("PRs as of", page)
        self.assertNotIn('class="pr stale"', page)

    def test_should_grey_a_list_older_than_a_day(self):
        self.refresh()
        data = self.saved()
        data["repos"]["o/r"]["fetched"] = self.now - 2 * 86400
        (self.state / "prs.json").write_text(json.dumps(data))
        page = self.page()
        self.assertEqual(page.count('class="pr stale"'), 4)
        self.assertEqual(page.count("as of " + time.strftime("%d %b", time.localtime(self.now - 2 * 86400))), 5)  # each row and the pane

    def test_should_keep_a_hostile_title_and_url_inert(self):
        (self.state / "prs.json").write_text(json.dumps({"repos": {"o/r": {"fetched": self.now, "prs": [
            {"number": 1, "title": 'a"b<x>', "url": "javascript:alert(1)", "author": "u", "why": "<b>"}]}}}))
        page = self.page()
        self.assertIn("a&quot;b&lt;x&gt;", page)
        self.assertNotIn('href="javascript', page.lower())
        self.assertIn("&lt;b&gt;", page)

    def test_should_read_the_old_bare_list_as_one_list_of_unknown_age_greyed(self):
        (self.state / "prs.json").write_text(json.dumps([{"number": 3, "title": "t", "url": "https://github.com/o/r/pull/3",
                                                           "author": {"login": "u"}}]))
        self.assertIn('class="pr stale"', self.page())


if __name__ == "__main__":
    unittest.main()
