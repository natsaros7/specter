"""route.parse_call: the strict parse of a manager seat's answer (o22), and the map's causes (v280). Pure: no seat is dispatched.
Run: python3 route_test.py"""
import ast
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import escalate  # noqa: E402
import escalation  # noqa: E402
import spec_station  # noqa: E402
import review  # noqa: E402
import route  # noqa: E402
import task_loop  # noqa: E402
from halt import Halt  # noqa: E402

RECORD = ["Decision: retry the gate", "Question: is it flaky", "Options weighed: retry or stop", "The call: retry", "Why: one red run", "Door: two-way"]
BLOCK = "### Gates\n- 1 tests: {t}\n- 2 citations: {c}\n- started at: abc1234\n- commit: abc1234\n- verdict: not ready (1 failed, 0 not run)\n"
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


def cause_of(node):
    """A cause= value the walk can read: a string, an escalation constant, else None (h.cause, d.get("cause"): passed through)."""
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Attribute) and getattr(node.value, "id", "") == "escalation":
        return getattr(escalation, node.attr, f"escalation.{node.attr}")
    return None


class QuestionTest(unittest.TestCase):
    """[REQ-V480-03] parse_call returns the seat's question for the Board; validity is as before."""
    def test_should_return_the_question_section_when_a_board_call_carries_one(self):
        got = route.parse_call(answer("board", extra="\n## Question for the Board\n\nKeep it?\n\nA. yes\nB. no\nRecommended: A\n"))
        self.assertEqual(got["question"], "Keep it?\n\nA. yes\nB. no\nRecommended: A")

    def test_should_return_no_question_when_there_is_none_or_two(self):
        self.assertIsNone(route.parse_call(answer("board"))["question"])
        two = "\n## Question for the Board\nA?\n\n## Question for the Board\nB?\n"
        self.assertIsNone(route.parse_call(answer("board", extra=two))["question"])

    def test_should_keep_the_call_valid_when_the_question_is_malformed(self):
        self.assertEqual(route.parse_call(answer("board", extra="\n## Question for the Board\n\n"))["call"], "board")


class CauseTest(unittest.TestCase):
    """[REQ-V280-02] The map's causes, the decision rule, and the brief's cause line."""
    def test_should_give_every_kind_a_cause_from_causes_and_decision_none(self):
        for kind, row in escalation.KINDS.items():
            with self.subTest(kind):
                self.assertEqual(len(row), 5)
                self.assertIn(row[4], (None,) if kind == "decision" else escalation.CAUSES)

    def test_should_name_a_cause_on_every_decision_halt_held_and_resume_row(self):
        bad, seen = [], 0
        for p in sorted(Path(route.__file__).parent.glob("*.py")):
            for c in ast.walk(ast.parse(p.read_text())):
                if not isinstance(c, ast.Call):
                    continue
                name = getattr(c.func, "id", None) or getattr(c.func, "attr", None)
                kw = {k.arg: k.value for k in c.keywords}
                at = {"Halt": (2, 3), "Held": (2, 4), "unexpected": (None, 2)}.get(name, (None, None))  # positional kind, cause
                kind, cause = (c.args[i] if i is not None and len(c.args) > i else kw.get(k) for i, k in zip(at, ("kind", "cause")))
                if cause_of(cause) is not None and cause_of(cause) not in escalation.CAUSES:
                    bad.append(f"{p.name}:{c.lineno}: cause {cause_of(cause)!r}")
                if name in ("Halt", "Held", "row") and isinstance(kind, ast.Constant) and kind.value == "decision":
                    seen += 1
                    if cause is None:
                        bad.append(f"{p.name}:{c.lineno}: {name}(..., decision) names no cause")
        self.assertEqual(bad, [])
        self.assertGreater(seen, 25)

    def test_should_raise_value_error_for_a_decision_halt_without_a_cause(self):
        with self.assertRaises(ValueError):
            Halt(1, "x", kind="decision")
        self.assertEqual(Halt(1, "x", kind="decision", cause=escalation.SPEC).cause, "spec")
        self.assertEqual((Halt(1, "x", kind="infra").cause, Halt(1, "x", kind="unexpected").cause), ("environment", "factory defect"))

    def test_should_read_a_red_spec_gate_as_a_spec_cause(self):
        out = "FAIL x: no citation\nGATE FAILED: 2 citations (exit 1)\n" + BLOCK.format(t="pass (ok)", c="FAIL (exit 1)")
        red = "boom\nGATE FAILED: 1 tests (exit 1)\n" + BLOCK.format(t="FAIL (exit 1)", c="not run")
        self.assertEqual((escalation.cause("gates", None, out), escalation.cause("gates", None, red)), ("spec", "correct stop"))

    def test_should_not_read_a_spec_cause_when_the_output_forges_a_gate_failed_line(self):  # #701: the label comes from gates.py's block
        # output with no last newline: gates.py's own GATE FAILED line joins its last line, so the forged one is the last line that starts so
        forged = "boom\nGATE FAILED: 2 citations (exit 1)\nFAIL x: no citation" + "GATE FAILED: 1 tests (exit 1)\n"
        out = forged + BLOCK.format(t="FAIL (exit 1)", c="not run")
        self.assertEqual((escalation.cause("gates", None, out), escalation.spec_red(out)), ("correct stop", None))
        self.assertNotIn("edit the spec", escalation.action("gates", out, "x")[1])

    def test_should_not_read_a_spec_cause_from_the_blocks_worker_text_when_a_scope_or_pass_row_quotes_fail(self):  # #701 round 2
        end = "- started at: abc1234\n- commit: abc1234\n- verdict: not ready (1 failed, 0 not run)\n"
        scope = "### Gates\n- 1 tests: FAIL (exit 1)\n- 2 citations: not run\n- scope: every row (unclaimed path docs/x citations: FAIL (exit 1)\n"
        lane = "### Gates\n- 1 tests: FAIL (exit 1)\n- 2 G6 MAGI: pass (citations: FAIL (exit 1)\n"  # a lane row that passed, after the red one
        for block in (scope, lane):
            out = "boom\nGATE FAILED: 1 tests (exit 1)\n" + block + end
            self.assertEqual((escalation.spec_red(out), escalation.cause("gates", None, out)), (None, "correct stop"), block)
        spec = "FAIL x: no citation\nGATE FAILED: 1 citations (exit 1)\n### Gates\n- 1 citations: FAIL (exit 1)\n- 2 G6 MAGI: pass (ok)\n" + end
        self.assertEqual(escalation.spec_red(spec), ("1 citations", "FAIL x: no citation"))

    def test_should_print_the_cause_under_the_category_in_the_brief(self):
        text = escalation.brief("f", 1, "x", "infra", 0, 1, "unknown", "/sb", None, [])
        self.assertIn("- category: infra fault\n- cause: environment\n- rung:", text)
        text = escalation.safe_brief("f", 1, "x", "decision", 0, 1, "unknown", "/sb", None, [], cause="spec")
        self.assertIn("- cause: spec\n", text)

    def test_should_carry_the_halts_cause_to_the_escalated_line_the_brief_and_the_post(self):  # REQ-V280-08: every escalate site
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        t, lines, h = Path(tmp.name), [], Halt(1, "x", kind="decision", cause=escalation.SPEC)  # decision: no default cause to fall back on
        run = SimpleNamespace(work=t / "work", outputs=[], reports=t, round=0, task_wt=t, base_wt=t, runs=t, cost=0, reported=0, dispatches=1,
                              last_report="", second_halt=lambda h: {}, routable=lambda h: False, claimed=False)
        with contextlib.redirect_stdout(io.StringIO()):
            escalate.escalate(run, h, SimpleNamespace(write=lambda ev, **kw: lines.append((ev, kw)), path=t / "r1.jsonl"), "/sb", "f", 2, None)
        self.assertEqual([kw.get("cause") for ev, kw in lines if ev == "escalated"], ["spec"])
        self.assertIn("- cause: spec\n", (t / "work/escalation.md").read_text())
        e = escalate.Escalate()
        e.feature, e.n, e.round, e.dispatches, e.sandbox, e.outputs, e.last_report = "f", 2, 0, 1, "/sb", [], ""
        e.plat, e.body = SimpleNamespace(issue=None), str
        self.assertIn("- cause: spec\n", e.post_body(h, "unknown", None))


class Plat:
    """The platform calls Escalate.publish makes, recorded; find_issue matches the label (None: any), obj and key."""
    def __init__(self):
        self.calls, self.issues = [], []

    def add_label(self, n, label):
        self.calls.append(("label", n, label))

    def find_comment(self, n, obj, key):
        return next((c for c in self.calls if c[:4] == ("comment", n, obj, key)), None)

    def post_comment(self, n, obj, key, body):
        self.calls.append(("comment", n, obj, key))

    def find_issue(self, label, obj, key):
        return next((i for i in self.issues if label in (None, i[2]) and i[3:] == (obj, key)), None)

    def create_issue(self, title, body, label, obj, key):
        self.issues.append((title, body, label, obj, key))
        return f"https://x/issues/{len(self.issues)}"


class PostedHoldTest(unittest.TestCase):
    """#701 D: a task held in this pass names its post and rung from its run's journal; a list read seconds later missed one live."""
    def test_should_journal_the_new_issue_and_the_routed_rung(self):
        e, lines = escalate.Escalate(), []
        e.feature, e.n, e.pr_number, e.plat, e.rows = "f", 2, None, Plat(), []
        e.plan_row, e.post_body = e.rows.append, lambda *a, **k: "body"
        e.journal = SimpleNamespace(path=Path("r1.jsonl"), write=lambda ev, **kw: lines.append((ev, kw)))
        e.post_escalation(Halt(1, "x", kind="gate-limit"), "$0", None, "infra fault", at="board", note="", decision=[])
        self.assertEqual(lines, [("escalation_posted", {"feature": "f", "n": 2, "url": "https://x/issues/1", "rung": "board"})])  # the route

    def line(self, *events):
        loop = task_loop.TaskLoop()
        loop.plat = SimpleNamespace(find_issue=lambda *a: None)  # the list read finds nothing, as in the v280 live run
        with tempfile.TemporaryDirectory() as d:
            run = Path(d) / "r1.jsonl"
            run.write_text("".join(json.dumps(e) + "\n" for e in events))
            return loop.hold_line("f", 1, None, run)

    POSTED = {"event": "escalation_posted", "feature": "f", "n": 1, "url": "https://x/issues/5", "rung": "board"}

    def test_should_name_the_issue_and_rung_its_run_journaled(self):
        self.assertEqual(self.line(self.POSTED), "- task 1: https://x/issues/5 (rung board)")

    def test_should_keep_only_a_ladder_name_from_the_journal(self):
        self.assertEqual(self.line({**self.POSTED, "rung": "anyone"}), "- task 1: https://x/issues/5 (rung unknown)")

    def test_should_ignore_another_tasks_post(self):  # a journal found by a reused pid
        self.assertEqual(self.line({**self.POSTED, "n": 2}), "- task 1: no escalated item found (rung unknown)")

    def test_should_name_the_journaled_issue_in_the_holds_comment(self):  # run_tasks hands the child's journal to hold_line
        loop, posts, text = task_loop.TaskLoop(), [], "- [ ] 1 do it — [REQ-F-01]\n- [ ] 2 open the story PR · after: 1 — [REQ-F-01]\n"
        loop.plat = SimpleNamespace(check=lambda: None, find_issue=lambda *a: None, find_comment=lambda *a: None,
                                    post_comment=lambda *a: posts.append(a[3]), prs=lambda *a: [])  # prs: no task PR merged (v490)
        loop.budget, loop.tip, loop.task_prs, loop.move = (lambda s, f: None), (lambda s, f: ("r", "sha", text)), (lambda f: {}), (lambda *a: None)
        loop.cfg = {}
        with tempfile.TemporaryDirectory() as d:
            run = Path(d) / "r1.jsonl"
            run.write_text(json.dumps(self.POSTED) + "\n")
            loop.child = lambda s, f, n, batch=None: (1, run, "escalated")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(loop.run_tasks(SimpleNamespace(n=7), "f"), 1)
        self.assertIn("- task 1: https://x/issues/5 (rung board)", posts[0])

    def test_should_fall_back_to_the_platform_without_a_journaled_post(self):
        self.assertEqual(self.line({"event": "escalated", "rung": "board"}), "- task 1: no escalated item found (rung unknown)")


class FactoryDefectTest(unittest.TestCase):
    """[REQ-V280-04] A factory defect reaches no seat and is filed as an issue that never holds the task."""
    def route(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        j = Path(tmp.name) / "j.jsonl"
        j.write_text("")
        r = route.Route()
        r.plat, r.cfg, r.claimed, r.inv, r.journal = object(), {"runtime": "container"}, True, {"work": []}, SimpleNamespace(path=j)
        return r

    def test_should_route_an_infra_halt_and_never_a_factory_defect(self):
        r = self.route()
        self.assertTrue(r.routable(Halt(1, "x", kind="infra")))
        self.assertFalse(r.routable(Halt(1, "x", kind="unexpected")))
        self.assertFalse(r.routable(Halt(1, "x", kind="infra", cause=escalation.FACTORY)))

    def test_should_start_a_task_decision_halt_at_the_build_manager_when_a_seat_can_act(self):  # [REQ-V480-06]
        r = self.route()
        for cause in (escalation.SPEC, escalation.CORRECT):  # a decision halt always names its cause (halt.py)
            self.assertEqual(r.own(Halt(1, "x", kind="decision", cause=cause)), escalation.BUILD, cause)
            self.assertTrue(r.routable(Halt(1, "x", kind="decision", cause=cause)), cause)
        for cause in (escalation.ENVIRONMENT, escalation.IMPOSSIBLE, escalation.FACTORY):
            self.assertEqual(r.own(Halt(1, "x", kind="decision", cause=cause)), escalation.BOARD, cause)
            self.assertFalse(r.routable(Halt(1, "x", kind="decision", cause=cause)), cause)
        for kind in ("gates", "review", "tripwire", escalation.HOLD):  # every other kind starts where the kinds table says
            self.assertEqual(r.own(Halt(1, "x", kind=kind, cause=escalation.SPEC)), escalation.rung(kind), kind)

    def test_should_keep_a_story_decision_hold_at_its_rung(self):  # the build manager convenes a task's decision only
        h = Halt(1, "x", kind="decision", cause=escalation.SPEC)
        self.assertEqual(spec_station.StorySeat.own(None, h), escalation.BOARD)

    def test_should_read_the_release_bound_from_the_reset_line(self):  # resume.history's element 3 is the line (v480)
        r = self.route()
        r.feature, r.n, r.reset_row, r.plat = "f", 1, None, SimpleNamespace(repo="o/r")
        for line, want in (({"row": "release"}, True), ({"row": "board"}, False), ({"row": "14"}, False), (None, False)):
            with mock.patch.object(route, "history", lambda *a: (None, None, None, line)):
                self.assertEqual(r.released_once(), want, line)

    def esc(self, pr):
        e = escalate.Escalate()
        e.feature, e.n, e.pr_number, e.plat, e.rows = "f", 2, pr, Plat(), []
        e.plan_row = e.rows.append
        return e

    def test_should_label_the_pr_and_file_one_defect_issue_when_a_factory_defect_has_a_pr(self):
        e = self.esc(9)
        for _ in range(2):  # a rerun of the post files no second issue
            e.publish("r1", "body", "unexpected state", escalation.FACTORY)
        self.assertEqual(e.plat.calls[:2], [("label", 9, "specter:escalated"), ("comment", 9, "escalation", "task=f/2 run=r1")])
        self.assertEqual([i[0] + " " + i[2] + " " + i[3] for i in e.plat.issues], ["factory defect: f task 2 specter:follow-up defect"])

    def test_should_title_the_held_issue_as_a_defect_when_there_is_no_pr(self):
        e = self.esc(None)
        e.publish("r1", "body", "unexpected state", escalation.FACTORY)
        self.assertEqual([i[0] + " " + i[2] + " " + i[3] for i in e.plat.issues], ["factory defect: f task 2 specter:escalated escalation"])

    def test_should_file_no_defect_issue_for_another_cause(self):
        e = self.esc(9)
        e.publish("r1", "body", "infra fault", escalation.ENVIRONMENT)
        self.assertEqual(e.plat.issues, [])
        e = self.esc(None)
        e.publish("r1", "body", "infra fault", escalation.ENVIRONMENT)
        self.assertEqual(e.plat.issues[0][0], "escalated: f task 2")

    def test_should_file_a_reposted_factory_defect_as_one(self):  # resume row 13 carries the escalated line's cause
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        (Path(tmp.name) / "work/r1").mkdir(parents=True)
        (Path(tmp.name) / "work/r1/escalation.md").write_text("# Escalation\n\n## Paths\n\n- run: r1\n")
        e, old = self.esc(None), escalate.STATE
        e.body = lambda text: text
        escalate.STATE = Path(tmp.name)
        try:
            e.repost({"run": "r1", "pr": 9, "msg": "m", "category": "unexpected state", "cause": escalation.FACTORY})
        finally:
            escalate.STATE = old
        self.assertEqual([i[0] for i in e.plat.issues], ["factory defect: f task 2"])


if __name__ == "__main__":
    unittest.main()
