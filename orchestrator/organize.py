#!/usr/bin/env python3
"""organize (v210 tasks 1 to 4): carry the story a maintainer picked. One invocation takes the oldest valid pick, reads its stage
from the platform and the repo, prints `story #<n>: stage <s>; next: <step>`, takes the step if it is one built yet, and exits. Its
only state is the bot's story marker comment on the picked issue and its journal (no daemon). Built steps: the spec station at stage
`spec` (task 2: the spec PR, then `waiting: spec approval`) and the task loop (task 3: one `specter_run.py task` child at a time at
the integration tip, until a task PR waits for the merge bar). From stage `tasks` on, task 4's draft story PR opens once the
integration branch is ahead of the default branch; at `close` its scripted sections are filled and the retro input is posted,
then the operations seat's story end (v260: cleanup and the digest), retried at `review` until the marker's `cleaned` names the tip.
Exit: 0 every pick waits on a person (each is passed by for the next pick) or nothing picked, 1 held or waiting on holds (or an unreadable
list: nothing starts), 2 bad input, 3 stopped, 4 a task PR waits for the bar: the last stdout line is `bar-merge: #<pr> feature=<f>` (line.py merges it).
--dry-run writes nothing to the platform or the remote. --survey journals every pick's verdict (up_next, REQ-V390-02) and carries none."""
import sys
sys.dont_write_bytecode = True
import argparse
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import escalation
import core
import spend
from final import Final
from follow_up import Inspection
import pick_order
from halt import Halt
from operations import Operations, Refuse, screened
from scan import pr_text, tilde
from platform_gh import STOP, Platform, PlatformError, Stop
from record import FOLLOW_UP
from resume import ESCALATED, Resume, latest
from route import NOTE_FAILED, SEATS
from spec_review import SpecReview
from story_pr import StoryPR
from task_loop import BOARD, RELEASE, Held, TaskLoop, names, story_task
from workspace import lock, repo_key

PICK = spend.PICK
LABELS = (PICK, ESCALATED, FOLLOW_UP, STOP)
FIELD = re.compile(r"^- (feature|spec_pr|story_pr|stopped|cleaned|revisions): (\S+)$", re.M)
NAMES = re.compile(r"^<!-- specter:\w+ obj=(spec|story-pr) key=(\S+) issue=(\d+)(?: \S+)* -->$", re.M)  # a spec or story PR's marker


class Story:
    """A valid pick: the issue, its pick time, its events, the story marker comment (None before the first write) and the marker's fields."""
    def __init__(self, at, issue, ev, found, fields):
        self.at, self.issue, self.n, self.ev, self.found, self.m = at, issue, issue["number"], ev, found, fields
        self.review = None  # the spec PR review that sends the spec back (spec_review.sent_back)


class Organizer(TaskLoop, StoryPR, Operations, SpecReview, Inspection, Final):
    human = Resume.human  # resume's actor rule (reads self.plat): a listed maintainer, not the bot, not a bot account; no actor fails closed

    def __init__(self, plat, journal, dry, cfg, sandbox=None):
        self.plat, self.journal, self.dry, self.cfg, self.sandbox = plat, journal, dry, cfg, sandbox

    def picked(self):
        """[(pick time, issue, events)]: open issues labelled specter:pick whose newest `labeled` event for it is a maintainer's, oldest first."""
        out, pick = [], self.cfg.get("pick_label", PICK)
        for i in self.plat._list(f"issues?state=open&labels={pick}&per_page=100"):
            if "pull_request" in i or pick not in names(i):
                continue
            if any((n or "").startswith(PICK) for n in names(i) - {pick}):  # guard: ORCH_SELFTEST_ONLY=o30
                self.journal.write("pick_ignored", issue=i["number"], why="a second pick label: another factory may carry it")
                continue
            ev = self.plat.events(i["number"])
            e = latest(ev, "labeled", pick)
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
        bad = m.get("feature") and not core.FEATURE.fullmatch(m["feature"]) or any(not m[k].isdigit() for k in ("spec_pr", "story_pr", "revisions") if k in m)
        bad = bad or "cleaned" in m and not re.fullmatch(r"[0-9a-f]{40}([0-9a-f]{24})?", m["cleaned"])  # the tip story_end cleaned at
        if bad or ("spec_pr" in m or "story_pr" in m) and "feature" not in m:
            raise Held(n, "the story marker is not as the bot wrote it", "tripwire", f"restore the marker comment or close the issue, {RELEASE}")
        return c, m

    def ours(self, p):
        return self.plat.is_our_bot(p.get("author"))

    def pr(self, head, num, fields="number,state"):
        return next((p for p in self.plat.prs(fields, "--head", head) if str(p["number"]) == num), None)

    def choose(self, survey=False, waits=()):
        """The oldest valid pick whose story is neither held, stopped, done nor guarded (pick_order.verdict decides); a story released
        later is taken again in pick order. Journals the pass's pick order (up_next, REQ-V390-02): picks after the carried one are
        queued, unread. survey: every pick gets its verdict, none is carried. waits: issues run() read as waiting, passed by."""
        rows, chosen, nexts = [], None, 0
        self.seen = getattr(self, "seen", None) or self.picked()  # read once a pass: run() comes back for the pick after a waiting one
        for at, i, ev in self.seen:
            n = i["number"]
            if chosen or n in waits:
                rows.append(pick_order.row(at, i, "queued" if chosen else "waiting"))
                continue
            try:
                why, found, m = pick_order.verdict(at, i, self.held(i, ev), lambda: self.marker(n),
                                                   lambda m: (self.pr(f"orch/{m['feature']}/integration", m["story_pr"]) or {}).get("state") == "MERGED",
                                                   lambda: self.card_guarded(i))
            except Held:
                if not survey:  # run() holds the story; the rail must not keep an older pass's next for it
                    self.journal.write("up_next", repo=self.plat.repo, picks=rows + [pick_order.row(at, i, "held")])
                    raise
                why, found, m = "held", None, {}  # a tampered marker: a survey only says so and goes on
            nexts += why == "next"
            rows.append(pick_order.row(at, i, "queued" if why == "next" and nexts > 1 else why))  # a survey: valid, behind the first
            if why in ("held", "stopped", "done"):
                self.journal.write("organize_skip", issue=n, why=why)  # guarded: card_guarded journals its own, with the paths
            if why == "done":
                f = m["feature"]  # the cleanup the bot may not do (o13: it never closes or deletes) goes to the agent with the maintainer's login
                left = f"orch/{f}/integration" + (f" and orch/{f}/spec" if m.get("spec_pr") else "")
                print(f"story #{n}: done (story PR #{m['story_pr']} merged); next: with the maintainer's login, close the card and delete {left}; "
                      "the bot never closes or deletes (docs/run-the-factory.md, After a run)")
            if why == "next" and not survey:
                chosen = Story(at, i, ev, found, m)
        # shortcut: every pass journals, so on a schedule idle passes fill board_model.MAX_FILES; trim them with the schedule story
        self.journal.write("up_next", repo=self.plat.repo, picks=rows)
        return chosen

    def named(self, n):
        """[(obj, key, PR)]: the bot's spec PRs and story PRs whose marker names issue n."""
        # shortcut: reads the newest 1000 PRs, upgrade when a story's PRs can fall out of that window
        rows = self.plat.prs("number,state,author,body", "--limit", "1000")
        return [(o, k, p) for p in rows if self.ours(p) for o, k, i in NAMES.findall(p.get("body") or "") if i == str(n)]

    def at_main(self, f):
        """preconditions() of feature f at the default branch's tip, read in a detached worktree of the owned clone."""
        with self.main_tree() as (wt, _):
            return core.preconditions(wt, f)

    def feature(self, s):
        """The marker's feature (frozen), else the one a maintainer's `Spec:` line names, frozen into the marker on this first read."""
        if s.m.get("feature"):  # guard: ORCH_SELFTEST_ONLY=o30
            return s.m["feature"]
        line = pick_order.SPEC_LINE.search(s.issue.get("body") or "")
        if not line:
            return None
        author = s.issue.get("user") or {}
        if not self.human({"actor": author}):  # guard: ORCH_SELFTEST_ONLY=o30
            self.journal.write("spec_line_ignored", issue=s.n, author=author.get("login"))
            return None
        fails = self.at_main(line[1])
        if fails:
            raise Held(s.n, f"Spec: {line[1]}: " + "; ".join(fails), "decision", f"fix the Spec: line or that feature on the default branch, {RELEASE}",
                       cause=escalation.SPEC)
        s.m["feature"] = line[1]
        self.save(s)  # frozen now: a hold or a failure later in this run must not lose it
        return line[1]

    def stage(self, s):
        """(stage, next step), design.md's stage table; held, stopped and done stories were skipped by choose(). An unapproved spec PR
        answers before the rows that read the integration tip, so a spec merged by anyone else never counts as a feature."""
        prs = self.named(s.n) if s.found is None or not s.m.get("feature") else []
        if s.found is None and prs:  # guard: ORCH_SELFTEST_ONLY=o30
            raise Held(s.n, "the story marker is gone while a bot PR names this issue", "tripwire", f"close those PRs or ask for a diagnosis, {RELEASE}")
        f = self.feature(s)
        mine = next(((k, p) for o, k, p in prs if o == "spec" and p.get("state") == "OPEN" and core.FEATURE.fullmatch(k)), None)
        if not f and mine:  # the spec PR opened but the marker write failed: that PR is the story's, and no second one opens
            f, s.m["spec_pr"] = mine[0], str(mine[1]["number"])
            s.m["feature"] = f
        if s.m.get("spec_pr"):
            return self.approval(s, f) or self.tip_stage(s, f)
        if not f:
            return "spec", "the spec station writes the spec"
        return self.tip_stage(s, f)

    def tip_stage(self, s, f):
        """after_tasks (close, final, review), decision, bar-merge or tasks, from tasks.md at the integration tip."""
        items, merged = core.task_items(self.tip(s, f)[2]), {n for n, _ in self.merged(f)}  # v490: merged counts as done
        last = story_task(items)
        if items and all(t or n in merged for n, t, _ in items if n != last):
            return self.after_tasks(s, f)
        dec = next((n for n, t, item in items if not t and "DECISION" in item), None)
        if dec is not None:
            return "decision", f"waiting: decision task {dec}"
        if p := self.waiting(f):
            return "bar-merge", f"bar-merge: #{p['number']} feature={f}"
        return "tasks", "the task loop runs the next ready task"

    def save(self, s):
        """The story marker: written on first read and whenever a field changes; never in a dry run."""
        was = dict(FIELD.findall(s.found["body"])) if s.found else None
        if self.dry or was == s.m:  # guard: ORCH_SELFTEST_ONLY=o30
            return
        text = "Story marker: specter's organizer keeps this story's state here, in this one comment.\n\n" + "".join(f"- {k}: {v}\n" for k, v in s.m.items())
        self.plat.post_comment(s.n, "story", f"key={s.n}", text, s.found)
        s.found = self.plat.find_comment(s.n, "story", f"key={s.n}")  # the next save edits this one in place

    def spec_step(self, s):
        """The spec station (task 2): the spec PR, then the marker names the feature and the PR. A station Halt holds the story at its
        kind's rung (a containment failure: maintainer; spec_lint after the fix: board); a STOP stops."""
        from spec_station import AllGuarded, SpecRun
        try:
            f, num = SpecRun(self.cfg, self.plat, self.journal, s.n).run(s.issue)
        except AllGuarded as g:  # every task is by hand: nothing was pushed (REQ-V260-04)
            s.m["stopped"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")  # a pick newer than this restarts the story
            self.save(s)
            key = f"key={s.n}-guarded"
            text = ("The spec's tasks all edit guarded paths, so the factory cannot build any of them and no spec PR was opened:\n\n"
                    + "\n".join(f"- {screened(line)}" for line in g.lines)
                    + "\n\nDeliver the work by hand, or change the card so its tasks are outside the guarded paths, then pick it again.")
            self.plat.post_comment(s.n, "organize", key, text, self.plat.find_comment(s.n, "organize", key))
            return "stopped", "pick the issue again after changing the card"
        except Halt as h:
            if h.code == 3:
                self.budget(s, "")  # stopped at a limit: say so on the issue
                raise Stop(h.reason)
            raise Held(s.n, f"spec station: {h.reason}", h.kind, f"read the planner's dispatch files in the run's evidence, {RELEASE}", cause=h.cause)
        s.m.update(feature=f, spec_pr=str(num))
        self.save(s)
        return "spec-review", "waiting: spec approval"

    def hold(self, h, stage=None, f=None):
        """specter:escalated on the picked issue and one comment (edited in place): the reason, the cause, the rung and the one next action.
        [REQ-V280-03] A manager-rung hold asks its seat first; only its posted release leaves the story unlabelled (exit 0, the next run
        reruns the stage). [REQ-V280-04] A factory defect asks no seat and is filed as its own issue. The exit: 1 held, 0 released."""
        reason = escalation.clean(h.reason, escalation.REASON_CAP)
        held = {"issue": h.n, "reason": reason, "rung": h.rung, "cause": h.cause}  # the reason in full: the journal stays local
        out = pr_text(reason)  # a reason can quote a path, git or gh output an agent steered: screened, then fenced, before anyone reads it
        none = "withheld: kit/scripts/scan_text.py did not load; the reason is in the organizer's journal"
        reason = tilde(out[0], os.environ.get("HOME", "")) if out else none  # posted text never names the operator's home
        if out and out[1]:  # guard: ORCH_SELFTEST_ONLY=o31
            reason += "\n(lines the injection scanner flags are withheld; the full reason is in the organizer's journal)"
        print(f"story #{h.n}: stage held; next: {h.action} (rung {h.rung}): " + " ".join(reason.split()))
        if self.dry:  # guard: ORCH_SELFTEST_ONLY=o30
            self.journal.write("organize_held", **held)
            return 1
        self.plat.issue = h.n
        call, routed, released, logged = None, {}, False, False
        try:
            if h.seat and h.rung in SEATS and h.cause != escalation.FACTORY and self.cfg.get("runtime") == "container":
                call, routed = self.ask(h, stage, f)
            self.journal.write("organize_held", **{**held, "rung": routed.get("at", h.rung)})  # where the seat routed it (#701)
            logged = True
            released = call == "release" and self.released(h, stage, reason, routed["decision"])
        finally:
            if not logged:  # a kill (SystemExit) during the seat: the hold stands at the kind's rung
                self.journal.write("organize_held", **held)
            if not released:
                self.plat.add_label(h.n, ESCALATED)  # fail closed: a story is held unless a release was posted, even if the comment fails
        if released:
            return 0
        at = routed.get("at", h.rung)
        rung = escalation.RUNG.format(at, escalation.SEAT if at == BOARD else "")
        note = f"{routed['note']}\n" if routed.get("note") else ""  # the seat's fixed note, then its quoted record: route.Route.route's shape
        text = f"Story held:\n\n{escalation._fence(reason)}\n\n- cause: {h.cause}\n{rung}\n{note}- next: {h.action}"
        text = tilde("\n".join([text] + routed.get("decision", [])), os.environ.get("HOME", ""))
        key = f"key={h.n}"
        self.plat.post_comment(h.n, "organize", key, text, self.plat.find_comment(h.n, "organize", key))
        if h.cause == escalation.FACTORY:  # one issue per defect; the story's own label holds the story
            key = f"story={h.n} stage={stage} journal={self.journal.path.stem}"
            if not self.plat.find_issue(None, "defect", key):
                self.plat.create_issue(f"factory defect: story #{h.n} ({stage})", f"Filed from story #{h.n}:\n\n{text}", FOLLOW_UP, "defect", key)
        return 1

    def ask(self, h, stage, f):
        """The story seat's (call, route.Route.route's keyword arguments); any failure, setup's included, holds at h's rung."""
        from spec_station import StorySeat
        try:
            return StorySeat(self.cfg, self.plat, self.journal, h.n, f).ask(h, stage)
        except Exception as e:  # noqa: BLE001 - fail closed: a seat that cannot run leaves the story held, never released
            self.journal.write("manager_failed", seat=SEATS[h.rung], kind=getattr(e, "kind", None) or type(e).__name__, reason=str(e)[:200])
            return None, {"at": h.rung, "note": NOTE_FAILED, "decision": []}

    def released(self, h, stage, reason, decision):
        """True once the seat's release is one bot comment on the story issue and journaled story_released; a failed post holds it."""
        key = f"key={h.n}-released-{stage}"
        text = (f"Story stage {stage} released by the {SEATS[h.rung]} seat: the next run reruns the stage, once.\n\n{escalation._fence(reason)}"
                f"\n\n- cause: {h.cause}\n" + "\n".join(decision))
        try:
            self.plat.post_comment(h.n, "organize", key, tilde(text, os.environ.get("HOME", "")), self.plat.find_comment(h.n, "organize", key))
        except Stop:
            raise
        except Exception as e:  # noqa: BLE001 - a release that is not on the platform did not happen: the story is held
            self.journal.write("release_failed", error=f"{type(e).__name__}: {str(e)[:200]}")
            return False
        self.journal.write("story_released", repo=self.plat.repo, issue=h.n, stage=stage, seat=SEATS[h.rung])
        print(f"story #{h.n}: stage {stage} released by the {SEATS[h.rung]} seat; the next run reruns it")
        return True

    def survey(self):
        """REQ-V390-02: every pick's verdict journaled as up_next for the board; no stage, no comment, no label (a dry run)."""
        self.choose(survey=True)
        print("organize: pick order journaled (up_next)")
        return 0

    def run(self):
        miss = self.plat.missing_labels((self.cfg.get("pick_label", PICK), *LABELS[1:]))
        if miss:
            print("organize: missing labels; create them:", *[f"  gh label create {n} --repo {self.plat.repo}" for n in miss], sep="\n")
            return 2
        if not self.dry:  # guard: ORCH_SELFTEST_ONLY=o30
            try:  # the floor, before any pick: a refusal writes nothing and exits 2 (REQ-V260-01)
                self.preflight()
            except Refuse as r:
                self.journal.write("preflight_refused", what=r.what, fix=r.fix)
                print(f"preflight: {r.what}; fix: {r.fix}")
                return 2
        waits, usd, on = [], self.cfg.get("story_usd", 15), None
        try:
            while on is None:  # a story that only waits on the maintainer keeps no pick behind it queued: the pass takes the next one
                s = st = None
                s = self.choose(waits=waits)
                if s is None:
                    return print(f"organize: no story to carry ({'the rest waits' if waits else 'nothing picked, or each pick is held, stopped or done'})") or 0
                self.plat.issue = s.n  # the stop label is read on the picked issue
                self.cfg["story_usd"] = usd + spend.more(s.ev, s.at, self.human) * self.cfg.get("more_usd", 3)
                self.plat.check()
                st, step = self.stage(s)
                self.save(s)
                self.journal.write("organize_stage", issue=s.n, repo=self.plat.repo, stage=st, step=step, feature=s.m.get("feature"), dry_run=self.dry)
                print(f"story #{s.n}: stage {st}; next: {step}")
                on = None if st == "stopped" or step.startswith("waiting:") and st in ("spec-review", "decision", "review") else 0
                waits += [s.n] * (on is None)
                if self.dry:
                    continue
                if st in ("tasks", "bar-merge", "decision", "close"):
                    self.story_pr(s, s.m["feature"])
                if st == "stopped":
                    key = f"key={s.n}-stopped"
                    self.plat.post_comment(s.n, "organize", key, "Spec PR closed unmerged: story stopped; pick again to restart (at the spec step).",
                                           self.plat.find_comment(s.n, "organize", key))
                elif st == "decision":
                    key = f"key={s.n}-decision"
                    text = (f"Waiting on {step[len('waiting: '):]}: a maintainer ticks it by a commit or PR into orch/{s.m['feature']}/integration "
                            f"(v200's rule); the next run goes on.\n\n{escalation.RUNG.format(BOARD, escalation.SEAT)}")
                    self.plat.post_comment(s.n, "organize", key, text, self.plat.find_comment(s.n, "organize", key))
                elif st == "bar-merge":  # v490: the order gate prints the line; with no waiting PR passed, the task loop goes on
                    return self.bar_merge(s, s.m["feature"]) or self.run_tasks(s, s.m["feature"])
                elif st in ("tasks", "final"):  # final: v510, between close and review
                    return (self.run_tasks if st == "tasks" else self.final)(s, s.m["feature"])
                elif st == "close":
                    self.close(s, s.m["feature"])
                elif st == "review":
                    self.story_end(s, s.m["feature"])  # a no-op once the marker's cleaned is the tip (REQ-V260-08)
                elif st in ("spec", "spec-revise"):
                    self.budget(s, "")
                    st, step = self.spec_step(s) if st == "spec" else self.revise_step(s)
                    self.journal.write("organize_stage", issue=s.n, repo=self.plat.repo, stage=st, step=step, feature=s.m.get("feature"), dry_run=False)
                    print(f"story #{s.n}: stage {st}; next: {step}")
        except Held as h:
            return self.hold(h, st, s and s.m.get("feature"))
        return on

def main(argv=None):
    core._term_to_exit()  # a polite kill unwinds: the task child is stopped (TaskLoop.child) and plat.close() removes the temp dir
    p = argparse.ArgumentParser(prog="organize.py", description=__doc__)
    p.add_argument("--config", type=Path, default=core.STATE / "config.json")
    p.add_argument("--sandbox", type=Path, required=True, help="the checkout the story's tasks run in (the task loop, v210 task 3)")
    p.add_argument("--dry-run", action="store_true", help="print the stage and the next step; write nothing to the platform or the remote")
    p.add_argument("--survey", action="store_true", help="journal every pick's verdict (up_next, for the board) and carry none; writes nothing")
    args = p.parse_args(argv)
    cfg = core.load_config(args.config, token=not (args.dry_run or args.survey))  # neither dispatches an agent (REQ-V390-05)
    org = json.loads(Path(cfg["path"]).read_text()).get("organize")
    cfg["status_issue"] = org.get("status_issue") if isinstance(org, dict) else None  # where story_end posts its digest (v260)
    if cfg["status_issue"] is not None and (type(cfg["status_issue"]) is not int or cfg["status_issue"] < 1):
        print("config: organize.status_issue must be an issue number", file=sys.stderr)
        return 2
    sandbox = args.sandbox.resolve()
    why = lock(f"organize-{repo_key(sandbox)}", f"the organizer of {sandbox}")[1]  # not the sandbox lock: its task children take that
    if why:
        print(f"organize: {why}", file=sys.stderr)
        return 2
    journal = core.Journal(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + f"-{os.getpid()}")
    try:
        plat = Platform(cfg, None, journal)  # refuses a config without a platform section or runtime container
    except PlatformError as e:
        print(f"platform: {e}", file=sys.stderr)
        return 2
    try:
        org = Organizer(plat, journal, args.dry_run or args.survey, cfg, sandbox)
        return org.survey() if args.survey else org.run()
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
