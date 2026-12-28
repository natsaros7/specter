"""v370 control room, read at a glance (REQ-V370-07): the top line, the explainer, the run first, older runs folded; a task
finished by hand settled with `specter_run.py settle` (REQ-V370-08); the project board explained (REQ-V370-09); a journal from before
its task started never a failed run (REQ-V370-10).
Shares control_room_test's temp state, journals and fake docker. Run: python3 control_room_view_test.py"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import control_room_test as crt  # noqa: E402
from control_room_test import board_live, board_model, board_view, iso, journal, stamp  # noqa: E402
import board  # noqa: E402
import board_journey  # noqa: E402
import board_queue  # noqa: E402
import resume  # noqa: E402
import specter_run  # noqa: E402
from core import Journal  # noqa: E402


class Readable(crt.Tmp):
    """REQ-V370-07: a first look says what runs now, explains the page, and keeps history folded."""

    def test_should_lead_with_what_waits_then_the_stories_then_the_folds(self):  # REQ-V470-02 and -08
        crt.Health.live_run(self, 30)
        journal(self.state, "20261222T090000-1", [("organize_stage", self.now - 99, {"issue": 9, "repo": "o/r", "stage": "spec", "feature": "s"})])
        snap = board_live.health(crt.Health.fake_docker(self))
        page, _ = board_live.page(self.state, self.now, snap, "tok")
        order = [page.index(k) for k in ('<header class="top">', 'id="waiting"', 'id="working"', 'id="finished"', 'id="next"', 'id="loose"',
                                         'id="health"', 'id="explain"')]
        self.assertEqual(order, sorted(order))
        self.assertNotIn('class="followed"', page)  # a run opens from its story, or from the fold
        self.assertIn("Build: the Builder is working", board_live.page(self.state, self.now, snap, "tok", self.me)[0])

    def test_should_explain_the_page_and_fold_runs_before_today(self):
        old = self.now - 3 * 86400
        journal(self.state, f"{stamp(old)}-1", [("task_start", old, {"feature": "old-f", "n": 1}), ("pushed", old + 9, {})])
        journal(self.state, f"{stamp(self.now - 60)}-1", [("task_start", self.now - 60, {"feature": "today-f", "n": 2}), ("pushed", self.now - 9, {})])
        page = board_view.render(board_model.collect(self.state, self.now))
        self.assertIn('<details class="panel fold explain" id="explain"><summary>How to read this page', page)
        rail = page[page.index('id="loose"'):]
        self.assertLess(rail.index("today-f"), rail.index('<details id="older-runs"><summary>Older runs (1)'))
        self.assertLess(rail.index('id="older-runs"'), rail.index("old-f"))
        self.assertIn("idle · as of", page)

    def test_should_say_delivered_and_failed_in_plain_words(self):
        self.assertIn("delivered", board_view.chip("dest"))
        self.assertIn("failed", board_view.chip("bad"))

    def test_should_date_an_escalation_by_when_it_escalated(self):
        t, work = self.now - 9000, self.state / "work" / "20261222T100000-1"
        work.mkdir(parents=True)
        (work / "escalation.md").write_text("x")
        journal(self.state, work.name, [("task_start", t, {"feature": "f", "n": 3, "work": str(work)}), ("escalated", t + 7200, {"reason": "red"})])
        page = board_view.render(board_model.collect(self.state, self.now))
        self.assertIn("escalated " + time.strftime("%d %b %H:%M", time.localtime(t + 7200)), page)

    @unittest.skipIf(board_journey.HOMES.search(tempfile.gettempdir()), "TMPDIR is under a home folder, read as ~ by design")
    def test_should_show_the_waiting_cards_work_path_from_the_state_dir_outside_home(self):  # a scratch state, not under ~
        t, work = self.now - 900, self.state / "work" / "20261222T100000-1"
        work.mkdir(parents=True)
        (work / "escalation.md").write_text("x")
        journal(self.state, work.name, [("task_start", t, {"feature": "f", "n": 3, "work": str(work)}), ("escalated", t + 60, {"reason": "red"})])
        with mock.patch.dict(os.environ, {"HOME": "/nonexistent-home"}):
            page = board_view.render(board.model(self.state, self.now))
        self.assertIn("<code>work/20261222T100000-1/escalation.md</code>", page)
        self.assertNotIn(str(self.state) + "/", page)

    def test_should_read_home_as_a_tilde_in_the_waiting_cards_work_path(self):  # screenshots of the page get published
        t, work = self.now - 900, self.state / ".specter-run" / "work" / "20261222T100000-1"
        work.mkdir(parents=True)
        (work / "escalation.md").write_text("x")
        journal(self.state, work.name, [("task_start", t, {"feature": "f", "n": 3, "work": str(work)}), ("escalated", t + 60, {"reason": "red"})])
        with mock.patch.dict(os.environ, {"HOME": str(self.state)}):
            page = board_view.render(board_model.collect(self.state, self.now))
        self.assertIn("<code>~/.specter-run/work/20261222T100000-1/escalation.md</code>", page)
        self.assertNotIn(str(self.state) + "/", page)

    def test_should_mark_a_quiet_followed_run_and_list_every_live_run(self):
        crt.Health.live_run(self, 1200)
        other = f"{stamp(self.now - 1)}-{self.me.split('-')[1]}"
        journal(self.state, other, [("task_start", self.now - 30, {"feature": "g", "n": 2}), ("dispatch", self.now - 30, {"role": "inspector"})])
        snap = board_live.health(crt.Health.fake_docker(self))
        page, _ = board_live.page(self.state, self.now, snap, "tok", self.me)
        self.assertIn("Build: the Builder is working", page)
        self.assertIn("quiet: no journal line or agent output for 10 minutes", page)
        rail = page[page.index('id="loose"'):]
        self.assertIn("now · Pass list", rail)  # the other live run, one click away
        self.assertNotIn("quiet:", board_live.page(self.state, self.now, snap, "tok", other)[0])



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
        b["loose_esc"] = b["runs"]  # draw the chip, settled or not
        self.assertIn("escalated " + time.strftime("%d %b %H:%M", time.localtime(self.now - 3595)), board_view.render(b))


class ProjectBoard(crt.Tmp):
    """REQ-V370-09: the project board's fold says what it is, and the explainer says it only when a queue is configured."""

    def page(self, queue):
        b = board_model.collect(self.state, self.now)
        if queue:
            it = {"number": 1, "title": "t", "url": "https://github.com/o/r/issues/1", "prs": [], "milestone": None}
            items = [{**it, "status": s} for s in ("Backlog", "In progress", "Done")]
            b.update(board_queue.parts({"owner": "o", "project": 6, "fetched": self.now, "total": None, "items": items}, False))
        return board_view.render(b)

    def test_should_explain_the_project_board_only_when_one_is_configured(self):
        self.assertNotIn("<dt>Project board</dt>", self.page(False))
        page = self.page(True)
        dd = page[page.index("<dt>Project board</dt>"):].split("</dd>")[0]
        for words in ("not Done", "specter:pick", "board --refresh-queue"):
            self.assertIn(words, dd)

    def test_should_name_the_fold_the_project_board_with_its_open_items(self):
        self.assertIn("<summary>Project board (2 open items)</summary>", self.page(True))


class PreStart(crt.Tmp):
    """REQ-V370-10: a journal from before its task started is never a failed run: it waits with its reason, or leaves the rail."""
    RID = "20261222T100000-1"

    def held(self, rid, t, brief="# Escalation: f task 3\n\n## What happened\n", row=9):
        if brief is not None:
            (self.state / "work" / rid).mkdir(parents=True)
            (self.state / "work" / rid / "escalation.md").write_text(brief)
        journal(self.state, rid, [("reconciled", t, {"row": row, "act": "halt", "reason": f"row {row} says no"}),
                                  ("escalated", t + 1, {"reason": f"row {row} says no", "category": "decision needed"})])

    def board(self):
        b = board_model.collect(self.state, self.now)
        return b, board_view.render(b)

    def test_should_wait_on_you_under_its_task_and_leave_the_runs(self):
        self.held(self.RID, self.now - 600)
        b, page = self.board()
        self.assertEqual(b["runs"], [])
        self.assertEqual([(r["feature"], r["n"], r["reason"]) for r in b["escalations"]], [("f", 3, "row 9 says no")])
        item = page[page.index('<article class="esc">'):].split("</article>")[0]
        self.assertIn("f · task 3 · before the task started", item)
        self.assertIn("waiting for a human", item)
        self.assertNotIn("failed", item)  # the legend says the word; the item must not
        for wrong in ("reconcile halt", "? · task ?"):
            self.assertNotIn(wrong, page)

    def test_should_leave_the_rail_with_nothing_to_show(self):
        self.held(self.RID, self.now - 600, brief=None)  # no brief: an old journal, or one resume wrote before escalate kept one
        journal(self.state, "20261222T100100-1", [("escalated", self.now - 500, {"reason": "egress proxy did not start"})])
        journal(self.state, "20261222T100200-1", [])  # an empty file
        b, page = self.board()
        self.assertEqual((b["runs"], b["escalations"], b["runs_today"]), ([], [], []))
        self.assertIn("No runs yet.", page)

    def test_should_keep_an_unreadable_journal_visible(self):
        p = journal(self.state, self.RID, [])
        p.write_text("not json\n{torn\n")
        b, _ = self.board()
        self.assertEqual([r["outcome"] for r in b["runs"]], ["unreadable"])

    def test_should_keep_a_run_that_is_still_starting_in_the_rail(self):
        journal(self.state, self.me, [("reconciled", self.now - 5, {"row": 1, "act": "fresh", "reason": "no run yet"})])
        self.assertEqual([r["live"] for r in self.board()[0]["runs"]], [True])

    def test_should_show_one_wait_per_task_and_settle_on_its_next_real_run(self):
        crt.Waiting.esc(self, "20261222T090000-1", self.now - 7200)  # the escalation whose label holds f/3
        self.held(self.RID, self.now - 600, row=2)
        self.held("20261222T100500-1", self.now - 300, row=2)
        self.assertEqual([r["id"] for r in self.board()[0]["escalations"]], ["20261222T090000-1"])  # a held retry repeats the first
        journal(self.state, "20261222T110000-1", [("task_start", self.now - 60, {"feature": "f", "n": 3}), ("pushed", self.now - 9, {})])
        b, _ = self.board()
        self.assertEqual((b["escalations"], [r["id"] for r in b["runs"]]), ([], ["20261222T110000-1", "20261222T090000-1"]))

    def test_should_still_ask_a_new_question_behind_an_older_escalation(self):  # row 9: a branch to delete, not the first one's hold
        crt.Waiting.esc(self, "20261222T090000-1", self.now - 7200)
        self.held(self.RID, self.now - 600, row=9)
        self.assertEqual([r["id"] for r in self.board()[0]["escalations"]], [self.RID, "20261222T090000-1"])


class AcrossZones(unittest.TestCase):
    """#825: a start time recorded by a run under one TZ matches the board's read under another: ps runs in one fixed zone."""

    @unittest.skipIf(shutil.which("ps") is None, "no ps: the start time is not compared")
    def test_should_read_a_run_live_when_it_recorded_its_start_under_another_tz(self):
        try:
            with mock.patch.dict(os.environ, {"TZ": "XST+12"}):  # POSIX: 12 hours west of UTC, no tzdata needed
                time.tzset()
                recorded = resume.proc_start(os.getpid())
        finally:
            time.tzset()
        crt.board_proc._STARTED.clear()
        self.assertIs(crt.board_proc.alive(f"{stamp(time.time())}-{os.getpid()}", recorded), True, recorded)


if __name__ == "__main__":
    unittest.main()
