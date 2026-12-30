#!/usr/bin/env python3
"""Writes the docs' GitHub-facing pictures in the specter style (docs/design/style.md), from the tokens.

    python3 docs/design/docs_diagrams.py        # rewrites every file in FILES below
    python3 docs/design/docs_diagrams.py check  # exit 1, printing `stale: <path>` for each file that differs or is missing
    python3 docs/design/docs_diagrams.py snapshot  # first refreshes docs/design/data/burndown.json from GitHub (gh, network)

Fact labels are read, never typed: the roster (kit/roles/README.md, through tests/org_check.py#parse_readme) for the org chart,
the ladder and kit/docs/org-chart.html's roster block; the rung map (orchestrator/escalation.py) for the ladder; the human values
of kit/scripts/tiers.py for the trust layer; a run of spec_lint --cites on examples/cite-demo for the lint demo; docs/lifecycle.md
and the code for the lifecycle views (lifecycle_views.py); docs/roadmap.md's tables and lists for the roadmap timeline; the
committed snapshot docs/design/data/burndown.json for the burndown, so the check stays offline. Templates in docs/design/src/
({{token}} names) fill the trust-layer, logo and operating-model files; three pages (factory.css, the deck,
kit/docs/org-chart.html) get only the block between their markers rewritten.
"""
import html
import json
import random
import re
import subprocess
import sys
from pathlib import Path

import specter_style as S
import lifecycle_views as LV  # puts tests/ and orchestrator/ on sys.path
import escalation  # noqa: E402
import org_check  # noqa: E402

T = S.TOKENS["dark"]
ROOT = Path(__file__).resolve().parents[2]
MARK = "<!-- specter-style -->"


def esc(s):
    return html.escape(s, quote=False)


def tx(x, y, s, cls="sans", size=13, fill="muted", anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="{cls}" font-size="{size}" '
            f'fill="{T.get(fill, fill)}"{extra}>{s}</text>')


def svg(name, title, desc, w, h, body, dust=True, css=""):
    """One standalone night-sky panel: title and desc first, the font embedded, dust drawn behind everything."""
    rng, sky = random.Random(sum(map(ord, name))), []
    for _ in range(int(w * h / 4500) if dust else 0):
        x, y = rng.uniform(20, w - 20), rng.uniform(20, h - 20)
        sky.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rng.choice((0.6, 0.8, 1.1))}" fill="{T["ink"]}" '
                   f'opacity="{rng.uniform(.15, .4):.2f}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
            f'aria-labelledby="{name}-title {name}-desc">\n<title id="{name}-title">{esc(title)}</title>\n'
            f'<desc id="{name}-desc">{esc(desc)}</desc>\n{MARK}\n<style>\n{S._style()}{css}\n</style>\n'
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{S.TOKENS["radius"]}" fill="{T["sky"]}" '
            f'stroke="{T["line"]}"/>\n' + "\n".join(sky) + f"\n{body}\n</svg>\n")


def head(title, sub, sub_dy=22):
    out = tx(32, 44, esc(title), "serif", 26, "ink")
    for i, line in enumerate([sub] if isinstance(sub, str) else sub):
        out += tx(32, 44 + sub_dy + 18 * i, esc(line), "sans", 13, "muted")
    return out


def chevron(x, y, ang, seed, colour):
    """An arrowhead drawn with the pen, tip at (x, y), pointing along `ang` (radians)."""
    import math
    pts = [(x - 10 * math.cos(ang + s * .45), y - 10 * math.sin(ang + s * .45)) for s in (1, -1)]
    return S.pen(f"M{pts[0][0]:.1f} {pts[0][1]:.1f} L{x:.1f} {y:.1f} L{pts[1][0]:.1f} {pts[1][1]:.1f}", colour)


def link(x1, y1, x2, y2, seed, colour=None):
    """A pen line from star to star with its arrowhead."""
    import math
    colour = colour or T["pen"]
    return S.pen(S.ink_line(x1, y1, x2, y2, seed), colour) + chevron(x2, y2, math.atan2(y2 - y1, x2 - x1), seed, colour)


def node(x, y, seed, colour=None):
    c = colour or T["ink"]
    return f'<circle cx="{x}" cy="{y}" r="7" fill="{c}"/>' + S.pen(S.ink_ring(x, y, 12, seed), c)


def pill(x, y, w, label, colour, h=26):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h // 2}" fill="{T["sky"]}" stroke="{colour}" '
            f'stroke-width="1.2"/>' + tx(x + w / 2, y + h / 2 + 4, esc(label), "mono", 12, colour, "middle"))


def wrap(s, n):
    out, line = [], ""
    for w in s.split():
        if line and len(line) + 1 + len(w) > n:
            out.append(line)
            line = w
        else:
            line = f"{line} {w}".strip()
    return out + [line]


# Motion is opt-in: the default frame is complete and still. Animation runs only under no-preference, and only
# opacity (and one SMIL dot) moves, so a reduced-motion reader loses nothing.
def motion(period, rules=""):
    """CSS for a walk: `.st` groups dim then light in turn (var --d is when), `.lit` rings glow with them."""
    return ("\n.lit{opacity:0}\n@media (prefers-reduced-motion:no-preference){"
            f".st{{opacity:.5;animation:glow {period}s ease-out infinite both;animation-delay:var(--d)}}"
            f".st .lit{{opacity:0;animation:ring {period}s ease-out infinite both;animation-delay:var(--d)}}"
            "@keyframes glow{0%,17%,100%{opacity:.5}3%,14%{opacity:1}}"
            "@keyframes ring{0%,17%,100%{opacity:0}3%,14%{opacity:1}}" + rules + "}"
            "\n@media (prefers-reduced-motion:reduce){.dot{display:none}}")


def lit_ring(x, y, seed):
    """The 'now' ring a walk lights on a step; invisible until an animation drives it."""
    return f'<g class="lit">{S.pen(S.ink_ring(x, y, 19, seed), T["now"])}</g>'


def dot(x, y, path, dur):
    """A gold dot that travels `path` (relative to its start); where SMIL is off it rests on the start."""
    return (f'<circle class="dot" cx="{x}" cy="{y}" r="4" fill="{T["now"]}">'
            f'<animateMotion dur="{dur}s" repeatCount="indefinite" path="{path}"/></circle>')


# ---------------------------------------------------------------- docs/img/org-chart.svg, ladder.svg, learning-loop.svg

def elbow(pts, colour=None, ang=1.5708, dash=""):
    """A pen path through `pts` (straight legs) ending in an arrowhead that points along `ang`."""
    colour = colour or T["pen"]
    d = "M" + " L".join(f"{x},{y}" for x, y in pts)
    return S.pen(d, colour, dash) + chevron(*pts[-1], ang, 0, colour)


def note(x, y, name, lines, name_fill="ink", anchor="start", step=16):
    """A hand-font name with short sans lines under it."""
    out = tx(x, y, esc(name), "hand", 20, name_fill, anchor)
    for i, line in enumerate(lines):
        out += tx(x, y + 20 + step * i, esc(line), "sans", 12.5, "muted", anchor)
    return out


def partial_seat(x, y):
    """A partly staffed seat: a dashed ring in the review colour around a small disc."""
    return (f'<circle cx="{x}" cy="{y}" r="9" fill="none" stroke="{T["review"]}" stroke-width="1.5" stroke-dasharray="3 3"/>'
            f'<circle cx="{x}" cy="{y}" r="3" fill="{T["review"]}"/>')


def roster():
    """kit/roles/README.md's roster through org_check.parse_readme: role, card, tier, owns, seat today and the parent it reports
    to, footnote marks and backticks dropped; then its place in a three-column tree (row = depth; a lone child under its parent)."""
    clean = lambda s: re.sub(r"\s*\(\d+\)$", "", s.replace("`", "")).strip()  # noqa: E731
    rs = [{"role": r["role"], "card": r["card"], "tier": r["tiers"][0], "owns": clean(r["owns"]), "seat": clean(r["seat"]),
           "parent": None if clean(r["reports"]) in ("", "-") else clean(r["reports"])} for r in org_check.parse_readme(ROOT)[0]]
    by = {r["role"]: r for r in rs}
    for r in rs:
        r["row"] = 0 if r["parent"] is None else by[r["parent"]]["row"] + 1  # the README lists a parent before its children
    for row in sorted({r["row"] for r in rs}):
        level = [r for r in rs if r["row"] == row]
        lone = row and len({r["parent"] for r in level}) == len(level)
        for i, r in enumerate(level):  # shortcut: three columns, upgrade when a level of the roster holds a fourth role
            r["col"] = by[r["parent"]]["col"] if lone else 1 if len(level) == 1 else i
    return rs


def seat_state(r):
    return "human" if r["tier"] == "human" else "filled" if r["seat"] == "filled" else "empty" if r["seat"] == "empty" else "partial"


def seat_mark(r, x, y, i):
    state = seat_state(r)
    return S.star({"human": "now", "filled": "done", "empty": "todo"}[state], x, y, i) if state != "partial" else partial_seat(x, y)


def org_chart():
    W, H, rs = 1100, 690, roster()
    pos = {r["role"]: (190 + 330 * r["col"], 150 + 115 * r["row"]) for r in rs}
    rev, faint = T["review"], T["faint"]
    b = head("The factory's company", f"{len(rs)} roles; each line runs to the role it reports to. The tier is the model it runs on.")
    for parent in dict.fromkeys(r["parent"] for r in rs if r["parent"]):
        kids = [r["role"] for r in rs if r["parent"] == parent]
        px, py = pos[parent]
        mid = py + 58
        b += S.pen(f"M{px},{py + 16} V{mid}", T["pen"])
        xs = [pos[k][0] for k in kids]
        if min(xs) != max(xs):
            b += S.pen(f"M{min(xs)},{mid} H{max(xs)}", T["pen"])
        for k in kids:
            b += elbow([(pos[k][0], mid), (pos[k][0], pos[k][1] - 20)], T["pen"])
    for i, r in enumerate(rs):
        x, y = pos[r["role"]]
        b += seat_mark(r, x, y, i) + tx(x + 24, y - 2, esc(r["role"]), "hand", 20, "ink")
        for j, line in enumerate(wrap(f"{r['tier']} · seat: {r['seat']}", 40 if x < 800 else 28)):  # the right column has less room
            b += tx(x + 24, y + 16 + 15 * j, esc(line), "mono", 12, "faint")
    ly = 600
    b += f'<rect x="32" y="{ly - 26}" width="1036" height="76" rx="12" fill="{T["sky-2"]}" stroke="{T["line"]}"/>'
    legend = [(f'<circle cx="0" cy="0" r="6" fill="{T["now"]}"/>', "the human who holds the last word"),
              (f'<circle cx="0" cy="0" r="6" fill="{T["done"]}"/>', "filled: an agent, script or person holds it"),
              (f'<circle cx="0" cy="0" r="6" fill="none" stroke="{rev}" stroke-width="1.5" stroke-dasharray="3 3"/>'
               f'<circle cx="0" cy="0" r="2.5" fill="{rev}"/>', "partly in code or by hand"),
              (f'<circle cx="0" cy="0" r="6" fill="none" stroke="{faint}" stroke-width="1.5" stroke-dasharray="3 3"/>',
               "empty: a session acts in it today")]
    for i, (mark, text) in enumerate(legend):
        lx, lyy = 56 + 520 * (i % 2), ly + 2 + 28 * (i // 2)
        b += f'<g transform="translate({lx} {lyy})">{mark}</g>' + tx(lx + 18, lyy + 4, text, "sans", 13, "muted")
    kids = {p: [r["role"] for r in rs if r["parent"] == p] for p in dict.fromkeys(r["parent"] for r in rs if r["parent"])}
    lines = "; ".join(f"{', '.join(k)} report{'s' if len(k) == 1 else ''} to the {p}" for p, k in kids.items())
    return svg("oc", f"The factory's org chart: {len(rs)} roles and who reports to whom",
               f"The {rs[0]['role']} at the top. {lines}. Each role shows its tier and its seat today.", W, H, b)


ROSTER_BLOCK = ("<!-- roster:start -->", "<!-- roster:end -->")


def roster_html(rs, parent=None, depth=0):
    """The nested <ul> of kit/docs/org-chart.html's tree, from the roster: one <li> per role under the role it reports to."""
    pad, out = " " * depth, ""
    for r in (r for r in rs if r["parent"] == parent):
        cls = {"human": " human", "filled": "", "empty": " empty", "partial": " partial"}[seat_state(r)]
        kids = roster_html(rs, r["role"], depth + 1)
        out += (f'{pad}<li><div class="node{cls}"><div class="top"><a class="name" href="../roles/{r["card"]}">{html.escape(r["role"])}</a>'
                f'<span class="tier">{r["tier"]}</span></div><p class="owns">{html.escape(r["owns"])}</p>'
                f'<div class="seat">Seat today: {html.escape(r["seat"])}</div></div>' + (f"\n{kids}{pad}" if kids else "") + "</li>\n")
    return f"{pad}<ul>\n{out}{pad}</ul>\n" if out else ""


def org_page():
    """kit/docs/org-chart.html: its tokens block regenerated, and the roster tree between its roster markers."""
    text = blocked("kit/docs/org-chart.html")()
    a, b = text.index(ROSTER_BLOCK[0]) + len(ROSTER_BLOCK[0]), text.index(ROSTER_BLOCK[1])
    return f"{text[:a]}\n{roster_html(roster())}{text[b:]}"


def ladder():
    W, H = 1000, 700
    x, ys = 330, {"station": 590, "manager": 450, "board": 310, "maintainer": 170}
    bad, rs = T["bad"], {r["role"]: r for r in roster()}
    managers = [r for r in dict.fromkeys(k[3] for k in escalation.KINDS.values()) if r.endswith(" manager")]
    hard = [k for k, v in escalation.KINDS.items() if v[3] == escalation.MAINTAINER]
    seat = lambda role: f"(seat today: {rs[role]['seat']})"  # noqa: E731
    b = head("The escalation ladder", "Read it bottom to top. Each rung stops what is below it from going on alone.")
    rungs = [("station", "Station: Builder or Inspector", ["pulls the andon cord and stops its own item", seat("Builder")], rs["Builder"]),
             ("manager", "Manager", [", ".join(m.split()[0].title() for m in managers[:-1]) + f" or {managers[-1].split()[0].title()}: decides, "
                                     "or convenes the Board", seat(managers[0].capitalize())], rs[managers[0].capitalize()]),
             ("board", escalation.BOARD.title(), ["returns one call, or up to 3 options when split", seat("Board")], rs["Board"]),
             ("maintainer", escalation.MAINTAINER.title(), ["the last rung: settles a split, owns the goal"], rs["Maintainer"])]
    order = [r for r, *_ in rungs]
    for i, (r, name, lines, role) in enumerate(rungs):
        y = ys[r]
        if i:
            b += link(x, ys[order[i - 1]] - 22, x, y + 24, 70 + i)
        b += seat_mark(role, x, y, 80 + i)
        b += note(x + 28, y + 2, name, [ln for t in lines for ln in wrap(t, 46)], "ink")
    tx0, ty = 110, ys["station"]  # the hard stops: past every rung, straight to the Maintainer
    b += S.star("bad", tx0, ty)
    b += S.pen(f"M{tx0},{ty - 16} V{ys['maintainer']} H{x - 40}", bad, ' stroke-dasharray="6 6"') + chevron(x - 40, ys["maintainer"], 0, 0, bad)
    b += tx(tx0, ty + 36, "Tripwire", "hand", 20, "bad", "middle")
    for i, ln in enumerate(wrap(" or ".join(hard), 26)):
        b += tx(tx0, ty + 54 + 16 * i, esc(ln), "mono", 12, "muted", "middle")
    b += tx(tx0 + 14, 330, "HARD STOP", "mono", 12, bad)
    for i, ln in enumerate(wrap(f"straight to the {escalation.MAINTAINER.title()}, past every rung. No manager or Board can release it.", 24)):
        b += tx(tx0 + 14, 350 + 16 * i, ln, "sans", 12.5, "muted")
    px = 664  # the two merge levels, beside the ladder
    b += tx(px, 118, "Two merge levels", "hand", 20, "ink")
    b += f'<rect x="{px}" y="134" width="304" height="244" rx="12" fill="{T["sky-2"]}" stroke="{T["line"]}"/>'
    b += note(px + 16, 164, "Task PR", ["into the story's integration branch"])
    b += tx(px + 16, 220, "merged at the bar, by a script:", "sans", 12.5, "muted")
    for i, t in enumerate(["gates green at the head", "a clean review at the head", "an Evidence block", "provenance"]):
        b += tx(px + 22, 242 + 20 * i, esc(t), "mono", 12, "done")
    b += tx(px + 16, 328, "never an agent", "sans", 12.5, "muted")
    b += tx(px + 16, 346, "the kit's merge bar, merge_bar.py,", "sans", 12, "faint") + tx(px + 16, 362, "or the Maintainer", "sans", 12, "faint")
    b += f'<rect x="{px}" y="386" width="304" height="100" rx="12" fill="{T["sky-2"]}" stroke="{T["line"]}"/>'
    b += note(px + 16, 416, "Story PR", ["into the default branch"]) + tx(px + 16, 472, "merged by the Maintainer", "hand", 18, "review")
    return svg("ld", "The escalation ladder and the two merge levels",
               "Four rungs, bottom to top: a station pulls the andon cord and stops its own item; its manager decides or convenes the "
               "Board; the Board returns one call or up to three options when split; then the Maintainer. A " + " or ".join(hard)
               + " goes straight to the Maintainer. A task PR merges into the integration branch at the bar by a script; the story PR "
               "goes into the default branch, merged by the Maintainer.", W, H, b)


def learning_loop():
    W, H = 1100, 560
    xs, top, bot = [190, 550, 910], 160, 370
    b = head("How the factory learns", "Every wave ends in a retro; a recurring problem becomes a scripted check, and the gates themselves get inspected.")
    steps = [(xs[0], top, "Wave retro", "short", "End of every wave: went well, went wrong, improve. One owner role per action."),
             (xs[1], top, "Story retro", "five lenses", "At story completion the Board's five lenses judge it in parallel."),
             (xs[2], top, "Rule to gate", "scripted", "A problem that keeps recurring becomes a scripted check, not another rule."),
             (xs[2], bot, "Gate inspection", "each gate", "Keep, tighten, loosen, merge or retire each gate."),
             (xs[0], bot, "The gates the line runs", "every task", "The scripted checks every task passes.")]
    b += link(xs[0] + 22, top, xs[1] - 22, top, 90) + link(xs[1] + 22, top, xs[2] - 22, top, 91)
    b += elbow([(xs[2] + 24, top), (1030, top), (1030, bot), (xs[2] + 24, bot)], ang=3.1416)
    b += link(xs[2] - 22, bot, xs[0] + 40, bot, 92)
    b += elbow([(xs[0] - 30, bot), (70, bot), (70, top), (xs[0] - 22, top)], ang=0)
    for i, (x, y, name, tag, text) in enumerate(steps):
        b += S.star("now" if i == 4 else "done", x, y, 100 + i)
        b += tx(x, y + 44, name, "hand", 20, "ink", "middle") + tx(x, y + 62, tag, "mono", 12, "faint", "middle")
        for j, l in enumerate(wrap(text, 32)):
            b += tx(x, y + 82 + 16 * j, esc(l), "sans", 12.5, "muted", "middle")
    b += f'<rect x="340" y="420" width="420" height="104" rx="12" fill="{T["sky-2"]}" stroke="{T["line"]}"/>'
    b += tx(360, 448, "Who decides", "hand", 20, "ink")
    for i, l in enumerate(["Tightening a gate is the Board's call.",
                           "Loosening or retiring one is proposed by the Board and",
                           "lands only in a story PR the Maintainer merges."]):
        b += tx(360, 470 + 17 * i, l, "sans", 12.5, "muted")
    return svg("ll", "The learning loop",
               "A loop: a short wave retro, then the story retro with the Board's five lenses, then rule to gate, where a recurring "
               "problem becomes a scripted check, then gate inspection, where each gate is kept, loosened, merged or retired, "
               "then back into the gates the line runs. Tightening is the Board's call; loosening lands only in the Maintainer's merge.",
               W, H, b)


MILES = [  # name, tag, state; dates are from CHANGELOG.md and docs/retro/ledger.md
    ("Releases", "0.6.0 to 0.18.0", "done"), ("Review scaling", "on main", "done"),
    ("Orchestrator", "slice 1, model, seats, 0.13.0", "done"), ("0.14.0", "card to story PR", "done"),
    ("0.15.0", "lean factory, real repo", "done"), ("0.16.0", "watch the factory", "done"),
    ("0.17.0", "more repositories", "done"), ("0.18.0", "seats, parallel builders", "done"),
    ("Next", "code story, gate inspection", "now"), ("1.0", "any repo", "todo")]
STAGES = [("1", "One session by hand", ["before specter"], "faint"), ("2", "Many sessions by hand", ["before specter"], "faint"),
          ("3", "Memory, cron, workflows", ["shipped 0.6 to 0.8"], "done"),
          ("4", "Agent pipeline", ["built 0.9 to 0.15;", "human check by tier,", "the none setting is off"], "now"),
          ("5", "Coordinating agent", ["begun: task by task on a", "real repo (url-shortener);", "manager seats in part"], "review")]


def roadmap():
    W, H = 1260, 560
    version = (ROOT / "VERSION").read_text().strip()
    b = head("Specter on the ladder, 2026-12-30", ["The Kiro five-stage ladder (a vendor framework, self-reported), and what has landed on it.",
                                                   "Gold marks where specter stands; lilac marks the stage it has begun."])
    for i, (n, name, lines, col) in enumerate(STAGES):
        x, y = 32 + 244 * i, 120
        b += f'<rect x="{x}" y="{y}" width="236" height="132" rx="12" fill="{T["sky-2"]}" stroke="{T.get(col, col)}"/>'
        b += tx(x + 14, y + 36, n, "serif", 26, col) + tx(x + 42, y + 34, esc(name), "hand", 13, "ink")
        for j, l in enumerate(lines):
            b += tx(x + 14, y + 62 + 18 * j, esc(l), "sans", 12.5, "muted")
        if col == "now":
            b += tx(x + 236, y - 8, esc(f"today ({version})"), "mono", 12, "now", "end")
    b += tx(32, 300, "What has landed, in order", "hand", 20, "ink")
    xs, y = [72 + 122 * i for i in range(len(MILES))], 372
    for i, (name, tag, st) in enumerate(MILES):
        if i:
            b += link(xs[i - 1] + 20, y, xs[i] - 20, y, 60 + i, T["faint"] if st == "todo" else None)
        b += S.star(st, xs[i], y, 40 + i)
        b += tx(xs[i], y + 44, esc(name), "hand", 15, "ink" if st != "todo" else "faint", "middle")
        for j, l in enumerate(wrap(tag, 16)):
            b += tx(xs[i], y + 62 + 16 * j, esc(l), "mono", 12, "faint", "middle")
    b += f'<rect x="32" y="466" width="1196" height="64" rx="12" fill="{T["sky-2"]}" stroke="{T["line"]}"/>'
    b += tx(52, 494, "Next", "hand", 20, "ink")
    for y, t in ((494, "0.18.0 (2026-12-30): the seats and parallel builders. Next, 0.19: a whole code story graded (#542), "
                       "the first live batch of parallel builders, gate inspection (#372), house rules (#844)."),
                 (514, "1.0: any repo, a whole code story on the maintainer's own repo, graded; a second user follows the README.")):
        b += tx(110, y, t, "sans", 13, "muted")
    return svg("rm", "Specter on the Kiro stage ladder, 2026-12-30",
               "Five stages. Specter shipped stage 3 in 0.6.0 to 0.8.0, built stage 4 in 0.9.0 to 0.15.0 with the no-human setting off, "
               "and has begun stage 5 with the orchestrator. In order on main: the releases, review scaling, orchestrator slice 1, "
               "R1 passed 2026-11-30, R2 passed 2026-12-02, R3 runs 1 to 3 by 2026-12-09, the operating model on 2026-12-04, "
               "the manager seats (v180), released in 0.13.0 on 2026-12-09, and 0.14.0 on 2026-12-14 (card to story PR): v200, v210, "
               "v230, v240 and v250, and 0.15.0 on 2026-12-22: the lean factory on a real repository, where on url-shortener it carried "
               "a whole card from spec to a merged story PR with no fix round, and the control room, the factory live at a local "
               "address, and 0.16.0 on 2026-12-25: the control room follows one task through the factory, live or replayed, and "
               "0.17.0 on 2026-12-28: the factory on more repositories (any default branch, a Linux host, offline gate caches, gate "
               "scripts a task names) and faster gates, and 0.18.0 on 2026-12-30: the seats and parallel builders (the Board in the "
               "factory, the Build manager's release, the final step without a session, limits for an unattended host). Next, 0.19: "
               "a whole code story on url-shortener graded by the maintainer, the first live batch of parallel builders, gate "
               "inspection and a house rules view. 1.0 is any repo.", W, H, b)


# ---------------------------------------------------------------- docs/img/roadmap-timeline.svg, burndown.svg

BURN = (6, 7, 11, 12)  # the milestones the burndown draws: 0.14.0, 0.15.0, v1, next; add the next one when its issues start to close
BURN_JSON = ROOT / "docs/design/data/burndown.json"
MARKS = {"done": lambda x, y: f'<circle cx="{x}" cy="{y}" r="5" fill="{T["done"]}"/>',
         "now": lambda x, y: f'<circle cx="{x}" cy="{y}" r="6" fill="{T["now"]}"/>',
         "review": lambda x, y: f'<circle cx="{x}" cy="{y}" r="5" fill="none" stroke="{T["review"]}" stroke-width="1.5"/>',
         "todo": lambda x, y: S.star("todo", x, y)}
VISION_STATE = {"Yes": "done", "In part": "now", "By hand": "review", "Not built": "todo"}  # first words of the Today cell


def md_section(md, head):
    m = re.search(r"^## " + re.escape(head) + r"[^\n]*\n(.*?)(?=^## |\Z)", md, re.M | re.S)
    return m.group(1).splitlines()


def md_rows(lines):
    """A markdown table's body rows as cell lists: the header and the |---| rule dropped."""
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines if l.startswith("|") and set(l) - set("|-: ")]
    return rows[1:]


def timeline(md=None):
    md = md or (ROOT / "docs/roadmap.md").read_text()
    shipped = md_rows(md_section(md, "Shipped"))
    done = [r for r in shipped if re.fullmatch(r"\d{4}-\d\d-\d\d", r[1])]
    now = next((r for r in shipped if r not in done), None) or done[-1]  # no pending row: the newest release is now
    strip = [r for r in done if r is not now]
    shown = strip[-10:]  # the strip holds ten; the count above it still says all
    ships = [re.match(r"- \*\*(.+?)\.?\*\*", l).group(1) for l in md_section(md, "Where it stands") if l.startswith("- **")]
    nxt = [re.match(r"- (.+?)(?::.*?)?(?: \((#\d+)\))?\.?$", l).groups() for l in md_section(md, "Next") if l.startswith("- ")]
    nxt = [f"{t} ({ref})" if ref else t for t, ref in nxt]
    one_head = next(l for l in md.splitlines() if l.startswith("## 1.0"))[3:]
    one = [re.match(r"- (.+?)(?: \((#[^)]+)\))?\.?$", l).groups() for l in md_section(md, "1.0") if l.startswith("- ")]
    vision = [(n, re.match(r"\*\*(.+?)\*\*", p).group(1).rstrip(".:"), re.split(r"[.:]", t)[0])
              for n, p, t in md_rows(md_section(md, "The vision"))]
    W, H, y = 1260, 672, 160
    b = head("Specter roadmap", "Read from docs/roadmap.md: every release, where it stands, what comes next, the 1.0 exit test and the vision.")
    xs = [56 + 56 * i for i in range(len(shown))] + [664, 864, 1120]
    for i in range(len(xs) - 1):
        dash = "" if i < len(shown) else ' stroke-dasharray="4 8"'
        b += S.pen(S.ink_line(xs[i] + 16, y, xs[i + 1] - 18 - 12 * (i == len(xs) - 2), y, 80 + i), T["pen" if not dash else "faint"], dash)
    b += tx(40, 112, esc(f"Shipped: {len(done)} releases, {done[0][1]} to {done[-1][1]}" + ", the last ten drawn" * (len(strip) > 10)), "hand", 16, "ink")
    for i, (ver, date, _) in enumerate(shown):
        b += S.star("done", xs[i], y, 20 + i) + tx(xs[i], y + 34, esc(ver), "mono", 12, "ink", "middle")
        b += tx(xs[i], y + 52, date[5:], "mono", 11, "faint", "middle")
    stops = ((now[0], now[1].replace("`", ""), "now", "now"), ("Next", "no date yet", "todo", "muted"),
             (one_head.split(":")[0], one_head.split(": ")[1], "dest", "ink"))
    for x, (name, sub, st, col) in zip(xs[-3:], stops):
        b += S.star(st, x, y, 33) + tx(x, y + 38, esc(name), "mono", 13, col, "middle") + tx(x, y + 56, esc(sub), "mono", 11, "faint", "middle")
    cards = ((32, 520, f"{now[0]}: what it ships", ships), (568, 300, "Next", sum((wrap(t, 38) for t in nxt), [])),
             (884, 344, one_head + ", the exit test", sum(([""] * bool(i) + wrap(f"{t} ({ref})" if ref else t, 44) for i, (t, ref) in enumerate(one)), [])))
    for x, w, title, lines in cards:
        if len(lines) > 7:
            raise ValueError(f"docs/roadmap.md: the {title!r} card needs {len(lines)} lines and 7 fit; shorten its bullets")
        b += f'<rect x="{x}" y="252" width="{w}" height="184" rx="12" fill="{T["sky-2"]}" stroke="{T["line"]}"/>'
        b += tx(x + 20, 284, esc(title), "hand", 18, "ink") + "".join(
            tx(x + 20, 312 + 18 * j, esc(l), "sans", 13, "muted") for j, l in enumerate(lines))
    b += tx(32, 476, "The vision: eight points, and where each stands", "hand", 18, "ink")
    for i, (n, name, word) in enumerate(vision):
        x = 32 + 150 * i
        st = next((v for k, v in VISION_STATE.items() if word.startswith(k)), None)
        if not st:
            raise ValueError(f"docs/roadmap.md vision row {n}: start Today with one of {', '.join(VISION_STATE)}")
        b += f'<rect x="{x}" y="492" width="142" height="148" rx="12" fill="{T["sky-2"]}" stroke="{T["line"]}"/>'
        b += tx(x + 14, 526, n, "serif", 24, "ink") + MARKS[st](x + 122, 518)
        b += "".join(tx(x + 14, 556 + 18 * j, esc(l), "hand", 14, "ink") for j, l in enumerate(wrap(name, 17)))
        b += tx(x + 14, 624, esc(word), "mono", 12, st if st != "todo" else "faint")
    desc = (f"{len(done)} releases shipped from {done[0][0]} on {done[0][1]} to {done[-1][0]} on {done[-1][1]}. {now[0]} "
            f"({now[1].replace('`', '')}): " + ", ".join(ships) + ". Next: " + ", ".join(nxt) + f". {one_head}. The vision's eight "
            "points: " + "; ".join(f"{n} {name}, {word}" for n, name, word in vision) + ".")
    return svg("tl", "Specter roadmap: shipped, now, next, 1.0 and the vision", desc, W, H, b)


def snapshot():
    """Writes BURN_JSON from GitHub (gh, network); the burndown and the gates then read only the committed file."""
    from datetime import datetime, timezone
    def gh(path, jq):
        return subprocess.run(["gh", "api", "--paginate", path, "--jq", jq], cwd=ROOT, check=True, capture_output=True,
                              text=True).stdout.splitlines()
    ms = []
    for n in BURN:
        title = gh(f"repos/{{owner}}/{{repo}}/milestones/{n}", ".title")[0].split(" — ")[0]
        rows = gh(f"repos/{{owner}}/{{repo}}/issues?milestone={n}&state=all&per_page=100",
                  ".[] | select(.pull_request | not) | [.number, .created_at, .closed_at] | @json")
        ms.append({"number": n, "title": title, "issues": sorted(json.loads(r) for r in rows)})
    taken = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    body = ",\n".join('  {"number": %d, "title": %s, "issues": [\n%s]}' % (
        m["number"], json.dumps(m["title"]), ",\n".join("   " + json.dumps(i) for i in m["issues"])) for m in ms)
    BURN_JSON.parent.mkdir(exist_ok=True)
    BURN_JSON.write_text('{"taken": "%s", "milestones": [\n%s]}\n' % (taken, body))


def last_close(m):
    return max((c for _, _, c in m["issues"] if c), default="")


def burndown():
    from datetime import datetime, timedelta
    d = json.loads(BURN_JSON.read_text())
    when = lambda s: datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
    taken = when(d["taken"])
    t0 = min(when(i[1]) for m in d["milestones"] for i in m["issues"]).replace(hour=0, minute=0, second=0)
    series = []
    for m in d["milestones"]:
        days = [t0 + timedelta(days=k) for k in range((taken - t0).days + 1)] + [taken]  # open at each midnight, then now
        pts = [(t, sum(when(c) <= t and not (z and when(z) <= t) for _, c, z in m["issues"])) for t in days]
        series.append((m, pts, max(v for _, v in pts), pts[-1][1]))
    top = 5 * (max(p for *_, p, _ in series) // 5 + 1)
    W, H, X0, X1, Y0, Y1 = 1260, 500, 72, 1084, 432, 132
    x = lambda t: X0 + (X1 - X0) * (t - t0).total_seconds() / (taken - t0).total_seconds()
    y = lambda v: Y0 - (Y0 - Y1) * v / top
    b = head(f"Open issues per milestone, {t0:%Y-%m-%d} to {taken:%Y-%m-%d}",
             "The issues in each milestone today, each open from the day it was filed to the day it closed, counted at "
             "midnight UTC. Data: docs/design/data/burndown.json.")
    for v in range(0, top + 1, 5):
        b += f'<path d="M{X0},{y(v):.1f}H{X1}" stroke="{T["line"]}" stroke-width="1"/>' + tx(X0 - 12, f"{y(v) + 4:.1f}", v, "mono", 12, "faint", "end")
    days = (taken - t0).days
    for k in range(days + 1):
        t = t0 + timedelta(days=k)
        b += f'<path d="M{x(t):.1f},{Y0}v6" stroke="{T["line"]}"/>'
        if k % 2 == days % 2:
            b += tx(f"{x(t):.1f}", Y0 + 24, f"{t:%m-%d}", "mono", 12, "faint", "middle")
    green = max((i for i, (*_, left) in enumerate(series) if not left), default=-1)  # the latest milestone that closed out
    placed = []  # label corners so far: a label that would overlap one moves up a row
    for i, (m, pts, peak, left) in enumerate(series):
        col = "ink" if left else "done" if i == green else "faint"
        b += S.pen("M" + " L".join(f"{x(t):.1f} {y(v):.1f}" for t, v in pts), T[col])
        at = next(t for t, v in pts if v == peak)
        stat = f"{len(m['issues'])} issues, " + (f"{left} open" if left else f"all closed {last_close(m)[5:10]}")
        lx, ly = x(at) + 8, y(peak)
        while any(abs(lx - px) < 190 and abs(ly - py) < 34 for px, py in placed):
            ly -= 34
        placed.append((lx, ly))
        b += tx(f"{lx:.1f}", f"{ly - 26:.1f}", esc(m["title"]), "hand", 16, col)
        b += tx(f"{lx:.1f}", f"{ly - 10:.1f}", esc(stat), "mono", 11, "faint")
    left = series[-1][3]
    b += f'<circle cx="{X1}" cy="{y(left):.1f}" r="6" fill="{T["now"]}"/>' + tx(X1 + 14, f"{y(left) + 5:.1f}", f"{left} open now", "hand", 16, "now")
    desc = " ".join(f"{m['title']}: {len(m['issues'])} issues, at most {peak} open at once, " + (
        f"all closed by {last_close(m)[:10]}." if not left else f"{left} open on {taken:%Y-%m-%d}.")
        for m, _, peak, left in series)
    return svg("bd", f"Open issues per milestone, to {taken:%Y-%m-%d}", desc, W, H, b)


# ---------------------------------------------------------------- docs/assets/go-flow.svg, daily-loop.svg, lint-demo.svg

def go_flow():
    # The six nodes are GO.md's Steps 1-6; the interview, its approval and the generate phases are setup.md, inside Step 5.
    steps = [("Find project", ["your folder is it,", "or asks for a path"], None),
             ("Look", ["read-only scan:", "layout, parts,", "agents in use"], None),
             ("Propose", ["fit table +", "exact file list"], "you: yes"),
             ("Install", [".specs/kit/, skill", "per agent, rules", "block, git hook"], None),
             ("Interview", ["5–10 questions,", "you approve the plan,", ".specs/ written, linted"], "you: ok"),
             ("Wrap up", ["setup report,", "then the commit"], "✓ commit? yes")]
    xs = [105 + 150 * i for i in range(6)]
    b = head("“Follow GO.md for this project.”", "One paste. The agent does the work; you answer a few questions. Every question has a default.")
    for i in range(5):
        b += link(xs[i] + 16, 128, xs[i + 1] - 18, 128, 80 + i)
    for i, (name, lines, pl) in enumerate(steps):
        x = xs[i]
        b += f'<g class="st" style="--d:{2 * i}s">' + lit_ring(x, 128, 70 + i)
        b += node(x, 128, 90 + i, T["now"] if pl else None)
        b += tx(x, 172, f'<tspan class="mono faint" font-size="12">{i + 1}</tspan> {name}', "hand", 20, "ink", "middle")
        for j, ln in enumerate(lines):
            b += tx(x, 194 + 17 * j, esc(ln), "sans", 12.5, "muted", "middle")
        if pl and i < 5:
            b += pill(x - 53, 252, 106, pl, T["now"])
        b += "</g>"
        if pl and i == 5:  # the commit prompt appears last, once the specs are written
            b += '<g class="done">' + pill(x - 53, 252, 106, pl, T["done"]) + "</g>"
    b += tx(32, 312, "Nothing changes before step 4 · setup resumes if the session ends", "sans", 13, "muted")
    b += tx(32, 332, "A project that already has a kit or specs is upgraded or adopted instead, with no interview.", "sans", 13, "muted")
    return svg("go-flow", "Follow GO.md: six steps from one paste",
               "Paste one line; the agent finds the project, looks, proposes, installs on your yes, interviews you, and wraps up.",
               960, 352, b, css=motion(14, ".done{opacity:0;animation:done 14s ease-out infinite both}"
                                        "@keyframes done{0%,85%,100%{opacity:0}88%,98%{opacity:1}}"))


def daily_loop():
    ai, sc, hu = T["glow"], T["faint"], T["now"]
    xs = [90 + 156 * i for i in range(6)]
    ya, yb = 190, 430
    # (name, description, who, colour); the hand path follows README "What it does on every change"
    hand = [("Spec", "requirements → design", "Planner", ai), ("Plan", "tasks, [REQ-…] IDs", "Planner · you approve", ai),
            ("Build", "test first, then code", "Builder", ai), ("Gates", "the project's gates", "script, no AI", sc),
            ("Review", "fresh context", "Inspector", ai), ("PR", "you, or auto-merge", "at tier none", hu)]
    b = head("Every change, the same loop",
             "Two ways to run it. Scripts decide pass or fail; a fresh Inspector reads the frozen diff.")
    b += tx(32, 108, "By hand: you and the agent in chat", "hand", 20, "ink")
    for i in range(5):
        b += link(xs[i] + 18, ya, xs[i + 1] - 20, ya, 100 + i)
    b += S.pen(f"M{xs[3] - 8},{ya - 16} C{xs[3] - 30},{ya - 76} {xs[2] + 30},{ya - 76} {xs[2] + 8},{ya - 16}", T["bad"], ' stroke-dasharray="6 6"') \
        + chevron(xs[2] + 8, ya - 16, 2.0, 0, T["bad"])
    b += tx((xs[2] + xs[3]) // 2 + 100, ya - 90, "red gate or blocker: 2 fix rounds, then you decide", "hand", 17, "bad", "middle")
    b += tx(32, 300, "The factory: specter-run takes the spec's tasks to a PR", "hand", 20, "ink")
    fx = [130, 480, 870]
    b += link(fx[0] + 18, yb, fx[1] - 20, yb, 120) + link(fx[1] + 18, yb, fx[2] - 20, yb, 121)
    b += S.pen(f"M{fx[1] - 14},{yb - 16} C{fx[1] - 40},{yb - 76} {fx[1] + 40},{yb - 76} {fx[1] + 14},{yb - 16}", T["bad"], ' stroke-dasharray="6 6"') \
        + chevron(fx[1] + 14, yb - 16, 1.1, 0, T["bad"])
    b += tx(fx[1], yb - 90, "red gate or review blocker: 2 fix rounds, then it halts to the seat that owns it", "hand", 17, "bad", "middle")
    for i, (name, d, who, wc) in enumerate(hand):
        x = xs[i]
        b += f'<g class="st" style="--d:{round(2.4 * i - .4, 1)}s">' + lit_ring(x, ya, 110 + i) + node(x, ya, 130 + i, wc)
        b += tx(x, ya + 38, name, "hand", 20, "ink", "middle") + tx(x, ya + 56, esc(d), "sans", 12.5, "muted", "middle")
        b += tx(x, ya + 74, esc(who), "mono", 12, wc if wc != ai else T["muted"], "middle") + "</g>"
    fac = [("Approved spec", ["tasks.md"], "you approve", hu, 0),
           ("specter-run", ["Setup · Pass list · Build · Gates", "Review · Assemble · Publish"], "a script, not an agent", sc, 5.7),
           ("Story PR", ["task PRs merge at the bar", "one story PR, you merge"], "you", hu, 11.6)]
    for i, (name, lines, who, wc, at) in enumerate(fac):
        x = fx[i]
        b += f'<g class="st" style="--d:{at}s">' + lit_ring(x, yb, 140 + i) + node(x, yb, 150 + i, wc)
        b += tx(x, yb + 38, name, "hand", 20, "ink", "middle")
        for j, ln in enumerate(lines):
            b += tx(x, yb + 56 + 17 * j, esc(ln), "sans", 12.5, "muted", "middle")
        b += tx(x, yb + 56 + 17 * len(lines) + 1, esc(who), "mono", 12, wc, "middle") + "</g>"
    b += dot(xs[0], ya, f"M0 0 H{xs[5] - xs[0]}", 12) + dot(fx[0], yb, f"M0 0 H{fx[2] - fx[0]}", 12)
    b += tx(32, 566, "After the merge, “Sync specs” folds the change into domains/. Not true yet: a dated row in the Drift Register. Not known: UNKNOWN.",
            "sans", 13, "muted")
    b += (tx(32, 590, "● AI role", "sans", 13, ai) + tx(124, 590, "● script", "sans", 13, sc) + tx(206, 590, "● human", "sans", 13, hu))
    return svg("daily-loop", "Every change, the same loop",
               "By hand: spec, plan, build, gates, review, PR. Or the factory: specter-run takes the spec's tasks through its stations "
               "to a PR. Gates are scripts, review reads a frozen diff, and task PRs merge into the story branch at the bar. "
               "The maintainer merges the story PR or, at tier none, auto-merge.", 960, 612, b, css=motion(12))


DEMO = ROOT / "examples/cite-demo"


def lint_demo():
    """examples/cite-demo's spec as it is, and what spec_lint --cites says about it, run now."""
    spec = ".specs/domains/orders/requirements.md"
    run = subprocess.run([sys.executable, "-B", str(ROOT / "kit/scripts/spec_lint.py"), "--specs", ".specs", "--cites"], cwd=str(DEMO),
                         capture_output=True, text=True)
    def line(y, parts):
        return f'<text x="28" y="{y}" class="mono" font-size="13">' + "".join(f'<tspan fill="{T[c]}">{esc(s)}</tspan>' for c, s in parts) + "</text>"
    out = (f'<path d="M0 44 H960" stroke="{T["line"]}"/>'
           f'<circle cx="24" cy="22" r="6" fill="{T["bad"]}"/><circle cx="44" cy="22" r="6" fill="{T["now"]}"/>'
           f'<circle cx="64" cy="22" r="6" fill="{T["done"]}"/>'
           + tx(480, 27, "the agent wrote the spec · the lint checks every citation against the code", "hand", 17, "muted", "middle"))
    y = 78
    out += line(y, [("done", "$"), ("ink", f" cat {spec}")])
    for ln in (DEMO / spec).read_text().splitlines():
        y += 22
        out += line(y, [("review" if i % 2 else "ink", part) for i, part in enumerate(re.split(r"(`[^`]+`)", ln)) if part])
    y += 42
    out += line(y, [("done", "$"), ("ink", " python3 .specs/kit/scripts/spec_lint.py --cites")])
    for ln in (run.stdout + run.stderr).splitlines():
        y += 20
        out += line(y, [("bad", ln[:4]), ("ink", ln[4:])] if ln.startswith("FAIL") else [("ink", ln)])
    out += line(y + 32, [("done", "$"), ("ink", " echo $?")]) + line(y + 54, [("bad" if run.returncode else "done", str(run.returncode))])
    out += tx(932, y + 54, "plain Python, no AI: same answer every run, in CI or a pre-commit hook", "hand", 16, "muted", "end")
    fails = sum(ln.startswith("FAIL") for ln in run.stdout.splitlines())
    cites = len(re.findall(r"`[^`]+`", (DEMO / spec).read_text()))
    return svg("lint-demo", f"spec_lint --cites fails {fails} of {cites} citations",
               f"A spec cites {cites} places in the code; the lint reports {fails} as FAIL, past the end of a file or in a file that does not "
               f"exist, and exits {run.returncode}.", 960, y + 78, out, dust=False)


def fill(name):
    """docs/design/src/<name> with every {{token}} swapped: a dark token, light:<token>, font_face, css, theme_script.
    An unknown name raises KeyError, so a template cannot drift from tokens.json unseen."""
    def sub(m):
        k = m.group(1)
        if k == "font_face":
            return S.font_face()
        if k == "css":  # the :root tokens, dark and light, for a template that themes (#829)
            return S.css()
        if k == "theme_script":
            return S.theme_script()
        if k.startswith("human:"):  # the Human column's values, kit/scripts/tiers.py's HUMAN; tiers.py sets git env on import
            return LV.const("kit/scripts/tiers.py", "HUMAN")[int(k[6:])]
        if k.startswith("light:"):
            return S.TOKENS["light"][k[6:]]
        return T[k]
    return re.sub(r"\{\{([\w:-]+)\}\}", sub, (ROOT / "docs/design/src" / name).read_text())


def logo():
    """The brand ghost; the tick takes the light-theme green so it reads on the pale page."""
    return fill("specter-logo.svg")


def social():
    src = logo()
    ghost = src[src.index('<ellipse class="shadow"'):src.rindex("</svg>")]
    return svg("social", "specter: specs that don't go stale", "The specter ghost, the name and the tagline on a night sky.", 1280, 640,
               f'<g transform="translate(110,110) scale(1.6)">{ghost}</g>' + tx(590, 285, "specter", "serif", 118, "ink")
               + tx(594, 360, "Specs that don't go stale.", "hand", 44, "ink")
               + tx(594, 420, "A spec-first workflow for any AI coding agent.", "sans", 30, "muted")
               + tx(594, 470, "clone · paste one line · go", "mono", 26, "done"))


BLOCK = ("/* specter-tokens:start */", "/* specter-tokens:end */")
THEME = ("<!-- specter-theme:start -->", "<!-- specter-theme:end -->")


def themed(text):
    """The page with the theme picker (#829) between its two markers, when it has them."""
    if THEME[0] not in text:
        return text
    a, b = text.index(THEME[0]) + len(THEME[0]), text.index(THEME[1])
    return text[:a] + S.theme_script() + text[b:]


def blocked(rel):
    """The page with what lies between its two markers regenerated from the tokens; the rest of the page is untouched."""
    def page():
        text = (ROOT / rel).read_text()
        a, b = text.index(BLOCK[0]) + len(BLOCK[0]), text.index(BLOCK[1])
        return themed(f"{text[:a]}\n/* generated from kit/scripts/tokens.json: python3 docs/design/docs_diagrams.py */\n"
                      f"{S.font_face()}\n{S.css()}\n{text[b:]}")
    return page


def templated(name):
    return lambda: fill(name)


FILES = {"docs/img/org-chart.svg": org_chart, "docs/img/ladder.svg": ladder,
         "docs/img/learning-loop.svg": learning_loop,
         "docs/overview/roadmap.svg": roadmap, "docs/img/roadmap-timeline.svg": timeline, "docs/img/burndown.svg": burndown,
         "docs/overview/trust-layer.svg": templated("trust-layer.svg"),
         "docs/assets/go-flow.svg": go_flow, "docs/assets/daily-loop.svg": daily_loop,
         "docs/assets/lint-demo.svg": lint_demo, "docs/assets/specter-logo.svg": logo, "docs/assets/social-preview.svg": social,
         "docs/design/factory-operating-model.html": templated("factory-operating-model.html"),
         "docs/overview/factory.css": blocked("docs/overview/factory.css"),
         "docs/overview/deck/specter-overview.html": blocked("docs/overview/deck/specter-overview.html"),
         "docs/overview/factory.html": lambda: themed((ROOT / "docs/overview/factory.html").read_text()),
         "kit/docs/org-chart.html": org_page,
         "docs/img/story-journey.svg": LV.story_journey, "docs/img/task-run.svg": LV.task_run_svg,
         "docs/overview/task-flow.html": LV.page}

if __name__ == "__main__":
    if sys.argv[1:] == ["snapshot"]:
        snapshot()
    stale = 0
    for rel, fn in FILES.items():
        out, p = fn(), ROOT / rel
        if sys.argv[1:] == ["check"]:
            if not p.is_file() or p.read_text() != out:
                print(f"stale: {rel}")
                stale = 1
        else:
            p.write_text(out)
    sys.exit(stale)
