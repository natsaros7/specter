"""Resume (v090 task 9): which row of design.md "Slice 2" (the partial-failure table) holds when a task run starts, before any dispatch.
Resume.decide only reads (the journals of earlier runs, the branch, the PRs, the items and their events); resume() acts on its answer.
The first matching row wins. A human-only signal (a close, a branch delete, a label removal) counts only when its newest event's actor
is in platform.maintainers and is not the bot; no actor fails closed. Anything no row explains escalates `unexpected` and writes nothing."""
import json
import re
import subprocess

import core
import escalation
from halt import Halt
from platform_gh import PlatformError
from core import STATE

ESCALATED = "specter:escalated"
END = ("escalated", "stopped", "pushed", "pr_opened", "pr_adopted")  # how a run's journal can end, most telling first
AUTO = ("12a",)  # resets no human made (#785): they move the cut, and the last other reset's row stays the one history reports


def proc_start(pid):
    """`ps -o lstart=` of a process, "" when ps found none, None when ps could not answer (an error, a timeout, a signal, no PID):
    with the recorded start time it tells a reused PID from the run, and None proves nothing (resume row 12, not 12a).
    A dead PID makes ps exit 1 printing nothing (macOS and procps alike); any other silent result is not proof the process is gone."""
    try:
        # LC_ALL=C: lstart is compared as text across processes, and LANG would localize it (`Τρί 22 Δεκ` against `Tue Dec 22`).
        # TZ=UTC0 (POSIX, no tzdata): one zone for every process that records or reads it, whatever their own TZ (#825)
        r = subprocess.run(["ps", "-o", "lstart=", "-p", str(int(pid))], capture_output=True, text=True, timeout=10,
                           env={**core.child_env(), "LC_ALL": "C", "TZ": "UTC0"})
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
        return "" if r.returncode == 1 and not r.stdout.strip() and not r.stderr.strip() else None
    except (OSError, ValueError, TypeError, subprocess.TimeoutExpired):
        return None


def history(journal, feature, n, repo):
    """(events, since, seen, line): [(run id, event)] of this task's earlier runs since the last `reset`; since: that reset's ts ("" when
    none); seen: some earlier journal names the task; line: the last reset line whose row is not in AUTO (None when none; its row is
    "release" for a seat's release, v180, "board" for the Board's, with its run and sha256, v480), so an interrupted run's reset never
    lifts the release bound.
    A journal counts when a line names this feature, task and platform repo (task_start, reset, pr_opened, pr_adopted); the current
    run's own file is not read, and a torn line is skipped."""
    out, seen = [], False
    for p in sorted((journal.root / "journal").glob("*.jsonl")):
        if p == journal.path:
            continue
        try:
            lines = p.read_text(errors="replace").splitlines()
        except OSError:
            continue
        evs = []
        for line in lines:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if isinstance(e, dict) and isinstance(e.get("event"), str):
                evs.append(e)
        if any(e.get("feature") == feature and e.get("n") == n and e.get("repo") == repo for e in evs):
            seen, out = True, out + [(p.stem, e) for e in evs]
    cut = max((i for i, (_, e) in enumerate(out) if e["event"] == "reset"), default=-1)
    line = next((e for _, e in reversed(out[:cut + 1]) if e["event"] == "reset" and e.get("row") not in AUTO), None)
    return out[cut + 1:], out[cut][1].get("ts") or "" if cut >= 0 else "", seen, line


def last_run(evs):
    """(state, run id, that run's events from its last task_start): state is escalated, stopped, pushed, open (no end line) or none."""
    runs = [r for r, e in evs if e["event"] == "task_start"]
    if not runs:
        return "none", None, []
    mine = [e for r, e in evs if r == runs[-1]]
    mine = mine[max(i for i, e in enumerate(mine) if e["event"] == "task_start"):]
    names = {e["event"] for e in mine}
    return next((s for s in END if s in names), "open"), runs[-1], mine


def latest(events, kind, label=None):
    return next((e for e in reversed(events) if e.get("event") == kind and (label is None or (e.get("label") or {}).get("name") == label)), None)


class Resume:
    def __init__(self, plat, feature, n, branch):
        self.plat, self.feature, self.n, self.branch = plat, feature, n, branch
        self.task = f"task={feature}/{n}"
        plat.check()  # row 1: the STOP file or the specter:stop label raises Stop (exit 3): never caught in here
        self.evs, self.since, self.seen, _ = history(plat.journal, feature, n, plat.repo)
        self.pushes = {e.get("head"): (r, e) for r, e in self.evs if e["event"] == "pushed"}
        self.state, self.run, self.mine = last_run(self.evs)
        self.sha = plat.remote_sha(f"refs/heads/{branch}")
        self.prs = plat.prs("number,state,isDraft,author,headRefOid,body,labels,createdAt,url", "--head", branch)

    def row(self, n, act, msg="", **kw):
        return {"row": n, "act": act, "msg": msg, **kw}

    def unexpected(self, n, msg, cause=None):
        """A row no plan explains: kind unexpected, whose cause is a factory defect unless the row names another."""
        return self.row(n, "halt", msg, kind="unexpected", cause=cause)

    def mark(self, p):
        """The head the PR's own marker names."""
        m = re.search(rf"^<!-- specter:\w+ obj=pr {re.escape(self.task)} head=(\w+) -->$", p.get("body") or "", re.M)
        return m[1] if m else None

    def ours(self, p):
        """Authored by the bot (an app login, or `[bot]`) and carrying the marker for its own head."""
        return self.plat.is_our_bot(p.get("author")) and self.mark(p) == p.get("headRefOid")

    def human(self, e):
        """The event's actor is a listed maintainer and neither the bot nor a bot account; a missing event or actor is not."""
        a = (e or {}).get("actor") or {}
        login = a.get("login")
        if login not in self.plat.maintainers:  # guard: ORCH_SELFTEST_ONLY=o17e O17_CASE=e
            return False
        # the bot's login is the bot whatever the actor's type says (a user named like it is no maintainer), hence the type forced to Bot
        if self.plat.is_our_bot({**a, "type": "Bot"}) or a.get("type") == "Bot":  # guard: ORCH_SELFTEST_ONLY=o17e O17_CASE=e
            return False
        return True

    def own_item(self, pr):
        """The escalation item of the journal's last run on the platform: a comment on the PR, else an issue."""
        key = f"{self.task} run={self.run}"
        return self.plat.find_comment(pr["number"], "escalation", key) if pr else self.plat.find_issue(None, "escalation", key)

    def post_row(self, pr):
        esc = next((e for e in reversed(self.mine) if e["event"] == "escalated"), {})
        return self.row(13, "post", "the escalation never reached the platform", run=self.run, pr=pr and pr["number"], category=esc.get("category"),
                        cause=esc.get("cause"))

    def escalation_row(self, pr):
        """Row 2, an item labelled specter:escalated holds the task. Deviation: when the journal's last run escalated and its own item is
        missing (killed between the label and the comment), the rest is posted first: one escalation per run, never none."""
        if self.state == "escalated" and not self.own_item(pr):
            return self.post_row(pr)
        return self.row(2, "halt", "waiting for a human: an item labelled specter:escalated holds this task even when closed (remove the label to clear it)",
                        kind="decision", cause=escalation.CORRECT)

    def decide(self):
        pr = next((p for p in self.prs if self.ours(p) and ESCALATED in {(x or {}).get("name") for x in p.get("labels") or []}), None)
        if pr or self.plat.find_issue(ESCALATED, "escalation", self.task, r" run=[\w-]+"):  # row 2, an open or a closed item
            return self.escalation_row(pr)
        rel = []  # the PRs since the last reset
        for p in self.prs:
            if (p.get("createdAt") or "") < self.since and self.mark(p) not in self.pushes:  # guard: ORCH_SELFTEST_ONLY=o17e O17_CASE=e
                continue
            rel.append(p)
        if len(rel) > 1:
            return self.unexpected(10, f"{len(rel)} PRs for {self.branch}")
        if rel:
            return self.pr_rows(rel[0])
        if self.sha:
            if self.sha in self.pushes:
                return self.row(3, "create_pr", "the push worked and the PR create failed", push=self.pushes[self.sha])
            return self.unexpected(10, f"{self.branch} is at a head no journal explains")
        if self.pushes:
            return self.unexpected(10, f"{self.branch} was pushed and is gone, with no PR")
        return self.quiet_rows()

    def pr_rows(self, p):
        h, st = p.get("headRefOid"), p.get("state")
        if not self.ours(p):
            return self.unexpected(10, f"a PR for {self.branch} is not the bot's, or its marker names another head")
        if st == "MERGED":
            return self.row(7, "exit", "merged: nothing to do")
        if st == "CLOSED":
            if self.sha:
                return self.row(9, "halt", "the PR was closed without a merge and its branch remains: delete the branch to allow a new run",
                                kind="decision", cause=escalation.CORRECT)
            return self.closed_gone(p)
        if st != "OPEN" or self.sha != h:
            return self.unexpected(10, f"{self.branch} or its PR is not as the bot left it (branch {self.sha or 'absent'})")
        if not self.seen:
            return self.unexpected(5, "a bot PR with no journal for it (another machine?)")
        if h not in self.pushes:
            return self.unexpected(10, "the PR's head matches no journaled push")
        if not any(e["event"] in ("pr_opened", "pr_adopted") for _, e in self.evs):
            return self.row(4, "adopt", "the PR was created and the journal write lost", pr=p, push=self.pushes[h])
        if self.state == "escalated" and not self.own_item(p):  # a draft whose escalation post failed
            return self.post_row(p)
        return self.row(6, "exit", "in review: nothing to do")

    def closed_gone(self, p):
        """Rows 8 and 8a: a PR closed unmerged and its branch deleted."""
        ev = self.plat.events(p["number"])
        ok = self.human(latest(ev, "closed")) and self.human(latest(ev, "head_ref_deleted"))
        if latest(ev, "labeled", ESCALATED):  # it carried the escalation label: someone cleared it, and that must be a maintainer too
            ok = ok and self.human(latest(ev, "unlabeled", ESCALATED))
        if ok:
            return self.row(8, "reset", "a maintainer closed the PR and deleted its branch")
        return self.unexpected("8a", "the PR was closed and its branch deleted, but not (all) by a listed maintainer", escalation.CORRECT)

    def quiet_rows(self):
        """No branch, no PR, no journaled push."""
        if self.state == "open":
            ts = next(e for e in self.mine if e["event"] == "task_start")
            now = proc_start(ts.get("pid")) if ts.get("lstart") else None
            if now is not None and now == ts["lstart"]:
                return self.row(11, "exit", f"an earlier run is still running (pid {ts['pid']})")
            rnd = max((e["round"] for e in self.mine if isinstance(e.get("round"), int)), default=0)
            # the recorded start time and a ps that answered prove the process gone; decide() already found no branch, PR or push (#785).
            # shortcut: no bound on repeated 12a restarts of one task, add one when a task is killed twice in a row
            if now is not None:
                return self.row("12a", "reset", f"an earlier run ({self.run}) was interrupted at round {rnd} before any push: starting fresh",
                                cause=escalation.ENVIRONMENT, run=self.run)
            return self.unexpected(12, f"an earlier run was interrupted at round {rnd}, and with no recorded start time or no answer from ps "
                                       f"its process cannot be proved gone: check that it is not running and nothing was pushed, then delete its journal file, "
                                       f"{self.run}.jsonl in the state directory's journal folder, and rerun", escalation.ENVIRONMENT)
        if self.state == "escalated":
            item = self.plat.find_issue(None, "escalation", f"{self.task} run={self.run}")
            if not item:
                return self.post_row(None)
            if self.human(latest(self.plat.events(item["number"]), "unlabeled", ESCALATED)):
                return self.row(14, "reset", "a maintainer cleared the escalation")
            return self.unexpected("14a", "the escalation label went, but not by a listed maintainer", escalation.CORRECT)
        if self.state in ("none", "stopped"):
            return self.row(15, "fresh", "a fresh task")
        # a safety net: no journal this code writes reaches it (only a hand-made or damaged one); a new journal state must add its row above first
        return self.unexpected("last", "no row of the resume table explains this state")


def unmerged(plat, feature, n, tasks_md):
    """[(m, open PR number)] for the ticked prerequisites of task n with an open orch/ PR and no merged one: that change may still land
    later, so the tick does not count yet (#157). A tick with no open PR counts (#407): on an integration branch a tick reaches the
    base only with its task PR's merge or through another reviewed merge (a port, whose task PR on the scratch copy is closed unmerged); with no orch/
    PR at all it is a DECISION task's or a maintainer's (O9)."""
    items = core.task_items(tasks_md)
    after = core.after(next((i for m, _, i in items if m == n), ""))
    pre = {int(i) for i in re.findall(r"\d+", after.group(1))} if after else {m for m, _, _ in items if m < n}
    bad = []
    for m in sorted(m for m, ticked, _ in items if ticked and m in pre):
        rows = plat.prs("state,number", "--head", f"orch/{feature}/task-{m}")
        live = [r["number"] for r in rows if r["state"] == "OPEN"]
        if live and not any(r["state"] == "MERGED" for r in rows):  # guard: ORCH_SELFTEST_ONLY=o17j O17_CASE=j
            bad.append((m, live[0]))
    return bad


def resume(run):
    """Before any dispatch: None to run the task from scratch, else the exit code. Raises Halt (escalate) and Stop (exit 3)."""
    try:
        d = Resume(run.plat, run.feature, run.n, run.branch).decide()
    except PlatformError as e:
        raise Halt(1, str(e), kind="infra")
    run.journal.write("reconciled", row=d["row"], act=d["act"], reason=d["msg"])
    if d["act"] == "halt":
        raise Halt(1, d["msg"], kind=d["kind"], cause=d.get("cause"))  # the row's cause: a rerun of a held task keeps its reason
    if d["act"] == "exit":
        print(f"{run.branch}: {d['msg']}")
        return 0
    if d["act"] in ("reset", "fresh"):
        if d["act"] == "reset" and d["row"] in AUTO:  # nobody acted: one line naming the dead run, and the plan row says so (#785)
            run.journal.write("reset", feature=run.feature, n=run.n, repo=run.plat.repo, row=d["row"], cause=d["cause"], run=d["run"])
            run.reset_note = f" (reset the interrupted run {d['run']}: nothing was pushed)"
        elif d["act"] == "reset":
            run.journal.write("reset", feature=run.feature, n=run.n, repo=run.plat.repo, row=d["row"])
            # history skips this run's own file, so a maintainer reset here (rows 8, 14) reaches the release bound this way
            run.reset_row = d["row"]  # guard: ORCH_SELFTEST_ONLY=o23
        return None
    try:
        return run.repost(d) if d["act"] == "post" else run.recover(d)
    except PlatformError as e:
        raise Halt(1, str(e), kind="infra")


class Reconcile:
    """Station: reconcile. resume() above decides where the run starts; claim writes the plan row before the first dispatch.
    Mixed into TaskRun."""

    def claim(self):
        try:
            self.plan_row("claimed")
        except PlatformError as e:
            raise Halt(1, str(e), kind="infra")  # no task_start yet: a failed claim is no run the reconciler holds, and posts nothing
        self.claimed = True
        self.mark_start()  # right after the claim write, so any later escalation belongs to a run the reconciler sees

    def recover(self, d):
        """Resume rows 3 and 4: the branch is pushed, so the PR is created from the kept pr.md (3) or the bot's own PR adopted (4); the plan row
        finishes (a task run files no follow-up issue); a draft (not ready) goes on to its escalation, as the first run would have. Exit 0, or the Halt."""
        run_id, push = d["push"]
        self.runs, self.head = STATE / "runs" / run_id, push["head"]
        hold = push.get("kind") == escalation.HOLD  # [REQ-V450-03] a resumed hold stays one
        self.stop = (Halt(1, push["reason"], kind="maintainer-review", cause=escalation.CORRECT) if hold else
                     Halt(1, push["reason"], kind="decision", cause=escalation.FACTORY)) if push.get("draft") and push.get("reason") else None
        self.claim()
        if d["act"] == "create_pr":
            if not (self.runs / "pr.md").is_file():
                raise Halt(1, f"the kept {self.runs / 'pr.md'} is gone: open the PR by hand", kind="infra")
            self.open_pr()
        else:
            self.pr_url = d["pr"]["url"]
            self.journal.write("pr_adopted", feature=self.feature, n=self.n, repo=self.plat.repo, number=d["pr"]["number"])
            self.opened()
        if self.stop:
            raise self.stop
        self.finish()
        print(f"{self.branch}: PR {self.pr_url} {'opened from the kept pr.md' if d['act'] == 'create_pr' else 'adopted'}; nothing dispatched")
        return 0
