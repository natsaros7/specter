"""organize (v280 task 2): a story hold at a manager rung asks its seat (StorySeat, [REQ-V280-03]); a factory defect asks none and is
filed ([REQ-V280-04]). The seat runs fakes/manager.py in place of a box. Run: python3 -B operations_seat_test.py, or through
operations_test.py, which runs these cases too (o30's head)."""
import importlib.util
import io
import json
import subprocess
import sys
import unittest
from unittest import mock

sys.dont_write_bytecode = True
from operations_test import BOX, GUARD, O, Base, Plat  # noqa: E402  (it puts the orchestrator on sys.path)
import core  # noqa: E402
import escalation  # noqa: E402
import operations  # noqa: E402
import organize  # noqa: E402
import spec_station  # noqa: E402

CFG = {"runtime": "container", "box_image": BOX, "gate_image": None, "timeout_s": 60, "egress_allow": [],
       "runners": {"planner": {"model": "claude-opus-5-5", "cmd": ["claude"], "env_pass": []}}}


class SeatPlat(Plat):
    """Plat with the label and issue calls a hold makes."""
    bot, bot_user_id, issue = "factory", None, None

    def __init__(self, *a):
        super().__init__(*a)
        self.labels, self.issues = [], []

    def add_label(self, n, label):
        self.labels.append((n, label))

    def find_issue(self, label, obj, key):
        return next((i for i in self.issues if i[3:] == (obj, key)), None)

    def create_issue(self, title, text, label, obj, key):
        self.issues.append((title, text, label, obj, key))


class FakeSeat(spec_station.StorySeat):
    """The real seat but its dispatch: fakes/manager.py answers in the outbox, and only once escalation.md is in the work dir."""
    mode, seen = "release", []

    def dispatch_once(self, role, template, name, cwd, **fields):
        report = self.outbox / name / "report.md"
        report.parent.mkdir()
        subprocess.run([sys.executable, str(O / "fakes/manager.py"), self.mode], input=f"REPORT: {report}\n", text=True, capture_output=True)
        FakeSeat.seen.append((self.work.name, fields["brief"], self.task_line()))
        return report.read_text() if report.is_file() else ""


class StorySeatTest(Base):
    def setUp(self):
        super().setUp()
        repo = self.tmp / "owned"
        repo.mkdir()
        git = lambda *a: subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *a],  # noqa: E731
                                        capture_output=True, text=True, check=True).stdout.strip()
        (repo / "README.md").write_text("x\n")
        git("init", "-q")
        git("add", "-A")
        git("commit", "-q", "-m", "x")
        self.plat = SeatPlat(self.tmp, repo, git("rev-parse", "HEAD"))
        FakeSeat.mode, FakeSeat.seen = "release", []
        for p in (mock.patch.object(spec_station, "StorySeat", FakeSeat), mock.patch.object(spec_station.egress, "start", lambda *a: None)):
            p.start()
            self.addCleanup(p.stop)

    def hold(self, kind="gate-limit", stage="close", run="t", dry=False, **kw):
        self.journal = core.Journal(run, root=self.tmp / "state")
        o = organize.Organizer(self.plat, self.journal, dry, {**CFG, **kw.pop("cfg", {})}, self.tmp)
        return o.hold(organize.Held(7, "gates at the story tip abc: timed out after 60s", kind, "read the output named",
                                    cause=kw.pop("cause", None), **kw), stage)

    def comment(self):
        return self.plat.posts[-1][3] if self.plat.posts else ""

    def held_rungs(self):  # #701 C: the rung each organize_held line journals
        return [json.loads(l)["rung"] for l in self.events().splitlines() if '"organize_held"' in l]

    def test_should_release_with_one_comment_no_label_and_exit_0_when_the_seat_releases(self):
        self.assertEqual(self.hold(), 0)
        rel = [json.loads(l) for l in self.events().splitlines() if '"story_released"' in l]
        self.assertEqual([(e["repo"], e["issue"], e["stage"]) for e in rel], [("o/r", 7, "close")])
        self.assertEqual((len(self.plat.posts), self.plat.labels), (1, []))
        self.assertIn("Decided by: build-manager", self.comment())

    def test_should_go_to_the_board_with_no_dispatch_when_the_stage_was_released_once(self):
        self.hold()
        self.assertEqual(self.hold(run="t2"), 1)
        self.assertEqual((len(FakeSeat.seen), self.plat.labels), (1, [(7, "specter:escalated")]))
        self.assertIn("- rung: board", self.comment())
        self.assertEqual(self.held_rungs(), ["board"])  # the journal says where the post went, not the kind's own build manager
        self.assertIn("released this story stage once, so it goes to the Board", self.comment())  # no task wording, no reset
        self.assertIn('"manager_skipped"', self.events())
        self.hold(stage="tasks", run="t3")  # another stage of the story still has its one release
        self.assertEqual(len(FakeSeat.seen), 2)

    def test_should_journal_the_hold_when_a_kill_ends_the_seat(self):  # #701: SystemExit(143) passes ask's `except Exception`
        with mock.patch.object(FakeSeat, "dispatch_once", side_effect=SystemExit(143)), self.assertRaises(SystemExit):
            self.hold()
        self.assertEqual((self.plat.labels, self.held_rungs()), ([(7, "specter:escalated")], ["build manager"]))

    def test_should_hold_at_the_board_with_the_record_when_the_seat_says_board(self):
        FakeSeat.mode = "board"
        self.assertEqual(self.hold(), 1)
        self.assertEqual(self.plat.labels, [(7, "specter:escalated")])
        self.assertIn("- rung: board", self.comment())
        self.assertEqual(self.held_rungs(), ["board"])
        self.assertIn("Manager's decision", self.comment())

    def test_should_dispatch_in_its_own_work_dir_after_the_brief_and_keep_the_tip_output(self):
        out = self.tmp / "state/work/t/gates-abc.out"  # where tip_run writes it: the hold's reason names it
        out.parent.mkdir(parents=True)
        out.write_text("timed out\n")
        self.hold()
        work, brief, task = FakeSeat.seen[0]
        self.assertEqual((work, task), ("t-seat", "story #7, stage close"))
        self.assertIn("# Escalation: story #7, stage close", brief)
        self.assertIn("- cause: environment\n- rung: build manager", brief)
        self.assertTrue(out.is_file())
        self.assertFalse((self.tmp / "state/work/t-seat").exists())

    def test_should_dispatch_no_seat_for_a_board_rung_a_red_tip_a_dry_run_or_a_host_runtime(self):
        self.assertEqual(self.hold("decision", cause=escalation.SPEC), 1)
        self.assertEqual(self.hold("gates", seat=False), 1)
        self.assertEqual(self.hold(dry=True), 1)
        self.assertEqual(self.hold(cfg={"runtime": "host"}), 1)
        self.assertEqual(FakeSeat.seen, [])
        self.assertIn("- rung: build manager", self.comment())

    def test_should_label_the_story_at_its_rung_when_the_seat_setup_raises(self):
        self.plat.sha = None  # setup: the platform remote has no default branch
        self.assertEqual(self.hold("infra", stage="spec"), 1)
        self.assertEqual(self.plat.labels, [(7, "specter:escalated")])
        self.assertIn("- rung: operations manager", self.comment())
        self.assertIn("the seat gave no answer", self.comment())
        self.assertIn('"manager_failed"', self.events())

    def test_should_file_a_factory_defect_and_consult_no_seat(self):
        self.assertEqual(self.hold("unexpected", stage="tasks"), 1)
        self.hold("unexpected", stage="tasks", run="t2")  # a second defect of the story: a second issue
        self.assertEqual(FakeSeat.seen, [])
        self.assertEqual([(i[0], i[2], i[3], i[4]) for i in self.plat.issues],
                         [("factory defect: story #7 (tasks)", "specter:follow-up", "defect", f"story=7 stage=tasks journal={j}") for j in ("t", "t2")])
        self.assertEqual(self.plat.labels, [(7, "specter:escalated")] * 2)

    def test_should_name_story_seats_and_factory_defects_in_the_readme_routing(self):
        text = (O / "README.md").read_text().split("### Routing by rung", 1)[1].split("\n## ", 1)[0]
        for word in ("story_released", "factory defect", "specter:follow-up", "`<run>-seat`"):
            self.assertIn(word, text)



class LinkedKitCardTest(Base):
    """v310: on a repo whose `.specs/kit` links to `../kit` (specter itself), a card that names only `kit/` paths is guarded:
    Workspace.guarded, called by card_guarded with a SimpleNamespace, adds the link's target."""
    def test_should_skip_a_card_when_it_names_only_kit_paths_under_a_linked_kit(self):
        self.owned()
        self.assertTrue(self.seat().card_guarded({"number": 7, "title": "a card", "body": "Change `kit/scripts/tiers.py`."}))

    def test_should_pick_a_card_naming_only_a_held_path_in_container_runtime(self):  # [REQ-V450-06]
        self.owned()
        card = {"number": 7, "title": "a card", "body": "Make `scripts/load.sh` portable."}
        self.assertFalse(self.seat(runtime="container").card_guarded(card))
        self.assertTrue(self.seat(runtime="host").card_guarded(card))
        self.assertTrue(self.seat(runtime="container").card_guarded({**card, "body": "Change `kit/scripts/tiers.py`."}))
        self.assertTrue(self.seat(runtime="container").card_guarded({**card, "body": "Fix `scripts/check.sh`."}))  # a Gates row names it

    def owned(self):
        import shutil
        repo = self.tmp / "owned"
        shutil.copytree(O.parent / "kit/scripts", repo / "kit/scripts", ignore=shutil.ignore_patterns("__pycache__"))
        (repo / ".specs/steering").mkdir(parents=True)  # held() reads the Gates table: with none, it holds nothing
        (repo / ".specs/steering/spec-rules.md").write_text("| Gate | Command |\n|---|---|\n| G1 | `sh scripts/check.sh` |\n")
        (repo / ".specs/kit").symlink_to("../kit")
        git = lambda *a: subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *a],
                                        capture_output=True, text=True, check=True).stdout.strip()
        git("init", "-q")
        git("add", "-A")
        git("commit", "-q", "-m", "x")
        self.plat = Plat(self.tmp, repo, git("rev-parse", "HEAD"))


class ByHandTextTest(unittest.TestCase):  # here for operations_test.py's line budget
    def test_should_name_a_task_whose_own_text_names_a_guarded_path_with_no_touches(self):  # #754
        tasks = "- [ ] 1 write `orchestrator/adr.md` and drop the settled rows — [R-1]\n- [ ] 2 b `docs/a.md` — [R-2]\n"
        lines, buildable, hand = spec_station.by_hand(tasks, "### Task 2\n- **Touches:** `docs/a.md`\n", GUARD)
        self.assertEqual((lines, buildable, hand), (["Task 1 touches orchestrator/adr.md: a by-hand task (the factory halts it on those paths)"], 2, 1))


class SpecLimitsTest(unittest.TestCase):  # here for operations_test.py's line budget
    """#786: the spec rules, which the write and the revise prompts both carry (spec_station.RULES), say what the factory can
    produce, so no acceptance asks for evidence that no Builder box, Gates row or review can give."""
    def test_should_name_the_box_the_gates_and_the_review_and_ask_each_acceptance_for_a_gate_or_the_diff(self):
        rules = spec_station.RULES.search((O / "prompts" / "spec.md").read_text())[0]
        for want in ("no Docker", "no package repository", "its cache", "Gates table", "no shell", "Acceptance", "Gates row", "diff",
                     "outside the Gates", "Out of scope"):
            self.assertIn(want, rules, want)



class SectionOneTest(unittest.TestCase):  # here for operations_test.py's line budget
    """#782: the spec rules give the report's Final PR section 1 the five parts kit/scripts/pr_body.py check reads (its PARTS and the
    before and after table), so the story PR's section 1 passes the kit's own check; the revise prompt carries the same block."""
    def test_should_name_every_part_the_body_check_reads(self):
        spec = importlib.util.spec_from_file_location("pr_body", O.parent / "kit/scripts/pr_body.py")
        pr_body = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pr_body)
        rules = spec_station.RULES.search((O / "prompts" / "spec.md").read_text())[0]
        for label, *_ in pr_body.PARTS:
            self.assertIn(f"**{label}:**", rules, label)
        self.assertIn("| Area | Before | After |", rules)


class DoneStoryTest(Base):  # here for operations_test.py's line budget
    """#782 item 3: a story whose story PR merged is skipped, and the organizer names the cleanup the bot may not do (o13: it never
    closes or deletes): close the card and delete the merged story branches, the spec branch only when a spec PR made one."""
    def choose(self, m, state="MERGED"):
        o = self.seat()
        o.picked = lambda: [("2026-01-01T00:00:00Z", {"number": 100, "body": ""}, [])]
        o.held = lambda i, ev: False
        o.marker = lambda n: (True, dict(m))
        o.pr = lambda head, num, fields="state": {"state": state} if head == "orch/f/integration" and num == "9" else None
        with mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            self.story = o.choose()
        return out.getvalue()

    def test_should_carry_the_story_and_say_nothing_while_its_story_pr_is_open(self):
        self.assertEqual(self.choose({"feature": "f", "spec_pr": "8", "story_pr": "9"}, "OPEN"), "")
        self.assertEqual(self.story.n, 100)

    def test_should_name_the_card_and_both_branches_after_a_spec_station_story(self):
        said = self.choose({"feature": "f", "spec_pr": "8", "story_pr": "9"})
        self.assertIsNone(self.story)
        self.assertIn("story #100: done (story PR #9 merged)", said)
        self.assertIn("close the card and delete orch/f/integration and orch/f/spec", said)
        self.assertIn('"why": "done"', self.events())

    def test_should_name_only_the_integration_branch_for_a_spec_line_story(self):
        said = self.choose({"feature": "f", "story_pr": "9"})
        self.assertIn("delete orch/f/integration;", said)
        self.assertNotIn("orch/f/spec", said)

if __name__ == "__main__":
    unittest.main(verbosity=2)
