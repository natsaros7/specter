#!/usr/bin/env python3
"""Writes the docs' GitHub-facing pictures in the specter style (docs/design/style.md), from the tokens.

    python3 docs/design/docs_diagrams.py        # rewrites docs/img/ (factory-line, org-chart, ladder, learning-loop),
                                                # docs/overview/ (factory-cast, factory-flow, roadmap) and docs/assets/ (go-flow,
                                                # daily-loop, lint-demo, specter-logo, social-preview), all .svg
    python3 docs/design/docs_diagrams.py check  # exit 1, printing `stale: <path>` for each file that differs

Templates in docs/design/src/ ({{token}} names) fill the trust-layer, workflow, logo and operating-model files; three pages
(factory.css, the deck, kit/docs/org-chart.html) get only the block between their specter-tokens markers rewritten.
Twelve pictures are drawn here from data, including the cast, flow and roadmap in docs/overview/.
"""
import html
import random
import re
import sys
from pathlib import Path

import specter_style as S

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


# ---------------------------------------------------------------- docs/img/factory-line.svg

STATIONS = [  # name, description lines, model line (None = no line), extra, seconds
    ("Setup", ["precheck, reconcile,", "prepare"], "no model", None, None),
    ("Pass list", ["what done means"], "Opus", None, "21 s"),
    ("Build", ["code and tests", "in the box"], "Sonnet", "last fix round: Opus", "134 s"),
    ("Gates", ["from a trusted copy", "gate container"], "scripts", None, "38 s"),
    ("Review", ["fresh context"], "Opus", None, "55 s"),
    ("Assemble", ["PR text, screened"], "no model", None, None),
    ("Publish", ["push and PR"], "platform", None, "9 s"),
]
HARNESS = [("Box container", "no host shell, open egress"), ("Gate container", "no network"),
           ("Trust check", "rules read at the base commit"), ("PR-text screening", "agent-directed text withheld"),
           ("Platform adapter", "token minted on the host, never printed"),
           ("Resume reconciler", "only a listed maintainer releases"),
           ("STOP", "file: dispatch and writes; label: start, writes"),
           ("Containment check", "after every dispatch and gate run")]


def factory_line():
    W, H, y = 1000, 700, 196
    xs = [78 + 131 * i for i in range(7)]
    bad, now, rev = T["bad"], T["now"], T["review"]
    b = head("One task through the factory",
             ["One real run (E2 task 1: 299 s wall, 280 s reconcile to PR; the other 23 s is setup, assemble, commits and tier).",
              "Every station writes to the recorder."])
    # the line, then the fix loop (dashed bad, as in style.md), then the exits
    for i in range(6):
        b += link(xs[i] + 15, y, xs[i + 1] - 17, y, 40 + i)
    loop = f"M{xs[4]},{y - 14} V142 Q{xs[4]},124 {xs[4] - 18},124 H{xs[2] + 18} Q{xs[2]},124 {xs[2]},142 V{y - 24}"
    b += S.pen(loop, bad, ' stroke-dasharray="6 6"') + S.pen(f"M{xs[3]},{y - 14} V124", bad, ' stroke-dasharray="6 6"')
    b += chevron(xs[2], y - 22, 1.5708, 0, bad)
    b += tx((xs[2] + xs[4]) // 2, 112, "RED GATE (FROM GATES) OR BLOCKERS (FROM REVIEW): MAX 2 FIX ROUNDS", "mono", 12, bad, "middle")
    hx, ey = (xs[4] + xs[5]) // 2, 390
    b += S.pen(f"M{hx},{y + 8} V{ey - 18}", bad, ' stroke-dasharray="6 6"') + chevron(hx, ey - 14, 1.5708, 0, bad)
    b += tx(hx + 14, 330, "ANY HALT", "mono", 12, bad)
    b += S.pen(S.ink_line(xs[6] + 15, y, 950, y, 49), T["pen"]) + S.pen(f"M950,{y} V{ey - 20}", T["pen"]) \
        + chevron(950, ey - 18, 1.5708, 0, T["pen"])
    for i, (name, desc, model, extra, secs) in enumerate(STATIONS):
        x = xs[i]
        b += node(x, y, 60 + i)
        b += tx(x, y + 44, name, "hand", 20, "ink", "middle")
        ly = y + 64
        for d in desc:
            b += tx(x, ly, esc(d), "sans", 12.5, "muted", "middle")
            ly += 16
        b += tx(x, ly + 2, model, "mono", 12, "ink", "middle")
        ly += 18
        if extra:
            b += tx(x, ly + 2, extra, "sans", 12, "muted", "middle")
            ly += 16
        if secs:
            b += tx(x, ly + 4, secs, "mono", 12, "faint", "middle")
    b += dot(xs[0], y, f"M0 0 H{xs[6] - xs[0]}", 14)  # the task walking the line
    # Escalate fell, Human merge waits for a human
    b += S.star("bad", hx, ey)
    b += tx(hx - 22, ey - 2, "Escalate", "hand", 20, "bad", "end")
    b += tx(hx - 22, ey + 16, "labelled; maintainer releases (see doc)", "sans", 12.5, "muted", "end")
    b += (f'<ellipse cx="950" cy="{ey}" rx="50" ry="18" fill="{T["glow"]}" opacity="0.08" transform="rotate(-20 950 {ey})"/>'
          + S.pen(S.ink_sparkle(950, ey, 22, 9), rev))
    b += tx(924, ey - 2, "Maintainer merge", "hand", 20, "review", "end") + tx(924, ey + 16, "the bot cannot", "sans", 12.5, "muted", "end")
    # the recorder and the harness: panels, crisp borders
    b += (f'<rect x="32" y="440" width="936" height="40" rx="12" fill="{T["sky-2"]}" stroke="{T["line"]}"/>'
          + tx(500, 466, 'Recorder: <tspan class="sans muted" font-size="13">journal, board, plan comment</tspan>', "hand", 20, "ink", "middle"))
    b += (f'<rect x="32" y="504" width="936" height="176" rx="12" fill="none" stroke="{T["line"]}" stroke-dasharray="4 4"/>'
          + tx(52, 534, "Harness around the line", "hand", 20, "ink"))
    for i, (name, d) in enumerate(HARNESS):
        cx, cy = 52 + (i % 4) * 228, 548 + (i // 4) * 62
        b += f'<rect x="{cx}" y="{cy}" width="220" height="54" rx="10" fill="{T["sky-2"]}" stroke="{T["line"]}"/>'
        b += tx(cx + 12, cy + 20, name, "hand", 16, "ink")
        for j, line in enumerate(wrap(d, 34)):
            b += tx(cx + 12, cy + 36 + 14 * j, esc(line), "sans", 12, "muted")
    return svg("fl", "The specter factory line and its harness",
               "Seven stations in a line from setup to publish with measured times, a fix-round loop from review to build, "
               "an escalation exit, a human merge, the recorder under every station and the harness checks around them.",
               W, H, b, css="\n@media (prefers-reduced-motion:reduce){.dot{display:none}}")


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


ROSTER = [  # role, tier, seat today, column, row, reports to (parent role)
    ("Maintainer", "human", "filled", 1, 0, None),
    ("Planner", "deep", "spec, fix round in code", 0, 1, "Maintainer"),
    ("Organizer", "deep", "card to story PR in code", 1, 1, "Maintainer"),
    ("Board", "deep", "retros only", 2, 1, "Maintainer"),
    ("Build manager", "deep", "routed halts only", 0, 2, "Organizer"),
    ("Inspection manager", "deep", "routed halts only", 1, 2, "Organizer"),
    ("Operations manager", "deep", "story start and story end in code, routed halts as before", 2, 2, "Organizer"),
    ("Builder", "light", "filled", 0, 3, "Build manager"),
    ("Inspector", "standard", "filled", 1, 3, "Inspection manager"),
    ("Gates & tools", "script", "filled", 2, 3, "Operations manager"),
]


def seat_glyph(role, x, y, i):
    """The seat glyph for a roster role: the Maintainer, a filled, an empty or a partly staffed seat."""
    state = next(st for r, _, st, *_ in ROSTER if r == role)
    if role == "Maintainer":
        return S.star("now", x, y, i)
    return S.star("done", x, y, i) if state == "filled" else S.star("todo", x, y) if state == "empty" else partial_seat(x, y)


def partial_seat(x, y):
    """A partly staffed seat: a dashed ring in the review colour around a small disc."""
    return (f'<circle cx="{x}" cy="{y}" r="9" fill="none" stroke="{T["review"]}" stroke-width="1.5" stroke-dasharray="3 3"/>'
            f'<circle cx="{x}" cy="{y}" r="3" fill="{T["review"]}"/>')


def org_chart():
    W, H = 1100, 690
    pos = {r: (190 + 330 * c, 150 + 115 * row) for r, _, _, c, row, _ in ROSTER}
    rev, faint = T["review"], T["faint"]
    b = head("The factory's company", "Ten roles; each line runs to the role it reports to. The tier is the model it runs on.")
    for parent in dict.fromkeys(p for *_, p in ROSTER if p):
        kids = [r for r, *_, p in ROSTER if p == parent]
        px, py = pos[parent]
        mid = py + 58
        b += S.pen(f"M{px},{py + 16} V{mid}", T["pen"])
        xs = [pos[k][0] for k in kids]
        if min(xs) != max(xs):
            b += S.pen(f"M{min(xs)},{mid} H{max(xs)}", T["pen"])
        for k in kids:
            b += elbow([(pos[k][0], mid), (pos[k][0], pos[k][1] - 20)], T["pen"])
    for i, (role, tier, seat, *_r) in enumerate(ROSTER):
        x, y = pos[role]
        if role == "Maintainer":
            b += S.star("now", x, y, i)
        elif seat == "filled":
            b += S.star("done", x, y, i)
        elif seat == "empty":
            b += S.star("todo", x, y)
        else:
            b += partial_seat(x, y)
        b += tx(x + 24, y - 2, esc(role), "hand", 20, "ink")
        for j, line in enumerate(wrap(f"{tier} · seat: {seat}", 40 if x < 800 else 28)):  # the right column has less room
            b += tx(x + 24, y + 16 + 15 * j, line, "mono", 12, "faint")
    ly = 600
    b += f'<rect x="32" y="{ly - 26}" width="1036" height="76" rx="12" fill="{T["sky-2"]}" stroke="{T["line"]}"/>'
    legend = [(f'<circle cx="0" cy="0" r="6" fill="{T["now"]}"/>', "the human who holds the last word"),
              (f'<circle cx="0" cy="0" r="6" fill="{T["done"]}"/>', "filled: an agent, script or person holds it"),
              (f'<circle cx="0" cy="0" r="6" fill="none" stroke="{rev}" stroke-width="1.5" stroke-dasharray="3 3"/>'
               f'<circle cx="0" cy="0" r="2.5" fill="{rev}"/>', "partly in code, by hand or retros only"),
              (f'<circle cx="0" cy="0" r="6" fill="none" stroke="{faint}" stroke-width="1.5" stroke-dasharray="3 3"/>',
               "empty: a session acts in it today")]
    for i, (mark, text) in enumerate(legend):
        lx, lyy = 56 + 520 * (i % 2), ly + 2 + 28 * (i // 2)
        b += f'<g transform="translate({lx} {lyy})">{mark}</g>' + tx(lx + 18, lyy + 4, text, "sans", 13, "muted")
    return svg("oc", "The factory's org chart: ten roles and who reports to whom",
               "The Maintainer at the top. The Planner, Organizer and Board report to the Maintainer; the Build, Inspection and "
               "Operations managers report to the Organizer; the Builder, Inspector and Gates and tools report to their managers. "
               "Each role shows its tier and whether its seat is filled today.", W, H, b)


def ladder():
    W, H = 1000, 700
    x, ys = 330, {"station": 590, "manager": 450, "board": 310, "maintainer": 170}
    bad, rev = T["bad"], T["review"]
    b = head("The escalation ladder", "Read it bottom to top. Each rung stops what is below it from going on alone.")
    rungs = [("station", "Station: Builder or Inspector", ["pulls the andon cord and stops its own item", "(filled seat today)"]),
             ("manager", "Manager", ["Build, Inspection or Operations: decides, or convenes the Board",
                       "(a seat in code answers a routed halt in a specter-run; else the session acting in it)"]),
             ("board", "Board", ["returns one call, or up to 3 options when split", "(planned seat; today: retros only, else the session acting in the seat)"]),
             ("maintainer", "Maintainer", ["the last rung: settles a split, owns the goal"])]
    order = [r for r, *_ in rungs]
    for i, (r, name, lines) in enumerate(rungs):
        y = ys[r]
        if i:
            b += link(x, ys[order[i - 1]] - 22, x, y + 24, 70 + i)
        if r == "board":
            b += partial_seat(x, y)
        else:
            b += S.star("now" if r == "maintainer" else "done" if r == "station" else "todo", x, y, 80 + i)
        b += note(x + 28, y + 2, name, [l for t in lines for l in wrap(t, 46)], "ink")
    # the tripwire: past every rung, straight to the Maintainer
    tx0, ty = 110, ys["station"]
    b += S.star("bad", tx0, ty)
    b += S.pen(f"M{tx0},{ty - 16} V{ys['maintainer']} H{x - 40}", bad, ' stroke-dasharray="6 6"') + chevron(x - 40, ys["maintainer"], 0, 0, bad)
    b += tx(tx0, ty + 36, "Tripwire", "hand", 20, "bad", "middle")
    for i, l in enumerate(wrap("an unplanned change to a guarded path", 26)):
        b += tx(tx0, ty + 54 + 16 * i, l, "sans", 12.5, "muted", "middle")
    b += tx(tx0 + 14, 330, "HARD STOP", "mono", 12, bad)
    for i, l in enumerate(wrap("straight to the Maintainer, past every rung. No manager or Board can release it.", 24)):
        b += tx(tx0 + 14, 350 + 16 * i, l, "sans", 12.5, "muted")
    # the two merge levels, beside the ladder
    px = 664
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
               "Board; the Board returns one call or up to three options when split; then the Maintainer. A tripwire, an unplanned "
               "change to a guarded path, goes straight to the Maintainer. A task PR merges into the integration branch at the bar "
               "by a script; the story PR goes into the default branch, merged by the Maintainer.", W, H, b)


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


# ---------------------------------------------------------------- docs/overview/factory-cast.svg, factory-flow.svg

CAST_NOTE = {  # what a role does, for the cast picture; the tier and seat come from ROSTER
    "Maintainer": ["sets the goal, holds the last rung,", "merges the story PR"],
    "Builder": ["one task: test first, then code", "own worktree; Bash in the box"],
    "Inspector": ["pass list before code, fresh-context", "review of each task PR"],
    "Planner": ["design and epic by hand;", "the deep fix round in code"],
    "Board": ["one call, or 3 options,", "on a written question"],
    "Organizer": ["order, waves, retros,", "gate inspection"],
    "Build manager": ["assigns, unblocks,", "build decisions"],
    "Inspection manager": ["review depth, disputed", "verdicts, the bar"],
    "Operations manager": ["boxes, cost caps,", "tracker, infra"],
}
GATES = [("G1 Yoda", "shell syntax"), ("G2 Sherlock", "specs + citations"), ("G3 Culling Game", "selftest"),
         ("G4 Black Mirror", "specs, README, org"), ("G5 Capsule Corp", "build in Docker"), ("G6 MAGI", "orchestrator test")]


def lane(y, h, label, sub):
    return (f'<rect x="32" y="{y}" width="1036" height="{h}" rx="12" fill="{T["sky-2"]}" stroke="{T["line"]}"/>'
            + tx(52, y + 24, label, "mono", 12, "faint") + tx(1048, y + 24, esc(sub), "sans", 12.5, "muted", "end"))


def factory_cast():
    W, H = 1100, 900
    seat = {r: (t, s) for r, t, s, *_ in ROSTER}
    b = head("Who is who in the factory", "The ten roles, then the scripts and bots that are not agents. The tier is the model a role runs on.")

    def role(i, x, y, name):
        tier, st = seat[name]
        out = seat_glyph(name, x, y, i)
        seat_lines = wrap(f"{tier} · {st}", 32 if x < 800 else 24)  # the right column has less room
        out += tx(x + 24, y - 2, esc(name), "hand", 17, "ink")
        for j, l in enumerate(seat_lines):
            out += tx(x + 24, y + 15 + 14 * j, esc(l), "mono", 11.5, "faint")
        for j, l in enumerate(CAST_NOTE[name]):
            out += tx(x + 24, y + 33 + 14 * (len(seat_lines) - 1) + 16 * j, esc(l), "sans", 12.5, "muted")
        return out

    b += lane(92, 96, "HUMAN", "the one who holds the last word") + role(0, 150, 140, "Maintainer")
    b += lane(204, 140, "AGENTS", "filled or partly filled seats: a model, started as its own claude -p")
    for i, n in enumerate(["Builder", "Inspector", "Planner", "Board"]):
        b += role(i + 1, 72 + 272 * i, 256, n)
    b += lane(360, 140, "EMPTY AND PARTLY FILLED SEATS",
                "Organizer: card to story PR in code. Managers: routed halts; Operations: story start and end too")
    for i, n in enumerate(["Organizer", "Build manager", "Inspection manager", "Operations manager"]):
        b += role(i + 5, 72 + 262 * i, 412, n)
    b += lane(516, 200, "SCRIPTS", "Gates & tools (script tier): deterministic, no AI")
    b += tx(52, 560, "GATES", "mono", 11.5, "faint")
    for i, (g, d) in enumerate(GATES):
        x = 52 + 170 * i
        b += pill(x, 570, 158, g, T["done"]) + tx(x + 79, 616, esc(d), "sans", 12, "muted", "middle")
    b += tx(52, 650, "TRUST LAYER", "mono", 11.5, "faint")
    for i, (g, d) in enumerate([("tiers.py", "risk: none / spot / required"), ("ready.py", "readiness from the PR text"),
                                ("sort_diff.py", "hot / logic / mechanical"), ("spec_lint.py", "structure + path:line cites")]):
        x = 52 + 255 * i
        b += tx(x, 674, esc(g), "mono", 12, "review") + tx(x, 692, esc(d), "sans", 12, "muted")
    b += lane(732, 92, "BOTS", "identities, not agents")
    for i, (n, d) in enumerate([("Factory GitHub App", "writes orch/* branches, opens PRs; cannot approve or merge"),
                                ("Gitea bot user", "work repos; cannot push to protected branches"),
                                ("Approver App", "separate identity, for the live auto-merge test")]):
        x = 52 + 340 * i
        b += tx(x, 778, n, "hand", 18, "ink")
        for j, l in enumerate(wrap(d, 40)):
            b += tx(x, 796 + 16 * j, esc(l), "sans", 12, "muted")
    for i, line in enumerate(["light = Haiku, standard = Sonnet, deep = Opus. The shipped configs run the Builder on Haiku and, "
                              "until the runner split (#370), the Inspector on Opus.",
                              "Skills and prompts are instructions loaded into an agent, not agents. "
                              "Host mode: file tools only. In the box the Planner and Builder also get Bash; no agent gets a credential."]):
        b += tx(32, 858 + 18 * i, line, "sans", 12, "faint")
    return svg("fc", "Who is who in the specter factory",
               "The Maintainer, the human. Four agent roles with a filled or partly filled seat: Builder, Inspector, Planner and Board. "
               "Four seats with part of their work in code: the Organizer, which carries one picked card to a story PR, and the "
               "Build, Inspection and Operations managers, "
               "which answer routed halts, the Operations manager also story start and story end; a session acts in the rest today. The Gates and "
               "tools scripts: six gates and four trust-layer scripts. Three bot identities that are not agents.", W, H, b)


def factory_flow():
    W, H = 1000, 800
    bad, rev, done = T["bad"], T["review"], T["done"]
    b = head("One task through the line", "Ready task to published PR. A red gate or a review blocker gets two fix rounds, then the ladder takes over.")
    steps = [("Ready task", "script", ["spec approved,", "worktree at base"]), ("Pass list", "Inspector", ["done before code,", "decidable"]),
             ("Build", "Builder", ["test first,", "then the code"]), ("Gates", "script", ["trusted base copy,", "exit 0"]),
             ("Review", "Inspector", ["fresh context"]), ("Assemble", "script", ["PR text, screened"]),
             ("Publish", "script + bot", ["push, open the PR"])]
    xs = [76 + 141 * i for i in range(7)]
    y = 170
    for i, (name, who, lines) in enumerate(steps):
        x = xs[i]
        if i:
            b += link(xs[i - 1] + 20, y, x - 20, y, 40 + i, done if i == 4 else None)
        b += S.star("now" if name == "Gates" else "done", x, y, 50 + i)
        b += tx(x, y + 44, name, "hand", 19, "ink", "middle") + tx(x, y + 62, who, "mono", 11.5, "faint", "middle")
        for j, l in enumerate(lines):
            b += tx(x, y + 82 + 16 * j, esc(l), "sans", 12, "muted", "middle")
    b += tx(xs[3] + 14, y - 28, "green", "mono", 12, done)
    # the fix rounds, below the gates
    gx, ry = xs[3], 360
    b += S.pen(f"M{gx},{y + 24} V{ry - 56}", bad) + tx(gx + 10, 292, "red gate, or a review blocker", "mono", 12, bad)
    r1, r2 = (gx - 125, ry), (gx + 210, ry)
    for (x, yy), name, lines in [(r1, "Round 1", ["the Builder's retry,", "then the gates again"]),
                                 (r2, "Round 2", ["the Planner's deep fix round,", "then the gates again"])]:
        b += f'<rect x="{x - 105}" y="{yy - 36}" width="{210 if x == r1[0] else 250}" height="74" rx="12" fill="{T["sky-2"]}" stroke="{bad}"/>'
        b += tx(x - 93, yy - 10, name, "hand", 19, "ink")
        for j, l in enumerate(lines):
            b += tx(x - 93, yy + 8 + 16 * j, esc(l), "sans", 12, "muted")
    b += S.pen(f"M{gx},{ry - 56} H{r1[0]} V{ry - 36}", bad) + chevron(r1[0], ry - 36, 1.5708, 0, bad)
    b += link(r1[0] + 105, ry, r2[0] - 105, ry, 60, bad) + tx(r1[0] + 112, ry - 8, "red again", "mono", 11.5, bad)
    # the ladder as the exit
    ly, lx = 600, [110, 340, 570, 800]
    b += elbow([(r2[0] + 20, ry + 38), (r2[0] + 20, 470), (lx[0], 470), (lx[0], ly - 28)], bad)
    b += tx(r2[0] + 30, 462, "red again, an odd verdict, a halt", "mono", 11.5, bad)
    for i, (n, d) in enumerate([("Station", "stops its own item"), ("Manager", "decides or convenes the Board"),
                                ("Board", "one call, or up to 3 options"), ("Maintainer", "the last rung")]):
        if i:
            b += link(lx[i - 1] + 22, ly, lx[i] - 22, ly, 70 + i)
        b += seat_glyph({"Station": "Builder", "Manager": "Build manager"}.get(n, n), lx[i], ly, 80 + i)
        b += tx(lx[i], ly + 40, n, "hand", 19, "ink", "middle")
        for j, l in enumerate(wrap(d, 24)):
            b += tx(lx[i], ly + 58 + 16 * j, esc(l), "sans", 12, "muted", "middle")
    b += S.pen(f"M{lx[0] + 14},{ly + 100} H{lx[3] - 14}", bad, ' stroke-dasharray="6 6"') + chevron(lx[3] - 14, ly + 100, 0, 0, bad)
    b += tx(lx[0] + 14, ly + 120, "Tripwire or guarded-task: a hard stop, straight to the Maintainer", "sans", 12, "bad")
    b += tx(32, 770, "Today, on platform runs in the container runtime, the three manager seats answer their rung's halts; "
            "the Board seat comes in 0.15.0 (#371).", "sans", 12, "faint")
    return svg("ff", "One task through the factory",
               "Ready task, pass list, build, gates, review, assemble, publish. A red gate or a review blocker goes to round 1, "
               "the Builder's retry, then round 2, "
               "the Planner's deep fix round. Still red, an odd verdict or a halt climbs the ladder: the station stops its item, its manager "
               "decides or convenes the Board, the Board returns one call or up to three options, then the Maintainer. A tripwire or "
               "guarded task is a hard stop straight to the Maintainer.", W, H, b)

MILES = [  # name, tag, state; dates are from CHANGELOG.md and docs/retro/ledger.md
    ("Releases", "0.6.0 to 0.14.0", "done"), ("Review scaling", "on main", "done"),
    ("Orchestrator", "slice 1", "done"), ("R1, R2 passed", "11-30, 12-02", "done"),
    ("R3 runs 1 to 3", "12-03 to 12-09", "done"), ("Operating model", "v150, 12-04", "done"),
    ("Manager seats", "v180, 0.13.0", "done"), ("0.14.0", "card to story PR", "done"),
    ("0.15.0", "the org runs itself", "now"), ("1.0", "any repo", "todo")]
STAGES = [("1", "One session by hand", ["before specter"], "faint"), ("2", "Many sessions by hand", ["before specter"], "faint"),
          ("3", "Memory, cron, workflows", ["shipped 0.6 to 0.8"], "done"),
          ("4", "Agent pipeline", ["built 0.9 to 0.14;", "human check by tier,", "the none setting is off"], "now"),
          ("5", "Coordinating agent", ["begun: the orchestrator,", "one task, in a box; seats", "answer halts on platform runs"], "review")]


def roadmap():
    W, H = 1260, 560
    version = (ROOT / "VERSION").read_text().strip()
    b = head("Specter on the ladder, 2026-12-14", ["The Kiro five-stage ladder (a vendor framework, self-reported), and what has landed on it.",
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
    for y, t in ((494, "0.15.0, now: the org runs itself (#597), every seat of the org chart in code, "
                       "the operations manager (v260) first; then parallel builders (#332)."),
                 (514, "1.0: any repo, a code story on the maintainer's own repo. Stage 5 live is a later, separate step.")):
        b += tx(110, y, t, "sans", 13, "muted")
    return svg("rm", "Specter on the Kiro stage ladder, 2026-12-14",
               "Five stages. Specter shipped stage 3 in 0.6.0 to 0.8.0, built stage 4 in 0.9.0 to 0.14.0 with the no-human setting off, "
               "and has begun stage 5 with the orchestrator. In order on main: the releases, review scaling, orchestrator slice 1, "
               "R1 passed 2026-11-30, R2 passed 2026-12-02, R3 runs 1 to 3 by 2026-12-09, the operating model on 2026-12-04, "
               "the manager seats (v180), released in 0.13.0 on 2026-12-09, and 0.14.0 on 2026-12-14 (card to story PR): v200, v210, "
               "v230, v240 and v250. Now, in 0.15.0: the org runs itself (#597), the operations manager (v260) first. "
               "1.0 is any repo.", W, H, b)


# ---------------------------------------------------------------- docs/assets/go-flow.svg, daily-loop.svg, lint-demo.svg

def go_flow():
    # Steps follow GO.md: look (:25), propose (:40), install (:83), interview and approve (setup.md Phase 3-4), generate (Phase 5-6).
    steps = [("Look", ["read-only scan:", "layout, parts,", "agents in use"], None),
             ("Propose", ["fit table +", "exact file list"], "you: yes"),
             ("Install", [".specs/kit/, skill", "per agent, rules", "block, git hook"], None),
             ("Interview", ["4–8 questions,", "1–2 rounds,", "gaps only"], "you: ok"),
             ("Approve", ["domain map +", "files to write"], "you: go"),
             ("Generate", [".specs/ written,", "linted, citations", "checked"], "✓ commit? yes")]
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
    b += tx(32, 312, "Nothing changes before step 3 · setup resumes if the session ends", "sans", 13, "muted")
    b += tx(32, 332, "A project that already has a kit or specs is upgraded or adopted instead, with no interview.", "sans", 13, "muted")
    return svg("go-flow", "Follow GO.md: six steps from one paste",
               "Paste one line; the agent looks, proposes, installs on your yes, interviews you, and generates the specs.",
               960, 352, b, css=motion(14, ".done{opacity:0;animation:done 14s ease-out infinite both}"
                                        "@keyframes done{0%,85%,100%{opacity:0}88%,98%{opacity:1}}"))


def daily_loop():
    ai, sc, hu = T["glow"], T["faint"], T["now"]
    xs = [90 + 156 * i for i in range(6)]
    ya, yb = 190, 430
    # (name, description, who, colour); the hand path follows pipeline.md and README "What it does on every change"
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
    b += tx(fx[1], yb - 90, "red gate or review blocker: 2 fix rounds, then it halts to the maintainer", "hand", 17, "bad", "middle")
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


def lint_demo():
    cite = T["review"]
    def line(y, parts):
        return f'<text x="28" y="{y}" class="mono" font-size="13">' + "".join(f'<tspan fill="{T[c]}">{esc(s)}</tspan>' for c, s in parts) + "</text>"
    out = (f'<path d="M0 44 H960" stroke="{T["line"]}"/>'
           f'<circle cx="24" cy="22" r="6" fill="{T["bad"]}"/><circle cx="44" cy="22" r="6" fill="{T["now"]}"/>'
           f'<circle cx="64" cy="22" r="6" fill="{T["done"]}"/>'
           + tx(480, 27, "the agent wrote the spec · the lint checks every citation against the code", "hand", 17, "muted", "middle"))
    out += line(78, [("done", "$"), ("ink", " cat .specs/domains/orders/requirements.md")])
    out += line(100, [("ink", "# Orders — Requirements")])
    out += line(122, [("ink", "- Requests older than the clock-skew window are rejected ("), ("review", "`src/orders/OrderService.java:20`"), ("ink", ").")])
    out += line(142, [("ink", "- Retries reuse the idempotency key ("), ("review", "`src/orders/OrderService.java:142`"), ("ink", ").")])
    out += line(162, [("ink", "- Rate limits come from "), ("review", "`src/orders/RateLimiter.java:12`"), ("ink", ".")])
    out += line(204, [("done", "$"), ("ink", " python3 .specs/kit/scripts/spec_lint.py --cites")])
    out += line(226, [("bad", "FAIL"), ("ink", " cite domains/orders/requirements.md: `src/orders/OrderService.java:142` past end of file (39 lines)")])
    out += line(246, [("bad", "FAIL"), ("ink", " cite domains/orders/requirements.md: `src/orders/RateLimiter.java:12` no such file")])
    out += line(266, [("ink", "spec-lint --cites: 2 FAIL of 3 citation(s)")])
    out += line(298, [("done", "$"), ("ink", " echo $?")]) + line(320, [("bad", "1")])
    out += tx(932, 320, "plain Python, no AI: same answer every run, in CI or a pre-commit hook", "hand", 16, "muted", "end")
    return svg("lint-demo", "spec_lint --cites fails two of three citations",
               "A spec cites three lines of code; the lint finds one past the end of the file and one in a file that does not "
               "exist, and exits 1.", 960, 344, out, dust=False)


def fill(name):
    """docs/design/src/<name> with every {{token}} swapped: a dark token, light:<token>, rgb:<token> (r,g,b), font_face.
    An unknown name raises KeyError, so a template cannot drift from tokens.json unseen."""
    def sub(m):
        k = m.group(1)
        if k == "font_face":
            return S.font_face()
        if k.startswith("light:"):
            return S.TOKENS["light"][k[6:]]
        if k.startswith("rgb:"):
            h = T[k[4:]]
            return ",".join(str(int(h[i:i + 2], 16)) for i in (1, 3, 5))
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


def blocked(rel):
    """The page with what lies between its two markers regenerated from the tokens; the rest of the page is untouched."""
    def page():
        text = (ROOT / rel).read_text()
        a, b = text.index(BLOCK[0]) + len(BLOCK[0]), text.index(BLOCK[1])
        return f"{text[:a]}\n/* generated from kit/scripts/tokens.json: python3 docs/design/docs_diagrams.py */\n" \
               f"{S.font_face()}\n{S.css()}\n{text[b:]}"
    return page


def templated(name):
    return lambda: fill(name)


FILES = {"docs/img/factory-line.svg": factory_line, "docs/img/org-chart.svg": org_chart, "docs/img/ladder.svg": ladder,
         "docs/img/learning-loop.svg": learning_loop,
         "docs/overview/factory-cast.svg": factory_cast, "docs/overview/factory-flow.svg": factory_flow,
         "docs/overview/roadmap.svg": roadmap,
         "docs/overview/trust-layer.svg": templated("trust-layer.svg"), "docs/overview/workflow.svg": templated("workflow.svg"),
         "docs/assets/go-flow.svg": go_flow, "docs/assets/daily-loop.svg": daily_loop,
         "docs/assets/lint-demo.svg": lint_demo, "docs/assets/specter-logo.svg": logo, "docs/assets/social-preview.svg": social,
         "docs/design/factory-operating-model.html": templated("factory-operating-model.html"),
         "docs/overview/factory.css": blocked("docs/overview/factory.css"),
         "docs/overview/deck/specter-overview.html": blocked("docs/overview/deck/specter-overview.html"),
         "kit/docs/org-chart.html": blocked("kit/docs/org-chart.html")}

if __name__ == "__main__":
    stale = 0
    for rel, fn in FILES.items():
        out, p = fn(), ROOT / rel
        if sys.argv[1:] == ["check"]:
            if p.read_text() != out:
                print(f"stale: {rel}")
                stale = 1
        else:
            p.write_text(out)
    sys.exit(stale)
