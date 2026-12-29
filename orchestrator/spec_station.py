"""The spec station (v210 task 2): one planner dispatch writes exactly one new feature folder from the picked card. Containment is
scripted and runs after every dispatch (the lint fix included); spec_lint runs last, with one fix dispatch; then the spec PR goes
into orch/<f>/integration. The worktrees are detached at the default branch's tip in the platform's own clone (Platform.owned), so
no sandbox checkout is read or moved. organize.py calls it at the stage `spec`."""
import sys
sys.dont_write_bytecode = True
import json
import os
import re
import stat
from pathlib import Path

import egress
import escalation
from dispatch import Dispatch
from halt import Halt
from platform_gh import PlatformError
from prepare import run_setup
from publish import Publish
from record import Record, pr_text
from route import NOTE_STAGE_ONCE, Route
from core import FEATURE, STATE, _git, task_items, touches
from task import TaskRun
from task_loop import story_task
from workspace import Workspace, _cleanup, _manifest, box_refused, named

FILES = ("design.md", "requirements.md", "tasks.md")  # in git's order
FIX_HEAD = "## Fix: spec_lint failed"  # opens the fix dispatch's block; fakes/specwrite.py keys its second answer on it
RULES = re.compile(r"^Rules for the spec\..*?(?=\n\nThen write your report)", re.S | re.M)  # prompts/spec.md's rules block, which spec-revise carries too
SECTION = "<!-- story:section1 -->"  # around the section 1 draft in the spec PR body: the story PR (task 4) copies what lies between


def unbuildable(tasks_md, design_md, f):
    """[REQ-V280-07] One line per buildable task (buildable) the factory cannot run: its design.md has no Touches
    bullet (#654), or the bullet names only tasks.md, which the orchestrator ticks (#661)."""
    lines = []
    for n in buildable(tasks_md):
        t = touches(design_md, n)
        if t is None:
            lines.append(f'task {n}: no "- **Touches:**" bullet under "### Task {n}" in design.md')
        elif not set(re.findall(r"`([^`]+)`", t)) - {f".specs/features/{f}/tasks.md", "tasks.md"}:
            lines.append(f"task {n}: Touches name only tasks.md, which the orchestrator ticks")
    return lines


def buildable(tasks_md):
    """The numbers of the buildable tasks in tasks_md: neither the story-PR task nor a decision task."""
    items = task_items(tasks_md)
    last = story_task(items)
    return [n for n, _, item in items if n != last and "DECISION" not in item]


def by_hand(tasks_md, design_md, guarded, held=lambda paths: [], refuses=()):
    """(lines, buildable task count, by-hand task count): one line per buildable task that names a guarded path, its paths those
    workspace.named reads (#754, #882); guarded is Workspace.guarded, held Workspace.held. [REQ-V450-05] A word counts only when
    it is held: a hard path inside a command is most often the gate script the task runs, so only a hard whole span is by-hand.
    #894: a Touches path the box never writes (refuses: the config's box_refuses; prepare.box_paths halts on the same ones) makes
    the task by-hand, whatever the guard says of it."""
    want = {n: (named(tasks_md, design_md, n, words=False), named(tasks_md, design_md, n)) for n in buildable(tasks_md)}
    every = sorted({p for _, ps in want.values() for p in ps})  # every token: a symbol is never a guard hit
    hits = set(guarded(every)) if every else set()
    soft, lines, hand = set(held(sorted(hits))) if hits else set(), [], 0
    for n, (spans, ps) in sorted(want.items()):
        mine, hard = [p for p in ps if p in soft or (p in hits and p in spans)], any(p in hits and p not in soft for p in spans)
        box = [p for p in re.findall(r"`([^`]+)`", touches(design_md, n) or "") if box_refused([p], extra=refuses)]
        hand += hard or bool(box)
        lines += [f"Task {n} touches {', '.join(mine)}: " + ("a by-hand task (the factory halts it on those paths)" if hard or not set(mine) <= soft
                  else "the factory builds it, and its PR waits for the maintainer's review")] if mine and (hard or not box) else []
        box = [p for p in box if not (hard and p in mine)]  # a hard guarded path's own line already says by-hand
        lines += [f"Task {n} touches {', '.join(box)}: a by-hand task (the box refuses those paths)"] if box else []
    return lines, len(want), hand

class AllGuarded(Exception):
    """Every buildable task of the new spec edits a guarded path: nothing was pushed. `lines` name each task and its paths."""
    def __init__(self, lines):
        super().__init__("; ".join(lines))
        self.lines = lines


class SpecRun(Workspace, Dispatch):
    """One spec run's state. Borrowed as they are: the evidence copy, the post screen, the leak check and the bot's commit identity."""
    keep, body, tripwire, commit_ident = Record.keep, Record.body, Publish.tripwire, TaskRun.commit_ident

    def __init__(self, cfg, plat, journal, n):
        self.cfg, self.plat, self.journal, self.n = {**cfg, "max_dispatches": 2}, plat, journal, n  # the write and one lint fix
        self.feature, self.sandbox = "spec", plat.owned()  # feature names files only
        self.work, self.runs = STATE / "work" / journal.path.stem, STATE / "runs" / journal.path.stem
        self.base_wt, self.task_wt, self.reports, self.outbox = self.work / "base", self.work / "task", self.work / "reports", self.work / "outbox"
        self.templates = {t: (Path(__file__).parent / "prompts" / f"{t}.md").read_text() for t in ("spec", "spec-revise")}
        self.adm, self.inv, self.base, self.head, self.egress = {}, None, None, None, None
        self.dispatches, self.round, self.cost, self.reported = 0, 0, 0.0, 0
        self.ident = self.commit_ident()

    def spec(self):  # no feature exists yet: the prompt carries the playbooks instead
        return ""

    def task_line(self):
        return ""

    def touched_paths(self):
        return []

    def run(self, issue):
        """(feature, spec PR number); Halt otherwise (code 3: STOP). The work dir is kept on a Halt, as the evidence."""
        try:
            self.egress = egress.start(self.cfg, self.journal.path.stem, self.reports)  # before any dispatch: a box has no network without it
            self.setup()
            f, sec = self.write(issue)
            self.commit(f"docs(specs): {f}, the spec for #{self.n}", self.ident)
            self.tripwire()
            num = self.open_pr(f, sec, self.guard_check(f))
        finally:
            if self.egress:
                self.egress.stop(self.journal)
            self.keep()
        _cleanup(self.sandbox, self.work)
        return f, num

    def guard_check(self, f):
        """[REQ-V260-04] The guarded-path lines for the spec PR; AllGuarded when every buildable task is by-hand ([REQ-V450-05]; before any push)."""
        dirp = self.task_wt / ".specs/features" / f
        lines, buildable, hand = by_hand((dirp / "tasks.md").read_text(), (dirp / "design.md").read_text(), self.guarded,
                                         lambda paths: self.held(paths, self.cfg["runtime"]), self.cfg.get("box_refuses", ()))
        if hand and hand == buildable:  # guard: ORCH_SELFTEST_ONLY=o31
            self.journal.write("spec_guarded", feature=f, tasks=len(lines))
            raise AllGuarded(lines)
        return lines

    def trunk(self):
        """The commit base starts at: the default branch's tip (final_run.py: where the story left it)."""
        return self.plat.fetch("HEAD")

    def setup(self, at=None):
        """The default branch's tip fetched into the platform's clone, two worktrees detached at it, the invariants recorded. at: the
        task worktree starts there instead (a revision: the spec branch's head)."""
        self.base = self.trunk()
        if not self.base:
            raise Halt(1, "the platform remote has no default branch", kind="infra")
        self.journal.write("run_setup", **run_setup(self.cfg))
        self.outbox.mkdir(parents=True)
        self.reports.mkdir(parents=True, exist_ok=True)  # egress.start made it
        for wt, sha in ((self.base_wt, self.base), (self.task_wt, at or self.base)):
            r = _git(self.sandbox, "worktree", "add", "--detach", str(wt), sha)
            adm = self.adm[wt.name] = _git(wt, "rev-parse", "--absolute-git-dir").stdout.strip() if not r.returncode else ""
            if not adm or _git(wt, "rev-parse", "HEAD", adm=adm).stdout.strip() != sha:
                raise Halt(1, f"cannot create a worktree at the base: {r.stderr.strip()}", kind="infra")
        self.head = at or self.base
        self.inv = {"gitdir": self.gitstate(), "refs": _git(self.sandbox, "for-each-ref").stdout,
                    "sandbox": _git(self.sandbox, "status", "--porcelain", "--ignored").stdout, "base": _manifest(self.base_wt),
                    "taskgit": self.taskgit(), "work": sorted(p.name for p in self.work.iterdir())}

    def write(self, issue):
        """(feature, section 1 lines) after the write dispatch, or after one fix dispatch when spec_lint FAILs on the first draft."""
        text = f"{issue.get('title') or ''}\n\n{issue.get('body') or ''}".replace("\r\n", "\n")
        fields = {"issue": escalation._fence(pr_text(text)[0]), "fix": "", "base": self.base[:12],  # base: no git in the box (#779)
                  "goal": self.at_base(".specs/kit/playbooks/goal.md"), "newfeature": self.at_base(".specs/kit/playbooks/new-feature.md")}
        f, report = self.draft("spec", fields, self.accept)
        return f, escalation.section(report, "Final PR section 1")

    def draft(self, template, fields, accept):
        """(feature, the planner's report): a dispatch of template, contained by accept, then spec_lint; one fix dispatch when it FAILs."""
        for i in (1, 2):
            report = self.dispatch("planner", template, f"{template}-{i}", self.task_wt, **fields)
            f = accept()
            r = self.kit("spec_lint.py", "--specs", str(self.task_wt / ".specs"), f)  # the base's linter on the draft
            if r is None:
                raise Halt(1, ".specs/kit/scripts/spec_lint.py is missing at the default branch's tip", kind="decision", cause=escalation.ENVIRONMENT)
            d = self.task_wt / ".specs/features" / f
            bad = unbuildable((d / "tasks.md").read_text(), (d / "design.md").read_text(), f)  # a spec_lint FAIL too
            if r.returncode == 0 and not bad:
                return f, report
            self.journal.write("spec_lint", dispatch=i, rc=r.returncode or 1)
            if i == 2:  # guard: ORCH_SELFTEST_ONLY=o31
                raise Halt(1, "spec_lint still FAILs after one fix dispatch (its output is in the run's evidence)", kind="decision", cause=escalation.SPEC)
            out = r.stdout + r.stderr + "".join(f"FAIL {line}\n" for line in bad)
            (self.reports / "spec_lint.out").write_text(out)
            fields["fix"] = (f"{FIX_HEAD}\n\nYour draft is still in place. spec_lint printed the output below. Fix the spec in the same folder "
                             "(every rule above still holds), then write the report again in full.\n\n"
                             + escalation._fence(escalation.clean(out)[-4000:]))

    def changes(self):
        """The task worktree's `git status` entries after a dispatch; Halt on a planted nested repository or a moved worktree."""
        nested = self.nested_repos()  # before any git call could recurse into one
        if nested:  # guard: ORCH_SELFTEST_ONLY=o31
            raise Halt(1, f"the planner planted {len(nested)} nested repositor(ies) in the spec worktree: " + ", ".join(nested[:3]),
                       kind="tripwire")  # the paths are the planner's: hold() screens and fences them before they are posted
        self.verify("planner")
        return [e for e in self.git("status", "--porcelain", "-z", "--untracked-files=all", "--ignored").split("\0") if e]

    def accept(self):
        """[REQ-V210-04] The feature, when the change from the base is exactly the three files of one new `.specs/features/<f>/`:
        regular files, <f> kebab-case, absent at the base, no orch/<f>/ branch on the remote. Anything else halts as a tripwire
        (rung maintainer), naming no agent-written path in the reason: the paths go to the journal only."""
        changes = self.changes()
        new = sorted(e[3:] for e in changes if e.startswith("?? "))
        f = new[0].split("/")[2] if new and new[0].count("/") == 3 else ""
        if len(changes) != 3 or new != [f".specs/features/{f}/{n}" for n in FILES] or not FEATURE.fullmatch(f):  # guard: ORCH_SELFTEST_ONLY=o31
            self.journal.write("spec_rejected", changes=changes[:20])
            raise Halt(1, f"the planner changed {len(changes)} path(s), not exactly the three files of one new feature folder", kind="tripwire")
        if any(not stat.S_ISREG(os.lstat(self.task_wt / p).st_mode) for p in new):  # guard: ORCH_SELFTEST_ONLY=o31
            raise Halt(1, "a spec file the planner wrote is not a regular file", kind="tripwire")
        self.journal.write("spec_written", feature=f)
        if _git(self.sandbox, "cat-file", "-e", f"{self.base}:.specs/features/{f}").returncode == 0:  # guard: ORCH_SELFTEST_ONLY=o31
            raise Halt(1, "the planner wrote into a feature folder the default branch already has", kind="tripwire")
        if self.plat.heads(f"refs/heads/orch/{f}/"):  # guard: ORCH_SELFTEST_ONLY=o31
            raise Halt(1, "the remote already has an orch/<feature>/ branch for the planner's feature name", kind="tripwire")
        return f

    def accept_revision(self, f):
        """[REQ-V350-02] f, when the change from the spec branch's head is a non-empty edit of the three files of `.specs/features/<f>/` (` M`
        or `M ` only, so a file turned into a symlink is no edit): a new, deleted, renamed or other path halts as a tripwire (journal only)."""
        changes, want = self.changes(), {f".specs/features/{f}/{n}" for n in FILES}
        if not changes or any(e[:2] not in (" M", "M ") or e[3:] not in want for e in changes):  # guard: ORCH_SELFTEST_ONLY=o31l
            self.journal.write("spec_rejected", changes=changes[:20])
            raise Halt(1, f"the planner's revision changed {len(changes)} path(s), not an edit of the spec's own files", kind="tripwire")
        return f

    def revise(self, f, review):
        """[REQ-V350-02] [REQ-V350-03] (the changed files, the planner's report): one revise dispatch (the lint fix included) on the
        spec branch's head, one commit on top, pushed without force. review: the maintainer's words, screened and fenced. Halt otherwise."""
        spec = f"orch/{f}/spec"
        try:
            self.egress = egress.start(self.cfg, self.journal.path.stem, self.reports)
            head = self.plat.fetch(f"refs/heads/{spec}")
            if not head:
                raise Halt(1, f"the remote has no {spec} branch to revise", kind="infra")
            self.setup(head)
            base = _git(self.sandbox, "merge-base", self.base, head).stdout.strip() or head  # where the spec began on the default branch (#779)
            fields = {"feature": f, "rules": RULES.search(self.templates["spec"])[0], "review": review, "fix": "", "base": base[:12]}
            _, report = self.draft("spec-revise", fields, lambda: self.accept_revision(f))
            self.commit(f"docs(specs): {f}, revised after a review of #{self.n}", self.ident)
            self.tripwire()
            self.guard_check(f)  # AllGuarded before the push
            files = self.git("diff", "--name-only", f"{head}..{self.head}").split()
            r = _git(self.sandbox, "branch", "-f", spec, self.head)
            if r.returncode:
                raise Halt(1, f"git branch {spec} failed: {r.stderr.strip()}", kind="infra")
            self.plat.push(self.sandbox, spec)  # no force: a spec branch that moved meanwhile is refused
        except PlatformError as e:
            raise Halt(1, str(e), kind="infra")
        finally:
            if self.egress:
                self.egress.stop(self.journal)
            self.keep()
        _cleanup(self.sandbox, self.work)
        return files, report

    def announce(self, num, f, n, link, files, report):
        """One comment on the spec PR (the changed files, the review's link, the planner's What changed) and, when the report has one,
        the PR body's section 1 replaced. Halt infra on a platform failure: the commit is already pushed."""
        what = escalation.section(report, "What changed")
        text = (f"Revised the spec after [this review]({link}): " + ", ".join(f"`{x.rsplit('/', 1)[-1]}`" for x in files) + ".\n\n"
                + ("\n".join(f"> {line}" for line in what) if what else "The planner's report has no What changed section."))
        key = f"key={f} revision={n}"
        sec = escalation.section(report, "Final PR section 1")
        try:
            self.plat.post_comment(num, "spec-revise", key, self.body(text), self.plat.find_comment(num, "spec-revise", key))
            prs = self.plat.prs("number,body", "--head", f"orch/{f}/spec") if sec else []  # a fork's PR may share the branch name
            parts = next((p.get("body") or "" for p in prs if str(p["number"]) == str(num)), "").replace("\r\n", "\n").split(SECTION)
            if len(parts) == 3:  # exactly one section 1 pair; an edited body without it is left as the maintainer wrote it
                file = self.plat.dir / "spec-body.md"
                file.write_text(parts[0] + SECTION + "\n" + self.body("\n".join(sec)) + "\n" + SECTION + parts[2])
                r = self.plat.gh("pr", "edit", str(num), "--body-file", str(file))
                if r.returncode:
                    raise Halt(1, f"gh pr edit failed after the push (exit {r.returncode}): {r.stderr.strip()[-200:]}", kind="infra")
        except PlatformError as e:
            raise Halt(1, str(e), kind="infra")

    def open_pr(self, f, sec, by_hand_lines=()):
        """[REQ-V210-05] orch/<f>/integration at the base when the remote lacks it, orch/<f>/spec at the head, then the spec PR into
        the integration branch, its section 1 draft between SECTION lines: the PR's number."""
        integ, spec = f"orch/{f}/integration", f"orch/{f}/spec"
        try:
            for b, sha in ((integ, self.base), (spec, self.head)):
                r = _git(self.sandbox, "branch", "-f", b, sha)  # in the platform's own clone, which Platform.push sends from
                if r.returncode:
                    raise Halt(1, f"git branch {b} failed: {r.stderr.strip()}", kind="infra")
            if self.plat.remote_sha(f"refs/heads/{integ}") is None:
                self.plat.push(self.sandbox, integ)
            self.plat.push(self.sandbox, spec)
        except PlatformError as e:
            raise Halt(1, str(e), kind="infra")
        draft = "\n".join(sec) if sec else ("The planner's report has no Final PR section 1." if sec == [] else
                                            "Withheld: kit/scripts/scan_text.py flags it or did not load. Read it in the run's evidence.")
        text = (self.body(f"The spec for #{self.n}, written by the planner seat from the picked card: agent text, unverified.\n\n"
                          f"- `.specs/features/{f}/` with `requirements.md`, `design.md` and `tasks.md`\n\n"
                          "## Final PR section 1 (the planner's draft of the definition of done)")
                + f"\n\n{SECTION}\n{self.body(draft)}\n{SECTION}\n\n"  # the lines are screened; the markers are added after the screen
                + self.body("".join(f"- {line}\n" for line in by_hand_lines) + ("\n" if by_hand_lines else "")
                            + "Waiting for the maintainer's merge: merging this PR approves the spec and starts the tasks; closing it "
                            "unmerged stops the story."))
        file = self.plat._body(text, "spec", f"key={f} issue={self.n} head={self.head}")
        r = self.plat.gh("pr", "create", "--head", spec, "--base", integ, "--title", pr_text(f"spec: {f} (#{self.n})")[0], "--body-file", str(file))
        num = re.search(r"/pull/(\d+)$", r.stdout.strip())
        if r.returncode or not num:
            raise Halt(1, f"gh pr create failed after the push (exit {r.returncode}): {r.stderr.strip()[-200:]}", kind="infra")
        self.journal.write("spec_pr_opened", feature=f, issue=self.n, url=r.stdout.strip(), head=self.head)
        return int(num[1])


class StorySeat(SpecRun, Route):
    """[REQ-V280-03] One seat dispatch for a story hold at a manager rung, on the spec station's box, in its own work dir
    `<run>-seat`: setup's fresh outbox never meets a kept spec run, and the cleanup leaves the `gates-<tip>.out` a tip hold names in
    `<run>/`. organize.hold calls ask inside a try: any failure holds the story at its rung."""
    once = NOTE_STAGE_ONCE

    def __init__(self, cfg, plat, journal, n, feature=None):
        super().__init__(cfg, plat, journal, n)
        self.work = journal.root / "work" / f"{journal.path.stem}-seat"
        self.runs = journal.root / "runs" / self.work.name
        self.base_wt, self.task_wt, self.reports, self.outbox = self.work / "base", self.work / "task", self.work / "reports", self.work / "outbox"
        self.review_wt = self.inputs = None  # Dispatch.box reads them
        self.templates = {"manager": (Path(__file__).parent / "prompts" / "manager.md").read_text()}
        self.story, self.stage = feature, None

    def task_line(self):
        return f"story #{self.n}, stage {self.stage}"

    def own(self, h):
        """[REQ-V480-06] A story hold keeps its rung: the build manager convenes a task run's decision halt only."""
        return escalation.rung(h.kind)

    def spec(self):
        """The feature's spec files at the integration tip after the spec stage: the seat's authority is the approved design."""
        sha = self.story and self.stage != "spec" and self.plat.fetch(f"refs/heads/orch/{self.story}/integration")
        if not sha:
            return ""
        base = f".specs/features/{self.story}"
        return "\n".join(f"### {base}/{f}\n{_git(self.sandbox, 'show', f'{sha}:{base}/{f}').stdout}" for f in ("requirements.md", "design.md", "tasks.md"))

    def released_once(self):
        """A seat released this stage of this story before: a local journal's story_released names the repo, the issue and the stage.
        Unlike the task bound, no reset lifts it. shortcut: the release bound reads local journals only, also read the story issue's
        release comments when runs span machines"""
        want = {"event": "story_released", "repo": self.plat.repo, "issue": self.n, "stage": self.stage}
        for p in (self.journal.root / "journal").glob("*.jsonl"):
            try:
                lines = p.read_text(errors="replace").splitlines()
            except OSError:
                continue
            for line in lines:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if isinstance(e, dict) and all(e.get(k) == v for k, v in want.items()):
                    return True
        return False

    def ask(self, h, stage):
        """route.Route.route's (the seat's valid call or None, its at, note and decision) for Held h at stage. A stage released once
        goes to the Board with no box; else the brief is written to the work dir before the one dispatch, and the dir is kept and cleaned."""
        self.stage = stage
        if self.released_once():
            return self.route(h, "")
        try:
            self.egress = egress.start(self.cfg, self.work.name, self.reports)
            self.setup()
            brief = escalation.story_brief(self.n, stage, h)
            (self.work / "escalation.md").write_text(brief)  # before the dispatch, as in a task run: the seat answers what is on disk
            return self.route(h, brief)
        finally:
            if self.egress:
                self.egress.stop(self.journal)
            self.keep()
            _cleanup(self.sandbox, self.work)
