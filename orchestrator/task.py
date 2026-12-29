"""The line of specter_run: run_task calls the stations in order (precheck, reconcile, prepare, pass list; then build, gates
and review until green; assemble, publish; escalate on a Halt) and TaskRun carries what one hands the next (#259 step 1).

TaskRun is one object: the stations are mixins of it, not separate objects, and self is the only handoff. Each file owns the
attributes it sets; the reads across stations are these (a rename or a new one is edited here too):
  task.py (__init__)  cfg, sandbox, feature, n, journal, plat, branch, integration; the folders work, base_wt, task_wt, reports,
                      outbox, inputs, gatesdir, review_wt and adm; round, outputs, templates, passlist, egress. Read by nearly every station.
  prepare.py          base and head (head is moved by build, workspace and resume.recover), inv: read by assemble, build, publish, review,
                      workspace, route
  resume.py           claimed (escalate, route), runs (assemble, escalate, publish, record, review), reset_row (route), reset_note (record)
  meeting.py          board_record (route), board_call (dispatch)
  passlist.py         done (build, review), round0 (build)
  build.py            last_report (assemble, escalate, review)
  dispatch.py         dispatches, reported (escalate), review_model (assemble)
  review.py           complexity, rows, tier_reviewer, tier_text (assemble), feedback (build)
  publish.py          follow, pr_url, pr_number (escalate)
Mixins call each other's methods through self the same way (build.trust_check calls workspace.guarded); explicit handoffs are not done."""
import sys
sys.dont_write_bytecode = True
import shutil
from pathlib import Path

from assemble import Assemble
from build import Build
from dispatch import ROUNDS, Dispatch
import egress
from escalate import Escalate, escalate
from gaterun import Gates
import escalation
from halt import Halt
from passlist import PassList
from platform_gh import PlatformError, Stop
from prepare import Prepare, integration, precheck
from publish import Publish
from record import Record, _keep, _stopped
from resume import Reconcile, resume
from review import Review
from meeting import Meeting
from route import Route
from core import STATE
from workspace import OFFLINE_IDENT, Workspace, _cleanup, bot_ident, lock, repo_key
# re-exported for the selftest (o4, o8, o10, o11) and tests/prop.py, which import them from here
from assemble import gates_text
from gaterun import env_fault
from record import pr_text
from review import HEADER, KNOWN, MASK, parse_review
from stream import KEEP_MAX, STREAM_MAX, USAGE, read_stdout
from workspace import tail_text


class TaskRun(Workspace, Record, Dispatch, Reconcile, Prepare, PassList, Build, Gates, Review, Assemble, Publish, Escalate, Meeting, Route):
    """One task's state and steps. to_green() leaves what the next step (tier, review, readiness, PR) continues from:
    base and head shas, base_wt and task_wt, round (fix rounds used), outputs (gate output files), journal."""

    def __init__(self, cfg, sandbox, feature, n, journal, plat=None, batch=None):
        self.cfg, self.sandbox, self.feature, self.n, self.journal, self.plat = cfg, sandbox, feature, n, journal, plat
        self.batch = batch  # `task --batch <id>`: on task_start (v090 task 15); its PR carries no tick (v490, build.may_tick)
        self.ident = self.commit_ident()
        self.pr_url = self.pr_number = None
        self.claimed = False  # the plan comment is written, so an escalation may be posted
        self.reset_row = None  # the row of the reset resume wrote in this run (a maintainer's), which lifts the release bound (route.py)
        self.reset_note = ""  # resume's note on this run's plan row: the interrupted run it reset (row 12a, #785)
        self.started = False  # task_start is journaled: from here on the reconciler sees this run
        self.branch, self.stop = f"orch/{feature}/task-{n}", None  # stop: the Halt a draft PR ends in, raised once it is posted
        self.integration = integration(feature)  # every PR's base (v200)
        self.work = STATE / "work" / journal.path.stem
        self.base_wt, self.task_wt, self.reports = self.work / "base", self.work / "task", self.work / "reports"  # reports: the orchestrator's own files, never mounted
        self.outbox, self.inputs = self.work / "outbox", self.work / "inputs"  # outbox/<dispatch>: the agent's one writable report dir; inputs: read-only for the reviewer
        self.gatesdir = self.work / "gates"  # gates/<n>: the export one gate container checks; never mounted into an agent's box
        self.base = self.head = self.round0 = None
        self.passlist = f".specs/features/{feature}/done-{n}.md"  # one pass list per task (#141), committed in round 0; the worker may not edit it
        self.round, self.dispatches, self.outputs = 0, 0, []
        self.templates = {p.stem: p.read_text() for p in (Path(__file__).parent / "prompts").glob("*.md")}  # read once
        self.inv, self.adm = None, {}
        self.egress = None  # the relay, once started (container runtime)
        self.done = self.last_report = self.feedback = self.tier_text = self.tier_reviewer = ""
        self.rows, self.complexity, self.cost, self.reported = [], None, 0.0, 0
        self.review_wt, self.runs = self.work / "review", STATE / "runs" / journal.path.stem  # runs/<id>: what a success keeps

    def commit_ident(self):
        """Platform mode commits as the bot, so GitHub attributes them; offline, or without platform.bot_user_id, as specter-run."""
        if self.plat and not self.plat.bot_user_id:
            self.journal.write("warning", message="platform.bot_user_id is not set: commits stay specter-run@localhost and GitHub shows them unattributed")
        return bot_ident(self.plat) or OFFLINE_IDENT

    def to_green(self):
        """Setup, pass list, then rounds of one counter until the gates are green and the review leaves no complete blocker."""
        self.prepare()
        self.pass_list()
        last = None  # the previous round's red-gate fingerprint
        while True:
            self.build()
            why = "gates still red"
            if self.gates() == 0:
                last = None
                self.journal.write("gates_green", round=self.round, base=self.base, head=self.head)
                if self.review():
                    return self
                why = "review blockers remain"
            else:  # #133: in 52 journaled runs no red round that repeated the previous one's failure ever went green later
                out = self.outputs[-1].read_text(errors="replace")
                seen = escalation.fingerprint(out)  # a spec check keeps its rounds: the planner's proposal is the maintainer's fix
                if seen == last and self.round < len(ROUNDS) - 1 and not escalation.spec_red(out):  # guard: ORCH_SELFTEST_ONLY=o4
                    raise Halt(1, f"gates red the same way after fix round {self.round}: another round would repeat it", kind="gates-repeat")
                last = seen
                if self.round == len(ROUNDS) - 2 and not escalation.spec_red(out):  # in 7 journaled runs the deep round never turned red gates green
                    raise Halt(1, f"gates still red after {self.round} fix round: the deep round is kept for review blockers", kind="gates")
            if self.round == len(ROUNDS) - 1:
                raise Halt(1, f"{why} after {self.round} fix rounds", kind="gates" if why == "gates still red" else "review")
            self.round += 1  # the shared counter: gate failures and review blockers both spend a fix round


def halt_of(e):
    """The Halt for what ended a task: a Halt as is, a Stop as code 3, a platform fault as infra, anything else as unexpected."""
    if isinstance(e, Halt):
        return e
    if isinstance(e, Stop):
        return Halt(3, str(e))
    if isinstance(e, PlatformError):
        return Halt(1, f"platform: {e}", kind="infra")
    return Halt(1, f"internal error: {type(e).__name__}: {e}", kind="unexpected")


def run_task(cfg, repo, feature, n, sandbox, journal, plat=None, batch=None):
    """Run one task through gates, review and PR text to a pushed branch (exit 0), or stop (3) or escalate (1). repo is the
    invocation's cwd, unused. Exits 2 on bad input before anything is created."""
    rc = precheck(sandbox, feature, n, plat)
    if rc is not None:
        return rc
    # one run per sandbox (a second one's worktrees trip the first's gitdir check) and per task (two would both pay): held to exit
    locks = [(f"sandbox-{repo_key(sandbox)}", f"the sandbox {sandbox}")]
    if plat:
        locks.append((f"task-{plat.repo.replace('/', '_')}-{feature}-{n}", f"task {feature}/{n}"))
    for name, what in locks:
        why = lock(name, what)[1]  # the fd stays open: the lock lives until this process ends
        if why:  # guard: ORCH_SELFTEST_ONLY=o17t O17_CASE=u
            print(f"task: {why}", file=sys.stderr)
            return 2
    run = TaskRun(cfg, sandbox, feature, n, journal, plat, batch)
    try:
        if cfg["runtime"] == "container":
            run.egress = egress.start(cfg, journal.path.stem, run.reports)  # before any platform write: a box has no network without it
        if plat:
            done = resume(run)  # design.md Slice 2's table: before any dispatch, from the journal and the platform
            if done is not None:
                return done
            run.claim()  # the plan comment is the claim: before the first dispatch
            run.carry()  # [REQ-V480-04] a live Board release's call, its digest checked, before the first dispatch
        run.to_green()
        run.pr()
        run.push()
        if run.stop:
            raise run.stop
        if plat:
            run.finish()
    except Exception as e:  # noqa: BLE001 - halt_of maps it by type; anything unknown escalates with evidence
        h = halt_of(e)
        if h.code == 3:
            return _stopped(run, journal, sandbox, h.reason)
        return escalate(run, h, journal, sandbox, feature, n, plat)
    finally:
        if run.egress:
            run.egress.stop(journal)
    _keep(run)
    shutil.copy(journal.path, run.runs / "journal.jsonl")  # pr.md and advisories.md are already in runs/<id>/, outside the worktrees
    _cleanup(sandbox, run.work)
    print(f"pushed orch/{feature}/task-{n} after {run.round} fix round(s); pr.md in {run.runs}")
    return 0
