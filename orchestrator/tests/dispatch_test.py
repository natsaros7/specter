"""The AI-run budget (o3, REQ-V280-05): retries run outside max_dispatches, the network retry runs once also at the cap, and the
cap halts budget-build or budget-review at that step's manager rung. The backoff variable parses with a fallback (v263).
The real dispatch_once and PassList.write_list around a stubbed agent run: nothing runs. Run: python3 dispatch_test.py"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import dispatch  # noqa: E402
import escalation  # noqa: E402
import passlist  # noqa: E402
from halt import Halt  # noqa: E402


class Line(passlist.PassList, dispatch.Dispatch):
    """A task line whose agent run writes a numbered report; a dispatch named in `net` dies on a network error instead."""
    templates, egress, passlist = {"t": "x", "passlist": "x"}, None, "passlist.md"

    def __init__(self, cap=7, net=()):
        tmp = Path(tempfile.mkdtemp())
        self.task_wt, self.reports, self.outbox = tmp, tmp / "reports", tmp / "outbox"
        self.reports.mkdir(), self.outbox.mkdir()
        self.cfg = {"max_dispatches": cap, "runtime": "host", "timeout_s": 60, "runners": {r: {} for r in ("builder", "planner", "inspector")}}
        self.dispatches, self.net, self.names, self.journal = 0, set(net), [], mock.Mock()

    def run(self, role, runner, prompt, cwd, report, timeout, journal, box=None, logbase=None):
        self.names.append(Path(report).parent.name)
        if self.names[-1] in self.net:
            Path(f"{logbase}.stdout").write_text("ECONNRESET\n")
            return {"rc": 1, "timed_out": False, "report_exists": False}
        Path(report).write_text("1. ok\n")
        return {"rc": 0, "timed_out": False, "report_exists": True}

    card = task_line = spec = hygiene_note = lambda self, *a: ""
    hygiene_cfg = usage = box = lambda self, *a: None
    snapshot = verify = lambda self, *a: {"task": 0}


class Budget(unittest.TestCase):
    def setUp(self):
        self.sleep = mock.patch.object(dispatch.time, "sleep").start()
        mock.patch.object(dispatch, "stop_requested", lambda: False).start()
        self.addCleanup(mock.patch.stopall)

    def line(self, **kw):
        r = Line(**kw)
        mock.patch.object(dispatch, "run_role", r.run).start()
        return r

    def capped(self, r, role, name):
        with self.assertRaises(Halt) as h:
            r.dispatch(role, "t", name, None)
        return h.exception

    def test_should_run_a_whole_line_and_two_retries_when_the_cap_is_seven(self):
        r = self.line(net={"build-2"})
        r.write_list("passlist", "")
        r.write_list("passlist-cites", "a FAIL line")
        for i in (1, 2, 3):
            r.dispatch("builder" if i < 3 else "planner", "t", f"build-{i}", None)
            r.dispatch("inspector", "t", f"review-{i}", None)
        self.assertEqual(r.names, ["passlist", "passlist-cites", "build-1", "review-1", "build-2", "build-2-retry", "review-2",
                                   "build-3", "review-3"])
        self.assertEqual((r.dispatches, r.retries), (9, 2))

    def test_should_halt_budget_review_at_the_inspection_manager_when_the_cap_refuses_a_review(self):
        r = self.line(cap=2)
        r.dispatch("builder", "t", "b1", None), r.dispatch("builder", "t", "b2", None)
        h = self.capped(r, "inspector", "r1")
        self.assertEqual((h.kind, h.reason), ("budget-review", "max_dispatches (2) reached before inspector"))
        self.assertEqual(escalation.rung(h.kind), escalation.INSPECTION)
        self.assertEqual(escalation.cause(h.kind, h.cause), escalation.CORRECT)
        self.assertEqual(escalation.action(h.kind)[0], "AI-run budget spent")
        self.assertEqual(r.names, ["b1", "b2"])

    def test_should_halt_budget_build_at_the_build_manager_when_the_cap_refuses_a_build(self):
        for role in ("builder", "planner"):
            r = self.line(cap=2)
            r.dispatch("inspector", "t", "p", None), r.dispatch("inspector", "t", "r1", None)
            h = self.capped(r, role, "b1")
            self.assertEqual((h.kind, h.reason), ("budget-build", f"max_dispatches (2) reached before {role}"))
            self.assertEqual(escalation.rung(h.kind), escalation.BUILD)
            self.assertEqual(escalation.cause(h.kind, h.cause), escalation.CORRECT)
            self.assertEqual(escalation.action(h.kind)[0], "AI-run budget spent")

    def test_should_retry_a_network_fault_once_at_the_cap(self):
        r = self.line(cap=2, net={"b2"})
        r.dispatch("builder", "t", "b1", None)
        self.assertEqual(r.dispatch("builder", "t", "b2", None), "1. ok\n")
        self.assertEqual(r.names, ["b1", "b2", "b2-retry"])
        self.assertEqual(self.capped(r, "inspector", "r1").kind, "budget-review")

    def test_should_count_no_retry_when_the_retry_halts_before_it_runs(self):  # a retry counted with no dispatch would widen the cap
        r = self.line()
        (r.outbox / "b1-retry").mkdir()
        with self.assertRaises(Halt):
            r.dispatch_once("builder", "t", "b1-retry", None, True)
        self.assertEqual((r.dispatches, r.retries), (0, 0))

    def test_should_keep_a_second_network_fault_as_infra(self):
        r = self.line(net={"b1", "b1-retry"})
        self.assertEqual(self.capped(r, "builder", "b1").kind, "infra")
        self.assertEqual(r.names, ["b1", "b1-retry"])

    def test_should_still_run_and_retry_a_seat_at_the_cap(self):
        seat = next(iter(dispatch.SEATS.values()))
        r = self.line(cap=1, net={"s"})
        r.dispatch("builder", "t", "b1", None)
        self.assertEqual(r.dispatch(seat, "t", "s", None), "1. ok\n")
        self.assertEqual(r.names, ["b1", "s", "s-retry"])

    def test_should_sleep_the_default_when_the_wait_is_not_a_number(self):
        for bad in ("abc", "-1", "301", "nan"):
            self.sleep.reset_mock()
            with mock.patch.dict(os.environ, {"SPECTER_RETRY_WAIT_S": bad}):
                self.line(net={"b"}).dispatch("builder", "t", "b", None)
            self.sleep.assert_called_once_with(dispatch.RETRY_WAIT_S)

    def test_should_sleep_a_valid_wait(self):
        with mock.patch.dict(os.environ, {"SPECTER_RETRY_WAIT_S": "0"}):
            self.line(net={"b"}).dispatch("builder", "t", "b", None)
        self.sleep.assert_called_once_with(0.0)


if __name__ == "__main__":
    unittest.main(verbosity=0)
