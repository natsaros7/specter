"""Station: escalate, a Halt(1) into the journal, escalation.md and (once claimed) the platform post. The brief's
text is escalation.py's. Mixed into TaskRun."""
import sys
sys.dont_write_bytecode = True
import re

import escalation
from halt import Halt
from platform_gh import Stop
from record import FOLLOW_UP, _keep, _stopped
from resume import ESCALATED
from route import BOARD_CALL
from core import STATE


def escalate(run, h, journal, sandbox, feature, n, plat):
    """A Halt(1): the escalated journal line, escalation.md, the seat's answer when routed, the platform post once claimed (held, or a
    seat's release), the kept evidence, the board; exit 1."""
    run.work.mkdir(parents=True, exist_ok=True)
    src = escalation.evidence_file(h.kind, run.outputs, run.reports)
    text = escalation.evidence_text(src)
    category, do = escalation.action(h.kind, text, h.reason)
    journal.write("escalated", reason=h.reason, round=run.round, category=category, action=do, kind=h.kind,
                  rung=escalation.rung(h.kind), cause=escalation.cause(h.kind, h.cause, text))  # first: the board reads these, not escalation.md
    tail = ["## Paths", "", f"- run: {journal.path.stem}", f"worktree: {run.task_wt}", f"base worktree: {run.base_wt}", f"reports: {run.reports}"]
    if (run.runs / "pr.md").exists():
        tail.append(f"pr text: {run.runs / 'pr.md'}")
    tail += ["", "## Gate outputs", ""] + ([f"- {p}" for p in run.outputs] or ["none run"])
    def cost():
        return (f"${run.cost:.4f}" + (f" ({run.reported} of {run.dispatches} dispatches reported cost)" if run.reported < run.dispatches else "")) \
            if run.reported else "unknown"

    def brief(tail, **routed):
        return escalation.safe_brief(feature, n, h.reason, h.kind, run.round, run.dispatches, cost(), sandbox, src, tail, report=run.last_report,
                                     plan=plat and plat.issue, cause=h.cause, **routed)
    (run.work / "escalation.md").write_text(brief(tail))
    call, routed, released = None, run.second_halt(h), False  # [REQ-V480-04] after the Board's call: the maintainer, no seat  # guard: ORCH_SELFTEST_ONLY=o23
    if not routed and run.routable(h):  # after escalation.md and the escalated line: the original escalation is on disk before the seat runs
        call, routed = run.route(h, brief([]))  # the seat never sees the Paths section
    if routed:
        (run.work / "escalation.md").write_text(brief(tail, **routed))
    if plat and run.claimed:  # before the claim nothing was written, so nothing is posted (task 9 owns those starts)
        try:
            released = call == "release" and run.release(h, cost(), src, category, **routed)  # guard: ORCH_SELFTEST_ONLY=o23
            released = released or call == BOARD_CALL and run.board_release(h, cost(), src, category, **routed)
            if not released:  # a failed release is posted held, as today
                run.post_escalation(h, cost(), src, category, **routed)
        except Stop as s:
            return _stopped(run, journal, sandbox, str(s), clean=False)  # the escalated line and escalation.md stand
    _keep(run)  # after the record and the brief: a full disk must never cost those (the work dir is kept here anyway)
    try:
        import board  # the journal's own render ran before escalation.md existed
        board.write(journal.root)
    except Exception:  # noqa: BLE001 - the board must never change the exit
        pass
    by = released and released_by(run, h, call)
    print((f"released by {by}" if released else f"escalated: {h.reason}")
          + f"\nevidence kept in {run.work} (escalation.md)")
    return 1


class Escalate:
    """Posts the escalation on the draft PR or as a bot issue; reposts a kept one on resume."""

    def post_escalation(self, h, cost, src, category, **routed):
        """The escalation on the draft PR (label and comment), or as a bot issue when there is no PR; one per run. A failure here
        leaves the exit at 1 and escalation.md in place; a rerun finds the marker and posts what is missing. routed: the seat's
        rung, note and record (route.Route.route)."""
        try:
            url = self.publish(self.journal.path.stem, self.post_body(h, cost, src, **routed), category, h.cause)
        except Stop:  # STOP or specter:stop outranks the post: the caller exits 3
            raise
        except Exception as e:  # noqa: BLE001 - Stop is re-raised above; any other failure of the post is journaled, the escalation stands
            self.journal.write("escalation_post_failed", error=f"{type(e).__name__}: {str(e)[:200]}")
            # GitHub must not keep saying "claimed": a second, soft write; it may fail too, escalation.md and the journal stand. A Stop passes through.
            try:
                self.soft_row(f"escalated (post failed: {escalation.ends(str(e), 80)}), rerun posts it")
            except Stop:
                raise
            except Exception as e2:  # noqa: BLE001 - a hung gh (TimeoutExpired) must not skip the kept work dir, the board and the escalated line
                self.journal.write("plan_row_failed", error=f"{type(e2).__name__}: {str(e2)[:200]}")
        else:  # the organizer's holds comment reads this: a GitHub list read seconds later missed the issue in a live run (#701)
            self.journal.write("escalation_posted", feature=self.feature, n=self.n, url=url, rung=routed.get("at") or escalation.rung(h.kind))

    def post_body(self, h, cost, src, **routed):
        """The escalation as the platform gets it (no Paths), screened: the held post's body and the release comment's."""
        return self.body(escalation.post_text(self.feature, self.n, h.reason, h.kind, self.round, self.dispatches, cost, self.sandbox, src,
                                              self.outputs, report=self.last_report, plan=self.plat.issue, cause=h.cause, **routed))

    def publish(self, run_id, body, category, cause=None):
        """The escalation of run run_id: the label and a marked comment on the PR, or a labelled bot issue when there is none; the plan row.
        [REQ-V280-04] A factory defect is titled as one, and beside a PR also filed under its own `defect` marker, labelled follow-up:
        resume, the holds comment and the repost read only the `escalation` marker, so the filing never holds the task. Returns the
        issue it made, else None (a PR's comment, or an issue an earlier post made)."""
        key, plat, url = f"task={self.feature}/{self.n} run={run_id}", self.plat, None
        title = f"{'factory defect' if cause == escalation.FACTORY else 'escalated'}: {self.feature} task {self.n}"
        if self.pr_number:
            plat.add_label(self.pr_number, ESCALATED)
            if not plat.find_comment(self.pr_number, "escalation", key):
                plat.post_comment(self.pr_number, "escalation", key, body)
        elif not plat.find_issue(ESCALATED, "escalation", key):
            url = plat.create_issue(title, body, ESCALATED, "escalation", key)
        self.plan_row(f"escalated ({category})")
        if self.pr_number and cause == escalation.FACTORY and not plat.find_issue(None, "defect", key):  # last: the hold is complete first
            plat.create_issue(title, body, FOLLOW_UP, "defect", key)
        return url

    def repost(self, d):
        """Resume rows 2, 6, 13: post the escalation the platform never got, from the kept escalation.md without its Paths section."""
        md = STATE / "work" / d["run"] / "escalation.md"
        try:
            text = md.read_text(errors="replace")
        except OSError:
            raise Halt(1, f"the kept {md.name} of run {d['run']} is gone: post the escalation by hand", kind="infra")
        self.pr_number = d["pr"]
        self.publish(d["run"], self.body(re.split(r"^## Paths$", text, maxsplit=1, flags=re.M)[0]), d.get("category") or "unexpected state",
                     d.get("cause"))
        print(f"escalated: {d['msg']}; posted from {md.name}")
        return 1


def released_by(run, h, call):
    """Who released h and what the next run gets: the Board's call, the build manager's record ([REQ-V520-01]: route set it, and
    release wrote it), or, for the other seats, a fresh start."""
    if call == BOARD_CALL:
        return "the Board: the next run gets its call"
    return f"{run.own(h)}: " + ("the next run gets its record" if run.seat_record else "the next run starts fresh")
