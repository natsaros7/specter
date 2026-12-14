"""review.parse_review: the reviewer's verdict table, parsed fail closed (o5). Pure: no task run. Run: python3 review_test.py"""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import review  # noqa: E402
from halt import Halt  # noqa: E402

SEP = "|---|---|---|---|---|---|"
ROW = "| blocker | a.py:3 | it breaks | on x | y | fix z |"


def report(*rows, head=review.HEADER, extra=""):
    return "\n".join(["### Verdict", "", "- complexity: Standard", "", head, SEP, *rows]) + "\n" + extra


def halts(text):
    with unittest.TestCase().assertRaises(Halt) as c:
        review.parse_review(text)
    return c.exception


class ParseReviewTest(unittest.TestCase):
    def test_should_return_rows_and_complexity_when_the_table_is_well_formed(self):
        cx, rows = review.parse_review(report(ROW, "| advisory | b.py:1 | e | t | c | f |"))
        self.assertEqual(cx, "standard")
        self.assertEqual([c[0] for _, c in rows], ["blocker", "advisory"])
        self.assertEqual(rows[0][0], ROW)

    def test_should_return_no_complexity_when_the_report_has_no_complexity_line(self):
        self.assertIsNone(review.parse_review(report().replace("- complexity: Standard", ""))[0])

    def test_should_strip_emphasis_when_the_severity_is_marked_up(self):
        _, rows = review.parse_review(report("| **Blocker** | a:1 | e | t | c | f |", "| _advisory_ | a:1 | e | t | c | f |"))
        self.assertEqual([c[0] for _, c in rows], ["blocker", "advisory"])
        self.assertTrue(rows[0][0].startswith("| blocker |"))

    def test_should_keep_an_escaped_pipe_inside_its_cell_when_a_cell_holds_one(self):
        _, rows = review.parse_review(report("| blocker | a:1 | x \\| y | t | c | f |"))
        self.assertEqual(rows[0][1][2], "x \\| y")

    def test_should_return_no_rows_when_the_table_is_empty(self):
        self.assertEqual(review.parse_review(report())[1], [])

    def test_should_halt_review_shape_when_there_is_no_table(self):
        h = halts("looks fine\n")
        self.assertEqual((h.kind, h.code), ("review-shape", 1))
        self.assertIn("no verdict table", h.reason)

    def test_should_halt_when_the_header_repeats(self):
        self.assertIn("more than once", halts(report(ROW, extra=review.HEADER + "\n" + SEP + "\n")).reason)

    def test_should_halt_when_a_row_is_short(self):
        self.assertIn("5 cells, not 6", halts(report("| blocker | a:1 | e | t | c |")).reason)

    def test_should_halt_when_the_severity_is_unknown(self):
        self.assertIn("severity 'major'", halts(report("| major | a:1 | e | t | c | f |")).reason)

    def test_should_halt_when_a_verdict_row_sits_outside_the_table(self):
        self.assertIn("2 verdict rows in the report, 1 in the table", halts(report(ROW, extra="\n" + ROW + "\n")).reason)

    def test_should_halt_when_prose_names_a_severity_beside_a_pipe(self):
        self.assertIn("malformed review", halts(report(ROW, extra="\nnote: a | blocker\n")).reason)

    def test_should_not_count_the_header_when_it_names_no_severity_word_alone(self):
        # the header holds "Severity", not "blocker" or "advisory": it must not read as a stray verdict row
        self.assertEqual(review.parse_review(report(ROW))[1][0][1][0], "blocker")


if __name__ == "__main__":
    unittest.main()
