"""board_sky: a run drawn as stars and paths. Pure, so every case builds the steps by hand. Run: python3 board_sky_test.py"""
import re
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import board_sky  # noqa: E402


def step(kind, state, rnd=0, label=None, secs=12.0, role="builder", gates=None):
    return {"kind": kind, "label": label or kind.title(), "role": role, "round": rnd, "state": state, "note": "",
            "start": 0, "seconds": secs, "gates": gates, "events": [1], "paths": []}


# round 0 fell at Gates, the fix round passed, review is live, the PR lies ahead
RUN = [step("preflight", "ok", None, "Preflight", role=None), step("build", "ok"), step("gates", "bad", 0, "Gates", role=None),
       step("fix", "ok", 1, "Planner fix", role="planner"), step("gates", "ok", 1, "Gates", role=None),
       step("review", "live", 1, "Review", role="inspector"), step("pr", "todo", None, "PR", secs=None, role=None)]
REFS = {i: f"d-{i}" for i in range(len(RUN))}


def boxes_overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class SkyTest(unittest.TestCase):
    def test_should_put_rounds_on_rows_and_stages_on_columns_when_wide(self):
        _, stars, _ = board_sky.build(RUN, REFS, True)
        pos = {i: (x, y) for i, x, y in stars}
        self.assertEqual(pos[1][1], pos[2][1])  # build and gates of round 0 share a row
        self.assertLess(pos[1][0], pos[2][0])
        self.assertEqual(pos[3][1], pos[5][1])  # the fix round is one row, lower than round 0
        self.assertGreater(pos[3][1], pos[2][1])
        self.assertEqual(len({y for _, y in pos.values()}), 2)

    def test_should_style_walked_ahead_and_fell_back_paths_when_run_has_each(self):
        svg = board_sky.sky(RUN, REFS)
        self.assertEqual(svg.count('<g class="walked">'), 4)  # preflight>build, build>gates, fix>gates, gates>review
        self.assertEqual(svg.count('<g class="fellback">'), 1)
        self.assertEqual(svg.count('<g class="ahead">'), 1)  # from the live review to the PR

    def test_should_draw_exactly_one_now_star_when_one_step_is_live(self):
        svg = board_sky.sky(RUN, REFS)
        self.assertEqual(svg.count('class="node now"'), 1)
        self.assertEqual(svg.count('aria-current="step"'), 1)
        self.assertEqual(svg.count('href="#d-'), len(RUN))

    def test_should_keep_labels_off_stars_and_each_other_when_laid_out(self):
        for wide in (True, False):
            _, stars, labels = board_sky.build(RUN, REFS, wide)
            for i, a in enumerate(labels):
                for b in labels[i + 1:]:
                    self.assertFalse(boxes_overlap(a, b), (wide, a, b))
                for _, x, y in stars:
                    self.assertFalse(boxes_overlap(a, (x - 16, y - 16, x + 16, y + 16)), (wide, a, x, y))

    def test_should_escape_hostile_labels_and_refs_when_journal_text_is_odd(self):
        evil = step("build", "ok", 0, '<script>alert(1)</script>"><img src=x>')
        evil["kind"] = '"><svg onload=x>'
        svg = board_sky.sky([evil], {0: '"><script>'}, uid='"><b>')
        self.assertNotIn("<script", svg)
        self.assertNotIn("<img", svg)
        self.assertNotIn("<svg onload", svg)
        self.assertNotIn("<b>", svg)

    def test_should_stack_one_column_when_vertical(self):
        svg, stars, _ = board_sky.build(RUN, REFS, False)
        self.assertEqual(len({x for _, x, _ in stars}), 1)
        self.assertEqual([y for _, _, y in stars], sorted(y for _, _, y in stars))
        self.assertIn('class="tall"', svg)
        self.assertEqual(svg.count('aria-current="step"'), 1)
        self.assertIn('class="wide"', board_sky.sky(RUN, REFS, True))

    def test_should_render_identical_bytes_when_called_twice(self):
        self.assertEqual(board_sky.sky(RUN, REFS), board_sky.sky(RUN, REFS))
        self.assertEqual(board_sky.sky(RUN, REFS, False), board_sky.sky(RUN, REFS, False))

    def test_should_name_the_run_in_words_and_use_theme_vars_when_drawn(self):
        svg = board_sky.sky(RUN, REFS)
        self.assertRegex(svg, r'role="img" aria-labelledby="\w+-t \w+-d"')
        self.assertIn("<desc", svg)
        self.assertIn("var(--", svg)
        self.assertIsNone(re.search(r'(?:fill|stroke)="#', svg))

    def test_should_return_nothing_when_run_has_no_steps(self):
        self.assertEqual(board_sky.sky([], {}), "")

    def test_should_draw_a_step_without_a_panel_as_plain_group_when_ref_missing(self):
        svg = board_sky.sky(RUN, {})
        self.assertNotIn("<a ", svg)
        self.assertEqual(svg.count('class="node now"'), 1)


if __name__ == "__main__":
    unittest.main()
