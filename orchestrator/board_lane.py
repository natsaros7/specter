"""One story, drawn (v470): its five stations in one row, the same on a card and on its own page (REQ-V470-02, -03); its state line and
what it asks of you; and the page, whose stations open below the row, Build with each task's steps as bars on the task's own clock.
board_stations' lanes and board_journey's timelines in, HTML out. Every journal string goes through esc(); a link is https only."""
import re
from datetime import datetime
from urllib.parse import quote

import board_journey
from board_floor import GHOST, LABEL, STATUS, axis, clock, dur, esc, icon, money, n_of, occ, pct, short, span, tick, took, two
from board_prs import REPO
from board_queue import flagged
from board_stations import at
from board_style import S

ROWS = ("preflight", "passlist", "build", "verify", "gates", "review", "pr")
QUIET = ("preflight", "verify")  # drawn on a task's bars only when they failed; the run page has them always
RELEASE = "then remove <code>specter:escalated</code> from the issue"
DO = {"spec": "Read the spec. Merging its PR starts the build.", "review": "Read the story PR, and merge it when you agree.",
      "decision": "Tick the decision task in the story's tasks.md, by a commit or a PR into its integration branch.",
      "held": f"Fix what it names, {RELEASE}.", "task": f"Read why the task stopped, fix it, {RELEASE}.",
      "pr": "Review the task's PR: the factory goes on once it is merged."}


def when(t, now):
    return clock(t, "%H:%M" if t is not None and datetime.fromtimestamp(t).date() == datetime.fromtimestamp(now).date() else "%d %b %H:%M")


def number(url):
    m = re.search(r"/pull/(\d+)$", url or "")
    return int(m[1]) if m else None


def link(url, text):
    return f'<a href="{esc(url)}" rel="noopener noreferrer">{esc(text)}</a>' if str(url).startswith("https://") else ""


def pr_link(url, text):
    n = number(url)
    return link(url, f"{text}, PR {n}" if n else text) if url else ""


def href(s):
    """The story's page; None when its journals name no usable repository."""
    q = f"?story={int(s['issue'])}"
    return f"/{q}" if not s["repo"] else f"/{q}&repo={quote(s['repo'], safe='/')}" if REPO.fullmatch(s["repo"]) else None


def title(s):
    """The issue's title as the organizer journaled it, else the feature; untrusted: escaped, and marked when scan_text.py flags it."""
    flag = '<span class="flag" title="scan_text.py flagged this title; shown as data">flagged</span>' if s["title"] and flagged(s["title"]) else ""
    return f'{esc(s["title"] or s["feature"])}{flag}'


def spend(s):
    over = ' <span class="c-bad">over the cap</span>' if s["spent"] > s["cap"] else ""
    return f'{esc(money(s["spent"]))} of {esc(money(s["cap"]))}{over}'


# --- the state line, and what to do -------------------------------------------------------------------------------------------

def live_words(s):
    """What a live story is doing: its station, and at Build the task and the step under way."""
    r = next((r for r in s["tasks"] if r["live"]), None)
    step = next((x for x in reversed(r["steps"]) if x["state"] == "live"), None) if r else None
    if step is None:
        return {"spec": "Spec: the Planner is writing it", "build": "Build: the next task is starting",
                "final": "Final checks are running"}.get(at(s), "working")
    doing = {"passlist": "the Inspector writes the pass list", "build": "the Builder is working", "fix": "the Planner is fixing it",
             "gates": "the checks are running", "review": "the Inspector reviews it"}.get(step["kind"], step["label"])
    return f"Build, task {r['n']}: {doing}"


def state_line(s, now):
    why, n = s["why"], (s["esc"] or [{}])[0].get("n")
    if why == "held":
        return S.chip("held", board_journey.clip(board_journey.fold(s["held"]), 200))
    if why == "task":
        return S.chip("bad", f"task {n} stopped and asks you")
    if why:
        num = number(s["prs"][0]["url"]) if s["prs"] else None
        return S.chip("review", {"spec": "Spec approval", "review": "the final review and your merge",
                                 "decision": s["step"].removeprefix("waiting: ") or "a decision",
                                 "pr": f"a task's PR, #{num}" if num else "a task's PR"}[why])
    if s["stage"] == "done":
        n = number(s["story_pr"])
        said = " ".join(x for x in ("merged", s["merged_at"] and when(s["merged_at"], now)) if x)
        return S.chip("dest", said + (f", PR {n}" if n else ""))
    if s["stage"] == "stopped":
        return S.chip("stopped", "its spec PR was closed" if s["spec_pr"] else None)
    label = next(x["label"] for x in s["stations"] if x["k"] == at(s))
    return S.chip("now", live_words(s)) if s["live"] else S.chip("waiting", f"between runs, next is {label}")


def ask_link(s):
    """The one PR to read when the story waits."""
    if s["why"] == "spec":
        return pr_link(s["spec_pr"], "Read the spec")
    if s["why"] == "review":
        return pr_link(s["story_pr"], "Read the story")
    return pr_link(s["prs"][0]["url"], "Read it") if s["why"] == "pr" else ""


def do(s):
    if not s["why"]:
        return ""
    e = next((e for e in s["esc"] if e.get("category") and e.get("action")), None) if s["why"] == "task" else None
    text = f'<b>{esc(e["category"])}.</b> {esc(e["action"])}' if e else DO[s["why"]]
    return f'<div class="do"><span class="hand">Do this</span><p>{text}</p></div>'


# --- the five stations ----------------------------------------------------------------------------------------------------------

def times(x, now):
    """A station's lines: its time, its cost, or the word that stands for them."""
    if x["f"] == "now" and x["since"] is not None:
        first = f'<span{tick(True, x["since"])}>{esc(dur(now - x["since"]))}</span> so far'
    elif x["k"] == "ok":
        first = f'since {esc(when(x.get("at"), now))}' if x["f"] == "review" and x.get("at") else f'waited {esc(dur(x["s"]))}' if x["s"] is not None else ""
    elif x["k"] == "merge":
        first = esc(when(x.get("at"), now)) if x["f"] == "dest" and x.get("at") else ""
    else:
        first = esc(dur(x["s"])) + (" so far" if x["f"] == "now" else "") if x["s"] is not None else ""
    return [t for t in (first, esc(money(x["cost"])) if x["cost"] is not None else "", esc(x["note"])) if t]


def row(s, now, opened=None):
    """The stations of one story; opened: the one that starts open, which makes them buttons."""
    out = []
    for x in s["stations"]:
        who = x["who"] + (f' · {short(x["model"])}' if x.get("model") else "")
        inner = (f'{GHOST}{icon(x["f"], "star")}<b class="hand sn">{esc(x["label"])}</b><span class="who">{two(who)}</span>'
                 f'<span class="mt mono">{"<br>".join(times(x, now))}</span>')
        cell = (f'<button type="button" class="sb" data-s="{x["k"]}" aria-pressed="{"true" if x["k"] == opened else "false"}">{inner}</button>' if opened
                else f'<div class="sb">{inner}</div>')
        cur = ' aria-current="step"' if x["f"] == "now" else ""
        out.append(f'<li class="st {x["f"]}" data-station="{x["k"]}"{cur}>{cell}</li>')
    return f'<ol class="sts sf">{"".join(out)}</ol>'


# --- a task's steps on its own clock -----------------------------------------------------------------------------------------------

def said(tl, k, steps):
    """The words at the end of a row: how long, what it cost, what came out."""
    last, t_end = steps[-1], span(tl)[0]
    cost = [s["cost"] for s in steps if s["cost"] is not None]
    fixes = sum(1 for s in steps if s["r"])
    word = {"passlist": "written" if last["f"] == "done" else last["note"],
            "build": n_of(fixes, "fix round") if fixes else "" if last["f"] == "done" else last["note"],
            "pr": last["note"]}.get(k, last["note"])
    word = "running" if last["f"] == "now" else word
    if k == "pr" and tl["pr"]:
        word = f"PR #{tl['pr']}"
    return " · ".join(x for x in (dur(sum(took(s, t_end) for s in steps)) + (" so far" if last["f"] == "now" else ""),
                                  money(sum(cost)) if cost else "", word) if x)


def bars(tl):
    _, d = span(tl)
    rows = []
    for k in ROWS:
        steps = [s for s in occ(tl, k) if s["s"] is not None]
        if k in QUIET and not any(s["f"] == "bad" for s in steps):
            continue
        f = steps[-1]["f"] if steps else "todo"
        who = steps[-1]["who"] + (f' · {short(steps[-1]["model"])}' if steps[-1]["model"] else "") if steps else ""
        marks = "".join(f'<span class="bar {s["f"]}" style="left:{pct(s["s"], d)};width:{pct(took(s, span(tl)[0]), d)}"></span>' for s in steps)
        rows.append(f'<div class="row {f}" data-k="{k}"><div class="rl">{icon(f)}<span>'
                    f'<b class="hand">{esc(LABEL[k])}</b><span class="who">{esc(who)}</span></span></div>'
                    f'<div class="tr">{marks}</div><div class="rs">{esc(said(tl, k, steps)) if steps else ""}</div></div>')
    return f'<div class="trace"><div class="axis">{axis(tl, d)}</div><div class="rows">{"".join(rows)}</div></div>'


def task_chip(tl):
    key = STATUS.get(tl["outcome"], "bad")
    return S.chip(key, {"now": None, "dest": f"PR #{tl['pr']}" if tl["pr"] else None}.get(key, tl["outcome"] if key == "bad" else None))


def task(tl, opened, served):
    reds = sum(1 for s in tl["steps"] if s["k"] == "gates" and s["f"] == "bad")
    fixes = sum(1 for s in tl["steps"] if s["k"] == "build" and s["r"] and s["s"] is not None)
    loop = f'<p class="hand c-bad">a red check went back to Build · {n_of(fixes, "fix round")}</p>' if reds and fixes else ""
    why = f'<p class="muted">{esc(tl["reason"])}</p>' if tl["reason"] else ""
    run = f'<p><a class="btn" href="/?run={esc(tl["id"])}">Tool calls and replay</a></p>' if served else ""
    name = f': {esc(tl["title"])}' if tl["title"] else ""
    return (f'<details class="task" id="t-{esc(tl["id"])}"{" open" if opened else ""}><summary><b class="hand">Task {esc(tl["n"])}{name}</b>'
            f'<span class="rm">{task_chip(tl)}'
            f'<span class="du">{esc(dur((tl["t1"] or 0) - (tl["t0"] or 0)))} · {esc(money(tl["cost"]))}</span></span></summary>'
            f'{why}{bars(tl) if tl["t0"] is not None else ""}{loop}{run}</details>')


# --- the story's page ------------------------------------------------------------------------------------------------------------------

def default(s):
    """The station that starts open: the one the story is at, or Build once it is done."""
    return "build" if s["stage"] == "done" else at(s)


SAY = {("spec", "done"): "The Planner wrote the spec.", ("spec", "now"): "The Planner is writing the spec.",
       ("ok", "todo"): "Asks you once the spec is written.",
       ("ok", "done"): "You approved the spec.", ("ok", "review"): "The spec is ready for you. No agent works while it waits.",
       ("build", "todo"): "Starts after your OK. Each task shows here as it runs.", ("final", "todo"): "The repository's own checks, on all tasks together.",
       ("final", "now"): "The repository's own checks run on all tasks together.", ("merge", "todo"): "Nothing reaches the default branch without you.",
       ("merge", "review"): "Every task and check is done. The story PR waits for you.", ("merge", "dest"): "The story is merged."}


def pane(s, x, opened, timelines, now, served, esc_item):
    """One station's details."""
    k, body = x["k"], []
    text = SAY.get((k, x["f"]), "")
    if x["note"]:
        text = "Between runs: the organizer's next pass goes on from here."
    if k == "final" and x["f"] == "done":
        text = "The checks passed on all tasks together." if x.get("rc") == 0 else ""
    if text and not (k == "build" and timelines):
        body.append(f'<p class="muted">{esc(text)}</p>')
    if x["f"] in ("bad", "stopped") and s["held"]:
        body.append(f'<p class="c-bad">{esc(board_journey.fold(s["held"]))}</p>')
    body.append({"spec": pr_link(s["spec_pr"], "Open the spec"), "ok": pr_link(s["spec_pr"], "Open the spec"),
                 "merge": pr_link(s["story_pr"], "Open the story")}.get(k, ""))
    if k == "build":
        body += [esc_item(r) for r in s["esc"]]
        red = lambda tl: any(z["k"] == "gates" and z["f"] == "bad" for z in tl["steps"])
        body += [task(tl, tl["live"] or i == len(timelines) - 1 or red(tl), served) for i, tl in enumerate(timelines)]
    flat = " · ".join([esc(x["who"] + (f' · {x["model"]}' if x.get("model") else "")), *times(x, now)])
    return (f'<section class="panel pane" data-p="{k}"{"" if k == opened else " hidden"}><div class="rh"><h3 class="hand">{esc(x["label"])}</h3>'
            f'<span class="mono faint">{flat}</span></div>{"".join(body)}</section>')


def page(s, timelines, now, served, esc_item):
    """One story: its line, its stations as buttons, and the open one's details; SCRIPT opens the one clicked and keeps it."""
    opened = default(s)
    picked = f' · started {esc(when(s["start"], now))}' if s["start"] is not None else ""
    head = (f'<div class="shead"><p class="mono faint">story #{esc(s["issue"])} · {spend(s)}{picked}</p><h2>{title(s)}</h2>'
            f'<p class="sl">{state_line(s, now)}</p>{do(s) if s["why"] != "task" else ""}<p>{ask_link(s)}</p></div>')
    panes = "".join(pane(s, x, opened, timelines, now, served, esc_item) for x in s["stations"])
    return (f'<p class="back"><a href="/">All stories</a></p>{head}'
            f'<section class="panel lane" id="lane" data-at="{opened}" aria-label="The story, station by station">'
            f'<div class="zl hand">the story</div>{row(s, now, opened)}</section>{panes}')
