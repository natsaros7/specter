"""The organizer's verdict on one pick (v390, REQ-V390-01): the one rule organize.py#Organizer.choose decides by and the
board shows. Pure: every platform fact comes in as a callable, asked only when the order reaches it, so the organizer makes
the same calls in the same order as before. Stdlib only."""
import re

SPEC_LINE = re.compile(r"^Spec:[ \t]*(\S+)[ \t\r]*$", re.M)
TITLE_MAX = 120  # an issue title as journaled: untrusted text, cut; the board escapes it
WHY = ("next", "queued", "held", "stopped", "done", "guarded", "waiting")  # verdict() and row() words, the board's too


def verdict(at, issue, held, marker, merged, guarded):
    """(why, marker comment, marker fields) of a pick: why is held, stopped, done, guarded or next.
    at: the pick time; issue: the issue dict; held: Organizer.held's answer; marker() -> (comment, fields);
    merged(fields) -> the story PR merged; guarded() -> the card names only guarded paths (Operations.card_guarded)."""
    if held:
        return "held", None, {}
    found, m = marker()
    if m.get("stopped") and at <= m["stopped"]:
        return "stopped", found, m
    if m.get("stopped"):
        m = {}  # a pick newer than the stop restarts the story at the spec step, its frozen feature cleared
    if m.get("story_pr") and merged(m):
        return "done", found, m
    if not m.get("feature") and not SPEC_LINE.search(issue.get("body") or "") and guarded():  # guard: ORCH_SELFTEST_ONLY=o30
        return "guarded", found, m  # a card naming only guarded paths: no spec dispatch (REQ-V260-03)
    return "next", found, m


def waits(stage, step):
    """True when only the maintainer moves the story on: a spec to approve, a decision task, the story PR to read, a closed spec PR."""
    return stage == "stopped" or stage in ("spec-review", "decision", "review") and step.startswith("waiting:")


def onward(past, issue, stage, step):
    """organize's exit 0: before it, the last line that sends the driver past this story when only the maintainer moves it."""
    if waits(stage, step):
        print(f"next-pick: --past {','.join(map(str, (*past, issue)))}")
    return 0


def past_of(text):
    """--past's issue numbers; anything else in it is dropped."""
    return tuple(int(n) for n in text.split(",") if n.isascii() and n.isdigit())


def row(at, issue, why):
    """One pick as the up_next journal line carries it (REQ-V390-02)."""
    title = issue.get("title")
    return {"issue": issue["number"], "title": (title if isinstance(title, str) else "")[:TITLE_MAX], "at": at, "why": why}
