"""The recorder every station writes to: the run's first journal line, the kept evidence, and the platform's plan row
and screened post text. Mixed into TaskRun."""
import sys
sys.dont_write_bytecode = True
import os
import re

import escalation
from halt import Halt
from platform_gh import PlatformError
from resume import proc_start
from core import _git
from kitload import kit
from stream import KEEP_MAX, _open_regular
from workspace import _cleanup, lock

NOSCAN = "the injection scanner did not load (kit/scripts/scan_text.py): report withheld"  # REQ-V110-04's fixed reason
FOLLOW_UP, BODY_MAX = "specter:follow-up", 65_000  # BODY_MAX: the platform's 65,536 less the marker


def fill():
    """The PR body's fill markers, kit/scripts/pr_body.py's own: the region of Gates and Review, which the bar reads."""
    pb = kit("pr_body")
    return pb.OPEN, pb.CLOSE


def pr_text(text, marks=False):
    """scan.pr_text, halting as a decision when the scanner does not load: no screen, no PR text. marks: a line that is exactly a
    fill marker is blanked for the scan and put back after (the screen withholds HTML comments); a forged one only unpairs them,
    and pr_body.check refuses unpaired markers."""
    from scan import pr_text as screen
    lines = text.split("\n")
    mark = fill() if marks else ()
    keep = {i for i, line in enumerate(lines) if line in mark}
    out = screen("\n".join("" if i in keep else line for i, line in enumerate(lines)))
    if out is None:
        raise Halt(1, NOSCAN, kind="decision", cause=escalation.ENVIRONMENT)
    from scan import tilde
    text = "\n".join(lines[i] if i in keep else line for i, line in enumerate(out[0].split("\n")))  # the screen keeps the line count
    return tilde(text, os.environ.get("HOME", "")), out[1]  # after the screen: the posted text never names the operator's home


def screened(text, marks=False):
    """What is posted: screened, the home path read ~, cut under the platform's limit. The marker is added after, by the adapter."""
    text = pr_text(text, marks)[0]
    if len(text) <= BODY_MAX:
        return text
    return text[:max(text.rfind("\n", 0, BODY_MAX), 0) or BODY_MAX] + "\n\n[cut: over the platform's body limit]"  # at a line end: never half a table row


PLAN_LINE = re.compile(r"^- (?:task (\d+)|batch): (.*)$", re.M)  # the plan comment's one grammar: a task's row, or the batch line


def plan_comment(plat, feature, rows=None, batch=None):
    """The feature's one plan comment on the plan issue (plat.issue), created if absent, else edited in place: rows ({n: text})
    replace those tasks' rows, batch the `- batch:` line; every other line read back is kept. Held under STATE/locks/
    plan-<feature>.lock from the find to the post, so two lines writing at once lose neither row (v090 task 15). A plain
    function: plan_row calls it, and so will the batch parent. PlatformError when the lock cannot be taken."""
    fd, why = lock(f"plan-{feature}.lock", f"the plan comment of {feature}", wait=True)
    if why:
        raise PlatformError(why)
    try:
        key = f"task={feature}"
        found = plat.find_comment(plat.issue, "plan", key)
        tasks, line = {}, None
        for m in PLAN_LINE.finditer(found["body"] if found else ""):
            if m[1]:
                tasks[int(m[1])] = m[2]
            else:
                line = m[2]
        one = lambda v: re.sub(r"\s*\n\s*", " ", str(v))  # one line each: a newline in a value cannot forge another task's row
        tasks.update({n: one(v) for n, v in (rows or {}).items()})
        line = line if batch is None else one(batch)
        text = "\n".join([f"- task {k}: {tasks[k]}" for k in sorted(tasks)] + ([f"- batch: {line}"] if line is not None else []))
        plat.post_comment(plat.issue, "plan", key, screened(f"### Plan: {feature}\n\n{text}"), found)
    finally:
        os.close(fd)


def _keep(run):
    try:
        run.keep()
    except Exception:  # noqa: BLE001 - the evidence copy must never change the outcome or hide its record
        pass


def _stopped(run, journal, sandbox, reason, clean=True):
    journal.write("stopped", reason=reason, round=run.round)
    _keep(run)
    if clean:  # an escalated run keeps its work dir: escalation.md and the worktrees are the human's brief
        _cleanup(sandbox, run.work)
    print(f"stopped: {reason}")
    return 3


class Record:
    """Journal start, evidence copy, plan row and post bodies."""

    def mark_start(self):
        """The run's first journal line, once. Platform mode writes it in claim(), right after the claim write: a run that escalates after
        that must be one the reconciler sees, or a label removed by anyone would send the next run to a fresh start."""
        if not self.started:
            self.started = True
            self.journal.write("task_start", feature=self.feature, n=self.n, base=_git(self.sandbox, "rev-parse", "HEAD").stdout.strip(),
                               work=str(self.work), repo=self.plat and self.plat.repo,
                               pid=os.getpid(), lstart=proc_start(os.getpid()),  # the start time tells a reused PID from this run (resume rows 11, 12)
                               **({"batch": self.batch} if self.batch is not None else {}))  # `task --batch`: the batch this run is one of

    def keep(self):
        """Each dispatch's prompt, stdout, stderr and report, and the gate outputs, into runs/<id>/dispatch/ (each capped at KEEP_MAX),
        so the evidence outlives the work dir on every outcome. A file that cannot be read safely is skipped. A `.stdout` keeps its
        tail (the last tool calls and the result line), everything else its head.
        shortcut: runs/*/dispatch is never pruned (up to ~50 MB a run), upgrade when runs/ passes a few GB or batches run unattended"""
        dest = self.runs / "dispatch"
        files = [(p, p.name) for p in sorted(self.reports.glob("*"))]
        files += [(d / "report.md", f"{d.name}.report.md") for d in sorted(self.outbox.glob("*")) if not d.is_symlink()]
        for src, name in files:
            try:
                with _open_regular(src) as f:
                    size = os.fstat(f.fileno()).st_size
                    if name.endswith(".stdout") and size > KEEP_MAX:
                        f.seek(size - KEEP_MAX)
                        body = f"[specter-run: cut, kept the last {KEEP_MAX} bytes]\n".encode() + f.read(KEEP_MAX)
                    else:
                        body = f.read(KEEP_MAX + 1)
                        body = body[:KEEP_MAX] + (f"\n[specter-run: cut at {KEEP_MAX} bytes]\n".encode() if len(body) > KEEP_MAX else b"")
                dest.mkdir(parents=True, exist_ok=True)
                (dest / name).write_bytes(body)
            except OSError:
                continue

    def body(self, text, marks=False):
        return screened(text, marks)

    def plan_row(self, state):
        """This task's row in the feature's one plan comment on the plan issue (the claim). The issue's body is never touched."""
        plan_comment(self.plat, self.feature, rows={self.n: f"{state}{self.reset_note} (run {self.journal.path.stem})"})  # a reset run says so (row 12a)

    def soft_row(self, state):
        """plan_row for a status display: a failure is a journal line, never an escalation of what is already posted."""
        try:
            self.plan_row(state)
        except PlatformError as e:
            self.journal.write("plan_row_failed", error=str(e))
