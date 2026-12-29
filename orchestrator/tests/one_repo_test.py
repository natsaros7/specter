"""v530 one repository's control room: `serve --repo` shows it, and no text of another (REQ-V530-05).
Run: python3 one_repo_test.py"""
import http.client
import json
import sys
import threading
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]
import board_live  # noqa: E402
import board_model  # noqa: E402
from control_room_test import Tmp, journal  # noqa: E402


class OneRepo(Tmp):
    """REQ-V530-05: `serve --repo` shows one repository; another one's text is nowhere on its pages."""
    A, B = "o/mine", "o/other"

    def setUp(self):
        super().setUp()
        t, bw = self.now - 600, self.state / "work" / "20261222T110000-1"
        bw.mkdir(parents=True)
        (bw / "escalation.md").write_text("x")
        self.a, self.b, self.none, self.bad = ("20261222T100000-1", "20261222T110000-1", "20261222T120000-1", "20261222T130000-1")
        journal(self.state, self.a, [("task_start", t, {"feature": "mine-feat", "n": 1, "repo": self.A}),
                                     ("usage", t + 5, {"role": "builder", "total_cost_usd": 1.25}), ("pushed", t + 9, {})])
        journal(self.state, self.b, [("task_start", t, {"feature": "OTHERTEXT-feat", "n": 1, "repo": self.B, "work": str(bw)}),
                                     ("usage", t + 5, {"role": "builder", "total_cost_usd": 40.5}), ("escalated", t + 9, {"reason": "OTHERTEXT red"})])
        journal(self.state, self.none, [("task_start", t, {"feature": "OTHERTEXT-unnamed", "n": 1}), ("pushed", t + 9, {})])
        (self.state / "journal" / f"{self.bad}.jsonl").write_text("OTHERTEXT not json\n")
        for i, (repo, issue, text) in enumerate(((self.A, 5, "My story"), (self.B, 6, "OTHERTEXT story"))):
            journal(self.state, f"20261222T14000{i}-1", [
                ("up_next", t, {"repo": repo, "picks": [{"issue": issue, "title": text, "at": None, "why": "next"}]}),
                ("organize_stage", t + 1, {"issue": issue, "repo": repo, "stage": "tasks", "step": text,
                                           "feature": "mine-feat" if repo == self.A else "OTHERTEXT-feat"}),
                ("usage", t + 2, {"role": "planner", "total_cost_usd": 0.5})])
        pr = lambda n, text: {"number": n, "title": text, "url": f"https://github.com/x/pull/{n}", "author": "a", "why": "story PR"}
        (self.state / "prs.json").write_text(json.dumps({"repos": {self.A: {"fetched": self.now, "prs": [pr(1, "My PR")], "own": {}},
                                                                   self.B: {"fetched": self.now, "prs": [pr(2, "OTHERTEXT PR")], "own": {}}}}))
        (self.state / "config.json").write_text(json.dumps({"queue": {"owner": "o", "project": 3}}))
        (self.state / "queue.json").write_text(json.dumps({"fetched": self.now, "total": 1, "items": [
            {"number": 9, "title": "OTHERTEXT card", "url": "https://github.com/o/other/issues/9", "status": "Backlog", "milestone": "", "prs": []}]}))
        self.snap = {"docker": "27.4.1", "containers": [["OTHERTEXT-box", "img", "1 minute"]], "error": None, "at": self.now}

    def page(self, repo, **kw):
        return board_live.page(self.state, self.now, self.snap, "tok", repo=repo, **kw)[0]

    def test_should_show_one_repository_and_no_text_of_another(self):
        page = self.page(self.A)
        for want in ("My story", "My PR"):
            self.assertIn(want, page)
        self.assertNotIn("OTHERTEXT", page)
        self.assertNotIn("o/other", page)
        self.assertIn("OTHERTEXT", self.page(None), "the page of them all still shows the other one")

    def test_should_count_only_the_repositorys_cost_and_waits(self):
        b = board_model.collect(self.state, self.now, self.A)
        self.assertEqual([r["id"] for r in b["runs"]], [self.a])
        self.assertEqual((b["escalations"], [p["number"] for p in b["prs"]], list(b["prs_fetched"])), ([], [1], [self.A]))
        self.assertLess(b["cost_today"], 2)

    def test_should_answer_404_for_a_run_or_a_story_of_another_repository(self):
        srv = board_live.make_server(self.state, 0, lambda: self.snap, self.A)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

        def get(path):
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            c.request("GET", path, headers={"Host": f"127.0.0.1:{port}"})
            r = c.getresponse()
            out = r.status, r.read().decode()
            c.close()
            return out
        self.assertEqual(get(f"/?run={self.a}")[0], 200)
        self.assertEqual(get(f"/?story=5&repo={self.A}")[0], 200)
        for path in (f"/?run={self.b}", f"/?run={self.none}", f"/?run={self.bad}", f"/?story=6&repo={self.B}", "/?story=6"):
            code, body = get(path)
            self.assertEqual((path, code), (path, 404))
            self.assertNotIn("OTHERTEXT", body)

    def test_should_drop_a_journal_that_names_two_repositories(self):
        journal(self.state, "20261222T150000-1", [("task_start", self.now - 9, {"feature": "OTHERTEXT-two", "n": 1, "repo": self.A}),
                                                   ("platform", self.now - 8, {"repo": self.B})])
        self.assertNotIn("OTHERTEXT", self.page(self.A))

    def test_should_keep_a_pid_file_of_its_own(self):
        self.assertEqual([p.name for p in board_live.files(self.state, self.A)], ["serve-o__mine.pid", "serve-o__mine.log"])
        self.assertEqual([p.name for p in board_live.files(self.state)], ["serve.pid", "serve.log"])


if __name__ == "__main__":
    unittest.main()
