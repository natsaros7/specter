#!/usr/bin/env python3
"""The organizer's task loop (v210 task 3), mixed into organize.Organizer: one `specter_run.py task` child at a time at the
integration tip, the story budget and the holds comment. Held and the story-PR task rule live here, so organize imports them."""
import sys
sys.dont_write_bytecode = True
import json
import os
import re
import subprocess
import time
from pathlib import Path

import build
from batch_run import BatchRun
import escalation
import core
import spend
from board_model import load_events
from platform_gh import PlatformError, Stop, merged_tasks
from resume import ESCALATED
from workspace import OFFLINE_IDENT, bot_ident, lock, repo_key

BOARD = escalation.BOARD
FIX = re.compile(r"\*\*Final fix \d+: ")  # a task final.py added for a finding of the final step (v510)
RELEASE = "then remove specter:escalated from this issue (a maintainer's removal releases the story)"


class Held(Exception):
    """A story hold: kind is a key of escalation.KINDS (v280: one map for task halts and story holds), so its rung and cause are the map's.
    seat False: no seat can change it (a cached tip result), so organize.hold asks none. out: the gate output the reason names, which
    the seat's brief quotes (escalation.story_brief)."""
    def __init__(self, n, reason, kind, action, cause=None, seat=True, out=None):
        if kind == "decision" and not cause:
            raise ValueError("a decision hold names its cause (escalation.CAUSES)")
        super().__init__(reason)
        self.n, self.reason, self.kind, self.action, self.seat, self.out = n, reason, kind, action, seat, out
        self.rung, self.cause = escalation.rung(kind), escalation.cause(kind, cause)


def names(item):
    return {(x or {}).get("name") for x in item.get("labels") or []}


def story_task(items):
    """The story-PR task: the highest-numbered task, its line naming the story PR and its `after:` every other task; None when absent. The
    final step's fix tasks (FIX) come after it and count for neither."""
    items = [i for i in items if not FIX.search(i[2])]
    if not items:
        return None
    n, _, item = max(items)
    a = core.after(item)
    return n if "story PR" in item and a and {int(i) for i in re.findall(r"\d+", a.group(1))} >= {m for m, _, _ in items} - {n} else None


class TaskLoop(BatchRun):
    """Needs the organizer's plat, journal, cfg, sandbox and ours()."""

    def tip(self, s, f):
        """(fetched ref, sha, tasks.md) at the integration tip, the default tip while that branch is missing (v200's start check)."""
        ref = f"refs/heads/orch/{f}/integration"
        sha = self.plat.fetch(ref)
        if not sha:
            ref, sha = "HEAD", self.plat.fetch("HEAD")
        r = core._git(self.plat.owned(), "show", f"{sha}:.specs/features/{f}/tasks.md")
        if not sha or r.returncode:
            raise Held(s.n, f".specs/features/{f}/tasks.md is missing at the integration tip", "tripwire", f"ask for a diagnosis, {RELEASE}")
        return ref, sha, r.stdout

    def task_prs(self, f):
        """{n: PR}: the bot's open PRs from orch/<f>/task-<n> into orch/<f>/integration."""
        head, out = re.compile(rf"orch/{re.escape(f)}/task-(\d+)"), {}
        for p in self.plat.prs("number,state,isDraft,labels,headRefName,author,url", "--base", f"orch/{f}/integration", "--limit", "1000"):
            m = head.fullmatch(p.get("headRefName") or "")
            if m and p.get("state") == "OPEN" and self.ours(p):
                out[int(m[1])] = p
        return out

    def merged(self, f):
        """[(n, PR)]: the bot's merged task PRs into orch/<f>/integration, in task order (platform_gh.merged_tasks)."""
        return merged_tasks(self.plat, f)

    def waiting(self, f):
        """The first open task PR that is neither a draft nor labelled: the bar's next merge (None: none)."""
        return next((p for _, p in sorted(self.task_prs(f).items()) if not p.get("isDraft") and ESCALATED not in names(p)), None)

    def run_tasks(self, s, f):
        """[REQ-V210-07] to [REQ-V210-09]: the lowest ready task at the integration tip that is neither held nor the story-PR task, one
        child at a time, or above one agent the batch that fits at once (batch_run.py, v490), STOP and the budget checked before each. Exit 4
        once a task PR waits for the bar; a halted task is held (rerun once at once when its run's seat released it) and the line goes on;
        nothing left but holds posts one comment and exits 1."""
        held, again, ran = {}, set(), {}
        while True:
            self.plat.check()
            self.budget(s, f)
            ref, sha, text = self.tip(s, f)
            held.update((n, p) for n, p in self.task_prs(f).items() if p.get("isDraft") or ESCALATED in names(p))
            last, merged = story_task(core.task_items(text)), [m for m, _ in self.merged(f)]  # v490: merged counts as done
            ready = [n for n in core.ready_tasks(text, merged) if n not in held and n != last]
            if not ready:
                if not held:
                    print(f"story #{s.n}: waiting: no task is ready (each waits on its after: tasks)")
                    return 0
                lines = "\n".join(self.hold_line(f, n, p, ran.get(n)) for n, p in sorted(held.items()))
                key = f"key={s.n}-holds"
                self.plat.post_comment(s.n, "organize", key, f"Tasks held; the line goes on once each is released:\n\n{lines}",
                                       self.plat.find_comment(s.n, "organize", key))
                print("waiting: holds")
                return 1
            members = self.batch_of(s, f, ready, sha)  # v490: one at a time at one agent, else a batch that fits
            if len(members) > 1:
                exits = self.run_batch(s, f, members, ref, sha)
            else:
                self.move(s, ref, sha)
                # v490: above one agent every child is in a batch, a batch of one included, so its PR carries no tick (build.may_tick)
                n = members[0]
                exits = {n: self.child(s, f, n, batch=f"{self.journal.path.stem}-{n}" if self.cfg.get("max_agents", 1) > 1 else None)}
            if any(rc == 3 for rc, _, _ in exits.values()):  # after every child was reaped
                self.budget(s, f)  # stopped at a limit: say so on the issue
                raise Stop(f"task {min(n for n, (rc, _, _) in exits.items() if rc == 3)} stopped")
            for n, (rc, run, err) in sorted(exits.items()):
                if rc not in (0, 1):
                    raise Held(s.n, f"task {n} exited {rc}: {err}", "decision", f"read the run's journal and fix the input, {RELEASE}",
                               cause=escalation.SPEC)
                if rc == 1 and n not in again and run and '"event": "released"' in run.read_text(errors="replace"):  # guard: ORCH_SELFTEST_ONLY=o32
                    again.add(n)
                elif rc == 1:
                    held[n], ran[n] = None, run
            if any(rc == 0 for rc, _, _ in exits.values()):
                if not self.waiting(f):
                    raise Held(s.n, f"task {min(n for n, (rc, _, _) in exits.items() if rc == 0)} exited 0 but no open task PR waits for the bar",
                               "unexpected", f"ask for a diagnosis, {RELEASE}")
                if self.bar_merge(s, f):  # v490: the merge order gated before the bar; a held PR is listed by the next pass
                    return 4

    def bar_merge(self, s, f):
        """[REQ-V490-03] 4 once a waiting task PR (open, no draft, no label), in task order, merges green onto the integration tip:
        its `bar-merge` line printed. The tip an ancestor of its head: no gate, the PR's own Gates block ran on that tree. Otherwise
        the merge is gated (order_gate); a conflict or red labels the PR with one escalation comment and the next one is tried.
        None: no waiting PR passed."""
        for n, p in sorted(self.task_prs(f).items()):
            if p.get("isDraft") or ESCALATED in names(p):
                continue
            head, tip = self.plat.fetch(f"refs/heads/orch/{f}/task-{n}"), self.tip(s, f)[1]
            a = head and core._git(self.plat.owned(), "merge-base", "--is-ancestor", tip, head).returncode
            if a not in (0, 1):
                raise Held(s.n, f"cannot compare task {n}'s head with the tip {tip[:12]}", "infra", f"ask for a diagnosis, {RELEASE}")
            why = a and self.order_gate(s, f, n, tip, head)
            if not why:
                # shortcut: a push to the integration branch from outside the line between this gate and the bar's merge lands an
                # ungated tree, which the story tip gate at close catches; print the gated tip here and have line.py refuse a moved base
                # when such a push is found
                print(f"bar-merge: #{p['number']} feature={f}")
                return 4
            key = f"task={f}/{n} run={self.journal.path.stem}"  # hold_line's key: the holds comment names this comment
            if not self.plat.find_comment(p["number"], "escalation", key):  # first: a failed post leaves no label, the next pass posts
                self.plat.post_comment(p["number"], "escalation", key, self.screen(s, why))
            self.plat.add_label(p["number"], ESCALATED)
            self.journal.write("order_held", n=n, pr=p["number"], tip=tip)
        return None

    def order_gate(self, s, f, n, tip, head):
        """None when the merge of head onto tip is green, else the escalation text. The merge is a local commit (merge-tree, then
        commit-tree with the factory's identity) kept under refs/specter/order/ and never pushed, gated as the story tip is: tip_run
        at the trusted default tip, under the gate lock. A conflict runs no gate.
        shortcut: no order-gate cache; add one keyed by tree sha when a rerun's gate shows in wall time"""
        owned = self.plat.owned()
        with self.main_tree(self.journal.root / "work" / self.journal.path.stem / "base") as (base, _):
            m = core._git(owned, "merge-tree", "--write-tree", tip, head)  # both resolve (the ancestor check read them): 1 is a conflict
            if m.returncode == 1:
                what, lines = "conflicts with it: no gate ran", [escalation.clean(l, 200) for l in m.stdout.splitlines() if l.startswith("CONFLICT")][:15]
            else:
                c = m.returncode or core._git(owned, *(bot_ident(self.plat) or OFFLINE_IDENT), "commit-tree", m.stdout.split()[0], "-p", tip,
                                              "-p", head, "-m", f"order gate: task {n} onto {tip[:12]}")
                if m.returncode or c.returncode or core._git(owned, "update-ref", f"refs/specter/order/{n}", c.stdout.strip()).returncode:
                    raise Held(s.n, f"the order gate of task {n} could not build its merge: {(m.stderr or c.stderr).strip()[-200:]}", "infra",
                               f"fix the cause named in the reason, {RELEASE}")
                rc, text = self.tip_run(s, c.stdout.strip(), base)
                if rc == 0:
                    return None
                what, lines = "is red (the default branch's Gates)", escalation.evidence(text)
        return (f"The merge of this PR onto orch/{f}/integration at {tip} {what}. v490's order gate runs before the bar, so this PR "
                f"does not merge.\n\n" + escalation._fence("\n".join(lines) or "(no detail)") + "\n\n"
                + escalation.RUNG.format(escalation.BUILD, escalation.SEAT)  # [REQ-V520-02] a rerun on the new tip: a two-way door
                + "\n\nTo do: close this PR, delete its branch and remove the label; "
                "the next run reruns the task on the new tip.")

    def move(self, s, ref, sha):
        """The sandbox detached at sha, fetched from the owned clone (no credential): the tip v200's start check requires. Under the
        sandbox lock, released before the child takes it: a live run there holds the story instead of having its HEAD moved."""
        fd, why = lock(f"sandbox-{repo_key(self.sandbox)}", f"the sandbox {self.sandbox}")
        if why:
            raise Held(s.n, why, "infra", f"let that run end (or stop it), {RELEASE}")
        try:
            for args in (("fetch", "-q", "--no-tags", str(self.plat.owned()), f"refs/specter/{ref}"), ("checkout", "-q", "--detach", sha)):
                r = core._git(self.sandbox, *args)
                if r.returncode:
                    raise Held(s.n, f"cannot move the sandbox to {sha[:12]}: {r.stderr.strip()}", "infra", f"clean the sandbox, {RELEASE}")
        finally:
            os.close(fd)

    def close_tick(self, s, f):
        """[REQ-V490-02] Every merged task still unticked at the tip, ticked in one commit on it and pushed with no force, before the
        story's close fills the story PR: a `--batch` run's PR carries no tick. Its diff is checked first (only those checkbox lines);
        the sandbox lock is held from the move to the push."""
        ref, sha, text = self.tip(s, f)
        done = {n for n, ticked, _ in core.task_items(text) if ticked}
        todo = sorted({m for m, _ in self.merged(f)} - done)
        if not todo:
            return
        branch, path = f"orch/{f}/integration", f".specs/features/{f}/tasks.md"
        new = raw = build.blob(self.plat.owned(), sha, path)  # bytes: the text read turns CRLF into LF and a stray byte into U+FFFD
        for m in todo:
            new = build.ticked(new, m)
        old_lines, new_lines = (raw or b"").splitlines(keepends=True), (new or b"").splitlines(keepends=True)
        diff = [(a, b) for a, b in zip(old_lines, new_lines) if a != b]
        if not new or len(old_lines) != len(new_lines) or len(diff) != len(todo) or any(b != a.replace(b"[ ]", b"[x]", 1) for a, b in diff):
            raise Held(s.n, f"the close tick of tasks {todo} would change more than their checkboxes", "unexpected", f"ask for a diagnosis, {RELEASE}")
        head = self.spec_commit(s, f, ref, sha, {path: new}, f"chore(specs): tick {f} tasks {', '.join(map(str, todo))}, merged into {branch}",
                                f"close tick of tasks {todo}", "the close tick", "tick these lines by a commit or PR into it")
        self.journal.write("close_ticked", tasks=todo, head=head)

    def spec_commit(self, s, f, ref, sha, files, msg, what_of, name, hand):
        """The head after one bot commit of files ({path: bytes}) on the integration tip sha, pushed with no force; Held otherwise. The
        sandbox lock is held from the move to the push. what_of, name, hand: how a hold names it, and what a person can do instead."""
        branch = f"orch/{f}/integration"
        fd, why = lock(f"sandbox-{repo_key(self.sandbox)}", f"the sandbox {self.sandbox}")
        if why:
            raise Held(s.n, why, "infra", f"let that run end (or stop it), {RELEASE}")
        try:
            for args in (("fetch", "-q", "--no-tags", str(self.plat.owned()), f"refs/specter/{ref}"), ("checkout", "-q", "--detach", sha)):
                r = core._git(self.sandbox, *args)
                if r.returncode:
                    raise Held(s.n, f"cannot move the sandbox to {sha[:12]}: {r.stderr.strip()}", "infra", f"clean the sandbox, {RELEASE}")
            for path, new in files.items():
                (self.sandbox / path).write_bytes(new)
            for what, args in (("commit", (*(bot_ident(self.plat) or OFFLINE_IDENT), "commit", "-q", "-m", msg, "--", *files)),
                               ("branch", ("branch", "-f", branch, "HEAD"))):
                bad = what == "branch" and [p for p, new in files.items() if build.blob(self.sandbox, "HEAD", p) != new]
                if bad:  # an eol or clean filter rewrote the bytes
                    raise Held(s.n, f"{name}'s commit of {bad[0]} is not the checked bytes", "unexpected", f"ask for a diagnosis, {RELEASE}")
                r = core._git(self.sandbox, *args)  # the check before the branch moves: a refused commit leaves no ref behind
                if r.returncode:
                    raise Held(s.n, f"{name}'s git {what} failed: {r.stderr.strip()}", "infra", f"clean the sandbox, {RELEASE}")
            try:
                self.plat.push(self.sandbox, branch)
            except PlatformError as e:
                raise Held(s.n, f"the {what_of} was refused: {e}", "infra", f"let the factory bot update {branch}, or {hand}, {RELEASE}")
            return core._git(self.sandbox, "rev-parse", "HEAD").stdout.strip()
        finally:
            os.close(fd)

    def child(self, s, f, n, batch=None):
        """(exit code, the child's journal or None, its last stderr line): one `specter_run.py task` run, its stdout on this stderr.
        batch: the id passed as `--batch` (v490: every child above one agent)."""
        t0 = time.monotonic()
        argv = self.child_argv(s, f, n, self.sandbox, batch)
        p = subprocess.Popen(argv, cwd=self.sandbox, stdout=sys.stderr, stderr=subprocess.PIPE, text=True,  # noqa: env - the env line.py allow-lists
                             errors="replace")
        try:
            err = p.communicate()[1]
        except BaseException:  # a SIGTERM (exit 143) or ^C here: the child must not run on with no one to read its exit
            p.terminate()
            try:
                p.communicate(timeout=30)  # reads the pipe, so a child writing on its way out never blocks
            except subprocess.TimeoutExpired:
                pass
            finally:
                p.kill()  # a no-op once it exited
                p.wait()  # reaped either way: none left behind as a zombie
            raise
        sys.stderr.write(err)
        run = self.run_of(p.pid)
        self.journal.write("organize_task", issue=s.n, n=n, rc=p.returncode, wall_s=round(time.monotonic() - t0), run=run and run.stem)
        return p.returncode, run, (err.strip().splitlines() or [""])[-1]

    def child_argv(self, s, f, n, sandbox, batch=None):
        """The `specter_run.py task` argv of task n on sandbox (the story's sandbox, or a batch member's clone)."""
        cli = Path(__file__).with_name("specter_run.py").resolve()
        return [sys.executable, str(cli), "--config", self.cfg["path"], "task", f, str(n), "--sandbox", str(sandbox), "--plan", str(s.n),
                "--budget", str(self.cfg.get("story_usd", 15)), *(("--batch", batch) if batch else ())]

    def run_of(self, pid):
        """The journal a child with this pid wrote, or None."""
        runs = sorted((self.journal.root / "journal").glob(f"*-{pid}.jsonl"))
        return runs[-1] if runs else None

    def journals(self, s, f):
        """The events of each local journal of a task run of feature f or of an organizer run of this story (bad lines skipped)."""
        return [ev for _, ev in self.story_journals(s, f)]

    def story_journals(self, s, f):
        """(journal path, events) of each journal journals() reads (spend.story_journals); a path's stem is its run id."""
        return spend.story_journals(self.journal.root, self.plat.repo, f, s.n)

    cost = staticmethod(spend.cost)

    def budget(self, s, f):
        """[REQ-V500-04] At a money limit (REQ-V210-09's story budget, the day's, the month's): one comment on the issue, then Stop, so the
        story waits unlabelled and a later pass goes on. While the Claude allowance is used up: Stop.
        shortcut: the limits read local journals only, read the plan comment's cost lines when runs span machines"""
        why = spend.refuse(self.cfg, self.journal.root, (self.plat.repo, f, s.n))
        if why:  # guard: ORCH_SELFTEST_ONLY=o32
            more = self.cfg.get("more_usd", 3)
            wait = "nothing to do: the factory goes on by itself once the day or the month is over"
            go = (f"a maintainer adds the label `{spend.MORE}` to this issue: each time gives this story {more} USD more (remove it first when it is "
                  "already there)") if why.startswith("story") else "a look at the journal folder on the host" if "cannot be read" in why else wait
            text, key = f"The factory waits. {why}.\n\nTo go on: {go}.", f"key={s.n}-budget"
            found = self.plat.find_comment(s.n, "organize", key)
            if not (found and found["body"].startswith(text + "\n\n<!--")):  # guard: ORCH_SELFTEST_ONLY=o32
                self.plat.post_comment(s.n, "organize", key, text, found)
        why = why or spend.waiting(self.journal.root)
        if why:
            raise Stop(why)

    def hold_line(self, f, n, pr, run=None):
        """One line of the holds comment: the task, its escalated item (a comment on its PR, else an issue) and that item's rung. A task
        held in this pass (run: its journal) names the issue its run journaled: a list read seconds later missed one (#701)."""
        key, tail, ladder = f"task={f}/{n}", r" run=[\w-]+", r"maintainer|board|[a-z]+ manager"  # only a ladder name reaches the comment
        posted = [e for e in load_events(run) if e.get("event") == "escalation_posted" and (e.get("feature"), e.get("n")) == (f, n)
                  and e.get("url")] if run else []  # this task's own line: a reused pid can find another run's journal
        if posted:
            url, rung = posted[-1]["url"], posted[-1].get("rung")
            rung = rung if isinstance(rung, str) and re.fullmatch(ladder, rung) else None
        else:
            item = (self.plat._find(self.plat._list(f"issues/{pr['number']}/comments?per_page=100"), "escalation", key, tail) if pr
                    else self.plat.find_issue(None, "escalation", key, tail)) or {}
            url, m = item.get("html_url") or (pr or {}).get("url"), re.search(rf"^- rung: ({ladder})\b", item.get("body") or "", re.M)
            rung = m and m[1]
        return f"- task {n}: {url or 'no escalated item found'} (rung {rung or 'unknown'})"
