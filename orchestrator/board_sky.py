"""The constellation: one run as stars and paths, wide (rows are rounds) or vertical (phone). Pure: steps in, SVG text out,
no clock and no randomness beyond seeded wobble, so the same run draws the same bytes. Every journal-derived string goes
through esc(). Painted with var(--token) so the page's light and dark sets both work."""
import importlib.util
import random
import re
from html import escape
from pathlib import Path

_PATH = Path(__file__).resolve().parent.parent / "kit" / "scripts" / "specter_style.py"
_spec = importlib.util.spec_from_file_location("specter_style_for_board", _PATH)
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)

COL = {"preflight": 0, "passlist": 0, "build": 1, "fix": 1, "verify": 2, "gates": 3, "review": 4}  # PR or escalation: next free
ROUNDED = ("build", "verify", "gates", "review")  # short names that carry " r1" in a fix round
STAR = {"ok": "done", "bad": "bad", "live": "now", "todo": "todo"}  # board_model step state -> star state
DX, DY, X0, Y0 = 150, 130, 80, 70  # wide grid: column and row pitch, first star
VX, VY, VH = 60, 66, 330  # vertical: star x, row pitch, view width
CHAR_NAME, CHAR_SUB, LIMIT = 8.5, 7.2, 18  # label width estimates per character (hand 17 px, mono 12 px); text cut at LIMIT chars


def esc(v):
    return escape(str(v), quote=True)


def layout(steps):
    """[(step index, row, col)]: rows are rounds, columns are stages; a PR or escalation takes the next free column."""
    out, row, rnd, col = [], 0, 0, -1
    for i, s in enumerate(steps):
        if isinstance(s["round"], int) and s["round"] > rnd:
            row, rnd, col = row + 1, s["round"], -1
        col = max(COL.get(s["kind"], 0), col + 1)
        out.append((i, row, col))
    return out


def _dur(s):
    if s is None:
        return ""
    s = max(float(s), 0)
    return f"{s:.1f}s" if s < 10 else f"{int(s)}s" if s < 60 else f"{int(s) // 60}m {int(s) % 60:02d}s"


def _cut(t):
    return t if len(t) <= LIMIT else t[:LIMIT - 1] + "…"


def _name(s):
    return s["label"] + (f' r{s["round"]}' if s["round"] and s["kind"] in ROUNDED else "")


def _sub(s):
    if s["gates"]:
        return f'{sum(1 for _, st in s["gates"] if st == "bad")} of {len(s["gates"])} red' if any(
            st == "bad" for _, st in s["gates"]) else f'{len(s["gates"])} gates green'
    who = {"planner": "Planner", "builder": "Builder", "inspector": "Inspector"}.get(s["role"])
    return " · ".join(p for p in (who, _dur(s["seconds"])) if p)


def _star_state(s):
    return "dest" if s["kind"] == "pr" and s["state"] != "bad" else STAR.get(s["state"], "todo")


def _label(x, y, s, state, anchor):
    """(svg, box): the box is the estimated ink extent, the test checks it against stars and other labels."""
    name, sub = _cut(_name(s)), _cut(_sub(s))
    fill = {"bad": "bad", "now": "now"}.get(state, "muted" if state == "todo" else "ink")
    w = max(len(name) * CHAR_NAME, len(sub) * CHAR_SUB)
    x0 = x - w / 2 if anchor == "middle" else x
    svg = f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="hand" font-size="17" fill="var(--{fill})">{esc(name)}</text>'
    if sub:
        svg += f'<text x="{x}" y="{y + 17}" text-anchor="{anchor}" class="mono" font-size="12" fill="var(--muted)">{esc(sub)}</text>'
    return svg, (x0, y - 14, x0 + w, y + (21 if sub else 4))


def _path(a, b, sa, sb, seed):
    """A path from star a to star b: dashed red when a fell, dashed faint when b is not reached yet, inked when walked."""
    (x1, y1), (x2, y2) = a, b
    if sa["state"] == "bad":
        # the curve leaves below the fallen star's two label lines, so it never runs through its own words
        d = (f"M{x1},{y1 + 62} C{x1},{y1 + 84} {x2},{y2 - 56} {x2},{y2 - 18}" if x1 != x2 and y1 != y2 else
             f"M{x1 + 14},{y1} L{x2 - 14},{y2}" if y1 == y2 else f"M{x1},{y1 + 14} L{x2},{y2 - 16}")
        return f'<g class="fellback"><path d="{d}" fill="none" stroke="var(--bad)" stroke-width="1.6" stroke-dasharray="6 6" opacity="0.85"/></g>'
    # shortened to clear both stars; a live star's ring and glow need more room
    gap = lambda d: 22 if d == "live" else 14
    k = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 or 1
    ux, uy = (x2 - x1) / k, (y2 - y1) / k
    p, q = (x1 + ux * gap(sa["state"]), y1 + uy * gap(sa["state"])), (x2 - ux * gap(sb["state"]), y2 - uy * gap(sb["state"]))
    if sb["state"] == "todo" or sa["state"] == "live":
        return (f'<g class="ahead"><path d="M{p[0]:.1f},{p[1]:.1f} L{q[0]:.1f},{q[1]:.1f}" stroke="var(--faint)" stroke-width="1.6" '
                'stroke-dasharray="4 8" fill="none"/></g>')
    return f'<g class="walked">{S.pen(S.ink_line(*p, *q, seed), "var(--pen)")}</g>'


def _dust(w, h, n, seed, avoid):
    rng, out = random.Random(seed), []
    for _ in range(n):
        x, y, r, o = rng.uniform(10, w - 10), rng.uniform(10, h - 10), rng.choice((0.6, 0.8, 1.1)), rng.uniform(.2, .5)
        if not any(x0 - 8 < x < x1 + 8 and y0 - 8 < y < y1 + 8 for x0, y0, x1, y1 in avoid):
            out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="var(--ink)" opacity="{o:.2f}"/>')
    return "".join(out)


def build(steps, refs, wide=True, uid="sky"):
    """(svg, [(step index, x, y)], [label boxes]). `refs` maps a step index to its panel's id; a step with none is a plain group."""
    if wide:
        placed = layout(steps)
        pos = [(X0 + c * DX, Y0 + r * DY) for _, r, c in placed]
        vw, vh = 2 * X0 + max(c for _, _, c in placed) * DX, 2 * Y0 + max(r for _, r, _ in placed) * DY + 30
    else:
        pos = [(VX, 60 + i * VY) for i in range(len(steps))]
        vw, vh = VH, 60 + (len(steps) - 1) * VY + 50
    stars, labels, paths, marks = [], [], [], []
    for i, ((x, y), s) in enumerate(zip(pos, steps)):
        st = _star_state(s)
        svg, box = _label(x, y + 44, s, st, "middle") if wide else _label(VX + 40, y + 2, s, st, "start")
        labels.append(box)
        stars.append((i, x, y))
        live = ' aria-current="step"' if s["state"] == "live" else ""
        attrs = f'class="node {st}" data-kind="{esc(s["kind"])}"{live}'
        body = S.star(st, x, y, 80 + i, css=True) + svg
        marks.append(f'<a {attrs} href="#{esc(refs[i])}">{body}</a>' if i in refs else f"<g {attrs}>{body}</g>")
    for i in range(len(steps) - 1):
        paths.append(_path(pos[i], pos[i + 1], steps[i], steps[i + 1], 400 + i))
    ids = re.sub(r"\W", "_", uid)
    words = ", ".join(f'{_name(s)} {S.STATES[_star_state(s)][1]}' for s in steps)
    cls, view = ("wide", f"0 0 {vw} {vh}") if wide else ("tall", f"0 0 {vw} {vh}")
    avoid = labels + [(x - 30, y - 30, x + 30, y + 30) for _, x, y in stars]
    svg = (f'<svg class="{cls}" viewBox="{view}" width="100%" role="img" aria-labelledby="{ids}-t {ids}-d">'
           f'<title id="{ids}-t">The run so far</title><desc id="{ids}-d">{esc(words)}.</desc>'
           f'{_dust(vw, vh, 60 if wide else 24, 11, avoid)}{"".join(paths)}{"".join(marks)}</svg>')
    return svg, stars, labels


def sky(steps, refs, wide=True, uid="sky"):
    """The constellation SVG of a run's steps (board_model dicts), or "" for a run with none. `uid` keeps title ids unique per page."""
    return build(steps, refs, wide, uid)[0] if steps else ""
