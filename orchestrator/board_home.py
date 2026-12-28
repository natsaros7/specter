"""The control room's front page (v470, REQ-V470-02, -08): the stories that wait on you, those worked on now, those finished today;
then, folded, the pick order, the runs that belong to no story and the older stories. Also the cards of what waits: an escalated
task and a pull request. board_model's dicts in, HTML out; every untrusted value goes through esc()."""
import board_journey
import board_lane
import board_prs
from board_floor import STATUS, clock, dur, esc, icon, money, n_of, tick
from board_gates import gate_id
from board_model import MAX_RUNS
from board_style import S

chip = S.chip


# --- one run, in a line ---------------------------------------------------------------------------------------------------------

def where(r):
    """The step a live run is on, or an escalated or stopped run fell at: `Review, round 1`; None when it has none."""
    want = "live" if r["live"] else "bad"  # the run's own end marker (Escalated, Stopped) is not where it fell
    s = next((s for s in reversed(r["steps"]) if s["state"] == want and s["kind"] not in ("escalated", "stopped")), None)
    return None if s is None else s["label"] + ("" if s["round"] is None else f', round {s["round"]}')


def run_chip(r):
    key = STATUS.get(r["outcome"], "bad")
    at = where(r) if key in ("now", "bad", "stopped") else None
    return chip(key, None if at is None else at if key == "now" else f"at {at}")


def todo(r):
    """The brief's category and next action, when the journal carries them (orchestrator escalations since #125)."""
    return (f'<div class="do"><span class="hand">Do this</span><p><b>{esc(r["category"])}.</b> {esc(r["action"])}</p></div>'
            if r.get("category") and r.get("action") else "")


def gate_cell(name, st):
    key = {"ok": "done", "bad": "bad", "live": "now"}.get(st, "todo")
    return f'<span class="g" title="{esc(name)}">{icon(key)}<span class="mono">{esc(gate_id(name))}</span></span>'


def follow_link(rid, served, inner, cur=False):
    """A served page opens a run by ?run=<id>; the static board.html shows the newest run only, so its list does not link."""
    attr = ' aria-current="page"' if cur else ""
    return (f'<a class="ri" href="?run={esc(rid)}"{attr}>{inner}</a>' if served else f'<div class="ri"{attr}>{inner}</div>')


def rail_item(r, served, cur, quiet=False):
    inner = (f'<div class="rn">{esc(r["feature"])} · task {esc(r["n"])}</div>'
             f'<div class="rm">{run_chip(r)}<span class="du"{tick(r["live"], r["start"])}>{esc(dur(r["wall"]))}</span></div>'
             + ('<p class="c-bad">quiet: no journal line or agent output for 10 minutes</p>' if quiet else ""))
    return f'<li>{follow_link(r["id"], served, inner, cur)}</li>'


# --- what waits: an escalated task, a pull request ----------------------------------------------------------------------------

def pr_item(p):
    title = f'#{esc(p["number"])} {esc(p["title"])}'
    url = p["url"]
    link = f'<a href="{esc(url)}" rel="noopener noreferrer">{title}</a>' if url.startswith("https://") else title
    old = p.get("stale") and ("as of " + clock(p["fetched"], "%d %b") if p.get("fetched") else "of unknown age")
    said = " · ".join(esc(x) for x in (p["author"], p.get("why"), old) if x)
    return f'<div class="pr{" stale" if p.get("stale") else ""}"><span>{link} <span class="muted">{said}</span></span>{chip("review")}</div>'


def prs_asof(fetched, now):
    """REQ-V400-02: how old the PR list is, and the command that refreshes it."""
    f = list(fetched.values())
    o = min(f) if f and None not in f else None
    when = ("PRs never fetched" if not f else "PRs of unknown age" if o is None
            else f'PRs as of {clock(o, "%H:%M" if now - o < 43200 else "%d %b %H:%M")}' + (" (over a day old)" if now - o > board_prs.STALE_S else ""))
    return f'<p class="mono faint">{when} · refresh with <code>board --refresh-prs</code></p>'


def trail(r):
    """One row per round that ran gates: what the round did and each gate's mark."""
    rows = []
    for s in r["steps"]:
        if s["kind"] == "gates" and s["gates"]:
            said = f'<div>{esc(s["note"])}</div>' if s["note"] else ""
            rows.append(f'<div class="trail"><div><div class="mono faint">round {esc(s["round"] or 0)} · Gates</div>{said}</div>'
                        f'<div class="gates">{"".join(gate_cell(n, st) for n, st in s["gates"])}</div></div>')
    return "".join(rows)


def where_work(work, state):
    """The work dir as the page shows it: home read as ~, else from the state dir; never the machine's own path."""
    p, root = board_journey.fold(str(work)), (state or "").rstrip("/") + "/"
    return p[len(root):] if len(root) > 1 and p.startswith(root) else p


def esc_item(r, served, state=None):
    when = clock(r.get("ended"), "%d %b %H:%M")  # the escalated line's own time: a seat may write lines after it (REQ-V370-08)
    held = " · before the task started" if r.get("prestart") else ""  # REQ-V370-10: resume held it, or it failed first
    name = f'{esc(r["feature"])} · task {esc(r["n"])}{held}'
    name = f'<a href="?run={esc(r["id"])}">{name}</a>' if served and not r.get("prestart") else name
    mark = chip("review", when or None) if held else chip("bad", ("escalated " + when).strip())
    return (f'<article class="esc"><div class="rh"><div><div class="mono faint">{name}</div>'
            f'<h3>{esc(board_journey.fold(str(r["reason"])))}</h3></div>{mark}'
            f'</div>{todo(r)}{trail(r)}<code>{esc(where_work(r["work"], state))}/escalation.md</code></article>')


# --- the stories ----------------------------------------------------------------------------------------------------------------

def card(b, s, served, quiet=()):
    """One story: its title and spend, its state, what it asks of you, its stations."""
    to = board_lane.href(s) if served else None
    open_ = f'<a class="btn" href="{esc(to)}">Open the story</a>' if to else ""
    still = '<p class="c-bad">quiet: no journal line or agent output for 10 minutes</p>' if any(r["id"] in quiet for r in s["tasks"]) else ""
    foot = " ".join(x for x in (open_, board_lane.ask_link(s)) if x)
    return (f'<article class="panel card{" asks" if s["section"] == "wait" else ""}"><div class="rh"><h3>{board_lane.title(s)} '
            f'<span class="mono faint">#{esc(s["issue"])}{esc(" · " + s["repo"].split("/")[-1]) if b["repos"] > 1 and s["repo"] else ""}</span></h3>'
            f'<span class="mono muted">{board_lane.spend(s)}</span></div><p class="sl">{board_lane.state_line(s, b["now"])}</p>{still}{board_lane.do(s)}'
            f'{board_lane.row(s, b["now"])}{f"""<p class="foot">{foot}</p>""" if foot else ""}</article>')


def stories(b, served, quiet=()):
    """REQ-V470-02: the three sections, in order; every story of today is in exactly one."""
    of = lambda k: "".join(card(b, s, served, quiet) for s in b["stories"] if s["section"] == k)
    asks = of("wait") + "".join(esc_item(r, served, b.get("state")) for r in b["loose_esc"]) + "".join(map(pr_item, b["loose_prs"]))
    return (f'<section id="waiting" class="sec waiting"><div class="rh"><h2>Waiting on you</h2><span class="mono c-now">{b["waits"]}</span></div>'
            f'{asks or """<p class="muted">Nothing is waiting on you.</p>"""}{prs_asof(b.get("prs_fetched") or {}, b["now"])}</section>'
            f'<section id="working" class="sec"><h2>Working now</h2>{of("work") or """<p class="muted">No story is being worked on.</p>"""}</section>'
            f'<section id="finished" class="sec"><h2>Finished today</h2>{of("done") or """<p class="muted">No story finished today.</p>"""}</section>')


# --- the folds under them ---------------------------------------------------------------------------------------------------------

def runs(b, cur, served, quiet=()):
    """REQ-V470-04: the task runs no story holds: live first, then today's, the older ones folded. Nothing when every
    run belongs to a story."""
    if not b["loose"] and b["lanes"]:
        return ""
    rs = ([r for r in b["loose"] if r["live"]] + [r for r in b["loose"] if not r["live"]])[:MAX_RUNS]
    ids = {r["id"] for r in b["runs_today"]}
    recent, older = [r for r in rs if r["live"] or r["id"] in ids], [r for r in rs if not (r["live"] or r["id"] in ids)]
    items = lambda xs: "".join(rail_item(r, served, r["id"] == cur, r["id"] in quiet) for r in xs)
    inner = (f'<ul>{items(recent)}</ul>' if recent else '<p class="more">No run today.</p>' if rs else
             '<p class="more">No run yet.</p>')
    if older:
        opened = " open" if any(r["id"] == cur for r in older) else ""  # the followed run stays in sight
        inner += f'<details id="older-runs"{opened}><summary>Older runs ({len(older)})</summary><ul>{items(older)}</ul></details>'
    up = " open" if any(r["live"] for r in rs) or any(r["id"] == cur for r in rs) or not b["lanes"] else ""
    return (f'<details class="panel fold" id="loose"{up}><summary>Runs without a story ({len(b["loose"])})</summary><div class="rail">{inner}</div></details>')


def older_stories(b, served):
    """The stories of other days, a line each: their page still opens."""
    out = []
    for s in (s for s in b["lanes"] if s["section"] == "older"):
        to = board_lane.href(s) if served else None
        name = f'{board_lane.title(s)} <span class="du">#{esc(s["issue"])}</span>'
        name = f'<a href="{esc(to)}">{name}</a>' if to else name
        out.append(f'<li class="ri">{name} <span class="du">{esc(clock(s["last"], "%d %b"))} · {board_lane.spend(s)}</span></li>')
    return (f'<details class="panel fold" id="older-stories"><summary>Older stories ({len(out)})</summary>'
            f'<div class="rail"><ul>{"".join(out)}</ul></div></details>'
            if out else "")


def folds(b, cur, served, quiet=()):
    nxt = f'<details class="panel fold" id="next"><summary>Up next</summary><div class="rail">{b["next_rail"]}</div></details>' if b.get("next_rail") else ""
    return nxt + runs(b, cur, served, quiet) + older_stories(b, served)
