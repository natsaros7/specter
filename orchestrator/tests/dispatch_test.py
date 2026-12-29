"""The AI-run budget (o3, REQ-V280-05): retries run outside max_dispatches, the network retry runs once also at the cap, and the
cap halts budget-build or budget-review at that step's manager rung. The backoff variable parses with a fallback (v263).
The real dispatch_once and PassList.write_list around a stubbed agent run: nothing runs. Run: python3 dispatch_test.py"""
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build  # noqa: E402
import core  # noqa: E402
import meeting  # noqa: E402
import dispatch  # noqa: E402
import escalation  # noqa: E402
import passlist  # noqa: E402
import prepare  # noqa: E402
from halt import Halt  # noqa: E402


class Line(passlist.PassList, dispatch.Dispatch):
    """A task line whose agent run writes a numbered report; a dispatch named in `net` dies on a network error instead."""
    templates, egress, passlist = {"t": "x", "passlist": "x"}, None, "passlist.md"

    def __init__(self, cap=7, net=()):
        tmp = Path(tempfile.mkdtemp())
        self.task_wt, self.reports, self.outbox = tmp, tmp / "reports", tmp / "outbox"
        self.reports.mkdir(), self.outbox.mkdir()
        self.cfg = {"max_dispatches": cap, "runtime": "host", "timeout_s": 60, "runners": {r: {} for r in ("builder", "planner", "inspector")}}
        self.dispatches, self.net, self.names, self.journal = 0, set(net), [], mock.Mock()

    def run(self, role, runner, prompt, cwd, report, timeout, journal, box=None, logbase=None):
        self.names.append(Path(report).parent.name)
        self.runners = getattr(self, "runners", []) + [runner]
        if self.names[-1] in self.net:
            Path(f"{logbase}.stdout").write_text("ECONNRESET\n")
            return {"rc": 1, "timed_out": False, "report_exists": False}
        Path(report).write_text("1. ok\n")
        return {"rc": 0, "timed_out": False, "report_exists": True}

    card = task_line = spec = hygiene_note = lambda self, *a: ""
    hygiene_cfg = usage = box = lambda self, *a: None
    snapshot = verify = lambda self, *a: {"task": 0}


class Budget(unittest.TestCase):
    def setUp(self):
        self.sleep = mock.patch.object(dispatch.time, "sleep").start()
        mock.patch.object(dispatch, "stop_requested", lambda: False).start()
        self.addCleanup(mock.patch.stopall)

    def line(self, **kw):
        r = Line(**kw)
        mock.patch.object(dispatch, "run_role", r.run).start()
        return r

    def capped(self, r, role, name):
        with self.assertRaises(Halt) as h:
            r.dispatch(role, "t", name, None)
        return h.exception

    def test_should_run_a_whole_line_and_two_retries_when_the_cap_is_seven(self):
        r = self.line(net={"build-2"})
        r.write_list("passlist", "")
        r.write_list("passlist-cites", "a FAIL line")
        for i in (1, 2, 3):
            r.dispatch("builder" if i < 3 else "planner", "t", f"build-{i}", None)
            r.dispatch("inspector", "t", f"review-{i}", None)
        self.assertEqual(r.names, ["passlist", "passlist-cites", "build-1", "review-1", "build-2", "build-2-retry", "review-2",
                                   "build-3", "review-3"])
        self.assertEqual((r.dispatches, r.retries), (9, 2))

    def test_should_halt_budget_review_at_the_inspection_manager_when_the_cap_refuses_a_review(self):
        r = self.line(cap=2)
        r.dispatch("builder", "t", "b1", None), r.dispatch("builder", "t", "b2", None)
        h = self.capped(r, "inspector", "r1")
        self.assertEqual((h.kind, h.reason), ("budget-review", "max_dispatches (2) reached before inspector"))
        self.assertEqual(escalation.rung(h.kind), escalation.INSPECTION)
        self.assertEqual(escalation.cause(h.kind, h.cause), escalation.CORRECT)
        self.assertEqual(escalation.action(h.kind)[0], "AI-run budget spent")
        self.assertEqual(r.names, ["b1", "b2"])

    def test_should_halt_budget_build_at_the_build_manager_when_the_cap_refuses_a_build(self):
        for role in ("builder", "planner"):
            r = self.line(cap=2)
            r.dispatch("inspector", "t", "p", None), r.dispatch("inspector", "t", "r1", None)
            h = self.capped(r, role, "b1")
            self.assertEqual((h.kind, h.reason), ("budget-build", f"max_dispatches (2) reached before {role}"))
            self.assertEqual(escalation.rung(h.kind), escalation.BUILD)
            self.assertEqual(escalation.cause(h.kind, h.cause), escalation.CORRECT)
            self.assertEqual(escalation.action(h.kind)[0], "AI-run budget spent")

    def test_should_retry_a_network_fault_once_at_the_cap(self):
        r = self.line(cap=2, net={"b2"})
        r.dispatch("builder", "t", "b1", None)
        self.assertEqual(r.dispatch("builder", "t", "b2", None), "1. ok\n")
        self.assertEqual(r.names, ["b1", "b2", "b2-retry"])
        self.assertEqual(self.capped(r, "inspector", "r1").kind, "budget-review")

    def test_should_count_no_retry_when_the_retry_halts_before_it_runs(self):  # a retry counted with no dispatch would widen the cap
        r = self.line()
        (r.outbox / "b1-retry").mkdir()
        with self.assertRaises(Halt):
            r.dispatch_once("builder", "t", "b1-retry", None, True)
        self.assertEqual((r.dispatches, r.retries), (0, 0))

    def test_should_keep_a_second_network_fault_as_infra(self):
        r = self.line(net={"b1", "b1-retry"})
        self.assertEqual(self.capped(r, "builder", "b1").kind, "infra")
        self.assertEqual(r.names, ["b1", "b1-retry"])

    def test_should_still_run_and_retry_a_seat_at_the_cap(self):
        seat = next(iter(dispatch.SEATS.values()))
        r = self.line(cap=1, net={"s"})
        r.dispatch("builder", "t", "b1", None)
        self.assertEqual(r.dispatch(seat, "t", "s", None), "1. ok\n")
        self.assertEqual(r.names, ["b1", "s", "s-retry"])

    def test_should_run_a_board_lens_at_the_cap_on_runners_planner(self):  # [REQ-V480-03]: read-only, outside the cap, as a seat
        r = self.line(cap=1)
        r.cfg["runners"]["planner"] = {"cmd": ["planner"]}
        r.dispatch("builder", "t", "b1", None)
        self.assertEqual(r.dispatch_once("board", "t", "lens-planner", None), "1. ok\n")
        self.assertEqual((r.names, r.runners[-1]), (["b1", "lens-planner"], {"cmd": ["planner"]}))

    def test_should_halt_a_board_lens_that_changes_the_task_worktree(self):
        r = self.line()
        r.verify = lambda who: {"task": 1}  # the task worktree differs after the run
        with self.assertRaises(Halt) as h:
            r.dispatch_once("board", "t", "lens-build", None)
        self.assertEqual((h.exception.kind, h.exception.reason), ("tripwire", "worker changed something outside its worktree (board: task worktree)"))
        self.assertEqual(r.dispatch_once("builder", "t", "b1", None), "1. ok\n")  # a writer may change it

    def test_should_count_a_board_lens_cost_on_runners_planner(self):
        r = self.line()
        r.cfg["runners"]["planner"], r.cost, r.reported = {"cmd": ["claude", "--permission-mode", "default"]}, 0.0, 0
        logs = r.reports / "lens-ops.md"
        Path(f"{logs}.stdout").write_text('{"type":"result","total_cost_usd":0.25,"usage":{"input_tokens":1,"output_tokens":2}}\n')
        dispatch.Dispatch.usage(r, "board", logs)
        self.assertEqual((r.cost, r.reported), (0.25, 1))

    def test_should_give_the_boards_call_to_the_four_task_prompts(self):  # [REQ-V480-04]: inline, empty when there is none
        r = self.line(cap=20)
        r.templates = {t: (Path(dispatch.__file__).parent / "prompts" / f"{t}.md").read_text() for t in ("builder", "planner-fix", "passlist", "inspector")}
        r.cfg["runners"]["builder"], r.guarded, r.held_brief = {"model": "m"}, lambda *a: [], lambda: ""
        for call in ("THE-BOARD-CALL", meeting.CARRY_RELEASE.format("r0") + "\nTHE-SEAT-RECORD", ""):  # [REQ-V520-01] the seat's label
            r.board_call = call
            for t in r.templates:
                r.dispatch_once("builder", t, f"{t}-{len(call)}", None)
                text = (r.reports / f"{t}-{len(call)}.prompt.md").read_text()
                self.assertEqual((call in text, "{board_call}" in text), (True, False), t)

    def test_should_sleep_the_default_when_the_wait_is_not_a_number(self):
        for bad in ("abc", "-1", "301", "nan"):
            self.sleep.reset_mock()
            with mock.patch.dict(os.environ, {"SPECTER_RETRY_WAIT_S": bad}):
                self.line(net={"b"}).dispatch("builder", "t", "b", None)
            self.sleep.assert_called_once_with(dispatch.RETRY_WAIT_S)

    def test_should_sleep_a_valid_wait(self):
        with mock.patch.dict(os.environ, {"SPECTER_RETRY_WAIT_S": "0"}):
            self.line(net={"b"}).dispatch("builder", "t", "b", None)
        self.sleep.assert_called_once_with(0.0)


class BoxGone(unittest.TestCase):
    """#656: SPECTER_BOX_GONE_S bounds the wait for a killed box to stop (the selftest's lingering box sets 0.5); a bad value keeps
    the default. The fake inspect always says the box runs, so _box_kill raises at the deadline; the clock moves only in sleep."""
    def waited(self, env):
        clock = [0.0]
        running = mock.Mock(return_value=mock.Mock(returncode=0, stdout="true\n", stderr=""))
        with mock.patch.dict(os.environ, env), mock.patch.object(core.subprocess, "run", running), \
                mock.patch.object(core.time, "monotonic", lambda: clock[0]), \
                mock.patch.object(core.time, "sleep", lambda s: clock.__setitem__(0, clock[0] + s)):
            with self.assertRaises(RuntimeError):
                core._box_kill("box", {})
        return clock[0]

    def test_should_wait_the_given_seconds_for_a_killed_box_when_the_wait_is_valid(self):
        self.assertEqual((self.waited({"SPECTER_BOX_GONE_S": "1"}), self.waited({"SPECTER_BOX_GONE_S": "0"})), (1.0, 0.0))

    def test_should_wait_the_default_for_a_killed_box_when_the_wait_is_not_a_number_in_range(self):
        for bad in ("abc", "-1", "301", "nan", ""):
            self.assertEqual(self.waited({"SPECTER_BOX_GONE_S": bad}), 5.0, bad)


class BoxPath(unittest.TestCase):
    """#830: a write the box's agent never makes (it asks for a grant a headless run never gets) stops as box-path: before any
    dispatch when the task names the path, and with that cause, not spec, when the writer's dispatch hit the refusal anyway."""
    WRITE = {"tool_name": "Write", "tool_use_id": "t1", "tool_input": {"file_path": "/work/task/.github/workflows/stack.yml", "content": "on: push"}}

    def stdout(self, *denials):
        report = Path(tempfile.mkdtemp()) / "build-0.md"
        Path(f"{report}.stdout").write_text(json.dumps({"type": "result", "total_cost_usd": 0.1, "permission_denials": list(denials)}) + "\n")
        return report

    def test_should_record_the_file_of_a_denied_write_and_keep_it_for_the_station(self):
        r = Line()
        r.cost, r.reported, r.cfg["runners"]["builder"]["cmd"] = 0, 0, []
        dispatch.Dispatch.usage(r, "builder", self.stdout(self.WRITE, {"tool_name": "Bash", "tool_use_id": "t2", "tool_input": {"command": "ls"}}))
        tools = r.journal.write.call_args_list[0].kwargs
        self.assertEqual(tools["denials"], [{"tool": "Write", "file": "/work/task/.github/workflows/stack.yml"}, {"tool": "Bash", "cmd": "ls"}])
        self.assertEqual(r.denied, ["/work/task/.github/workflows/stack.yml"])

    def test_should_not_keep_a_denied_read_as_a_refused_write(self):  # a Read deny rule (`**/*.key`) is no file the box could not land
        r = Line()
        r.cost, r.reported, r.cfg["runners"]["builder"]["cmd"] = 0, 0, []
        read = {"tool_name": "Read", "tool_use_id": "t3", "tool_input": {"file_path": "/work/task/src/test/resources/server.key"}}
        dispatch.Dispatch.usage(r, "builder", self.stdout(read, {**self.WRITE, "tool_name": "Edit"}))
        self.assertEqual(r.denied, ["/work/task/.github/workflows/stack.yml"])

    def prep(self, line, touches=""):
        p = Prep(line, touches)
        with self.assertRaises(Halt) as h:
            p.prepare()
        return p, h.exception

    def test_should_halt_box_path_before_the_preflight_when_the_touches_name_a_workflow_file(self):
        p, h = self.prep("3 **CI.** The stack check · after: 2", "`.github/workflows/stack.yml`, `README.md`")
        self.assertEqual((h.kind, h.cause, escalation.rung(h.kind)), ("box-path", escalation.IMPOSSIBLE, escalation.MAINTAINER))
        self.assertIn("`.github/workflows/stack.yml`", h.reason)
        self.assertIn("a human lands this file", h.reason)
        self.assertEqual(p.steps, ["setup"])

    def test_should_halt_box_path_when_the_touches_name_the_workflows_folder_with_or_without_a_slash(self):
        for folder in ("`.github/workflows/`", "`.github/workflows`", "`./.github/workflows/x.yml`"):
            self.assertEqual(self.prep("3 **CI.** The stack check", folder)[1].kind, "box-path", folder)

    def test_should_prepare_as_before_when_the_touches_name_no_path_the_box_refuses(self):
        for touches in ("`src/A.java`", "`.github/copilot-instructions.md`, `docs/workflows/ci.md`", "`docs/.github/workflows/x.yml`"):
            p = Prep("3 **CI.** Document the check", touches)
            p.prepare()
            self.assertEqual(p.steps, ["setup", "preflight", "check_gates", "jdk_prep", "node_prep", "cache_check"], touches)

    def test_should_halt_box_path_before_any_dispatch_when_the_touches_name_a_path_the_config_says_the_box_refuses(self):  # #894
        p = Prep("3 **Load.** Portable load script", "`scripts/load.sh`, `README.md`")
        p.cfg = {"box_refuses": ["*.sh"]}
        with self.assertRaises(Halt) as h:
            p.prepare()
        self.assertEqual((h.exception.kind, h.exception.cause), ("box-path", escalation.IMPOSSIBLE))
        self.assertIn("`scripts/load.sh`", h.exception.reason)
        self.assertEqual(p.steps, ["setup"])

    def test_should_name_the_box_guard_when_the_writer_asks_after_a_refused_write_the_config_lists(self):  # #894
        b = Built(["/work/task/scripts/load.sh"])
        b.cfg = {"box_refuses": ["*.sh"]}
        with self.assertRaises(Halt) as h:
            b.build()
        self.assertEqual((h.exception.kind, h.exception.cause), ("box-path", escalation.IMPOSSIBLE))

    def test_should_prepare_as_before_when_only_the_task_text_names_a_workflow(self):  # the split box-path's own action suggests
        p = Prep("2 **Script.** Add `scripts/ci.sh` · after: 1\n  Verify: `.github/workflows/ci.yml` calls it", "`scripts/ci.sh`")
        p.prepare()
        self.assertEqual(p.steps, ["setup", "preflight", "check_gates", "jdk_prep", "node_prep", "cache_check"])

    def built(self, denied):
        b = Built(denied)
        with self.assertRaises(Halt) as h:
            b.build()
        return h.exception

    def test_should_name_the_box_guard_not_the_spec_when_the_writer_asks_after_a_refused_workflow_write(self):
        h = self.built(["/work/task/.github/workflows/stack.yml"])
        self.assertEqual((h.kind, h.cause), ("box-path", escalation.IMPOSSIBLE))
        self.assertIn("`.github/workflows/*`", h.reason)
        self.assertIn("settle", escalation.action(h.kind)[1])
        text = escalation.brief("f", 3, h.reason, h.kind, 0, 2, "$0.22", "/sb", None, [], Built.REPORT)
        self.assertIn("land `.github/workflows/stack.yml` by hand?", text)  # the writer's question and draft reach the maintainer

    def test_should_keep_a_spec_decision_when_the_refused_write_is_outside_the_task(self):
        h = self.built(["/work/other/src/A.java", "/work/task2/A.java", "/work/task", "/work/task/../x", "src/A.java", "/etc/hosts"])
        self.assertEqual((h.kind, h.cause), ("decision", escalation.SPEC))

    def test_should_name_the_refused_file_and_the_config_key_when_no_glob_knows_it(self):  # an account rule nobody listed yet
        b = Built(["/work/task/scripts/load.sh", "/work/task/./scripts/load.sh", "/etc/hosts"])
        with self.assertRaises(Halt) as h:
            b.build()
        self.assertEqual((h.exception.kind, h.exception.cause), ("box-path", escalation.IMPOSSIBLE))
        self.assertIn("`scripts/load.sh`", h.exception.reason)
        self.assertIn("`box_refuses`", h.exception.reason)
        self.assertNotIn("/etc/hosts", h.exception.reason)
        self.assertEqual(h.exception.reason.count("scripts/load.sh"), 1)


class Prep(prepare.Prepare):
    """prepare() with its steps recorded and the task's line and Touches given."""
    def __init__(self, line, touches):
        self.line, self.touches, self.steps, self.n, self.cfg = line, touches, [], 3, {}

    def task_line(self):
        return self.line

    def touched_paths(self):
        return re.findall(r"`([^`]+)`", self.touches)

    def __getattribute__(self, name):
        if name in ("setup", "preflight", "check_gates", "jdk_prep", "node_prep", "cache_check"):
            return lambda: self.steps.append(name)
        return object.__getattribute__(self, name)


class Built(build.Build):
    """build() round 0 whose builder report asks a decision; the dispatch's denied writes given."""
    round, head, base, plat, feedback, outputs, done, task_wt, ident = 0, "h", "b", None, "", [], "", Path("/work/task"), ()
    REPORT = "### Decision needed\nThe box refused the write: land `.github/workflows/stack.yml` by hand?\n"

    def __init__(self, denied):
        self.denied_after, self.cfg = denied, {}

    def dispatch(self, *a, **k):
        self.denied = self.denied_after
        return self.REPORT

    def commit(self, *a):
        pass

    def trust_check(self):
        pass



OPUS, SONNET = "claude-opus-5-5", "claude-sonnet-5-5"


class PassListModel(unittest.TestCase):
    """#656 P2: `passlist_model` moves only the pass list; reviews keep runners.inspector (REQ-V430-16)."""
    def setUp(self):
        mock.patch.object(dispatch, "stop_requested", lambda: False).start()
        self.addCleanup(mock.patch.stopall)

    def line(self, pm, cmd=("claude", "-p", "--model", OPUS)):
        r = Line()
        r.cfg["runners"]["inspector"] = {"cmd": list(cmd), "model": OPUS, "report": "file", "env_pass": []}
        if pm:
            r.cfg["passlist_model"] = pm
        r.ran, run = [], r.run
        mock.patch.object(dispatch, "run_role", lambda role, runner, *a, **k: r.ran.append(runner["cmd"]) or run(role, runner, *a, **k)).start()
        return r

    def test_should_write_the_pass_list_on_passlist_model_and_review_on_the_inspector(self):
        r = self.line(SONNET)
        r.write_list("passlist", "")
        r.dispatch("inspector", "t", "review-1", None)
        self.assertEqual(r.ran, [["claude", "-p", "--model", SONNET], ["claude", "-p", "--model", OPUS]])
        self.assertEqual(r.cfg["runners"]["inspector"]["model"], OPUS)  # the config is not changed in place

    def test_should_write_the_pass_list_on_the_inspector_when_passlist_model_is_its_model_or_unset(self):
        for pm in (None, OPUS):
            r = self.line(pm)
            r.write_list("passlist", "")
            self.assertEqual(r.ran, [["claude", "-p", "--model", OPUS]], pm)

    def test_should_halt_as_a_decision_when_the_inspector_command_names_no_model_to_swap(self):
        r = self.line(SONNET, cmd=("sh", "-c", "exec claude -p"))
        with self.assertRaises(Halt) as h:
            r.write_list("passlist", "")
        self.assertEqual((h.exception.kind, h.exception.cause), ("decision", escalation.ENVIRONMENT))
        self.assertEqual(r.ran, [])

if __name__ == "__main__":
    unittest.main(verbosity=0)
