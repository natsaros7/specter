"""resume: Resume.decide over a dict-backed fake platform (design.md Slice 2 rows, o17), history, last_run and unmerged. Pure: no
task run, no gh, no journal but the temp files these cases write. Run: python3 resume_test.py"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import platform_gh  # noqa: E402
import resume  # noqa: E402
from halt import Halt  # noqa: E402

BOT, HEAD, OLD = "specter-bot", "a" * 40, "b" * 40
ESC = [{"name": resume.ESCALATED}]


class Journal:
    def __init__(self, root):
        self.root, self.path = Path(root), Path(root) / "journal" / "now.jsonl"


class FakePlat:
    """The platform calls Resume makes, answered from dicts."""
    bot, maintainers, repo = BOT, ["alice", "carol"], "o/r"

    def __init__(self, root, sha=None, prs=(), issues=(), events=None, comments=()):
        self.journal, self.sha, self.pr_rows, self.issues, self.ev, self.comments = Journal(root), sha, list(prs), list(issues), events or {}, list(comments)

    def check(self):
        pass

    def remote_sha(self, ref):
        return self.sha

    def prs(self, fields, *args):
        return self.pr_rows

    def find_issue(self, label, obj, key, tail=""):
        return next((i for i in self.issues if (i.get("label") == label or label is None) and i.get("obj", "escalation") == obj), None)

    def find_comment(self, number, obj, key):
        return next(iter(self.comments), None)

    def events(self, number):
        return self.ev.get(number, [])

    login = staticmethod(platform_gh.Platform.login)  # the real bot rule, on this fake's `bot`
    is_our_bot = platform_gh.Platform.is_our_bot


def mark(head, task="f/1"):
    return f"x\n<!-- specter:bot obj=pr task={task} head={head} -->\n"


def pr(head=HEAD, state="OPEN", labels=(), author=None, body=None, created="2026-01-02T00:00:00Z", number=7):
    return {"number": number, "state": state, "headRefOid": head, "labels": list(labels), "createdAt": created,
            "author": author or {"login": "app/" + BOT, "is_bot": True}, "body": mark(head) if body is None else body, "url": "u"}


def actor(login, kind="User", at="2026-01-03T00:00:00Z", event="closed", label=None):
    e = {"event": event, "actor": {"login": login, "type": kind}, "created_at": at}
    return {**e, "label": {"name": label}} if label else e


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def journal(self, *lines, name="run-1"):
        """An earlier run's journal: events of task f/1."""
        p = self.root / "journal" / f"{name}.jsonl"
        p.parent.mkdir(exist_ok=True)
        base = {"feature": "f", "n": 1, "repo": "o/r"}
        with open(p, "a") as f:
            for ev, extra in lines:
                f.write(json.dumps({**base, "event": ev, "ts": extra.get("ts", "2026-01-01T00:00:00Z"), **extra}) + "\n")

    def decide(self, **kw):
        return resume.Resume(FakePlat(self.root, **kw), "f", 1, "orch/f/task-1").decide()

    def push(self, head=HEAD, name="run-1", end=()):
        self.journal(("task_start", {}), ("pushed", {"head": head}), *end, name=name)


class RowsTest(Case):
    def test_should_hold_for_a_human_when_our_pr_carries_the_escalated_label(self):  # row 2
        d = self.decide(prs=[pr(labels=ESC)], sha=HEAD)
        self.assertEqual((d["row"], d["act"], d["kind"]), (2, "halt", "decision"))

    def test_should_hold_when_an_issue_carries_the_escalated_label(self):  # row 2, no PR
        d = self.decide(issues=[{"label": resume.ESCALATED}])
        self.assertEqual((d["row"], d["act"]), (2, "halt"))

    def test_should_repost_when_the_last_run_escalated_and_its_item_is_missing(self):  # row 13
        self.journal(("task_start", {}), ("escalated", {}))
        d = self.decide(prs=[pr(labels=ESC)], sha=HEAD)
        self.assertEqual((d["row"], d["act"]), (13, "post"))

    def test_should_start_fresh_when_nothing_ever_ran(self):  # row 15
        self.assertEqual(self.decide()["row"], 15)

    def test_should_start_fresh_when_the_last_run_was_stopped(self):
        self.journal(("task_start", {}), ("stopped", {}))
        self.assertEqual(self.decide()["row"], 15)

    def test_should_create_the_pr_when_the_branch_is_at_a_journaled_push(self):  # row 3
        self.push()
        d = self.decide(sha=HEAD)
        self.assertEqual((d["row"], d["act"], d["push"][1]["head"]), (3, "create_pr", HEAD))

    def test_should_halt_unexpected_when_the_branch_is_at_an_unexplained_head(self):  # row 10
        self.push()
        self.assertEqual((self.decide(sha=OLD)["row"], self.decide(sha=OLD)["kind"]), (10, "unexpected"))

    def test_should_halt_unexpected_when_the_branch_was_pushed_and_is_gone(self):  # row 10
        self.push()
        self.assertEqual(self.decide()["row"], 10)

    def test_should_halt_unexpected_when_two_prs_match_since_the_reset(self):  # row 10
        self.push()
        self.assertEqual(self.decide(sha=HEAD, prs=[pr(), pr(number=8)])["row"], 10)

    def test_should_ignore_a_pr_from_before_the_last_reset_when_its_head_was_never_pushed(self):  # guard resume.py:131, o17 e
        self.journal(("task_start", {}), ("reset", {"row": 8, "ts": "2026-01-05T00:00:00Z"}))
        d = self.decide(prs=[pr(created="2026-01-02T00:00:00Z")])
        self.assertEqual(d["row"], 15)

    def test_should_halt_unexpected_when_the_pr_is_not_the_bots(self):  # row 10
        d = self.decide(prs=[pr(author={"login": "mallory", "is_bot": False})], sha=HEAD)
        self.assertEqual((d["row"], d["kind"]), (10, "unexpected"))

    def test_should_halt_unexpected_when_the_marker_names_another_head(self):
        self.assertEqual(self.decide(prs=[pr(body=mark(OLD))], sha=HEAD)["row"], 10)

    def test_should_exit_when_the_pr_is_merged(self):  # row 7
        self.assertEqual(self.decide(prs=[pr(state="MERGED")])["row"], 7)

    def test_should_hold_when_the_pr_is_closed_and_the_branch_remains(self):  # row 9
        self.assertEqual(self.decide(prs=[pr(state="CLOSED")], sha=HEAD)["row"], 9)

    def test_should_reset_when_a_maintainer_closed_the_pr_and_deleted_the_branch(self):  # row 8
        ev = {7: [actor("alice"), actor("alice", event="head_ref_deleted")]}
        self.assertEqual(self.decide(prs=[pr(state="CLOSED")], events=ev)["row"], 8)

    def test_should_halt_when_the_close_was_not_a_maintainers(self):  # row 8a
        ev = {7: [actor("mallory"), actor("alice", event="head_ref_deleted")]}
        d = self.decide(prs=[pr(state="CLOSED")], events=ev)
        self.assertEqual((d["row"], d["act"]), ("8a", "halt"))

    def test_should_require_a_maintainer_to_clear_the_label_when_the_closed_pr_carried_it(self):  # row 8a
        ev = {7: [actor("alice"), actor("alice", event="head_ref_deleted"), actor("alice", event="labeled", label=resume.ESCALATED),
                  actor("mallory", event="unlabeled", label=resume.ESCALATED)]}
        self.assertEqual(self.decide(prs=[pr(state="CLOSED")], events=ev)["row"], "8a")

    DEL = actor("alice", event="head_ref_deleted")

    def test_should_halt_when_the_bot_deleted_the_branch_after_a_maintainer_closed_the_pr(self):  # row 8a, o17 e-bot-deleted
        for deleter in (actor(BOT + "[bot]", "Bot", event="head_ref_deleted"), actor(BOT, "Bot", event="head_ref_deleted")):
            self.assertEqual(self.decide(prs=[pr(state="CLOSED")], events={7: [actor("alice"), deleter]})["row"], "8a")

    def test_should_halt_when_nobody_is_recorded_deleting_the_branch(self):  # row 8a, o17 e-no-delete-event
        self.assertEqual(self.decide(prs=[pr(state="CLOSED")], events={7: [actor("alice")]})["row"], "8a")

    def test_should_halt_when_the_escalation_label_was_never_cleared(self):  # row 8a, o17 e-labelled-never-cleared
        ev = {7: [actor("alice", event="labeled", label=resume.ESCALATED), actor("alice"), self.DEL]}
        self.assertEqual(self.decide(prs=[pr(state="CLOSED")], events=ev)["row"], "8a")

    def test_should_reset_when_a_maintainer_cleared_the_label_closed_the_pr_and_deleted_the_branch(self):  # row 8, o17 e-label-cleared-by-maintainer
        ev = {7: [actor("alice", event="labeled", label=resume.ESCALATED), actor("alice", event="unlabeled", label=resume.ESCALATED),
                  actor("alice"), self.DEL]}
        self.assertEqual(self.decide(prs=[pr(state="CLOSED")], events=ev)["row"], 8)

    def test_should_reset_when_a_maintainer_closed_the_pr_beside_a_factory_defect_filing(self):  # row 8, REQ-V280-04
        defect = {"label": "specter:follow-up", "obj": "defect"}  # Escalate.publish's filing: its own marker, never row 2's
        ev = {7: [actor("alice"), self.DEL]}
        self.assertEqual(self.decide(prs=[pr(state="CLOSED")], events=ev, issues=[defect])["row"], 8)

    def test_should_follow_the_newest_event_when_a_pr_was_closed_twice(self):  # resume.latest, o33d
        ok = {7: [actor("mallory", at="2026-01-03T00:00:00Z"), actor("alice", at="2026-01-04T00:00:00Z"), self.DEL]}
        bad = {7: [actor("alice", at="2026-01-03T00:00:00Z"), actor("mallory", at="2026-01-04T00:00:00Z"), self.DEL]}
        self.assertEqual((self.decide(prs=[pr(state="CLOSED")], events=ok)["row"], self.decide(prs=[pr(state="CLOSED")], events=bad)["row"]), (8, "8a"))

    def test_should_hold_for_a_human_when_a_closed_pr_still_carries_the_escalated_label(self):  # row 2, o17 h-pr
        d = self.decide(prs=[pr(state="CLOSED", labels=ESC)])
        self.assertEqual((d["row"], d["kind"]), (2, "decision"))

    def test_should_halt_with_the_safety_net_when_a_run_pushed_nothing_yet_opened_a_pr(self):  # row last, o17 i-interrupted-after-pr-opened
        self.journal(("task_start", {}), ("pr_opened", {}))
        d = self.decide()
        self.assertEqual((d["row"], d["kind"]), ("last", "unexpected"))

    def test_should_halt_unexpected_when_an_open_pr_has_no_journal_here(self):  # row 5
        self.assertEqual(self.decide(prs=[pr()], sha=HEAD)["row"], 5)

    def test_should_adopt_when_the_pr_exists_and_the_journal_lost_its_write(self):  # row 4
        self.push()
        self.assertEqual(self.decide(prs=[pr()], sha=HEAD)["row"], 4)

    def test_should_exit_when_the_pr_is_open_and_adopted(self):  # row 6
        self.push(end=[("pr_opened", {})])
        self.assertEqual(self.decide(prs=[pr()], sha=HEAD)["row"], 6)

    def test_should_halt_unexpected_when_the_open_pr_head_matches_no_push(self):  # row 10
        self.journal(("task_start", {}), ("pushed", {"head": OLD}))
        self.assertEqual(self.decide(prs=[pr()], sha=HEAD)["row"], 10)

    def test_should_report_a_live_run_when_its_process_start_matches(self):  # row 11
        self.journal(("task_start", {"pid": 4242, "lstart": "Mon Jan  1 00:00:00 2026"}))
        with mock.patch.object(resume, "proc_start", return_value="Mon Jan  1 00:00:00 2026"):
            self.assertEqual(self.decide()["row"], 11)

    def test_should_reset_when_an_earlier_run_died_before_the_push(self):  # row 12a (#785)
        self.journal(("task_start", {"pid": 4242, "lstart": "Mon Jan  1 00:00:00 2026"}), ("dispatch", {"round": 2}))
        for now in ("", "Tue Jan  2 00:00:00 2026"):  # the process gone, or its PID now another process's
            with mock.patch.object(resume, "proc_start", return_value=now):
                d = self.decide()
            self.assertEqual((d["row"], d["act"], d["cause"], d["run"]), ("12a", "reset", "environment", "run-1"), now)
            self.assertIn("round 2", d["msg"])

    def test_should_halt_unexpected_when_the_dead_run_recorded_no_start_time(self):  # row 12: gone cannot be proved
        self.journal(("task_start", {"pid": 4242}), ("dispatch", {"round": 2}))
        with mock.patch.object(resume, "proc_start", return_value=""):
            d = self.decide()
        self.assertEqual((d["row"], d["kind"], d["cause"]), (12, "unexpected", "environment"))
        self.assertIn("round 2", d["msg"])

    def test_should_halt_unexpected_when_ps_cannot_answer(self):  # row 12: a ps error or timeout proves nothing (review note, #785)
        self.journal(("task_start", {"pid": 4242, "lstart": "Mon Jan  1 00:00:00 2026"}))
        with mock.patch.object(resume, "proc_start", return_value=None):
            self.assertEqual(self.decide()["row"], 12)

    def test_should_tell_a_failed_ps_from_a_gone_process(self):
        with mock.patch.object(resume.subprocess, "run", side_effect=resume.subprocess.TimeoutExpired("ps", 10)):
            self.assertIsNone(resume.proc_start(1))
        with mock.patch.object(resume.subprocess, "run", side_effect=OSError("no ps")):
            self.assertIsNone(resume.proc_start(1))
        for out, err, rc, want in (("\n", "", 1, ""), ("", "ps: bad pid\n", 1, None), ("", "", 2, None), ("", "", -9, None), ("Mon\n", "", 0, "Mon")):
            with mock.patch.object(resume.subprocess, "run", return_value=SimpleNamespace(stdout=out, stderr=err, returncode=rc)):
                self.assertEqual(resume.proc_start(1), want, (out, err, rc))  # "" only as a dead PID answers: exit 1, nothing printed

    def test_should_keep_the_hold_when_the_dead_run_pushed(self):  # rows 3 and 10 come first: a push is never reset
        self.journal(("task_start", {"pid": 4242, "lstart": "x"}), ("pushed", {"head": HEAD}))
        with mock.patch.object(resume, "proc_start", return_value=""):
            self.assertEqual(self.decide(sha=HEAD)["row"], 3)
            self.assertEqual(self.decide()["row"], 10)

    def test_should_reset_when_a_maintainer_cleared_the_escalation_label(self):  # row 14
        self.journal(("task_start", {}), ("escalated", {}))
        item = {"number": 9, "label": None}
        d = self.decide(issues=[item], events={9: [actor("alice", event="unlabeled", label=resume.ESCALATED)]})
        self.assertEqual(d["row"], 14)

    def test_should_halt_when_someone_else_cleared_the_escalation_label(self):  # row 14a
        self.journal(("task_start", {}), ("escalated", {}))
        d = self.decide(issues=[{"number": 9, "label": None}], events={9: [actor("mallory", event="unlabeled", label=resume.ESCALATED)]})
        self.assertEqual(d["row"], "14a")

    def test_should_repost_when_the_escalated_run_has_no_item_on_the_platform(self):  # row 13
        self.journal(("task_start", {}), ("escalated", {"category": "gate"}))
        d = self.decide()
        self.assertEqual((d["row"], d["category"]), (13, "gate"))


class CauseTest(Case):
    """[REQ-V280-02] A held row carries its cause, and resume() raises with it: a rerun of a held task keeps its reason."""
    def rerun(self, **kw):
        run = SimpleNamespace(plat=FakePlat(self.root, **kw), feature="f", n=1, branch="orch/f/task-1", journal=SimpleNamespace(write=lambda *a, **k: None))
        with self.assertRaises(Halt) as h:
            resume.resume(run)
        return h.exception

    def test_should_halt_decision_with_cause_correct_stop_on_a_rerun_under_row_2_and_row_9(self):
        for kw in ({"prs": [pr(labels=ESC)], "sha": HEAD}, {"prs": [pr(state="CLOSED")], "sha": HEAD}):
            h = self.rerun(**kw)
            self.assertEqual((h.kind, h.cause), ("decision", "correct stop"), kw)

    def test_should_give_an_interrupted_run_environment_and_an_outsiders_clear_correct_stop(self):  # rows 12, 8a, 14a
        self.journal(("task_start", {"pid": 4242}))
        with mock.patch.object(resume, "proc_start", return_value=""):
            self.assertEqual(self.decide()["cause"], "environment")
        self.assertEqual(self.decide(prs=[pr(state="CLOSED")], events={7: [actor("mallory")]})["cause"], "correct stop")
        self.journal(("escalated", {}))
        d = self.decide(issues=[{"number": 9, "label": None}], events={9: [actor("mallory", event="unlabeled", label=resume.ESCALATED)]})
        self.assertEqual((d["row"], d["cause"]), ("14a", "correct stop"))

    def test_should_leave_other_unexpected_rows_to_the_kinds_factory_defect(self):  # row 10
        h = self.rerun(sha=OLD)
        self.assertEqual((h.kind, h.cause), ("unexpected", "factory defect"))

    def test_should_carry_the_escalated_lines_cause_on_the_repost_row(self):  # row 13
        self.journal(("task_start", {}), ("escalated", {"category": "gate", "cause": "factory defect"}))
        self.assertEqual(self.decide()["cause"], "factory defect")


class AutoResetTest(Case):
    """#785: resume() acts on row 12a: one reset line naming the dead run, a note for the run's plan row, and no maintainer reset."""
    def test_should_journal_the_reset_and_start_fresh_without_lifting_the_release_bound(self):
        self.journal(("task_start", {"pid": 4242, "lstart": "x"}), ("dispatch", {"round": 1}))
        lines = []
        run = SimpleNamespace(plat=FakePlat(self.root), feature="f", n=1, branch="orch/f/task-1", reset_row=None, reset_note="",
                              journal=SimpleNamespace(write=lambda ev, **k: lines.append((ev, k))))
        with mock.patch.object(resume, "proc_start", return_value=""):
            self.assertIsNone(resume.resume(run))
        reset = [k for ev, k in lines if ev == "reset"]
        self.assertEqual(reset, [{"feature": "f", "n": 1, "repo": "o/r", "row": "12a", "cause": "environment", "run": "run-1"}])
        self.assertIsNone(run.reset_row)  # route.py#released_once: only a maintainer's reset lifts the bound
        self.assertIn("run-1", run.reset_note)

    def test_should_keep_the_release_row_past_an_automatic_reset(self):  # REQ-V180-07 holds across an interrupted run
        self.journal(("task_start", {}), ("reset", {"row": "release", "ts": "T1"}), name="a")
        self.journal(("task_start", {"pid": 1, "lstart": "x"}), name="b")
        self.journal(("reset", {"row": "12a", "ts": "T2"}), name="c")
        evs, since, _, line = resume.history(Journal(self.root), "f", 1, "o/r")
        self.assertEqual((evs, since, line["row"]), ([], "T2", "release"))


class HumanTest(Case):
    def human(self, e, plat=None):
        return resume.Resume(plat or FakePlat(self.root), "f", 1, "b").human(e)

    def test_should_be_human_when_a_listed_maintainer_acts(self):
        self.assertTrue(self.human(actor("alice")))

    def test_should_not_be_human_when_the_actor_is_not_listed(self):  # guard resume.py:103, o17 e
        self.assertFalse(self.human(actor("mallory")))

    def test_should_not_be_human_when_the_event_or_actor_is_missing(self):
        for e in (None, {}, {"actor": None}, {"actor": {}}):
            self.assertFalse(self.human(e))

    def test_should_not_be_human_when_a_listed_maintainer_is_the_bot(self):  # guard resume.py:105, o17 e
        p = FakePlat(self.root)
        p.maintainers = ["alice", BOT + "[bot]"]
        self.assertFalse(self.human(actor(BOT + "[bot]", "Bot"), p))

    def test_should_not_be_human_when_a_listed_bot_account_has_another_login(self):  # REQ-V255-24: a Bot-type actor is never a human
        p = FakePlat(self.root)
        p.maintainers = ["alice", "other-app[bot]"]
        self.assertFalse(self.human(actor("other-app[bot]", "Bot"), p))

    def test_should_not_be_human_when_a_listed_user_is_named_like_the_bot(self):
        p = FakePlat(self.root)
        p.maintainers = ["alice", BOT]
        self.assertFalse(self.human(actor(BOT, "User"), p))


class HistoryTest(Case):
    def test_should_read_events_since_the_last_reset_when_journals_name_the_task(self):
        self.journal(("task_start", {}), ("reset", {"row": "board", "run": "a", "sha256": "d", "ts": "T1"}), ("task_start", {}), name="a")
        evs, since, seen, line = resume.history(Journal(self.root), "f", 1, "o/r")  # the line, with the Board's run and digest (v480)
        self.assertEqual(([e["event"] for _, e in evs], since, seen, line["row"], line["run"], line["sha256"]), (["task_start"], "T1", True, "board", "a", "d"))

    def test_should_skip_the_current_run_and_other_tasks_and_torn_lines(self):
        self.journal(("task_start", {}), name="now")
        (self.root / "journal" / "b.jsonl").write_text('{"event": "task_start", "feature": "g", "n": 1, "repo": "o/r"}\n{torn\n')
        self.assertEqual(resume.history(Journal(self.root), "f", 1, "o/r"), ([], "", False, None))

    def test_should_name_the_end_of_the_last_run(self):
        for names, want in ((["task_start", "pushed", "escalated"], "escalated"), (["task_start", "pushed"], "pushed"), (["task_start"], "open"), ([], "none")):
            evs = [("r", {"event": n}) for n in names]
            self.assertEqual(resume.last_run(evs)[0], want)


class UnmergedTest(Case):
    TASKS = "- [x] 1 a\n- [ ] 2 b · after: 1\n"

    def prs(self, rows):
        p = FakePlat(self.root)
        p.prs = lambda fields, *a: rows
        return p

    def test_should_name_a_prerequisite_whose_task_pr_is_open_and_unmerged(self):  # guard resume.py:212, o17 j
        self.assertEqual(resume.unmerged(self.prs([{"state": "OPEN", "number": 12}]), "f", 2, self.TASKS), [(1, 12)])

    def test_should_count_the_tick_when_a_merged_pr_exists_or_no_pr_does(self):
        self.assertEqual(resume.unmerged(self.prs([{"state": "OPEN", "number": 12}, {"state": "MERGED", "number": 11}]), "f", 2, self.TASKS), [])
        self.assertEqual(resume.unmerged(self.prs([]), "f", 2, self.TASKS), [])

    def test_should_name_the_open_pr_when_a_closed_pr_sits_beside_it(self):  # guard resume.py:212, o17 j "CLOSED OPEN"
        self.assertEqual(resume.unmerged(self.prs([{"state": "CLOSED", "number": 11}, {"state": "OPEN", "number": 12}]), "f", 2, self.TASKS), [(1, 12)])

    def test_should_count_the_tick_when_the_only_pr_was_closed_unmerged(self):  # #407: a ported task PR of a scratch copy
        self.assertEqual(resume.unmerged(self.prs([{"state": "CLOSED", "number": 12}]), "f", 2, self.TASKS), [])


class EventsTest(unittest.TestCase):
    def test_should_return_events_oldest_first_when_the_pages_arrive_out_of_order(self):  # guard platform_gh.py:174, o17 e
        plat = platform_gh.Platform.__new__(platform_gh.Platform)
        plat._list = lambda path: [{"id": 2, "created_at": "2026-01-02"}, {"id": 1, "created_at": "2026-01-01"}, {"id": 3}]
        self.assertEqual([e["id"] for e in plat.events(5)], [3, 1, 2])


if __name__ == "__main__":
    unittest.main()
