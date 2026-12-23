"""Up next on the rail (v390, REQ-V390-03): the organizer's own pick order as its newest pass journaled it (board_story.up_next),
never an order the board works out. The story it carries next on one line, then each waiting story with its one-word reason and
pick time. Titles are untrusted: escaped, and marked when scan_text.py flags them, as the queue does. Stdlib only, no network."""
import time

from board_floor import clock, esc
from board_queue import flagged
from board_style import S

KEY = {"held": "bad", "stopped": "stopped", "done": "done", "guarded": "review", "queued": "waiting"}  # reason -> state mark
SHOWN = 5  # waiting stories in sight; the rest fold
HINT = ('<h3>Up next</h3><p class="more">No pick order journaled yet; the organizer writes one on each pass, '
        '<code>organize.py --survey</code> on demand.</p>')


def when(t, now):
    return "" if t is None else clock(t, "%H:%M" if time.localtime(t)[:3] == time.localtime(now)[:3] else "%d %b %H:%M")


def reason(why):
    """The state's star with the reason's own word: held, stopped, done, guarded or queued."""
    return (f'<span class="chip c-{KEY[why]}"><svg width="18" height="18" viewBox="-9 -9 18 18" aria-hidden="true">{S.glyph(KEY[why])}'
            f'</svg>{why}</span>')


def story(p, now, tag="li"):
    flag = '<span class="flag" title="scan_text.py flagged this title; shown as data">flagged</span>' if flagged(p["title"]) else ""
    mark = "" if p["why"] == "next" else reason(p["why"])
    picked = f'<span class="du">picked {esc(when(p["at"], now))}</span>' if p["at"] is not None else ""
    return (f'<{tag} class="nx"><div class="rn">#{esc(p["issue"])} {esc(p["title"])}{flag}</div>'
            f'<div class="rm">{mark}{picked}</div></{tag}>')


def repo(u, now, named):
    nxt = next((p for p in u["picks"] if p["why"] == "next"), None)
    wait = [p for p in u["picks"] if p is not nxt]
    head = (story(nxt, now, "div") if nxt else '<p class="more">nothing to carry: every pick waits</p>')
    items = lambda ps: "".join(story(p, now) for p in ps)
    rest = wait[SHOWN:]
    return (f'<section class="upnext" aria-label="Up next"><h3>Up next</h3>'
            f'<span class="mono">{esc(u["repo"]) + " · " if named else ""}as of {esc(when(u["at"], now)) or "?"}</span>{head}'
            + (f'<ul class="waits">{items(wait[:SHOWN])}</ul>' if wait else "")
            + (f'<details><summary>{len(rest)} more waiting</summary><ul class="waits">{items(rest)}</ul></details>' if rest else "")
            + "</section>")


def block(nexts, now):
    """nexts: board_story.up_next's list; the repo is named only when there are several."""
    return "".join(repo(u, now, len(nexts) > 1) for u in nexts) if nexts else HINT
