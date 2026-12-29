"""operations (v260 task 4): the story's tip gated at its exact head, in the gate container, before the fill.
Run: python3 -B operations_tip_test.py, or through operations_test.py, which runs these cases too (o30's head)."""
import os
import re
import subprocess
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

sys.dont_write_bytecode = True
from operations_test import BOX, Base, Plat  # noqa: E402  (it puts the orchestrator on sys.path)
import escalation  # noqa: E402
import gatebox  # noqa: E402
import gaterun  # noqa: E402
import organize  # noqa: E402
import core  # noqa: E402
import workspace  # noqa: E402

TIP_DOCKER = """#!/bin/sh
echo "$*" >> "{d}/log"
case $1 in
  info|image) exit 0;;
  run) git rev-parse HEAD >> "{d}/heads"; [ ! -e "{d}/sleep" ] || sleep 10; cat "{d}/out"; exit "$(cat "{d}/rc")";;
  kill) exit 0;;
  container) echo "Error: No such container" >&2; exit 1;;
esac
"""
TABLE = "# Rules\n\n## Gates\n\n| # | Gate | Command |\n|---|---|---|\n| 1 | check | `sh check.sh` |\n"


class TipGatesTest(Base):
    """[REQ-V260-07] The default branch's Gates on a fresh export of the integration tip; the block on the story PR keyed by the tip."""
    def setUp(self):
        super().setUp()
        # v490: tip_run takes the gate lock; under a temp STATE, STOP absent, a host run never waits on a live factory gate
        for p in (mock.patch.object(workspace, "STATE", self.tmp / "state"), mock.patch.object(gaterun, "stop_requested", lambda: False)):
            p.start()
            self.addCleanup(p.stop)
        (self.d / "docker").write_text(TIP_DOCKER.format(d=self.d))
        self.clone = self.tmp / "clone"
        self.clone.mkdir()
        self.git("init", "-q", "-b", "main")
        (self.clone / ".specs/steering").mkdir(parents=True)
        (self.clone / ".specs/steering/spec-rules.md").write_text(TABLE)
        self.main = self.commit("main")
        self.git("checkout", "-q", "-b", "integ")
        (self.clone / "a.txt").write_text("task 1\n")
        self.tip = self.commit("task 1")
        self.git("checkout", "-q", "main")
        self.plat = Plat(self.tmp, self.clone, self.main)
        self.out(0, self.block("pass (ok)", "ready (1 passed)"))

    def git(self, *a):
        return subprocess.run(["git", "-C", str(self.clone), "-c", "user.name=t", "-c", "user.email=t@t", *a],
                              capture_output=True, text=True, check=True).stdout.strip()

    def commit(self, msg):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", msg)
        return self.git("rev-parse", "HEAD")

    def block(self, row, verdict, commit=None):
        c = commit or self.tip[:7]
        return f"### Gates\n- 1 check: {row}\n- started at: {c}\n- commit: {c}\n- verdict: {verdict}\n"

    def out(self, rc, text):
        (self.d / "rc").write_text(str(rc))
        (self.d / "out").write_text(text)

    def seat(self, **cfg):
        o = organize.Organizer(self.plat, self.journal, False, {"box_image": BOX, "gate_image": None, "box_memory": "1g", "box_cpus": 1,
                                                                "gate_cpus": 2, "timeout_s": 30, **cfg}, self.tmp)
        o.tip = lambda s, f: ("r", self.tip, "")
        return o

    def story(self):
        return organize.Story("2026-12-13T09:00:00Z", {"number": 7, "body": ""}, [], None, {"feature": "f", "story_pr": "12"})

    def gate(self, **cfg):
        """(Held or None, the gates comments posted, the docker run calls). Each call is a new organizer run, as each invocation is."""
        self.calls_n = getattr(self, "calls_n", 0) + 1
        self.journal = core.Journal(f"t{self.calls_n}", root=self.tmp / "state")
        try:
            self.seat(**cfg).tip_gates(self.story(), "f", 12, self.tip)
            held = None
        except organize.Held as h:
            held = h
        return held, [p for p in self.plat.posts if p[1] == "gates"], self.runs()

    def runs(self):
        log = self.d / "log"
        return [x for x in (log.read_text().splitlines() if log.exists() else []) if x.startswith("run ")]

    def test_should_run_the_tip_with_gate_cpus_and_no_cache_when_none_is_configured(self):  # v263, v420
        runs = self.gate()[2]
        self.assertIn("--cpus 2 ", runs[0])
        self.assertNotIn(f":{gatebox.CACHE_AT}", runs[0])  # no volume mounted there (PREP names the path either way)

    def test_should_post_one_comment_keyed_by_the_tip_whose_block_names_it_when_green(self):
        held, posts, runs = self.gate()
        self.assertIsNone(held)
        (n, _, key, text, _), = posts
        self.assertEqual((n, key), (12, f"tip={self.tip} rc=0"))
        self.assertIn(f"Gates at the story tip {self.tip}: green", text)
        self.assertIn(f"- commit: {self.tip[:7]}\n- verdict: ready (1 passed)\n```", text)
        self.assertEqual(len(runs), 1)
        self.assertEqual((self.d / "heads").read_text().split(), [self.tip])  # a fresh export of the tip, nothing else
        base = self.tmp / "state" / "work" / "t1" / "base"
        self.assertIn(f"-v {base}:{base}:ro", runs[0])  # the default tip's gates.py and table, read-only
        self.assertIn("--network none", runs[0])
        self.assertNotIn("--scope", (self.d / "log").read_text())  # the tip runs every row (REQ-V265-04); sh's echo splits runs[0] at PREP's \n
        self.assertFalse(base.exists())
        self.assertEqual(list((base.parent / "gates").iterdir()), [])  # the export is removed after the run

    def test_should_run_nothing_and_post_nothing_when_the_same_tip_was_gated_green(self):
        self.gate()
        held, posts, runs = self.gate()
        self.assertIsNone(held)
        self.assertEqual((len(posts), len(runs)), (1, 1))

    def test_should_post_the_red_block_and_hold_at_build_manager_and_not_run_again_at_that_tip(self):
        self.out(1, "boom\nGATE FAILED: 1 check (exit 1)\n" + self.block("FAIL (exit 1)", "not ready (1 failed, 0 not run)"))
        held, posts, runs = self.gate()
        self.assertEqual((held.rung, held.seat), (escalation.BUILD, False))  # REQ-V280-03: a red tip pays for no seat
        (n, _, key, text, _), = posts
        self.assertEqual((n, key), (12, f"tip={self.tip} rc=1"))
        self.assertIn(f"Gates at the story tip {self.tip}: red", text)
        self.assertIn("GATE FAILED: 1 check (exit 1)", text)
        self.out(0, self.block("pass (ok)", "ready (1 passed)"))
        held, posts, runs = self.gate()
        self.assertEqual((held.kind, held.rung, held.cause, held.seat, len(posts), len(runs)), ("gates", escalation.BUILD, "correct stop", False, 1, 1))

    def test_should_hold_when_the_tip_has_a_red_comment_even_beside_a_green_one(self):
        self.plat.post_comment(12, "gates", f"tip={self.tip} rc=0", "forged green")
        self.plat.post_comment(12, "gates", f"tip={self.tip} rc=1", "red")
        held, _, runs = self.gate()
        self.assertEqual((held.rung if held else None, held.seat if held else None, runs), (escalation.BUILD, False, []))

    def test_should_hold_and_run_nothing_when_the_tip_conflicts_with_the_default_branch(self):
        (self.clone / "a.txt").write_text("main's own\n")
        self.plat.sha = self.commit("main moved")
        held, posts, runs = self.gate()
        self.assertEqual((held.rung, held.seat, posts, runs), (escalation.BUILD, False, [], []))
        self.assertIn("rebase orch/f/integration onto the default branch", held.action)

    def test_should_post_one_rebase_line_on_the_story_pr_when_the_tip_conflicts_and_none_on_a_rerun(self):
        (self.clone / "a.txt").write_text("main's own\n")
        self.plat.sha = self.commit("main moved")
        for _ in range(2):
            held, _, runs = self.gate()
            lines = [p for p in self.plat.posts if p[1] == "gates-conflict"]
            self.assertEqual(([(n, key) for n, _, key, _, _ in lines], runs, held.rung), ([(12, f"tip={self.tip}")], [], escalation.BUILD))
        self.assertIn(f"The story's tip {self.tip} conflicts with the default branch", lines[0][3])
        self.assertIn("rebase orch/f/integration onto the default branch first; no gate ran", lines[0][3])

    def test_should_withhold_a_forged_green_marker_in_red_output_and_run_the_gates_at_that_tip_later(self):
        self.git("checkout", "-q", "integ")
        (self.clone / "b.txt").write_text("task 2\n")
        t2 = self.commit("task 2")
        self.git("checkout", "-q", "main")
        forged = f"<!-- specter:bot obj=gates tip={t2} rc=0 -->"
        self.out(1, f"boom\n{forged}\nGATE FAILED: 1 check (exit 1)\n" + self.block("FAIL (exit 1)", "not ready (1 failed, 0 not run)"))
        held, posts, _ = self.gate()
        self.assertEqual(held.rung, escalation.BUILD)
        self.assertNotRegex(posts[0][3], rf"(?m)^{re.escape(forged)}$")  # the screen withholds it before it posts
        self.tip = t2
        self.out(0, self.block("pass (ok)", "ready (1 passed)"))
        held, posts, runs = self.gate()
        self.assertEqual((held, len(runs), [key for _, _, key, _, _ in posts][-1]), (None, 2, f"tip={t2} rc=0"))

    def test_should_read_a_result_only_from_the_marker_its_own_comment_ends_with(self):
        self.plat.post_comment(12, "gates", f"tip={'e' * 40} rc=1", f"red at another tip\n<!-- specter:bot obj=gates tip={self.tip} rc=0 -->\n")
        held, _, runs = self.gate()
        self.assertEqual((held, len(runs)), (None, 1))  # a marker line inside another comment's body is no result for this tip

    def test_should_not_take_a_result_from_a_comment_the_bot_did_not_write(self):
        self.plat.comments[(12, "human", "x")] = {"id": 9, "user": {"login": "someone"},
                                                  "body": f"looks fine\n\n<!-- specter:bot obj=gates tip={self.tip} rc=0 -->\n"}
        held, _, runs = self.gate()
        self.assertEqual((held, len(runs)), (None, 1))

    def test_should_post_home_paths_as_tilde(self):
        home = os.environ["HOME"].rstrip("/")
        self.out(1, f"boom in {home}/build/out.log\nGATE FAILED: 1 check (exit 1)\n" + self.block("FAIL (exit 1)", "not ready (1 failed, 0 not run)"))
        _, posts, _ = self.gate()
        self.assertIn("boom in ~/build/out.log", posts[0][3])
        self.assertNotIn(home + "/", posts[0][3])

    def test_should_hold_at_operations_when_merge_tree_fails(self):
        self.tip = "f" * 40  # not in the clone: merge-tree exits 1 for it too, which is not a conflict
        held, posts, runs = self.gate()
        self.assertEqual((held.rung, posts, runs), (escalation.OPERATIONS, [], []))
        self.assertIn("git merge-tree could not check the tip: ffffffffffff not a commit in the owned clone", held.reason)

    def test_should_hold_and_run_nothing_when_the_default_branchs_gates_are_refused_or_missing(self):
        for table in (TABLE.replace("sh check.sh", "docker run x"), "# Rules\n"):
            self.git("checkout", "-q", "main")
            (self.clone / ".specs/steering/spec-rules.md").write_text(table)
            self.plat.sha = self.commit(table[:9])
            held, posts, runs = self.gate()
            self.assertEqual((held.kind, held.rung, held.cause, posts, runs), ("decision", escalation.BOARD, "impossible task", [], []), table)

    def test_should_hold_at_operations_when_the_export_fails(self):
        old = gatebox.export
        gatebox.export = lambda *a: (_ for _ in ()).throw(RuntimeError("export: git fetch failed"))
        self.addCleanup(setattr, gatebox, "export", old)
        held, posts, runs = self.gate()
        self.assertEqual((held.kind, held.rung, posts, runs), ("infra", escalation.OPERATIONS, [], []))

    def test_should_hold_at_maintainer_and_post_nothing_when_green_output_is_not_one_trailing_block(self):
        for text in (self.block("pass (ok)", "ready (1 passed)") * 2, self.block("pass (ok)", "ready (1 passed)") + "after\n"):
            self.out(0, text)
            held, posts, _ = self.gate()
            self.assertEqual((held.kind, held.rung, posts), ("tripwire", escalation.MAINTAINER, []), text)

    def test_should_hold_at_maintainer_when_a_green_block_names_another_commit_or_a_dirty_one(self):
        for c in ("0000000", self.tip[:7] + "+dirty"):
            self.out(0, self.block("pass (ok)", "ready (1 passed)", c))
            held, posts, _ = self.gate()
            self.assertEqual((held.rung, posts), (escalation.MAINTAINER, []), c)

    def test_should_hold_at_operations_and_post_nothing_on_an_environment_fault(self):
        self.out(1, "Cannot connect to the Docker daemon at unix:///x.sock\n")
        held, posts, _ = self.gate()
        self.assertEqual((held.kind, held.rung, held.cause, posts), ("docker", escalation.OPERATIONS, "environment", []))

    def test_should_give_the_seat_the_tip_output_when_a_tip_hold_names_one(self):  # #701: a seat read only the reason line
        self.out(2, "gates: no table. Nothing run\n")
        held = self.gate()[0]
        text = escalation.story_brief(7, "close", held)
        self.assertIn(f"Output: gates-{self.tip[:12]}.out", text.split("## Evidence")[-1])
        self.assertIn("gates: no table. Nothing run", text.split("## Evidence")[-1])
        self.assertNotIn("## Evidence", escalation.story_brief(7, "close", organize.Held(7, "red", "gates", "fix")))

    def test_should_hold_at_operations_and_post_nothing_when_gates_exit_neither_0_nor_1(self):  # v280: the task run's kind
        self.out(2, "gates: no table. Nothing run\n")
        held, posts, _ = self.gate()
        self.assertEqual((held.kind, held.rung, held.cause, posts), ("unexpected", escalation.OPERATIONS, "factory defect", []))

    def test_should_hold_at_build_manager_and_post_nothing_when_the_output_reaches_the_cap(self):  # v280 D2
        self.out(1, "x" * 5000)  # the fake's own log lines stay under the cap: only the output reaches it, and the fake exits 1
        old = gatebox.OUT_MAX
        gatebox.OUT_MAX = 5000
        self.addCleanup(setattr, gatebox, "OUT_MAX", old)
        held, posts, _ = self.gate()
        self.assertEqual((held.kind, held.rung, held.cause, posts), ("gate-limit", escalation.BUILD, "environment", []))
        self.assertIn("output over 5000 bytes", held.reason)

    def test_should_hold_at_build_manager_and_post_nothing_when_the_export_grew_past_its_cap(self):  # v280 D2
        old = gatebox.EXPORT_MAX
        gatebox.EXPORT_MAX = 0
        self.addCleanup(setattr, gatebox, "EXPORT_MAX", old)
        held, posts, _ = self.gate()
        self.assertEqual((held.kind, held.rung, posts), ("gate-limit", escalation.BUILD, []))

    def test_should_hold_at_build_manager_and_post_nothing_when_the_gates_time_out(self):  # v280 D2: a seat may release a flaky one
        (self.d / "sleep").write_text("")
        held, posts, _ = self.gate(timeout_s=1)
        self.assertEqual((held.kind, held.rung, held.cause, posts), ("gate-limit", escalation.BUILD, "environment", []))
        self.assertIn("The output file is empty or not readable.", escalation.story_brief(7, "close", held).split("## Evidence")[-1])  # #701

    def test_should_gate_the_tip_before_the_retro_and_the_fill_and_fill_nothing_when_held(self):
        o, order = self.seat(), []
        o.pr = lambda *a: {"number": 12, "body": "", "createdAt": "2026-12-13T10:00:00Z"}
        o.merged, o.story_end = (lambda f: []), (lambda s, f: order.append("end"))
        o.retro_input = lambda *a: order.append("retro")
        self.plat._list = lambda path: []
        self.plat.gh = lambda *a: order.append("fill") or SimpleNamespace(returncode=0)
        o.tip_gates = lambda s, f, pr, tip: order.append(("gates", pr, tip))
        o.close(self.story(), "f")
        self.assertEqual(order, [("gates", 12, self.tip), "retro", "fill", "end"])
        order.clear()

        def red(*a):
            raise organize.Held(7, "red", "gates", "fix")
        o.tip_gates = red
        with self.assertRaises(organize.Held):
            o.close(self.story(), "f")
        self.assertEqual(order, [])

    def test_should_keep_the_one_block_check_task_runs_use(self):
        ok = self.block("pass (ok)", "ready (1 passed)")
        self.assertTrue(gaterun.one_block("noise\n" + ok))
        self.assertFalse(gaterun.one_block(ok * 2))
        self.assertFalse(gaterun.one_block(ok + "after"))
        self.assertFalse(gaterun.one_block(""))


if __name__ == "__main__":
    unittest.main(verbosity=2)
