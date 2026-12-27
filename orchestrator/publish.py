"""Station: publish, the branch pushed (a local bare remote, or the platform) and the PR, its plan row and follow-up.
Mixed into TaskRun."""
import sys
sys.dont_write_bytecode = True
import json
import os
import re
import subprocess

from assemble import VERDICT_LINE
import escalation
from halt import Halt
from platform_gh import PlatformError
from record import FOLLOW_UP
from core import BOX_TOKEN, _git, child_env
from workspace import REMOTE_MARK

# Run in an isolated child: the base's pr_body.check (the merge bar's own rules) on the text to post, JSON on stdin.
PR_BODY_CHILD = """
import json, sys
sys.path.insert(0, sys.argv[1])
import pr_body
d = json.load(sys.stdin)
print(json.dumps(pr_body.check(d["body"], d["head"])))
"""


class Publish:
    """Hands the line the PR url and number, and the follow-up issue."""

    def tripwire(self):
        """Nothing leaves in the pushed commits that must not: every commit's patch, not the net diff (a secret removed in a later round
        is still in the history), --text so a `* -diff` line cannot hide a file, no filters."""
        from scan import leak
        diff = self.git("log", "-p", "--format=", "--text", "--no-ext-diff", "--no-textconv", f"{self.base}..{self.head}", errors="replace")
        values = {"the box token": os.environ.get(BOX_TOKEN), "the platform token": self.plat.token(), "the home path": os.environ.get("HOME")}
        for role, r in self.cfg["runners"].items():  # whatever a runner is handed is a secret too
            values.update({f"{role}'s {k}": os.environ.get(k) for k in r.get("env_pass", [])})
        what = leak(diff, values)
        if what:  # guard: ORCH_SELFTEST_ONLY=o14
            raise Halt(1, f"the diff holds {what}: nothing was pushed", kind="tripwire")

    def push(self):
        """Branch orch/<feature>/task-<n> into <sandbox>.git, a local bare remote made here if absent. Only that ref goes."""
        if self.plat:
            return self.push_platform()
        self.hold()  # offline: the branch is pushed, then run_task raises the hold
        branch, remote = self.branch, self.check_remote()
        self.verify("before push")
        if not remote.exists():
            r = _git(self.sandbox.parent, "init", "--bare", "-q", str(remote))
            if r.returncode:
                raise Halt(1, f"git init failed: {r.stderr.strip()}", kind="infra")
            try:
                (remote / "description").write_text(REMOTE_MARK + "\n")
            except OSError as e:
                raise Halt(1, f"cannot mark {remote}: {e}", kind="infra")
        # receive-pack runs the remote's hooks whatever the client's hooksPath says: the flag turns them off there
        refspec = f"refs/heads/{branch}:refs/heads/{branch}"
        for args in (("branch", branch, self.head), ("push", "-q", "--no-follow-tags", "--receive-pack=git -c core.hooksPath=/dev/null receive-pack", str(remote), refspec)):
            r = _git(self.sandbox, *args)
            if r.returncode:
                raise Halt(1, f"git {args[0]} failed: {r.stderr.strip()}", kind="infra")
        self.journal.write("pushed", branch=branch, remote=str(remote), head=self.head)

    def push_platform(self):
        """The branch to the platform remote, then the PR from the screened pr.md plus the marker (a draft when not ready)."""
        self.verify("before push")
        self.tripwire()
        if not self.stop:  # before the push: the pushed journal line carries a draft's reason for a rerun
            self.bar_check()
        self.hold()  # after the body check, whose finding keeps its own decision  # guard: ORCH_SELFTEST_ONLY=o16 O16_CASE=h
        r = _git(self.sandbox, "branch", self.branch, self.head)
        try:
            # a refused push earlier left this branch local: it is reset to this head, but one the remote holds is never forced
            if r.returncode and self.plat.remote_sha(f"refs/heads/{self.branch}") is not None:  # guard: ORCH_SELFTEST_ONLY=o17j O17_CASE=q
                raise Halt(1, f"git branch {self.branch} failed: {r.stderr.strip()}", kind="infra")
            if r.returncode:
                r = _git(self.sandbox, "branch", "-f", self.branch, self.head)
            if r.returncode:
                raise Halt(1, f"git branch {self.branch} failed: {r.stderr.strip()}", kind="infra")
            self.create_integration()
            self.plat.push(self.sandbox, self.branch)
        except PlatformError as e:
            raise Halt(1, str(e), kind="infra")
        self.journal.write("pushed", branch=self.branch, repo=self.plat.repo, head=self.head, draft=bool(self.stop), reason=self.stop and self.stop.reason,
                           kind=self.stop and self.stop.kind)
        self.open_pr()

    def create_integration(self):
        """The story's integration branch at this run's base (precheck found the sandbox at the default branch's tip), when the remote has none."""
        if self.plat.remote_sha(f"refs/heads/{self.integration}") is not None:  # guard: ORCH_SELFTEST_ONLY=o24
            return
        # shortcut: integration branches are as open as orch/**; add a ruleset that allows updates only through a merged PR before the
        # factory's first repo beyond specter, or when a direct push to one is found
        r = _git(self.sandbox, "branch", "-f", self.integration, self.base)  # -f: one an earlier run left local; the remote has none
        if r.returncode:
            raise Halt(1, f"git branch {self.integration} failed: {r.stderr.strip()}", kind="infra")
        self.plat.push(self.sandbox, self.integration)
        self.journal.write("integration_created", branch=self.integration, repo=self.plat.repo, head=self.base)

    def post_text(self):
        """The exact text open_pr posts: the kept pr.md through body() (fill markers kept, cut at BODY_MAX), then the marker. A draft
        opens with its reason and loses the verdict and gates lines, so the bar refuses it twice."""
        text = (self.runs / "pr.md").read_text()
        if self.stop and self.stop.kind != escalation.HOLD:  # a hold keeps the ready text: marked ready, it passes the bar
            drop = {VERDICT_LINE, self.gates_line()}
            text = f"**Not ready:** {self.stop.reason}\n\n" + "\n".join(line for line in text.split("\n") if line not in drop)
        return self.body(text, marks=True) + f"\n<!-- specter:bot obj=pr task={self.feature}/{self.n} head={self.head} -->\n"

    def hold(self):
        """[REQ-V450-03] When the trust check passed held paths and nothing else stopped the run: the stop that ends it on the
        maintainer's review, after the push (a draft PR in platform mode, which the organizer holds)."""
        note = (f"the task changed protected paths it names ({', '.join(self.held_paths)}), and the gates ran the task's own copy of "
                "them: read those files' diff before you trust a green gate")
        if self.held_paths and self.stop:  # another stop wins, and its reason still names the held paths
            self.stop = Halt(self.stop.code, f"{self.stop.reason} (also: {note})", kind=self.stop.kind, cause=self.stop.cause)
        if self.held_paths and not self.stop:  # guard: ORCH_SELFTEST_ONLY=o7
            self.stop = Halt(1, f"{note}. Its PR waits for the maintainer's review", kind="maintainer-review", cause=escalation.CORRECT)

    def bar_check(self):
        """The base's pr_body.check(text, head) on the text a ready PR would post, as guarded() runs tiers.py. A finding, or a check
        that cannot run, makes the PR a draft quoting it: a ready PR the bar refuses would sit with no escalation."""
        scripts, r = self.base_wt / ".specs/kit/scripts", None
        env = {**child_env(git=True), "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            r = subprocess.run([sys.executable, "-I", "-B", "-c", PR_BODY_CHILD, str(scripts)], capture_output=True, text=True, cwd=scripts,
                               input=json.dumps({"body": self.post_text(), "head": self.head}), env=env, timeout=60)
            found = json.loads(r.stdout) if r.returncode == 0 else None
        except (OSError, ValueError, subprocess.TimeoutExpired) as e:
            found = [f"the check did not run: {e}"]
        if not (isinstance(found, list) and all(isinstance(f, str) for f in found)):
            found = [f"the check did not run: exit {r.returncode}: " + (r.stderr.strip().splitlines() or ["no output"])[-1][-200:]]
        self.journal.write("pr_body", findings=found[:5])
        if found:  # guard: ORCH_SELFTEST_ONLY=o19 O19_CASE=n
            self.stop = Halt(1, "pr_body: " + found[0][:200], kind="decision", cause=escalation.FACTORY)

    def open_pr(self):
        """The PR from post_text (a draft when self.stop is set); a rerun after a failed create calls this too."""
        file = self.runs / "pr-body.md"
        file.write_text(self.post_text())
        title = self.runs / "pr-title.txt"  # assemble's, kept beside pr.md so a rerun after a failed create reads the same one
        r = self.plat.gh("pr", "create", "--head", self.branch, "--base", self.integration, "--title",
                         title.read_text().strip() if title.exists() else f"orch: {self.feature} task {self.n}", "--body-file", str(file),
                         *(["--draft"] if self.stop else []))
        if r.returncode:
            raise Halt(1, f"gh pr create failed after the push (exit {r.returncode}): {r.stderr.strip()[-200:]}", kind="infra")
        self.pr_url = r.stdout.strip()
        self.journal.write("pr_opened", feature=self.feature, n=self.n, repo=self.plat.repo, branch=self.branch, draft=bool(self.stop), url=self.pr_url)
        self.opened()

    def opened(self):
        """What follows an open PR: its number and the follow-up issue."""
        num = re.search(r"/pull/(\d+)$", self.pr_url)
        if not num:
            raise Halt(1, "gh pr create printed no pull request URL", kind="infra")
        self.pr_number = int(num[1])  # no plan row here (#656 P6): finish's "in review" row names the PR seconds later
        try:
            self.follow = self.follow_up()
        except PlatformError as e:
            raise Halt(1, f"{e} (the PR is open: {self.pr_url})", kind="infra")

    def follow_up(self):
        """One issue per PR from advisories.md (screened like the PR text), linked by a PR comment; the issue's URL, or None."""
        adv = self.runs / "advisories.md"
        if not adv.exists():
            return None
        key, plat = f"task={self.feature}/{self.n} head={self.head}", self.plat
        found = plat.find_issue(FOLLOW_UP, "follow-up", key)
        url = found["html_url"] if found else plat.create_issue(f"follow-up: {self.feature} task {self.n}", self.body(
            f"Advisories from the review of {self.branch} at {self.head}.\n\n" + adv.read_text()), FOLLOW_UP, "follow-up", key)
        if not plat.find_comment(self.pr_number, "follow-up", key):
            plat.post_comment(self.pr_number, "follow-up", key, self.body(f"Follow-up issue for this PR's advisories: {url}"))
        return url

    def finish(self):
        self.soft_row(f"in review: {self.pr_url}" + (f", follow-up {self.follow}" if self.follow else ""))
