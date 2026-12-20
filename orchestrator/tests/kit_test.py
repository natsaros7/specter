"""The orchestrator reads the sibling kit's rules, not copies of them (REQ-V255-23). Each case changes the kit's object and sees the
orchestrator follow. Pure: no task run. Run: python3 kit_test.py"""
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import kitload  # noqa: E402
import core  # noqa: E402
import gatebox  # noqa: E402
import record  # noqa: E402
import story_pr  # noqa: E402

TASKS = "- [ ] 1 first\n- [ ] 2 second · after: 1\n- [ ] 3 third · after: 1, 2\n"
TABLE = "| Gate | Command |\n|---|---|\n| G1 | `sh a.sh` |\n| G1 | `sh b.sh` |\n"
GUARDED = lambda paths: list(paths)


class LoaderTest(unittest.TestCase):
    def test_should_load_a_sibling_kit_script_when_asked_by_name(self):
        self.assertTrue(hasattr(kitload.kit("spec_lint"), "task_blocks"))

    def test_should_return_the_same_module_when_asked_twice(self):
        self.assertIs(kitload.kit("gates"), kitload.kit("gates"))

    def test_should_raise_when_the_kit_has_no_such_script(self):
        with self.assertRaises(ImportError):
            kitload.kit("no_such_kit_script")


class ReadyRuleTest(unittest.TestCase):
    def test_should_read_the_kits_after_pattern_when_a_task_names_prerequisites(self):
        self.assertEqual(core.ready_tasks(TASKS), [1])
        never = re.compile(r"after:\s*(\d+)\s*(?:—|$)")  # the kit narrows its pattern: a two-id `after:` no longer parses, so it never runs
        with mock.patch.object(kitload.kit("spec_graph"), "AFTER", never):
            self.assertEqual(core.ready_tasks("- [x] 1 a\n- [x] 2 b\n- [ ] 3 c · after: 1, 2\n"), [])

    def test_should_read_the_kits_task_walker_when_items_are_listed(self):
        with mock.patch.object(kitload.kit("spec_lint"), "task_blocks", lambda text: [("- [ ] 9 only", "- [ ] 9 only")]):
            self.assertEqual(core.task_items(TASKS), [(9, False, "- [ ] 9 only")])

    def test_should_not_read_a_sub_numbered_line_as_a_task_when_it_looks_like_one(self):  # #297
        self.assertEqual([n for n, _, _ in core.task_items("- [ ] 11.1 sub\n- [ ] 11 whole\n")], [11])

    def test_should_read_the_kits_status_field_when_preconditions_check_it(self):
        with mock.patch.object(kitload.kit("spec_lint"), "feature_status", lambda text: {"state": "In progress", "raw": "In progress", "date": None}):
            self.assertIsNone(core.status_fail("anything"))
        with mock.patch.object(kitload.kit("spec_lint"), "feature_status", lambda text: {"state": "Done", "raw": "Done", "date": None}):
            self.assertIn("must be In progress (found 'Done')", core.status_fail("anything"))


class GatesTest(unittest.TestCase):
    def test_should_refuse_when_a_gates_table_repeats_a_label(self):
        cmds, why = gatebox.gates(TABLE, False, GUARDED)
        self.assertIn("already used", why)

    def test_should_read_the_kits_gate_rows_when_the_table_is_parsed(self):
        with mock.patch.object(kitload.kit("gates"), "gate_rows", mock.Mock(side_effect=ValueError("boom"))):
            self.assertEqual(gatebox.gates("anything", False, GUARDED)[1], "gates: boom")

    def test_should_return_the_commands_when_the_table_is_valid(self):
        self.assertEqual(gatebox.gates(TABLE.replace("| G1 | `sh b.sh` |", "| G2 | `sh b.sh` |"), False, GUARDED)[0], ["sh a.sh", "sh b.sh"])


class MarkersTest(unittest.TestCase):
    def test_should_use_the_kits_fill_markers_in_the_record_and_the_story_pr(self):
        pr_body = kitload.kit("pr_body")
        with mock.patch.object(pr_body, "OPEN", "<!-- o -->"), mock.patch.object(pr_body, "CLOSE", "<!-- c -->"):
            self.assertEqual(record.fill(), ("<!-- o -->", "<!-- c -->"))
            self.assertEqual(story_pr.fill(), ("<!-- o -->", "<!-- c -->"))


class DriverKitTest(unittest.TestCase):
    def test_should_run_the_projects_installed_merge_bar_when_the_driver_merges(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests/live/factory"))
        import line  # noqa: E402 (an installed project has the kit under .specs/kit/ only, no kit/ at its root)
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / ".specs/kit/scripts").mkdir(parents=True)
            (Path(d) / ".specs/kit/scripts/merge_bar.py").write_text("")
            self.assertTrue(Path(line.merge_cmd(Path(d))[1]).is_file())


if __name__ == "__main__":
    unittest.main()
