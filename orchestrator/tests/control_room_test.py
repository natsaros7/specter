"""v370 control room: the board model tells the truth (REQ-V370-01..03), and `serve` shows it live with health and STOP
(REQ-V370-04..06). Journals in a temp state dir, a fake docker on PATH, the server on an ephemeral port in a thread.
Run: python3 control_room_test.py"""
import http.client
import json
import os
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
O = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(O))
import board_live  # noqa: E402
import board_model  # noqa: E402
import board_proc  # noqa: E402
import board_view  # noqa: E402


def stamp(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y%m%dT%H%M%S")


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def journal(state, run_id, rows):
    """rows: (event, epoch seconds, fields), written the way Journal.write does."""
    p = Path(state) / "journal" / f"{run_id}.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps({**f, "ts": iso(t), "event": e}) + "\n" for e, t, f in rows))
    return p


def dead_pid():
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    return p.pid


class Tmp(unittest.TestCase):
    def setUp(self):
        self.state = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.state, True)
        self.now = time.time()
        self.me = f"{stamp(self.now)}-{os.getpid()}"


class Live(Tmp):
    """REQ-V370-01: live is the run's process, not a clock."""

    def test_should_read_live_when_the_runs_process_runs(self):
        self.assertIs(board_proc.alive(self.me), True)
        r = board_model.build_run(self.me, [{"event": "task_start", "ts": iso(self.now - 30), "feature": "f", "n": 1}], self.now)
        self.assertTrue(r["live"])
        self.assertEqual(r["outcome"], "running")

    def test_should_read_interrupted_when_the_process_is_gone(self):
        rid = f"{stamp(self.now - 60)}-{dead_pid()}"
        ev = [{"event": "task_start", "ts": iso(self.now - 60), "feature": "f", "n": 1}, {"event": "dispatch", "ts": iso(self.now - 50), "role": "builder"}]
        r = board_model.build_run(rid, ev, self.now)
        self.assertFalse(r["live"])
        self.assertEqual(r["outcome"], "interrupted")
        build = next(s for s in r["steps"] if s["kind"] == "build")
        self.assertEqual((build["state"], build["note"]), ("bad", "process gone"))

    @unittest.skipIf(shutil.which("ps") is None, "no ps: the start-time check degrades to the pid check")
    def test_should_read_live_when_tz_differs_from_the_systems_zone(self):  # #825: ps printed the system zone, mktime read it in TZ
        system = subprocess.run(["date", "+%z"], capture_output=True, text=True, env={k: v for k, v in os.environ.items() if k != "TZ"}).stdout.strip()
        try:
            with mock.patch.dict(os.environ, {"TZ": "XST+12" if system != "-1200" else "XST-14"}):  # POSIX, no tzdata; west unless it is -12
                time.tzset(), board_proc._STARTED.clear()
                live = board_proc.alive(f"{stamp(time.time())}-{os.getpid()}")
        finally:
            time.tzset(), board_proc._STARTED.clear()
        self.assertIs(live, True, system)

    @unittest.skipIf(shutil.which("ps") is None, "no ps: the start-time check degrades to the pid check")
    def test_should_not_read_live_when_the_pid_was_reused(self):
        self.assertIs(board_proc.alive(f"{stamp(self.now - 7200)}-{os.getpid()}"), False)

    @unittest.skipIf(shutil.which("ps") is None, "no ps: the recorded start time cannot be compared")
    def test_should_use_the_recorded_start_time_when_task_start_has_one(self):
        import resume
        ev = lambda lstart: [{"event": "task_start", "ts": iso(self.now), "feature": "f", "n": 1, "pid": os.getpid(), "lstart": lstart}]
        board_proc._STARTED.clear()
        self.assertTrue(board_model.build_run(self.me, ev(resume.proc_start(os.getpid())), self.now)["live"])
        self.assertEqual(board_model.build_run(self.me, ev("Mon Jan  1 00:00:00 2001"), self.now)["outcome"], "interrupted")

    def test_should_keep_the_stale_rule_when_the_id_names_no_pid(self):
        self.assertIsNone(board_proc.alive("r1"))
        old = board_model.build_run("r1", [{"event": "task_start", "ts": iso(self.now - 5 * 3600), "feature": "f", "n": 1}], self.now)
        new = board_model.build_run("r1", [{"event": "task_start", "ts": iso(self.now - 60), "feature": "f", "n": 1}], self.now)
        self.assertEqual((old["outcome"], new["outcome"]), ("stale", "running"))


class Story(Tmp):
    """REQ-V370-02: organizer journals are a story lane, never ghost tasks."""

    def setUp(self):
        super().setUp()
        cfg = self.state / "run-config.json"
        cfg.write_text(json.dumps({"organize": {"story_usd": 2.5}}))
        t, gone = self.now, dead_pid()
        stage = lambda st: {"issue": 45, "repo": "o/r", "stage": st, "step": f"step {st}", "feature": "vo"}
        self.org = [journal(self.state, f"{stamp(t - 900)}-{gone}", [("organize_stage", t - 900, stage("spec")),
                                                                     ("run_setup", t - 899, {"config": str(cfg), "runners": {}}),
                                                                     ("usage", t - 700, {"role": "planner", "total_cost_usd": 0.88}),
                                                                     ("spec_pr_opened", t - 690, {"pr": 59})]),
                    journal(self.state, f"{stamp(t - 600)}-{gone}", [("organize_stage", t - 600, stage("tasks")),
                                                                     ("organize_task", t - 400, {"issue": 45, "n": 1, "rc": 0})])]
        self.t1 = f"{stamp(t - 590)}-{gone}"
        journal(self.state, self.t1, [("task_start", t - 590, {"feature": "vo", "n": 1}),
                                      ("run_setup", t - 590, {"config": str(cfg), "runners": {"builder": {"model": "claude-x-builder"}}}),
                                      ("usage", t - 500, {"role": "builder", "total_cost_usd": 0.47}), ("pushed", t - 410, {})])
        # live ids carry this process's pid and a stamp after its start (an earlier stamp reads as a reused pid)
        self.org.append(journal(self.state, f"{stamp(t)}-{os.getpid()}", [("organize_stage", t - 120, stage("tasks"))]))
        self.t2 = f"{stamp(t + 1)}-{os.getpid()}"
        journal(self.state, self.t2, [("task_start", t - 110, {"feature": "vo", "n": 2}),
                                      ("usage", t - 60, {"role": "inspector", "total_cost_usd": 0.2}), ("dispatch", t - 50, {"role": "builder"})])
        journal(self.state, f"{stamp(t - 5)}-{gone}", [("organize_skip", t - 5, {"issue": 45, "why": "held"})])
        journal(self.state, f"{stamp(t - 2 * 86400)}-{gone}", [("organize_stage", t - 2 * 86400, {**stage("spec-review"), "issue": 9})])
        # #45 of another repo, an hour ago: its own lane, never this story's spend
        journal(self.state, f"{stamp(t - 3600)}-{gone}", [("organize_stage", t - 3600, {**stage("spec"), "repo": "o/other", "feature": "x"}),
                                                          ("usage", t - 3500, {"role": "planner", "total_cost_usd": 0.86})])

    def test_should_make_one_story_lane_when_organizer_journals_share_an_issue(self):
        b = board_model.collect(self.state, self.now)
        self.assertEqual({r["id"] for r in b["runs"]}, {self.t1, self.t2})
        self.assertEqual([(s["repo"], s["issue"]) for s in b["stories"]], [("o/r", 45), ("o/other", 45)])
        s = b["stories"][0]
        self.assertEqual((s["issue"], s["feature"], s["stage"], s["live"], s["held"]), (45, "vo", "tasks", True, None))
        self.assertEqual([t["n"] for t in s["tasks"]], [2, 1])
        self.assertAlmostEqual(s["spent"], 0.88 + 0.47 + 0.2)
        self.assertEqual(s["cap"], 2.5)
        self.assertEqual(b["stories_older"], 1, "a lane idle for a day is counted, not shown")

    def test_should_mark_the_story_held_when_the_newest_organizer_event_is_a_hold(self):
        with open(self.org[-1], "a") as f:
            f.write(json.dumps({"event": "organize_held", "ts": iso(self.now), "issue": 45, "reason": "over budget"}) + "\n")
        self.assertEqual(board_model.collect(self.state, self.now)["stories"][0]["held"], "over budget")

    def test_should_key_a_pass_by_the_story_it_worked_when_it_skipped_an_earlier_pick(self):
        import board_story
        t, rid = self.now, "20261222T100000-7"
        older = ("20261222T090000-7", [{"event": "organize_stage", "issue": 3, "repo": "o/r", "stage": "review", "feature": "v3", "ts": iso(t - 99)}])
        both = (rid, [{"event": "organize_skip", "issue": 3, "why": "done", "ts": iso(t)},
                      {"event": "organize_stage", "issue": 5, "repo": "o/r", "stage": "tasks", "feature": "v5", "ts": iso(t)}])
        lanes = {s["issue"]: (s["feature"], s["stage"]) for s in board_story.build_stories([both, older], [])}
        self.assertEqual(lanes, {5: ("v5", "tasks"), 3: ("v3", "done")})
        # a repo-A pass that skips #3 as done: repo A's #3 is merged, never repo B's newer #3
        a3 = ("20261222T080000-7", [{"event": "organize_stage", "issue": 3, "repo": "o/a", "stage": "review", "feature": "a3", "ts": iso(t)}])
        b3 = ("20261222T100000-8", [{"event": "organize_stage", "issue": 3, "repo": "o/b", "stage": "review", "feature": "b3", "ts": iso(t)}])
        pa = ("20261222T110000-7", [{"event": "organize_skip", "issue": 3, "why": "done", "ts": iso(t)},
                                    {"event": "organize_stage", "issue": 7, "repo": "o/a", "stage": "tasks", "feature": "a7", "ts": iso(t)}])
        got = {(s["repo"], s["issue"]): s["stage"] for s in board_story.build_stories([pa, b3, a3], [])}
        self.assertEqual(got, {("o/a", 7): "tasks", ("o/b", 3): "review", ("o/a", 3): "done"})
        # a live pass that skips #3 does not make #3 live
        stage5 = {"event": "organize_stage", "issue": 5, "repo": "o/a", "stage": "tasks", "feature": "a5", "ts": iso(t)}
        live = (f"{stamp(time.time())}-{os.getpid()}", [{"event": "organize_skip", "issue": 3, "why": "held", "ts": iso(t)}, stage5])
        got = {s["issue"]: s["live"] for s in board_story.build_stories([live, a3], [])}
        self.assertEqual(got, {5: True, 3: False})
        norepo = ("20261211T090000-7", [{"event": "organize_stage", "issue": 33, "stage": "decision", "feature": "v33", "ts": iso(t)}])
        self.assertEqual([(s["repo"], s["issue"]) for s in board_story.build_stories([norepo], [])], [("", 33)],
                         "a journal from before stages named the repo still makes its lane")

    def test_should_list_the_story_with_its_stage_spend_and_task_runs_to_follow(self):
        snap = {"docker": None, "error": "x", "containers": [], "at": None}
        page = lambda *a, **kw: board_live.page(self.state, self.now, snap, "tok", *a, **kw)[0]
        self.assertIn("$1.55 of $2.50", page())
        self.assertIn('href="/?story=45&amp;repo=o/r"', page())
        self.assertIn(f'href="/?run={self.t1}"', page(story=(45, "o/r")))  # REQ-V470-04: a story's task run opens by its id
        self.assertIn('<li class="st done" data-k="pick"', page(self.t2))  # its story stations come from the lane


class Waiting(Tmp):
    """REQ-V370-03: a rerun settles an escalation; a step names the model its run ran."""

    def esc(self, rid, t):
        work = self.state / "work" / rid
        work.mkdir(parents=True)
        (work / "escalation.md").write_text("x")
        journal(self.state, rid, [("task_start", t, {"feature": "f", "n": 3, "work": str(work)}), ("escalated", t + 5, {"reason": "red"})])

    def test_should_keep_an_escalation_waiting_when_nothing_reran_it(self):
        self.esc("20261222T100000-1", self.now - 3600)
        self.assertEqual(len(board_model.collect(self.state, self.now)["escalations"]), 1)

    def test_should_settle_an_escalation_when_a_later_run_of_the_task_exists(self):
        self.esc("20261222T100000-1", self.now - 3600)
        journal(self.state, "20261222T110000-1", [("task_start", self.now - 1800, {"feature": "f", "n": 3}), ("pushed", self.now - 1700, {})])
        self.assertEqual(board_model.collect(self.state, self.now)["escalations"], [])

    def test_should_keep_an_escalation_waiting_when_another_repo_ran_a_task_of_the_same_name(self):
        self.esc("20261222T100000-1", self.now - 3600)
        ev = self.state / "journal" / "20261222T100000-1.jsonl"
        ev.write_text(ev.read_text().replace('"n": 3,', '"n": 3, "repo": "o/a",', 1))
        journal(self.state, "20261222T110000-1", [("task_start", self.now - 1800, {"feature": "f", "n": 3, "repo": "o/b"}), ("pushed", self.now - 1700, {})])
        self.assertEqual(len(board_model.collect(self.state, self.now)["escalations"]), 1)

    def test_should_name_a_steps_model_from_its_run_not_the_config(self):
        journal(self.state, "20261222T110000-1", [("task_start", self.now - 60, {"feature": "f", "n": 1}),
                                                   ("run_setup", self.now - 60, {"runners": {"builder": {"model": "claude-x-builder"}}}),
                                                   ("dispatch", self.now - 50, {"role": "builder"}),
                                                   ("dispatched", self.now - 20, {"role": "builder", "rc": 0, "seconds": 30, "report_exists": True}),
                                                   ("pushed", self.now - 10, {})])
        journal(self.state, "20261222T120000-1", [("organize_stage", self.now - 5, {"issue": 9, "stage": "spec", "feature": "f"})])
        (self.state / "config.json").write_text(json.dumps({"runners": {"builder": {"model": "claude-stale-config"}}}))
        page = board_view.render(board_model.collect(self.state, self.now))
        self.assertIn("claude-x-builder", page)
        self.assertNotIn("claude-stale-config", page)


STREAM = [{"type": "system", "subtype": "init"},
          {"type": "assistant", "message": {"content": [{"type": "text", "text": "reading"},
                                                        {"type": "tool_use", "id": "1", "name": "Edit", "input": {"file_path": "src/A.java"}}]}},
          {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "1", "content": "SECRET-RESULT"}]}},
          {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "2", "name": "Bash", "input": {"command": "mvn -q  test " + "x" * 300}}]}}]
STREAM += [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": str(i), "name": "Grep", "input": {"pattern": f"p{i}"}}]}}
           for i in range(3, 6)]


class Health(Tmp):
    """REQ-V370-05: docker, containers, the live run's process and activity, the agent's latest calls."""

    def fake_docker(self, rc=0):
        bin_ = self.state / "bin"
        bin_.mkdir()
        d = bin_ / "docker"
        d.write_text("#!/bin/sh\n" + (f"exit {rc}\n" if rc else "") + 'case "$1" in version) echo 27.4.1;; '
                     "ps) printf 'specter-box-1\\tspecter-box:1\\t3 minutes ago\\n';; esac\n")
        d.chmod(d.stat().st_mode | stat.S_IEXEC)
        return {"PATH": f"{bin_}:/usr/bin:/bin"}

    def live_run(self, age):
        work = self.state / "work" / self.me
        (work / "reports").mkdir(parents=True)
        out = work / "reports" / "build-0.md.stdout"
        out.write_text("".join(json.dumps(e) + "\n" for e in STREAM))
        j = journal(self.state, self.me, [("task_start", self.now - age, {"feature": "f", "n": 1, "work": str(work)}),
                                          ("dispatch", self.now - age, {"role": "builder"})])
        for p in (out, j):
            os.utime(p, (self.now - age, self.now - age))

    def test_should_read_docker_and_its_containers_when_docker_answers(self):
        h = board_live.health(self.fake_docker())
        self.assertEqual((h["docker"], h["containers"]), ("27.4.1", [["specter-box-1", "specter-box:1", "3 minutes ago"]]))

    def test_should_say_unreachable_when_docker_fails(self):
        h = board_live.health(self.fake_docker(rc=1))
        self.assertIsNone(h["docker"])
        self.assertEqual(h["containers"], [])

    def test_should_render_the_health_panel_and_mark_a_quiet_run(self):
        self.live_run(1200)
        snap = board_live.health(self.fake_docker())
        page, _ = board_live.page(self.state, self.now, snap, "tok")
        for want in ("Line health", "27.4.1", "specter-box-1", "quiet", 'name="token" value="tok"', 'data-v="'):
            self.assertIn(want, page)
        self.assertNotIn("SECRET-RESULT", page)
        self.assertNotIn('http-equiv="refresh"', page)


class Serve(Tmp):
    """REQ-V370-04 and -06: the served page, its version, and STOP behind the token, Host and Origin checks."""

    def setUp(self):
        super().setUp()
        journal(self.state, "20261222T100000-1", [("task_start", self.now - 60, {"feature": "f", "n": 1}), ("pushed", self.now - 10, {})])
        self.srv = board_live.make_server(self.state, 0, lambda: {"docker": "27.4.1", "containers": [], "at": self.now})
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def call(self, method, path, body=None, host=None, origin=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        headers = {"Host": host or f"127.0.0.1:{self.port}"}
        if origin:
            headers["Origin"] = origin
        if body is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        c.request(method, path, body=body, headers=headers)
        r = c.getresponse()
        out = (r.status, r.read().decode(), dict(r.getheaders()))
        c.close()
        return out

    def token(self):
        return re.search(r'name="token" value="([^"]+)"', self.call("GET", "/")[1])[1]

    def test_should_serve_the_board_and_a_version_that_moves_with_the_journal(self):
        code, page, headers = self.call("GET", "/")
        self.assertEqual(code, 200)
        self.assertIn("<h1>Control room</h1>", page)
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        v1 = self.call("GET", "/v")[1]
        self.assertEqual(self.call("GET", "/v")[1], v1)
        journal(self.state, "20261222T110000-1", [("task_start", self.now - 5, {"feature": "g", "n": 2})])
        self.assertNotEqual(self.call("GET", "/v")[1], v1)

    def test_should_refuse_a_foreign_host_or_site_on_any_request(self):
        self.assertEqual(self.call("GET", "/", host="evil.example")[0], 403)
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.request("GET", "/", headers={"Host": f"127.0.0.1:{self.port}", "Sec-Fetch-Site": "cross-site"})
        self.assertEqual(c.getresponse().status, 403, "another site's page costs no render")
        c.close()
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.request("GET", "/", headers={"Host": f"127.0.0.1:{self.port}", "Sec-Fetch-Site": "cross-site", "Sec-Fetch-Mode": "navigate",
                                       "Sec-Fetch-Dest": "document"})
        self.assertEqual(c.getresponse().status, 200, "a link clicked in an issue or chat opens the page")
        c.close()

    def test_should_move_the_version_when_the_server_restarts_or_a_runs_process_dies(self):
        snap = {"docker": "27.4.1", "containers": [], "at": self.now}
        self.assertNotEqual(board_live.version(self.state, snap, "a"), board_live.version(self.state, snap, "b"),
                            "a tab open across a restart must swap in the new token")
        p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        self.addCleanup(p.kill)
        journal(self.state, f"{stamp(time.time())}-{p.pid}", [("task_start", self.now, {"feature": "g", "n": 1})])
        v1 = board_live.version(self.state, snap, "a")
        p.kill()
        p.wait()
        self.assertNotEqual(board_live.version(self.state, snap, "a"), v1, "a killed run leaves no journal line: the page must still learn")

    def test_should_refuse_stop_without_the_token_host_and_origin(self):
        tok = self.token()
        stop = self.state / "STOP"
        nav = {"Sec-Fetch-Site": "cross-site", "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Dest": "document"}
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.request("POST", "/stop", body=f"token={tok}", headers={"Host": f"127.0.0.1:{self.port}", **nav})
        self.assertEqual(c.getresponse().status, 403, "a cross-site form post is no navigation the page allows")
        c.close()
        for body, host, origin in ((None, None, None), ("token=wrong", None, None), (f"token={tok}", "evil.example", None),
                                   (f"token={tok}", None, "http://evil.example"), (f"token={tok}", None, "null")):
            self.assertEqual(self.call("POST", "/stop", body or "", host, origin)[0], 403, (body, host, origin))
            self.assertFalse(stop.exists())

    def test_should_write_and_clear_stop_when_the_form_is_right(self):
        tok, stop = self.token(), self.state / "STOP"
        code, _, headers = self.call("POST", "/stop", f"token={tok}", origin=f"http://127.0.0.1:{self.port}")
        self.assertEqual((code, headers.get("Location")), (303, "/"))
        self.assertTrue(stop.exists())
        self.assertIn("STOP is on", self.call("GET", "/")[1])
        self.assertEqual(self.call("POST", "/go", f"token={tok}", host=f"localhost:{self.port}")[0], 303)
        self.assertFalse(stop.exists())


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
                ("organize_stage", t + 1, {"issue": issue, "repo": repo, "stage": "tasks", "step": text, "feature": "mine-feat" if repo == self.A else "OTHERTEXT-feat"}),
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


class Detach(Tmp):
    """REQ-V370-04: --detach starts one server in its own session; a second call finds it; --stop ends it."""

    def run_cli(self, *args):
        env = {**os.environ, "HOME": str(self.state)}
        return subprocess.run([sys.executable, str(O / "specter_run.py"), "serve", *args], capture_output=True, text=True, env=env, timeout=30)

    def test_should_start_one_server_and_stop_it(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = str(s.getsockname()[1])
        first = self.run_cli("--detach", "--port", port)
        self.addCleanup(self.run_cli, "--stop")
        self.assertEqual(first.returncode, 0, first.stderr)
        pidfile = self.state / ".specter-run" / "serve.pid"
        pid = int(pidfile.read_text().split()[0])
        second = self.run_cli("--detach", "--port", port)
        self.assertIn("already serving", second.stdout)
        self.assertEqual(int(pidfile.read_text().split()[0]), pid)
        c = http.client.HTTPConnection("127.0.0.1", int(port), timeout=10)
        c.request("GET", "/v")
        self.assertEqual(c.getresponse().status, 200)
        c.close()
        self.assertEqual(self.run_cli("--stop").returncode, 0)
        for _ in range(50):
            if not pidfile.exists():
                break
            time.sleep(0.1)
        self.assertFalse(pidfile.exists())

    @unittest.skipIf(shutil.which("ps") is None, "no ps: --stop refuses to signal at all")
    def test_should_not_signal_a_stranger_when_the_pid_file_names_a_reused_pid(self):
        state = self.state / ".specter-run"
        state.mkdir()
        (state / "serve.pid").write_text(f"{os.getpid()} 1\n")  # this test process: alive, but not `serve`
        out = self.run_cli("--stop")
        self.assertEqual((out.returncode, out.stdout.strip()), (0, "control room: not running"))


if __name__ == "__main__":
    unittest.main()
