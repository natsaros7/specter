"""The factory's lifecycle views (v290 design.md, "The views"): docs/img/story-journey.svg, docs/img/task-run.svg and the page
docs/overview/task-flow.html, called from docs_diagrams.py. Every fact label is read at generation time, never typed here:
steps, checks, stations and on-failure kinds from docs/lifecycle.md; kinds, categories, rungs and causes from the rung map
(orchestrator/escalation.py); the round list and the seat runner from orchestrator/dispatch.py; models from
orchestrator/config.example.json; the AI-run cap and the dispatch timeout from orchestrator/core.py's load_config.
A kind the rung map lacks, a check id used but not defined, or a script step with no `path#symbol` raises: `check` exits 1.
"""
import ast
import html
import json
import re
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
import specter_style as S  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "orchestrator")]
import org_check  # noqa: E402
import escalation  # noqa: E402

DOC = "docs/lifecycle.md"
HEADS = {"phases": "| Phase | Name | Steps |", "steps": "| Id | Phase | Station | Step | Actor | Role | Where | Checks | On failure |",
         "checks": "| Id | Check | Verifies | Actor | Where |"}
SYMBOL = re.compile(r"`[^`\s]+#[A-Za-z_][\w-]*`")
STATIONS = {"setup": "Setup", "pass list": "Pass list", "build": "Build", "gates": "Gates", "review": "Review",
            "assemble": "Assemble", "publish": "Publish"}  # the Station column's values and their card titles
MARKS = {"script": ("muted", "●"), "agent": ("now", "◆"), "human": ("review", "▲")}
e = html.escape
DATA = None


def const(rel, name):
    """A literal module constant read with ast, for a module whose import has side effects or pulls in the whole orchestrator."""
    for node in ast.parse((ROOT / rel).read_text()).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(f"{rel} has no constant {name}")


def limits(runners):
    """(max_dispatches, timeout_s) as core.load_config defaults them for a config with only the example's runners."""
    import core  # noqa: PLC0415 - imports the kit through kitload: only when a view is drawn
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "config.json"
        p.write_text(json.dumps({"runners": runners}))
        c = core.load_config(p)
    return c["max_dispatches"], c["timeout_s"]


def load():
    """The tables and facts, read once per process: docs_diagrams draws three files from them."""
    global DATA
    DATA = DATA or read()
    return DATA


def read():
    """docs/lifecycle.md's three tables as dicts, checked against the rung map; plus the code facts the views draw."""
    lines = (ROOT / DOC).read_text().splitlines()
    t = {}
    for key, head in HEADS.items():
        rows = org_check.table(lines, head)
        if not rows:
            raise ValueError(f"{DOC}: no table with the header {head}")
        names = org_check.cells(head)
        t[key] = [dict(zip(names, c), line=n) for n, c in rows]
    checks = {c["Id"]: c for c in t["checks"]}
    for s in t["steps"]:
        at = f"{DOC}:{s['line']}: {s['Id']}"
        s["checks"] = [] if s["Checks"] in ("-", "") else [x.strip() for x in s["Checks"].split(",")]
        s["kinds"] = re.findall(r"`([^`]+)`", s["On failure"])
        for c in s["checks"]:
            if c not in checks:
                raise ValueError(f"{at}: check {c} is not defined in the Checks table")
        for k in s["kinds"]:
            if k not in escalation.KINDS:
                raise ValueError(f"{at}: halt kind `{k}` is not a key of the rung map (orchestrator/escalation.py#KINDS)")
        if s["Actor"] == "script" and not SYMBOL.search(s["Where"]):
            raise ValueError(f"{at}: a script step needs a `path#symbol` in Where")
        if s["Station"] and s["Station"] not in STATIONS:
            raise ValueError(f"{at}: station {s['Station']!r} has no card in lifecycle_views.STATIONS")
    cfg = json.loads((ROOT / "orchestrator/config.example.json").read_text())
    models = {r: re.search(r"claude-([a-z]+)-", v["model"]).group(1).title() for r, v in cfg["runners"].items()}
    cap, timeout = limits(cfg["runners"])
    commit = re.search(r"traced from the code at `([0-9a-f]{7,40})`", "\n".join(lines[:6]), re.I)
    return {"phases": t["phases"], "steps": t["steps"], "checks": checks, "models": models, "cap": cap, "timeout": timeout,
            "rounds": [r for r, _ in const("orchestrator/dispatch.py", "ROUNDS")], "seat": const("orchestrator/dispatch.py", "SEAT_RUNNER"),
            "seats": seat_rungs(), "commit": commit.group(1) if commit else "unknown"}


def seat_rungs():
    """The rungs route.SEATS gives a seat: its keys name escalation constants, so they are read by name."""
    for node in ast.parse((ROOT / "orchestrator/route.py").read_text()).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == "SEATS":
            return [getattr(escalation, k.attr) for k in node.value.keys]
    raise KeyError("orchestrator/route.py has no SEATS")


# ---------------------------------------------------------------------------------------------------- facts as words

def who(d, role, review=False):
    """review: the review station runs on the planner's model for a deep label (orchestrator/review.py#pick_runner)."""
    deep = f"; {d['models']['planner']} on a deep label" if review and role == "inspector" else ""
    return f"{role.title()} ({d['models'][role]}{deep})"


def rounds_text(d):
    """'Builder (Haiku) rounds 0-1, Planner (Opus) round 2', from the round list."""
    out, i = [], 0
    while i < len(d["rounds"]):
        j = i
        while j + 1 < len(d["rounds"]) and d["rounds"][j + 1] == d["rounds"][i]:
            j += 1
        out.append(f"{who(d, d['rounds'][i])} round{'s' if j > i else ''} {i}{f'-{j}' if j > i else ''}")
        i = j + 1
    return ", ".join(out)


def roles(steps):
    return list(dict.fromkeys(r.strip() for s in steps if s["Actor"] == "agent" for r in s["Role"].split(",") if r.strip()))


def decider(d, rung):
    return f"the {rung} seat when routable, else you" if rung in d["seats"] else "you"


# ---------------------------------------------------------------------------------------------------- svg helpers

def tx(x, y, s, cls="sans", size=13, fill="muted", anchor="start"):
    return f'<text x="{x}" y="{y}" class="{cls}" font-size="{size}" fill="var(--{fill})" text-anchor="{anchor}">{e(s)}</text>'


def box(x, y, w, h, fill="sky-2", stroke="line", sw=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="var(--{fill})" stroke="var(--{stroke})" stroke-width="{sw}"/>'


def arrow(pts, colour="pen", dash=None):
    d = "M" + " L".join(f"{x} {y}" for x, y in pts)
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    if x1 == x2:
        s = 1 if y2 > y1 else -1
        head = f"M{x2 - 5} {y2 - 8 * s} L{x2} {y2} L{x2 + 5} {y2 - 8 * s}"
    else:
        s = 1 if x2 > x1 else -1
        head = f"M{x2 - 8 * s} {y2 - 5} L{x2} {y2} L{x2 - 8 * s} {y2 + 5}"
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return S.pen(d, f"var(--{colour})", extra) + S.pen(head, f"var(--{colour})")


def label(x, y, s, colour="muted", anchor="middle"):
    """An arrow label on an opaque mask."""
    w = len(s) * 7.2 + 12
    x0 = x - w / 2 if anchor == "middle" else (x if anchor == "start" else x - w)
    return f'<rect x="{x0:.0f}" y="{y - 12}" width="{w:.0f}" height="17" rx="3" fill="var(--sky)"/>' + tx(x0 + w / 2, y + 1, s, "mono", 11, colour, "middle")


def lines_in(text, n):
    out, line = [], ""
    for wd in text.split():
        if line and len(line) + 1 + len(wd) > n:
            out.append(line)
            line = wd
        else:
            line = f"{line} {wd}".strip()
    return out + [line]


def svg(slug, title, desc, w, h, body, standalone):
    """standalone: its own font, colour variables (dark, light when preferred) and sky; inline, the page supplies them."""
    style = (f"<style>{S.font_face()}\n{S.css()}\n.hand{{font-family:var(--hand)}}.sans{{font-family:var(--sans)}}"
             f".mono{{font-family:var(--mono)}}</style><rect width=\"{w}\" height=\"{h}\" rx=\"16\" fill=\"var(--sky)\"/>") if standalone else ""
    size = f'width="{w}" height="{h}" ' if standalone else f'style="min-width:{w}px" '
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" {size}role="img" aria-labelledby="{slug}-title {slug}-desc">'
            f'<title id="{slug}-title">{e(title)}</title><desc id="{slug}-desc">{e(desc)}</desc>{style}{body}</svg>' + ("\n" if standalone else ""))


# ---------------------------------------------------------------------------------------------------- 1. the story's journey

def nodes(d):
    by = lambda ph, keep=lambda s: True: [s for s in d["steps"] if s["Phase"] == ph and keep(s)]  # noqa: E731
    human = lambda s: s["Actor"] == "human"  # noqa: E731
    spec_role = next(s["Role"] for s in d["steps"] if s["Id"] == "S03").strip().capitalize()
    return [("Pick a story", "Organizer · script", by("O"), "neutral"),
            ("AI writes the spec", f"{spec_role} AI · {d['models'][spec_role.lower()]}", by("S", lambda s: not human(s)), "neutral"),
            ("Approve the spec", "you · merge the spec PR", by("S", human), "review"),
            ("Pick the next task", "task loop · script", by("L"), "neutral"),
            ("Run the task", f"script + {len(roles(by('T')))} AIs · below", by("T"), "now"),
            ("Merge at the bar", "merge_bar.py · script", by("B"), "neutral"),
            ("Close the story", "after the last task · script", by("C"), "neutral"),
            ("You merge to main", "you · the story PR", by("H"), "review")]


def journey(d, standalone=True):
    W, bw, bh = 960, 214, 96
    xs, (y1, y2, y3) = [20, 258, 496, 726], (76, 256, 424)
    pos = [(xs[0], y1), (xs[1], y1), (xs[2], y1), (xs[3], y1), (xs[3], y2), (xs[2], y2), (xs[1], y2), (xs[0], y2)]
    m, b = bh // 2, ""
    for (ax, ay), (bx, by) in zip(pos, pos[1:]):  # arrows first, so they sit behind the cards
        b += arrow([(ax + bw, ay + m), (bx, by + m)] if ay == by and bx > ax else [(ax, ay + m), (bx + bw, by + m)] if ay == by
                   else [(ax + bw // 2 - 30, ay + bh), (ax + bw // 2 - 30, by)])
    b += arrow([(xs[2] + bw // 2 + 40, y2), (xs[2] + bw // 2 + 40, y1 + bh + 40), (xs[3] + 60, y1 + bh + 40), (xs[3] + 60, y1 + bh)], "done", "5 4")
    b += label(xs[2] + bw // 2 + 130, y1 + bh + 40, "NEXT TASK", "done")
    b += arrow([(xs[1] + 60, y1 + bh), (xs[1] + 60, y1 + bh + 24), (xs[1] - 14, y1 + bh + 24), (xs[1] - 14, y3 + 30), (xs[1], y3 + 30)], "bad", "4 3")
    for x, word in ((xs[3] + bw // 2 + 30, "HALT"), (xs[2] + 60, "HELD"), (xs[1] + bw - 50, "HELD")):
        b += arrow([(x, y2 + bh), (x, y3)], "bad", "4 3") + label(x, y2 + bh + 30, word, "bad")
    b += arrow([(xs[3] + bw - 40, y3), (xs[3] + bw - 40, y2 + bh)], "done", "5 4") + label(xs[3] + bw - 40, y2 + bh + 58, "RELEASED", "done")
    sx, ex = xs[2] + bw // 2, xs[1] + bw // 2  # spec send-back: lifecycle.md S10 to S12, a third one is held
    back = "changes requested: back to the Planner, at most 2"
    b += arrow([(sx, y1), (sx, y1 - 16), (ex, y1 - 16), (ex, y1)], "done", "5 4") + label((sx + ex) // 2, y1 - 16, back, "done")
    for n, ((name, by_, steps, tone), (x, y)) in enumerate(zip(nodes(d), pos), 1):
        b += box(x, y, bw, bh, f"fill-{tone}", {"now": "now", "review": "review"}.get(tone, "line"), 1.5 if tone != "neutral" else 1)
        b += tx(x + 14, y + 22, f"{n}", "mono", 12, "faint") + tx(x + 34, y + 24, name, "hand", 19, "ink") + tx(x + 14, y + 50, by_, "sans", 13)
        nc = len({c for s in steps for c in s["checks"]})
        b += tx(x + 14, y + 76, f"{len(steps)} step{'s' * (len(steps) != 1)} · {nc} check{'s' * (nc != 1)}", "mono", 12, "faint")
    managers = [r for r in dict.fromkeys(k[3] for k in escalation.KINDS.values()) if r in d["seats"]]
    people = [r for r in dict.fromkeys(k[3] for k in escalation.KINDS.values()) if r not in d["seats"]]
    b += box(xs[1], y3, xs[3] + bw - xs[1], 92, "fill-bad", "bad")
    b += tx(xs[1] + 16, y3 + 26, "Escalation: the work stops and someone is asked", "hand", 19, "ink")
    b += tx(xs[1] + 16, y3 + 50, f"{len(escalation.KINDS)} kinds, one map for task halts and story holds: a manager seat "
            f"({len(managers)} rungs) or you ({', '.join(people)}).", "sans", 13)
    b += tx(xs[1] + 16, y3 + 70, f"A seat answers only in the container runtime; a {escalation.FACTORY} asks none and is filed as an issue.", "sans", 13)
    ly = y3 + 120
    for x, mark, text in ((20, "review", "you decide"), (150, "now", "zoomed below")):
        b += f'<rect x="{x}" y="{ly}" width="14" height="14" rx="3" fill="var(--fill-{mark})" stroke="var(--{mark})"/>' + tx(x + 22, ly + 12, text)
    b += S.pen(f"M300 {ly + 7} L340 {ly + 7}", "var(--bad)", ' stroke-dasharray="4 3"') + tx(348, ly + 12, "stops and asks")
    b += S.pen(f"M470 {ly + 7} L510 {ly + 7}", "var(--done)", ' stroke-dasharray="5 4"') + tx(518, ly + 12, "goes round again")
    b += tx(20, 28, "The whole journey of a story, from 'pick' to main", "hand", 20, "ink")
    return svg("journey", "The whole journey of a story", f"{len(nodes(d))} phases from picking a story to the human merge into main, "
               "with the escalation exit and the loop back for the next task.", W, ly + 30, b, standalone)


# ---------------------------------------------------------------------------------------------------- 2. one task run

def wrap_checks(d):
    """The checks every AI run of a task makes: the ones all of phase T's agent steps share."""
    sets = [set(s["checks"]) for s in d["steps"] if s["Phase"] == "T" and s["Actor"] == "agent"]
    return [c for c in d["checks"] if all(c in x for x in sets)]


def station_rows(d):
    """One row per station: (title, id range, who, its own checks, what a failure does), in the table's order."""
    wrap, fix = wrap_checks(d), len(d["rounds"]) - 1
    groups = {}
    for s in d["steps"]:
        if s["Phase"] == "T" and s["Station"]:
            groups.setdefault(s["Station"], []).append(s)
    rows = []
    for key, steps in groups.items():
        rs = roles(steps)
        whom = "script" if not rs else "AI · " + (rounds_text(d) if set(rs) >= set(d["rounds"]) else ", ".join(who(d, r, key == "review") for r in rs))
        own = [d["checks"][c] for c in dict.fromkeys(c for s in steps for c in s["checks"]) if c not in wrap]
        if rs:
            own.insert(0, {"Id": "WRAP", "Check": f"+ {len(wrap)} AI-run checks", "Actor": "script", "Verifies": "", "Where": ""})
        by_rung = {}
        for k in dict.fromkeys(k for s in steps for k in s["kinds"]):
            by_rung.setdefault(escalation.rung(k), []).append(k)
        exits = sorted({m for s in steps for m in re.findall(r"exit (\d)", s["On failure"])})
        fails = ([f"→ fix round (max {fix})"] if any("fix round" in s["On failure"] for s in steps) else []) \
            + [f"{r}: {', '.join(ks)}" for r, ks in by_rung.items()] + ([f"exit {', '.join(exits)}"] if exits else [])
        rows.append((STATIONS[key], f"{steps[0]['Id']}-{steps[-1]['Id']}", whom, own, fails, key))
    return rows


def card(x, y, w, h, title, rng, whom, ai, note):
    b = box(x, y, w, h, "fill-now" if ai else "sky-2", "now" if ai else "line") + tx(x + 14, y + 20, rng, "mono", 11, "faint")
    b += tx(x + 14, y + 44, title, "hand", 20, "ink")
    ly = y + 66
    for ln in lines_in(whom, 30):
        b += tx(x + 14, ly, ln, "sans", 12)
        ly += 16
    return b + (tx(x + 14, ly + 6, note, "sans", 12, "now") if note else "")


def check_list(x, y, checks, per):
    b = ""
    for i, c in enumerate(checks):
        col, row = divmod(i, per)
        cx, cy = x + col * 200, y + row * 19
        tone, sym = MARKS[c["Actor"]]
        nm = c["Check"] if len(c["Check"]) <= 24 else c["Check"][:23] + "…"
        b += f'<g><title>{e(c["Id"] + ": " + c["Verifies"] + " [" + c["Where"].replace("`", "") + "]")}</title>'
        b += tx(cx, cy, sym, "sans", 11, tone) + tx(cx + 14, cy, nm, "sans", 13, "faint" if c["Id"] == "WRAP" else "ink") + "</g>"
    return b


def task_run(d, standalone=True):
    cx0, cw, kx, fx, fw, y = 120, 220, 356, 764, 180, 150
    b, rows = "", []
    for title, rng, whom, checks, fails, key in station_rows(d):
        cols = 2 if len(checks) > 6 else 1
        per = -(-len(checks) // cols)
        h = max(104, 30 + per * 19 + 14, 30 + len([ln for f in fails for ln in lines_in(f, 25)]) * 16 + 10)
        rows.append((title, rng, whom, checks, fails, key, y, h, per))
        y += h + 26
    for r1, r2 in zip(rows, rows[1:]):
        b += arrow([(cx0 + cw // 2, r1[6] + r1[7]), (cx0 + cw // 2, r2[6])])
    for title, rng, whom, checks, fails, key, yy, h, per in rows:
        note = f"↻ round 0 + up to {len(d['rounds']) - 1} fix rounds" if key == "build" else ""
        b += card(cx0, yy, cw, h, title, rng, whom, whom != "script", note)
        b += box(kx - 8, yy, fx - kx - 8, h) + check_list(kx + 6, yy + 24, checks, per)
        b += box(fx, yy, fw, h, "fill-bad") + tx(fx + 12, yy + 20, "if it fails", "mono", 11, "faint")
        ly = yy + 40
        for ln in (ln for f in fails for ln in lines_in(f, 25)):
            b += tx(fx + 12, ly, ln, "sans", 12, "ink")
            ly += 16
    yb = next(r[6] for r in rows if r[5] == "build") + 30  # the fix-round loops, drawn over the cards so their labels show
    # RED is the inner loop; its label sits left of its line, BLOCKERS' right of its own, where RED's line no longer reaches
    for i, (key, xr, word, side) in enumerate((("gates", 108, "RED", "end"), ("review", 30, "BLOCKERS", "start"))):
        ys = next(r[6] for r in rows if r[5] == key) + 40
        lx = xr + (8 if side == "start" else -8)
        b += arrow([(cx0, ys), (xr, ys), (xr, yb + 22 * i), (cx0, yb + 22 * i)], "now", "5 4") + label(lx, ys, word, "now", side)
    b += label(cx0 - 6, yb - 38, "FIX ROUND", "now", "end")
    dy = rows[-1][6] + rows[-1][7]
    b += arrow([(cx0 + cw // 2, dy), (cx0 + cw // 2, dy + 34)], "done") + S.star("dest", cx0 + cw // 2, dy + 56, seed=7, css=True)
    b += tx(cx0 + cw // 2 + 40, dy + 62, "Task PR into the story branch, then the bar merges it", "hand", 18, "ink")
    total = dy + 130
    wrap = wrap_checks(d)
    head = box(20, 20, 920, 110) + tx(36, 44, f"Every AI run (up to {d['cap']} per task, {d['timeout']} s each) is wrapped by "
                                              f"{len(wrap)} checks", "hand", 18, "ink")
    for i, c in enumerate(wrap):
        head += tx(36 + (i % 4) * 225, 68 + (i // 4) * 19, "● " + d["checks"][c]["Check"], "sans", 13, "ink")
    head += tx(36, 118, "Hover a check for what it verifies and where the code is.", "sans", 13)
    lg = total - 14
    leg = (tx(20, lg, "● script check") + tx(140, lg, "◆ an AI judges", "sans", 13, "now") + tx(270, lg, "▲ a human judges", "sans", 13, "review")
           + S.pen(f"M410 {lg - 4} L450 {lg - 4}", "var(--now)", ' stroke-dasharray="5 4"') + tx(458, lg, f"fix round (max {len(d['rounds']) - 1})"))
    return svg("taskrun", "One task run, every check", f"The {len(rows)} stations of one task run with the checks each makes, the fix-round "
               "loops back to Build, and the halt kind and rung each failure goes to.", 960, total + 6, head + b + leg, standalone)


# ---------------------------------------------------------------------------------------------------- 3. the page

def rung_table(d):
    rows = "".join(f"<tr><td><code>{e(k)}</code></td><td>{e(v[0])}</td><td>{e(v[3])}</td><td>{e(v[4] or 'named where it stops')}</td>"
                   f"<td>{e(decider(d, v[3]))}</td></tr>" for k, v in escalation.KINDS.items())
    return ("<table><thead><tr><th>Kind</th><th>Category</th><th>Rung</th><th>Cause</th><th>Who decides</th></tr></thead>"
            f"<tbody>{rows}</tbody></table>")


def chips(d, ids):
    out = ""
    for i in ids:
        c = d["checks"][i]
        tone, sym = MARKS[c["Actor"]]
        out += f'<span class="ck {tone}" title="{e(c["Verifies"] + " [" + c["Where"].replace("`", "") + "]")}">{sym} {e(c["Check"])}</span>'
    return out


def step_tables(d):
    out = ""
    for p in d["phases"]:
        trs = ""
        for s in (s for s in d["steps"] if s["Phase"] == p["Phase"]):
            rev = s["Station"] == "review"
            whom = e(s["Actor"]) + "".join(f" · {e(who(d, r.strip(), rev))}" for r in s["Role"].split(",") if r.strip())
            trs += (f'<tr id="{e(s["Id"])}"><td><code>{e(s["Id"])}</code></td><td><b>{e(s["Step"])}</b><div class="where">'
                    f'{e(s["Where"].replace("`", ""))}</div></td><td>{whom}</td><td>{chips(d, s["checks"])}</td>'
                    f'<td class="fail">{e(s["On failure"].replace("`", ""))}</td></tr>')
        n = sum(1 for s in d["steps"] if s["Phase"] == p["Phase"])
        out += (f'<details><summary><b>{e(p["Phase"])}</b> {e(p["Name"])} <span class="n">{n} steps</span></summary><table class="steps">'
                f'<thead><tr><th>Id</th><th>Step</th><th>Who</th><th>Checks</th><th>If it fails</th></tr></thead><tbody>{trs}</tbody></table></details>')
    return out


def catalogue(d):
    trs = "".join(f'<tr><td><code>{e(c["Id"])}</code></td><td class="{MARKS[c["Actor"]][0]}">{MARKS[c["Actor"]][1]} {e(c["Check"])}</td>'
                  f'<td>{e(c["Verifies"])}</td><td><code>{e(c["Where"].replace("`", ""))}</code></td></tr>' for c in d["checks"].values())
    return (f"<details><summary>All {len(d['checks'])} checks</summary><table class='steps'><thead><tr><th>Id</th><th>Check</th>"
            f"<th>What it verifies</th><th>Where</th></tr></thead><tbody>{trs}</tbody></table></details>")


CSS = """
body{margin:0;background:var(--sky);color:var(--ink);font:15px/1.55 var(--sans)}
main{max-width:1000px;margin:0 auto;padding:32px 20px 80px}
h1{font:400 40px/1.1 var(--serif);margin:0 0 6px} h2{font:400 26px/1.2 var(--serif);margin:48px 0 6px}
.lede{color:var(--muted);max-width:760px} .sub{color:var(--faint);font:12px var(--mono)} a{color:var(--ink)}
.fig{overflow-x:auto;background:var(--sky-2);border:1px solid var(--line);border-radius:16px;padding:8px;margin:16px 0}
.fig svg{display:block;width:100%;height:auto}
.hand{font-family:var(--hand)} .sans{font-family:var(--sans)} .mono{font-family:var(--mono)}
table{border-collapse:collapse;width:100%;font-size:13px;margin:8px 0}
th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
th{color:var(--faint);font-weight:600} code{font:12px var(--mono);color:var(--muted)}
details{background:var(--sky-2);border:1px solid var(--line);border-radius:12px;margin:8px 0;padding:6px 12px;overflow-x:auto}
summary{cursor:pointer;font-family:var(--hand);font-size:18px} .n{color:var(--faint);font:12px var(--mono)}
.ck{display:inline-block;margin:1px 4px 1px 0;padding:0 6px;border:1px solid var(--line);border-radius:10px;font-size:12px;color:var(--ink)}
.ck.now{border-color:var(--now)} .ck.review{border-color:var(--review)} .now{color:var(--now)} .review{color:var(--review)}
.fail{color:var(--bad);font:12px var(--mono)} .where{color:var(--faint);font:11px var(--mono)}
.stats{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0} .stat{background:var(--sky-2);border:1px solid var(--line);
border-radius:12px;padding:10px 16px} .stat b{display:block;font:400 30px var(--serif)} .stat span{color:var(--muted);font-size:13px}
.toggle{float:right;background:var(--sky-2);color:var(--ink);border:1px solid var(--line);border-radius:10px;padding:4px 10px;cursor:pointer}
"""


def stats(d):
    acts = [c["Actor"] for c in d["checks"].values()]
    return [(len(d["steps"]), "steps"), (len(d["checks"]), "distinct checks"), (acts.count("script"), "checked by a script"),
            (acts.count("agent"), "judged by an AI"), (acts.count("human"), "judged by you"),
            (sum(s["Actor"] == "agent" for s in d["steps"]), "places an AI is called"), (f"≤{d['cap']}", "AI runs per task"),
            (len(d["rounds"]) - 1, "fix rounds max")]


def page():
    d = load()
    fix = len(d["rounds"]) - 1
    stat_html = "".join(f'<div class="stat"><b>{e(str(a))}</b><span>{e(b)}</span></div>' for a, b in stats(d))
    body = f"""<main>
<button class="toggle" onclick="var r=document.documentElement;r.dataset.theme=r.dataset.theme==='light'?'dark':'light'">light / dark</button>
<h1>One task through the factory</h1>
<p class="sub">Every step and every check, read from <a href="../lifecycle.md">docs/lifecycle.md</a>, traced from the code at {e(d['commit'])}.
Regenerated by docs/design/docs_diagrams.py; G4 fails when the code moves under it.</p>
<p class="lede">A story is a feature. An AI writes its spec, you approve it, and the spec is cut into tasks. Each task runs on its own:
an AI writes the code, your checks run, a second AI reviews, and up to {fix} fix rounds follow. Then a script merges the task into the
story's branch. When every task is in, you merge the story into main. When anything fails past its retries, the work stops and
someone is asked: a manager AI or you.</p>
<div class="stats">{stat_html}</div>
<h2>1. The whole journey</h2>
<p class="lede">You act on the lilac cards: approving the spec and merging to main. Everything in between is scripts and AIs.</p>
<div class="fig">{journey(d, False)}</div>
<h2>2. Zoom: one task run, with every check</h2>
<p class="lede">Stations top to bottom. The middle column is every check the station makes; hover one for what it verifies and where
the code is. The right column is where a failure goes: a fix round, or a halt kind and the rung that decides it.</p>
<div class="fig">{task_run(d, False)}</div>
<p class="lede">Outside the factory, a human working by hand also gets the kit's pre-commit and pre-push hooks. Factory commits and pushes
skip them, so they are not on this path.</p>
<h2>3. Who is asked when it stops</h2>
<p class="lede">A halt in a task run and a hold on a story have a kind. The kind decides the rung and the default cause. A manager seat
answers only on platform runs in the container runtime, and never a {e(escalation.FACTORY)}; otherwise the stop waits for you.</p>
{rung_table(d)}
<h2>4. Every step, phase by phase</h2>
<p class="lede">The full trace. Open a phase to see each step, who does it, its checks and where a failure goes.</p>
{step_tables(d)}
{catalogue(d)}
</main>"""
    return (f"<!DOCTYPE html>\n<html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>One task through the factory</title><style>{S.font_face()}\n{S.css()}\n{CSS}</style></head><body>{body}</body></html>\n")


def story_journey():
    return journey(load())


def task_run_svg():
    return task_run(load())
