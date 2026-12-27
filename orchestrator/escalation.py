"""The scripted line's (Gates & tools) escalation brief: no AI. Every Halt(1, ...) names its kind: category, next action, rung."""
import os
import re
import shlex
from pathlib import Path

INFRA, DECISION, GATES, REVIEW, TRIP, UNEXPECTED = ("infra fault", "decision needed", "gates red after the cap", "review blockers",
                                                    "trust or security tripwire", "unexpected state")
BUDGET = "AI-run budget spent"  # max_dispatches refused a step (REQ-V280-05)
REPEAT = "gates red the same way twice"  # before the cap: the next round would repeat it (#133)
BUILD, INSPECTION, OPERATIONS, BOARD, MAINTAINER = ("build manager", "inspection manager", "operations manager", "board", "maintainer")
# whose fault a stop is (v280): read from the code path that stopped, never from agent text
CAUSES = FACTORY, ENVIRONMENT, SPEC, CORRECT, IMPOSSIBLE = ("factory defect", "environment", "spec", "correct stop", "impossible task")
RUNG, SEAT = "- rung: {}{}", " (until the seat exists: the session acting in it)"
RUN = "python3 " + shlex.quote(str(Path(__file__).with_name("specter_run.py"))) + " task {feature} {n} --sandbox {sandbox}"
AGAIN = ("A rerun (`{rerun}`; add `--config` if this run used one) starts a new run from the sandbox's current base. Fix things in the "
         "sandbox and commit them: the kept worktree is lost on rerun. Read the kept worktree with plain file tools only, never git, "
         "a build or an IDE: an agent may have planted repo config in it.")
# kind -> (category, next action, evidence file, rung that decides it (#343's ladder; route.py consults a manager rung's seat),
# default cause: decision has none, each of its sites names one). Evidence: "gate" = the last gate output, "preflight" = reports/preflight.out.
HOLD = "maintainer-review"  # [REQ-V450-03] a run that changed held paths its task names: gated and reviewed, its draft PR waits
KINDS = {
    "infra": (INFRA, "fix the cause named in the reason", None, OPERATIONS, ENVIRONMENT),
    "docker": (INFRA, "{docker}", "gate", OPERATIONS, ENVIRONMENT),
    "preflight": (INFRA, "read the preflight output below and fix what it reports", "preflight", OPERATIONS, ENVIRONMENT),
    "gates": (GATES, "read the failing output below; fix the spec or the code in the sandbox", "gate", BUILD, CORRECT),
    "gates-repeat": (REPEAT, "read the failing output below: two fix rounds in a row ended on it; fix the spec or the code in the sandbox", "gate",
                     BUILD, CORRECT),
    "gate-limit": (GATES, "a gate hung or flooded its output: read the tail of the gate output below, fix the test or the code in the sandbox", "gate", BUILD,
                   ENVIRONMENT),
    "budget-build": (BUDGET, "the build used up max_dispatches: read the last builder or planner report in reports/; split the task, "
                             "fix it in the sandbox, or raise max_dispatches (at most 7; retries do not count)", None, BUILD, CORRECT),
    "budget-review": (BUDGET, "the reviews used up max_dispatches: read the last review-N.md in reports/; split the task, fix it in "
                              "the sandbox, or raise max_dispatches (at most 7; retries do not count)", None, INSPECTION, CORRECT),
    "review": (REVIEW, "read the blocker rows of the last review in reports/ (review-N.md); fix them in the sandbox or amend the spec", None, INSPECTION,
               CORRECT),
    "review-shape": (UNEXPECTED, "the reviewer's report is not in the expected shape: read the last review-N.md, or for the pass "
                                 "list passlist-cites.md, in reports/", None, INSPECTION, FACTORY),
    "tripwire": (TRIP, "do not rerun until you know who put the path named in the reason there (worktree paths are in the kept task worktree; report and outbox paths are under outbox/ and reports/ in the work dir)", None, MAINTAINER, CORRECT),
    "guarded-task": (TRIP, "this task edits the factory's own code: its Touches name the guarded paths in the reason, and the factory "
                           "never delivers its own trust layer. Deliver it by hand on a branch and PR of your own, or move those "
                           "paths into a task a human delivers", None, MAINTAINER, IMPOSSIBLE),
    "box-path": (DECISION, "the box never writes the path in the reason: land the file by hand on a branch and PR of your own (the "
                           "writer's report in reports/ drafts it when a dispatch ran), or move it into a task a human delivers; then "
                           "settle this run (`specter_run.py settle <run id> --note ...`) and remove the `specter:escalated` label", None, MAINTAINER,
                 IMPOSSIBLE),
    HOLD: (DECISION, "read the diff of the protected paths the reason names first: the gates ran the task's own copy of them, so a "
                 "green gate proves nothing about those files. The factory never merges that on its own. To take it, mark the draft ready "
                 "and merge it yourself, or mark it ready and remove the `specter:escalated` label so the bar merges it on the next run; "
                 "to drop it, close the PR. Offline, the branch is pushed: open a PR from it", None, MAINTAINER, CORRECT),
    "decision": (DECISION, "decide what the task or the sandbox needs (spec wording, a raised limit, another sandbox path)", None, BOARD, None),
    "spec-sent-back": (DECISION, "edit the spec branch yourself, merge the spec PR as it is, or close it (the factory revises a spec at most twice)", None,
                       MAINTAINER, SPEC),
    "unexpected": (UNEXPECTED, "read the reports and the journal named below; if the cause is not clear, keep the work dir and ask for a diagnosis",
                   None, OPERATIONS, FACTORY),
}
ERROR_LINE = re.compile(r"^\[ERROR\]|\bERROR\b|\bFAILED\b|\bFAIL\b|BUILD FAILURE|Traceback|^E\s|\w+(Error|Exception)\b|(Failures|Errors): [1-9]")
SPEC_GATE = re.compile(r"\bcit(e|es|ation|ations)\b|\bspecs?[ -]?lint\b", re.I)  # a Gates row name of a spec check (gates.py's GATE FAILED label)
# a row of the Gates block gates.py prints: the label is the trusted table's, so the shortest one wins and a pass row's quoted output
# (worker text, last in the row) stays inside its status; the block's first line after the rows ends them (the scope line quotes paths)
GATE_ROW = re.compile(r"^- (.+?): (pass \(.*\)|FAIL \(exit -?\d+\)|not run|skipped \(out of scope\))$")
ROWS_END = ("- tree changed during gates", "- scope: ", "- started at: ")
PROPOSAL_LINES = 30
LINE_CUT, SECTION_CUT = " [cut]", "[cut: the rest is in the report]"  # section()'s marks; route rejects a release quote that carries one
REASON_CAP = 700
# A copy of kit/scripts/scan_text.py's UNSAFE, pinned equal by o11: a Halt reason is built here when the scanner does not load
UNSAFE = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\u200b-\u200d\u2060\ufeff\u00ad\u034f\u061c\u115f\u1160\u180e\u200e\u200f"
                    r"\u2061-\u2064\u206a-\u206f\u3164\uffa0\U000e0100-\U000e01ef\u202a-\u202e\u2066-\u2069\U000e0000-\U000e007f]")


def rung(kind):
    """The ladder rung that should decide a kind (a kind nobody mapped is an unexpected state)."""
    return (KINDS.get(kind) or KINDS["unexpected"])[3]


def cause(kind, given=None, out_text=""):
    """Whose fault a stop is: spec when a red gate after the cap is a spec check (no gates site names a cause: only the evidence file
    tells), else the cause the site named, else the kind's (an unmapped kind is an unexpected state's). None only for an unnamed decision."""
    if kind == "gates" and spec_red(out_text):
        return SPEC
    return given or (KINDS.get(kind) or KINDS["unexpected"])[4]


def clean(text, cap=None):
    """Agent- or gate-derived text: control and bidi characters stripped, optionally capped."""
    text = UNSAFE.sub("", text)
    return text[:cap] if cap else text


def ends(text, cap):
    """text cut to cap characters keeping its head and its tail around a `…`: a git or API error has its subject at the start and its
    cause at the end."""
    text = clean(" ".join(text.split()))
    return text if len(text) <= cap else text[:cap * 2 // 5] + " … " + text[-(cap - cap * 2 // 5 - 3):]


NETWORK = re.compile(r"Could not resolve host|EAI_AGAIN|Can't reach|Cant reach|connection_failed|Network is unreachable|Connection (timed out|refused|reset)"
                     r"|unable to access|Failed to connect", re.I)
# the orchestrator's own reason prefixes: only text after one of them is the failing step's, anything else may quote agent or remote output
OWN = re.compile(r"git (push of|branch) (orch/[\w.-]+(?:/[\w.-]+)*) failed: |gh .{1,80}? failed")
RULE = re.compile(r"rule violation|GH013|protected branch", re.I)


def infra_action(reason):
    """A specific next action for an infra fault from the failing step, read only from the orchestrator's own prefix, or None
    (the generic action stands): the rest of a reason may quote output an agent or the remote controls."""
    m = OWN.match(reason)
    if not m:
        return None
    if m[1] == "branch":
        return (f"the local branch `{m[2]}` could not be created in the sandbox: inspect it with `git branch -a` there, "
                "delete or rename it, then rerun")
    if m[1] == "push of" and RULE.search(reason):
        return (f"a repository rule (ruleset or push protection) refused the push of `{m[2]}`: read the remote's message in the reason, "
                "fix what it names, then rerun")
    return "network: rerun when online" if NETWORK.search(reason) else None


def docker_action():
    """Which Docker override is set, never its value: a stale one makes `docker context use` a no-op."""
    set_ = [v for v in ("DOCKER_HOST", "DOCKER_CONTEXT") if os.environ.get(v)]
    return ((" and ".join(set_) + " is set in this shell and overrides the Docker context: unset or fix it, then ") if set_ else "")\
        + "run `docker context ls`, `docker context use <your Docker context>` (or start Docker)"


def action(kind, out_text="", reason=""):
    """(category, next action) of a kind; a kind nobody mapped is an unexpected state. out_text: the evidence file's text,
    which turns a red gate after the cap into "edit the spec" when the last red gate is a spec check."""
    category, text = (KINDS.get(kind) or KINDS["unexpected"])[:2]
    text = text.replace("{docker}", docker_action())
    if kind == "infra":
        text = infra_action(reason) or text
    spec = spec_red(out_text) if kind == "gates" else None
    if spec:
        line = spec[1].replace("`", "'")  # inline code below; a hoisted local keeps this valid before Python 3.12
        text = (f"edit the spec, not the code: the last red gate ({spec[0]}) is a spec check, and the agents cannot edit the spec "
                f"(guarded). Fix this line, then commit it in the sandbox: `{line}`")
    return category, text[0].upper() + text[1:] + "."


def _fence(text):
    return "```text\n" + text.replace("```", "'''") + "\n```"


def evidence(out_text, limit=15):
    """The failing command's output (gates.py merges its stderr into gate-N.out, ahead of the "### Gates" summary): its first limit
    (None: all) error-looking lines, else its last 15, then the last GATE FAILED line. Without command output the summary block is shown."""
    lines = [clean(l, 200) for l in out_text.splitlines()]
    last = len(lines) - 1 - lines[::-1].index("### Gates") if "### Gates" in lines else len(lines)  # the last one: worker output comes first
    body = [l for l in lines[:last] if l.strip() and not l.startswith((">> ", "<< ", "GATE FAILED"))]
    failed = [l for l in lines if l.startswith("GATE FAILED")][-1:]
    if not body and not failed:
        return lines[-15:]
    return ([l for l in body if ERROR_LINE.search(l)][:limit] or body[-15:]) + failed



# What differs between two runs of one failure: an absolute path's folders (temp dirs), hex hashes (one letter at least), :line:col, timings.
# Counts, indexes and ids stay, so fewer failures, cancel[1] against cancel[2] or REQ-F-01 against REQ-F-02 still differ.
RUN_NOISE = ((re.compile(r"(?<![\w.~])(?:/[\w.@+-]+)+/"), "P/"), (re.compile(r"\b(?=[0-9]*[a-f])[0-9a-f]{7,40}\b"), "H"),
             (re.compile(r":\d+|\bline \d+"), ":N"), (re.compile(r"\b\d+(?:\.\d+)?\s?(?:ms|s|sec|secs|seconds|min)\b"), "Ns"))


def fingerprint(out_text):
    """evidence() with every error line and RUN_NOISE masked: two red rounds with the same fingerprint failed the same way (#133)."""
    def mask(line):
        for pattern, to in RUN_NOISE:
            line = pattern.sub(to, line)
        return line
    return tuple(mask(l) for l in evidence(out_text, limit=None))


def spec_red(out_text):
    """(gate label, first FAIL line) when the last red gate is a spec-lint or citation check, else None. The label alone decides, read
    from the last "### Gates" block (gates.py prints it after all command output): output lines are worker-controlled, and one with no
    last newline swallows gates.py's own GATE FAILED line, so a forged one would read as the last (#701)."""
    all_lines = out_text.splitlines() if out_text else []
    at = len(all_lines) - all_lines[::-1].index("### Gates") if "### Gates" in all_lines else len(all_lines)
    failed = []
    for line in all_lines[at:]:
        if line.startswith(ROWS_END):
            break
        row = GATE_ROW.match(line)
        if row and row.group(2).startswith("FAIL"):
            failed.append(row.group(1))
    # the parenthesised description is dropped: specter's own G3 label mentions citations but is the selftest
    if not (failed and SPEC_GATE.search(re.sub(r"\(.*?\)", "", failed[-1]))):
        return None
    lines = evidence(out_text)
    return failed[-1], next((l.strip() for l in lines if l.lstrip().startswith("FAIL ")), lines[-1])


def evidence_text(src):
    """The evidence file's text, or "" when there is none or it cannot be read (the brief then says so)."""
    try:
        return src.read_text(errors="replace") if src is not None and src.is_file() else ""
    except OSError:
        return ""


DECISION_HEAD = re.compile(r"^#{1,6}[ \t]*Decision needed\b", re.I | re.M)  # a writer's or the pass list's stop, read by asks_decision
NONE_ANSWER = re.compile(r"[\s*_-]*(?:none|n/a|no decision(?: needed)?)\b(?: for [^.:\n]*)?[*_]*[ \t]*(?:[.:\n]|$)", re.I)  # "None for X." too (v280 live)


def asks_decision(report):
    """True when a Decision needed section asks something: build.py and passlist.py halt on it. An empty section still halts."""
    for m in DECISION_HEAD.finditer(report):
        body = re.split(r"^#{1,6}[ \t]", report[m.end():].partition("\n")[2], maxsplit=1, flags=re.M)[0]
        if NONE_ANSWER.match(body) and "?" not in body:  # guard: ORCH_SELFTEST_ONLY=o11
            continue  # "None." and its reasons: agents add the section even when told to write it only on a conflict
        return True
    return False


def section(report, heading):
    """The `heading` section of an agent report as capped, stripped lines ([] when it has none). Lines kit/scripts/scan_text.py flags
    read review.MASK; None (withheld whole) when the scanner does not load or more than review.MASK_MAX lines are flagged."""
    lines = report.splitlines()
    start = next((i for i, l in enumerate(lines) if re.match(rf"#{{1,6}}[ \t]*{heading}\b", l, re.I)), None)
    if start is None:
        return []
    body = []
    for l in lines[start + 1:]:
        if re.match(r"#{1,6}[ \t]", l):
            break
        body.append(l)
    raw = [clean(l) for l in "\n".join(body).strip("\n").splitlines()]  # scanned as delivered: clean() can rejoin a phrase
    from scan import load
    from review import MASK, MASK_MAX
    scan = load()
    if scan is None:
        return None
    bad = {n for first, _, _, last in scan.scan("\n".join(raw), []) for n in range(first, last + 1)}
    if len(bad) > MASK_MAX:
        return None
    raw = [MASK if i in bad else l for i, l in enumerate(raw, 1)]
    cut = lambda l: l[:400] + (LINE_CUT if len(l) > 400 else "")
    return [cut(l) for l in raw[:PROPOSAL_LINES]] + ([SECTION_CUT] if len(raw) > PROPOSAL_LINES else [])


def quoted(report, heading, title, intro, none):
    """The brief lines of one agent section: its title, intro and fenced lines, or `none` (the section is absent) or the withheld note."""
    sec = section(report, heading)
    out = ["", f"## {title} (the agents' {intro}, unverified)", "",
           "From the last Builder or Planner report (outbox/ in the work dir); the agents wrote it, check it before you act on it.", ""]
    return out + ([_fence("\n".join(sec))] if sec else [none or "The section is empty."] if sec == []
                  else ["Withheld: kit/scripts/scan_text.py flags it or did not load. Read it in the report with plain file tools."])


def screened(lines):
    """Evidence lines with each line kit/scripts/scan_text.py flags read review.MASK, the rest kept for the reader and the seat
    ([REQ-V180-04]); one withheld note when the scanner does not load."""
    from scan import load
    from review import MASK
    scan = load()
    if scan is None:
        return ["Withheld: kit/scripts/scan_text.py did not load. Read the output file with plain file tools."]
    bad = {n for first, _, _, last in scan.scan("\n".join(lines), []) for n in range(first, last + 1)}  # guard: ORCH_SELFTEST_ONLY=o22
    return [MASK if i in bad else l for i, l in enumerate(lines, 1)]


DECIDED = "## Manager's decision (the seat's record, unverified)"
UP = "## Escalation to the maintainer (the seat's proposals, unverified)"


def decision(record, decided=None, title=DECIDED):
    """The brief lines of one section of a seat's valid answer: its lines as escalation.section quoted them (None: withheld), then
    decided, the line the orchestrator writes so that no answer can claim another seat."""
    body = [_fence("\n".join(record))] if record else ["Withheld: kit/scripts/scan_text.py flags it or did not load. Read it in the report."]
    return ["", title, "", "From the manager seat's report (outbox/ in the work dir); the seat wrote it, check it before you act on it.", ""] \
        + body + (["", decided] if decided else [])


def _what(kind, category, at, note, given=None, out_text=""):
    """The category, cause (escalation.cause of given), rung and (when the seat answered or failed) note lines of What happened."""
    r, why = at or rung(kind), cause(kind, given, out_text)
    return [f"- category: {category}"] + ([f"- cause: {why}"] if why else []) + [RUNG.format(r, "" if r == MAINTAINER else SEAT)] \
        + ([note] if note else [])


def brief(feature, n, reason, kind, rnd, dispatches, cost, sandbox, src, tail, report="", *, at=None, note=None, decision=(), plan=None,
          cause=None):
    """escalation.md text. cost is a ready string; src the evidence file (or None); tail the path lines; report the last
    Builder or Planner report, whose Proposed fix a red gate after the cap carries. at, note and decision come from a seat's
    answer (route.Route.route): the rung it names, a fixed note, its quoted record. plan: the run's plan issue, so the rerun
    command stays in platform mode. cause: the Halt's (escalation.cause reads the evidence for a spec-red gate)."""
    rerun = RUN.format(feature=feature, n=n, sandbox=shlex.quote(str(sandbox))) + (f" --plan {plan}" if plan else "")
    ev = (src.name, src.read_text(errors="replace")) if src is not None and src.is_file() else None
    category, do = action(kind, ev[1] if ev else "", reason)
    out = [f"# Escalation: {feature} task {n}", "", "## What happened", ""] + _what(kind, category, at, note, cause, ev[1] if ev else "") + [
           f"- round: {rnd}", f"- dispatches: {dispatches}", f"- cost so far: {cost}", "- reason:", "", _fence(ends(reason, REASON_CAP)), "",
           "## Do this", "", do, "", AGAIN.format(rerun=rerun), "", "## Evidence", ""]
    out += [f"Output: {ev[0]}", "", _fence("\n".join(screened(evidence(ev[1]))))] if ev else ["No command output for this reason; see the reports below."]
    if category in (GATES, REPEAT):
        out += quoted(report, "Proposed fix", "Proposed fix", "proposal", "None given: the last report has no Proposed fix section.")
    elif kind in ("decision", "box-path") and DECISION_HEAD.search(report):  # box-path: the writer's question and its draft
        out += quoted(report, "Decision needed", "Decision needed", "question", "")
    return "\n".join(out + list(decision) + [""] + tail + [""])


def story_brief(n, stage, h):
    """[REQ-V280-03] A story hold's brief for its seat: What happened and Do this, as brief() writes them, without the task rerun command.
    The reason is fenced: a story reason quotes gh, git and agent output. A hold that names its gate output (h.out) gets brief()'s
    Evidence section from it: the seat's box cannot read the file (#701)."""
    category, do = action(h.kind, "", h.reason)
    text = evidence_text(h.out) if h.out else ""
    shown = _fence("\n".join(screened(evidence(text)))) if text else "The output file is empty or not readable."
    ev = ["## Evidence", "", f"Output: {h.out.name}", "", shown, ""] if h.out else []
    return "\n".join([f"# Escalation: story #{n}, stage {stage}", "", "## What happened", ""] + _what(h.kind, category, None, None, h.cause)
                     + ["- reason:", "", _fence(ends(h.reason, REASON_CAP)), "", "## Do this", "", f"For story #{n}, stage {stage}: {do}", ""] + ev)


def safe_brief(feature, n, reason, kind, *rest, report="", **routed):
    """brief(), or a minimal text when it fails (an unreadable gate output, a bug here): the escalation is never lost."""
    try:
        return brief(feature, n, reason, kind, *rest, report=report, **routed)
    except Exception as e:  # noqa: BLE001 - brief() only formats text; its failure must never lose the escalation
        category, do = action(kind, "", reason)
        return "\n".join([f"# Escalation: {feature} task {n}", ""] + _what(kind, category, routed.get("at"), routed.get("note"), routed.get("cause"))
                          + ["- reason:", "", _fence(ends(reason, REASON_CAP)), "", f"- the brief failed ({type(e).__name__}); next: {do}"]
                          + list(routed.get("decision", ())) + [""] + list(rest[-1]) + [""])


def post_text(feature, n, reason, kind, rnd, dispatches, cost, sandbox, src, outputs, report="", **routed):
    """The brief as the platform gets it: no Paths section (local paths stay local), plus each gate run's first error lines."""
    text = safe_brief(feature, n, reason, kind, rnd, dispatches, cost, sandbox, src, [], report=report, **routed)
    rows = []
    for i, p in enumerate(outputs):
        errs = [l for l in evidence(evidence_text(p)) if ERROR_LINE.search(l) and not l.startswith("GATE FAILED")][:3]
        rows += [f"Round {i}", "", _fence("\n".join(errs)), ""] if errs else []
    return text + ("\n## First gate errors by round\n\n" + "\n".join(rows) if rows else "")


def evidence_file(kind, outputs, reports):
    """Where a kind's evidence lives: the last gate output, or the preflight output; None when it has none."""
    return {"gate": outputs[-1] if outputs else None, "preflight": reports / "preflight.out"}.get(KINDS.get(kind, (0, 0, None))[2])
