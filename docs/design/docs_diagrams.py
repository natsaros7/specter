#!/usr/bin/env python3
"""Writes the docs' GitHub-facing pictures in the specter style (docs/design/style.md), from the tokens.

    python3 docs/design/docs_diagrams.py        # rewrites docs/img/factory-line.svg and docs/assets/*.svg
    python3 docs/design/docs_diagrams.py check  # exit 1 when a file is stale

Five pictures are drawn here from data. The four docs/overview/*.svg pictures were hand-made in the old light style;
`restyle()` converts one in place and skips a file that already carries the marker, so a second run changes nothing.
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


def svg(name, title, desc, w, h, body, dust=True):
    """One standalone night-sky panel: title and desc first, the font embedded, dust drawn behind everything."""
    rng, sky = random.Random(sum(map(ord, name))), []
    for _ in range(int(w * h / 4500) if dust else 0):
        x, y = rng.uniform(20, w - 20), rng.uniform(20, h - 20)
        sky.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rng.choice((0.6, 0.8, 1.1))}" fill="{T["ink"]}" '
                   f'opacity="{rng.uniform(.15, .4):.2f}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
            f'aria-labelledby="{name}-title {name}-desc">\n<title id="{name}-title">{esc(title)}</title>\n'
            f'<desc id="{name}-desc">{esc(desc)}</desc>\n{MARK}\n<style>\n{S._style()}\n</style>\n'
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
    # Escalate fell, Human merge waits for a human
    b += S.star("bad", hx, ey)
    b += tx(hx - 22, ey - 2, "Escalate", "hand", 20, "bad", "end")
    b += tx(hx - 22, ey + 16, "labelled; maintainer releases (see doc)", "sans", 12.5, "muted", "end")
    b += (f'<ellipse cx="950" cy="{ey}" rx="50" ry="18" fill="{T["glow"]}" opacity="0.08" transform="rotate(-20 950 {ey})"/>'
          + S.pen(S.ink_sparkle(950, ey, 22, 9), rev))
    b += tx(924, ey - 2, "Human merge", "hand", 20, "review", "end") + tx(924, ey + 16, "the bot cannot", "sans", 12.5, "muted", "end")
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
               W, H, b)


# ---------------------------------------------------------------- docs/assets/go-flow.svg, daily-loop.svg, lint-demo.svg

def go_flow():
    steps = [("Look", ["read-only scan:", "layout, parts,", "agents in use"], None),
             ("Propose", ["fit table +", "exact file list"], "you: ok"),
             ("Install", [".specs/kit/, skill", "per agent, rules", "block, git hook"], None),
             ("Interview", ["4–8 questions:", "requirements,", "architecture, gate"], "you: ok"),
             ("Approve", ["domain map +", "files to write"], "you: go"),
             ("Generate", [".specs/ written,", "linted, citations", "checked"], "✓ commit? yes")]
    xs = [105 + 150 * i for i in range(6)]
    b = head("“Follow GO.md for this project.”", "One paste. The agent does the work; you answer a few questions. Every question has a default.")
    for i in range(5):
        b += link(xs[i] + 16, 128, xs[i + 1] - 18, 128, 80 + i)
    for i, (name, lines, pl) in enumerate(steps):
        x = xs[i]
        b += node(x, 128, 90 + i, T["now"] if pl else None)
        b += tx(x, 172, f'<tspan class="mono faint" font-size="12">{i + 1}</tspan> {name}', "hand", 20, "ink", "middle")
        for j, ln in enumerate(lines):
            b += tx(x, 194 + 17 * j, esc(ln), "sans", 12.5, "muted", "middle")
        if pl:
            b += pill(x - 53, 252, 106, pl, T["done"] if pl.startswith("✓") else T["now"])
    b += tx(32, 312, "≈ 20 minutes · nothing changes before step 3 · setup resumes if the session ends", "sans", 13, "muted")
    return svg("go-flow", "Follow GO.md: six steps from one paste",
               "Paste one line; the agent looks, proposes, installs on your yes, interviews you, and generates the specs.",
               960, 332, b)


def daily_loop():
    ai, sc, hu = T["glow"], T["faint"], T["now"]
    nodes = {"Spec": (150, 170, "requirements → design", "planner · you approve", ai),
             "Task": (430, 170, "one box in tasks.md", "generator", ai),
             "Gate": (710, 170, "build · tests · spec_lint", "script, no AI", sc),
             "Review": (570, 320, "fresh context, file:line", "reviewer", ai),
             "Sync": (290, 320, "domains/ in same commit", "you commit", hu)}
    (sx, sy), (tx_, ty), (gx, gy), (rx, ry), (yx, yy) = [v[:2] for v in nodes.values()]
    b = head("Every change, the same loop",
             "One task at a time. Scripts decide pass or fail; a fresh reviewer reads the frozen diff; the spec ships with the code.")
    b += link(sx + 18, sy, tx_ - 20, ty, 100) + link(tx_ + 18, ty, gx - 20, gy, 101)
    b += S.pen(f"M{gx + 14},{gy + 4} Q{gx + 120},{gy + 4} {gx + 110},{gy + 80} Q{gx + 100},{ry} {rx + 22},{ry}") + chevron(rx + 20, ry, 3.1416, 0, T["pen"])
    b += link(rx - 18, ry, yx + 20, yy, 103)
    b += S.pen(f"M{yx - 18},{yy} C80,{yy} 40,{sy + 80} 60,{sy + 20} Q70,{sy} {sx - 18},{sy}") + chevron(sx - 18, sy, 0, 0, T["pen"])
    b += S.pen(f"M{gx - 14},{gy - 12} C{gx - 60},{gy - 70} {tx_ + 60},{ty - 70} {tx_ + 12},{ty - 12}", T["bad"], ' stroke-dasharray="6 6"') \
        + chevron(tx_ + 12, ty - 12, 2.2, 0, T["bad"])
    b += tx((tx_ + gx) // 2, 112, "red → retry once · red twice → planner", "hand", 17, "bad", "middle")
    b += tx(430, 270, "Not true yet? → a dated row in the Drift Register.", "sans", 13, "muted", "middle")
    b += tx(430, 290, "Not known? → UNKNOWN, never a guess.", "sans", 13, "muted", "middle")
    for i, (name, (x, y, d, who, wc)) in enumerate(nodes.items()):
        b += node(x, y, 110 + i, wc)
        b += tx(x, y + 38, name, "hand", 20, "ink", "middle") + tx(x, y + 56, esc(d), "sans", 12.5, "muted", "middle")
        b += tx(x, y + 74, esc(who), "mono", 12, wc if wc != ai else T["muted"], "middle")
    b += (tx(32, 428, "● AI role", "sans", 13, ai) + tx(124, 428, "● script", "sans", 13, sc) + tx(206, 428, "● human", "sans", 13, hu))
    return svg("daily-loop", "Every change, the same loop",
               "Spec, task, gate, review, sync: scripts decide pass or fail, a fresh reviewer reads the frozen diff, and a red gate "
               "retries once and then goes to the planner.", 960, 450, b)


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


def logo():
    """The brand ghost: same shape, colours from the tokens (the tick takes the light-theme green so it reads on the pale page)."""
    src = (ROOT / "docs/assets/specter-logo.svg").read_text()
    L = S.TOKENS["light"]
    for old, new in (("#1F2A5A", T["sky"]), ("#EDEBFF", T["ghost"]), ("#C9C3FF", T["glow"]), ("#3FD69A", L["done"])):
        src = src.replace(old, new)
    return src


def social():
    src = logo()
    ghost = src[src.index('<ellipse class="shadow"'):src.rindex("</svg>")]
    return svg("social", "specter: specs that don't go stale", "The specter ghost, the name and the tagline on a night sky.", 1280, 640,
               f'<g transform="translate(110,110) scale(1.6)">{ghost}</g>' + tx(590, 285, "specter", "serif", 118, "ink")
               + tx(594, 360, "Specs that don't go stale.", "hand", 44, "ink")
               + tx(594, 420, "A spec-first workflow for any AI coding agent.", "sans", 30, "muted")
               + tx(594, 470, "clone · paste one line · go", "mono", 26, "done"))


# ---------------------------------------------------------------- docs/overview/*.svg: convert in place

CARD = {"#f0dcd6": "k-a", "#ececec": "k-h"}


def overview_css(big):
    f = S.TOKENS["font"]
    n, s = (18, 13) if big else (16, 12)
    return (f'{S.font_face()}\n.n{{font:{n}px {f["hand"]};fill:{T["ink"]}}}.s{{font:{s}px {f["sans"]};fill:{T["muted"]}}}'
            f'.t{{font:12.5px {f["sans"]};fill:{T["ink"]}}}.code{{font:600 {s}px {f["mono"]};fill:{T["ink"]}}}'
            f'.l,.e{{font:{s}px {f["mono"]};letter-spacing:.06em;fill:{T["muted"]}}}.e{{letter-spacing:.12em;fill:{T["faint"]}}}'
            f'.l{{paint-order:stroke;stroke:{T["sky"]};stroke-width:6px;stroke-linejoin:round}}'
            f'.big{{font:italic 22px {f["serif"]};fill:{T["now"]}}}.mask,.bg{{fill:{T["sky"]}}}.lane{{fill:{T["sky-2"]}}}'
            f'.hr{{stroke:{T["line"]};stroke-width:1}}.b{{fill:{T["sky-3"]};stroke:{T["line"]};stroke-width:1}}'
            f'.k-a{{stroke:{T["now"]};stroke-width:1.5}}.k-h{{stroke:{T["review"]};stroke-width:1.5}}'
            f'.k-b,.k-off{{stroke-dasharray:5 4}}.k-off{{stroke:{T["dim"]}}}.a{{fill:none;stroke:{T["pen"]};stroke-width:2;opacity:.75}}'
            f'.a.aa{{stroke:{T["now"]}}}.ad{{stroke-dasharray:5 4}}.mk{{fill:{T["pen"]}}}.mkac{{fill:{T["now"]}}}')


def restyle(text, name):
    if MARK in text:
        return text
    w, h = re.search(r'viewBox="0 0 (\d+) (\d+)"', text).groups()
    title = re.search(r"<title[^>]*>(.*?)</title>", text, re.S).group(1)
    desc = re.search(r"<desc[^>]*>(.*?)</desc>", text, re.S).group(1)
    mids = re.findall(r'<marker id="([^"]+)"', text)
    body = re.sub(r"<style>.*?</style>|<defs>.*?</defs>|<title.*?</title>|<desc.*?</desc>|^<svg[^>]*>|</svg>\s*$", "", text, flags=re.S)
    body = re.sub(rf'<rect (class="bg" )?width="{w}" height="{h}"[^>]*/>', "", body, count=1)
    big = "class=" in body and 'class="b ' in body

    def rect(m):  # attr-based boxes become classes; a plain #f5f5f5 rect is a label mask
        a = m.group(1)
        if 'rx="' not in a:
            return f'<rect class="mask" {re.sub(r' fill="[^"]*"', "", a)}/>' if 'fill="#f5f5f5"' in a else m.group(0)
        k = CARD.get(re.search(r'fill="([^"]*)"', a).group(1), "k-s") if 'fill="' in a else ""
        a = re.sub(r' (fill|stroke|stroke-width)="[^"]*"', "", a)
        return f'<rect class="b {k}" {a}/>'
    if not big:
        body = re.sub(r"<rect ([^>]*)/>", rect, body)
        body = re.sub(r'<line ([^>]*)stroke="#bfc0c0"([^>]*)/>', r'<line class="hr" \1\2/>', body)
    body = re.sub(r'rx="6"', 'rx="12"', body)
    body = re.sub(r'rx="4"', 'rx="10"', body)
    for old, new in (("#4f5d75", T["pen"]), ("#bf4520", T["now"]), ("#2d3142", T["ink"])):
        body = body.replace(old, new)

    def ghostpass(m):  # the pen draws every arrow twice
        g = re.sub(r' marker-end="[^"]*"', "", m.group(0)).replace("<path", f'<path transform="translate(1 1)" opacity=".35" style="stroke-width:1"', 1)
        return m.group(0).replace("<path", '<path stroke-linecap="round" stroke-linejoin="round" opacity=".75" style="stroke-width:2"', 1) + g
    body = re.sub(r"<path [^>]*marker-end[^>]*/>", ghostpass, body)

    def star(m):  # a node on the corner of each big card
        a = dict(re.findall(r'(\w+)="([^"]*)"', m.group(0)))
        if float(a["width"]) < 60:
            return m.group(0)
        c = T["now"] if "k-a" in a["class"] else T["review"] if "k-h" in a["class"] else T["muted"]
        x, y = float(a["x"]) + 22, float(a["y"])
        dash = ' stroke-dasharray="3 3"' if "k-b" in a["class"] or "k-off" in a["class"] else ""
        return (m.group(0) + f'<circle cx="{x}" cy="{y}" r="8" fill="{T["sky"]}"/>' + (f'<circle cx="{x}" cy="{y}" r="4.5" fill="{c}"/>' if not dash else "")
                + S.pen(S.ink_ring(x, y, 8, int(x * 7 + y)), c, dash))
    body = re.sub(r'<rect class="b [^"]*"[^>]*/>', star, body)
    mk = "".join(f'<marker id="{m}" viewBox="0 0 10 10" refX="9" refY="5" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" '
                 f'orient="auto-start-reverse"><path d="M1,1 L9,5 L1,9" fill="none" stroke="{T["now"] if m.endswith("ac") else T["pen"]}" '
                 f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></marker>' for m in mids)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="{name}-title {name}-desc">\n'
            f'<title id="{name}-title">{title}</title><desc id="{name}-desc">{desc}</desc>\n{MARK}\n<style>\n{overview_css(big)}\n</style>\n<defs>{mk}</defs>\n'
            f'<rect x="0.5" y="0.5" width="{int(w) - 1}" height="{int(h) - 1}" rx="16" class="bg" stroke="{T["line"]}"/>\n{body.strip()}\n</svg>\n')


FILES = {"docs/img/factory-line.svg": factory_line, "docs/assets/go-flow.svg": go_flow, "docs/assets/daily-loop.svg": daily_loop,
         "docs/assets/lint-demo.svg": lint_demo, "docs/assets/specter-logo.svg": logo, "docs/assets/social-preview.svg": social}
OVERVIEW = {"workflow": "workflow", "trust-layer": "trust-layer", "factory-cast": "factory-cast", "factory-flow": "factory-task"}

if __name__ == "__main__":
    stale = 0
    for rel, fn in FILES.items():
        out, p = fn(), ROOT / rel
        if sys.argv[1:] == ["check"]:
            stale += p.read_text() != out
        else:
            p.write_text(out)
    for f, name in OVERVIEW.items():
        p = ROOT / f"docs/overview/{f}.svg"
        out = restyle(p.read_text(), name)
        if sys.argv[1:] == ["check"]:
            stale += p.read_text() != out
        else:
            p.write_text(out)
    sys.exit(1 if stale else 0)
