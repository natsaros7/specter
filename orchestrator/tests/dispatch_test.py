"""Dispatch.dispatch's one network retry (o3): never past max_dispatches, and the backoff variable parsed with a fallback (v263).
Pure: dispatch_once is stubbed, nothing runs. Run: python3 dispatch_test.py"""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import dispatch  # noqa: E402
from halt import Halt  # noqa: E402


class Run(dispatch.Dispatch):
    """A Dispatch whose dispatch_once fails with a network Halt `fails` times, counting runs as the real one does."""

    def __init__(self, used, cap=7, fails=1):
        self.dispatches, self.cfg, self.fails, self.names = used, {"max_dispatches": cap}, fails, []
        self.journal = mock.Mock()

    def dispatch_once(self, role, template, name, cwd, **fields):
        self.names.append(name)
        self.dispatches += 1
        if len(self.names) <= self.fails:
            h = Halt(1, f"{role} exited 1", kind="infra")
            h.network = True
            raise h
        return "report"


class Retry(unittest.TestCase):
    def setUp(self):
        self.sleep = mock.patch.object(dispatch.time, "sleep").start()
        self.addCleanup(mock.patch.stopall)

    def test_should_retry_once_when_under_the_cap(self):
        r = Run(used=3)
        self.assertEqual(r.dispatch("builder", "t", "b1", "/w"), "report")
        self.assertEqual(r.names, ["b1", "b1-retry"])

    def test_should_keep_the_network_fault_as_infra_when_the_cap_is_reached(self):
        r = Run(used=6)  # the 7th run fails: a retry would be the 8th
        with self.assertRaises(Halt) as h:
            r.dispatch("inspector", "t", "r3", "/w")
        self.assertEqual(h.exception.kind, "infra")
        self.assertEqual(r.names, ["r3"])
        self.sleep.assert_not_called()

    def test_should_still_retry_a_seat_at_the_cap(self):
        seat = next(iter(dispatch.SEATS.values()))
        r = Run(used=7)
        self.assertEqual(r.dispatch(seat, "t", "s", "/w"), "report")
        self.assertEqual(len(r.names), 2)

    def test_should_sleep_the_default_when_the_wait_is_not_a_number(self):
        for bad in ("abc", "-1", "301", "nan"):
            self.sleep.reset_mock()
            with mock.patch.dict(os.environ, {"SPECTER_RETRY_WAIT_S": bad}):
                Run(used=0).dispatch("builder", "t", "b", "/w")
            self.sleep.assert_called_once_with(dispatch.RETRY_WAIT_S)

    def test_should_sleep_a_valid_wait(self):
        with mock.patch.dict(os.environ, {"SPECTER_RETRY_WAIT_S": "0"}):
            Run(used=0).dispatch("builder", "t", "b", "/w")
        self.sleep.assert_called_once_with(0.0)


if __name__ == "__main__":
    unittest.main(verbosity=0)
