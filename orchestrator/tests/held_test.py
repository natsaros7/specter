"""[REQ-V450-01] [REQ-V450-02] Held and hard guarded paths, and the paths a task names (#888, #882)."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import dispatch  # noqa: E402
import escalation  # noqa: E402
import spec_station  # noqa: E402
import publish  # noqa: E402
import resume  # noqa: E402
import workspace  # noqa: E402
from assemble import VERDICT_LINE  # noqa: E402
from halt import Halt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
CHECK = "sh scripts/check.sh"  # a Gates row's entry script under a held glob: hard


def base(test, *rows):
    d = Path(tempfile.mkdtemp())
    test.addCleanup(shutil.rmtree, d, True)
    (d / ".specs/kit").mkdir(parents=True)
    (d / ".specs/kit/scripts").symlink_to(ROOT / "kit/scripts")
    (d / ".specs/steering").mkdir()
    table = "".join(f"| G{i} | `{c}` |\n" for i, c in enumerate((CHECK, *rows), 1))
    (d / ".specs/steering/spec-rules.md").write_text("| Gate | Command |\n|---|---|\n" + table)
    return SimpleNamespace(base_wt=d, sandbox=d, base="HEAD", journal=None)


class HeldTest(unittest.TestCase):
    FILES = ["scripts/load.sh", ".mvn/wrapper.properties", "api/mvnw", ".sdkmanrc", "orchestrator/x.py", "AGENTS.md",
             ".specs/spec-kit.json", "scripts/check.sh", "src/a.py"]

    def test_should_hold_only_the_gate_runner_and_toolchain_homes_in_container_runtime(self):
        held = workspace.Workspace.held(base(self), self.FILES, "container")
        self.assertEqual(held, sorted(["scripts/load.sh", ".mvn/wrapper.properties", "api/mvnw", ".sdkmanrc"]))

    def test_should_keep_hard_every_held_path_a_row_names_in_a_form_the_entry_parser_misses(self):
        ws = base(self, "timeout 900 sh scripts/gate.sh", "cd -P api && ./mvnw -B verify", "env CI=1 bash scripts/ci.sh",
                  'bash "$(pwd)/scripts/run.sh"', 'bash "$PWD/scripts/pwd.sh"', 'for s in scripts/test-*.sh; do sh "$s"; done',
                  "${ROOT:-.}/scripts/lint.sh", "run-parts scripts/gates.d")  # the reviews' forms
        files = ["scripts/gate.sh", "api/mvnw", "web/mvnw", "scripts/ci.sh", "scripts/run.sh", "scripts/pwd.sh", "scripts/test-unit.sh",
                 "scripts/lint.sh", "Scripts/Gate.sh", "scripts/gates.d/10-unit.sh", "scripts/load.sh", ".sdkmanrc"]
        self.assertEqual(workspace.Workspace.held(ws, files, "container"), [".sdkmanrc", "scripts/load.sh"])

    def test_should_hold_nothing_when_the_gates_table_cannot_be_read(self):
        ws = base(self)
        (ws.base_wt / ".specs/steering/spec-rules.md").unlink()
        self.assertEqual(workspace.Workspace.held(ws, ["scripts/load.sh"], "container"), [])

    def test_should_hold_nothing_in_host_runtime(self):
        self.assertEqual(workspace.Workspace.held(base(self), self.FILES, "host"), [])

    def test_should_keep_every_held_glob_in_guard_extra(self):
        self.assertTrue(set(workspace.HELD) < set(workspace.GUARD_EXTRA))  # the host refusal and the brief see the same globs

    def test_should_guard_ci_workflow_and_action_files_when_a_shell_wrote_them(self):  # the box refuses only its Write and Edit tools
        ws = base(self)
        files = [".github/workflows/ci.yml", ".github/actions/setup/action.yml", "docs/workflows/ci.md", ".github/dependabot.yml"]
        self.assertEqual(workspace.Workspace.guarded(ws, files), sorted(files[:2]))
        self.assertEqual(workspace.Workspace.held(ws, files[:2], "container"), [])  # hard: naming one in a task does not let it through

    def test_should_leave_held_globs_out_when_asked(self):
        ws = base(self)
        self.assertEqual(workspace.Workspace.guarded(ws, self.FILES, held=False),
                         sorted(["orchestrator/x.py", "AGENTS.md", ".specs/spec-kit.json", "scripts/check.sh"]))


class NamedTest(unittest.TestCase):
    TASKS = "- [ ] 1 make load.sh portable: `bash -n scripts/load.sh` passes — [REQ-F-01]\n- [ ] 2 other `docs/a.md` — [REQ-F-02]\n"

    def test_should_name_a_path_inside_a_backticked_command(self):
        self.assertIn("scripts/load.sh", workspace.named(self.TASKS, "", 1))  # #882

    def test_should_name_whole_spans_and_touches_and_only_this_task(self):
        design = "### Task 1\n- **Touches:** `.mvn/wrapper.properties` (the pin)\n### Task 2\n- **Touches:** `scripts/x.sh`\n"
        named = workspace.named(self.TASKS, design, 1)
        self.assertIn("bash -n scripts/load.sh", named)
        self.assertIn(".mvn/wrapper.properties", named)
        self.assertNotIn("scripts/x.sh", named)
        self.assertNotIn("docs/a.md", named)

    def test_should_name_nothing_for_a_task_that_is_not_there(self):
        self.assertEqual(workspace.named(self.TASKS, "", 9), [])


class HoldTest(unittest.TestCase):
    """[REQ-V450-03] The hold: a draft that keeps the ready text, a body finding first, the kind kept on resume."""
    def run_(self, held, stop=None):
        r = SimpleNamespace(held_paths=held, stop=stop)
        publish.Publish.hold(r)
        return r.stop

    def test_should_hold_on_the_maintainer_when_held_paths_passed(self):
        h = self.run_(["scripts/load.sh"])
        self.assertEqual((h.kind, h.cause), (escalation.HOLD, escalation.CORRECT))
        self.assertIn("scripts/load.sh", h.reason)
        self.assertIn("the gates ran the task's own copy", h.reason)  # the review knows where to look
        self.assertEqual(escalation.rung(h.kind), escalation.MAINTAINER)

    def test_should_keep_an_earlier_stop_naming_the_held_paths_and_hold_nothing_without_them(self):
        first = Halt(1, "pr_body: x", kind="decision", cause=escalation.FACTORY)
        h = self.run_(["scripts/load.sh"], first)
        self.assertEqual((h.code, h.kind, h.cause), (1, "decision", escalation.FACTORY))
        self.assertTrue(h.reason.startswith("pr_body: x (also: ") and "scripts/load.sh" in h.reason, h.reason)
        self.assertIs(self.run_([], first), first)
        self.assertIsNone(self.run_([]))

    def post(self, stop):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / "pr.md").write_text(f"one line\n{VERDICT_LINE}\n- gates: g\nrest\n")
        r = SimpleNamespace(runs=d, stop=stop, gates_line=lambda: "- gates: g", body=lambda text, marks: text, feature="f", n=1, head="h")
        return publish.Publish.post_text(r)

    def test_should_keep_the_ready_text_on_a_hold_and_drop_it_on_a_decision(self):
        held = self.post(Halt(1, "held", kind=escalation.HOLD))
        self.assertIn(VERDICT_LINE, held)
        self.assertNotIn("Not ready", held)
        other = self.post(Halt(1, "pr_body: x", kind="decision", cause=escalation.FACTORY))
        self.assertNotIn(VERDICT_LINE, other)
        self.assertIn("**Not ready:** pr_body: x", other)

    def recovered(self, kind):
        r = SimpleNamespace(claim=lambda: None, journal=SimpleNamespace(write=lambda *a, **k: None), plat=SimpleNamespace(repo="o/r"),
                            opened=lambda: None, feature="f", n=1)
        push = {"head": "h", "draft": True, "reason": "why", "kind": kind}
        with self.assertRaises(Halt) as cm:
            resume.Reconcile.recover(r, {"push": ("run-1", push), "act": "adopt", "pr": {"url": "u", "number": 7}})
        return cm.exception.kind

    def test_should_keep_the_hold_kind_when_a_run_resumes(self):
        self.assertEqual(self.recovered(escalation.HOLD), escalation.HOLD)
        self.assertEqual(self.recovered(None), "decision")
        self.assertEqual(self.recovered("tripwire"), "decision")  # only the hold is read back


class BriefTest(unittest.TestCase):
    """[REQ-V450-04] The writer's brief names the held paths its task names; host runtime and a task naming none get the none line."""
    def brief(self, runtime, named):
        ws = base(self)
        r = SimpleNamespace(cfg={"runtime": runtime}, named_paths=lambda: named, held=lambda f, rt: workspace.Workspace.held(ws, f, rt))
        return dispatch.Dispatch.held_brief(r)

    def test_should_name_the_held_paths_the_task_names(self):
        line = self.brief("container", ["bash -n scripts/load.sh", "bash", "-n", "scripts/load.sh", "src/a.py"])
        self.assertIn("This task names `scripts/load.sh`: you may change exactly these", line)

    def test_should_give_the_none_line_in_host_runtime_or_with_no_held_path(self):
        none = "This task names no guarded path you may change."
        self.assertEqual(self.brief("host", ["scripts/load.sh"]), none)
        self.assertEqual(self.brief("container", ["src/a.py", "scripts/check.sh"]), none)  # an entry script is hard

    def test_should_keep_the_guarded_list_and_put_the_held_line_in_both_briefs(self):
        for name in ("builder", "planner-fix"):
            text = (ROOT / f"orchestrator/prompts/{name}.md").read_text()
            self.assertIn("these globs match: {guarded}", text)
            self.assertIn("\n- {held}\n", text)


class ByHandTest(unittest.TestCase):
    """[REQ-V450-05] The plan and spec PR lines (#882), and the spec guard counts only by-hand tasks."""
    TASKS = ("- [ ] 1 portable load: `bash -n scripts/load.sh` passes — [R-1]\n- [ ] 2 b: `sh scripts/check.sh` passes — [R-2]\n"
             "- [ ] 3 c `orchestrator/x.py` — [R-3]\n- [ ] 4 the story PR · after: 1, 2, 3 — [R-4]\n")

    def lines(self, runtime, tasks=TASKS):
        ws = base(self)
        return spec_station.by_hand(tasks, "", lambda p: workspace.Workspace.guarded(ws, p),
                                  lambda p: workspace.Workspace.held(ws, p, runtime))

    def test_should_say_review_for_a_held_word_and_by_hand_for_a_hard_span(self):
        lines, buildable, hand = self.lines("container")
        self.assertEqual(lines, ["Task 1 touches scripts/load.sh: the factory builds it, and its PR waits for the maintainer's review",
                                 "Task 3 touches orchestrator/x.py: a by-hand task (the factory halts it on those paths)"])
        self.assertEqual((buildable, hand), (3, 1))  # task 2 only runs its gate script: no line

    def test_should_say_the_box_refuses_a_touches_path_and_count_the_task_by_hand(self):  # #894
        design = "### Task 1\n- **Touches:** `scripts/load.sh`\n### Task 2\n- **Touches:** `docs/a.md`\n"
        lines, buildable, hand = spec_station.by_hand(self.TASKS, design, lambda p: [], refuses=["*.sh"])
        self.assertEqual(lines, ["Task 1 touches scripts/load.sh: a by-hand task (the box refuses those paths)"])
        self.assertEqual((buildable, hand), (3, 1))  # task 2's text only runs a .sh: its Touches name none

    def test_should_give_one_by_hand_line_when_a_held_path_is_also_refused_by_the_box(self):  # #894's own case: no "the factory builds it"
        ws, design = base(self), "### Task 1\n- **Touches:** `scripts/load.sh`\n"
        lines, _, hand = spec_station.by_hand(self.TASKS, design, lambda p: workspace.Workspace.guarded(ws, p),
                                              lambda p: workspace.Workspace.held(ws, p, "container"), ["*.sh"])
        self.assertEqual([l for l in lines if l.startswith("Task 1 ")], ["Task 1 touches scripts/load.sh: a by-hand task (the box refuses those paths)"])
        self.assertEqual(hand, 2)  # task 1 by the box, task 3 by the guard

    def test_should_say_by_hand_once_when_a_workflow_path_is_guarded_and_box_refused(self):
        tasks, hit = "- [ ] 1 add CI `.github/workflows/ci.yml` — [REQ-F-01]\n", lambda p: [f for f in p if f.startswith(".github/workflows/")]
        lines = spec_station.by_hand(tasks, "### Task 1\n- **Touches:** `.github/workflows/ci.yml`, `scripts/x.sh`\n", hit, refuses=["*.sh"])
        self.assertEqual((len(lines[0]), lines[1:]), (2, (1, 1)), lines)
        self.assertEqual(sum(l.count(".github/workflows/ci.yml") for l in lines[0]), 1, lines)

    def test_should_count_a_workflow_task_by_hand_with_no_config_glob(self):
        tasks = "- [ ] 1 ci — [R-1]\n- [ ] 2 the story PR · after: 1 — [R-2]\n"
        self.assertEqual(spec_station.by_hand(tasks, "### Task 1\n- **Touches:** `.github/workflows/ci.yml`\n", lambda p: [])[1:], (1, 1))

    def test_should_give_no_line_for_a_held_word_in_host_runtime(self):
        self.assertEqual(self.lines("host")[0], ["Task 3 touches orchestrator/x.py: a by-hand task (the factory halts it on those paths)"])

    def test_should_send_no_spec_back_when_every_task_is_held(self):
        ws, d = base(self), Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / ".specs/features/g").mkdir(parents=True)
        tasks = "- [ ] 1 a `scripts/a.sh` — [R-1]\n- [ ] 2 b `.mvn/x` — [R-2]\n- [ ] 3 the story PR · after: 1, 2 — [R-3]\n"
        (d / ".specs/features/g/tasks.md").write_text(tasks)
        (d / ".specs/features/g/design.md").write_text("")
        run = SimpleNamespace(task_wt=d, guarded=lambda p: workspace.Workspace.guarded(ws, p), cfg={"runtime": "container"},
                              held=lambda p, rt: workspace.Workspace.held(ws, p, rt), journal=SimpleNamespace(write=lambda *a, **k: None))
        self.assertEqual(len(spec_station.SpecRun.guard_check(run, "g")), 2)  # two review lines, no AllGuarded
        run.cfg = {"runtime": "host"}
        with self.assertRaises(spec_station.AllGuarded):
            spec_station.SpecRun.guard_check(run, "g")

    def test_should_open_no_spec_pr_when_the_config_says_the_box_refuses_every_tasks_touches(self):  # #894: guard_check reads the config
        ws, d = base(self), Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / ".specs/features/g").mkdir(parents=True)
        (d / ".specs/features/g/tasks.md").write_text("- [ ] 1 a — [R-1]\n- [ ] 2 the story PR · after: 1 — [R-2]\n")
        (d / ".specs/features/g/design.md").write_text("### Task 1\n- **Touches:** `tools/a.sh`\n")
        run = SimpleNamespace(task_wt=d, guarded=lambda p: workspace.Workspace.guarded(ws, p), cfg={"runtime": "container"},
                              held=lambda p, rt: workspace.Workspace.held(ws, p, rt), journal=SimpleNamespace(write=lambda *a, **k: None))
        self.assertEqual(spec_station.SpecRun.guard_check(run, "g"), [])
        run.cfg = {"runtime": "container", "box_refuses": ["*.sh"]}
        with self.assertRaises(spec_station.AllGuarded):
            spec_station.SpecRun.guard_check(run, "g")


if __name__ == "__main__":
    unittest.main()
