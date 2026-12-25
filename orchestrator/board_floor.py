"""The followed task, drawn (v380): the floor (one line of stations from the story's pick to its close, the ghost on the open
one, the loop a red check takes back to Build) and the trace under it (one row per run station on the run's real clock, a
tick per tool call, a playhead, the station under it opened inline). board_journey's timeline in, HTML out; the same
timeline goes into the page as inert JSON for SCRIPT's replay. Every journal, stream and report string goes through esc()."""
import json
import math
import re
import time
from html import escape

from board_style import S

STATIONS = (("pick", "Pick", "story"), ("spec", "Spec", "story"), ("approval", "Approval", "story"), ("preflight", "Preflight", "run"),
            ("passlist", "Pass list", "run"), ("build", "Build", "run"), ("verify", "Verify", "run"), ("gates", "Gates", "run"),
            ("review", "Review", "run"), ("pr", "PR", "run"), ("bar", "Merge", "after"), ("close", "Close", "after"))
ZONES = (("story", "the story"), ("run", "this task's run"), ("after", "into the story"))
WHO = {"pick": "Organizer", "spec": "Planner", "approval": "you", "bar": "at the bar", "close": "the story", "preflight": "script",
       "passlist": "Inspector", "build": "Builder", "verify": "script", "gates": "project checks", "review": "Inspector", "pr": "script"}
LABEL = {k: label for k, label, _ in STATIONS}
RUN = [k for k, _, z in STATIONS if z == "run"]
STEPS_S = (30, 60, 120, 300, 600, 900, 1800, 3600, 7200, 14400)  # axis label spacing: the first that gives at most 7 labels
GITHUB_REPO = re.compile(r"[\w.-]{1,100}/[\w.-]{1,100}")


def esc(v):
    return escape(str(v), quote=True)


def dur(s):
    if s is None:
        return ""
    s = max(float(s), 0)
    if s < 10:
        return f"{s:.1f}s"
    s = int(s)
    return f"{s}s" if s < 60 else f"{s // 60}m {s % 60:02d}s" if s < 3600 else f"{s // 3600}h {s % 3600 // 60:02d}m"


def tick(live, start):
    """data-start (epoch s) lets SCRIPT count a live duration up each second; without script the rendered text stays."""
    return f' data-start="{int(start)}"' if live and start is not None else ""


def money(c):
    return "" if c is None else f"${c:.2f}"


def clock(t, fmt="%H:%M"):
    return time.strftime(fmt, time.localtime(t)) if t is not None else ""


def n_of(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def icon(key, cls="ic"):
    return f'<svg class="{cls}" aria-hidden="true"><use href="#i-{key}"/></svg>'


def short(model):
    """claude-opus-5-5 -> opus: the floor names the model family; the opened station names it in full."""
    m = re.match(r"claude-([a-z]+)", str(model or ""))
    return m[1] if m else str(model or "")[:16]


# --- the station's state, time and cost as the run stands (SCRIPT recomputes them at the playhead) ---------------------------

def occ(tl, k):
    return [s for s in tl["steps"] if s["k"] == k]


def span(tl):
    """T: the run's length so far; D: the axis, with room for a live run to grow until the page swaps in its next version."""
    t = max((tl["t1"] or 0) - (tl["t0"] or 0), 1)
    return t, (t * 1.08 + 30 if tl["live"] else t)


def took(s, t_end):
    return None if s["s"] is None else (s["e"] if s["e"] is not None else t_end) - s["s"]


def two(who):
    """`Inspector · opus` with the model in its own span: a line of its own under a narrow floor station."""
    a, _, b = who.partition(" · ")
    return esc(a) + (f'<span class="md"><i> · </i>{esc(b)}</span>' if b else "")


def station(tl, k, t_end):
    """(state, who, meta) of a station at the run's end, or now."""
    if k not in RUN:
        st = next((x for x in tl["story"] if x["k"] == k), {"f": "todo", "note": ""})
        return st["f"], WHO[k], st["note"]
    os = [s for s in occ(tl, k) if s["s"] is not None]
    if not os:
        return "todo", WHO[k], ""
    last = os[-1]
    who = last["who"] + (f" · {short(last['model'])}" if last["model"] else "")
    cost = [s["cost"] for s in os if s["cost"] is not None and s["e"] is not None]
    meta = dur(sum(took(s, t_end) for s in os)) + (" so far" if last["f"] == "now" else "") + (f"\n{money(sum(cost))}" if cost else "")
    return last["f"], who, meta  # SCRIPT writes the same two lines: the time, then the exact cost once the agent ended


def made(s):
    """What a station produced, in one line (the trace's right column)."""
    calls = n_of(len(s["calls"]), "tool call")
    if s["f"] == "now":
        return f"working · {calls}" if s["kind"] in ("passlist", "build", "fix", "review") else "running"
    if s["f"] == "todo":
        return ""
    return {"preflight": " · ".join(x for x in (s["note"] == "ok" and "checks pass" or s["note"], s["jdk"] and f"JDK {s['jdk']}") if x),
            "passlist": f"pass list written · {calls}" if s["f"] == "done" else s["note"],
            "build": " · ".join(x for x in (s["head"] and f"commit {s['head']}", calls) if x) if s["f"] == "done" else s["note"],
            }.get(s["k"], s["note"])


# --- the floor (REQ-V380-05) --------------------------------------------------------------------------------------------------

GHOST = '<svg class="gh" aria-hidden="true"><use href="#i-ghost"/></svg>'


def floor(tl):
    t_end, _ = span(tl)
    fixes = sum(1 for s in tl["steps"] if s["k"] == "build" and (s["r"] or 0) > 0 and s["s"] is not None)
    zones, driven = [], any(x["note"] != "not organizer-driven" for x in tl["story"])
    for z, name in ZONES:
        items = []
        for k, label, zone in STATIONS:
            if zone != z:
                continue
            st, who, meta = station(tl, k, t_end)
            meta = meta if driven or z == "run" else ""  # said once, on the zone
            cur = ' aria-current="step"' if st == "now" else ""
            items.append(f'<li class="st {st}" data-k="{k}" data-z="{z}" data-f="{st}"{cur}><button type="button" class="sb" '
                         f'aria-label="{esc(label)}">{GHOST}{icon(st, "star")}<b class="hand sn">{esc(label)}</b>'
                         f'<span class="who">{two(who)}</span><span class="mt mono">{esc(meta)}</span></button></li>')
        loop = (f'<p class="loop{" hot" if fixes else ""}" id="loop"><span>a red check goes back to Build · '
                f'{n_of(fixes, "fix round")}</span></p>' if z == "run" else "")
        lab = name if driven or z == "run" else f'{name}<span class="mono">not organizer-driven</span>'
        zones.append(f'<div class="zone z-{z}"><div class="zl hand">{lab}</div><ol class="sts">{"".join(items)}</ol>{loop}</div>')
    return f'<section class="floor" id="floor" aria-label="The task on the factory floor">{"".join(zones)}</section>'


STATUS = {"running": "now", "PR pushed": "dest", "escalated": "bad", "stopped": "stopped", "stale": "stale", "unreadable": "unreadable",
          "interrupted": "bad"}  # a run's outcome -> its chip key, for the floor and the rail


def outcome(tl):
    """One line under the floor: where the run is, or how it ended and what to do."""
    o = tl["outcome"]
    if o == "running":
        s = next((s for s in tl["steps"] if s["f"] == "now"), None)
        text = f'{LABEL[s["k"]]}: the {s["who"]} is working' if s and s["who"] not in ("script", "project checks") else \
            f'{LABEL[s["k"]]}: {s["who"]} running' if s else "starting"
        return f'<p class="oc">{S.chip("now", text)}</p>'
    if o == "PR pushed":
        said = f"PR #{tl['pr']} pushed" if tl["pr"] else "PR pushed"
        return f'<p class="oc">{S.chip("dest", said)}</p>'
    key = STATUS.get(o, "bad")
    todo = (f'<span class="do"><span class="hand">Do this</span> <b>{esc(tl["category"])}.</b> {esc(tl["action"])}</span>'
            if tl.get("category") and tl.get("action") else "")
    return f'<p class="oc">{S.chip(key, o if key == "bad" else None)}<span>{esc(tl["reason"] or "")}</span>{todo}</p>'


# --- the trace (REQ-V380-06) --------------------------------------------------------------------------------------------------

def pct(x, d):
    return f"{max(min(x / d * 100, 100), 0):.2f}%"


def axis(tl, d):
    step = next((s for s in STEPS_S if d / s <= 7), STEPS_S[-1])
    first = math.ceil(tl["t0"] / step) * step - tl["t0"]
    marks = [first + i * step for i in range(int((d - first) // step) + 1)]
    fmt = "%H:%M:%S" if step < 60 else "%H:%M"  # #836: ticks under a minute apart would repeat their minute
    # #834: a label at p% of the axis shifts left by p% of its own width, so it never leaves the axis at any page width
    return "".join(f'<span style="left:{pct(x, d)};transform:translateX(-{pct(x, d)})">{esc(clock(tl["t0"] + x, fmt))}</span>'
                   for x in marks)


def gate_row(g):
    gid, name, st = g
    return f'<li>{icon({"ok": "done", "bad": "bad"}.get(st, "todo"))}<span class="mono">{esc(gid)}</span><span>{esc(name)}</span></li>'


def opened(tl, i, s, sel):
    """One station's details: who, how long, its cost, and what it produced; SCRIPT shows the one under the playhead."""
    rnd = "" if s["r"] is None else f" · round {s['r']}"
    t_end, _ = span(tl)
    cost = money(s["cost"]) if s["cost"] is not None else "at the end" if s["f"] == "now" and s["who"] not in ("script", "project checks") else ""
    kv = [("who", s["who"]), ("model", s["model"] or ""), ("running" if s["f"] == "now" else "took", dur(took(s, t_end)) if s["s"] is not None else ""),
          ("tool calls", str(len(s["calls"])) if s["calls"] else ""), ("cost", cost),
          ("tokens so far", f"{s['tokens']:,} in" if s["tokens"] else "")]
    mark = {"running": " data-du", "took": " data-du", "tool calls": " data-nc", "cost": " data-cost"}  # SCRIPT updates these at the playhead
    dl = "".join(f'<div{mark.get(k, "")}><dt>{k}</dt><dd>{esc(v)}</dd></div>' for k, v in kv if v)
    out = [f'<p class="c-bad">{esc(w)}</p>' for w in s.get("warn") or ()]  # REQ-V390-04: a stream it could not draw
    out.append(f'<p>{esc(s["note"])}</p>' if s["note"] and s["f"] != "now" else "")
    if s["gates"]:
        out.append(f'<ul class="glist">{"".join(map(gate_row, s["gates"]))}</ul>')
    if s["k"] == "pr" and tl["pr"] and GITHUB_REPO.fullmatch(str(tl["repo"] or "")):
        out.append(f'<p><a href="https://github.com/{esc(tl["repo"])}/pull/{int(tl["pr"])}" rel="noopener noreferrer">PR #{int(tl["pr"])}</a></p>')
    if s["report"]:
        out.append('<pre class="rep">' + "\n".join(map(esc, s["report"])) + "</pre>")
    return (f'<div class="pd" data-i="{i}"{"" if i == sel else " hidden"}><h3 class="hand">{esc(LABEL[s["k"]])}{esc(rnd)}</h3>'
            f'<dl class="kv">{dl}</dl><div class="made">{"".join(out)}</div></div>')


def tail(p, n=60):
    """A long path's last segments, `…/` before them, as SCRIPT's tail() cuts it; the whole path stays in the title."""
    if len(p) <= n or "/" not in p or " " in p:
        return p
    parts, out = p.split("/"), ""
    while parts and len(parts[-1]) + len(out) + 1 <= n - 2:
        out = parts.pop() + ("/" + out if out else "")
    return "…/" + (out or p[-(n - 2):])


def calls(s, t0):
    return "".join(f'<li><b>{esc(c[2])}</b><code title="{esc(c[3])}">{esc(tail(c[3]))}</code><span class="mono">{esc(clock(t0 + c[0], "%H:%M:%S"))}</span></li>'
                   for c in s["calls"])


def default(tl):
    """The step under the playhead at the run's end: the open one, else the last that started."""
    live = [i for i, s in enumerate(tl["steps"]) if s["f"] == "now"]
    started = [i for i, s in enumerate(tl["steps"]) if s["s"] is not None]
    return (live or started or [None])[-1]


def trace(tl):
    t_end, d = span(tl)
    sel = default(tl)
    pds = "".join(opened(tl, i, s, sel) for i, s in enumerate(tl["steps"]))
    head = "calls so far" if sel is not None and tl["steps"][sel]["f"] == "now" else "its tool calls"
    det = (f'<div class="det" id="det">{pds}<div class="cl"><h4 class="hand" id="calls-h">{head}</h4>'
           f'<ol class="calls scroll" id="calls">{calls(tl["steps"][sel], tl["t0"]) if sel is not None else ""}</ol></div></div>')
    rows = []
    for k in RUN:
        st, who, meta = station(tl, k, t_end)
        bars = "".join(f'<span class="bar {s["f"]}" data-i="{i}" style="left:{pct(s["s"], d)};width:{pct(took(s, t_end), d)}"></span>'
                       for i, s in enumerate(tl["steps"]) if s["k"] == k and s["s"] is not None)
        ticks = "".join(f'<i class="tk" data-t="{c[0]}" style="left:{pct(c[0], d)}"></i>' for s in occ(tl, k) for c in s["calls"])
        last = next((s for s in reversed(occ(tl, k)) if s["s"] is not None), None)
        m = made(last) if last else ""
        right = " · ".join(x for x in (meta.replace("\n", " · "), m) if x)
        rows.append(f'<div class="row {st}" data-k="{k}"><div class="rl">{icon(st)}<span><b class="hand">{esc(LABEL[k])}</b>'
                    f'<span class="who">{esc(who)}</span></span></div><div class="tr">{bars}{ticks}</div>'
                    f'<div class="rs" data-m="{esc(m if st in ("done", "bad") else "")}">{esc(right)}</div></div>')
        if sel is not None and tl["steps"][sel]["k"] == k:
            rows.append(det)
    end = (f'{clock(tl["t0"] + t_end, "%H:%M:%S")} · live' if tl["live"] else f'{clock(tl["t0"] + t_end, "%H:%M:%S")} · {tl["outcome"]}')
    ctl = ('<div class="ctl"><div class="btns">'
           '<button type="button" data-a="prev" aria-label="Back one station">' + icon("prev") + '</button>'
           '<button type="button" data-a="play" aria-label="Play the run">' + icon("play") + '</button>'
           '<button type="button" data-a="next" aria-label="Forward one station">' + icon("next") + '</button></div>'
           f'<input type="range" id="ph" min="0" max="{int(d)}" step="1" value="{int(t_end)}" aria-label="Moment of the run">'
           f'<span class="atw"><output id="at" class="mono">{esc(end)}</output>'
           '<button type="button" class="btn" data-a="live" hidden>Back to live</button></span></div>')
    return (f'<section class="trace" id="trace" aria-label="The run on its clock">{ctl}<div class="axis">{axis(tl, d)}</div>'
            f'<div class="rows" style="--x:{t_end / d:.4f}">{"".join(rows)}<div class="phl" aria-hidden="true"></div></div>'
            f'<p class="hint">Drag the line or step a station at a time; click a station to open it.</p></section>')


def data(tl):
    """The timeline SCRIPT replays, as inert JSON: a CSP-hashed page runs no script type it does not know, and `<` is escaped."""
    t_end, d = span(tl)
    steps = [{"k": s["k"], "s": s["s"], "e": s["e"], "f": s["f"], "r": s["r"], "c": s["cost"], "w": s["who"] in ("script", "project checks"),
              "calls": s["calls"]} for s in tl["steps"]]
    raw = json.dumps({"id": tl["id"], "t0": tl["t0"], "T": t_end, "D": d, "live": tl["live"], "o": tl["outcome"], "steps": steps}, ensure_ascii=False)
    return ('<script type="application/json" id="tl">' + raw.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
            + "</script>")


def context(tl):
    """The top bar's words for the followed task: repo · story · task n: its title."""
    repo = str(tl["repo"]).split("/")[-1] if tl.get("repo") else None
    title = f': {tl["title"]}' if tl.get("title") else ""
    return (f'{esc(repo) + " · " if repo else ""}story <b>{esc(tl["feature"])}</b> · task {esc(tl["n"])}{esc(title)}')


def view(tl):
    """The followed task: the floor, its outcome line, and the trace when the run has a clock; plus the timeline for SCRIPT."""
    if tl["t0"] is None:
        return floor(tl) + outcome(tl)
    return floor(tl) + outcome(tl) + trace(tl) + data(tl)
