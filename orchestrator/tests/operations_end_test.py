"""operations (v260 task 3): story end, the cleanup of this story's ended runs and the digest comment.
Run: python3 -B operations_end_test.py, or through operations_test.py, which runs these cases too (o30's head)."""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
from operations_test import BOX, O, Base, Plat  # noqa: E402  (it puts the orchestrator on sys.path)
import kitload  # noqa: E402
import operations  # noqa: E402
import organize  # noqa: E402
import workspace  # noqa: E402

TIP = "a" * 40
FAKE_TRACK = """import os, sys
if os.path.exists(os.path.join(os.path.dirname(__file__), "fail")):
    sys.exit(2)
print("--status" in sys.argv and "Merged since x\\n  none\\nIn flight\\n  none\\nWaiting on you\\n  none\\nMilestones\\n  none" or "#5 quiet one")
print("argv:", *sys.argv[1:], "token:", os.environ.get("GH_TOKEN"))
"""


def dead_pid():
    p = subprocess.Popen(["true"])
    p.wait()
    return p.pid


class StoryEndTest(Base):
    """[REQ-V260-08] [REQ-V260-09] Story end: only this story's ended runs lose their containers, work dirs and branches."""
    def setUp(self):
        super().setUp()
        self.git = lambda repo, *a: subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *a],
                                                   capture_output=True, text=True, check=True).stdout.strip()
        self.sb = self.tmp / "sandbox"
        self.sb.mkdir()
        self.git(self.sb, "init", "-q")
        self.git(self.sb, "commit", "-q", "--allow-empty", "-m", "x")
        root, gone, me = self.tmp / "state", dead_pid(), os.getpid()
        self.runs = {"a": f"20261213T100000-{gone}", "b": f"20261213T100100-{gone}", "live": f"20261213T100200-{me}",
                     "other": f"20261213T100300-{gone}"}
        evs = {"a": '{"event": "task_start", "feature": "f", "n": 1, "repo": "o/r"}', "b": '{"event": "organize_stage", "issue": 7, "repo": "o/r"}',
               "live": '{"event": "task_start", "feature": "f", "n": 3, "repo": "o/r"}',
               "other": '{"event": "task_start", "feature": "g", "n": 1, "repo": "o/r"}'}
        (root / "journal").mkdir(parents=True)
        for k, run in self.runs.items():
            (root / "journal" / f"{run}.jsonl").write_text(evs[k] + "\n")
            (root / "work" / run).mkdir(parents=True)
        self.git(self.sb, "worktree", "add", "-q", "-b", "orch/f/task-1", str(root / "work" / self.runs["a"] / "task"))
        for b in ("orch/f/integration", "orch/f/task-2", "orch/f/task-3", "orch/g/task-1"):
            self.git(self.sb, "branch", b)
        (self.d / "containers").write_text("".join(f"specter-{r}-builder-1\n" for r in self.runs.values()) + "unrelated\n")
        (self.d / "networks").write_text(f"specter-{self.runs['a']}-net\nspecter-{self.runs['live']}-net\nbridge\n")
        (self.d / "volumes").write_text(f"specter-{self.runs['a']}-gates-0-tree\nspecter-{self.runs['live']}-gates-0-tree\nspecter-jdk\n")
        self.track = self.tmp / "track" / "track.py"
        self.track.parent.mkdir()
        self.track.write_text(FAKE_TRACK)
        old = operations.TRACK
        operations.TRACK = self.track
        self.addCleanup(setattr, operations, "TRACK", old)
        self.addCleanup(setattr, workspace, "STATE", workspace.STATE)
        workspace.STATE = root  # the sandbox lock lives under the test's state, never the real ~/.specter-run

    def story(self, **m):
        return organize.Story("2026-12-13T09:00:00Z", {"number": 7, "body": ""}, [], None, {"feature": "f", "story_pr": "12", **m})

    def end(self, s=None, **cfg):
        o = organize.Organizer(self.plat, self.journal, False, {"box_image": BOX, "gate_image": None, **cfg}, self.sb)
        o.tip = lambda s, f: ("ref", TIP, "")
        s = s or self.story()
        o.story_end(s, "f")
        return o, s

    def rm(self):
        return [c for c in self.calls() if c.startswith(("rm ", "network rm ", "volume rm "))]

    def digest(self):
        return [p for p in self.plat.posts if p[2] == "key=7-digest"]

    def test_should_remove_the_ended_runs_of_this_story_and_keep_the_live_run_and_other_stories(self):
        self.end()
        a, b, live, other = (self.runs[k] for k in ("a", "b", "live", "other"))
        self.assertEqual(sorted(self.rm()), sorted([f"rm -fv specter-{a}-builder-1", f"rm -fv specter-{b}-builder-1",
                                                    f"network rm specter-{a}-net", f"volume rm specter-{a}-gates-0-tree"]))
        work = self.tmp / "state" / "work"
        self.assertEqual(sorted(p.name for p in work.iterdir()), sorted([live, other]))
        self.assertEqual(len(list((self.tmp / "state" / "journal").glob("2026*.jsonl"))), 4)  # the journals stay

    def test_should_remove_a_dead_runs_leftovers_once_its_journal_is_deleted_and_keep_a_live_ones(self):
        """#820: resume row 12 asks for a dead run's journal to be deleted, after which no story's runs name its leftovers."""
        dead, live = f"20261213T110000-{dead_pid()}", f"20261213T110100-{os.getpid()}"  # neither has a journal
        for k, suffix in (("containers", "builder-1"), ("networks", "net"), ("volumes", "gates-0-tree")):
            with (self.d / k).open("a") as fh:
                fh.write(f"specter-{dead}-{suffix}\nspecter-{live}-{suffix}\n")
        self.end()
        rm = self.rm()
        for want in (f"rm -fv specter-{dead}-builder-1", f"network rm specter-{dead}-net", f"volume rm specter-{dead}-gates-0-tree"):
            self.assertIn(want, rm)
        self.assertEqual([c for c in rm if live in c or self.runs["other"] in c], [])  # a live run's, and a journal's of another story

    def test_should_keep_another_repos_runs_and_a_journal_that_names_no_repo(self):
        root, gone = self.tmp / "state", dead_pid()
        foreign = {f"20261213T110000-{gone}": '{"event": "organize_stage", "issue": 7, "repo": "x/y"}',
                   f"20261213T110100-{gone}": '{"event": "task_start", "feature": "f", "n": 1, "repo": "other/repo"}',
                   f"20261213T110200-{gone}": '{"event": "organize_stage", "issue": 7}'}
        for run, ev in foreign.items():
            (root / "journal" / f"{run}.jsonl").write_text(ev + "\n")
            (root / "work" / run / "task").mkdir(parents=True)
            (root / "work" / run / "task" / "evidence.txt").write_text("x")
        self.end()
        for run in foreign:
            self.assertTrue((root / "work" / run / "task" / "evidence.txt").exists(), run)
        self.assertIn("2 work dirs", self.digest()[0][3])

    def test_should_delete_local_branches_but_integration_a_live_runs_and_other_features(self):
        self.end()
        left = self.git(self.sb, "branch", "--list", "orch/*", "--format=%(refname:short)").split()
        self.assertEqual(sorted(left), ["orch/f/integration", "orch/f/task-3", "orch/g/task-1"])
        self.assertNotIn("task", self.git(self.sb, "worktree", "list"))

    def test_should_keep_branches_and_say_so_when_a_run_holds_the_sandbox(self):
        fd, why = workspace.lock(f"sandbox-{workspace.repo_key(self.sb)}", "the test")
        self.addCleanup(os.close, fd)
        self.end()
        self.assertIn("orch/f/task-2", self.git(self.sb, "branch", "--list", "orch/*"))
        self.assertIn("- kept: local branches and worktree registrations", self.digest()[0][3])

    def test_should_remove_nothing_and_post_nothing_when_the_tip_is_already_cleaned(self):
        o, s = self.end()
        self.assertEqual(s.m["cleaned"], TIP)
        n, calls = len(self.plat.posts), len(self.calls())
        o.story_end(s, "f")
        self.assertEqual((len(self.plat.posts), len(self.calls())), (n, calls))

    def test_should_post_the_digest_on_the_card_with_counts_kept_and_the_ask(self):
        self.end()
        (n, obj, key, text, found), = self.digest()
        self.assertEqual((n, obj), (7, "organize"))
        for want in ("Merged since", "In flight", "Waiting on you", "Milestones", "#5 quiet one", "removed: 2 containers, 1 networks, 1 volumes, 2 work dirs",
                     self.runs["live"], "orch/f/task-1", "token: tok", "--since 2026-12-13T09:00:00Z", "--stale 45m", "--repo o/r"):
            self.assertIn(want, text)
        self.assertRegex(text, r"(?m)^- next: final review of #12; command: python3 \.specs/kit/scripts/pr_body\.py fill --pr 12 --repo o/r ")

    def test_should_post_the_digest_on_the_status_issue_when_it_is_set(self):
        self.end(status_issue=99)
        self.assertEqual([p[0] for p in self.digest()], [99])

    def test_should_post_the_cleanup_and_one_failed_line_when_track_fails(self):
        (self.track.parent / "fail").write_text("")
        self.end()
        text = self.digest()[0][3]
        self.assertIn("removed: 2 containers", text)
        self.assertIn("the digest failed: track.py exited non-zero; by hand: python3 .specs/kit/scripts/track.py --status --since "
                      "2026-12-13T09:00:00Z --repo o/r", text)
        self.assertNotIn("Merged since", text)

    def test_should_name_a_failed_removal_in_the_digest_and_not_hold(self):
        (self.d / "rmfail").write_text("")
        o, s = self.end()
        self.assertIn("failed: container specter-", self.digest()[0][3])
        self.assertEqual(s.m["cleaned"], TIP)

    def test_should_leave_a_symlinked_work_dir_and_what_it_points_to(self):
        a = self.tmp / "state" / "work" / self.runs["a"]
        self.git(self.sb, "worktree", "remove", "--force", str(a / "task"))
        shutil.rmtree(a)
        live = self.tmp / "state" / "work" / self.runs["live"]
        self.git(self.sb, "worktree", "add", "-q", "--detach", str(live / "task"))
        a.symlink_to(live)
        self.end()
        self.assertTrue((live / "task" / ".git").exists())  # the live run's worktree, reachable only through the link
        self.assertIn(f"- failed: work dir {self.runs['a']}: not a directory, left", self.digest()[0][3])

    def test_should_hold_when_the_markers_cleaned_is_not_a_sha(self):
        o = self.seat()
        self.plat.post_comment(7, "story", "key=7", "Story marker\n\n- feature: f\n- cleaned: nope\n")
        with self.assertRaises(organize.Held):
            o.marker(7)

    def test_should_refuse_a_status_issue_that_is_not_an_issue_number(self):
        cfg = json.loads((O / "config.example.json").read_text())
        for bad in ("7", 0, True):
            cfg["organize"]["status_issue"] = bad
            (self.tmp / "c.json").write_text(json.dumps(cfg))
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(organize.main(["--config", str(self.tmp / "c.json"), "--sandbox", str(self.sb)]), 2, bad)
            self.assertIn("organize.status_issue must be an issue number", err.getvalue())

    def test_should_run_story_end_at_stage_review(self):
        self.have(BOX)
        o = organize.Organizer(self.plat, self.journal, False, {"box_image": BOX, "gate_image": None}, self.sb)
        s, ends = self.story(), []
        o.choose = lambda waits=(): None if waits else s  # a story at review waits on the maintainer: the pass asks for the next pick
        o.stage, o.story_end = (lambda s: ("review", "waiting: final review")), (lambda s, f: ends.append(f))
        self.assertEqual(o.run(), 0)
        self.assertEqual(ends, ["f"])

    def test_should_run_story_end_after_the_fill_in_close(self):
        sha = self.git(self.sb, "rev-parse", "HEAD")
        self.plat = Plat(self.tmp, self.sb, sha)
        o = organize.Organizer(self.plat, self.journal, False, {"box_image": BOX, "gate_image": None}, self.sb)
        order = []
        o.pr = lambda *a: {"number": 12, "body": "", "createdAt": "2026-12-13T10:00:00Z"}
        o.tip, o.merged, o.retro_input = (lambda s, f: ("r", sha, "")), (lambda f: []), (lambda *a: None)
        self.plat._list = lambda path: []
        self.plat.gh = lambda *a: order.append("fill") or SimpleNamespace(returncode=0)
        o.story_end, o.tip_gates = (lambda s, f: order.append("end")), (lambda *a: order.append("gates"))
        o.close(self.story(), "f")
        self.assertEqual(order, ["gates", "fill", "end"])




class SpecLineDraftTest(unittest.TestCase):
    """#806: a story whose card names its spec with a `Spec:` line has no spec PR; its story PR's section 1 is still the five
    parts pr_body.py check reads, the User story under For you, every other slot a placeholder check names until the session fills it."""
    def test_should_draft_the_five_parts_with_the_user_story_under_for_you(self):
        repo = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, repo, True)
        git = lambda *a: subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *a], capture_output=True,
                                        text=True, check=True).stdout.strip()
        git("init", "-q")
        (repo / ".specs/features/f").mkdir(parents=True)
        (repo / ".specs/features/f/requirements.md").write_text("# f\n\n## User story\n\nAs a tester, I want the thing.\n\n## Scope\n\nx\n")
        git("add", "-A")
        git("commit", "-q", "-m", "x")
        me = SimpleNamespace(plat=SimpleNamespace(owned=lambda: repo), screen=lambda s, text: text)
        body = organize.Organizer.draft(me, SimpleNamespace(m={}, n=100), "f", git("rev-parse", "HEAD"))
        self.assertIn("- **For you:**\n\nAs a tester, I want the thing.\n", body.split("## 2.")[0])  # its own line: o33c reads it whole
        why = kitload.kit("pr_body").check(body)
        self.assertEqual([w for w in why if w.startswith("part")], [], why)  # every part is there, so check names only what is left
        self.assertTrue(any(w.startswith("placeholder") for w in why), why)


if __name__ == "__main__":
    unittest.main(verbosity=2)
