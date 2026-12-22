"""operations (v260 task 1): the floor preflight, the card's path reader and guard, the spec guard's task check; story end's cases
are in operations_end_test.py and the tip gate run's in operations_tip_test.py, run from here too.
Run: python3 -B operations_test.py (one line per case)."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
O = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(O))
import operations  # noqa: E402
import organize  # noqa: E402
import core  # noqa: E402
import platform_gh  # noqa: E402
import spec_station  # noqa: E402

BOX = "specter-box:0.2"
FAKE_DOCKER = """#!/bin/sh
echo "$*" >> "{d}/log"
case $1 in
  info) [ ! -e "{d}/nodocker" ] || exit 1;;
  image) for n; do :; done; grep -qx "$n" "{d}/images" 2>/dev/null || exit 1;;
  build) [ ! -e "{d}/buildfail" ] || exit 1; echo "$3" >> "{d}/images";;
  ps) cat "{d}/containers" 2>/dev/null;;
  network) [ "$2" = ls ] && cat "{d}/networks" 2>/dev/null; [ "$2" != rm ] || [ ! -e "{d}/rmfail" ] || exit 1;;
  volume) [ "$2" = ls ] && cat "{d}/volumes" 2>/dev/null; [ "$2" != rm ] || [ ! -e "{d}/rmfail" ] || exit 1;;
  rm) [ ! -e "{d}/rmfail" ] || exit 1;;
esac
"""


class Plat:
    """The platform calls the seat makes, recorded. repo is the slug; clone stands for the owned clone."""
    def __init__(self, root, clone=None, sha=None):
        self.dir, self.repo, self.clone, self.sha, self.posts, self.comments = root, "o/r", clone, sha, [], {}

    def fetch(self, ref):
        return self.sha

    def owned(self):
        return self.clone

    def heads(self, prefix):
        return [prefix + "task-1"]

    def _env(self):
        return {"PATH": os.environ["PATH"], "GH_TOKEN": "tok"}

    def check(self):
        pass

    def is_our_bot(self, user):
        return (user or {}).get("login") == "factory[bot]"

    def _list(self, path):
        """The comments posted on the item the path names, the bot as author, oldest first."""
        n = int(re.search(r"issues/(\d+)/comments", path)[1])
        return [{"user": {"login": "factory[bot]"}, **c} for (k, _, _), c in self.comments.items() if k == n]

    def find_comment(self, n, obj, key):
        return platform_gh.Platform._find(self, self._list(f"issues/{n}/comments"), obj, key)  # the real marker match, any line

    def post_comment(self, n, obj, key, text, found=None):
        self.posts.append((n, obj, key, text, found))
        self.comments[(n, obj, key)] = {"id": 1, "body": text + "\n\n<!-- specter:bot obj=" + obj + " " + key + " -->\n"}

    def missing_labels(self, labels):
        return []


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.d = self.tmp / "fakedocker"
        self.d.mkdir()
        exe = self.d / "docker"
        exe.write_text(FAKE_DOCKER.format(d=self.d))
        exe.chmod(0o755)
        old = os.environ["PATH"]
        os.environ["PATH"] = f"{self.d}{os.pathsep}{old}"
        self.addCleanup(os.environ.__setitem__, "PATH", old)
        self.journal = core.Journal("t", root=self.tmp / "state")
        self.plat = Plat(self.tmp)

    def seat(self, **cfg):
        o = organize.Organizer(self.plat, self.journal, cfg.pop("dry", False), {"box_image": BOX, "gate_image": None, **cfg}, self.tmp)
        return o

    def calls(self):
        f = self.d / "log"
        return f.read_text().splitlines() if f.exists() else []

    def have(self, *images):
        (self.d / "images").write_text("".join(i + "\n" for i in images))

    def events(self):
        f = self.journal.path
        return f.read_text() if f.exists() else ""


class PreflightTest(Base):
    def test_should_pass_and_make_no_build_call_when_docker_answers_and_images_exist(self):
        self.have(BOX, "gate:1")
        self.seat(gate_image="gate:1").preflight()
        self.assertEqual(self.calls(), ["info", f"image inspect {BOX}", "image inspect gate:1"])

    def test_should_refuse_naming_colima_when_no_docker_answers(self):
        (self.d / "nodocker").write_text("")
        with self.assertRaises(operations.Refuse) as r:
            self.seat().preflight()
        self.assertIn("colima start factory", r.exception.fix)
        self.assertEqual(self.calls(), ["info"])

    def test_should_build_the_default_image_once_when_it_is_missing(self):
        o = self.seat()
        o.preflight()
        o.preflight()
        builds = [c for c in self.calls() if c.startswith("build")]
        self.assertEqual(builds, [f"build -t {BOX} {O / 'container'}"])
        self.assertIn('"event": "preflight_built"', self.events())

    def test_should_refuse_with_the_build_command_when_the_build_fails(self):
        (self.d / "buildfail").write_text("")
        with self.assertRaises(operations.Refuse) as r:
            self.seat().preflight()
        self.assertIn(f"docker build -t {BOX}", r.exception.fix)

    def test_should_refuse_without_a_build_when_a_custom_box_image_is_missing(self):
        with self.assertRaises(operations.Refuse) as r:
            self.seat(box_image="mine:3").preflight()
        self.assertIn("mine:3", r.exception.what)
        self.assertEqual([c for c in self.calls() if c.startswith("build")], [])

    def test_should_refuse_naming_it_when_the_gate_image_is_missing_and_never_build_it(self):
        self.have(BOX)
        with self.assertRaises(operations.Refuse) as r:
            self.seat(gate_image="gate:9").preflight()
        self.assertIn("gate:9", r.exception.what)
        self.assertEqual([c for c in self.calls() if c.startswith("build")], [])

    def test_should_default_to_the_name_load_config_defaults_to(self):
        self.assertIn(f'("box_image", "{operations.DEFAULT_BOX}")', (O / "core.py").read_text())

    def test_should_exit_2_before_choosing_and_write_nothing_when_run_is_refused(self):
        (self.d / "nodocker").write_text("")
        o = self.seat()
        o.choose = lambda: self.fail("choose ran after a refusal")
        self.assertEqual(o.run(), 2)
        self.assertEqual(self.plat.posts, [])

    def test_should_make_no_docker_call_when_run_is_a_dry_run(self):
        (self.d / "nodocker").write_text("")
        o = self.seat(dry=True)
        o.choose = lambda: None
        self.assertEqual(o.run(), 0)
        self.assertEqual(self.calls(), [])


class PathsTest(unittest.TestCase):
    def test_should_read_backticked_and_bare_paths_and_skip_urls_and_numbers(self):
        text = ("Fix `orchestrator/escalation.py`, see https://x.test/a/b.md and #583. Also tests/gates.sh. and v2.5, e.g. this, "
                "(docs/x.md), ./kit/a.py")
        self.assertEqual(operations.paths_named(text), ["docs/x.md", "kit/a.py", "orchestrator/escalation.py", "tests/gates.sh"])

    def test_should_read_nothing_when_the_card_names_no_path(self):
        self.assertEqual(operations.paths_named("Make the factory faster, i.e. soon."), [])


CARD_43 = ("`orchestrator/escalation.py` still says routing does not exist. The comment above `KINDS` (line 15) reads "
           '"rung that should decide it: #343\'s ladder, recorded only, no routing yet". Routing to the manager seats has '
           'run since v180 (`orchestrator/route.py`, documented in `orchestrator/README.md` "Routing by rung").\n'
           "\n"
           "**Want:** the comment says what the rung is used for today: `route.py` dispatches the build, inspection or "
           "operations manager seat for those rungs (platform runs in the container runtime), and the board and "
           "maintainer rungs hold the halt for a person.\n"
           "\n"
           "**Done when:** the comment matches `route.py`; no behaviour change; G1 to G4 and G6 green.\n"
           "\n"
           "Source: specter#538 (item 1), found by the factory inventory on 2026-12-11. Re-filed from #33 (which carries "
           "the v210 story marker) for the v260 live proof (specter#604).")


class CardGuardTest(Base):
    def setUp(self):
        super().setUp()
        repo = self.tmp / "owned"
        shutil.copytree(O.parent / "kit/scripts", repo / ".specs/kit/scripts", ignore=shutil.ignore_patterns("__pycache__"))
        git = lambda *a: subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *a],
                                        capture_output=True, text=True, check=True).stdout.strip()
        (repo / "README.md").write_text("root readme\n")  # a real root file: a bare name that exists at the root names it
        git("init", "-q")
        git("add", "-A")
        git("commit", "-q", "-m", "x")
        self.plat = Plat(self.tmp, repo, git("rev-parse", "HEAD"))

    def card(self, body, n=7):
        return {"number": n, "title": "a card", "body": body}

    def test_should_skip_and_comment_once_when_every_named_path_is_guarded(self):
        o = self.seat()
        self.assertTrue(o.card_guarded(self.card("Change `orchestrator/escalation.py`.")))
        self.assertTrue(o.card_guarded(self.card("Change `orchestrator/escalation.py`.")))
        self.assertEqual(len(self.plat.posts), 1)  # the second run finds its own comment unchanged
        n, obj, key, text, found = self.plat.posts[0]
        self.assertEqual((n, obj, key), (7, "organize", "key=7-guarded"))
        self.assertIn("orchestrator/escalation.py", text)
        self.assertIn('"why": "guarded"', self.events())

    def test_should_read_the_stop_label_on_the_card_when_it_posts_the_guarded_comment(self):
        class Strict(Plat):  # the real write contract: check() reads the stop label on plat.issue first, and fails closed without one
            issue, checked = None, []  # as organize.py builds it: Platform(cfg, None, journal); the issue is set after choose()

            def check(self):
                if self.issue is None:
                    raise platform_gh.PlatformError("cannot read the plan issue's labels (gh exit 1)")
                self.checked.append(self.issue)

            def post_comment(self, *a, **kw):
                self.check()
                super().post_comment(*a, **kw)
        self.plat = Strict(self.tmp, self.plat.clone, self.plat.sha)
        self.assertTrue(self.seat().card_guarded(self.card("Change `orchestrator/escalation.py`.")))  # live #45: raised, no comment
        self.assertEqual((len(self.plat.posts), self.plat.checked), (1, [7]))

    def test_should_go_on_when_one_named_path_is_not_guarded(self):
        self.assertFalse(self.seat().card_guarded(self.card("Change `orchestrator/escalation.py` and `docs/x.md`.")))
        self.assertEqual(self.plat.posts, [])

    def test_should_go_on_when_the_card_names_no_path(self):
        self.assertFalse(self.seat().card_guarded(self.card("Make it faster.")))

    def test_should_skip_when_the_card_names_only_a_guarded_name_with_no_extension(self):
        self.assertTrue(self.seat().card_guarded(self.card("Add the bot to `CODEOWNERS`")))
        self.assertIn("CODEOWNERS", self.plat.posts[0][3])

    def test_should_go_on_when_a_symbol_is_named_next_to_an_unguarded_path(self):
        self.assertFalse(self.seat().card_guarded(self.card("Rename `run` in `docs/x.md`")))

    def test_should_go_on_when_only_symbols_are_named(self):
        self.assertFalse(self.seat().card_guarded(self.card("Rename `run` and `choose`")))

    def test_should_skip_when_a_bare_name_is_the_basename_of_a_named_guarded_path(self):
        card = {"number": 43, "title": "escalation.py: the KINDS comment still says there is no routing", "body": CARD_43}  # a scratch-copy card (#604)
        self.assertTrue(self.seat().card_guarded(card))

    def test_should_go_on_when_a_bare_root_name_is_named_next_to_an_unrelated_guarded_path(self):
        self.assertFalse(self.seat().card_guarded(self.card("Change `orchestrator/x.py` and `setup.py`")))

    def test_should_go_on_when_a_bare_name_is_a_real_root_file_next_to_a_guarded_path_of_that_name(self):
        for body in ("Root `README.md`: link `orchestrator/README.md` from it.", "Root README.md: link orchestrator/README.md from it."):
            self.assertFalse(self.seat().card_guarded(self.card(body)), body)  # #644 review: the root file is the target, not a mention

    def test_should_skip_when_a_bare_name_is_too_long_for_the_filesystem(self):
        long = "a" * 300  # a basename over 255 bytes: the root check must not raise out of the organize run (#644 review)
        self.assertTrue(self.seat().card_guarded(self.card(f"Fix `orchestrator/{long}.py` and `{long}.py`.")))

    def test_should_skip_without_a_comment_when_dry(self):
        self.assertTrue(self.seat(dry=True).card_guarded(self.card("`orchestrator/x.py`")))
        self.assertEqual(self.plat.posts, [])

    def test_should_leave_no_worktree_behind_when_it_is_done(self):
        self.seat().card_guarded(self.card("`orchestrator/x.py`"))
        self.assertFalse((self.tmp / "main").exists())

    def test_should_go_on_and_journal_when_the_trust_check_cannot_run(self):
        shutil.rmtree(self.plat.clone / ".specs")  # the working tree only: the default tip still has tiers.py, so break the tip instead
        subprocess.run(["git", "-C", str(self.plat.clone), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "rm"], check=True)
        sha = subprocess.run(["git", "-C", str(self.plat.clone), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        self.plat.sha = sha
        self.assertFalse(self.seat().card_guarded(self.card("`orchestrator/x.py`")))
        self.assertIn("card_guard_error", self.events())


TASKS = """- [ ] 1 build it — [REQ-A-01]
- [ ] 2 pick one DECISION — [REQ-A-02]
- [ ] 3 the story PR · after: 1, 2 — [REQ-A-03]
"""
DESIGN = """### Task 1
- **Touches:** `orchestrator/x.py` (`run`), `docs/a.md`
### Task 2
- **Touches:** `orchestrator/y.py`
"""
GUARD = lambda files: [f for f in files if f.startswith("orchestrator/")]  # noqa: E731


class ByHandTest(unittest.TestCase):
    def test_should_name_each_guarded_task_and_skip_the_story_and_decision_tasks(self):
        lines, buildable = operations.by_hand(TASKS, DESIGN, GUARD)
        self.assertEqual(lines, ["Task 1 touches orchestrator/x.py: a by-hand task (the factory halts it on those paths)"])
        self.assertEqual(buildable, 1)

    def test_should_name_a_task_that_touches_only_guarded_names_with_no_extension(self):
        guard = lambda files: [f for f in files if f in (".gitattributes", "CODEOWNERS", "mvnw")]  # noqa: E731
        tasks = "- [ ] 1 a — [R-1]\n- [ ] 2 b — [R-2]\n- [ ] 3 the story PR · after: 1, 2 — [R-3]\n"
        design = "### Task 1\n- **Touches:** `CODEOWNERS`, `run`\n### Task 2\n- **Touches:** `.gitattributes`, `mvnw`\n"
        lines, buildable = operations.by_hand(tasks, design, guard)
        self.assertEqual((lines[0].split(": ")[0], len(lines), buildable), ("Task 1 touches CODEOWNERS", 2, 2))

    def test_should_count_a_task_without_paths_as_buildable_and_not_guarded(self):
        tasks = "- [ ] 1 a — [R-1]\n- [ ] 2 b — [R-2]\n- [ ] 3 the story PR · after: 1, 2 — [R-3]\n"
        lines, buildable = operations.by_hand(tasks, "### Task 1\n- **Touches:** `orchestrator/x.py`\n### Task 2\n- **Touches:** (none)\n", GUARD)
        self.assertEqual((len(lines), buildable), (1, 2))

    def test_should_raise_all_guarded_when_every_buildable_task_is_guarded_and_open_no_pr(self):
        tasks = "- [ ] 1 a — [R-1]\n- [ ] 2 b — [R-2]\n- [ ] 3 the story PR · after: 1, 2 — [R-3]\n"
        design = "### Task 1\n- **Touches:** `orchestrator/x.py`\n### Task 2\n- **Touches:** `orchestrator/y.py`\n"
        f = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, f, True)
        (f / ".specs/features/g").mkdir(parents=True)
        (f / ".specs/features/g/tasks.md").write_text(tasks)
        (f / ".specs/features/g/design.md").write_text(design)
        run = SimpleNamespace(task_wt=f, guarded=GUARD, journal=core.Journal("g", root=f / "state"))
        with self.assertRaises(spec_station.AllGuarded) as r:
            spec_station.SpecRun.guard_check(run, "g")
        self.assertEqual(len(r.exception.lines), 2)
        (f / ".specs/features/g/design.md").write_text(design.replace("orchestrator/y.py", "docs/y.md"))
        self.assertEqual(len(spec_station.SpecRun.guard_check(run, "g")), 1)  # one of two: the line goes in the PR body, no raise


class SpecLimitsTest(unittest.TestCase):
    """#786: the spec rules, which the write and the revise prompts both carry (spec_station.RULES), say what the factory can
    produce, so no acceptance asks for evidence that no Builder box, Gates row or review can give."""
    def test_should_name_the_box_the_gates_and_the_review_and_ask_each_acceptance_for_a_gate_or_the_diff(self):
        rules = spec_station.RULES.search((O / "prompts" / "spec.md").read_text())[0]
        for want in ("no Docker", "no package repository", "its cache", "Gates table", "no shell", "Acceptance", "Gates row", "diff"):
            self.assertIn(want, rules, want)


class UnbuildableTest(unittest.TestCase):
    """[REQ-V280-07] A buildable task the factory cannot run: no design Touches (#654), or Touches naming only tasks.md (#661)."""
    def test_should_name_a_task_whose_touches_are_only_in_tasks_md_or_name_only_tasks_md_or_that_has_no_heading(self):
        tasks = ("- [ ] 1 a — [R-1]\n  Touches: `docs/a.md`\n- [ ] 2 record the gates — [R-2]\n- [ ] 3 c — [R-3]\n"
                 "- [ ] 4 the story PR · after: 1, 2, 3 — [R-4]\n")
        design = "### Task 1\nProse.\n### Task 2\n- **Touches:** `.specs/features/g/tasks.md`, `tasks.md`\n"
        self.assertEqual(spec_station.unbuildable(tasks, design, "g"), [
            'task 1: no "- **Touches:**" bullet under "### Task 1" in design.md',
            "task 2: Touches name only tasks.md, which the orchestrator ticks",
            'task 3: no "- **Touches:**" bullet under "### Task 3" in design.md'])

    def test_should_name_none_for_the_story_pr_task_a_decision_task_or_a_valid_spec(self):
        self.assertEqual(spec_station.unbuildable(TASKS, DESIGN, "g"), [])  # task 2 is a DECISION, task 3 the story PR
        design = "### Task 1\n- **Touches:** `.specs/features/g/tasks.md`, `docs/a.md`\n"
        self.assertEqual(spec_station.unbuildable(TASKS.replace("DECISION", "b"), design + "### Task 2\n- **Touches:** `x.py`\n", "g"), [])

    def test_should_send_the_lines_to_the_lint_fix_and_halt_as_spec_when_a_clean_lint_leaves_them(self):
        f = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, f, True)
        (f / ".specs/features/g").mkdir(parents=True)
        (f / ".specs/features/g/tasks.md").write_text(TASKS.replace("DECISION", "b"))
        (f / ".specs/features/g/design.md").write_text(DESIGN.split("### Task 2")[0])
        fixes, run = [], SimpleNamespace(task_wt=f, reports=f, journal=core.Journal("g", root=f / "state"), at_base=str, accept=lambda: "g", base="a" * 40,
                                         dispatch=lambda *a, **k: fixes.append(k["fix"]), kit=lambda *a: subprocess.CompletedProcess(a, 0, "", ""))
        run.draft = lambda *a: spec_station.SpecRun.draft(run, *a)  # write() delegates its lint-and-fix loop to draft()
        with self.assertRaises(spec_station.Halt) as h:
            spec_station.SpecRun.write(run, {"title": "t"})
        self.assertEqual((h.exception.kind, h.exception.cause, len(fixes)), ("decision", "spec", 2))
        self.assertIn('FAIL task 2: no "- **Touches:**" bullet under "### Task 2"', fixes[1])


class HeldTest(Base):
    """[REQ-V280-01] [REQ-V280-02] A story hold takes a kind of the one map; its cause reaches the journal and the hold comment."""
    def test_should_pass_a_kinds_key_or_h_kind_to_every_held_and_never_a_rung(self):
        import ast
        import escalation
        bad, seen = [], 0
        for p in sorted(O.glob("*.py")):
            for c in ast.walk(ast.parse(p.read_text())):
                name = isinstance(c, ast.Call) and (getattr(c.func, "id", None) or getattr(c.func, "attr", None))
                if name == "Held":
                    seen += 1
                    k = c.args[2]
                    ok = (isinstance(k, ast.Constant) and k.value in escalation.KINDS
                          or isinstance(k, ast.Attribute) and getattr(k.value, "id", "") == "h" and k.attr == "kind"
                          or p.name == "operations.py" and isinstance(k, ast.Name) and k.id == "kind")  # tip_run's hold lambda
                    bad += [] if ok else [f"{p.name}:{c.lineno}: {ast.dump(k)[:60]}"]
                elif name == "hold" and p.name == "operations.py":  # every call of that lambda names a kind
                    ok = len(c.args) == 2 and isinstance(c.args[1], ast.Constant) and c.args[1].value in escalation.KINDS
                    bad += [] if ok else [f"{p.name}:{c.lineno}: hold() without a kind"]
        self.assertEqual(bad, [])
        self.assertGreater(seen, 20)

    def test_should_take_the_rung_and_cause_from_the_kind(self):
        import escalation
        h = organize.Held(7, "x", "gate-limit", "act")
        self.assertEqual((h.kind, h.rung, h.cause), ("gate-limit", escalation.BUILD, "environment"))
        with self.assertRaises(ValueError):
            organize.Held(7, "x", "decision", "act")
        self.assertEqual(organize.Held(7, "x", "decision", "act", cause="spec").rung, escalation.BOARD)

    def test_should_journal_and_post_the_cause_of_a_hold(self):
        self.plat.add_label, self.plat.issue = (lambda *a: None), None
        self.seat().hold(organize.Held(7, "the tip timed out", "gate-limit", "read the output"))
        self.assertIn('"cause": "environment"', self.events())
        self.assertIn("\n- cause: environment\n- rung: build manager", self.plat.posts[-1][3])


if __name__ == "__main__":
    from operations_end_test import StoryEndTest  # noqa: F401  (story end, split for the line budget)
    from operations_tip_test import TipGatesTest  # noqa: F401  (the tip gate run, split for the line budget)
    from operations_seat_test import ByHandTextTest, LinkedKitCardTest, StorySeatTest  # noqa: F401  (story holds, their seat, a linked kit)
    unittest.main(verbosity=2)
