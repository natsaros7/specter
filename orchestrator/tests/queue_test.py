"""The queue goes past a story only the maintainer can move (spec approval, a decision task, the story PR's review, a closed spec
PR): its pass ends with `next-pick: --past <issues>` and the driver's next pass carries the pick after it, so each story keeps its
own pass and journal. Fakes only: no platform, no agent. Run: python3 queue_test.py"""
import contextlib
import io
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests/live/factory"))
import line as driver  # noqa: E402
import organize  # noqa: E402
import pick_order  # noqa: E402

WAITS = {"spec-review": "waiting: spec approval", "decision": "waiting: decision task 2", "review": "waiting: final review"}


def issue(n):
    return {"number": n, "title": f"story {n}", "body": ""}


class Line(organize.Organizer):
    """run() over picks given as {issue number: stage}; every platform read and every step is a recorded fake."""
    def __init__(self, stages, dry=False, cfg=None):
        self.stages, self.dry, self.cfg, self.did, self.budgets = stages, dry, dict(cfg or {}), [], {}
        self.plat = SimpleNamespace(repo="o/r", missing_labels=lambda names: [], check=lambda: None, issue=None,
                                    post_comment=lambda *a: self.did.append(("comment", a[0])), find_comment=lambda *a: None)
        self.journal = mock.Mock()

    def preflight(self):
        pass

    def picked(self):
        return [(f"2026-12-0{n}T00:00:00Z", issue(n), []) for n in sorted(self.stages)]

    def held(self, i, ev):
        return False

    def marker(self, n):
        return None, {"feature": f"f{n}"}

    def card_guarded(self, i):
        return False

    def stage(self, s):
        self.budgets[s.n] = self.cfg["story_usd"]
        st = self.stages[s.n]
        return st, WAITS.get(st, "pick the issue again" if st == "stopped" else "the task loop runs the next ready task")

    def save(self, s):
        pass

    def story_pr(self, s, f):
        self.did.append(("story_pr", s.n))

    def budget(self, s, f):
        pass

    def spec_step(self, s):
        self.did.append(("spec", s.n))
        return self.after_spec

    after_spec = ("spec-review", "waiting: spec approval")

    def story_end(self, s, f):
        self.did.append(("story_end", s.n))

    def run_tasks(self, s, f):
        self.did.append(("tasks", s.n))
        return 4

    def go(self, *past):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            return self.run(past), out.getvalue().splitlines()

    def picks(self):
        """(issue, why) rows of the pass's last up_next line."""
        last = [c.kwargs["picks"] for c in self.journal.write.call_args_list if c.args == ("up_next",)][-1]
        return [(p["issue"], p["why"]) for p in last]


class QueueTest(unittest.TestCase):
    def test_should_say_which_stages_only_the_maintainer_moves(self):
        for st, step in (*WAITS.items(), ("stopped", "pick the issue again")):
            self.assertTrue(pick_order.waits(st, step), st)
        for st, step in (("tasks", "the task loop runs the next ready task"), ("tasks", "waiting: no task is ready"), ("final", "waiting: GitHub checks"),
                         ("spec", "the spec station writes the spec"), ("close", "fill the story PR"), ("bar-merge", "bar-merge: #3 feature=f")):
            self.assertFalse(pick_order.waits(st, step), (st, step))

    def test_should_take_the_waiting_storys_own_step_then_name_it_for_the_driver(self):
        for st, did in (("spec-review", []), ("decision", [("story_pr", 1), ("comment", 1)]), ("review", [("story_end", 1)]), ("stopped", [("comment", 1)])):
            line = Line({1: st, 2: "tasks"})
            rc, out = line.go()
            self.assertEqual((rc, line.did, out[-1]), (0, did, "next-pick: --past 1"), st)
            self.assertEqual(line.picks(), [(1, "next"), (2, "queued")], st)  # this pass carried story 1: its journal is story 1's alone

    def test_should_name_a_story_whose_spec_this_pass_just_wrote(self):  # two fresh picks: the second must not wait for a restart
        line = Line({1: "spec", 2: "spec"})
        rc, out = line.go()
        self.assertEqual((rc, line.did, out[-1]), (0, [("spec", 1)], "next-pick: --past 1"))
        line = Line({1: "spec"})
        line.after_spec = ("spec", "the spec station writes the spec")
        self.assertFalse([l for l in line.go()[1] if l.startswith("next-pick")])

    def test_should_read_past_as_issue_numbers_only(self):
        self.assertEqual(pick_order.past_of("1,22, 3"), (1, 22))
        self.assertEqual(pick_order.past_of("²,x,,-4"), ())

    def test_should_carry_the_pick_after_the_ones_the_driver_names(self):
        line = Line({1: "spec-review", 2: "review", 3: "tasks", 4: "tasks"})
        rc, out = line.go(1)
        self.assertEqual((rc, out[-1], line.picks()), (0, "next-pick: --past 1,2", [(1, "waiting"), (2, "next"), (3, "queued"), (4, "queued")]))
        line = Line({1: "spec-review", 2: "review", 3: "tasks", 4: "tasks"})
        rc, out = line.go(1, 2)
        self.assertEqual((rc, line.did, line.picks()), (4, [("story_pr", 3), ("tasks", 3)], [(1, "waiting"), (2, "waiting"), (3, "next"), (4, "queued")]))
        self.assertEqual([l for l in out if l.startswith(("story #", "next-pick"))], ["story #3: stage tasks; next: the task loop runs the next ready task"])

    def test_should_exit_0_with_no_next_pick_line_when_every_pick_waits(self):
        line = Line({1: "spec-review", 2: "review"})
        rc, out = line.go(1, 2)
        self.assertEqual((rc, out, line.did), (0, ["organize: no story to carry (nothing picked, or every pick is passed by, held, stopped or done)"], []))

    def test_should_name_the_story_and_write_nothing_when_dry_run(self):
        line = Line({1: "decision", 2: "tasks"}, dry=True)
        rc, out = line.go()
        self.assertEqual((rc, line.did, out[-1]), (0, [], "next-pick: --past 1"))

    def test_should_carry_the_oldest_pick_as_before_when_it_does_not_wait(self):
        line = Line({1: "tasks", 2: "spec-review"})
        rc, out = line.go()
        self.assertEqual((rc, line.did, line.picks()), (4, [("story_pr", 1), ("tasks", 1)], [(1, "next"), (2, "queued")]))
        self.assertFalse([l for l in out if l.startswith("next-pick")])


class DriverTest(unittest.TestCase):
    """line.drive on a scripted organize: (exit code, stdout) per start, in order; every start's argv is kept."""
    def drive(self, *script):
        runs, script = [], list(script)

        def run(cmd, **kw):
            if cmd[0] == "organize":
                runs.append(cmd[1:])
                rc, text = script.pop(0)
                kw["stdout"].write(text)
                return SimpleNamespace(returncode=rc)
            if cmd[:3] == ["gh", "pr", "view"]:
                return SimpleNamespace(returncode=0, stdout='{"state": "OPEN", "headRefName": "orch/f/task-1", "baseRefName": "orch/f/integration"}')
            return SimpleNamespace(returncode=0)  # the merge bar
        with mock.patch.object(driver.subprocess, "run", run), mock.patch.object(driver, "check_clone", lambda *a: None), \
                contextlib.redirect_stdout(io.StringIO()):
            rc = driver.drive(["organize"], ["merge"], ["gh"], Path("."), {"platform": {"repo": "o/r"}}, Path("."), sleep=lambda s: None)
        return rc, runs

    def test_should_start_organize_again_past_the_story_it_named(self):
        rc, runs = self.drive((0, "story #1: stage spec-review; next: waiting: spec approval\nnext-pick: --past 1\n"),
                              (0, "story #2: stage review; next: waiting: final review\nnext-pick: --past 1,2\n"),
                              (0, "organize: no story to carry (the rest waits on you)\n"))
        self.assertEqual((rc, runs), (0, [[], ["--past", "1"], ["--past", "1,2"]]))

    def test_should_look_at_the_waiting_stories_again_after_a_merge(self):  # the maintainer may have approved one meanwhile
        rc, runs = self.drive((0, "next-pick: --past 1\n"), (4, "story #2: stage bar-merge; next: x\nbar-merge: #9 feature=f\n"),
                              (0, "next-pick: --past 1\n"), (1, "story #2: held\n"))
        self.assertEqual((rc, runs), (1, [[], ["--past", "1"], [], ["--past", "1"]]))

    def test_should_stop_when_organize_names_no_new_story_or_a_line_that_is_not_its_own(self):
        self.assertEqual(self.drive((0, "next-pick: --past 1\n"), (0, "next-pick: --past 1\n")), (0, [[], ["--past", "1"]]))
        self.assertEqual(self.drive((0, "next-pick: --past 1; rm -rf x\n")), (0, [[]]))
        self.assertEqual(self.drive((3, "next-pick: --past 1\n")), (3, [[]]))  # only an exit 0 goes on


if __name__ == "__main__":
    unittest.main()
