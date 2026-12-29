"""The spec PR's three answers (v350): merge approves, a "Request changes" review sends the spec back for one revision (at most
two per story), closing it stops the story. Organizer inherits this; `approval` is v210's, moved here with the send-back branch."""
import sys
sys.dont_write_bytecode = True
from datetime import datetime, timezone

import escalation
from halt import Halt
from operations import screened
from platform_gh import Stop
from record import pr_text
from resume import ESCALATED, latest
from task_loop import RELEASE, Held

MAX_REVISIONS = 2
PR_FIELDS = "number,state,mergedBy,mergedAt,closedAt,headRefOid"


class SpecReview:
    def approval(self, s, f):
        """[REQ-V210-06] None when the spec PR is approved: merged by a maintainer, or merged by anyone else and a maintainer removed
        specter:escalated after that merge (read from the issue's events, never the marker; choose() skips a story still held).
        Else (stage, step): open waits, or is sent back ([REQ-V350-01]); closed unmerged stops the story."""
        pr = self.pr(f"orch/{f}/spec", s.m["spec_pr"], PR_FIELDS)
        if pr is None:
            raise Held(s.n, f"spec PR #{s.m['spec_pr']} the marker names is gone", "tripwire", f"ask for a diagnosis, {RELEASE}")
        if pr["state"] == "OPEN":
            return self.sent_back(s, pr) or ("spec-review", "waiting: spec approval")
        if pr["state"] != "MERGED":  # guard: ORCH_SELFTEST_ONLY=o31
            s.m["stopped"] = pr.get("closedAt") or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")  # pick times are compared to it
            return "stopped", "pick the issue again to restart at the spec step"
        lab, unl, merged = latest(s.ev, "labeled", ESCALATED), latest(s.ev, "unlabeled", ESCALATED), pr.get("mergedAt") or ""
        at, actor = (lambda e: (e or {}).get("created_at") or ""), (lambda e: (e or {}).get("actor") or {})
        bots = self.plat.is_our_bot(actor(lab))  # the hold's own label
        if self.human({"actor": pr.get("mergedBy")}):  # guard: ORCH_SELFTEST_ONLY=o31
            return None
        if merged and bots and self.human(unl) and merged < at(lab) < at(unl):  # guard: ORCH_SELFTEST_ONLY=o31
            return None
        who = (pr.get("mergedBy") or {}).get("login") or "an unknown actor"
        raise Held(s.n, f"spec PR #{s.m['spec_pr']} was merged by {who}, not by a maintainer", "tripwire",
                   "read the merged spec; a maintainer's removal of specter:escalated from this issue approves it and starts the tasks")

    def sent_back(self, s, pr):
        """(spec-revise, step) when the newest APPROVED or CHANGES_REQUESTED review by a listed maintainer asks for changes on the PR's
        head commit (COMMENTED, DISMISSED and other people's reviews never decide; a review on an older commit has been answered), else None.
        The third send-back holds before any dispatch ([REQ-V350-04]). The review is kept on the story for revise_step."""
        reviews = self.plat._list(f"pulls/{pr['number']}/reviews?per_page=100")  # REST: numeric ids, and the user's type
        votes = [r for r in reviews if r.get("state") in ("APPROVED", "CHANGES_REQUESTED") and self.human({"actor": r.get("user")})]
        last = max(votes, key=lambda r: r.get("submitted_at") or "", default=None)
        if not last or last["state"] != "CHANGES_REQUESTED":  # guard: ORCH_SELFTEST_ONLY=o31
            return None
        if last.get("commit_id") != pr.get("headRefOid"):  # guard: ORCH_SELFTEST_ONLY=o31l
            return None
        s.review = last
        if int(s.m.get("revisions", 0)) >= MAX_REVISIONS:  # guard: ORCH_SELFTEST_ONLY=o31l
            raise Held(s.n, f"spec PR #{s.m['spec_pr']} was sent back a third time: {last.get('html_url')}", "spec-sent-back",
                       escalation.action("spec-sent-back")[1])
        return "spec-revise", "the spec station revises the spec"

    def revise_step(self, s):
        """[REQ-V350-02] [REQ-V350-03] One revision of the spec on its PR: the station's revise run pushes one commit, the marker counts
        it, then one comment and the new section 1 go to the PR. A station Halt holds the story at its kind's rung."""
        from spec_station import AllGuarded, SpecRun
        f, r, num = s.m["feature"], s.review, s.m["spec_pr"]
        n, rid = int(s.m.get("revisions", 0)) + 1, r["id"]
        comments = self.plat._list(f"pulls/{num}/reviews/{rid}/comments?per_page=100")
        lines = [f"{c['path']}:{c.get('line') or c.get('original_line') or 'file'}: {c['body']}" for c in comments]  # outdated: no line; file-level: none
        try:
            run = SpecRun(self.cfg, self.plat, self.journal, s.n)
            files, report = run.revise(f, escalation._fence(pr_text("\n".join([r.get("body") or "", *lines]))[0]))
            s.m["revisions"] = str(n)
            self.save(s)
            run.announce(num, f, n, r["html_url"], files, report)
        except AllGuarded as g:  # every task is by hand: nothing was pushed
            raise Held(s.n, "the revised spec's tasks all edit guarded paths: " + "; ".join(screened(line) for line in g.lines), "spec-sent-back",
                       escalation.action("spec-sent-back")[1])
        except Halt as h:
            if h.code == 3:
                self.budget(s, f)  # stopped at a limit: say so on the issue
                raise Stop(h.reason)
            raise Held(s.n, f"spec station: {h.reason}", h.kind, f"read the planner's dispatch files in the run's evidence, {RELEASE}", cause=h.cause)
        return "spec-review", "waiting: spec approval"
