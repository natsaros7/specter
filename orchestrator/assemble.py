"""Station: assemble, pr.md in the kit's block order, screened, with ready.py's verdict. Mixed into TaskRun."""
import sys
sys.dont_write_bytecode = True
import re

import gatebox
from dispatch import FAMILY_TIER, ROUNDS
import escalation
from halt import Halt
from record import fill, pr_text
from review import HEADER
from core import task_items


def gates_text(block):
    """The ### Gates block for pr.md: a passing row's quoted last line that kit/scripts/scan_text.py flags reads
    (agent-directed text withheld), and every one reads <text withheld: scan_text.py did not load> when it does not load.
    No allow-list: PR text reaches review bots, and an allowed clause still addresses an agent."""
    from scan import WITHHELD, load
    scan = load()
    hide = lambda t: "<text withheld: scan_text.py did not load>" if scan is None else WITHHELD if scan.scan(t, []) else t
    quoted = lambda m: m.group(1) + hide(m.group(2)) + ")"
    return re.sub(r"^(- .*?: pass \()(.*)\)$", quoted, block, flags=re.M)

VERDICT_LINE = "VERDICT: CLEAN"  # pr_body.check's verdict: on the ready path only
WHY = re.compile(r"^## (?:Why|Problem|Context|Background)[ \t]*\n(.*?)(?=^#{1,2} |\Z)", re.M | re.S)
STATUS = re.compile(r"^\s*(?:>|Status:|Tracker:|\|)")  # the spec's own status and tracker lines, and tables, are not the problem statement


def clip(out, cap=600):
    """out cut at the last sentence end under cap, else at a word with an ellipsis; as is when it is shorter."""
    if len(out) < cap:
        return out.strip()
    ends = list(re.finditer(r"[.?!](?=\s)", out[:cap + 1]))
    if ends:
        return out[:ends[-1].end()].strip()
    head = out[:cap - 1]  # room for the ellipsis; one long token or a blank head is kept as is, never indexed past
    return (head.rsplit(None, 1)[0] if len(head.split()) > 1 else head.strip()) + "…"


def problem(req, cap=600):
    """The problem statement of a requirements.md: its Why (or Problem, Context, Background) section, else the intro under the title,
    without status lines and headings, cut at a sentence end (else a word and "…") under cap characters. "" when there is none."""
    m = WHY.search(req)
    text = m.group(1) if m else re.split(r"^## ", req, maxsplit=1, flags=re.M)[0].split("\n", 1)[-1]
    out = ""
    for line in text.splitlines():
        if line.startswith("#"):  # a sub-heading ends the statement
            break
        if not line.strip() or STATUS.match(line):
            continue
        out += line.rstrip() + "\n"
        if len(out) >= cap:
            return clip(out, cap)
    return out.strip()


def behaviour(report):
    """The `- ` bullets of a writer report's ### Behaviour section, "" when there are none: no free prose reaches the PR text."""
    m = re.search(r"^### Behaviour[ \t]*\n(.*?)(?=^### |\Z)", report, re.M | re.S)
    return "\n".join(l for l in (m.group(1).splitlines() if m else []) if l.startswith("- "))


def task_words(item, cap=72):
    """A task item as plain words: no checkbox or number, no trailing REQ citations, cut at a word under cap characters."""
    text = re.sub(r"^- \[[ xX]\]\s*\d+\s*", "", item)
    text = re.sub(r"(?:\s*[\u2014-]*\s*\[[^\]]*\])+\s*$", "", text).strip()
    return text if len(text) <= cap else text[:cap].rsplit(" ", 1)[0].rstrip(" ,;:") + "..."


class Assemble:
    """Hands the line pr.md and stop, the draft reason when not ready."""

    def what_and_why(self):
        """The ### What and why block: the problem and the task line from the spec at the base, linked to its folder. Screened with the rest."""
        folder = f".specs/features/{self.feature}"
        task = next((item for n, _, item in task_items(self.at_base(f"{folder}/tasks.md")) if n == self.n), "")
        self.words = task_words(task) or f"task {self.n}"
        # shortcut: a github.com URL, upgrade when a sandbox lives on another host
        link = f"[`{folder}/`](https://github.com/{self.plat.repo}/tree/{self.base}/{folder})" if self.plat else f"`{folder}/` at `{self.base[:9]}`"
        req = self.at_base(f"{folder}/requirements.md")
        # the REQ rows the task cites say what it is for; the Why is the feature's, so it is the fallback only
        # the first cell after the id ends at a pipe that is neither escaped nor inside backticks, and never past the line
        # a backtick is a span or a lone one, never both: the overlap backtracked exponentially
        cell = lambda i: re.search(r"^\|\s*\[" + re.escape(i) + r"\]\s*\|((?:`[^`\n]*`|`(?![^`\n]*`)|\\.|[^|\\\n`])*)\|", req, re.M)
        rows = (cell(i) for i in dict.fromkeys(re.findall(r"\[(REQ-[^\]\s]+)\]", task)))  # each cited id once, in the task's order
        quoted = "\n".join(c for c in (clip(" ".join(m.group(1).split())) for m in rows if m) if c)
        return "\n\n".join(["### What and why", quoted or problem(req) or "No problem statement in the spec.",
                            f"Task {self.n}: {task_words(task, 300) or '(no task line)'}", f"Spec: {link}"])

    def implementers(self, runners):
        """Each distinct model that wrote a round, the latest round's first: `m2 (round 2), m1 (rounds 0-1)`; one model is bare."""
        rounds = {}
        for i in range(self.round, -1, -1):
            rounds.setdefault(runners[ROUNDS[i][0]]["model"], []).append(i)
        if len(rounds) == 1:
            return next(iter(rounds))
        return ", ".join(f"{m} (round{'s' if len(r) > 1 else ''} {r[-1]}-{r[0]})" if len(r) > 1 else f"{m} (round {r[0]})" for m, r in rounds.items())

    def gates_line(self):
        return f"- gates at {self.head}: rc 0 (run by specter-run)"  # pr_body.check's gates line: to_green ran them green at this head

    def summary(self):
        """pr_body.check's summary-first parts from facts the run holds (the task's words are screened with the body)."""
        on = f" on `{self.integration}`" if self.plat else ""
        you = (f"it merges into `{self.integration}` at the bar, and the maintainer reviews the story's final PR" if self.plat
               else "an offline run: the branch waits in the local remote")
        adv = ("the advisories, in the Review table; they gather into the story's follow-up issue" if (self.runs / "advisories.md").exists()
               else "None")
        words, hits = pr_text(self.words)  # flagged words fall back as the title does: a withheld line would empty the part
        one = f"task {self.n} of {self.feature}" if hits else f"{words} (task {self.n} of {self.feature})"
        return (f"**In one line:** {one}\n\n- **For you:** nothing to do now: {you}.\n\n"
                f"| Task | Before | After |\n|---|---|---|\n| {self.n} | open{on} | built, gated and reviewed at `{self.head[:9]}` |\n\n"
                "**See it in action:** the Gates block below: each Gates-table command, run by specter-run at the head.\n\n"
                f"**Not in this PR:** {adv}.")

    def evidence(self, gate_block):
        v, n = re.search(r"^- verdict: (.*)$", gate_block, re.M), len(self.rows)
        return (f"### Evidence\n- gates: {v.group(1) if v else 'no verdict line'} at `{self.head}`\n"
                f"- review: {self.round} fix round{'s' * (self.round != 1)}, {n} finding{'s' * (n != 1)} in the Review table")

    def pr(self):
        """pr.md in the kit's block order, ready.py's verdict appended, screened whole by pr_text: the one text a later post step
        reads. Nothing is pushed unless ready.py says ready."""
        rng, pr = f"{self.base}...{self.head}", self.runs / "pr.md"
        bullets = behaviour(self.last_report)  # build() reformats a report without them once; this stays the backstop
        sd = self.kit("sort_diff.py", "--specs", ".specs", "--range", rng)
        if sd is not None and sd.returncode:
            raise Halt(1, f"sort_diff.py exited {sd.returncode}: {sd.stderr.strip()[-200:]}", kind="infra")
        gates = list(re.finditer(r"^### Gates\n", self.outputs[-1].read_text(), re.M))
        if not gates:
            raise Halt(1, "the last gate output has no ### Gates block", kind="tripwire")
        gate_block = gates_text(self.outputs[-1].read_text()[gates[-1].start():].strip())
        runners = self.cfg["runners"]
        model = self.review_model or runners["inspector"]["model"]  # the model the review dispatch ran, so ready.py's check reads it
        rt = FAMILY_TIER.get(model.split("-")[1], "")
        label = f" ({rt}{f'; tier asks {self.tier_reviewer}' if self.tier_reviewer and self.tier_reviewer != rt else ''})" if rt else ""
        review = [f"### Review\n- implementer: {self.implementers(runners)}\n- reviewer: {model}{label}\n"
                  f"- rules: {self.base}\n- reviewed at: {self.head}\n- rounds: {self.round}"]  # review() read self.head
        if self.complexity:
            review.append(f"- complexity: {self.complexity}")
        review += [HEADER, "|---|---|---|---|---|---|", *self.rows]
        why = self.what_and_why()
        head = [self.summary(), why, "### Behaviour\n" + (bullets or "- Visible change: unknown"),
                sd.stdout.strip() if sd is not None else "### Where to look\nsort_diff.py not at base", self.evidence(gate_block), self.tier_text]

        def text(clean):  # Gates and Review inside the fill markers: the bar reads one verdict there, Readiness's comes after
            # shortcut: the factory inspector's CLEAN clears the bar for task PRs into an integration branch (bounded by o5's tier
            # halt and the final PR's review); move to a driver review (Q2 (b)) when a final review finds a defect a task's
            # inspector passed, or before the factory's first repo beyond specter
            rv = review[0].replace("### Review\n", f"### Review\n{VERDICT_LINE}\n", 1) if clean else review[0]
            return "\n\n".join(head + [fill()[0], gate_block, "\n".join([rv, *review[1:]] + ["", self.gates_line()] * clean), fill()[1]]) + "\n"
        self.runs.mkdir(parents=True, exist_ok=True)
        body, withheld = pr_text(text(True), marks=True)
        pr.write_text(body)  # ready.py judges the screened text, the one that is posted on the ready path
        title, hits = pr_text(f"{self.words} [{self.feature}/{self.n}]")  # the task's own words, screened: a hit keeps the old plain title
        (self.runs / "pr-title.txt").write_text(f"orch: {self.feature} task {self.n}" if hits else title)
        scoped = ("--scoped",) if gatebox.takes_scope(self.base_wt) else ()  # v265: exactly when the rounds were scoped
        rd = self.kit("ready.py", "--specs", ".specs", "--range", rng, *scoped, "--pr", str(pr))
        if rd is None:
            raise Halt(1, ".specs/kit/scripts/ready.py missing at base", kind="decision", cause=escalation.ENVIRONMENT)
        if rd.returncode or not bullets:  # a draft carries no verdict and no gates line, so the bar refuses it on both counts
            body, withheld = pr_text(text(False), marks=True)
        out, more = pr_text(body + "\n" + rd.stdout.strip() + "\n", marks=True)  # ready.py's block quotes file names too
        pr.write_text(out)
        self.journal.write("pr", path=str(pr), ready_rc=rd.returncode, withheld=withheld + more)
        if not bullets:
            self.stop = Halt(1, "the Builder's report has no ### Behaviour section (pr.md written" + ("" if self.plat else ", nothing pushed") + ")", kind="decision", cause=escalation.FACTORY)
        elif rd.returncode:
            v = re.search(r"^- verdict: (.*)$", rd.stdout, re.M)
            self.stop = Halt(1, ("not ready: " if rd.returncode == 1 else f"ready.py exited {rd.returncode}: ") + (v.group(1) if v else rd.stdout.strip()[-200:] or rd.stderr.strip()[-200:]), kind="decision", cause=escalation.FACTORY)
        if self.stop and (not self.plat or rd.returncode > 1):  # platform mode posts a draft for not ready; anything else, and offline, stops before a push
            raise self.stop
