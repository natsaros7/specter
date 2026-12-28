"""The ready rule (section batch, v490 task 1): `after: none` names no prerequisite, so the task is ready while open whatever
lower-numbered tasks are open, and resume checks no prerequisite for it; any other word stays unreadable. Pure: no run, no git.
Run: python3 ready_test.py"""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import core  # noqa: E402
import resume  # noqa: E402

TASKS = "- [ ] 1 a — [REQ-F-01]\n- [ ] 2 b · after: none — [REQ-F-01]\n- [ ] 3 c — [REQ-F-01]\n- [ ] 4 d · after: nothing — [REQ-F-01]\n"


class Plat:
    """Records each prs() call; every task branch has one open PR and none merged."""
    def __init__(self):
        self.calls = []

    def prs(self, fields, *args):
        self.calls.append(args)
        return [{"state": "OPEN", "number": 12}]


class ReadyTest(unittest.TestCase):
    def test_should_ready_a_task_with_after_none_while_a_lower_task_is_open(self):
        self.assertEqual(core.ready_tasks(TASKS), [1, 2])

    def test_should_keep_a_ticked_after_none_task_out_and_an_unreadable_word_never_ready(self):
        self.assertEqual(core.ready_tasks(TASKS.replace("- [ ] 2", "- [x] 2").replace("- [ ] 1", "- [x] 1")), [3])
        for word in ("nothing", "nonesuch", "None"):  # no open lower task: only the unreadable word can keep it back (#925 review)
            self.assertEqual(core.ready_tasks(f"- [x] 1 a — [REQ-F-01]\n- [ ] 2 b · after: {word} — [REQ-F-01]\n"), [], word)

    def test_should_check_no_prerequisite_of_an_after_none_task(self):
        p = Plat()
        self.assertEqual(resume.unmerged(p, "f", 2, "- [x] 1 a\n- [ ] 2 b · after: none\n"), [])
        self.assertEqual(p.calls, [])

    def test_should_still_check_every_lower_task_without_after(self):  # the control: today's rule for a task with no after:
        self.assertEqual(resume.unmerged(Plat(), "f", 2, "- [x] 1 a\n- [ ] 2 b\n"), [(1, 12)])


if __name__ == "__main__":
    unittest.main()
