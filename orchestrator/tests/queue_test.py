"""The queue goes past a story that waits on the maintainer: a pick whose stage is `waiting: ...` (spec approval, a decision task, the
story PR's review) no longer keeps the picks behind it queued. Fakes only: no platform, no agent. Run: python3 queue_test.py"""
import contextlib
import io
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import organize  # noqa: E402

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
        return st, WAITS.get(st, "the task loop runs the next ready task")

    def save(self, s):
        pass

    def story_pr(self, s, f):
        self.did.append(("story_pr", s.n))

    def story_end(self, s, f):
        self.did.append(("story_end", s.n))

    def run_tasks(self, s, f):
        self.did.append(("tasks", s.n))
        return 4

    def go(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            return self.run(), out.getvalue().splitlines()

    def picks(self):
        """(issue, why) rows of the pass's last up_next line."""
        last = [c.kwargs["picks"] for c in self.journal.write.call_args_list if c.args == ("up_next",)][-1]
        return [(p["issue"], p["why"]) for p in last]


class QueueTest(unittest.TestCase):
    def test_should_carry_the_next_pick_when_the_oldest_waits_on_the_maintainer(self):
        for st in WAITS:
            line = Line({1: st, 2: "tasks", 3: "tasks"})
            rc, out = line.go()
            self.assertEqual((rc, ("tasks", 2) in line.did, ("tasks", 1) in line.did, ("tasks", 3) in line.did), (4, True, False, False), (st, out))
            self.assertEqual(line.picks(), [(1, "waiting"), (2, "next"), (3, "queued")], st)
            self.assertEqual([l.split(":")[0] for l in out], ["story #1", "story #2"], out)  # the driver reads the last story line

    def test_should_still_take_a_waiting_storys_own_step_before_going_on(self):
        line = Line({1: "decision", 2: "review", 3: "tasks"})
        line.go()
        self.assertEqual(line.did, [("story_pr", 1), ("comment", 1), ("story_end", 2), ("story_pr", 3), ("tasks", 3)])

    def test_should_exit_0_and_say_so_when_every_pick_waits(self):
        line = Line({1: "spec-review", 2: "review"})
        rc, out = line.go()
        self.assertEqual((rc, line.picks()), (0, [(1, "waiting"), (2, "waiting")]))
        self.assertIn("the rest waits", out[-1])

    def test_should_give_each_story_its_own_budget_not_the_sum(self):
        line = Line({1: "spec-review", 2: "review", 3: "tasks"}, cfg={"story_usd": 5})
        line.go()
        self.assertEqual(line.budgets, {1: 5, 2: 5, 3: 5})

    def test_should_walk_on_without_a_step_when_dry_run(self):
        line = Line({1: "spec-review", 2: "tasks"}, dry=True)
        rc, out = line.go()
        self.assertEqual((rc, line.did, len(out)), (0, [], 2), out)

    def test_should_carry_the_oldest_pick_as_before_when_it_does_not_wait(self):
        line = Line({1: "tasks", 2: "spec-review"})
        rc, _ = line.go()
        self.assertEqual((rc, line.did, line.picks()), (4, [("story_pr", 1), ("tasks", 1)], [(1, "next"), (2, "queued")]))


if __name__ == "__main__":
    unittest.main()
