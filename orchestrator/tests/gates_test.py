"""ratchet.check (the spec-kit.json trust check, o20) and gatebox.refusal (the Gates rows a runtime may run, o7). Pure: no task run.
Run: python3 gates_test.py"""
import shutil
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import assemble  # noqa: E402
import board_model  # noqa: E402
import gatebox  # noqa: E402
import gaterun  # noqa: E402
import workspace  # noqa: E402
import ratchet  # noqa: E402
import prepare  # noqa: E402
import workspace  # noqa: E402
from halt import Halt  # noqa: E402
from types import SimpleNamespace  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]

# the base of the shell cases: budgets only for *.sh (p*.sh first); old.py (unbudgeted) and p.sh (budgeted) pinned and in long_lines,
# mid.py exists unpinned
BASE = ('{"guards": {"A": "b"}, "hygiene": {"budgets": {"p*.sh": 300, "*.sh": 400}, "pins": {"old.py": 500, "p.sh": 500}, '
        '"long_lines": {"old.py": 3, "p.sh": 2}, "functions": ["m.f", "m.g"]}}')
FILES = {".specs/spec-kit.json", "old.py", "mid.py", "AGENTS.md", "p.sh"}
OK = "ok"
# name: (replacements of the base text, files added, files removed, verdict: OK or the start of the reason)
CASES = {
    "lowered": ([('"old.py": 500', '"old.py": 450')], [], [], OK),
    "newfile": ([('"old.py": 500', '"old.py": 500, "new.py": 5')], ["new.py"], [], OK),
    "raised": ([('"old.py": 500', '"old.py": 501')], [], [], "pin raised: old.py 500 -> 501"),
    "other": ([('"b"', '"c"')], [], [], "an edit outside hygiene"),
    "budorder": ([('{"p*.sh": 300, "*.sh": 400}', '{"*.sh": 400, "p*.sh": 300}')], [], [], "an edit outside hygiene"),
    "budfloat": ([('"*.sh": 400', '"*.sh": 400.0')], [], [], "an edit outside hygiene"),
    "dupkey": ([('"old.py": 500', '"old.py": 500, "old.py": 400')], [], [], "unreadable"),
    "boolpin": ([('"old.py": 500', '"old.py": true')], [], [], "unreadable"),
    "unpinold": ([('"old.py": 500, ', "")], [], [], "pin removed for a file with no budget: old.py"),
    "unpindel": ([('"old.py": 500, ', "")], [], ["old.py"], OK),
    "unpinbud": ([(', "p.sh": 500', "")], [], [], OK),  # still over budget: hygiene (G1) fails the file, the ratchet never reads sizes
    "subpin": ([('"old.py": 500', '"old.py": 500, "sub/n.sh": 600')], ["sub/n.sh"], [], "pin added for a new file under a budget"),
    "b1grown": ([('"old.py": 500', '"old.py": 500, "mid.py": 900')], [], [], "pin added for a file that is not new: mid.py"),
    "b2budget": ([('"old.py": 500', '"old.py": 500, "n.sh": 600')], ["n.sh"], [], "pin added for a new file under a budget"),
    "b2rename": ([('"old.py": 500', '"huge.py": 2000')], ["huge.py"], ["old.py"], "a pin removed and another added"),
    "ghost": ([('"old.py": 500', '"old.py": 500, "ghost.py": 3')], [], [], "pin added for a file that is not new: ghost.py"),
    "lllower": ([('"old.py": 3', '"old.py": 1')], [], [], OK),
    "lldrop": ([('"old.py": 3, ', "")], [], [], OK),
    "lldropdel": ([(', "p.sh": 2', ""), (', "p.sh": 500', "")], [], ["p.sh"], OK),
    "fndrop": ([(', "m.g"', "")], [], [], OK),
    "tighten3": ([('"old.py": 500', '"old.py": 450'), ('"old.py": 3', '"old.py": 2'), ('"m.f", ', "")], [], [], OK),
    "llraise": ([('"old.py": 3', '"old.py": 4')], [], [], "long_lines added or raised: old.py 3 -> 4"),
    "lladd": ([('"old.py": 3', '"old.py": 3, "mid.py": 1')], [], [], "long_lines added or raised: mid.py none -> 1"),
    "lladdnew": ([('"old.py": 3', '"old.py": 3, "new.py": 1')], ["new.py"], [], "long_lines added or raised: new.py none -> 1"),
    "fnadd": ([('"m.g"', '"m.g", "m.h"')], [], [], "functions entry added: m.h"),
    "fnswap": ([('"m.g"', '"m.h"')], [], [], "functions entry added: m.h"),
    "budget": ([("400", "300")], [], [], "an edit outside hygiene"),
    "tightrse": ([('"old.py": 3', '"old.py": 1'), ('"p.sh": 2', '"p.sh": 5')], [], [], "long_lines added or raised: p.sh 2 -> 5"),
    "llnotmap": ([('{"old.py": 3, "p.sh": 2}', '["old.py"]')], [], [], "unreadable"),
    "llbool": ([('"old.py": 3', '"old.py": true')], [], [], "unreadable"),
    "llneg": ([('"old.py": 3', '"old.py": -1')], [], [], "unreadable"),
    "fnnotlst": ([('["m.f", "m.g"]', '{"m.f": 1}')], [], [], "unreadable"),
    "fnnotstr": ([('"m.g"', "7")], [], [], "unreadable"),
    "newkey": ([('"budgets"', '"function_lines": 90, "budgets"')], [], [], "an edit outside hygiene"),
}


def run(edits, add, drop, base=BASE):
    head = base
    for old, new in edits:
        assert old in head, old  # a stale replacement would test nothing
        head = head.replace(old, new)
    return ratchet.check(base, head, FILES, (FILES | set(add)) - set(drop))


class RatchetTest(unittest.TestCase):
    def test_should_return_the_verdict_when_each_shell_case_edits_the_config(self):
        for name, (edits, add, drop, want) in CASES.items():
            with self.subTest(name):
                got = run(edits, add, drop)
                self.assertTrue(got == OK if want == OK else got.startswith(want), f"{name}: {got!r}")

    def test_should_fail_closed_when_the_head_config_is_missing_or_malformed(self):
        for name, head in (("deleted", ""), ("malformed", "{nope"), ("not an object", "[1]")):
            with self.subTest(name):
                self.assertTrue(ratchet.check(BASE, head, FILES, FILES).startswith("unreadable"))

    def test_should_name_every_raised_long_lines_entry_when_two_rise(self):
        c = lambda a, b: '{"hygiene": {"long_lines": {"a": %d, "b": %d}}}' % (a, b)
        self.assertEqual(ratchet.check(c(3, 7), c(6, 8), set(), set()), "long_lines added or raised: a 3 -> 6, b 7 -> 8")


ROWS = ("| Gate | Command |\n|---|---|\n| G1 | `%s` |\n")
GUARDED = lambda paths: [p for p in paths if p.startswith(("scripts/", ".specs/kit/"))]


def refused(cmd, container=False):
    return gatebox.refusal([cmd], container, GUARDED)


class RefusalTest(unittest.TestCase):
    def test_should_refuse_when_a_host_row_runs_an_unguarded_script(self):
        for cmd in ("sh tools/check.sh", "bash tools/check.sh", "python3 tools/check.py", "sh scripts/check.sh && sh tools/other.sh"):
            with self.subTest(cmd):
                why = refused(cmd)
                self.assertIn("tools/", why)
                self.assertIn("not guarded", why)

    def test_should_refuse_when_a_host_row_is_not_on_the_allowlist(self):
        for cmd in ("./mvnw -q test", "make test", "npm test", "env sh scripts/check.sh", "timeout 60 sh scripts/check.sh", ". scripts/check.sh",
                    'sh -c "sh scripts/check.sh"', "python3 -m pytest", "FOO=1 sh scripts/check.sh", "sh scripts/check.sh $(cat x)",
                    "sh scripts/check.sh & make", "./tools/check.sh", "sh -e scripts/check.sh"):
            with self.subTest(cmd):
                self.assertIn("runtime host runs only", refused(cmd))

    def test_should_pass_when_a_host_row_is_a_guarded_script_or_mkdir(self):
        self.assertIsNone(refused("python3 .specs/kit/scripts/gates.py --help > /dev/null && mkdir -p target && sh scripts/check.sh > target/build.log 2>&1"))

    def test_should_refuse_when_a_host_path_leaves_the_tree(self):
        for cmd in ("sh ../x.sh", "sh /abs.sh", "sh -x", "mkdir -p /tmp/x", "mkdir target"):
            with self.subTest(cmd):
                self.assertIn("runtime host runs only", refused(cmd))

    def test_should_refuse_when_a_container_row_needs_docker(self):
        why = refused("sh scripts/mvnw-docker.sh -B verify", container=True)
        self.assertIn("mvnw-docker.sh -B verify", why)
        self.assertIn("no docker", why)

    def test_should_pass_when_a_container_row_has_any_other_shape(self):
        self.assertIsNone(refused('sh -c "sh scripts/check.sh"', container=True))

    def test_should_refuse_when_a_row_cannot_be_parsed(self):
        self.assertIn("cannot parse", refused("sh 'scripts/x"))


class SelfHostTest(unittest.TestCase):
    """v310 (specter installed in itself through `.specs/kit -> ../kit`): the container rule refuses a segment when a word
    that is not a flag names docker, so `--docker` passes; the link's target is guarded."""
    def test_should_refuse_a_container_row_when_a_word_that_is_not_a_flag_names_docker(self):
        for cmd in ("docker run x", "sudo docker ps", 'sh -c "docker run x"', "sh scripts/a.sh && /usr/bin/docker ps"):
            with self.subTest(cmd):
                self.assertIn("no docker", refused(cmd, container=True))

    def test_should_pass_a_container_row_when_docker_is_only_a_flag(self):
        self.assertIsNone(refused("sh tests/gates.sh --docker --only G1", container=True))

    def test_should_refuse_a_container_row_when_it_cannot_be_parsed(self):
        self.assertIn("cannot parse", refused("sh 'scripts/x", container=True))

    def test_should_pass_check_gates_when_the_table_is_specters_own_in_container_runtime(self):
        stub = SimpleNamespace(at_base=lambda p: (ROOT / p).read_text(), cfg={"runtime": "container"}, guarded=None)
        prepare.Prepare.check_gates(stub)  # a refusal raises Halt

    def linked(self, target):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / "kit").mkdir()
        (d / "kit/scripts").symlink_to(ROOT / "kit/scripts")
        (d / ".specs").mkdir()
        (d / ".specs/kit").symlink_to(target(d))
        return SimpleNamespace(base_wt=d, sandbox=d, base="HEAD", journal=None)  # operations.card_guarded's caller shape

    def test_should_guard_the_link_target_when_the_kit_is_a_link(self):
        ws = self.linked(lambda d: "../kit")
        self.assertEqual(workspace.Workspace.guarded(ws, ["kit/scripts/x.py", "docs/x.md"]), ["kit/scripts/x.py"])

    def test_should_halt_when_the_kit_links_outside_the_base(self):
        ws = self.linked(lambda d: ROOT / "kit")  # a kit outside the base: no glob inside the repo can name it
        with self.assertRaises(Halt):
            workspace.Workspace.guarded(ws, ["docs/x.md"])

    def test_should_guard_a_repoint_of_the_link(self):
        ws = self.linked(lambda d: "../kit")
        self.assertEqual(workspace.Workspace.guarded(ws, [".specs/kit", "docs/x.md"]), [".specs/kit"])

    def test_should_halt_when_the_kit_links_to_the_base_itself(self):
        ws = self.linked(lambda d: "..")  # `.specs/kit -> ..` is the repo root: guarding `./*` would guard nothing by name
        (ws.base_wt / "scripts").symlink_to(ROOT / "kit/scripts")  # so tiers.py resolves and the link check is what halts
        with self.assertRaises(Halt) as cm:
            workspace.Workspace.guarded(ws, ["docs/x.md"])
        self.assertIn(".specs/kit links outside the base (.)", str(cm.exception))



class GateHarnessTest(unittest.TestCase):
    """#742: the entry script of each Gates row at base is guarded, in either runtime, so a task cannot edit the harness
    that judges it; the tests that script runs are not."""
    linked = SelfHostTest.linked

    def base(self, *cmds):
        ws = self.linked(lambda d: "../kit")
        rows = "".join("| G%d | `%s` |\n" % (i, c) for i, c in enumerate(cmds, 1))
        (ws.base_wt / ".specs/steering").mkdir()
        (ws.base_wt / ".specs/steering/spec-rules.md").write_text("| Gate | Command |\n|---|---|\n" + rows)
        return ws

    def test_should_guard_the_entry_script_when_a_gates_row_runs_it(self):
        ws = self.base("sh tests/gates.sh --docker --only G1", "mkdir -p out && python3 tests/selftest.py -q", "./ci/check --fast")
        files = ["tests/gates.sh", "tests/selftest.py", "ci/check", "tests/sections/x.sh", "docs/x.md"]
        self.assertCountEqual(workspace.Workspace.guarded(ws, files), ["tests/gates.sh", "tests/selftest.py", "ci/check"])

    def test_should_guard_nothing_more_when_the_base_has_no_gates_table(self):
        ws = self.linked(lambda d: "../kit")
        self.assertEqual(workspace.Workspace.guarded(ws, ["tests/gates.sh"]), [])

    def test_should_refuse_an_unguarded_host_script_when_only_the_entry_guard_would_cover_it(self):
        # #743 review: the entry guard is for the trust check only; host mode still needs the script guarded on purpose, since
        # a task could edit what it sources (tools/lib.sh) and the host runs it as the user
        ws = self.base("sh tools/check.sh")
        stub = SimpleNamespace(at_base=lambda p: (ws.base_wt / p).read_text(), cfg={"runtime": "host"},
                               guarded=lambda p, **kw: workspace.Workspace.guarded(ws, p, **kw))
        with self.assertRaises(Halt) as cm:
            prepare.Prepare.check_gates(stub)
        self.assertIn("tools/check.sh that are not guarded", str(cm.exception))
        self.assertEqual(workspace.Workspace.guarded(ws, ["tools/check.sh", "tools/lib.sh"]), ["tools/check.sh"])  # the trust check's view

    def test_should_guard_specters_own_harness(self):
        ws = self.base(*gatebox.rows((ROOT / ".specs/steering/spec-rules.md").read_text()))
        self.assertEqual(workspace.Workspace.guarded(ws, ["tests/gates.sh", "tests/sections/selfhost.sh"]), ["tests/gates.sh"])


class ScopeTest(unittest.TestCase):
    """v265 (REQ-V265-06, REQ-V265-04): a task's gate runs pass --scope <run base>; the story tip's argv has none."""
    ARGS = ("n", "img", "4g", 6, "/base", "/exp", 60)

    def setUp(self):  # v090 task 15: the gate lock under a temp STATE, STOP absent: a host run never waits on a live factory gate
        for p in (mock.patch.object(workspace, "STATE", self.tmp()), mock.patch.object(gaterun, "stop_requested", lambda: False)):
            p.start()
            self.addCleanup(p.stop)

    def tmp(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        return d

    def stub(self, d, contract="2", version=None):
        run = gaterun.Gates()
        run.cfg = {"runtime": "container", "gate_image": None, "box_image": "img", "box_memory": "4g", "box_cpus": 2, "gate_cpus": 6,
                   "timeout_s": 60}
        run.outputs, run.gatesdir, run.sandbox, run.head, run.base = [], d / "gates", d / "sandbox", "h" * 40, "b" * 40
        run.base_wt, run.task_wt, run.journal = d / "base", d / "task", mock.Mock(path=d / "run-1.jsonl")
        run.plat = None  # a host-style run: no platform to ask for the default branch (v410)
        script = run.base_wt / ".specs/kit/scripts/gates.py"  # the base's gates.py: the one both runs execute
        script.parent.mkdir(parents=True)
        script.write_text("import sys\nprint(sys.argv[1:])\n")
        (script.parent / "ready.py").write_text("")  # the base's ready.py: the one assemble runs
        for name, text in (("CONTRACT", contract), ("VERSION", version)):  # the base kit's contract decides the scope (v330)
            if text is not None:
                (script.parents[1] / name).write_text(text + "\n")
        run.task_wt.mkdir()
        return run

    def argvs(self, run, d):
        """(container argv, host argv) of one round each."""
        with mock.patch.object(gatebox, "export"), mock.patch.object(gatebox, "run", return_value=0) as box:
            run.gate_container(d / "gate-0.out", {})
        run.gates_host(d / "gate-1.out", {})
        return box.call_args[0][0], (d / "gate-1.out").read_text()

    def test_should_end_the_argv_with_the_scope_when_one_is_given(self):
        self.assertEqual(gatebox.argv(*self.ARGS, scope="abc123")[-2:], ["--scope", "abc123"])

    def test_should_hold_no_scope_when_none_is_given(self):
        self.assertNotIn("--scope", gatebox.argv(*self.ARGS))

    def test_should_leave_both_commits_when_export_gets_a_base(self):
        sb, git = self.tmp() / "sb", lambda *a: gatebox._git(sb, *a).stdout.strip()
        sb.mkdir()
        git("init", "-q")
        for name in ("a.txt", "b.txt"):
            (sb / name).write_text(name)
            git("add", name)
            git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", name)
        base, head = git("rev-parse", "HEAD~1"), git("rev-parse", "HEAD")
        dest = self.tmp() / "export"
        gatebox.export(sb, head, dest, base=base)
        self.assertEqual(gatebox._git(dest, "diff", "--name-only", base, "HEAD").stdout.split(), ["b.txt"])

    def test_should_name_the_base_after_the_default_branch_when_export_gets_one(self):  # v410
        sb, git = self.tmp() / "sb", lambda *a: gatebox._git(sb, *a).stdout.strip()
        sb.mkdir()
        git("init", "-q")
        for name in ("a.txt", "b.txt"):
            (sb / name).write_text(name)
            git("add", name)
            git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", name)
        base, head, dest = git("rev-parse", "HEAD~1"), git("rev-parse", "HEAD"), self.tmp() / "export"
        gatebox.export(sb, head, dest, base=base, branch="master")
        at = lambda ref: gatebox._git(dest, "rev-parse", "--verify", "-q", ref).stdout.strip()
        self.assertEqual((at("origin/master"), at("origin/HEAD"), at("origin/main")), (base, base, ""))

    def test_should_export_with_the_platforms_default_branch_or_main_without_one(self):  # v410
        d = self.tmp()
        for plat, want in ((mock.Mock(default_branch=lambda: "master"), "master"), (None, "main")):
            run = self.stub(d / want)
            run.plat = plat
            with self.subTest(want), mock.patch.object(gatebox, "export") as export, mock.patch.object(gatebox, "run", return_value=0):
                run.gate_container(d / want / "gate-0.out", {})
            self.assertEqual(export.call_args[1]["branch"], want)

    def test_should_read_a_skipped_row_as_todo(self):
        text = "### Gates\n- G1: pass (ok)\n- G2: skipped (out of scope)\n- verdict: ready (1 passed, 1 out of scope)\n"
        self.assertEqual(board_model.parse_gate_rows(text), [("G1", "ok"), ("G2", "todo")])

    def test_should_scope_the_container_run_to_the_run_base(self):
        d = self.tmp()
        run = self.stub(d)
        with mock.patch.object(gatebox, "export") as export, mock.patch.object(gatebox, "run", return_value=0) as box:
            self.assertEqual(run.gate_container(d / "gate-0.out", {}), 0)
        self.assertEqual(export.call_args[1]["base"], run.base)
        self.assertEqual(box.call_args[0][0][-2:], ["--scope", run.base])
        self.assertEqual(box.call_args[0][0][0], "docker")

    def test_should_run_every_row_when_the_base_kit_is_contract_1(self):
        d = self.tmp()
        box, host = self.argvs(self.stub(d, contract=None, version="0.14.0"), d)  # v0.14.0: no CONTRACT file, no --scope
        self.assertEqual(box[-2], "--file")
        self.assertNotIn("--scope", host)

    def test_should_run_every_row_when_the_base_kit_names_no_contract(self):
        self.assertFalse(gatebox.takes_scope(self.stub(self.tmp(), contract=None).base_wt))

    def test_should_scope_both_runs_when_the_base_gates_py_knows_scope(self):
        d = self.tmp()
        run = self.stub(d)
        box, host = self.argvs(run, d)
        self.assertEqual(box[-2:], ["--scope", run.base])
        self.assertTrue(host.rstrip().endswith("'--scope', '%s']" % run.base), host)

    def pr(self, run, d):
        """assemble.pr on the stub run, its last round green and scoped: (the ready.py argv, the run after pr())."""
        a = type("A", (assemble.Assemble,), {"summary": lambda s: "summary", "what_and_why": lambda s: "### What and why"})()
        a.__dict__.update(vars(run))
        out = d / "gate-0.out"
        out.write_text("### Gates\n- G1: pass (ok)\n- G2: skipped (out of scope)\n- commit: %s\n- verdict: ready (1 passed, 1 out of scope)\n"
                       % run.head[:7])
        a.outputs, a.runs, a.last_report, a.round, a.rows, a.complexity, a.tier_reviewer, a.tier_text = [out], d / "runs", \
            "### Behaviour\n- a change\n", 0, [], None, None, "### Risk tier"
        a.review_model = None  # dispatch_once's record of the model a review ran; None: the Review block names runners.inspector
        a.cfg["runners"] = {r: {"model": "claude-opus-5-5"} for r in ("builder", "planner", "inspector")}
        a.plat, a.stop, a.words, a.feature, a.n, calls = None, None, "a change", "f", 1, []
        a.kit = lambda script, *args: calls.append((script, args)) or mock.Mock(returncode=0, stdout="### Readiness\n- verdict: ready", stderr="")
        a.pr()
        return dict(calls)["ready.py"], a

    def test_should_ask_ready_py_for_the_scoped_check_when_the_round_was_scoped(self):
        d = self.tmp()
        args, a = self.pr(self.stub(d), d)
        self.assertEqual(args, ("--specs", ".specs", "--range", "%s...%s" % (a.base, a.head), "--scoped", "--pr", str(a.runs / "pr.md")))
        self.assertIsNone(a.stop)  # ready: no draft, no halt
        self.assertIn("- verdict: ready (1 passed, 1 out of scope)", (a.runs / "pr.md").read_text())

    def test_should_ask_ready_py_for_the_strict_check_when_the_round_ran_every_row(self):
        d = self.tmp()
        args, a = self.pr(self.stub(d, contract=None, version="0.14.0"), d)
        self.assertNotIn("--scoped", args)


class RowsTest(unittest.TestCase):
    def test_should_read_the_commands_when_the_table_has_gate_and_command_columns(self):
        text = "intro\n\n| Gate | Command |\n|---|---|\n| G1 | `sh a.sh` |\n| G2 | `sh b.sh \\| cat` |\n\nafter\n"
        self.assertEqual(gatebox.rows(text), ["sh a.sh", "sh b.sh | cat"])

    def test_should_read_none_when_there_is_no_gates_table(self):
        self.assertFalse(gatebox.rows("| Name | Value |\n|---|---|\n| a | `b` |\n"))


class MavenTest(unittest.TestCase):
    """runs_maven and argv(m2=): the gates' Maven cache is mounted only where a Gates row runs Maven (v263)."""
    def base(self, text):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        if text is not None:
            (d / ".specs/steering").mkdir(parents=True)
            (d / ".specs/steering/spec-rules.md").write_text(text)
        return d

    def test_should_mount_the_cache_when_a_row_runs_mvnw(self):
        self.assertTrue(gatebox.runs_maven(self.base("| Gate | Command |\n|---|---|\n| G1 | `./mvnw -B verify` |\n")))

    def test_should_not_mount_it_when_no_row_runs_maven(self):
        text = "Maven is the build tool (mvn).\n\n| Gate | Command |\n|---|---|\n| G1 | `sh tests/gates.sh --only G1` |\n"
        self.assertFalse(gatebox.runs_maven(self.base(text)))

    def test_should_mount_it_when_the_rules_cannot_be_read(self):
        self.assertTrue(gatebox.runs_maven(self.base(None)))

    def test_should_drop_only_the_cache_mount_when_m2_is_false(self):
        args = ("n", "img", "4g", 6, "/base", "/exp", 60)
        full, lean = gatebox.argv(*args), gatebox.argv(*args, m2=False)
        k = full.index("specter-acme-m2:/m2ro:ro")
        self.assertEqual(full[k - 1], "-v")
        self.assertEqual(lean, full[:k - 1] + full[k + 1:])


if __name__ == "__main__":
    unittest.main()
