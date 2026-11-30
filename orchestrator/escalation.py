"""The Foreman's escalation brief: no AI. Every Halt(1, ...) names its kind; the kind gives the category and the one next action."""
import os
import re
import shlex
from pathlib import Path

INFRA, DECISION, GATES, REVIEW, TRIP, UNEXPECTED = ("infra fault", "decision needed", "gates red after the cap", "review blockers",
                                                    "trust or security tripwire", "unexpected state")
RUN = "python3 " + shlex.quote(str(Path(__file__).with_name("specter_run.py"))) + " task {feature} {n} --sandbox {sandbox}"
AGAIN = ("A rerun (`{rerun}`; add `--config` if this run used one) starts a new run from the sandbox's current base. Fix things in the "
         "sandbox and commit them: the kept worktree is lost on rerun. Read the kept worktree with plain file tools only, never git, "
         "a build or an IDE: an agent may have planted repo config in it.")
# kind -> (category, next action, evidence file). Evidence: "gate" = the last gate output, "preflight" = reports/preflight.out.
KINDS = {
    "infra": (INFRA, "fix the cause named in the reason", None),
    "docker": (INFRA, "{docker}", "gate"),
    "preflight": (INFRA, "read the preflight output below and fix what it reports", "preflight"),
    "gates": (GATES, "read the failing output below; fix the spec or the code in the sandbox", "gate"),
    "gate-limit": (GATES, "a gate hung or flooded its output: read the tail of the gate output below, fix the test or the code in the sandbox", "gate"),
    "review": (REVIEW, "read the blocker rows of the last review in reports/ (review-N.md); fix them in the sandbox or amend the spec", None),
    "review-shape": (UNEXPECTED, "the reviewer's report is not in the expected shape: read the last review-N.md in reports/", None),
    "tripwire": (TRIP, "do not rerun until you know who put the path named in the reason there (worktree paths are in the kept task worktree; report and outbox paths are under outbox/ and reports/ in the work dir)", None),
    "decision": (DECISION, "decide what the task or the sandbox needs (spec wording, a raised limit, another sandbox path)", None),
    "unexpected": (UNEXPECTED, "read the reports and the journal named below; if the cause is not clear, keep the work dir and ask for a diagnosis", None),
}
ERROR_LINE = re.compile(r"^\[ERROR\]|\bERROR\b|\bFAILED\b|\bFAIL\b|BUILD FAILURE|Traceback|^E\s|\w+(Error|Exception)\b|(Failures|Errors): [1-9]")
UNSAFE = re.compile("[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069\u200b-\u200f\u2060-\u2064\ufeff]")  # C0 and C1 controls (newline too), bidi overrides, zero-width characters


def clean(text, cap=None):
    """Agent- or gate-derived text: control and bidi characters stripped, optionally capped."""
    text = UNSAFE.sub("", text)
    return text[:cap] if cap else text


def docker_action():
    """Which Docker override is set, never its value: a stale one makes `docker context use` a no-op."""
    set_ = [v for v in ("DOCKER_HOST", "DOCKER_CONTEXT") if os.environ.get(v)]
    return ((" and ".join(set_) + " is set in this shell and overrides the Docker context: unset or fix it, then ") if set_ else "")\
        + "run `docker context ls`, `docker context use <your Docker context>` (or start Docker)"


def action(kind):
    """(category, next action) of a kind; a kind nobody mapped is an unexpected state."""
    category, text, _ = KINDS.get(kind) or KINDS["unexpected"]
    text = text.replace("{docker}", docker_action())
    return category, text[0].upper() + text[1:] + "."


def _fence(text):
    return "```text\n" + text.replace("```", "'''") + "\n```"


def evidence(out_text):
    """The failing command's output (gates.py merges its stderr into gate-N.out, ahead of the "### Gates" summary): its first 15
    error-looking lines, else its last 15, then the last GATE FAILED line. Without command output the summary block is shown."""
    lines = [clean(l, 200) for l in out_text.splitlines()]
    last = len(lines) - 1 - lines[::-1].index("### Gates") if "### Gates" in lines else len(lines)  # the last one: worker output comes first
    body = [l for l in lines[:last] if l.strip() and not l.startswith((">> ", "GATE FAILED"))]
    failed = [l for l in lines if l.startswith("GATE FAILED")][-1:]
    if not body and not failed:
        return lines[-15:]
    return ([l for l in body if ERROR_LINE.search(l)][:15] or body[-15:]) + failed


def brief(feature, n, reason, kind, rnd, dispatches, cost, sandbox, src, tail):
    """escalation.md text. cost is a ready string; src the evidence file (or None); tail the path lines."""
    category, do = action(kind)
    rerun = RUN.format(feature=feature, n=n, sandbox=shlex.quote(str(sandbox)))
    ev = (src.name, src.read_text(errors="replace")) if src is not None and src.is_file() else None
    out = [f"# Escalation: {feature} task {n}", "", "## What happened", "", f"- category: {category}", f"- round: {rnd}",
           f"- dispatches: {dispatches}", f"- cost so far: {cost}", "- reason:", "", _fence(clean(reason, 300)), "",
           "## Do this", "", do, "", AGAIN.format(rerun=rerun), "", "## Evidence", ""]
    out += [f"Output: {ev[0]}", "", _fence("\n".join(evidence(ev[1])))] if ev else ["No command output for this reason; see the reports below."]
    return "\n".join(out + [""] + tail + [""])


def safe_brief(feature, n, reason, kind, *rest):
    """brief(), or a minimal text when it fails (an unreadable gate output, a bug here): the escalation is never lost."""
    try:
        return brief(feature, n, reason, kind, *rest)
    except Exception as e:
        category, do = action(kind)
        return "\n".join([f"# Escalation: {feature} task {n}", "", f"- category: {category}", "- reason:", "", _fence(clean(reason, 300)), "",
                          f"- the brief failed ({type(e).__name__}); next: {do}", ""] + list(rest[-1]) + [""])


def evidence_file(kind, outputs, reports):
    """Where a kind's evidence lives: the last gate output, or the preflight output; None when it has none."""
    return {"gate": outputs[-1] if outputs else None, "preflight": reports / "preflight.out"}.get(KINDS.get(kind, (0, 0, None))[2])
