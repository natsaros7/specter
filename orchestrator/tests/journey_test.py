"""v380 follow a task: the run as a timeline the page replays (REQ-V380-01), each agent's tool calls with their times
(REQ-V380-02), its tokens so far (REQ-V380-03), the run placed in its story (REQ-V380-04). A journal and streams shaped like
a real clean run (task 9 of a cache story). Run: python3 journey_test.py"""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
O = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(O))
import board_journey  # noqa: E402
import board_model  # noqa: E402

RUN = "20261222T202732-86127"


def at(hms):
    return datetime.strptime("2026-12-22T" + hms, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()


def ev(hms, event, **f):
    return {**f, "ts": f"2026-12-22T{hms}Z", "event": event}


TASK9 = [
    ev("20:27:56", "task_start", feature="v2-cache", n=9, repo="example/shop", pid=86127, work="/w/" + RUN),
    ev("20:28:01", "run_setup", runners={}),
    ev("20:28:12", "preflight", rc=0, cmd="['docker', 'info']"),
    ev("20:28:17", "dispatch", role="inspector", model="claude-opus-5-5"),
    ev("20:29:27", "dispatched", role="inspector", rc=0, seconds=69.64, timed_out=False, report_exists=True),
    ev("20:29:28", "usage", role="inspector", total_cost_usd=0.4045),
    ev("20:29:30", "commit", round=0, message="round 0: pass list", head="69c4d39"),
    ev("20:29:31", "dispatch", role="builder", model="claude-haiku-5-5"),
    ev("20:32:22", "dispatched", role="builder", rc=0, seconds=170.32, timed_out=False, report_exists=True),
    ev("20:32:23", "usage", role="builder", total_cost_usd=0.0585),
    ev("20:32:27", "commit", round=0, message="round 0: builder", head="ca2a764"),
    ev("20:32:30", "trust_check", files=10, guarded=[]),
    ev("20:34:28", "gate", rc=0, round=0),
    ev("20:34:42", "dispatch", role="inspector", model="claude-opus-5-5"),
    ev("20:37:30", "dispatched", role="inspector", rc=0, seconds=168.5, timed_out=False, report_exists=True),
    ev("20:37:31", "usage", role="inspector", total_cost_usd=1.0774),
    ev("20:37:37", "review", round=0, blockers=0, advisories=3),
    ev("20:38:24", "pr", ready_rc=0, withheld=0),
    ev("20:38:30", "pushed", branch="orch/v2-cache/task-9", head="ca2a764"),
    ev("20:38:35", "pr_opened", feature="v2-cache", n=9, url="https://github.com/example/shop/pull/66"),
]


def cut(events, hms):
    return [e for e in events if e["ts"] <= f"2026-12-22T{hms}Z"]


def run_at(events, hms, work=None):
    """The board's run model of a journal as it stood at hms, its process alive (a live run until its end event)."""
    ev = [dict(e, work=str(work)) if work and e["event"] == "task_start" else e for e in cut(events, hms)]
    return board_model.build_run(RUN, ev, at(hms), proc=lambda *a: True)


def stream(path, lines):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(l if isinstance(l, str) else json.dumps(l) for l in lines) + "\n")


def call(hms, uid, name, target, mid="m1", usage=None):
    return {"type": "assistant", "timestamp": f"2026-12-22T{hms}.288Z",
            "message": {"id": mid, "usage": usage or {}, "content": [{"type": "tool_use", "id": uid, "name": name,
                                                                        "input": {"file_path": target}}]}}


def result(hms, uid):
    return {"type": "user", "timestamp": f"2026-12-22T{hms}.140Z",
            "message": {"content": [{"type": "tool_result", "tool_use_id": uid, "content": "SECRET-RESULT"}]}}


class Tmp(unittest.TestCase):
    def setUp(self):
        self.state = Path(tempfile.mkdtemp())
        self.work = self.state / "work" / RUN  # what task_start's "work" names; gone once the run ends
        self.kept = self.state / "runs" / RUN / "dispatch"  # record.keep's copies, which outlive the work dir


class Timeline(Tmp):  # REQ-V380-01
    def test_should_place_each_step_of_a_clean_run_on_the_runs_clock(self):
        tl = board_journey.follow(run_at(TASK9, "20:40:00"), self.state)
        steps = [(s["k"], s["s"], s["e"], s["f"]) for s in tl["steps"]]
        self.assertEqual(steps, [("preflight", 0, 16, "done"), ("passlist", 21, 90.6, "done"), ("build", 95, 265.3, "done"),
                                 ("verify", 265.3, 274, "done"), ("gates", 274, 392, "done"), ("review", 406, 574.5, "done"),
                                 ("pr", 574.5, 634, "done")])
        self.assertEqual((tl["t0"], tl["t1"], tl["live"]), (at("20:27:56"), at("20:38:30"), False))
        rev = tl["steps"][5]
        self.assertEqual((rev["who"], rev["model"], rev["cost"], rev["note"]), ("Inspector", "claude-opus-5-5", 1.0774, "no blockers, 3 advisories"))
        self.assertEqual(tl["pr"], 66)

    def test_should_read_live_at_the_open_step_with_the_rest_to_do(self):
        tl = board_journey.follow(run_at(TASK9, "20:36:10"), self.state)
        self.assertTrue(tl["live"])
        self.assertEqual([(s["k"], s["f"], s["e"]) for s in tl["steps"][5:]], [("review", "now", None), ("pr", "todo", None)])
        self.assertEqual(tl["t1"], at("20:36:10"))

    def test_should_stand_in_an_unreadable_stub_when_a_file_breaks_the_timeline(self):  # a prompt or report: untrusted too
        with mock.patch.object(board_journey, "_title", side_effect=[ValueError("poisoned"), None]):
            tl = board_journey.follow(run_at(TASK9, "20:36:10", self.work), self.state)
        self.assertEqual((tl["id"], tl["outcome"], tl["steps"]), (RUN, "unreadable", []))

    def test_should_read_a_live_agents_stream_once_for_its_calls_and_tokens(self):
        stream(self.work / "reports" / "review-0.md.stdout", [call("20:34:44", "t1", "Read", "x", usage={"input_tokens": 5})])
        with mock.patch.object(board_journey, "_stream", wraps=board_journey._stream) as read:
            tl = board_journey.follow(run_at(TASK9, "20:36:10", self.work), self.state)
        self.assertEqual((tl["steps"][5]["tokens"], len(tl["steps"][5]["calls"]), read.call_count), (5, 1, 1))

    def test_should_end_an_agent_step_that_never_closed_at_its_last_call(self):  # its process died: no dispatched line
        stream(self.work / "reports" / "builder-0.md.stdout", [call("20:31:35", "t1", "Edit", "a"), result("20:31:36", "t1"),
                                                               call("20:36:35", "t2", "Edit", "b")])
        ev = [dict(e, work=str(self.work)) if e["event"] == "task_start" else e for e in cut(TASK9, "20:29:31")]
        tl = board_journey.follow(board_model.build_run(RUN, ev, at("20:40:00"), proc=lambda *a: False), self.state)
        build = tl["steps"][2]
        self.assertEqual((build["k"], build["f"], build["s"], build["e"]), ("build", "bad", 95, 519.3))

    def test_should_put_a_fix_round_on_the_build_station(self):
        red = [e if e["event"] != "gate" else dict(e, rc=1) for e in cut(TASK9, "20:34:28")]
        red += [ev("20:34:40", "dispatch", role="planner", model="claude-opus-5-5"),
                ev("20:36:00", "dispatched", role="planner", rc=0, seconds=80, timed_out=False, report_exists=True)]
        tl = board_journey.follow(board_model.build_run(RUN, red, at("20:36:05"), proc=lambda *a: True), self.state)
        fix = tl["steps"][5]
        self.assertEqual((fix["k"], fix["r"], fix["who"], tl["steps"][4]["f"]), ("build", 1, "Planner", "bad"))

    def test_should_read_tool_calls_and_gate_rows_from_the_kept_copies_once_the_work_dir_is_gone(self):
        stream(self.kept / "review-0.md.stdout", ["[specter-run: cut, kept the last 2000000 bytes]",
                                                  call("20:34:44", "t1", "Read", f"{self.work}/review/src/A.java"),
                                                  result("20:34:45", "t1"), call("20:35:00", "t2", "Grep", "</script><b>")])
        (self.kept / "gate-0.out").write_text("### Gates\n- G1 Lint: pass (ok)\n- G2 Tests: pass (ok)\n")
        ev9 = [dict(e, output=f"{self.work}/reports/gate-0.out") if e["event"] == "gate" else e for e in TASK9]
        tl = board_journey.follow(run_at(ev9, "20:40:00", self.work), self.state)
        rev, gates = tl["steps"][5], tl["steps"][4]
        self.assertEqual(rev["calls"], [[408.3, 0.9, "Read", "review/src/A.java"], [424.3, None, "Grep", "</script><b>"]])
        self.assertEqual(gates["gates"], [["G1", "Lint", "ok"], ["G2", "Tests", "ok"]])
        self.assertNotIn(str(self.state), json.dumps(tl))  # no local path reaches the page

    def test_should_count_a_live_agents_tokens_and_calls_but_price_it_only_when_it_ends(self):
        u = {"input_tokens": 2, "cache_creation_input_tokens": 300, "cache_read_input_tokens": 40, "output_tokens": 5}
        stream(self.work / "reports" / "review-0.md.stdout", [call("20:34:44", "t1", "Read", "a", "m1", u), call("20:35:00", "t2", "Read", "b", "m2", u)])
        live = board_journey.follow(run_at(TASK9, "20:36:10", self.work), self.state)["steps"][5]
        self.assertEqual((live["tokens"], live["cost"], len(live["calls"])), (684, None, 2))

    def test_should_name_the_task_from_its_task_line(self):
        (self.kept / "x").parent.mkdir(parents=True)
        (self.kept / "passlist.prompt.md").write_text("# Task\n- [ ] 8 **Other.** x\n- [ ] 9 **Resolve through the cache.** Drop it\n")
        self.assertEqual(board_journey.follow(run_at(TASK9, "20:40:00"), self.state)["title"], "Resolve through the cache")
        self.assertIsNone(board_journey.follow(run_at(TASK9, "20:40:00"), self.state / "none")["title"])

    def test_should_say_not_organizer_driven_when_no_story_lane_has_the_run(self):
        tl = board_journey.follow(run_at(TASK9, "20:40:00"), self.state)
        self.assertEqual([(s["k"], s["f"], s["note"]) for s in tl["story"]],
                         [(k, "todo", "not organizer-driven") for k in ("pick", "spec", "approval", "bar", "close")])
        tl = board_journey.follow(run_at(TASK9, "20:40:00"), self.state, [lane("tasks", "bar-merge: #66 feature=v2-cache")])
        self.assertEqual([(s["k"], s["f"], s["note"]) for s in tl["story"]],
                         [("pick", "done", "earlier"), ("spec", "done", "earlier"), ("approval", "done", "earlier"),
                          ("bar", "now", "#66 waits for the bar"), ("close", "todo", "")])


class Spans(Tmp):  # REQ-V380-02
    def setUp(self):
        super().setUp()
        self.p = self.kept / "review-0.md.stdout"  # a copy: its folder says nothing of the work dir its targets name
        stream(self.p, ['{"type":"system","subtype":"init"', "not json at all",  # a cut first line, a hostile one
                        call("20:34:44", "t1", "Read", f"{self.work}/review/src/A.java"),
                        result("20:34:45", "t1"),
                        call("20:34:46", "t2", "Grep", "redis"),
                        result("20:34:48", "t2"),
                        {"type": "assistant", "message": {"id": "m9", "content": [{"type": "tool_use", "id": "t9", "name": "Read",
                                                                                     "input": {}}]}},  # no timestamp: skipped
                        call("20:34:50", "t3", "Read", f"{self.work}/review/src/B.java")])

    def test_each_call_has_its_start_end_name_and_target_relative_to_the_work_dir(self):
        s = board_journey.spans(self.p, str(self.work))
        self.assertEqual([(x["name"], x["target"]) for x in s], [("Read", "review/src/A.java"), ("Grep", "redis"),
                                                                  ("Read", "review/src/B.java")])
        self.assertAlmostEqual(s[0]["start"], at("20:34:44") + 0.288, places=3)
        self.assertAlmostEqual(s[0]["end"], at("20:34:45") + 0.140, places=3)
        self.assertIsNone(s[2]["end"])  # the last call has no result yet: it runs

    def test_at_cuts_the_stream(self):
        s = board_journey.spans(self.p, str(self.work), at=at("20:34:45"))
        self.assertEqual(len(s), 1)
        self.assertIsNone(s[0]["end"])  # its result came after the cut

    def test_no_absolute_path_and_never_a_result_reaches_a_span(self):
        s = board_journey.spans(self.p, str(self.work))
        self.assertFalse(any(str(self.state) in x["target"] for x in s))
        self.assertNotIn("SECRET-RESULT", json.dumps(s))

    def test_an_id_that_is_not_a_string_never_raises(self):
        stream(self.p, [{"type": "assistant", "timestamp": "2026-12-22T20:34:44.288Z",
                         "message": {"content": [{"type": "tool_use", "id": [], "name": "Read", "input": {}}]}},
                        {"type": "user", "timestamp": "2026-12-22T20:34:45.140Z",
                         "message": {"content": [{"type": "tool_result", "tool_use_id": {}}]}}])
        self.assertEqual([(x["name"], x["end"]) for x in board_journey.spans(self.p, None)], [("Read", None)])

    def test_a_stream_over_the_read_cap_is_skipped(self):  # a live stdout has no write cap; the page must not read it whole
        with mock.patch.object(board_journey, "STREAM_MAX", 100):
            self.assertEqual(board_journey.spans(self.p, str(self.work)), [])

    def test_a_stamp_without_milliseconds_or_with_an_offset_still_counts(self):
        stream(self.p, [dict(call("20:34:44", "t1", "Read", "a"), timestamp="2026-12-22T20:34:44Z"),
                        dict(call("20:34:45", "t2", "Read", "b"), timestamp="2026-12-22T22:34:45.500+02:00")])
        self.assertEqual([x["start"] for x in board_journey.spans(self.p, None)], [at("20:34:44"), at("20:34:45") + 0.5])

    def test_a_missing_file_is_empty(self):
        self.assertEqual(board_journey.spans(self.state / "none.stdout", None), [])

    def test_the_work_dir_itself_and_a_bare_home_never_reach_a_span(self):  # `cd <work>`, `ls -d $HOME`: no trailing slash
        stream(self.p, [call("20:34:44", "t1", "Bash", f"cd {self.work} && ls"),
                        call("20:34:45", "t2", "Bash", "ls -d /srv/home/x /Users/someone; echo /home/agent")])
        with mock.patch.dict(os.environ, {"HOME": str(self.state / "h")}):
            stream(self.kept / "b.md.stdout", [call("20:34:46", "t3", "Read", f"{self.state}/h")])
            got = [x["target"] for x in board_journey.spans(self.p, str(self.work)) + board_journey.spans(self.kept / "b.md.stdout", None)]
        self.assertEqual(got, ["cd . && ls", "ls -d /srv/home/x /Users/someone; echo /home/agent", "~"])  # v390: only the operator's bare home

    def test_a_target_outside_the_work_dir_reads_its_home_as_a_tilde(self):  # a git worktree, the box's maven cache
        stream(self.p, [call("20:34:44", "t1", "Read", "/Users/someone/sandbox.x1/.git/worktrees/review/HEAD"),
                        call("20:34:45", "t2", "Bash", "ls /home/agent/.m2 /root/.m2; cd /Users/someone/ 2>/dev/null")])
        self.assertEqual([x["target"] for x in board_journey.spans(self.p, str(self.work))],
                         ["~/sandbox.x1/.git/worktrees/review/HEAD", "ls ~/.m2 /root/.m2; cd ~/ 2>/dev/null"])


class Leftovers(Tmp):  # REQ-V390-04, the v380 review's leftovers
    def test_a_url_path_under_home_or_another_bare_home_is_kept(self):
        with mock.patch.dict(os.environ, {"HOME": "/Users/op"}):
            for s in ('@GetMapping("/home/{id}")', '@GetMapping("/home/{id}/edit")', "ls /home/agent", "id /Users/someone"):
                self.assertEqual(board_journey.fold(s), s)
            self.assertEqual(board_journey.fold("cd /Users/op; ls /Users/someone/x /home/agent/.m2"), "cd ~; ls ~/x ~/.m2")

    def test_the_operators_own_home_folds_even_glued_to_a_flag_or_scheme(self):  # the review's privacy case
        with mock.patch.dict(os.environ, {"HOME": "/Users/op"}):
            got = [board_journey.fold(s) for s in ("gcc -I/Users/op/x", "open file:///Users/op/r.html",
                                                       "ls /System/Volumes/Data/Users/op/x", "ls /Users/opx")]
        self.assertEqual(got, ["gcc -I~/x", "open file://~/r.html", "ls /System/Volumes/Data~/x", "ls /Users/opx"])

    def test_the_work_dir_is_cut_only_where_a_path_starts(self):
        self.assertEqual(board_journey.fold("/a/w/x/z and /w/x/z and /w/x", "/w/x"), "/a/w/x/z and z and .")

    def test_a_stream_over_the_read_cap_says_so_on_its_step(self):
        stream(self.work / "reports" / "review-0.md.stdout", [call("20:34:44", "t1", "Read", "x")])
        with mock.patch.object(board_journey, "STREAM_MAX", 10):
            tl = board_journey.follow(run_at(TASK9, "20:36:10", self.work), self.state)
        self.assertEqual(tl["steps"][5]["warn"], ["review-0.md.stdout is over the 0 MB read cap: its calls are not drawn"])

    def test_the_escalation_reason_reads_home_as_a_tilde(self):
        with mock.patch.dict(os.environ, {"HOME": "/Users/op"}):
            tl = board_journey.follow({**run_at(TASK9, "20:40:00"), "reason": "gate failed in /Users/op/x"}, self.state)
        self.assertEqual(tl["reason"], "gate failed in ~/x")

    def test_a_stream_that_breaks_is_named_on_its_step_and_the_rest_kept(self):
        stream(self.work / "reports" / "builder-0.md.stdout", [call("20:31:35", "t1", "Edit", "a")])
        stream(self.work / "reports" / "review-0.md.stdout", [call("20:34:44", "t2", "Read", "x")])
        real = board_journey.spans
        bad = lambda p, *a, **k: (_ for _ in ()).throw(ValueError("poisoned")) if Path(p).name == "review-0.md.stdout" else real(p, *a, **k)
        with mock.patch.object(board_journey, "spans", side_effect=bad):
            tl = board_journey.follow(run_at(TASK9, "20:36:10", self.work), self.state)
        self.assertEqual((tl["outcome"], tl["steps"][5]["warn"], len(tl["steps"][2]["calls"])),
                         ("running", ["review-0.md.stdout unreadable (ValueError): its calls are not drawn"], 1))


    def test_a_dispatch_named_twice_draws_its_calls_once(self):  # the proof's swap repeats a `tools` line
        stream(self.work / "reports" / "review-0.md.stdout", [call("20:34:44", "t2", "Read", "x")])
        twice = [ev("20:35:00", "tools", dispatch="review-0"), ev("20:35:30", "tools", dispatch="review-0")]
        tl = board_journey.follow(run_at(TASK9 + twice, "20:36:10", self.work), self.state)
        self.assertEqual(len(tl["steps"][5]["calls"]), 1)


class Tokens(Tmp):  # REQ-V380-03
    def test_a_message_counts_once_and_messages_add_up_with_no_output_or_cost(self):
        p = self.state / "b.stdout"
        u1 = {"input_tokens": 2, "cache_creation_input_tokens": 300, "cache_read_input_tokens": 40, "output_tokens": 5}
        u2 = {"input_tokens": 1, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 400, "output_tokens": 70}
        stream(p, [call("20:30:00", "a", "Read", "x", "m1", u1), call("20:30:01", "b", "Read", "y", "m1", u1),
                   call("20:30:02", "c", "Edit", "z", "m1", u1), call("20:30:05", "d", "Bash", "ls", "m2", u2)])
        t = board_journey.tokens(p)
        self.assertEqual(t, {"input": 3, "cache_write": 300, "cache_read": 440})  # output is under-counted mid-stream: not shown
        self.assertEqual(board_journey.tokens(p, at=at("20:30:03"))["cache_read"], 40)


def lane(stage, step="", feature="v2-cache", repo="example/shop", tasks=()):
    return {"issue": 50, "repo": repo, "feature": feature, "stage": stage, "step": step, "tasks": list(tasks)}


class Journey(unittest.TestCase):  # REQ-V380-04
    def setUp(self):
        self.run = {**run_at(TASK9, "20:40:00"), "pr": 66}

    def story(self, j):
        return {s["kind"]: s["state"] for s in j["story"]}

    def test_the_pr_is_read_from_pr_opened(self):
        self.assertEqual(board_journey.pr_of(TASK9), 66)
        self.assertIsNone(board_journey.pr_of(cut(TASK9, "20:36:10")))

    def test_a_later_task_means_the_bar_merged(self):
        later = {"id": "20261222T205000-9", "feature": "v2-cache", "repo": "example/shop", "n": 10, "start": at("20:50:00")}
        j = board_journey.journey(self.run, [lane("tasks", "dispatch task 10", tasks=[later, self.run])])
        self.assertEqual(self.story(j), {"spec": "ok", "approval": "ok", "bar": "ok", "close": "todo"})

    def test_an_earlier_task_says_nothing_of_this_bar(self):
        earlier = {"id": "20261222T190000-8", "feature": "v2-cache", "repo": "example/shop", "n": 8, "start": at("19:00:00")}
        self.assertEqual(self.story(board_journey.journey(self.run, [lane("tasks", tasks=[self.run, earlier])]))["bar"], "todo")

    def test_the_lane_waiting_on_this_pr_is_live_at_the_bar(self):
        j = board_journey.journey(self.run, [lane("tasks", "bar-merge: #66 feature=v2-cache")])
        self.assertEqual(self.story(j)["bar"], "live")
        j = board_journey.journey(self.run, [lane("tasks", "bar-merge: #660 feature=v2-cache")])
        self.assertEqual(self.story(j)["bar"], "todo")  # another task's PR

    def test_a_story_past_its_tasks_has_merged_the_bar(self):
        self.assertEqual(self.story(board_journey.journey(self.run, [lane("close")]))["close"], "live")
        self.assertEqual(self.story(board_journey.journey(self.run, [lane("done")])),
                         {"spec": "ok", "approval": "ok", "bar": "ok", "close": "ok"})

    def test_a_run_with_no_pr_never_reads_merged(self):  # escalated, then its own retry: nothing reached the bar
        esc = {**self.run, "pr": None}
        retry = {"id": "20261222T205000-9", "feature": "v2-cache", "repo": "example/shop", "n": 9, "start": at("20:50:00")}
        for stage in ("tasks", "close", "done"):
            self.assertEqual(self.story(board_journey.journey(esc, [lane(stage, tasks=[retry, esc])]))["bar"], "todo", stage)

    def test_no_lane_shows_the_run_alone(self):
        j = board_journey.journey(self.run, [lane("tasks", feature="other")])
        self.assertEqual(j["story"], [])
        self.assertIs(j["run"], self.run)

    def test_a_lane_of_another_repo_is_not_this_story(self):
        self.assertEqual(board_journey.journey(self.run, [lane("tasks", repo="o/r")])["story"], [])


if __name__ == "__main__":
    unittest.main()
