"""The final step (v510, o34): the config, GitHub's checks, the result comments, the proof's answers, command and pictures, the paths of a
fix, the review's model, and every condition for ready. Git runs in temp repositories; no agent, no network. Run: python3 final_test.py"""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]
import core  # noqa: E402
import final  # noqa: E402
import final_run  # noqa: E402
import platform_gh  # noqa: E402
import proof  # noqa: E402
import review  # noqa: E402
from halt import Halt  # noqa: E402
from task_loop import Held, story_task  # noqa: E402

TIP, OLD = "a" * 40, "b" * 40
RUNNERS = {"planner": {"cmd": ["x"], "model": "claude-opus-5-5"}, "builder": {"cmd": ["x"], "model": "claude-haiku-5-5"},
           "inspector": {"cmd": ["x"], "model": "claude-sonnet-5-5"}}
BOT = {"login": "factory[bot]", "type": "Bot"}


def check(name="e2e", status="completed", conclusion="success", sha=TIP):
    return {"name": name, "head_sha": sha, "status": status, "conclusion": conclusion}


class Settings(unittest.TestCase):
    def load(self, raw, runners=RUNNERS):
        def die(key, why):
            raise ValueError(f"{key}: {why}")
        return final.settings(raw, runners, die)

    def test_should_be_off_without_the_key_and_fill_the_defaults(self):  # [REQ-V510-01]
        self.assertIsNone(self.load(None))
        self.assertEqual(self.load({"proof": ["/bin/prove"]}), {"proof": ["/bin/prove"], "proof_guide": None, "checks": [], "checks_wait_min": 60})

    def test_should_refuse_a_bad_value_naming_its_key(self):
        for raw, key in (([], "final"), ({}, "proof"), ({"proof": "x"}, "proof"), ({"proof": ["prove"]}, "proof"), ({"proof": ["/p", 1]}, "proof"),
                         ({"proof": ["/p"], "proof_guide": "a"}, "proof_guide"), ({"proof": ["/p"], "checks": "e2e"}, "checks"),
                         ({"proof": ["/p"], "checks": [""]}, "checks"), ({"proof": ["/p"], "checks_wait_min": 0}, "checks_wait_min"),
                         ({"proof": ["/p"], "checks_wait_min": True}, "checks_wait_min")):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, key):
                self.load(raw)

    def test_should_refuse_a_reviewer_on_the_builders_model(self):  # [REQ-V510-04]
        with self.assertRaisesRegex(ValueError, "runners.inspector.model"):
            self.load({"proof": ["/p"]}, {**RUNNERS, "inspector": RUNNERS["builder"]})


class Checks(unittest.TestCase):  # [REQ-V510-05]
    def test_should_pass_only_on_a_success_at_the_tip(self):
        for runs, want in (([check()], ([], [])), ([check(conclusion="failure")], ([("e2e", "failure")], [])),
                           ([check(conclusion="timed_out")], ([("e2e", "timed_out")], [])), ([check(status="queued", conclusion=None)], ([], ["e2e"])),
                           ([], ([], ["e2e"])), ([check(sha=OLD)], ([], ["e2e"])), ([check("unit")], ([], ["e2e"])),
                           ([check(), check(status="in_progress", conclusion=None)], ([], ["e2e"])),
                           ([check(conclusion="cancelled"), check(conclusion="failure")], ([("e2e", "failure")], []))):
            with self.subTest(runs=runs):
                self.assertEqual(final.read_checks(["e2e"], runs, TIP), want)

    def test_should_wait_for_a_check_that_never_ran_instead_of_blaming_the_story(self):
        for end in ("skipped", "cancelled", "startup_failure", "stale", "action_required", "neutral", "not started", None):
            with self.subTest(end=end):
                self.assertEqual(final.read_checks(["e2e"], [check(conclusion=end)], TIP), ([], [f"e2e ({end})"]))
                self.assertEqual(final.read_checks(["e2e"], [check(), check(conclusion=end)], TIP), ([], [f"e2e ({end})"]))

    def test_should_know_a_failed_run_that_github_never_started(self):
        p = platform_gh.Platform.__new__(platform_gh.Platform)
        run, never = {"id": 7, "output": {"annotations_count": 1}}, "The job was not started because recent account payments have failed"
        for said, want in ((never, True), ("Process completed with exit code 1.", False), (None, False)):
            with self.subTest(said=said), mock.patch.object(p, "_list", create=True, return_value=[{"message": said}]) as read:
                self.assertEqual(p.never_started(run), want)
                read.assert_called_once_with("check-runs/7/annotations?per_page=100")
        with mock.patch.object(p, "_list", create=True) as read:
            self.assertFalse(p.never_started({"id": 7}))
            read.assert_not_called()

    def test_should_end_a_wait_whose_start_cannot_be_read(self):
        now = datetime(2026, 12, 29, 10, 0, tzinfo=timezone.utc)
        self.assertEqual(final.minutes_since("2026-12-29T09:30:00Z", now), 30)
        self.assertEqual(final.minutes_since(None, now), float("inf"))

    def test_should_read_check_runs_over_every_page_and_fail_closed(self):
        p = platform_gh.Platform.__new__(platform_gh.Platform)
        said = lambda rc, out: mock.patch.object(p, "api", create=True, return_value=SimpleNamespace(returncode=rc, stdout=out))
        with said(0, '[{"check_runs": [{"name": "a"}]}, {"check_runs": [{"name": "b"}]}]'):
            self.assertEqual([r["name"] for r in p.check_runs(TIP)], ["a", "b"])
        for rc, out in ((1, "[]"), (0, "[{}]"), (0, "x")):
            with said(rc, out), self.assertRaisesRegex(platform_gh.PlatformError, "Checks: read"):
                p.check_runs(TIP)

    def test_should_let_the_api_read_a_commits_checks_and_write_none(self):
        p = platform_gh.Platform.__new__(platform_gh.Platform)
        p.repo, p.dir = "o/r", Path("/")
        with mock.patch.object(p, "_go", create=True) as go, mock.patch.object(p, "_env", create=True):
            p.api("GET", f"commits/{TIP}/check-runs?per_page=100", write=False)
            p.api("GET", "check-runs/7/annotations?per_page=100", write=False)
            self.assertEqual(go.call_count, 2)
            for method, path in (("POST", f"commits/{TIP}/check-runs"), ("PATCH", f"commits/{TIP}/check-runs"), ("GET", f"commits/{TIP}"),
                                 ("GET", "commits/main/check-runs"), ("PATCH", "check-runs/7/annotations"), ("POST", "check-runs/7/rerequest")):
                with self.subTest(method=method, path=path), self.assertRaises(platform_gh.PlatformError):
                    p.api(method, path)
            self.assertEqual(go.call_count, 2)


class Results(unittest.TestCase):
    """The state: one bot comment for each part at the tip."""
    def read(self, *comments):
        o = final.Final()
        o.plat = SimpleNamespace(_list=lambda path: list(comments), is_our_bot=lambda u: u == BOT)
        return o.results(5, TIP)

    def said(self, part="proof", result="proven", tip=TIP, user=BOT, after=""):
        return {"user": user, "body": f"text\n\n<!-- specter:bot obj=final part={part} tip={tip} result={result} -->\n{after}"}

    def test_should_count_the_bots_own_last_line_at_the_tip_alone(self):
        self.assertEqual(self.read(self.said(), self.said("review", "clean")), {"proof": ("proven", "text"), "review": ("clean", "text")})
        for c in (self.said(tip=OLD), self.said(user={"login": "mallory", "type": "User"}), self.said(after="quoted above\n")):
            with self.subTest(c=c):
                self.assertEqual(self.read(c), {})

    def test_should_keep_the_first_result_of_a_part(self):
        self.assertEqual(self.read(self.said(result="failed"), self.said())["proof"][0], "failed")


class Answer(unittest.TestCase):  # [REQ-V510-02]
    def test_should_read_a_check_or_a_reason_and_refuse_neither_or_both(self):
        code = "### Check\n```ts\ntest('x')\n```\n"
        self.assertEqual(proof.answer(code), ("check", "test('x')\n"))
        self.assertEqual(proof.answer("### Check\n````md\n```\ninner\n```\n````\n"), ("check", "```\ninner\n```\n"))
        self.assertEqual(proof.answer("### Nothing visible\nOnly the\nbuild file.\n"), ("invisible", "Only the build file."))
        for bad in ("", "### Check\nno fence\n", "### Nothing visible\n\n", code + "### Nothing visible\nx\n", code.replace("test('x')", "x" * 60_001)):
            with self.subTest(bad=bad[:40]), self.assertRaises(ValueError):
                proof.answer(bad)


class Command(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = Path(d.name)
        patch = mock.patch.object(proof, "clone")
        patch.start()
        self.addCleanup(patch.stop)
        self.asked = []

    def prove(self, *codes, answers=(), timeout=20):
        (self.d / "codes").write_text("\n".join(codes) + "\n")
        prog = self.d / "p.sh"
        prog.write_text(f'#!/bin/sh\nc=$(head -n 1 {self.d}/codes); sed -i.bak 1d {self.d}/codes; echo "said $c"; env > {self.d}/env; exit $c\n')
        prog.chmod(0o755)
        left = list(answers) or [("check", "one"), ("check", "two")]

        def ask(i, last):
            self.asked.append((i, last))
            return left.pop(0)
        cfg = {"final": {"proof": [str(prog)]}, "timeout_s": timeout}
        return proof.prove(cfg, None, self.d, OLD, TIP, "f", ask)

    def test_should_tell_proof_failing_after_passing_before_and_a_broken_runner_apart(self):
        self.assertEqual(self.prove("0")[:2], ("proven", ""))
        (self.d / "check-1").unlink()
        self.assertEqual(self.prove("1", "1")[:2], ("failed", "said 1\n"))
        for n in (1, 2):
            (self.d / f"check-{n}").unlink()
        self.assertEqual(self.prove("3", "0")[:2], ("proven", ""))
        self.assertEqual(self.asked[-1], (2, ("before", "said 3\n", "one")))  # the second author reads the first check and what it said
        for n in (1, 2):
            (self.d / f"check-{n}").unlink()
        for code in ("2", "4", "127"):
            with self.subTest(code=code), self.assertRaisesRegex(proof.Broken, f"exited {code}"):
                self.prove(code)

    def test_should_give_up_after_two_checks_that_already_pass_before(self):
        self.assertEqual(self.prove("3", "3")[:2], ("unclear", "said 3\n"))
        self.assertEqual(len(self.asked), 2)

    def test_should_doubt_a_failed_check_once_before_it_blames_the_story(self):
        self.assertEqual(self.prove("1", "0")[:2], ("proven", "said 1\n"))  # the reviewer reads what the replaced check said
        self.assertEqual(self.asked, [(1, None), (2, ("failed", "said 1\n", "one"))])

    def test_should_not_let_a_failed_check_go_as_nothing_visible(self):
        self.assertEqual(self.prove("1", answers=[("check", "one"), ("invisible", "a build file")])[:2], ("failed", "said 1\n"))

    def test_should_call_a_failed_and_then_a_passing_before_check_no_proof(self):
        self.assertEqual(self.prove("1", "3")[:2], ("unclear", "said 3\n"))

    def test_should_run_no_command_when_nothing_is_visible(self):
        self.assertEqual(self.prove("0", answers=[("invisible", "a build file")]), ("invisible", "a build file", None))
        self.assertFalse((self.d / "env").exists())

    def test_should_not_ask_again_for_a_check_it_has(self):  # [REQ-V510-09]
        (self.d / "check-1").write_text("kept")
        self.assertEqual(self.prove("0")[0], "proven")
        self.assertEqual(self.asked, [])

    def test_should_hand_the_command_no_token(self):  # [REQ-V510-03]
        with mock.patch.dict(os.environ, {"GH_TOKEN": "t", "GITHUB_TOKEN": "t", "CLAUDE_CODE_OAUTH_TOKEN": "t", "SPECTER_APP_KEY_FILE": "/k"}):
            self.prove("0")
        names = {line.split("=")[0] for line in (self.d / "env").read_text().splitlines()}
        self.assertLessEqual(names, {"PATH", "HOME", "LANG", "TERM", "PWD", "SHLVL", "OLDPWD", "_", *core.GATES_ENV_EXTRA})

    def test_should_end_a_hanging_command_with_its_children(self):
        prog = self.d / "h.sh"
        prog.write_text(f"#!/bin/sh\nsleep 60 & echo $! > {self.d}/child; wait\n")
        prog.chmod(0o755)
        began = time.monotonic()
        self.assertIsNone(proof.run([str(prog)], self.d / "o", self.d, 1))
        self.assertLess(time.monotonic() - began, 30)  # ended, not waited for
        child = int((self.d / "child").read_text())
        for _ in range(50):  # reaped by init, or a zombie of this container's pid 1
            state = Path(f"/proc/{child}/stat")
            gone = not state.exists() or state.read_text().rsplit(")", 1)[1].split()[0] == "Z" if Path("/proc/self").exists() else not alive(child)
            if gone:
                return
            time.sleep(0.1)
        self.fail("the child is still running")

    def test_should_say_that_a_missing_command_did_not_start(self):
        with self.assertRaisesRegex(proof.Broken, "did not start"):
            proof.run([str(self.d / "none")], self.d / "o", self.d, 1)


def alive(pid):
    with contextlib.suppress(ProcessLookupError):
        os.kill(pid, 0)
        return True
    return False


class Pictures(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.out = Path(d.name) / "out"
        self.out.mkdir()

    def test_should_take_six_real_pngs_of_a_bounded_size(self):
        for i in range(8):
            (self.out / f"s{i} x.png").write_bytes(proof.PNG + b"x")
        (self.out / "a.png").write_bytes(b"not one")
        (self.out / "b.png").write_bytes(proof.PNG + b"x" * proof.SHOT_MAX)
        (self.out / "c.png").symlink_to(self.out / "s0 x.png")
        self.assertEqual([n for n, _ in proof.pictures(self.out)], [f"s{i}-x.png" for i in range(6)])

    def test_should_add_to_the_evidence_branch_and_link_the_commit(self):
        git = self.out.parent / "g"
        core._git(self.out.parent, "init", "-q", "--bare", "g")
        heads = {}
        plat = SimpleNamespace(owned=lambda: git, host="https://github.com", repo="o/r", bot_user_id=None, fetch=heads.get,
                               push=lambda repo, b: heads.update({f"refs/heads/{b}": core._git(repo, "rev-parse", b).stdout.strip()}))
        self.assertEqual(proof.publish(plat, self.out, "f", TIP), [])
        (self.out / "a.png").write_bytes(proof.PNG + b"1")
        proof.publish(plat, self.out, "f", OLD)
        link, = proof.publish(plat, self.out, "f", TIP)
        sha = heads["refs/heads/orch/f/evidence"]
        self.assertEqual(link, f"![a](https://github.com/o/r/blob/{sha}/{TIP[:12]}/a.png?raw=true)")
        self.assertEqual(core._git(git, "ls-tree", "-r", "--name-only", sha).stdout.split(), [f"{TIP[:12]}/a.png", f"{OLD[:12]}/a.png"])


class FixPaths(unittest.TestCase):
    """[REQ-V510-06] What a fix task may touch."""
    def paths(self, said="", changed=("src/a.py", ".specs/features/f/tasks.md", "guard.md"), hard=("guard.md",)):
        o = final.Final()

        @contextlib.contextmanager
        def main_tree():
            yield Path("/x"), OLD
        o.main_tree, o.journal = main_tree, mock.Mock()
        o.plat = SimpleNamespace(owned=lambda: "g", fetch=lambda ref: OLD)
        tree = {"diff": "\0".join(changed), "ls-tree": "src/a.py\0src/b.py\0guard.md\0.specs/features/f/tasks.md\0"}
        fake = lambda repo, *a, **kw: SimpleNamespace(stdout=next(v for k, v in tree.items() if k in a), returncode=0)
        with mock.patch.object(core, "_git", fake), mock.patch.object(final.Operations, "hard", lambda self, wt, sha, want: [h for h in hard if h in want]):
            return o.fix_paths("f", TIP, said)

    def test_should_take_the_blockers_files_else_what_the_story_changed(self):
        self.assertEqual(self.paths(), ["src/a.py"])
        self.assertEqual(self.paths("| blocker | `src/b.py:12-14` | x | y | z | w |\n| advisory | src/a.py:1 | x | y | z | w |"), ["src/b.py"])
        self.assertEqual(self.paths("| blocker | src/a.py:1, src/b.py#x | x | y | z | w |"), ["src/a.py", "src/b.py"])
        self.assertEqual(self.paths("| blocker | nowhere.py:1 | x | y | z | w |"), ["src/a.py"])

    def test_should_leave_out_the_guarded_and_give_none_when_all_are(self):
        self.assertEqual(self.paths("| blocker | `guard.md:3` | x | y | z | w |"), [])
        self.assertEqual(self.paths("| blocker | guard.md:3 src/a.py:1 | x | y | z | w |"), ["src/a.py"])

    def test_should_not_take_a_fix_task_for_the_story_pr_task(self):
        items = [(1, True, "- [x] 1 a"), (2, False, "- [ ] 2 open the story PR · after: 1"), (3, False, "- [ ] 3 **Final fix 1: x.** · after: none")]
        self.assertEqual(story_task(items), 2)


class Model(unittest.TestCase):  # [REQ-V510-04]
    def test_should_refuse_a_final_review_on_the_builders_model(self):
        r = final_run.FinalRun.__new__(final_run.FinalRun)
        r.cfg = {"runners": RUNNERS}
        for model, halts in (("claude-haiku-5-5", True), ("claude-sonnet-5-5", False), ("claude-opus-5-5", False)):
            r.review_runner = {"model": model}
            with self.subTest(model=model), mock.patch.object(review.Review, "tier"):
                if halts:
                    with self.assertRaises(Halt):
                        r.tier()
                else:
                    r.tier()

    def test_should_send_a_critical_story_to_the_deep_model(self):
        r = final_run.FinalRun.__new__(final_run.FinalRun)
        r.journal = mock.Mock()
        r.cfg = {"runners": {k: {**v, "cmd": ["x", "--model", v["model"]]} for k, v in RUNNERS.items()}}
        self.assertEqual((r.pick_runner("deep")["model"], r.pick_runner("standard")["model"]), ("claude-opus-5-5", "claude-sonnet-5-5"))


class Ready(unittest.TestCase):
    """[REQ-V510-07] Each condition for ready, missing in turn."""
    def run_final(self, got=None, body_faults=(), prov="", moved=False, head=TIP, state="OPEN", gates=None, checks=("e2e",)):
        o, calls = final.Final(), []
        o.cfg = {"final": {"proof": ["/p"], "checks": list(checks), "checks_wait_min": 60}}
        o.journal, o.story_end, o.budget = mock.Mock(), lambda s, f: None, lambda s, f: calls.append("budget")
        o.tip = lambda s, f: ("ref", TIP, "- [ ] 1 a — [REQ-F-01]\n")
        o.pr = lambda *a: {"number": 5, "state": state, "body": "b", "isDraft": True, "headRefOid": head}
        good = {"checks": ("green", "c"), "proof": ("proven", "p"), "review": ("clean", "r")}
        o.results = lambda pr, tip: good if got is None else got
        o.plat = SimpleNamespace(set_ready=lambda n, r: calls.append(("ready", r)), remote_sha=lambda ref: OLD if moved else TIP, host="h", repo="o/r",
                                 maintainers=["nik"], post_comment=lambda n, obj, key, text, found=None: calls.append((n, obj, text)))

        def tip_gates(*a):
            if gates:
                raise gates
        o.tip_gates, o.provenance = tip_gates, lambda s, n: prov
        o.journals, o.cost, o.screen = lambda s, f: [], lambda ev: 0, lambda s, t: t
        for part in ("checks", "proof", "review"):
            setattr(o, f"{part}_part", lambda *a, part=part: calls.append(part))
        o.finding = lambda *a: calls.append(("finding", a[4], a[5])) or 0
        with mock.patch.object(final, "kit", lambda name: SimpleNamespace(check=lambda b, h: list(body_faults))), contextlib.redirect_stdout(io.StringIO()):
            o.final(SimpleNamespace(n=7, m={"story_pr": "5"}), "f")
        return calls

    def test_should_mark_ready_and_say_so_when_everything_names_the_tip(self):
        calls = self.run_final()
        self.assertEqual(calls[0], ("ready", True))
        self.assertEqual(calls[1][:2], (7, "final-outcome"))
        self.assertTrue(calls[1][2].startswith("**Ready") and calls[1][2].endswith("@nik"))

    def test_should_run_the_first_missing_part_alone(self):
        green, proven = {"checks": ("green", "")}, {"proof": ("invisible", "")}
        self.assertEqual(self.run_final({}), ["checks"])
        self.assertEqual(self.run_final({}, checks=()), ["budget", "proof"])
        self.assertEqual(self.run_final(green), ["budget", "proof"])
        self.assertEqual(self.run_final({**green, **proven}), ["budget", "review"])

    def test_should_send_every_bad_result_to_the_finding(self):
        for part, result in (("checks", "failed"), ("checks", "missing"), ("proof", "failed"), ("proof", "unclear"), ("review", "blocked")):
            got = {"checks": ("green", ""), "proof": ("proven", ""), "review": ("clean", ""), part: (result, "")}
            with self.subTest(part=part, result=result):
                self.assertEqual(self.run_final(got), [("finding", part, result)])

    def test_should_stay_a_draft_when_the_text_or_provenance_fails(self):
        for kw, why in (({"body_faults": ["part: x"]}, "part: x"), ({"prov": "not the reviewed head"}, "not the reviewed head")):
            with self.subTest(kw=kw):
                calls = self.run_final(**kw)
                self.assertEqual([c for c in calls if c[0] == "ready"], [])
                self.assertIn(why, calls[-1][2])

    def test_should_do_nothing_at_a_tip_that_moved(self):
        self.assertEqual(self.run_final(moved=True), [])
        self.assertEqual(self.run_final(head=OLD), [])

    def test_should_hold_when_provenance_cannot_tell(self):
        o = final.Final()
        o.main_tree = lambda: contextlib.nullcontext((Path("/w"), "sha"))
        o.plat = SimpleNamespace(repo="o/r", _env=lambda git: {})
        for code, want in ((0, ""), (1, "it said"), (2, None), (-9, None)):
            done = subprocess.CompletedProcess([], code, "it", "\nsaid")
            with self.subTest(code=code), mock.patch.object(final.subprocess, "run", return_value=done):
                if want is None:
                    self.assertRaises(Held, o.provenance, SimpleNamespace(n=7), 5)
                else:
                    self.assertEqual(o.provenance(SimpleNamespace(n=7), 5), want)

    def test_should_hold_on_red_gates_and_on_a_closed_pr(self):
        for kw in ({"gates": Held(7, "red", "gates", "x")}, {"state": "CLOSED"}):
            with self.subTest(kw=kw), self.assertRaises(Held):
                self.run_final(**kw)


if __name__ == "__main__":
    unittest.main()
