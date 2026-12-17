"""review.parse_review: the reviewer's verdict table, parsed fail closed (o5). Pure: no task run. Run: python3 review_test.py"""
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import passlist  # noqa: E402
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


class PassListCitesTest(unittest.TestCase):
    """passlist.bad_cites: the pass list's citation FAILs the build cannot cure, so the inspector is asked once more (#477)."""
    OWN = ".specs/features/f/done-2.md"

    def bad(self, problems, touches):
        out = json.dumps({"problems": [{"file": f.removeprefix(".specs/"), "cite": c, "reason": r} for f, c, r in problems]})
        run = SimpleNamespace(passlist=self.OWN, task_wt=Path("/x"), touched_paths=lambda: touches,
                              kit=lambda *a: SimpleNamespace(stdout=out, stderr="", returncode=1))
        return passlist.PassList.bad_cites(run)

    def test_should_report_a_missing_symbol_when_its_file_is_not_one_the_task_touches(self):  # dogfood#42, v260 live run 9
        self.assertEqual(len(self.bad([(self.OWN, "specter_run.py#task_items", "symbol not found")], ["docs/ui/brief.md"])), 1)

    def test_should_leave_a_missing_symbol_to_the_gates_when_the_task_touches_its_file(self):
        for cite in ("orchestrator/new.py#run", "new.py#run"):  # the path as written, or the bare name of a touched file
            self.assertEqual(self.bad([(self.OWN, cite, "symbol not found")], ["orchestrator/new.py"]), [], cite)

    def test_should_leave_a_fail_to_the_gates_when_touches_name_its_file_as_designs_write_them(self):  # #652 review
        for cite, reason, touch in (("kit/roles/new.md:3", "no such file", "kit/roles/*.md"),
                                    ("orchestrator/tests/sections/new.sh#helper", "symbol not found", "orchestrator/tests/sections/*.sh"),
                                    ("kit/scripts/gates.py#new_fn", "symbol not found", "gates.py"),
                                    ("docs/ui/new.md:2", "no such file", "docs/ui/"),
                                    ("api:src/Foo.java#bar", "symbol not found", "api/src/Foo.java"),
                                    ("./orchestrator/new.py#run", "symbol not found", "orchestrator/new.py")):
            self.assertEqual(self.bad([(self.OWN, cite, reason)], [touch]), [], cite)
        self.assertEqual(len(self.bad([(self.OWN, "specter_run.py#task_items", "symbol not found")], ["docs/ui/*.md", "brief.md"])), 1)

    def test_should_leave_a_missing_file_to_the_gates_when_the_task_declares_no_touches(self):  # o11's newfile plant
        self.assertEqual(self.bad([(self.OWN, "docs/new.md:3", "no such file")], []), [])

    def test_should_ignore_a_fail_in_another_file(self):
        self.assertEqual(self.bad([(".specs/features/f/design.md", "x.py#y", "ambiguous")], []), [])


if __name__ == "__main__":
    unittest.main()
