"""Station: route, a manager-rung halt answered by its seat (v180): when a seat is consulted, its one dispatch, the strict parse
of its answer, the release by rung. Only the parsed tokens decide; the record is quoted masked (escalation.section). Mixed into
TaskRun; escalate calls it.
Bounds on the seat: a run consults at most one (escalate runs once per run, and dispatch_once keeps a seat outside max_dispatches
for that reason), and a task gets at most one release until a maintainer reset (Route.released_once): a rerun after a release
dispatches no seat, so release-then-rerun cannot loop. A seat's board call with a question convenes the Board (meeting.py, v480):
per run one seat and five lenses, all outside max_dispatches, one after another, so at worst six times timeout_s; per task one
meeting until a maintainer reset (Route.board_line), and a run after the Board's call that halts again goes to the maintainer
(meeting.Meeting.second_halt)."""
import sys
sys.dont_write_bytecode = True
import hashlib
import json
import re

import escalation
from halt import Halt
from platform_gh import Stop
from resume import history

SEATS = {escalation.BUILD: "build-manager", escalation.INSPECTION: "inspection-manager", escalation.OPERATIONS: "operations-manager"}
CALLS, DOORS, REASONS = ("release", "board", "maintainer"), ("two-way", "one-way"), ("goal change", "reserved item")
RECORD = ("Decision", "Question", "Options weighed", "The call", "Why", "Door")  # the escalate playbook's template; Decided by is ours
TO_MAINTAINER = ("Reason", "Context", "What was considered", "Recommendation")
# fixed notes: the brief never carries the seat's words outside the masked record
NOTE_INVALID = "- manager: the seat's answer is not valid, so it stays at this rung for a human"
NOTE_FAILED = "- manager: the seat gave no answer, so it stays at this rung for a human"
NOTE_TRIP = "- manager: the seat changed something outside its outbox, so it goes to the maintainer"
NOTE_ONCE = "- manager: a seat released this task once since its last maintainer reset, so it goes to the Board"
NOTE_STAGE_ONCE = "- manager: a seat released this story stage once, so it goes to the Board"  # StorySeat's: no reset lifts it
NOTE_RELEASED = "- manager: the seat released this task: nothing holds it, the next run starts fresh"
NOTE_CARRIED = "- manager: the build manager released this task: nothing holds it, the next run gets its record"  # v520
RELEASE_FILE = "release-call.md"  # the build manager's record, in the run's kept work dir; its sha256 is on the reset row release
HEAD = re.compile(r"#{1,6}[ \t]")
BOARD_CALL = "board-call"  # route's call for a Board call the factory releases (meeting.Meeting.board_release), never a seat's word
NO_SEAT = (escalation.ENVIRONMENT, escalation.IMPOSSIBLE, escalation.FACTORY)  # a decision halt's causes no seat can act on (v480)


def _sections(lines, heading):
    """The cleaned body lines of every section whose heading escalation.section would match."""
    found = []
    for i, l in enumerate(lines):
        if re.match(rf"#{{1,6}}[ \t]*{heading}\b", l, re.I):
            body = []
            for b in lines[i + 1:]:
                if HEAD.match(b):
                    break
                body.append(escalation.clean(b).strip())
            found.append(body)
    return found


def _fields(body, names):
    """{name: value} when every name has exactly one whole `Name: value` line with a value, else None."""
    out = {}
    for name in names:
        hits = [l[len(name) + 2:].strip() for l in body if l.startswith(name + ": ")]
        if len(hits) != 1 or not hits[0]:
            return None
        out[name] = hits[0]
    return out


def parse_call(text):
    """[REQ-V180-03]: {call, door, reason, proposals, record} of a valid manager answer, else None. Strict and fail closed: one
    `## Call` holding one word, one `## Decision record` with every field once and no `Decided by`; a release needs a two-way door
    and a record neither withheld, masked nor cut; a maintainer call one `## Escalation to the maintainer` with a listed reason, every
    field and 1 to 3 numbered proposals. record is the quoted section (escalation.section), the only agent text that is shown."""
    try:
        lines = text.splitlines()
        calls, recs = _sections(lines, "Call"), _sections(lines, "Decision record")
        if len(calls) != 1 or len(recs) != 1:
            return None
        word = [l for l in calls[0] if l]
        rec = _fields(recs[0], RECORD)
        if word not in ([c] for c in CALLS) or rec is None or rec["Door"] not in DOORS or any(re.match(r"\W*decided by\b", l, re.I) for l in recs[0]):
            return None
        from review import MASK  # here: review imports dispatch, which imports this module
        call, quoted = word[0], escalation.section(text, "Decision record")
        if call == "release" and (rec["Door"] != "two-way" or quoted is None or MASK in quoted):  # guard: ORCH_SELFTEST_ONLY=o22
            return None  # a decision with no readable record did not happen (escalate playbook)
        if call == "release" and any(escalation.SECTION_CUT in l or l.endswith(escalation.LINE_CUT) for l in quoted):  # guard: ORCH_SELFTEST_ONLY=o22
            return None  # nor did one cut short: the fields past the cut are not shown, and could hide a flagged line
        reason, proposals = None, 0
        if call == "maintainer":
            ups = _sections(lines, "Escalation to the maintainer")
            esc = _fields(ups[0], TO_MAINTAINER) if len(ups) == 1 else None
            proposals = len([l for l in ups[0] if re.match(r"\d+[.)]\s+\S", l)]) if esc else 0
            if esc is None or esc["Reason"] not in REASONS or not 1 <= proposals <= 3:
                return None
            reason = esc["Reason"]
        up = escalation.section(text, "Escalation to the maintainer") if call == "maintainer" else None  # quoted like the record
        qs = _sections(lines, "Question for the Board")  # [REQ-V480-03]: the Board's question file; no part of validity
        question = "\n".join(qs[0]).strip() or None if len(qs) == 1 else None
        return {"call": call, "door": rec["Door"], "reason": reason, "proposals": proposals, "record": quoted, "up": up, "question": question}
    except Exception:  # noqa: BLE001 - an answer the parser cannot read is an invalid answer: the item stays held
        return None


class Route:
    """Hands escalate the brief's routing: the rung after the seat's answer, a fixed note, the quoted record."""
    once = NOTE_ONCE  # the note of a halt a seat released before: a story stage words it its own way
    convene = None  # meeting.Meeting's, mixed in before Route by a task run; a story seat has none, so it ignores the question
    board_record = None  # meeting.Meeting.convene sets it to the Board's quoted record when the call is one to release
    seat_record = None  # [REQ-V520-01] route sets it to the build manager's quoted record and Decided by line on a release

    def own(self, h):
        """[REQ-V480-06]: the rung h starts at. In a task run a decision halt a seat can act on (its cause is not in NO_SEAT) starts at
        the build manager, which releases it, convenes the Board or sends it up; every other halt where the kinds table says."""
        return escalation.BUILD if h.kind == "decision" and h.cause not in NO_SEAT else escalation.rung(h.kind)

    def routable(self, h):
        """[REQ-V180-02]: a manager rung, the platform (whose adapter refuses every runtime but container, so a seat never runs on
        the host and cannot forge a journal line there: A6), the claim, the worktrees set up, and nothing pushed in this run. A factory
        defect reaches no seat ([REQ-V280-04]): no seat can fix the factory, so escalate files it instead."""
        return bool(self.own(h) in SEATS and h.cause != escalation.FACTORY and self.plat and self.cfg.get("runtime") == "container"
                    and self.claimed and self.inv and not self.pushed())

    def pushed(self):
        """True when this run's journal has a push, or cannot be read (fail closed: no seat)."""
        try:
            return any(json.loads(l).get("event") == "pushed" for l in open(self.journal.path))
        except (OSError, ValueError):
            return True

    def consult(self, h, brief):
        """The seat of h's rung, once, on the brief without Paths: (answer or None, rung after, fixed note or None). Every failure
        stays at h's rung; a containment trip goes to the maintainer ([REQ-V180-05]). Nothing escapes: escalate posts held either way."""
        own = self.own(h)
        seat = SEATS[own]
        try:  # the journal writes too: an unwritable journal must not skip the held post (a failed manager_call write fails closed)
            self.inv["work"] = sorted({*self.inv["work"], "escalation.md"})  # guard: ORCH_SELFTEST_ONLY=o22
            err = self.tier_error()
            if err:
                return self.seat_failed(seat, own, NOTE_FAILED, "tier", err)
            ans = parse_call(self.dispatch_once(seat, "manager", seat, None, brief=brief))
            at = {"board": escalation.BOARD, "maintainer": escalation.MAINTAINER}.get(ans["call"], own) if ans else own
            self.journal.write("manager_call", seat=seat, call=ans and ans["call"], valid=bool(ans), rung=at)
            return ans, at, None if ans else NOTE_INVALID
        except Halt as e:  # a STOP (code 3) ends the consult too: the held post's own check then exits 3
            trip = e.kind == "tripwire"
            return self.seat_failed(seat, escalation.MAINTAINER if trip else own, NOTE_TRIP if trip else NOTE_FAILED, e.kind or f"code {e.code}", e.reason)
        except Exception as e:  # noqa: BLE001 - a Stop or a bug here must not lose the escalation: it is posted held
            return self.seat_failed(seat, own, NOTE_FAILED, type(e).__name__, str(e))

    def tier_error(self):
        """None when runners.planner is a deep model, where a seat and the Board's lenses run (A14, Q1 a); else why not."""
        from dispatch import FAMILY_TIER
        model = self.cfg["runners"]["planner"]["model"]
        return None if FAMILY_TIER.get(model.split("-")[1]) == "deep" else f"runners.planner is not deep: {model}"

    def seat_failed(self, seat, at, note, kind, reason):
        """consult's (None, rung, note) for a seat that gave no usable answer, journaled as manager_failed when the journal takes it."""
        try:
            self.journal.write("manager_failed", seat=seat, kind=kind, reason=reason[:200])
        except OSError:
            pass  # the escalated line and escalation.md are already on disk; the held post below still goes out
        return None, at, note

    def released_once(self):
        """[REQ-V180-07]: the last reset of this task in earlier journals is a seat's release, and this run's resume wrote no reset (a
        maintainer's, rows 8 and 14, is newer and lifts the bound). shortcut: the release bound reads local journals only, also read
        the plan issue's release comments when runs span machines"""
        return (history(self.journal, self.feature, self.n, self.plat.repo)[3] or {}).get("row") == "release" and self.reset_row is None

    def board_line(self):
        """[REQ-V480-03]: the reset line of a live Board release (its row `board`, run and sha256), else None: the task's last reset in
        earlier journals is the Board's and this run wrote no reset of its own; a maintainer's reset ends it. One meeting per task."""
        line = history(self.journal, self.feature, self.n, self.plat.repo)[3]
        return line if line and line.get("row") == "board" and self.reset_row is None else None

    def release_line(self):
        """[REQ-V520-01]: the reset line of a live build manager's release (its row `release` with a run and a sha256), else None: a
        release row written before v520, or by another seat or for a withheld record, holds no sha256 and carries nothing."""
        line = history(self.journal, self.feature, self.n, self.plat.repo)[3]
        return line if line and line.get("row") == "release" and line.get("sha256") and self.reset_row is None else None

    def route(self, h, brief):
        """(the seat's valid call or None, the brief's keyword arguments) for a routed halt. A task a seat released once goes to the
        Board with no dispatch ([REQ-V180-07]); a maintainer call also quotes its proposals ([REQ-V180-08]). A Board call to release
        returns BOARD_CALL with the Board's record alone ([REQ-V480-04]); any other meeting holds with the seat's record too."""
        own = self.own(h)
        if self.released_once():  # guard: ORCH_SELFTEST_ONLY=o23
            self.journal.write("manager_skipped", seat=SEATS[own], reason="released once")
            return None, {"at": escalation.BOARD, "note": self.once}
        ans, at, note = self.consult(h, brief)
        if not ans:
            return None, {"at": at, "note": note, "decision": []}
        decided = f"Decided by: {SEATS[own]} (rung {own}), run {self.journal.path.stem}"
        dec = escalation.decision(ans["record"], decided)
        self.seat_record = ans["record"] + ["", decided] if ans["call"] == "release" and own == escalation.BUILD and ans["record"] else None
        if ans["call"] == "board" and ans["question"] and self.convene:
            if not self.board_line():
                at, note, board = self.convene(ans)
                if self.board_record:
                    return BOARD_CALL, {"at": at, "note": note, "decision": board}
                return None, {"at": at, "note": note, "decision": dec + board}
            self.journal.write("board_skipped", reason="a live Board release")
        if ans["call"] == "maintainer":
            dec += escalation.decision(ans["up"], title=escalation.UP)
        return ans["call"], {"at": at, "note": note, "decision": dec}

    def release(self, h, cost, src, category, marker="escalation", said=NOTE_RELEASED, by=None, reset=None, **routed):
        """[REQ-V180-06]: a valid release: the escalation without Paths and the seat's record as one bot comment on the plan issue (no
        label, no issue), the plan row, then `released` and a `reset` row `release`, so the next run starts fresh; the build manager's
        record goes first to release-call.md, its sha256 on the row, and the next run carries it ([REQ-V520-01]). True once released;
        False when the record file or the comment fails (journaled release_failed): the caller posts it held. A Stop passes through, as in the held post.
        marker, said (the note, which replaces routed's), by and reset: the Board's, from meeting.Meeting.board_release ([REQ-V480-04]);
        the key is the same."""
        by, key = by or self.own(h), f"task={self.feature}/{self.n} run={self.journal.path.stem}"
        if marker == "escalation" and self.seat_record:  # route sets it for the build manager only (design.md Q2 b)
            digest = self.keep_record(RELEASE_FILE, self.seat_record)
            if digest is None:
                return False
            said, reset = NOTE_CARRIED, {"row": "release", "run": self.journal.path.stem, "sha256": digest}
        try:
            text = self.post_body(h, cost, src, **{**routed, "note": said})
            self.plat.post_comment(self.plat.issue, marker, key, text)  # guard: ORCH_SELFTEST_ONLY=o23
        except Stop:
            raise
        except Exception as e:  # noqa: BLE001 - fail closed: a release that is not on the platform did not happen, the caller holds it
            self.journal.write("release_failed", error=f"{type(e).__name__}: {str(e)[:200]}")
            return False
        try:  # the comment is the record: a failed row is a journal line (soft_row), and a hung gh must not skip the reset
            self.soft_row(f"released by {by} ({category})")
        except Stop:
            raise
        except Exception as e:  # noqa: BLE001 - the release is posted: a failed row must not skip the released and reset lines
            self.journal.write("plan_row_failed", error=f"{type(e).__name__}: {str(e)[:200]}")
        try:
            self.journal.write("released", seat=SEATS.get(by, by), rung=by, call="release")
            self.journal.write("reset", feature=self.feature, n=self.n, repo=self.plat.repo, **(reset or {"row": "release"}))  # guard: ORCH_SELFTEST_ONLY=o23
        except OSError:
            return False  # fail closed: with no reset line the caller posts it held as well, and the hold wins
        return True

    def keep_record(self, name, lines):
        """The record lines as name in the run's kept work dir, and the file's sha256 for the reset row; None, journaled release_failed,
        when it cannot be written (the release then fails closed). The Board's call and the build manager's release ([REQ-V520-01])."""
        data = ("\n".join(lines) + "\n").encode("utf-8")
        try:
            (self.work / name).write_bytes(data)
        except OSError as e:
            try:
                self.journal.write("release_failed", error=f"{name}: {e.strerror or type(e).__name__}")
            except OSError:
                pass
            return None
        return hashlib.sha256(data).hexdigest()
