"""route.Route.release and meeting.Meeting.carry for the build manager's seat (v520 task 1): its release writes release-call.md and
the file's sha256 on the reset row, the next run carries the record into the prompts under the seat's label, and a halt after it
still goes to the Board with no seat. Run: python3 release_test.py (o22 runs it)."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import escalate  # noqa: E402
import escalation  # noqa: E402
import meeting  # noqa: E402
import route  # noqa: E402
from halt import Halt  # noqa: E402
from route_test import RECORD, answer  # noqa: E402

PROMPTS = Path(__file__).resolve().parent.parent / "prompts"
DECIDED = "Decided by: build-manager (rung build manager), run r1"


class Run(meeting.Meeting, route.Route):
    """A task run's Route and Meeting, as TaskRun mixes them."""


def journal(r, path):
    path.write_text("")
    r.events = []
    r.journal = SimpleNamespace(path=path, write=lambda ev, **kw: r.events.append((ev, kw)))


class ReleaseTest(unittest.TestCase):
    """[REQ-V520-01] The build manager's release: the record file and its digest row; no file for another seat or a withheld record."""
    def released(self, kind="gates", work=None, withheld=False):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        t, r = Path(tmp.name), Run()
        journal(r, t / "r1.jsonl")
        r.rows, r.posts = [], []
        r.plat = SimpleNamespace(repo="o/r", issue=7, post_comment=lambda n, obj, key, body: r.posts.append((n, obj, key, body)))
        r.cfg = {"runtime": "container", "runners": {"planner": {"model": "claude-opus-5-5"}}}
        r.claimed, r.inv, r.feature, r.n, r.reset_row = True, {"work": []}, "f", 1, None
        r.work = work or t / "work" / "r1"
        if work is None:
            r.work.mkdir(parents=True)
        r.dispatch_once = lambda role, template, name, cwd, retry=False, **fields: answer("release")
        r.post_body, r.soft_row = (lambda h, cost, src, **k: "\n".join([k["note"]] + k["decision"])), r.rows.append
        parse = route.parse_call
        h = Halt(1, "stop", kind=kind)
        with mock.patch.object(route, "history", lambda *a: (None, None, None, None)), \
                mock.patch.object(route, "parse_call", (lambda text: {**parse(text), "record": None}) if withheld else parse):
            call, routed = r.route(h, "the brief")
            self.assertEqual(call, "release")
            return r, r.release(h, "$1", None, "stop after the cap", **routed)

    def ev(self, r, name):
        return [kw for e, kw in r.events if e == name]

    def test_should_write_the_record_and_its_digest_when_the_build_manager_releases(self):
        r, ok = self.released()
        data = (r.work / route.RELEASE_FILE).read_bytes()
        self.assertEqual((ok, data.decode()), (True, "\n".join(RECORD + ["", DECIDED]) + "\n"))  # no heading, no outbox pointer, no fence
        self.assertEqual(self.ev(r, "reset"), [{"feature": "f", "n": 1, "repo": "o/r", "row": "release", "run": "r1",
                                               "sha256": hashlib.sha256(data).hexdigest()}])
        (n, obj, key, body), = r.posts
        self.assertEqual((n, obj, key), (7, "escalation", "task=f/1 run=r1"))
        self.assertIn(route.NOTE_CARRIED, body)
        self.assertNotIn("starts fresh", body)
        self.assertEqual(escalate.released_by(r, Halt(1, "stop", kind="gates"), "release"),
                         "build manager: the next run gets its record")  # the line escalate prints

    def test_should_write_no_file_and_a_plain_row_when_another_seat_releases(self):  # design.md Q2 b
        r, ok = self.released(kind="review")
        self.assertEqual((ok, (r.work / route.RELEASE_FILE).exists()), (True, False))
        self.assertEqual(self.ev(r, "reset"), [{"feature": "f", "n": 1, "repo": "o/r", "row": "release"}])
        self.assertIn(route.NOTE_RELEASED, r.posts[0][3])
        self.assertEqual(escalate.released_by(r, Halt(1, "stop", kind="review"), "release"),
                         "inspection manager: the next run starts fresh")

    def test_should_write_no_file_when_the_record_is_withheld(self):  # a flagged record never reaches a prompt
        r, ok = self.released(withheld=True)
        self.assertEqual((ok, (r.work / route.RELEASE_FILE).exists()), (True, False))
        self.assertEqual(self.ev(r, "reset"), [{"feature": "f", "n": 1, "repo": "o/r", "row": "release"}])

    def test_should_release_nothing_when_the_record_file_cannot_be_written(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        (Path(tmp.name) / "file").write_text("")
        r, ok = self.released(work=Path(tmp.name) / "file" / "r1")
        self.assertEqual((ok, r.posts, self.ev(r, "reset")), (False, [], []))
        self.assertEqual(len(self.ev(r, "release_failed")), 1)


class CarryTest(unittest.TestCase):
    """[REQ-V520-01] The rerun carries a live seat release's record, its digest checked; the bound stays at the Board."""
    def carried(self, data=b"The call: retry\n", digest=None, run="r0", row="release", reset_row=None, place="work/r0",
                name=route.RELEASE_FILE):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        r, t = Run(), Path(tmp.name)
        (t / place).mkdir(parents=True)
        (t / "work").mkdir(exist_ok=True)
        (t / place / name).write_bytes(data)
        journal(r, t / "r1.jsonl")
        r.work, r.plat, r.feature, r.n, r.reset_row = t / "work" / "r1", SimpleNamespace(repo="o/r"), "f", 1, reset_row
        line = row and {"row": row, "run": run, "sha256": hashlib.sha256(data).hexdigest() if digest is None else digest}
        if digest == "none":
            del line["sha256"]
        self.line = line
        with mock.patch.object(route, "history", lambda *a: (None, None, None, line)):
            r.carry()
        return r

    def test_should_carry_the_record_under_the_seats_label_when_its_digest_matches(self):
        r = self.carried()
        self.assertIn("```text\nThe call: retry\n```", r.board_call)
        self.assertIn("The build manager's release on this task (run r0, its digest checked; a seat wrote it, unverified)", r.board_call)
        self.assertNotIn("The Board's call", r.board_call)
        self.assertEqual([kw for e, kw in r.events if e == "release_carried"], [{"run": "r0"}])

    def test_should_halt_as_a_tripwire_before_any_dispatch_when_the_record_file_is_edited_or_gone(self):
        for kw in ({"digest": "0" * 64}, {"run": "r9"}, {"run": "../r0", "place": "r0"}, {"name": meeting.CALL_FILE}):
            with self.assertRaises(Halt) as h:
                self.carried(**kw)
            self.assertEqual(h.exception.kind, "tripwire", kw)
            self.assertIn(route.RELEASE_FILE, h.exception.reason)

    def test_should_carry_nothing_for_a_row_with_no_digest_or_after_a_maintainer_reset(self):  # before v520, or another seat's
        for kw in ({"digest": "none"}, {"digest": ""}, {"reset_row": "14"}):
            r = self.carried(**kw)
            self.assertEqual((r.board_call, r.events), ("", []), kw)

    def test_should_keep_the_boards_bound_for_a_halt_after_a_carried_release(self):  # NOTE_ONCE, not the maintainer
        r = self.carried()
        self.assertEqual(r.second_halt(Halt(1, "x", kind="gates")), {})
        r.claimed, r.inv, r.cfg = True, {"work": []}, {"runtime": "container"}
        with mock.patch.object(route, "history", lambda *a: (None, None, None, self.line)):
            self.assertEqual(r.route(Halt(1, "x", kind="gates"), "b"), (None, {"at": escalation.BOARD, "note": route.NOTE_ONCE}))
        self.assertEqual([kw for e, kw in r.events if e == "manager_skipped"], [{"seat": "build-manager", "reason": "released once"}])

    def test_should_tell_the_inspector_that_a_carried_release_cannot_lower_the_bar(self):
        text = (PROMPTS / "inspector.md").read_text()
        self.assertIn("the build manager's carried release", text)
        self.assertIn("settles only the two-way door it names inside the spec. It cannot lower the bar", text)

    def test_should_tell_the_seat_that_only_the_build_managers_record_reaches_the_rerun(self):  # task 1 review advisory
        text = " ".join((PROMPTS / "manager.md").read_text().split())
        self.assertIn("When you are the build manager, the rerun's builder, fix, pass-list and inspector agents get your decision record", text)
        self.assertIn("Other seats' reruns start fresh.", text)


if __name__ == "__main__":
    unittest.main()
