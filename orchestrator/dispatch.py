"""Shared by the pass list, build and review stations: one agent run with every check around it, and which role
dispatches in each fix round. Mixed into TaskRun."""
import sys
sys.dont_write_bytecode = True
import fnmatch
import json
import re
import time
from pathlib import Path

import knobs
import spend
from halt import Halt
from platform_gh import PlatformError, Stop
from route import SEATS
from core import STATE, run_role, stop_requested, task_items, touches
from stream import last_result, read_stdout
from workspace import named, read_report, report_from_result, tail_text

# shortcut: tier from the claude-<family> id (config.MODEL, kit/docs/model-routing.md); add
# runners.<role>.tier when MODEL admits non-Claude runners
FAMILY_TIER = {"opus": "deep", "sonnet": "standard", "haiku": "light"}
TIER_RANK = {"light": 0, "standard": 1, "deep": 2}
# A failed dispatch is retried once when its output shows one of these: DNS or connection loss, or an HTTP 5xx or 429 from the model API.
NET_ERROR = re.compile(r"EAI_AGAIN|ECONNRESET|ETIMEDOUT|ENOTFOUND|getaddrinfo|Temporary failure in name resolution|Could not resolve host"
                       r"|Can't reach the API server|API Error: (?:5\d\d|429)\b|\b(?:HTTP|status)[ :]+(?:5\d\d|429)\b|overloaded_error")
RETRY_WAIT_S = 20  # backoff before the retry; SPECTER_RETRY_WAIT_S overrides it (the selftest sets 0)


SHELL_HOST = ("You have no shell: don't run tests, builds or git. The orchestrator commits and runs the Gates after you exit and gives you "
              "their output next round. Always write the report, also when blocked, saying what blocked you.")
SHELL_BOX = ("You MAY use Bash: you are in a throwaway container with no Docker (tests that need it, such as Testcontainers or "
             "compose, run only in the Gates) and no network beyond the model's API and the hosts the run allows. A build works "
             "only from what its cache already holds (acme-shop: `./mvnw -o -q test`). Run the tests and checks your task names "
             "yourself and go red then green where the build runs; where it can't (a missing dependency, tool or JDK), stop after "
             "one try: write the code, say in the report what you could not run, and let the Gates judge. Don't run the project's "
             "Gates (its Gates table, `gates.py`, or the scripts its rows call such as `tests/gates.sh`), even where the card or the task says to: "
             "the orchestrator commits for you and runs them from a trusted copy after you exit, and a red run comes back to you "
             "with its output next round; those decide, not your runs. git does not work inside this directory (its git dir is "
             "outside the box). Never put a command in the background: give a long one Bash's timeout, so your run ends when you "
             "finish. Don't touch the guarded paths below. Always write the report, also when blocked, saying what blocked you.")
ROUNDS = (("builder", "builder"), ("builder", "builder"), ("planner", "planner-fix"))  # by fix round
RETIRED_CARD = {"builder": "generator", "inspector": "reviewer"}  # a kit installed before v150 has only these cards
# shortcut: seats share runners.planner (Q1 a), add per-seat runners when a seat needs its own model or tools
SEAT_RUNNER = "planner"
READ_ONLY = (*SEATS.values(), "board")  # a manager seat or a Board lens (meeting.py): runners.planner, outside the cap, no worktree change


class Dispatch:
    """Prompt, box, run, verify, report; one retry on a network error."""
    retries = 0  # retry dispatches so far: counted and costed, outside max_dispatches (REQ-V280-05)

    def dispatch(self, role, template, name, cwd, retry=False, **fields):
        """One agent run with the checks around it; returns the report text. Escalates on every misbehaviour, except that a clear network
        error (NET_ERROR in its logs) gets one more run under a new name: its own prompt, outbox and logs, counted and costed as a dispatch,
        a retry also at the cap. retry: this dispatch is itself a retry (the pass list's citation retry)."""
        try:
            return self.dispatch_once(role, template, name, cwd, retry, **fields)
        except Halt as h:
            if not getattr(h, "network", False):
                raise
        self.journal.write("dispatch_retry", role=role, dispatch=name, reason="network error")
        time.sleep(knobs.seconds("SPECTER_RETRY_WAIT_S", RETRY_WAIT_S))
        return self.dispatch_once(role, template, f"{name}-retry", cwd, True, **fields)

    def dispatch_once(self, role, template, name, cwd, retry=False, runner=None, **fields):
        """runner: the one to run in place of the role's configured one (the review's pick, review.Review#pick_runner)."""
        runner = runner or self.cfg["runners"][SEAT_RUNNER if role in READ_ONLY else role]
        if stop_requested():
            raise Halt(3, "STOP file present")
        why = spend.refuse(self.cfg, STATE, spend.of_run(self)) or spend.waiting(STATE) or self.line_stopped()
        if why:  # guard: ORCH_SELFTEST_ONLY=o3
            raise Halt(3, why)  # [REQ-V500-04] a wait: no seat, no label; the organizer says so on the issue
        seat = role in READ_ONLY  # per run at most one seat and five lenses (route.py): outside the cap, on SEAT_RUNNER
        if not (seat or retry) and self.dispatches - self.retries >= self.cfg["max_dispatches"]:  # guard: ORCH_SELFTEST_ONLY=o3
            raise Halt(1, f"max_dispatches ({self.cfg['max_dispatches']}) reached before {role}", kind="budget-review" if role == "inspector"
                       else "budget-build")  # the step that ran out goes to its manager
        if self.egress:
            self.egress.check()  # before anything is made: a dead relay costs no dispatch
        brief = self.card(role)
        prompt, logs = self.reports / f"{name}.prompt.md", self.reports / f"{name}.md"
        outbox = self.outbox / name
        try:
            outbox.mkdir()  # fresh and empty for this dispatch: nothing the box left earlier can pose as its report
        except OSError as e:
            raise Halt(1, f"outbox {outbox.name} cannot be created fresh ({e.strerror}): a report may have been planted", kind="tripwire")
        report = outbox / "report.md"
        cwd = cwd or outbox
        values = {**fields, "shell": SHELL_BOX if self.cfg["runtime"] == "container" else SHELL_HOST, "role": brief, "report": str(report),
                  "task": self.task_line(), "spec": self.spec(), "hygiene": self.hygiene_note(),
                  "line_chars": str((self.hygiene_cfg() or {}).get("line_chars", 160))}
        text = self.templates[template]
        if "{guarded}" in text:  # #754: the writer sees what the trust check halts on, so a guarded ask ends as a decision
            values["guarded"] = ", ".join(f"`{g}`" for g in self.guarded(None))
        if "{held}" in text:
            values["held"] = self.held_brief()
        if "{board_call}" in text:  # [REQ-V480-04] the Board's call meeting.carry proved, inline; empty when there is none
            values["board_call"] = self.board_call
        prompt.write_text(re.sub(r"\{(\w+)\}", lambda m: values.get(m.group(1), m.group(0)), text))  # one pass: no re-expansion
        before = self.snapshot()
        self.dispatches += 1
        self.retries += retry  # guard: ORCH_SELFTEST_ONLY=o3
        try:
            if template in ("inspector", "final-review"):
                self.review_model = runner["model"]  # what ran, read by assemble.pr's `- reviewer:` line
            res = run_role(role, runner, prompt, cwd, report, self.cfg["timeout_s"], self.journal, box=self.box(role, name, cwd), logbase=logs)
        except (Halt, Stop):
            raise
        except Exception as e:  # dispatch_failed is already journaled by run_role
            raise Halt(1, f"dispatch failed ({role}): {e}", kind="infra")
        finally:
            if self.egress:
                self.egress.drain(self.journal, name)
        self.usage(role, logs)
        after = self.verify(role)
        if (role == "inspector" or seat or template == "reformat") and after["task"] != before["task"]:  # guard: ORCH_SELFTEST_ONLY=o22
            raise Halt(1, f"worker changed something outside its worktree ({role}: task worktree)", kind="tripwire")
        if res["rc"] == 0:
            spend.available(STATE)
        elif spend.out_of_allowance(last_result(logs)):  # guard: ORCH_SELFTEST_ONLY=o3
            raise Halt(3, spend.used_up(STATE))  # before the network retry, whose 429 rule would spend a second run on it
        if res["timed_out"]:
            raise Halt(1, f"timeout after {self.cfg['timeout_s']}s ({role})", kind="infra")
        if res["rc"] == 0 and not (report.is_file() and report.stat().st_size) and report_from_result(report, logs):  # guard: ORCH_SELFTEST_ONLY=o5c
            self.journal.write("report_from_result", role=role, dispatch=name)
            res["report_exists"] = True
        if res["rc"] != 0 or not res["report_exists"]:
            h = Halt(1, f"{role} exited {res['rc']} " + ("" if res["report_exists"] else "without a report"), kind="infra")
            h.network = res["rc"] != 0 and any(NET_ERROR.search(tail_text(f"{logs}.{e}", 4000)) for e in ("stdout", "stderr"))
            raise h
        return read_report(report)

    def line_stopped(self):
        """[REQ-V500-08] Why the control issue lets no agent start, or None; an unreadable one starts none, and holds nothing."""
        plat = getattr(self, "plat", None)
        try:
            return "specter:stop label on the control issue" if plat and plat.line_stopped() else None
        except PlatformError as e:
            return f"the control issue cannot be read: {e}"

    def card(self, role):
        """The role's brief at the base: roles/<role>.md, else the retired name's card; halts naming the new path when neither exists."""
        try:
            return self.at_base(f".specs/kit/roles/{role}.md")
        except Halt as missing:
            if role not in RETIRED_CARD:
                raise
            try:
                return self.at_base(f".specs/kit/roles/{RETIRED_CARD[role]}.md")
            except Halt:
                raise missing

    def box(self, role, name, cwd):
        """Container settings for this dispatch, or None in host mode. Mounts: base read-only, the task worktree read-write for a
        writer, the review worktree and inputs read-only for the reviewer, and this dispatch's outbox read-write. Nothing else."""
        c = self.cfg
        if c["runtime"] != "container":
            return None
        mounts = [(self.base_wt, "ro")]
        if cwd == self.task_wt:
            mounts.append((self.task_wt, "rw"))
        elif cwd == self.review_wt:
            mounts += [(self.review_wt, "ro"), (self.inputs, "ro")]
        mounts.append((self.outbox / name, "rw"))
        return {"image": c["box_image"], "memory": c["box_memory"], "cpus": c["box_cpus"], "mounts": [(str(d), m) for d, m in mounts],
                "name": f"specter-{self.journal.path.stem}-{role}-{self.dispatches}", "network": self.egress.net, "proxy": self.egress.relay,
                "jdk": getattr(self, "jdk", None)}  # Prepare.jdk_prep's; the spec station resolves none

    def spec(self):
        base = f".specs/features/{self.feature}"
        return "\n".join(f"### {base}/{f}\n{self.at_base(f'{base}/{f}')}" for f in ("requirements.md", "design.md", "tasks.md"))

    def touched_paths(self):
        """The backtick-quoted tokens of this task's Touches at the base."""
        return re.findall(r"`([^`]+)`", touches(self.at_base(f".specs/features/{self.feature}/design.md"), self.n) or "")

    def held_brief(self):
        """[REQ-V450-04] The brief's line on the held paths this task names: the only guarded paths it may change."""
        mine = self.held(self.named_paths(), self.cfg["runtime"])
        if not mine:
            return "This task names no guarded path you may change."
        return (f"This task names {', '.join(f'`{p}`' for p in mine)}: you may change exactly these guarded paths, and the "
                "run's PR then waits for the maintainer's review.")

    def named_paths(self):
        """[REQ-V450-02] What this task names at the base: its Touches and its own tasks.md line, span and word (core.named)."""
        spec = f".specs/features/{self.feature}"
        return named(self.at_base(f"{spec}/tasks.md"), self.at_base(f"{spec}/design.md"), self.n)

    def hygiene_cfg(self):
        """`hygiene` of .specs/spec-kit.json at the base, or None when the file or object is missing or unreadable; never halts."""
        try:
            cfg = json.loads(self.at_base(".specs/spec-kit.json")).get("hygiene")
        except (Halt, ValueError, AttributeError, RecursionError):
            return None
        ok = isinstance(cfg, dict) and all(isinstance(cfg.get(k) or {}, dict) for k in ("long_lines", "pins"))
        return cfg if ok else None

    def hygiene_note(self):
        """The base's exact hygiene counts for the paths this task touches: what the writer prompts show before the builder edits."""
        cfg = self.hygiene_cfg()
        if cfg is None:
            return "No hygiene settings at the base."
        paths = self.touched_paths()
        if not paths:
            return "The task declares no Touches; the counts are `hygiene` in `.specs/spec-kit.json` at the base."
        chars = cfg.get("line_chars", 160)
        lines = [f"- `{p}`: {n} lines over {chars} characters" for p, n in (cfg.get("long_lines") or {}).items() if any(fnmatch.fnmatch(p, t) for t in paths)]
        lines += [f"- `{p}`: pinned at {n} lines" for p, n in (cfg.get("pins") or {}).items() if any(fnmatch.fnmatch(p, t) for t in paths)]
        return "\n".join(lines + ["Any other file: its count in `.specs/spec-kit.json` (default 0), and within its budget."])

    def task_line(self):
        tasks = self.at_base(f".specs/features/{self.feature}/tasks.md")
        return next(item for n, _, item in task_items(tasks) if n == self.n)

    def usage(self, role, report):
        f, tools = read_stdout(report)
        self.journal.write("tools", role=role, dispatch=Path(report).stem, **tools)
        writes = ("Write", "Edit", "MultiEdit", "NotebookEdit")  # this dispatch's refused writes, for build (#830); a denied Read is none
        self.denied = [d["file"] for d in tools["denials"] if "file" in d and d["tool"] in writes]
        cmd, asked = self.cfg["runners"][SEAT_RUNNER if role in READ_ONLY else role]["cmd"], "default"
        for i, a in enumerate(cmd):
            if a == "--permission-mode" and i + 1 < len(cmd):
                asked = cmd[i + 1]
            elif a.startswith("--permission-mode="):
                asked = a.split("=", 1)[1]
        if tools.get("permissionMode", asked) != asked:  # no reported mode (fakes, json output) is no warning
            self.journal.write("warning", message=f"{role} asked for permission mode {asked}, the box runs {tools['permissionMode']}")
        if f:
            self.journal.write("usage", role=role, **f)
        if "total_cost_usd" in f:
            self.cost += f["total_cost_usd"]
            self.reported += 1
