"""v390 Up next (REQ-V390-01): the organizer's verdict on one pick, a pure function; every platform fact comes in as a
callable it asks only when its order reaches it. Run: python3 pick_order_test.py"""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pick_order  # noqa: E402

AT = "2026-01-02T00:00:00Z"


class Facts:
    """The callables verdict may ask, each counting its calls."""
    def __init__(self, marker=None, merged=False, guarded=False):
        self.asked = []
        self._m, self._merged, self._guarded = marker or {}, merged, guarded

    def marker(self):
        self.asked.append("marker")
        return "comment", dict(self._m)

    def merged(self, m):
        self.asked.append("merged")
        return self._merged

    def guarded(self):
        self.asked.append("guarded")
        return self._guarded

    def verdict(self, held=False, body="", at=AT):
        return pick_order.verdict(at, {"number": 7, "body": body}, held, self.marker, self.merged, self.guarded)


class Verdict(unittest.TestCase):
    def test_should_pass_over_a_held_pick_without_reading_its_marker(self):
        f = Facts()
        self.assertEqual(f.verdict(held=True), ("held", None, {}))
        self.assertEqual(f.asked, [])

    def test_should_pass_over_a_story_stopped_since_its_pick(self):
        f = Facts({"feature": "f", "stopped": "2026-01-03T00:00:00Z"})
        self.assertEqual(f.verdict()[0], "stopped")
        self.assertEqual(f.asked, ["marker"])

    def test_should_restart_a_story_picked_again_after_its_stop_with_the_marker_cleared(self):
        f = Facts({"feature": "f", "story_pr": "3", "stopped": "2026-01-01T00:00:00Z"})
        self.assertEqual(f.verdict(), ("next", "comment", {}))
        self.assertEqual(f.asked, ["marker", "guarded"])  # no feature now: the card is checked again

    def test_should_pass_over_a_story_whose_story_pr_merged(self):
        f = Facts({"feature": "f", "story_pr": "3"}, merged=True)
        self.assertEqual(f.verdict()[0], "done")
        self.assertEqual(f.asked, ["marker", "merged"])

    def test_should_ask_no_merge_without_a_story_pr_and_no_trust_check_with_a_feature(self):
        f = Facts({"feature": "f"})
        self.assertEqual(f.verdict(), ("next", "comment", {"feature": "f"}))
        self.assertEqual(f.asked, ["marker"])

    def test_should_pass_over_a_card_naming_only_guarded_paths(self):
        f = Facts(guarded=True)
        self.assertEqual(f.verdict()[0], "guarded")
        self.assertEqual(f.asked, ["marker", "guarded"])

    def test_should_take_a_spec_line_without_the_trust_check(self):
        f = Facts(guarded=True)
        self.assertEqual(f.verdict(body="Build it.\r\nSpec: f\r\n")[0], "next")
        self.assertEqual(f.asked, ["marker"])


class Row(unittest.TestCase):
    def test_should_cut_a_title_and_keep_the_pick_time_and_verdict(self):
        r = pick_order.row(AT, {"number": 7, "title": "x" * 300}, "held")
        self.assertEqual((r["issue"], len(r["title"]), r["at"], r["why"]), (7, 120, AT, "held"))

    def test_should_read_a_missing_or_odd_title_as_empty(self):
        self.assertEqual(pick_order.row(AT, {"number": 7, "title": None}, "next")["title"], "")


if __name__ == "__main__":
    unittest.main()
