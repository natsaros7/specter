"""review.parse_review: the reviewer's verdict table, parsed fail closed (o5); one reformat per format slip (REQ-V280-06),
through the real dispatch_once around a stubbed agent run. No task run, no git. Run: python3 review_test.py"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build  # noqa: E402
import dispatch  # noqa: E402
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

    def test_should_read_a_pipe_inside_a_code_span_as_text_and_escape_it_for_the_pr_table(self):  # #656 P4: one reformat spent on this
        row = "| advisory | `app.yml:25` | the pass list bars `.specs/domains|system` here | t | c | f |"
        _, rows = review.parse_review(report(row))
        self.assertEqual(rows[0][1][2], "the pass list bars `.specs/domains\\|system` here")
        self.assertIn("`.specs/domains\\|system`", rows[0][0])  # GitHub splits a table cell at a bare | even inside backticks
        self.assertEqual(review.complete_blockers(report(row.replace("advisory", "blocker"))), 1)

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

    def test_should_read_a_note_that_quotes_a_pattern_with_a_pipe(self):  # #931
        self.assertEqual(len(review.parse_review(report(ROW, extra="\n- Grepped for `foo|bar`: only a:1 (advisory above).\n"))[1]), 1)

    def test_should_halt_on_a_row_outside_the_table_whatever_is_in_backticks_and_name_it(self):
        for row in ("| `blocker` | a | e | t | c | f |", "`| blocker | a | e | t | c | f |`", "| `a` | blocker | `b` |", "x `a|b` | advisory"):
            with self.subTest(row=row):
                self.assertIn(row[:40], halts(report(ROW, extra="\n" + row + "\n")).reason)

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

    def test_should_report_a_missing_symbol_when_its_file_is_not_one_the_task_touches(self):  # a scratch-copy task PR, v260 live run 9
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


BEH = "done\n\n### Behaviour\n- Visible change: nothing visible\n"


class Line(review.Review, build.Build, dispatch.Dispatch):
    """A task line whose agent run writes the report scripted for its dispatch name; one named in `edit` also writes into
    the task worktree. The real prompts, dispatch_once and its containment check; commit and trust check stubbed and logged."""
    egress, plat, feedback, done, round, outputs, ident = None, None, "", "", 0, [], ""

    def __init__(self, script, edit=()):
        tmp = Path(tempfile.mkdtemp())
        self.task_wt, self.reports, self.outbox, self.runs = tmp / "wt", tmp / "reports", tmp / "outbox", tmp / "runs"
        for d in (self.task_wt, self.reports, self.outbox):
            d.mkdir()
        self.templates = {p.stem: p.read_text() for p in (Path(review.__file__).parent / "prompts").glob("*.md")}
        self.cfg = {"max_dispatches": 7, "runtime": "host", "timeout_s": 60, "runners": {r: {} for r in ("builder", "planner", "inspector")}}
        self.dispatches, self.journal, self.script, self.edit, self.names, self.trip = 0, mock.Mock(), dict(script), set(edit), [], None

    def run(self, role, runner, prompt, cwd, report, timeout, journal, box=None, logbase=None):
        name = Path(report).parent.name
        self.names.append(name)
        if name in self.edit:
            (self.task_wt / "rogue.txt").write_text("x")
        Path(report).write_text(self.script[name])
        return {"rc": 0, "timed_out": False, "report_exists": True}

    def commit(self, *a):
        self.names.append("commit")

    def trust_check(self):
        self.names.append("trust")
        if self.trip:
            raise Halt(1, "trust path touched: x", kind="tripwire")

    card = task_line = spec = hygiene_note = lambda self, *a: ""
    guarded = lambda self, files, entry=True: ["orchestrator/*"]  # the writer prompts list them (#754)
    held, named_paths = lambda self, files, runtime: [], lambda self: []  # the brief's held line (v450): none here
    board_call = ""  # the Board's carried call (v480): none here
    hygiene_cfg = usage = box = lambda self, *a: None
    snapshot = verify = lambda self, *a: {"task": sorted(p.name for p in self.task_wt.iterdir())}

    def warnings(self):
        return [c.kwargs["message"] for c in self.journal.write.call_args_list if c.args == ("warning",)]


class ReformatTest(unittest.TestCase):
    """REQ-V280-06: a format slip gets one reformat dispatch, a retry in its outbox; a reformat never loses a complete blocker."""
    def setUp(self):
        mock.patch.object(dispatch, "stop_requested", lambda: False).start()
        self.addCleanup(mock.patch.stopall)

    def line(self, script, edit=()):
        r = Line(script, edit)
        mock.patch.object(dispatch, "run_role", r.run).start()
        return r

    def halt(self, fn, *a):
        with self.assertRaises(Halt) as c:
            fn(*a)
        return c.exception

    def test_should_return_the_verdict_after_one_reformat_when_the_table_is_malformed(self):
        r = self.line({"review-0-reformat": report(ROW)})
        self.assertFalse(r.verdict("looks bad to me | blocker in a.py:3\n"))
        self.assertEqual((r.names, r.dispatches, r.retries), (["review-0-reformat"], 1, 1))
        self.assertIn("| blocker | a.py:3 |", r.feedback)
        prompt = (r.reports / "review-0-reformat.prompt.md").read_text()
        for want in ("no verdict table", "looks bad to me | blocker in a.py:3", review.HEADER, "REPORT: "):
            self.assertIn(want, prompt)

    def test_should_halt_review_shape_when_the_reformat_is_malformed_too(self):
        r = self.line({"review-0-reformat": "still no table\n"})
        h = self.halt(r.verdict, "no table\n")
        self.assertEqual((h.kind, h.cause), ("review-shape", "factory defect"))
        self.assertEqual(r.names, ["review-0-reformat"])

    def test_should_halt_review_shape_when_a_reformat_drops_a_blocker_from_outside_the_table(self):
        r = self.line({"review-0-reformat": report()})
        h = self.halt(r.verdict, report(ROW, extra="\n- " + ROW + "\n"))
        self.assertEqual((h.kind, h.cause), ("review-shape", "factory defect"))
        self.assertIn("0 complete blockers", h.reason)

    def test_should_halt_review_shape_when_a_reformat_keeps_a_blocker_but_blanks_its_evidence(self):
        r = self.line({"review-0-reformat": report("| blocker | a.py:3 |  | on x | y | fix z |")})
        h = self.halt(r.verdict, report("| blocker | a.py:3 | it breaks | on x | y |"))  # 5 cells: counts as complete
        self.assertEqual(h.kind, "review-shape")
        self.assertEqual(r.names, ["review-0-reformat"])

    def test_should_take_an_incomplete_blocker_as_an_advisory_with_a_warning(self):
        r = self.line({})
        self.assertTrue(r.verdict(report("| blocker | a.py:1 |  | t | c | f |")))
        self.assertEqual((r.names, r.feedback), ([], ""))
        self.assertEqual(len(r.warnings()), 1)
        self.assertIn("a.py:1", r.warnings()[0])
        self.assertIn("| blocker | a.py:1 |", (r.runs / "advisories.md").read_text())

    def test_should_keep_a_blocker_with_an_empty_fix_as_a_blocker(self):
        r = self.line({})
        self.assertFalse(r.verdict(report("| blocker | b.py:2 | e | t | c |  |")))
        self.assertIn("b.py:2", r.feedback)
        self.assertEqual(r.warnings(), [])

    def test_should_go_on_after_a_complete_blocker_kept_by_the_reformat(self):
        r = self.line({"review-0-reformat": report(ROW)})
        self.assertFalse(r.verdict(report(ROW, extra=review.HEADER + "\n")))  # the header twice: one complete blocker
        self.assertIn("| blocker | a.py:3 |", r.feedback)

    def test_should_count_a_blocker_word_but_not_a_blockers_summary_row(self):  # a clean reformat of `| Blockers | 0 |` goes on
        rows = ("| Blockers | 0 |", "| P1 blocker | a.py:3 |", "| _blocker_ | b.py:4 |", "| **Blocker** | c.py:5 |")
        self.assertEqual(review.complete_blockers("\n".join(rows)), 3)
        r = self.line({"review-0-reformat": report()})
        self.assertTrue(r.verdict("no table\n| Blockers | 0 |\n"))

    def test_should_not_count_a_non_blocker_row_when_the_report_says_non_blocker(self):  # #701: the reformat of one went on halting
        rows = ("| Non-blocker | a.py:3 | e | t | c | f |", "| non blocker | b.py:4 | e | t | c | f |", "| **Non-Blocker** | c.py:5 | e | t | c | f |")
        self.assertEqual(review.complete_blockers("\n".join(rows)), 0)
        r = self.line({"review-0-reformat": report()})
        self.assertTrue(r.verdict("no table\n" + "\n".join(rows) + "\n"))

    def test_should_count_a_short_blocker_row_with_an_empty_cell_as_complete(self):  # REQ-V280-06: a reformat may not lose it
        self.assertEqual(review.complete_blockers("| blocker | | lost on a short row |"), 1)

    def test_should_count_a_blocker_twice_when_the_report_writes_it_twice(self):  # fail closed: the reformat may not merge them
        r = self.line({"review-0-reformat": report(ROW)})
        self.assertEqual(self.halt(r.verdict, report(ROW, extra="\n" + ROW + "\n")).kind, "review-shape")

    def test_should_reformat_a_writer_report_once_after_the_trust_check_when_it_has_no_behaviour(self):
        r = self.line({"builder-0": "done\n", "builder-0-reformat": BEH})
        r.build()  # build() returns before the gates: the caller runs them next
        self.assertEqual((r.names, r.retries, r.last_report), (["builder-0", "commit", "trust", "builder-0-reformat"], 1, BEH))
        self.assertIn("### Behaviour", (r.reports / "builder-0-reformat.prompt.md").read_text())

    def test_should_halt_unexpected_before_the_gates_when_the_reformat_has_no_behaviour_either(self):
        r = self.line({"builder-0": "done\n", "builder-0-reformat": "done again\n"})
        h = self.halt(r.build)
        self.assertEqual((h.kind, h.cause, r.names[-1]), ("unexpected", "factory defect", "builder-0-reformat"))

    def test_should_halt_tripwire_when_a_builder_reformat_edits_the_task_worktree(self):
        r = self.line({"builder-0": "done\n", "builder-0-reformat": BEH}, edit={"builder-0-reformat"})
        self.assertEqual(self.halt(r.build).kind, "tripwire")
        self.assertEqual(r.names[-1], "builder-0-reformat")

    def test_should_trip_before_any_reformat_when_a_writer_without_behaviour_touched_a_trust_path(self):
        r = self.line({"builder-0": "done\n"})
        r.trip = True
        self.assertEqual(self.halt(r.build).kind, "tripwire")
        self.assertEqual(r.names, ["builder-0", "commit", "trust"])

    def test_should_not_reformat_a_writer_report_that_asks_for_a_decision(self):
        r = self.line({"builder-0": "## Decision needed\nWhich API, a or b?\n"})
        self.assertEqual(self.halt(r.build).kind, "decision")
        self.assertEqual(r.names, ["builder-0", "commit", "trust"])


if __name__ == "__main__":
    unittest.main()
