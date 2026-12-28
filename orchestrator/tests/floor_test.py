"""v380 follow a task, the view (REQ-V380-05..07): the floor and the trace of one followed run, the timeline the page replays,
which run the served page follows, and the page's weight. Journals and streams in a temp state dir; the server on an
ephemeral port in a thread. Run: python3 floor_test.py"""
import http.client
import json
import re
import shutil
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from journey_test import RUN, TASK9, at, call, cut, ev, result, stream  # noqa: E402
import board  # noqa: E402
import board_live  # noqa: E402
import board_view  # noqa: E402

ORDER = ["pick", "spec", "approval", "preflight", "passlist", "build", "verify", "gates", "review", "pr", "bar", "close"]


def write(state, rid, events, hms=None):
    p = Path(state) / "journal" / f"{rid}.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(e) + "\n" for e in (cut(events, hms) if hms else events)))


def timeline(page):
    m = re.search(r'<script type="application/json" id="tl">(.*?)</script>', page, re.S)
    return json.loads(m[1]) if m else None


class Tmp(unittest.TestCase):
    def setUp(self):
        self.state = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.state, True)
        self.work = self.state / "work" / RUN
        self.ev = [dict(e, work=str(self.work)) if e["event"] == "task_start" else e for e in TASK9]

    def page(self, now, run=None):
        return board_view.render(board.model(self.state, now, run=run))


class Floor(Tmp):  # REQ-V380-05
    def test_should_draw_twelve_stations_in_three_zones_with_the_ghost_on_the_open_one(self):
        write(self.state, "20261222T202732-1", self.ev, "20:36:10")  # pid 1: never this test's process, so alive() answers None
        page = self.page(at("20:36:10") + 60)
        floor = page[page.index('id="floor"'):page.index('id="trace"')]
        self.assertEqual(re.findall(r'<li class="st [a-z]+" data-k="([a-z]+)"', floor), ORDER)
        self.assertEqual(re.findall(r'class="zl hand">([^<]+?) *<', floor), ["the story", "this task's run", "into the story"])
        self.assertEqual(re.findall(r'<li class="st now" data-k="([a-z]+)"[^>]*aria-current="step"', floor), ["review"])
        self.assertIn('<span class="who">Inspector<span class="md"><i> · </i>opus</span></span>', floor)  # the model on its own line
        self.assertIn("1m 09s\n$0.40", floor)  # the pass list: its time, then its exact cost
        self.assertIn("not organizer-driven", floor)  # no story lane holds this run: the story stations say so, never guess

    def test_should_say_on_the_opened_station_that_its_stream_was_not_drawn(self):  # REQ-V390-04
        write(self.state, "20261222T202732-1", self.ev, "20:36:10")
        stream(self.work / "reports" / "review-0.md.stdout", [call("20:34:44", "t1", "Read", "x")])
        with mock.patch("board_journey.STREAM_MAX", 10):
            page = self.page(at("20:36:10") + 60)
        self.assertIn('<p class="c-bad">review-0.md.stdout is over the 0 MB read cap: its calls are not drawn</p>', page)

    def test_should_label_the_loop_back_to_build_with_its_fix_rounds(self):
        red = [e if e["event"] != "gate" else dict(e, rc=1) for e in cut(self.ev, "20:34:28")]
        red += [ev("20:34:40", "dispatch", role="builder"), ev("20:36:00", "dispatched", role="builder", rc=0, seconds=80,
                                                                timed_out=False, report_exists=True)]
        write(self.state, "20261222T202732-1", red)
        page = self.page(at("20:36:05"))
        self.assertIn("a red check goes back to Build · 1 fix round", page)
        builds = [(x["r"], x["f"]) for x in timeline(page)["steps"] if x["k"] == "build"]
        self.assertEqual(builds, [(0, "done"), (1, "done")])  # the round 1 Build is a second bar on the Build row

    def test_should_say_the_outcome_of_an_escalated_run_with_what_to_do(self):
        esc = cut(self.ev, "20:34:28") + [ev("20:34:30", "escalated", reason="gates red <b>twice</b>", category="red twice",
                                              action="read the gate log")]
        write(self.state, "20261222T202732-1", esc)
        page = self.page(at("20:40:00"))
        self.assertIn("gates red &lt;b&gt;twice&lt;/b&gt;", page)
        self.assertIn("<b>red twice.</b> read the gate log", page)


class Trace(Tmp):  # REQ-V380-06
    def setUp(self):
        super().setUp()
        stream(self.work / "reports" / "review-0.md.stdout", [call("20:34:44", "t1", "Read", f"{self.work}/review/src/A.java"),
                                                              result("20:34:45", "t1"),
                                                              call("20:35:00", "t2", "Grep", "</script><img src=x onerror=alert(1)>")])
        write(self.state, "20261222T202732-1", self.ev, "20:36:10")
        self.html = self.page(at("20:36:10") + 30)

    def test_should_embed_the_timeline_as_inert_json_the_page_replays(self):
        tl = timeline(self.html)
        self.assertEqual([s["k"] for s in tl["steps"]], ["preflight", "passlist", "build", "verify", "gates", "review", "pr"])
        self.assertEqual(tl["steps"][5]["calls"][1][2:], ["Grep", "</script><img src=x onerror=alert(1)>"])
        self.assertTrue(tl["live"])
        self.assertGreaterEqual(tl["D"], tl["T"])  # the axis leaves room for a live run to grow until the next swap
        self.assertNotIn("<img", self.html)
        self.assertNotIn(str(self.state), self.html)

    def test_should_draw_one_row_per_run_station_with_a_tick_per_tool_call(self):
        trace = self.html[self.html.index('id="trace"'):]
        self.assertEqual(re.findall(r'<div class="row [a-z]+" data-k="([a-z]+)"', trace),
                         ["preflight", "passlist", "build", "verify", "gates", "review", "pr"])
        self.assertEqual(len(re.findall(r'<i class="tk"', trace)), 2)
        self.assertIn('type="range"', trace)
        for a in ("prev", "play", "next"):
            self.assertIn(f'data-a="{a}"', trace)
        self.assertIn('<button type="button" class="btn" data-a="live" hidden>Back to live</button>', trace)  # shown once you leave live

    def test_should_open_the_live_station_with_its_calls_relative_to_the_work_dir(self):
        det = self.html[self.html.index('id="det"'):]
        self.assertIn("review/src/A.java", det)
        self.assertIn("calls so far", det)


class Axis(unittest.TestCase):  # #836
    def test_should_show_seconds_when_ticks_are_under_a_minute_apart(self):
        import board_floor
        labels = re.findall(r">([0-9:]+)</span>", board_floor.axis({"t0": at("20:27:56")}, 150))
        self.assertTrue(len(labels) > 1 and len(set(labels)) == len(labels), labels)
        self.assertTrue(all(len(x) == 5 for x in re.findall(r">([0-9:]+)</span>", board_floor.axis({"t0": at("20:27:56")}, 900))))

    def test_should_shift_each_label_by_its_own_place_so_none_leaves_the_axis(self):  # #834
        import board_floor
        for t0, d in ((at("20:27:56"), 150), (at("20:30:14"), 900), (at("23:59:30"), 3600)):
            spans = re.findall(r'<span style="left:([0-9.]+)%;transform:translateX\(-([0-9.]+)%\)">', board_floor.axis({"t0": t0}, d))
            self.assertTrue(spans, (t0, d))
            # a label at p% of the axis moves left by p% of its own width: its edges stay inside the axis at any width
            self.assertTrue(all(left == shift for left, shift in spans), spans)


class Weight(Tmp):  # REQ-V380-07
    def test_should_render_only_the_followed_run_and_stay_under_300_kb_with_fifty_runs(self):
        for i in range(49):
            write(self.state, f"20261222T1{i:05d}-1", [dict(e, feature=f"f{i}") if e["event"] == "task_start" else e for e in self.ev])
        write(self.state, "20261222T202732-1", self.ev)
        page = self.page(at("20:40:00"))
        self.assertLess(len(page.encode()), 300_000)
        self.assertEqual(page.count('id="floor"'), 1)
        self.assertEqual(timeline(page)["id"], "20261222T202732-1")  # the newest run, nothing live


class Follow(Tmp):  # REQ-V380-07
    def setUp(self):
        super().setUp()
        write(self.state, "20261222T202732-1", self.ev)
        write(self.state, "20261222T190000-1", [dict(e, n=7) if e["event"] == "task_start" else e for e in self.ev])
        self.srv = board_live.make_server(self.state, 0, lambda: {"docker": "27", "error": None, "containers": [], "at": time.time()})
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def get(self, path):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_address[1], timeout=10)
        c.request("GET", path)
        r = c.getresponse()
        return r.status, r.read().decode()

    def test_should_follow_the_run_the_query_names(self):
        code, page = self.get("/?run=20261222T190000-1")
        self.assertEqual((code, timeline(page)["id"]), (200, "20261222T190000-1"))
        self.assertIn('href="?run=20261222T202732-1"', page)  # the rail follows another run by its id
        self.assertIsNone(timeline(self.get("/")[1]))  # v470: the front page is the stories; a run opens from its task

    def test_should_open_the_older_runs_fold_when_it_holds_the_followed_run(self):
        write(self.state, "20261201T202732-1", [dict(e, ts=e["ts"].replace("2026-12-22", "2026-12-01")) for e in self.ev])
        self.assertIn('<details id="older-runs" open>', self.get("/?run=20261201T202732-1")[1])  # before today, still in sight

    def test_should_follow_the_default_run_when_the_query_names_an_organizer_journal(self):
        write(self.state, "20261222T100000-1", [{"ts": "2026-12-22T10:00:00Z", "event": "organize_stage", "issue": 5, "stage": "spec"}])
        self.assertEqual(timeline(self.get("/?run=20261222T100000-1")[1])["id"], "20261222T202732-1")

    def test_should_follow_a_stub_when_an_asked_journal_past_the_rail_breaks_the_model(self):
        b = {**board.board_model.collect(self.state, time.time()), "runs": []}  # as if past the newest MAX_RUNS
        with mock.patch.object(board.board_model, "build_run", side_effect=ValueError("poisoned")):
            tl = board.followed(b, self.state, "20261222T190000-1")
        self.assertEqual((tl["id"], tl["outcome"]), ("20261222T190000-1", "unreadable"))

    def test_should_refuse_a_run_id_that_is_not_a_journal(self):
        self.assertEqual(self.get("/?run=../../etc/passwd")[0], 400)
        self.assertEqual(self.get("/?run=20991231T000000-1")[0], 404)

    def test_should_swap_in_the_followed_runs_page_not_the_default(self):
        self.assertIn("fetch(location.pathname+location.search", board_view.SCRIPT)


if __name__ == "__main__":
    unittest.main()
