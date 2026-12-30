"""The orchestrator reads the sibling kit's rules, not copies of them (REQ-V255-23). Each case changes the kit's object and sees the
orchestrator follow. Pure: no task run. Run: python3 kit_test.py"""
import re
import shutil
import subprocess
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


class ContractTest(unittest.TestCase):
    """REQ-V330-04: preflight drives only a kit contract in CONTRACTS, and KIT_SURFACE names every base-kit path we call."""
    ROOT = Path(__file__).resolve().parents[2]

    @classmethod
    def setUpClass(cls):
        cls.d = Path(tempfile.mkdtemp())
        cls.repo, kit = cls.d / "repo", cls.d / "repo/.specs/kit"
        shutil.copytree(str(cls.ROOT / "kit/scripts"), str(kit / "scripts"), ignore=shutil.ignore_patterns("__pycache__"))
        (cls.repo / ".specs/spec-kit.json").write_text("{}\n")
        f = cls.repo / ".specs/features/f"
        f.mkdir(parents=True)
        (f / "requirements.md").write_text("# F-1 Feature\n\nStatus: In progress\n\n## Requirements\n\n- [REQ-F-01] it works\n")
        (f / "design.md").write_text("# F-1 Feature — Design\n\n## Approach ([REQ-F-01])\n")
        (f / "tasks.md").write_text("# F-1 — Tasks\n\n- [ ] 1 do it — [REQ-F-01]\n")
        cls.git("init", "-q")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.d, ignore_errors=True)

    @classmethod
    def git(cls, *a):
        subprocess.run(["git", "-C", str(cls.repo), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)

    def at(self, contract=None, version=None):
        """preconditions() of feature f with the base kit's CONTRACT and VERSION as given (None: no file), and takes_scope there."""
        kit = self.repo / ".specs/kit"
        for name, text in (("CONTRACT", contract), ("VERSION", version)):
            (kit / name).unlink() if (kit / name).exists() else None
            if text is not None:
                (kit / name).write_text(text + "\n")
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", "kit")
        with mock.patch.object(core, "STATE", self.d / "state"):
            return core.preconditions(self.repo, "f"), gatebox.takes_scope(self.repo)

    def test_should_pass_preflight_when_the_base_kit_is_contract_2(self):
        self.assertEqual(self.at(contract="2"), ([], True))

    def test_should_pass_preflight_without_scope_when_a_0_14_0_kit_has_no_contract_file(self):
        self.assertEqual(self.at(version="0.14.0"), ([], False))

    def test_should_stop_with_the_install_command_when_the_base_kit_is_older_than_contract_1(self):
        fails, _ = self.at(version="0.13.0")
        self.assertEqual(fails, ["kit contract 0 at HEAD; this orchestrator drives 1 and 2: upgrade the kit: sh %s %s"
                                 % (self.ROOT / "install.sh", self.repo)])

    def test_should_stop_asking_for_a_newer_specter_when_the_base_kit_is_contract_3(self):
        fails, _ = self.at(contract="3", version="0.16.0")
        self.assertEqual(fails, ["kit contract 3 at HEAD is newer than this orchestrator: update specter's checkout"])

    def test_should_stop_when_the_contract_file_is_not_a_number(self):
        fails, _ = self.at(contract="x", version="0.15.0")
        self.assertEqual(len(fails), 1)
        self.assertIn("kit contract 0 at HEAD; this orchestrator drives 1 and 2: upgrade the kit", fails[0])

    def test_should_fail_preflight_when_the_base_spec_lint_never_answers(self):
        real = subprocess.run

        def run(cmd, *a, **kw):
            if str(cmd[-3]).endswith("spec_lint.py"):
                raise subprocess.TimeoutExpired(cmd, kw["timeout"])  # no timeout given: the lint could hold the run for ever
            return real(cmd, *a, **kw)
        with mock.patch.object(core.subprocess, "run", run):
            fails, _ = self.at(contract="2")
        self.assertEqual(fails, ["spec_lint: no answer in 120 s"])
        self.assertEqual(self.at(contract="2")[0], [])  # the worktree of the timed-out lint is gone: the next preflight runs

    def test_should_drive_the_sibling_kits_contract_as_its_newest(self):
        self.assertEqual(kitload.CONTRACTS[-1], int((self.ROOT / "kit/CONTRACT").read_text()))

    def test_should_list_every_base_kit_path_the_orchestrator_or_the_line_driver_names(self):
        named = set()
        for f in sorted((self.ROOT / "orchestrator").glob("*.py")) + [self.ROOT / "tests/live/factory/line.py"]:
            text = f.read_text()
            named |= set(re.findall(r"\.specs/kit/([\w/{}.-]+\.(?:py|md)|CONTRACT|VERSION)\b", text))
            named |= {"scripts/" + s for s in re.findall(r"self\.kit\(\"([\w.]+\.py)\"", text)}
            for child in re.findall(r'(?s)\w+_CHILD = """(.*?)"""', text):
                named |= {"scripts/%s.py" % m for m in re.findall(r"(?m)^import (\w+)$", child)
                          if (self.ROOT / "kit/scripts" / (m + ".py")).is_file()}
        self.assertIn("scripts/pr_body.py", named)  # the scan reaches a child import, so a lack below is real
        self.assertEqual(sorted(named - set(kitload.KIT_SURFACE)), [])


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
