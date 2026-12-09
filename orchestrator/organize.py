#!/usr/bin/env python3
"""organize (v210 task 1): carry the story a maintainer picked. One invocation takes the oldest valid pick, reads its stage from the
platform and the repo, prints `story #<n>: stage <s>; next: <step>` and exits. Its only state is the bot's story marker comment on the
picked issue and its journal (no daemon). Tasks 2 to 4 add the steps; here every stage prints its next step and exits.
Exit: 0 waiting on a person or nothing picked, 1 held (or an unreadable list: nothing starts), 2 bad input, 3 stopped.
--dry-run writes nothing to the platform or the remote."""
import sys
sys.dont_write_bytecode = True
import argparse
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import escalation
import specter_run as sr
from platform_gh import Platform, PlatformError, Stop
from resume import ESCALATED, Resume, latest

PICK = "specter:pick"
LABELS = (PICK, ESCALATED, "specter:follow-up", "specter:stop")
SPEC_LINE = re.compile(r"^Spec:[ \t]*(\S+)[ \t\r]*$", re.M)
FIELD = re.compile(r"^- (feature|spec_pr|story_pr|stopped): (\S+)$", re.M)
NAMES = re.compile(r"^<!-- specter:\w+ obj=(?:spec|story-pr) key=\S+ issue=(\d+)(?: \S+)* -->$", re.M)  # a spec or story PR's marker
FILLED = "<!-- specter:story-filled -->"  # the line task 4 writes into the story PR once it fills the scripted sections
MAINTAINER, BOARD = escalation.MAINTAINER, escalation.BOARD
RELEASE = "then remove specter:escalated from this issue (a maintainer's removal releases the story)"


class Held(Exception):
    def __init__(self, n, reason, rung, action):
        super().__init__(reason)
        self.n, self.reason, self.rung, self.action = n, reason, rung, action


def names(item):
    return {(x or {}).get("name") for x in item.get("labels") or []}


def story_task(items):
    """The story-PR task: the highest-numbered task, its line naming the story PR and its `after:` every other task; None when absent."""
    if not items:
        return None
    n, _, item = max(items)
    a = sr.AFTER.search(item)
    return n if "story PR" in item and a and {int(i) for i in re.findall(r"\d+", a.group(1))} >= {m for m, _, _ in items} - {n} else None


class Story:
    """A valid pick: the issue, its pick time, the story marker comment (None before the first write) and the marker's fields."""
    def __init__(self, at, issue, found, fields):
        self.at, self.issue, self.n, self.found, self.m = at, issue, issue["number"], found, fields


class Organizer:
    human = Resume.human  # resume's actor rule (reads self.plat): a listed maintainer, not the bot, not a bot account; no actor fails closed

    def __init__(self, plat, journal, dry):
        self.plat, self.journal, self.dry = plat, journal, dry

    def picked(self):
        """[(pick time, issue, events)]: open issues labelled specter:pick whose newest `labeled` event for it is a maintainer's, oldest first."""
        out = []
        for i in self.plat._list(f"issues?state=open&labels={PICK}&per_page=100"):
            if "pull_request" in i or PICK not in names(i):
                continue
            ev = self.plat.events(i["number"])
            e = latest(ev, "labeled", PICK)
            if not self.human(e):  # guard: ORCH_SELFTEST_ONLY=o30
                self.journal.write("pick_ignored", issue=i["number"], actor=((e or {}).get("actor") or {}).get("login"))
                continue
            out.append((e.get("created_at") or "", i["number"], i, ev))
        return [(at, i, ev) for at, _, i, ev in sorted(out, key=lambda x: x[:2])]

    def held(self, i, ev):
        """specter:escalated on the issue, or its newest removal not a maintainer's: only a maintainer's removal releases a story."""
        lab, unl = latest(ev, "labeled", ESCALATED), latest(ev, "unlabeled", ESCALATED)
        if ESCALATED in names(i) or lab and (unl or {}).get("created_at", "") < lab.get("created_at", ""):  # guard: ORCH_SELFTEST_ONLY=o30
            return True
        return unl is not None and not self.human(unl)  # guard: ORCH_SELFTEST_ONLY=o30

    def marker(self, n):
        """(the bot's story marker comment or None, its fields); `_find` accepts only the bot's own comments.
        shortcut: anyone with write access can edit the bot's marker comment, as they can push to orch/** (v200's ruleset shortcut); pin the
        marker's content in the journal when the ruleset narrows"""
        c = self.plat.find_comment(n, "story", f"key={n}")
        m = dict(FIELD.findall(c["body"])) if c else {}
        bad = m.get("feature") and not sr.FEATURE.fullmatch(m["feature"]) or any(not m[k].isdigit() for k in ("spec_pr", "story_pr") if k in m)
        if bad or ("spec_pr" in m or "story_pr" in m) and "feature" not in m:
            raise Held(n, "the story marker is not as the bot wrote it", MAINTAINER, f"restore the marker comment or close the issue, {RELEASE}")
        return c, m

    def ours(self, p):
        a = p.get("author") or {}
        return bool(a.get("is_bot")) and (a.get("login") or "").removeprefix("app/").removesuffix("[bot]") == self.plat.bot

    def pr(self, head, num, fields="number,state"):
        return next((p for p in self.plat.prs(fields, "--head", head) if str(p["number"]) == num), None)

    def choose(self):
        """The oldest valid pick whose story is neither held, stopped nor done; a story released later is taken again in pick order."""
        for at, i, ev in self.picked():
            n = i["number"]
            if self.held(i, ev):
                self.journal.write("organize_skip", issue=n, why="held")
                continue
            found, m = self.marker(n)
            if m.get("stopped") and at <= m["stopped"]:
                self.journal.write("organize_skip", issue=n, why="stopped")
                continue
            if m.get("stopped"):
                m = {}  # a pick newer than the stop restarts the story at the spec step, its frozen feature cleared
            if m.get("story_pr") and (self.pr(f"orch/{m['feature']}/integration", m["story_pr"]) or {}).get("state") == "MERGED":
                self.journal.write("organize_skip", issue=n, why="done")
                continue
            return Story(at, i, found, m)
        return None

    def named(self, n):
        """A bot spec PR or story PR whose marker names issue n."""
        # shortcut: reads the newest 1000 PRs, upgrade when a story's PRs can fall out of that window
        return any(self.ours(p) and str(n) in NAMES.findall(p.get("body") or "") for p in self.plat.prs("number,author,body", "--limit", "1000"))

    def at_main(self, f):
        """preconditions() of feature f at the default branch's tip, read in a detached worktree of the owned clone."""
        sha, owned, wt = self.plat.fetch("HEAD"), self.plat.owned(), self.plat.dir / "main"
        if not sha:
            raise PlatformError("the platform remote has no default branch")
        r = sr._git(owned, "worktree", "add", "-q", "--detach", str(wt), sha)
        if r.returncode:
            raise PlatformError(f"git worktree add failed: {r.stderr.strip()}")
        try:
            return sr.preconditions(wt, f)
        finally:
            sr._git(owned, "worktree", "remove", "--force", str(wt))

    def feature(self, s):
        """The marker's feature (frozen), else the one a maintainer's `Spec:` line names, frozen into the marker on this first read."""
        if s.m.get("feature"):  # guard: ORCH_SELFTEST_ONLY=o30
            return s.m["feature"]
        line = SPEC_LINE.search(s.issue.get("body") or "")
        if not line:
            return None
        author = s.issue.get("user") or {}
        if not self.human({"actor": author}):  # guard: ORCH_SELFTEST_ONLY=o30
            self.journal.write("spec_line_ignored", issue=s.n, author=author.get("login"))
            return None
        fails = self.at_main(line[1])
        if fails:
            raise Held(s.n, f"Spec: {line[1]}: " + "; ".join(fails), MAINTAINER, f"fix the Spec: line or that feature on the default branch, {RELEASE}")
        s.m["feature"] = line[1]
        return line[1]

    def stage(self, s):
        """(stage, next step), design.md's stage table; held, stopped and done stories were skipped by choose(). An unapproved spec PR
        answers before the rows that read the integration tip, so a spec merged by anyone else never counts as a feature."""
        if s.found is None and self.named(s.n):  # guard: ORCH_SELFTEST_ONLY=o30
            raise Held(s.n, "the story marker is gone while a bot PR names this issue", MAINTAINER, f"close those PRs or ask for a diagnosis, {RELEASE}")
        f = self.feature(s)
        if s.m.get("spec_pr"):
            pr = self.pr(f"orch/{f}/spec", s.m["spec_pr"], "number,state,mergedBy")
            if pr is None:
                raise Held(s.n, f"spec PR #{s.m['spec_pr']} the marker names is gone", MAINTAINER, f"ask for a diagnosis, {RELEASE}")
            if not (pr["state"] == "MERGED" and self.human({"actor": pr.get("mergedBy")})):  # guard: ORCH_SELFTEST_ONLY=o30
                return "spec-review", "waiting: spec approval" if pr["state"] == "OPEN" else f"approval of spec PR #{pr['number']} ({pr['state']}, task 2)"
        if not f:
            return "spec", "the spec station writes the spec (task 2)"
        return self.tip_stage(s, f)

    def tip_stage(self, s, f):
        """review, close, decision, bar-merge or tasks, from tasks.md at the integration tip (the default tip while that branch is missing)."""
        sha = self.plat.fetch(f"refs/heads/orch/{f}/integration") or self.plat.fetch("HEAD")
        r = sr._git(self.plat.owned(), "show", f"{sha}:.specs/features/{f}/tasks.md")
        if not sha or r.returncode:
            raise Held(s.n, f".specs/features/{f}/tasks.md is missing at the integration tip", MAINTAINER, f"ask for a diagnosis, {RELEASE}")
        items = sr.task_items(r.stdout)
        last = story_task(items)
        if items and all(t for n, t, _ in items if n != last):
            done = s.m.get("story_pr") and FILLED in ((self.pr(f"orch/{f}/integration", s.m["story_pr"], "number,body") or {}).get("body") or "")
            return ("review", "waiting: final review") if done else ("close", "fill the story PR and post the retro input (task 4)")
        dec = next((n for n, t, item in items if not t and "DECISION" in item), None)
        if dec is not None:
            return "decision", f"waiting: decision task {dec}"
        head = re.compile(rf"orch/{re.escape(f)}/task-\d+")
        for p in self.plat.prs("number,state,isDraft,labels,headRefName,author", "--base", f"orch/{f}/integration", "--limit", "1000"):
            if p.get("state") == "OPEN" and not p.get("isDraft") and ESCALATED not in names(p) and head.fullmatch(p.get("headRefName") or "") and self.ours(p):
                return "bar-merge", f"bar-merge: #{p['number']} feature={f}"
        return "tasks", "the task loop runs the next ready task (task 3)"

    def save(self, s):
        """The story marker: written on first read and whenever a field changes; never in a dry run."""
        was = dict(FIELD.findall(s.found["body"])) if s.found else None
        if self.dry or was == s.m:  # guard: ORCH_SELFTEST_ONLY=o30
            return
        text = "Story marker: specter's organizer keeps this story's state here, in this one comment.\n\n" + "".join(f"- {k}: {v}\n" for k, v in s.m.items())
        self.plat.post_comment(s.n, "story", f"key={s.n}", text, s.found)

    def hold(self, h):
        """specter:escalated on the picked issue and one comment (edited in place): the reason, the rung and the one next action."""
        reason = escalation.clean(h.reason, escalation.REASON_CAP)
        self.journal.write("organize_held", issue=h.n, reason=reason, rung=h.rung)
        print(f"story #{h.n}: stage held; next: {h.action} (rung {h.rung}): {reason}")
        if self.dry:  # guard: ORCH_SELFTEST_ONLY=o30
            return
        self.plat.issue = h.n
        self.plat.add_label(h.n, ESCALATED)  # the label first: a story is held even if the comment fails
        rung = escalation.RUNG.format(h.rung, escalation.SEAT if h.rung == BOARD else "")
        text = f"Story held: {reason}\n\n{rung}\n- next: {h.action}"
        key = f"key={h.n}"
        self.plat.post_comment(h.n, "organize", key, text, self.plat.find_comment(h.n, "organize", key))

    def run(self):
        miss = self.plat.missing_labels(LABELS)
        if miss:
            print("organize: missing labels; create them:", *[f"  gh label create {n} --repo {self.plat.repo}" for n in miss], sep="\n")
            return 2
        try:
            s = self.choose()
            if s is None:
                print("organize: no story to carry (nothing picked, or every pick is held, stopped or done)")
                return 0
            self.plat.issue = s.n  # the stop label is read on the picked issue
            self.plat.check()
            st, step = self.stage(s)
        except Held as h:
            self.hold(h)
            return 1
        self.save(s)
        self.journal.write("organize_stage", issue=s.n, stage=st, step=step, feature=s.m.get("feature"), dry_run=self.dry)
        print(f"story #{s.n}: stage {st}; next: {step}")
        return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="organize.py", description=__doc__)
    p.add_argument("--config", type=Path, default=sr.STATE / "config.json")
    p.add_argument("--sandbox", type=Path, required=True, help="the checkout the story's tasks run in (the task loop, v210 task 3)")
    p.add_argument("--dry-run", action="store_true", help="print the stage and the next step; write nothing to the platform or the remote")
    args = p.parse_args(argv)
    cfg = sr.load_config(args.config)
    journal = sr.Journal(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + f"-{os.getpid()}")
    try:
        plat = Platform(cfg, None, journal)  # refuses a config without a platform section or runtime container
    except PlatformError as e:
        print(f"platform: {e}", file=sys.stderr)
        return 2
    try:
        return Organizer(plat, journal, args.dry_run).run()
    except Stop as e:
        journal.write("stopped", reason=str(e), round=0)
        print(f"stopped: {e}")
        return 3
    except PlatformError as e:
        print(f"organize: {e}", file=sys.stderr)  # fail closed: an unreadable list or marker starts nothing
        return 1
    finally:
        plat.close()


if __name__ == "__main__":
    sys.exit(main())
