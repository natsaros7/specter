"""Station: the Board in the factory (v480, REQ-V480-03 to -05), mixed into TaskRun before Route. A seat's valid `board` call
with a question convenes five lenses: one read-only dispatch each on runners.planner, briefed and counted by the orchestrator's own
kit/scripts/convene.py, run as isolated children without the platform token. Named meeting, not convene: kitload puts kit/scripts
first on sys.path, where the kit's convene.py would shadow a module of that name (follow_up.py's reason).
A call to release goes out as a seat's release does, with board-call.md and its digest; the next run carries it into the prompts,
and a halt after it goes to the maintainer (task 3). The build manager's release is carried the same way, from release-call.md
(v520), and a halt after it keeps the seat's bound: the Board.
Bounds: one meeting per run (escalate runs once), one per task until a maintainer reset (route.Route.board_line), the five lenses one
after another, so a meeting takes at most five times timeout_s."""
import sys
sys.dont_write_bytecode = True
import hashlib
import json
import re
import subprocess
import time
from pathlib import Path

import core
import escalation
from halt import Halt
from route import RELEASE_FILE

CONVENE = Path(__file__).resolve().parent.parent / "kit" / "scripts" / "convene.py"  # the orchestrator's own copy, never the project's
LENSES = ("planner", "build", "inspection", "operations", "maintainer")  # convene.py's order
TIMEOUT = 60  # seconds for each child: it reads local files only
WHO = "the factory, on a seat's board call"
NOTE = "- board: {}, so the meeting did not count: it stays at the Board for a human"
NOTES = {"lens": NOTE.format("a lens gave no answer"), "child": NOTE.format("convene.py failed"),
         "timeout": NOTE.format(f"convene.py ran past {TIMEOUT} s"), "card": NOTE.format("the base's Board card has no Lenses table"),
         "question": NOTE.format("the seat's question is not in the question-file shape"), "tier": NOTE.format("runners.planner is not deep")}
NOTE_TRIP = "- board: a lens changed something outside its outbox, so it goes to the maintainer"
NOTE_CALL = "- board: the Board made its call (below), but its release did not go out, so it waits here for a human"  # release failed
NOTE_MASKED = "- board: the Board's record is withheld, masked or cut, so its call does not count: it stays at the Board for a human"
NOTE_RELEASED = "- board: released by the Board: the next run gets its call"
NOTE_AGAIN = "- board: the Board called this task once since its last maintainer reset, so it goes to the maintainer"
QUESTION_REFUSED = re.compile(r"^convene: the question file(?:'s first line| needs)", re.M)  # convene.py's refusals of the question's shape
CALL_FILE = "board-call.md"  # in the run's kept work dir; its sha256 is in the reset row board
CARRY = "The Board's call on this task (run {}, its digest checked; five lenses counted by convene.py, agents wrote its why lines):"
CARRY_RELEASE = "The build manager's release on this task (run {}, its digest checked; a seat wrote it, unverified):"  # v520
CARRIES = {"board": (CALL_FILE, CARRY, "the Board's call"), "release": (RELEASE_FILE, CARRY_RELEASE, "the build manager's release")}
NOTE_HANDOFF = "- board: the Board's call is an option only a person can carry out, so it goes to the maintainer"
NOTE_UP = "- board: the count sends it to the maintainer, with the options ranked"
TITLE = "## The Board's {} (five lenses counted by convene.py, unverified)"
INTRO = "The lenses' answers are in the kept work dir (outbox/lens-*/); agents wrote the why lines, check them before you act on them."


def _child(args, cwd):
    """convene.py as an isolated child: -I, the allow-listed environment (no token), a timeout; TimeoutExpired past it."""
    return subprocess.run([sys.executable, "-I", "-B", str(CONVENE), *args], cwd=cwd, env=core.child_env(), capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=TIMEOUT)


def _last(text):
    return (text.strip().splitlines() or [""])[-1][:200]


class Meeting:
    """Needs TaskRun's cfg, journal, work, outbox, inv, cost, reported, plat, at_base, dispatch_once and Route's tier_error, board_line,
    release_line, keep_record and release."""
    board_call = ""  # the carried call, as the four task prompts get it ({board_call}); empty when there is none
    carried = ""  # which carry board_call holds: "board" or "release" (CARRIES); second_halt reads it

    def convene(self, ans):
        """(rung, note, the Board's brief lines) for a seat's valid board call with a question. A call holds at the Board (task 3
        carries it); a split, a maintainer vote, too few answers or a hand-off option go to the maintainer; every failure stays at
        the Board with the fixed note naming it, and a lens trip goes to the maintainer. Nothing escapes: escalate posts held."""
        t0, cost0, rep0, d = time.monotonic(), self.cost, self.reported, self.work / "board"
        self.board_record = None
        try:
            self.inv["work"] = sorted({*self.inv["work"], "board"})  # before the first lens: verify compares the work dir's names
            err = self.tier_error()
            if err:
                return self.board_failed("tier", err)
            d.mkdir()
            q = d / "question.md"
            q.write_text(ans["question"] + "\n", encoding="utf-8")
            try:
                (d / "board.md").write_text(self.at_base(".specs/kit/roles/board.md"), encoding="utf-8")
            except Halt as e:
                return self.board_failed("card", e.reason)
            r = _child(["brief", "--question", str(q), "--out", str(d / "briefs"), "--card", str(d / "board.md"), "--who", WHO,
                        "--answer-path", str(self.outbox / "lens-{lens}" / "report.md")], d)
            if r.returncode:  # convene.py's own refusal lines name the card or the question's shape; anything else is the child's
                why = "card" if "no Lenses table" in r.stderr else "question" if r.returncode == 2 and QUESTION_REFUSED.search(r.stderr) else "child"
                return self.board_failed(why, f"convene.py brief exited {r.returncode}: {_last(r.stderr)}")
            (d / "answers").mkdir()
            for lens in LENSES:  # one after another; dispatch_once reads each report as a regular, capped file
                text = self.dispatch_once("board", "lens", f"lens-{lens}", None, brief=(d / "briefs" / f"lens-{lens}.md").read_text(encoding="utf-8"))
                (d / "answers" / f"lens-{lens}.answer.md").write_text(text, encoding="utf-8")
            r = _child(["call", "--question", str(q), "--answers", str(d / "answers"), "--json"], d)
            if r.returncode:
                return self.board_failed("child", f"convene.py call exited {r.returncode}: {_last(r.stderr)}")
            got = json.loads(r.stdout)
            call, handoff, text = str(got["call"]), bool(got["handoff"]), str(got["text"])
        except Halt as e:  # a STOP (code 3) ends the meeting too: the held post's own check then exits 3
            trip = e.kind == "tripwire"
            return self.board_failed("trip" if trip else "lens", e.reason, escalation.MAINTAINER if trip else escalation.BOARD,
                                     NOTE_TRIP if trip else NOTES["lens"])
        except subprocess.TimeoutExpired:
            return self.board_failed("timeout", f"convene.py ran past {TIMEOUT} s")
        except Exception as e:  # noqa: BLE001 - a bad JSON line or a full disk must not lose the escalation: it is posted held
            return self.board_failed("child", f"{type(e).__name__}: {e}")
        usd, secs, k = round(self.cost - cost0, 4), round(time.monotonic() - t0), self.reported - rep0
        try:
            self.journal.write("board_convened", votes=got["votes"], invalid=len(got["invalid"]), call=call, usd=usd if k else None, reported=k,
                               seconds=secs)
        except OSError:
            pass  # the escalated line and escalation.md are on disk; the held post below still goes out
        from review import MASK  # here: review imports dispatch, which imports route
        up = call == "maintainer" or handoff
        sec = escalation.section("## Board\n" + text, "Board")  # quoted masked and capped, as a seat's record
        whole = bool(sec) and not any(MASK in l or escalation.SECTION_CUT in l or l.endswith(escalation.LINE_CUT) for l in sec)
        at, note = (escalation.MAINTAINER, NOTE_HANDOFF if handoff else NOTE_UP) if up else (escalation.BOARD, NOTE_CALL if whole else NOTE_MASKED)
        self.board_record = sec if whole and not up else None  # [REQ-V480-04]: a masked or cut record is no call, as parse_call says
        body = [escalation._fence("\n".join(sec))] if sec else ["Withheld: kit/scripts/scan_text.py flags it or did not load. Read it in the kept work dir."]
        cost = (f"- cost: {usd:.4f} USD" if k else "- cost: unknown") + f", {secs} s"  # unknown as escalate says it: free and unknown differ
        cost += "" if k == len(LENSES) else f" ({k} of {len(LENSES)} lenses reported cost)"
        return at, note, ["", TITLE.format("escalation" if call == "maintainer" else "decision"), "", INTRO, ""] + body + ["", cost]

    def board_failed(self, kind, reason, at=escalation.BOARD, note=None):
        """convene's (rung, note, no lines) for a meeting that did not finish, journaled as board_failed when the journal takes it."""
        try:
            self.journal.write("board_failed", kind=kind, reason=reason[:200])
        except OSError:
            pass
        return at, note or NOTES[kind], []

    def board_release(self, h, cost, src, category, **routed):
        """[REQ-V480-04] The Board's call released as a seat's is: the quoted record as board-call.md in the kept work dir, then
        route.Route.release under the marker `board`, with the reset row `board` naming this run and the file's sha256. False, so the
        caller posts it held, when the file cannot be written or the comment fails."""
        digest = self.keep_record(CALL_FILE, self.board_record)
        if digest is None:
            return False
        reset = {"row": "board", "run": self.journal.path.stem, "sha256": digest}
        return self.release(h, cost, src, category, marker="board", said=NOTE_RELEASED, by=escalation.BOARD, reset=reset, **routed)

    def carry(self):
        """[REQ-V480-04] After the claim, before any dispatch: a live Board release's board-call.md, its digest checked, kept as the
        prompts' {board_call}. A missing file, a bad run id or a mismatch halts (tripwire): the factory never hands a builder a call
        it cannot prove is the Board's. [REQ-V520-01] Else a live build manager's release, from release-call.md, under its own label."""
        line, kind = self.board_line(), "board"
        if not line:
            line, kind = self.release_line(), "release"
        if not line:
            return
        name, label, what = CARRIES[kind]
        run, want = str(line.get("run") or ""), line.get("sha256")
        try:
            data = (self.work.parent / run / name).read_bytes() if re.fullmatch(r"[\w-]+", run) else None
        except OSError:
            data = None
        if data is None or hashlib.sha256(data).hexdigest() != want:
            raise Halt(1, f"{name} of run {run[:80]} is missing or does not match its digest in the reset row: {what} is "
                       "not proven, so no agent gets it", kind="tripwire")
        self.board_call = label.format(run) + "\n" + escalation._fence(data.decode("utf-8", "replace").rstrip("\n"))
        self.carried = kind
        self.journal.write(f"{kind}_carried", run=run)

    def second_halt(self, h):
        """[REQ-V480-04] The routed rung and note of a halt in a run that carried the Board's call: the maintainer, with no seat and no
        Board; {} when the run carried none (offline runs carry none), carried the build manager's release (route keeps that bound:
        the Board, [REQ-V520-01]) or the halt is already the maintainer's, with its own note."""
        if not (self.plat and self.carried == "board") or escalation.rung(h.kind) == escalation.MAINTAINER:
            return {}
        try:
            self.journal.write("board_skipped", reason="the Board called this task once")
        except OSError:
            pass
        return {"at": escalation.MAINTAINER, "note": NOTE_AGAIN}
