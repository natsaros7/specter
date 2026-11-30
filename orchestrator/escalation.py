"""The Foreman's escalation brief: no AI. Maps every halt reason to a category and one next action, and builds escalation.md."""
import re

INFRA, DECISION, GATES, REVIEW, TRIP, UNEXPECTED = ("infra fault", "decision needed", "gates red after the cap", "review blockers",
                                                    "trust or security tripwire", "unexpected state")
RERUN = "python3 orchestrator/specter_run.py task {feature} {n} --sandbox {sandbox}"
AGAIN = "A rerun starts a new run from the pass list at the sandbox's current base; this run's worktrees stay as evidence."
FIX_RERUN = "read the evidence below and the reports; fix the spec or the code by hand, or rerun after a fix"
INSPECT = "inspect the named path in the kept worktree; do not rerun until you know who put it there"
DOCKER = "run `docker context use colima` (or start Docker), then rerun `" + RERUN + "`"
RETRY = "fix the cause named above, then rerun `" + RERUN + "`"
# (reason regex matched at the start, category, next action, shows the last gate output). First match wins.
TABLE = [
    (r"environment", INFRA, DOCKER, True),
    (r"gate container:|gates timed out|gate output over|gates exited", INFRA, "check Docker and the gate output named above (`docker info`), then rerun `" + RERUN + "`", True),
    (r"gates still red after", GATES, FIX_RERUN, True),
    (r"review blockers remain after", REVIEW, "read the last review's blocker rows in reports/ (review-N.md); fix them by hand or amend the spec, then rerun `" + RERUN + "`", False),
    (r"(worker (changed|committed)|nested repository planted|task worktree has an unreadable|symlink or gitlink|trust path touched|reviewer edited code"
     r"|report is not a regular file|report too large|outbox .* planted|green gate output must end)", TRIP, INSPECT, False),
    (r"(max_dispatches|STOP file|vague acceptance|gates:|.*missing at base|not ready|the generator's report has no ### Behaviour"
     r"|.* is the sandbox's|sandbox config rewrites|.* exists and was not made by specter)", DECISION,
     "decide what the task or sandbox needs (spec wording, a raised limit, another sandbox path), then rerun `" + RERUN + "`", False),
    (r"(malformed review|incomplete review|the reviewer's|the last gate output has no)", UNEXPECTED,
     "the reviewer's report is not in the expected shape: read the last review-N.md in reports/, then rerun `" + RERUN + "` (it is a fresh review)", False),
    (r"(cannot read the base|git .* failed|cannot locate the git common|cannot create (a|the reviewer) worktree|dispatch failed|timeout after"
     r"|\w+ exited |.* failed to run|tiers.py exited|sort_diff.py exited|cannot mark|trust check failed to run)", INFRA, RETRY, False),
]
FALLBACK = (UNEXPECTED, "read the reports and journal named below; if the cause is not clear, keep the work dir and ask for a diagnosis before rerunning", False)
ERROR_LINE = re.compile(r"error|FAIL|Exception|BUILD FAILURE", re.I)


def classify(reason):
    """(category, action template, shows gate output) of a halt reason; unmapped reasons are an unexpected state."""
    return next(((c, a, g) for p, c, a, g in TABLE if re.match(p, reason)), FALLBACK)


def clean(text, cap):
    """Agent- or gate-derived text: control characters (newline too) stripped, capped."""
    return re.sub(r"[\x00-\x1f\x7f]", "", text)[:cap]


def _fence(text):
    return "```text\n" + text.replace("```", "'''") + "\n```"


def evidence(out_text):
    """The failing command's output (gates.py merges its stderr into gate-N.out, ahead of the "### Gates" summary): the
    GATE FAILED line, then the first 15 error-looking lines, else the last 15 lines. Without command output, the summary block is shown."""
    lines = [clean(l, 200) for l in out_text.splitlines()]
    body = lines[:lines.index("### Gates")] if "### Gates" in lines else lines
    body = [l for l in body if l.strip() and not l.startswith(">> ")] or lines
    failed = [l for l in body if l.startswith("GATE FAILED")][:1]
    rest = [l for l in body if l not in failed]
    return (([l for l in rest if ERROR_LINE.search(l)][:15] or rest[-15:]) + failed)


def brief(feature, n, reason, rnd, dispatches, cost, sandbox, last_gate, lines_tail):
    """escalation.md text. cost is a ready string; sandbox the repo path; last_gate (name, text) or None."""
    category, action, gate = classify(reason)
    do = action.format(feature=feature, n=n, sandbox=sandbox)
    out = [f"# Escalation: {feature} task {n}", "", "## What happened", "", f"- category: {category}", f"- round: {rnd}",
           f"- dispatches: {dispatches}", f"- cost so far: {cost}", "- reason:", "", _fence(clean(reason, 300)), "",
           "## Do this", "", do[0].upper() + do[1:] + ".", "", AGAIN, "", "## Evidence", ""]
    if gate and last_gate:
        out += [f"Last gate output: {last_gate[0]}", "", _fence("\n".join(evidence(last_gate[1])))]
    else:
        out.append("No gate evidence for this reason; see the reports below.")
    return category, do, "\n".join(out + [""] + lines_tail + [""])
