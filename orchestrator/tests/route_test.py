"""route.parse_call: the strict parse of a manager seat's answer (o22). Pure: no seat is dispatched. Run: python3 route_test.py"""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import escalation  # noqa: E402
import review  # noqa: E402
import route  # noqa: E402

RECORD = ["Decision: retry the gate", "Question: is it flaky", "Options weighed: retry or stop", "The call: retry", "Why: one red run", "Door: two-way"]
UP = ["Reason: goal change", "Context: the spec moved", "What was considered: two paths", "Recommendation: pick one", "1. keep going", "2. stop"]


def answer(call="release", record=RECORD, up=None, calls=1, extra=""):
    parts = ["## Call", "", call, ""] * calls + ["## Decision record", "", *record, ""]
    if up is not None:
        parts += ["## Escalation to the maintainer", "", *up, ""]
    return "\n".join(parts) + extra


class ParseCallTest(unittest.TestCase):
    def test_should_return_the_call_door_and_quoted_record_when_a_release_is_valid(self):
        got = route.parse_call(answer())
        self.assertEqual((got["call"], got["door"], got["reason"], got["proposals"]), ("release", "two-way", None, 0))
        self.assertIn("Door: two-way", got["record"])

    def test_should_return_board_when_the_seat_names_board(self):
        self.assertEqual(route.parse_call(answer("board"))["call"], "board")

    def test_should_return_the_reason_and_proposals_when_a_maintainer_call_is_valid(self):
        got = route.parse_call(answer("maintainer", up=UP))
        self.assertEqual((got["call"], got["reason"], got["proposals"]), ("maintainer", "goal change", 2))
        self.assertIsNotNone(got["up"])

    def test_should_return_none_when_the_call_is_not_one_word_of_the_list(self):
        for call in ("approve", "release it", ""):
            with self.subTest(call):
                self.assertIsNone(route.parse_call(answer(call)))

    def test_should_return_none_when_there_are_two_call_sections(self):
        self.assertIsNone(route.parse_call(answer(calls=2)))

    def test_should_return_none_when_a_record_field_is_missing_or_empty(self):
        for i in range(len(RECORD)):
            with self.subTest(RECORD[i]):
                self.assertIsNone(route.parse_call(answer(record=RECORD[:i] + RECORD[i + 1:])))
        self.assertIsNone(route.parse_call(answer(record=RECORD[:-1] + ["Door:"])))

    def test_should_return_none_when_the_record_claims_a_decided_by(self):
        self.assertIsNone(route.parse_call(answer(record=RECORD + ["Decided by: build-manager"])))

    def test_should_return_none_when_a_release_has_a_one_way_door(self):  # guard route.py:71, o22
        self.assertIsNone(route.parse_call(answer(record=RECORD[:-1] + ["Door: one-way"])))
        self.assertEqual(route.parse_call(answer("board", record=RECORD[:-1] + ["Door: one-way"]))["door"], "one-way")

    def test_should_return_none_when_a_release_record_is_masked(self):  # guard route.py:71, o22
        self.assertIsNone(route.parse_call(answer(record=RECORD[:-1] + ["Door: two-way", review.MASK])))

    def test_should_return_none_when_a_release_record_is_cut(self):  # guard route.py:73, o22
        long_line = "Why: " + "x" * 450
        self.assertIsNone(route.parse_call(answer(record=[*RECORD[:4], long_line, RECORD[5]])))
        self.assertIsNone(route.parse_call(answer(record=RECORD + [f"Note {i}" for i in range(escalation.PROPOSAL_LINES)])))
        self.assertEqual(route.parse_call(answer("board", record=[*RECORD[:4], long_line, RECORD[5]]))["call"], "board")

    def test_should_return_none_when_a_maintainer_call_is_malformed(self):
        bad = {"no section": None, "reason not listed": ["Reason: bored", *UP[1:]], "no proposals": UP[:4],
               "four proposals": UP[:4] + ["1. a", "2. b", "3. c", "4. d"], "missing field": UP[:1] + UP[2:]}
        for name, up in bad.items():
            with self.subTest(name):
                self.assertIsNone(route.parse_call(answer("maintainer", up=up)))

    def test_should_return_none_when_the_text_is_not_an_answer(self):
        for text in ("", "fine", None):
            with self.subTest(text):
                self.assertIsNone(route.parse_call(text))


if __name__ == "__main__":
    unittest.main()
