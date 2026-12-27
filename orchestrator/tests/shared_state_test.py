"""v090 task 15 (REQ-V090-05, REQ-V090-07), section batch: shared state safe for parallel lines. The plan comment's lock, the gate
lock and STOP around it, gaterun.verdict, task_start's batch, and the PR's one plan row (#656 P6). Pure: no gh, no docker.
Run: python3 shared_state_test.py"""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import gatebox  # noqa: E402
import gaterun  # noqa: E402
import gates_test  # noqa: E402
import publish  # noqa: E402
import record  # noqa: E402
import specter_run  # noqa: E402
import workspace  # noqa: E402
from halt import Halt  # noqa: E402

BLOCK = "### Gates\n- G1 Build: pass (ok)\n- verdict: ready (1 passed)\n"


class FakePlat:
    """The plan comment in one file: find_comment reads it, then pauses, so two writers that do not lock both read the old body."""
    issue = 7

    def __init__(self, path, pause=0.3):
        self.path, self.pause = path, pause

    def find_comment(self, number, obj, key):
        found = json.loads(self.path.read_text()) if self.path.exists() else None
        time.sleep(self.pause)
        return found

    def post_comment(self, number, obj, key, text, found=None):
        self.path.write_text(json.dumps({"id": 1, "body": text}))

    def body(self):
        return json.loads(self.path.read_text())["body"]


class Case(unittest.TestCase):
    stub = gates_test.ScopeTest.stub

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d)
        self.state = self.d / "state"
        self.state.mkdir()
        for p in (mock.patch.object(workspace, "STATE", self.state),
                  mock.patch.object(gaterun, "stop_requested", lambda: (self.state / "STOP").exists())):
            p.start()
            self.addCleanup(p.stop)

    def row(self, plat, n):
        return SimpleNamespace(plat=plat, feature="f", n=n, reset_note="", journal=SimpleNamespace(path=Path("run-1.jsonl")))

    def gate_run(self, name):
        d = self.d / name
        d.mkdir()
        return self.stub(d)


class PlanCommentTest(Case):
    def test_should_keep_both_lines_when_a_row_writer_and_a_batch_writer_race(self):
        plat = FakePlat(self.d / "comment.json")
        writers = [threading.Thread(target=record.Record.plan_row, args=(self.row(plat, 3), "claimed")),
                   threading.Thread(target=record.plan_comment, args=(plat, "f"), kwargs={"batch": "3, 4"})]
        for t in writers:
            t.start()
        for t in writers:
            t.join()
        self.assertIn("- task 3: claimed (run run-1)", plat.body())
        self.assertIn("- batch: 3, 4", plat.body())

    def test_should_keep_the_batch_line_when_a_later_row_is_written(self):
        plat = FakePlat(self.d / "comment.json", pause=0)
        record.plan_comment(plat, "f", rows={1: "claimed (run a)"}, batch="1, 2")
        record.Record.plan_row(self.row(plat, 2), "claimed")
        self.assertEqual(plat.body(), "### Plan: f\n\n- task 1: claimed (run a)\n- task 2: claimed (run run-1)\n- batch: 1, 2")

    def test_should_keep_one_line_per_value_when_a_value_holds_a_newline(self):
        plat = FakePlat(self.d / "comment.json", pause=0)
        record.plan_comment(plat, "f", rows={1: "claimed (run a)"}, batch="1\n- task 9: forged")
        self.assertEqual(plat.body(), "### Plan: f\n\n- task 1: claimed (run a)\n- batch: 1 - task 9: forged")

    def test_should_replace_only_its_own_row_when_the_task_writes_again(self):
        plat = FakePlat(self.d / "comment.json", pause=0)
        record.plan_comment(plat, "f", rows={1: "claimed (run a)", 2: "claimed (run b)"})
        record.Record.plan_row(self.row(plat, 2), "in review: https://github.com/o/r/pull/9")
        self.assertEqual(plat.body(), "### Plan: f\n\n- task 1: claimed (run a)\n- task 2: in review: https://github.com/o/r/pull/9 (run run-1)")


class GateLockTest(Case):
    def test_should_never_overlap_when_two_gate_runs_start_together(self):
        spans = []

        def gate(cmd, name, out, cwd, timeout_s, env):
            t = time.monotonic()
            time.sleep(0.3)
            spans.append((t, time.monotonic()))
            return 0
        runs = [self.gate_run("a"), self.gate_run("b")]
        with mock.patch.object(gatebox, "export"), mock.patch.object(gatebox, "run", gate):
            ts = [threading.Thread(target=r.gate_container, args=(self.d / f"g{i}.out", {})) for i, r in enumerate(runs)]
            for t in ts:
                t.start()
            for t in ts:
                t.join()
        (_, first_end), (second_start, _) = sorted(spans)
        self.assertLessEqual(first_end, second_start)
        waits = [c.kwargs["seconds"] for r in runs for c in r.journal.write.call_args_list if c.args[0] == "gate_wait"]
        self.assertEqual(len(waits), 2)
        self.assertGreater(max(waits), 0.2)

    def test_should_take_the_lock_at_once_when_its_holder_was_killed(self):
        code = ("import sys, time; sys.path.insert(0, sys.argv[1]); import workspace; from pathlib import Path; "
                "workspace.STATE = Path(sys.argv[2]); fd, why = workspace.lock('gates.lock', 'g', wait=True); print(why or 'held', flush=True); "
                "time.sleep(60)")
        p = subprocess.Popen([sys.executable, "-B", "-c", code, str(HERE.parent), str(self.state)], stdout=subprocess.PIPE, text=True)
        self.addCleanup(p.stdout.close)
        self.addCleanup(p.wait)
        self.addCleanup(p.kill)
        self.assertEqual(p.stdout.readline().strip(), "held")
        os.kill(p.pid, signal.SIGKILL)
        p.wait()
        t = time.monotonic()
        fd, why = workspace.lock("gates.lock", "g", wait=True)
        self.addCleanup(os.close, fd)
        self.assertIsNone(why)
        self.assertLess(time.monotonic() - t, 1)

    def gate_held(self, during):
        """gate_container started while another holds the gate lock; during() runs, then the lock is let go. The Halt code it ended in."""
        fd, _ = workspace.lock("gates.lock", "g", wait=True)
        run, got = self.gate_run("a"), {}

        def go():
            try:
                run.gate_container(self.d / "g.out", {})
            except Halt as e:
                got["code"], got["at"] = e.code, time.monotonic()
        with mock.patch.object(gatebox, "export"), mock.patch.object(gatebox, "run") as box:
            t = threading.Thread(target=go)
            t.start()
            during()
            freed = time.monotonic()
            os.close(fd)
            t.join(5)
        box.assert_not_called()
        return got.get("code"), got.get("at", freed + 1) < freed

    def test_should_stop_without_waiting_when_STOP_is_present_before_the_lock(self):
        (self.state / "STOP").touch()
        self.assertEqual(self.gate_held(lambda: time.sleep(0.3)), (3, True))

    def test_should_let_the_lock_go_when_the_wait_cannot_be_journaled(self):
        run = self.gate_run("a")
        run.journal.write.side_effect = OSError("disk full")
        with mock.patch.object(gatebox, "export"), mock.patch.object(gatebox, "run"), self.assertRaises(Halt):
            run.gate_container(self.d / "g.out", {})
        fd, why = workspace.lock("gates.lock", "g")  # not waiting: a leaked fd would hold it
        self.addCleanup(os.close, fd)
        self.assertIsNone(why)

    def test_should_stop_once_the_lock_is_held_when_STOP_came_during_the_wait(self):
        def stop_later():
            time.sleep(0.3)
            (self.state / "STOP").touch()
        self.assertEqual(self.gate_held(stop_later), (3, False))


class VerdictTest(Case):
    def out(self, text, size=None):
        p = self.d / f"gate-{len(list(self.d.glob('gate-*')))}.out"
        p.write_text(text)
        if size:
            os.truncate(p, size)
        return p

    def kind(self, rc, out, **kw):
        with self.assertRaises(Halt) as h:
            gaterun.verdict(rc, out, **kw)
        return h.exception.kind

    def test_should_map_each_fault_as_the_station_did(self):
        self.assertEqual(self.kind(1, self.out("Cannot connect to the Docker daemon at unix:///x. Is it running?\n")), "docker")
        self.assertEqual(self.kind(-signal.SIGXFSZ, self.out("x")), "gate-limit")
        self.assertEqual(self.kind(1, self.out("x", gatebox.OUT_MAX)), "gate-limit")
        self.assertEqual(self.kind(2, self.out("x")), "unexpected")
        self.assertEqual(self.kind(0, self.out(BLOCK + BLOCK)), "tripwire")
        self.assertEqual(self.kind(0, self.out(BLOCK + "late line\n")), "tripwire")

    def test_should_return_the_gates_own_rc_when_it_reads_as_their_verdict(self):
        self.assertEqual(gaterun.verdict(0, self.out("  indented row output\n" + BLOCK)), 0)
        self.assertEqual(gaterun.verdict(1, self.out("### Gates\n- G1 Build: FAIL (exit 1)\n")), 1)
        self.assertEqual(gaterun.verdict(1, self.out("x", gatebox.OUT_MAX), container=False), 1)  # the cap is the container's only


class BatchStartTest(Case):
    def start(self, batch):
        run = SimpleNamespace(started=False, journal=mock.Mock(), feature="f", n=1, sandbox=self.d, work=self.d, plat=None, batch=batch)
        with mock.patch.object(record, "_git", return_value=SimpleNamespace(stdout="abc\n")):
            record.Record.mark_start(run)
        return run.journal.write.call_args.kwargs

    def test_should_record_the_batch_on_task_start_when_given(self):
        self.assertEqual(self.start("b1")["batch"], "b1")

    def test_should_hold_no_batch_key_when_none_is_given(self):
        self.assertNotIn("batch", self.start(None))

    def test_should_hand_the_batch_to_the_task_when_the_command_names_one(self):
        with mock.patch.object(specter_run, "load_config", return_value={"runtime": "host"}), \
                mock.patch.object(specter_run, "Journal"), mock.patch.object(specter_run, "_term_to_exit"), \
                mock.patch("task.run_task", return_value=0) as rt:
            for extra, want in ((["--batch", "b1"], "b1"), ([], None)):
                specter_run.main(["--config", str(self.d / "c.json"), "task", "f", "1", "--sandbox", str(self.d), *extra], state=self.state)
                self.assertEqual(rt.call_args.kwargs.get("batch"), want)


class OneRowTest(Case):
    def test_should_write_no_plan_row_when_the_pr_opens(self):  # #656 P6: the finish row follows within seconds and names the PR
        run = SimpleNamespace(pr_url="https://github.com/o/r/pull/9", soft_row=mock.Mock(), follow_up=lambda: None)
        publish.Publish.opened(run)
        self.assertEqual(run.pr_number, 9)
        run.soft_row.assert_not_called()


if __name__ == "__main__":
    unittest.main()
