"""The limits before every agent run (v500, o3): the real dispatch_once refuses a run at a money limit or a stopped line, and waits when the
Claude allowance is used up. dispatch_test.py's stubbed agent run on a real state directory. Run: python3 limits_test.py"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]
import dispatch  # noqa: E402
import dispatch_test  # noqa: E402
from halt import Halt  # noqa: E402


class Limits(unittest.TestCase):  # v500: what refuses a run before it starts, and the wait after a used-up allowance
    setUp, line = dispatch_test.Budget.setUp, dispatch_test.Budget.line

    def limited(self, cfg, *events, net=()):
        """A Line on a real state directory whose story (o/r, f, 7) has these journal events; the config's keys added."""
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        root = Path(d.name)
        (root / "journal").mkdir()
        (root / "journal" / "1.jsonl").write_text("".join(json.dumps(e) + "\n" for e in ({"event": "task_start", "repo": "o/r", "feature": "f"}, *events)))
        mock.patch.object(dispatch, "STATE", root).start()
        r = self.line(net=net)
        r.cfg.update(cfg)
        r.feature, r.plat, r.root = "f", mock.Mock(repo="o/r", issue=7), root
        r.plat.line_stopped.return_value = False
        return r

    def waits(self, r, role="builder", name="b1"):
        with self.assertRaises(Halt) as h:
            r.dispatch_once(role, "t", name, None)
        self.assertEqual(h.exception.code, 3)
        return h.exception.reason

    def test_should_start_no_kind_of_run_when_the_story_is_at_its_budget(self):  # [REQ-V500-01]
        r = self.limited({"story_usd": 5}, {"event": "usage", "total_cost_usd": 5})
        for role in ("planner", "builder", "inspector", next(iter(dispatch.SEATS.values())), "board"):
            self.assertEqual(self.waits(r, role), "story budget: 5.00 of 5 USD spent")
        self.assertEqual((r.names, r.dispatches), ([], 0))

    def test_should_run_exactly_one_more_when_just_under_the_budget(self):
        r = self.limited({"story_usd": 5}, {"event": "usage", "total_cost_usd": 4.99})
        r.dispatch("builder", "t", "b1", None)
        with open(r.root / "journal" / "1.jsonl", "a") as f:
            f.write('{"event": "usage", "total_cost_usd": 1}\n')
        self.waits(r, "inspector", "r1")
        self.assertEqual(r.names, ["b1"])

    def test_should_start_no_run_when_the_line_is_stopped_or_cannot_be_read(self):  # [REQ-V500-08]
        r = self.limited({})
        r.plat.line_stopped.return_value = True
        self.assertEqual(self.waits(r), "specter:stop label on the control issue")
        r.plat.line_stopped.side_effect = dispatch.PlatformError("HTTP 500")
        self.assertIn("the control issue cannot be read", self.waits(r))
        self.assertEqual(r.names, [])

    def test_should_wait_and_not_retry_when_the_allowance_is_used_up(self):  # [REQ-V500-06]
        r = self.limited({})
        last = {"type": "result", "is_error": True, "api_error_status": 429, "result": "You've hit your weekly limit \u00b7 resets Mon"}
        said = [json.dumps(last)]

        def run(role, runner, prompt, cwd, report, timeout, journal, box=None, logbase=None):
            r.names.append(Path(report).parent.name)
            Path(f"{logbase}.stdout").write_text("\n".join(said) + "\n")
            return {"rc": 1, "timed_out": False, "report_exists": False}
        mock.patch.object(dispatch, "run_role", run).start()
        with self.assertRaises(Halt) as h:
            r.dispatch("builder", "t", "b1", None)
        self.assertEqual((h.exception.code, r.names), (3, ["b1"]))
        self.assertIn("the Claude allowance is used up", h.exception.reason)
        self.assertIn("the Claude allowance is used up", self.waits(r, "inspector", "r1"))  # nothing starts while it waits
        self.assertEqual(r.names, ["b1"])
        (r.root / "allowance.json").unlink()
        said[:] = [json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": json.dumps(last)}]}}),
                   json.dumps({"type": "result", "is_error": True, "result": last["result"]})]  # an agent's own words
        with self.assertRaises(Halt) as h:
            r.dispatch_once("builder", "t", "b2", None)
        self.assertNotEqual(h.exception.code, 3)
        self.assertFalse((r.root / "allowance.json").exists())

    def test_should_forget_the_waits_when_a_run_succeeds(self):
        r = self.limited({})
        (r.root / "allowance.json").write_text('{"until": 1, "times": 3}')
        r.dispatch("builder", "t", "b1", None)
        self.assertFalse((r.root / "allowance.json").exists())


if __name__ == "__main__":
    unittest.main()
