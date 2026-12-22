"""v370 control room, read at a glance (REQ-V370-07): the top line, the explainer, the run first, older runs folded; a task
finished by hand settled with `specter_run.py settle` (REQ-V370-08).
Shares control_room_test's temp state, journals and fake docker. Run: python3 control_room_view_test.py"""
import contextlib
import io
import json
import sys
import time
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import control_room_test as crt  # noqa: E402
from control_room_test import board_live, board_model, board_view, iso, journal, stamp  # noqa: E402
import resume  # noqa: E402
import specter_run  # noqa: E402
from core import Journal  # noqa: E402


class Readable(crt.Tmp):
    """REQ-V370-07: a first look says what runs now, explains the page, and keeps history folded."""

    def test_should_lead_with_the_live_run_in_plain_words_then_health_waiting_and_stories(self):
        crt.Health.live_run(self, 30)
        journal(self.state, "20261222T090000-1", [("organize_stage", self.now - 99, {"issue": 9, "repo": "o/r", "stage": "spec", "feature": "s"})])
        page, _ = board_live.page(self.state, self.now, board_live.health(crt.Health.fake_docker(self)), "tok")
        self.assertIn("Right now: f, task 1 is at Build: the Builder is working", page)
        order = [page.index(k) for k in ('class="panel run', 'class="panel health"', 'id="waiting"', 'class="panel lane"')]
        self.assertEqual(order, sorted(order))
        self.assertLess(page.index("Builder now, latest calls"), page.index('class="panel health"'))  # the activity sits with its run

    def test_should_explain_the_page_and_fold_runs_before_today(self):
        old = self.now - 3 * 86400
        journal(self.state, f"{stamp(old)}-1", [("task_start", old, {"feature": "old-f", "n": 1}), ("pushed", old + 9, {})])
        journal(self.state, f"{stamp(self.now - 60)}-1", [("task_start", self.now - 60, {"feature": "today-f", "n": 2}), ("pushed", self.now - 9, {})])
        page = board_view.render(board_model.collect(self.state, self.now))
        self.assertIn('<details class="explain" id="explain" open><summary>How to read this page', page)
        self.assertLess(page.index("today-f"), page.index('<details id="older-runs"><summary>Older runs (1)'))
        self.assertLess(page.index('id="older-runs"'), page.index("old-f"))
        self.assertIn("Nothing is running right now.", page)

    def test_should_say_delivered_and_failed_in_plain_words(self):
        self.assertIn("delivered", board_view.chip("dest"))
        self.assertIn("failed", board_view.chip("bad"))

    def test_should_show_a_tool_target_relative_to_the_runs_checkout(self):
        crt.Health.live_run(self, 30)
        work = self.state / "work" / self.me
        out = work / "reports" / "build-0.md.stdout"
        call = {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "9", "name": "Read",
                                                              "input": {"file_path": f"{work}/base/src/B.java"}}]}}
        out.write_text(out.read_text() + json.dumps(call) + "\n")
        self.assertEqual(board_live.tool_calls(out)[-1], ["Read", "base/src/B.java"])

    def test_should_date_an_escalation_by_when_it_escalated(self):
        t, work = self.now - 9000, self.state / "work" / "20261222T100000-1"
        work.mkdir(parents=True)
        (work / "escalation.md").write_text("x")
        journal(self.state, work.name, [("task_start", t, {"feature": "f", "n": 3, "work": str(work)}), ("escalated", t + 7200, {"reason": "red"})])
        page = board_view.render(board_model.collect(self.state, self.now))
        self.assertIn("escalated " + time.strftime("%d %b %H:%M", time.localtime(t + 7200)), page)

    def test_should_name_a_quiet_live_run_in_the_top_line(self):
        crt.Health.live_run(self, 1200)
        other = f"{stamp(self.now - 1)}-{self.me.split('-')[1]}"
        journal(self.state, other, [("task_start", self.now - 30, {"feature": "g", "n": 2}), ("dispatch", self.now - 30, {"role": "inspector"})])
        page, _ = board_live.page(self.state, self.now, board_live.health(crt.Health.fake_docker(self)), "tok")
        self.assertIn("f, task 1 is at Build: the Builder is working (quiet: no activity for 10 minutes)", page)
        self.assertIn("g, task 2 is at Pass list: the Inspector is working.", page)



class Settled(crt.Tmp):
    """REQ-V370-08: a task the maintainer finished by hand leaves Waiting on you with one `settle`."""
    RID = "20261222T100000-1"

    def esc(self):
        crt.Waiting.esc(self, self.RID, self.now - 3600)
        return self.state / "journal" / f"{self.RID}.jsonl"

    def settle(self, rid, note="landed by hand in #9"):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            rc = specter_run.main(["settle", rid, "--note", note], state=self.state)
        return rc, out.getvalue()

    def test_should_drop_an_escalation_from_waiting_once_settled_by_hand(self):
        p = self.esc()
        self.assertEqual(len(board_model.collect(self.state, self.now)["escalations"]), 1)
        self.assertEqual(self.settle(self.RID)[0], 0)
        self.assertEqual(board_model.collect(self.state, self.now)["escalations"], [])
        last = json.loads(p.read_text().splitlines()[-1])
        self.assertEqual([last[k] for k in ("event", "note", "feature", "n")], ["settled", "landed by hand in #9", "f", 3])
        rc, out = self.settle(self.RID)
        self.assertEqual((rc, len(p.read_text().splitlines())), (0, 3), out)  # already settled: nothing more written
        self.assertIn("already settled", out)

    def test_should_refuse_an_unknown_id_a_path_or_a_run_that_did_not_escalate(self):
        p = journal(self.state, "20261222T110000-1", [("task_start", self.now - 60, {"feature": "f", "n": 1}), ("pushed", self.now - 9, {})])
        before = p.read_text()
        for rid in ("20261222T110000-1", "20261222T120000-1", "../journal/20261222T110000-1"):
            self.assertEqual(self.settle(rid)[0], 2, rid)
        self.assertEqual(p.read_text(), before)

    def test_should_leave_resume_as_it_was_after_a_settle(self):  # the platform checks and the release bound stay resume's
        self.esc()
        before = resume.history(Journal("20261222T130000-1", self.state), "f", 3, None)  # a later run of the task
        self.settle(self.RID)
        events, since, seen, row = resume.history(Journal("20261222T130000-1", self.state), "f", 3, None)
        self.assertEqual(([e for _, e in events if e["event"] != "settled"], since, seen, row), ([e for _, e in before[0]], *before[1:]))

    def test_should_write_a_readable_line_after_a_torn_last_line(self):
        p = self.esc()
        p.write_text(p.read_text() + '{"event": "disp')  # a run killed mid-write
        self.assertEqual(self.settle(self.RID)[0], 0)
        self.assertEqual(board_model.collect(self.state, self.now)["escalations"], [])

    def test_should_date_and_time_an_escalation_by_its_own_line_when_lines_follow_it(self):
        p = self.esc()  # escalated at now - 3595
        with open(p, "a") as f:  # a seat ran after the escalation
            f.write(json.dumps({"event": "manager_skipped", "ts": iso(self.now - 60)}) + "\n")
        self.settle(self.RID)  # a day later, say: the run still lasted to its end line
        b = board_model.collect(self.state, self.now)
        self.assertEqual(b["runs"][0]["wall"], 5)
        b["escalations"] = b["runs"]  # draw the chip, settled or not
        self.assertIn("escalated " + time.strftime("%d %b %H:%M", time.localtime(self.now - 3595)), board_view.render(b))

if __name__ == "__main__":
    unittest.main()
