"""batch.form (section batch, v090 task 14): which ready tasks of one feature may run at once, from their Touches bullets and
tasks.md. Pure: no run, no git. Run: python3 batch_test.py"""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import batch  # noqa: E402


def tasks(*ns, gap=True):
    """tasks.md with an open checkbox line per n; gap: a wrapped continuation line under each, so no two are adjacent."""
    return "\n".join(f"- [ ] {n} task {n} · after: 1 — [REQ-F-01]" + ("\n  wrapped" if gap else "") for n in ns) + "\n"


def form(lines, max_agents=3, md=None):
    """The batch of ready tasks lines' keys (number order) with Touches lines' values (None: no bullet)."""
    return batch.form(sorted(lines), lines.get, md or tasks(*sorted(lines)), max_agents)


class Overlap(unittest.TestCase):
    PAIRS = [("`a/x.py`", "`a/x.py`"), ("`x.py`", "`a/x.py`"), ("`a/`", "`a/new.py`"),
             ("`tests/sections/*.sh`", "`tests/sections/x.sh`"), ("`a/*.py`", "`a/b/*.py`"),
             ("`features/*/requirements.md`", "`features/x/`"),
             ("`examples/acme-shop/eval/specs/<id>/`", "`examples/acme-shop/eval/specs/ord-160/tasks.md`"),
             ("`docs/evals/<date>-x.md`", "`docs/evals/2026-12-03-x.md`"), ("`x.py`", "`docs/*.md`"),
             ("`./a/b.py`", "`a/b.py`"), ("`/a/b.py`", "`a/b.py`"), ("`a/`", "`a/b/../c.py`"), ("`./a/`", "`a/c.py`"),
             ("`/`", "`a/b.py`"), ("`./`", "`x/y.py`")]

    def test_should_never_batch_two_tasks_whose_paths_overlap(self):
        for a, b in self.PAIRS:
            for x, y in ((a, b), (b, a)):
                self.assertEqual(form({1: x, 2: y}), [1], f"{x} and {y}")

    def test_should_batch_disjoint_paths(self):
        self.assertEqual(form({1: "`tests/lib.sh`", 2: "`tests/sections/*.sh`"}), [1, 2])
        self.assertEqual(form({1: "`a.py` (`main`)", 2: "`b.py` (`main`)"}), [1, 2])

    def test_should_compare_every_path_of_a_line(self):
        self.assertEqual(form({1: "`a.py`, `b/c.py` (`f`, `g`); `d/`", 2: "`e/e.py`, `d/x.md`"}), [1])
        self.assertEqual(form({1: "`a.py`, `b/c.py` (`f`, `g`); `d/`", 2: "`e/e.py`, `f/f.py`"}), [1, 2])  # a bare name would overlap `d/`


class Alone(unittest.TestCase):
    def test_should_run_a_task_with_no_touches_alone_and_close_the_batch(self):
        self.assertEqual(form({1: None, 2: "`b.py`"}), [1])
        self.assertEqual(form({1: "`a.py`", 2: None, 3: "`c.py`"}), [1])

    def test_should_run_a_task_alone_when_its_line_cannot_be_read_whole(self):  # review of #873: these read as no path at all
        for line in ("`a.py` (x, `b.py`", "`c.py`, `a.py` (x, `b.py`", "``a.py``", ".", "`a.py`, ``", "`a.py"):
            self.assertEqual(form({1: line, 2: "`b.py`, `a.py`"}), [1], line)
            self.assertIsNone(batch.paths(line), line)

    def test_should_run_a_task_alone_when_an_item_names_no_path(self):
        self.assertEqual(form({1: "every station module", 2: "`b.py`"}), [1])
        self.assertEqual(form({1: "`a.py`", 2: "`b.py`, every station module", 3: "`c.py`"}), [1])


class Formation(unittest.TestCase):
    def test_should_cap_the_batch_at_max_agents(self):
        lines = {1: "`a.py`", 2: "`b.py`", 3: "`c.py`"}
        self.assertEqual(form(lines, 2), [1, 2])
        self.assertEqual(form(lines, 1), [1])
        self.assertEqual(form(lines, 3), [1, 2, 3])

    def test_should_skip_an_overlapping_task_and_take_a_later_disjoint_one(self):
        self.assertEqual(form({1: "`a.py`", 2: "`a.py`", 3: "`c.py`"}), [1, 3])

    def test_should_never_batch_tasks_whose_checkbox_lines_are_adjacent(self):  # each PR ticks its own line: git conflicts
        lines = {1: "`a.py`", 2: "`b.py`", 3: "`c.py`"}
        self.assertEqual(form(lines, md=tasks(1, 2, 3, gap=False)), [1, 3])
        self.assertEqual(form(lines, md=tasks(1, 2, 3)), [1, 2, 3])

    def test_should_form_nothing_from_an_empty_ready_set(self):
        self.assertEqual(batch.form([], {}.get, "", 3), [])


if __name__ == "__main__":
    unittest.main(verbosity=0)
