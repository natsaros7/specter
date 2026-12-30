#!/usr/bin/env python3
"""The specter style gallery: one mockup page per surface, all from the kit's tokens and specter_style helpers. Stdlib only.

    python3 build.py            write the nine pages and diagram.svg next to this file
    python3 build.py check      exit 1 when a file there differs from what build.py would write
Pages take colours only through css() variables; stars come from specter_style.star(css=True), so one SVG follows the
light and dark sets. diagram.svg is the GitHub-safe exception (dark only).
"""
import html
import json
import random
import sys
import tempfile

sys.dont_write_bytecode = True  # importing specter_style must not leave __pycache__ in the repo
from pathlib import Path

OUT = Path(__file__).resolve().parent
DATA = OUT / "data"  # inputs, so OUT can point at a temp folder for `check`
sys.path.insert(0, str(OUT.parent))  # docs/design: specter_style (the kit module) and terminal_shot
import specter_style as S  # noqa: E402
import terminal_shot as TS  # noqa: E402

T, D = S.TOKENS, S.TOKENS["dark"]
e = html.escape
chip = S.chip  # chip(key, detail): the table word, then " · detail"


def star(state, x, y, seed=0):
    """The module's star painted with var(--token), the now glow animated."""
    return S.star(state, x, y, seed, css=True).replace('r="28" fill="var(--now)"', 'r="28" class="glow" fill="var(--now)"')


def penv(d, token, extra=""):
    return S.pen(d, f"var(--{token})", extra)


def dust(w, h, n, seed, busy=(), pad=(60, 22)):
    rng, out = random.Random(seed), []
    for _ in range(n):
        x, y, r, o = rng.uniform(10, w - 10), rng.uniform(10, h - 10), rng.choice((0.6, 0.8, 1.1)), rng.uniform(.2, .5)
        if all(abs(x - bx) > pad[0] or abs(y - by) > pad[1] for bx, by in busy):
            out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="var(--ink)" opacity="{o:.2f}"/>')
    return "".join(out)


def walked(a, b, seed):
    return penv(S.ink_line(*a, *b, seed), "pen")


def ahead(a, b):
    return (f'<path d="M{a[0]},{a[1]} L{b[0]},{b[1]}" stroke="var(--faint)" stroke-width="1.6" '
            f'stroke-dasharray="4 8" fill="none"/>')


def fellback(d, label=None, lx=0, ly=0):
    s = f'<path d="{d}" fill="none" stroke="var(--bad)" stroke-width="1.6" stroke-dasharray="6 6" opacity="0.85"/>'
    if label:
        s += f'<text x="{lx}" y="{ly}" class="hand" font-size="15" fill="var(--bad)">{e(label)}</text>'
    return s


def label(x, y, name, sub=None, state="ink", anchor="middle", size=19, sub_size=12):
    fill = {"bad": "bad", "now": "now", "todo": "muted", "stale": "muted", "review": "review"}.get(state, "ink")
    s = f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="hand" font-size="{size}" fill="var(--{fill})">{e(name)}</text>'
    if sub:
        s += (f'<text x="{x}" y="{y + sub_size + 6}" text-anchor="{anchor}" class="mono" font-size="{sub_size}" '
              f'fill="var(--muted)">{e(sub)}</text>')
    return s


# --- the shell every page shares ---
BASE_CSS = """
*{box-sizing:border-box}
html{background:var(--sky);color-scheme:dark}
@media (prefers-color-scheme:light){html:not([data-theme="dark"]){color-scheme:light}}
html[data-theme="light"]{color-scheme:light}
body{margin:0;background:var(--sky);color:var(--ink);font:15px/1.55 var(--sans)}
a{color:var(--ink);text-underline-offset:3px;text-decoration-color:var(--faint)}
a:hover{text-decoration-color:var(--ink)}
:focus-visible{outline:2px solid var(--focus);outline-offset:2px;border-radius:6px}
.wrap{max-width:1180px;margin:0 auto;padding:20px 40px 72px}
.top{display:flex;align-items:center;gap:16px;justify-content:space-between;padding:4px 0 18px;border-bottom:1px solid var(--line);margin-bottom:28px}
.top a.home{font:13px var(--sans);color:var(--muted);text-decoration:none}
.top a.home:hover{color:var(--ink)}
.eb{font:600 12px/1.4 var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--faint)}
h1{font:400 40px/1.15 var(--serif);margin:8px 0 10px;letter-spacing:-.01em}
h2{font:400 26px/1.2 var(--serif);margin:0 0 12px}
h3{font:600 15px/1.3 var(--sans);margin:0 0 8px}
p{margin:0 0 10px}
.lead{color:var(--muted);max-width:70ch;font-size:16px}
.panel{background:var(--sky-2);border:1px solid var(--line);border-radius:var(--radius);padding:20px 24px}
.raised{background:var(--sky-3)}
.hand{font-family:var(--hand)}
.mono{font-family:var(--mono);font-size:12.5px}
.serif{font-family:var(--serif)}
.muted{color:var(--muted)}.faint{color:var(--faint)}
.sky{fill:var(--sky)}
.chip{display:inline-flex;align-items:center;gap:6px;font:12.5px/1 var(--mono);color:var(--muted);white-space:nowrap}
.chip svg{flex:none;overflow:visible}
.btn{font:600 13px/1 var(--sans);padding:9px 14px;border-radius:10px;border:1px solid var(--line);background:var(--sky-3);color:var(--ink);cursor:pointer}
.btn:hover{border-color:var(--faint)}
.btn.primary{background:var(--now);border-color:var(--now);color:var(--sky)}
.ctl{display:flex;gap:10px;align-items:center;flex-wrap:wrap;justify-content:flex-end}
.theme{font:12.5px var(--mono);background:none;border:1px solid var(--line);color:var(--muted);border-radius:999px;padding:6px 12px;cursor:pointer}
svg text{font-family:var(--sans)}
svg .hand{font-family:var(--hand)}svg .mono{font-family:var(--mono)}svg .serif{font-family:var(--serif)}
.glow{transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-in-out infinite}
@keyframes pulse{50%{opacity:.04;transform:scale(1.15)}}
@media (prefers-reduced-motion:reduce){.glow,.anim{animation:none!important}.mover{display:none}}
.good{display:grid;grid-template-columns:1.25fr 1fr;gap:20px;margin-top:40px}
.good ul{list-style:none;padding:0;margin:0}
.good li{display:flex;gap:10px;padding:7px 0;border-top:1px solid var(--line);font-size:14px}
.good li:first-child{border-top:0}
.good li::before{content:"";flex:none;width:14px;height:14px;margin-top:3px;border:1.5px solid var(--done);border-radius:4px}
.not .x{font:12.5px var(--mono);color:var(--bad);margin:0 0 8px}
.not p{font-size:13.5px;color:var(--muted);margin:10px 0 0}
@media (max-width:760px){.wrap{padding:16px 18px 56px}h1{font-size:32px}.good{grid-template-columns:1fr}}
"""

# `.c-<key>` colours for every key in the one state table
STATE_CSS = "".join(f".c-{k}{{color:var(--{v[2]})}}" for k, v in S.STATES.items())

THEME_JS = S.theme_script()  # the one picker every page ships (#829), in the page's <head>


def good_panel(rules, not_text):
    lis = "".join(f"<li><span>{r}</span></li>" for r in rules)
    return (f'<section class="good" aria-label="What good looks like"><div class="panel"><div class="eb">What good looks '
            f'like</div><h2 style="margin-top:8px">Check these on this page</h2><ul>{lis}</ul></div>'
            f'<div class="panel not"><div class="eb">Not this</div><p class="x" style="margin-top:10px">✕ the look this replaces</p>'
            f'<p>{not_text}</p></div></section>')


def page(name, title, body, rules=None, not_text="", css="", js="", home=True):
    nav = '<a class="home" href="index.html">← specter style gallery</a>' if home else '<span class="eb">specter</span>'
    good = good_panel(rules, not_text) if rules else ""
    doc = (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
           f'<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="dark light">'
           f'<title>{e(title)}</title><style>\n{S.css()}\n{S.font_face()}\n{BASE_CSS}\n{css}\n</style>{THEME_JS}</head><body>'
           f'<div class="wrap"><header class="top">{nav}<div class="ctl"><button class="theme specter-theme" type="button">theme</button></div></header>'
           f'{body}{good}</div>{js}</body></html>\n')
    (OUT / name).write_text(doc)
    return doc


# ---------------------------------------------------------------------------------------------------------------
# 1. Control room (the factory board)
# ---------------------------------------------------------------------------------------------------------------
# the followed task: v4 link-cache, task 9, review live after one fix round (made-up story, made-up repo)
ZONES = (("the story", 0, 250), ("this task's run", 262, 626), ("into the story", 900, 200))
FLOOR = [("done", 50, "Pick", "Organizer", "21 Dec", ""), ("done", 125, "Spec", "Planner", "4m 12s", "$0.62"),
         ("done", 200, "Approval", "you", "merged", ""),
         ("done", 304, "Preflight", "script", "16s", ""), ("done", 392, "Pass list", "Inspector", "1m 09s", "$0.40"),
         ("done", 480, "Build", "Builder", "2m 50s", "$0.06"), ("done", 568, "Verify", "script", "8.7s", ""),
         ("done", 656, "Gates", "checks", "1m 58s", ""), ("now", 744, "Review", "Inspector", "1m 55s", "so far"),
         ("todo", 832, "PR", "script", "", ""), ("todo", 950, "Merge", "at the bar", "", ""), ("todo", 1050, "Close", "the story", "", "")]


def floor_svg():
    """Three zones left to right; the pen walks the done stations, the path ahead is dashed, the fix loop goes back to Build."""
    y, o = 116, []
    for name, x, w in ZONES:
        o.append(f'<rect x="{x}" y="0" width="{w}" height="220" rx="16" fill="var(--sky-2)" stroke="var(--line)"/>'
                 f'<text x="{x + 16}" y="30" class="hand" font-size="16" fill="var(--muted)">{e(name)}</text>')
    xs = [s[1] for s in FLOOR]
    for i in range(len(FLOOR) - 1):
        if xs[i + 1] - xs[i] < 100:  # within a zone
            o.append(walked((xs[i] + 14, y), (xs[i + 1] - 14, y), 700 + i) if FLOOR[i + 1][0] != "todo" else
                     ahead((xs[i] + 18, y), (xs[i + 1] - 12, y)))
    o.append(fellback(f"M{xs[7] - 8},{y - 14} C{xs[7] - 30},{y - 58} {xs[5] + 30},{y - 58} {xs[5] + 8},{y - 14}"))
    o.append(f'<text x="{(xs[5] + xs[7]) / 2 - 40}" y="{y - 52}" text-anchor="middle" class="hand" font-size="14" fill="var(--bad)">'
             f'a red check goes back to Build · 1 fix round</text>')
    for i, (st, x, name, who, took, cost) in enumerate(FLOOR):
        o.append(star(st, x, y, 90 + i) + label(x, y + 42, name, who, st, "middle", 18, 11))
        o += [f'<text x="{x}" y="{y + 75 + 14 * j}" text-anchor="middle" class="mono" font-size="11" fill="var(--faint)">{e(t)}</text>'
              for j, t in enumerate((took, cost)) if t]
    return (f'<svg class="wide" viewBox="0 0 1100 220" width="100%" role="img" aria-labelledby="ft fd"><title id="ft">The floor: '
            f'link-cache, task 9</title><desc id="fd">The story was picked, specced and approved; the run passed preflight, the '
            f'pass list, a build, a fix round back to Build and the gates; the Inspector is reviewing; the PR, the merge at the bar '
            f'and the close lie ahead.</desc>{"".join(o)}</svg>')


def floor_vsvg():
    """Phone width: the same twelve stations top to bottom, the zone named where it starts."""
    o, y, starts = [], 30, {0: "the story", 3: "this task's run", 10: "into the story"}
    for i, (st, _, name, who, took, cost) in enumerate(FLOOR):
        if i in starts:
            o.append(f'<text x="0" y="{y + 4}" class="hand" font-size="15" fill="var(--faint)">{starts[i]}</text>')
            y += 34
        o.append(star(st, 58, y, 90 + i) + label(96, y + 2, name, " · ".join(x for x in (who, took, cost) if x), st, "start", 18, 11))
        y += 58
    return f'<svg class="tall" viewBox="0 -14 330 {y}" width="100%" role="img" aria-label="The floor, top to bottom">{"".join(o)}</svg>'


TRACE = [("done", "Preflight", "script", [(0, 2.5)], 0, "16s · checks pass"),
         ("done", "Pass list", "Inspector · opus", [(4, 11)], 5, "1m 09s · pass list written · 5 tool calls"),
         ("done", "Build", "Builder · haiku", [(18, 27), (63, 9)], 30, "commit ca2a764 · 32 tool calls"),
         ("done", "Verify", "script", [(46, 1.4)], 0, "8.7s · 10 files, clean"),
         ("done", "Gates", "project checks", [(48, 14), (73, 6)], 0, "red, then green after the fix"),
         ("now", "Review", "Inspector · opus", [(80, 8)], 4, "working · 4 tool calls"),
         ("todo", "PR", "script", [], 0, "")]
AT = .88  # the playhead, as a share of the axis


def trace_html():
    rows = []
    for st, name, who, bars, ticks, made in TRACE:
        bs = "".join(f'<span class="bar {st}" style="left:{a}%;width:{w}%"></span>' for a, w in bars)
        a, w = bars[-1] if bars else (0, 0)
        tk = "".join(f'<i class="tk" style="left:{a + w * (j + .5) / ticks:.1f}%"></i>' for j in range(ticks))
        rows.append(f'<div class="row"><div class="rl"><svg width="18" height="18" viewBox="-9 -9 18 18" aria-hidden="true">'
                    f'{S.glyph(st)}</svg><span><b class="hand">{name}</b><span class="mono faint">{who}</span></span></div>'
                    f'<div class="tr">{bs}{tk}</div><div class="rs">{made}</div></div>')
    axis = "".join(f'<span style="left:{p}%">21:{10 + i * 2:02d}</span>' for i, p in enumerate((0, 22, 44, 66, 88)))
    return (f'<section class="panel trace" aria-label="The run on its clock"><div class="tc"><span class="mono muted">◂ ▸ ▸▸</span>'
            f'<span class="slider"><span style="width:{AT * 100:.0f}%"></span></span><span class="mono">21:18:34 · live</span></div>'
            f'<div class="rows" style="--x:{AT}"><div class="axis">{axis}</div>{"".join(rows)}<div class="phl" aria-hidden="true">'
            f'</div></div><p class="mono faint" style="margin:10px 0 0">Drag the line or step a station at a time.</p></section>')


def up_next():
    waits = [(38, "Retire the old link table", "done", "21 Dec 19:18"), (40, "Expire links after 30 days", "held", "22 Dec 15:18"),
             (43, "Rate-limit the redirect endpoint", "queued", "01:18"), (44, "Rotate the signing key", "guarded", "18:18")]
    li = "".join(f'<li><div class="rn wn">#{n} {e(t)}</div><div class="rm">{chip(w)}<span class="mono faint">picked {at}</span></div></li>'
                 for n, t, w, at in waits)
    return (f'<h3>Up next</h3><div class="mono faint">as of 21:16</div><div class="nx"><div class="rn">#42 Cache the short links '
            f'in Redis</div><span class="mono faint">picked 22 Dec 19:18</span></div><ul>{li}</ul>')


BOARD_CSS = """
.tall{display:none}
@media (max-width:640px){.wide{display:none}.tall{display:block;max-width:330px}}
.bgrid{display:grid;grid-template-columns:260px minmax(0,1fr);gap:20px;margin-top:24px;align-items:start}
.floor{grid-column:1/-1}
.stack{display:grid;grid-template-columns:minmax(0,1fr);gap:20px;min-width:0}
.rail h3{font:600 12px var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--faint);margin:0 0 2px}
.rail ul{list-style:none;margin:6px 0 18px;padding:0}
.rail li{padding:8px 0;border-top:1px solid var(--line)}
.rn{font:600 14px var(--sans);margin-bottom:4px;overflow-wrap:anywhere}.wn{font-weight:400;color:var(--muted)}
.rm{display:flex;justify-content:space-between;gap:4px 8px;flex-wrap:wrap;align-items:center}
.nx{background:var(--sky-3);border-radius:10px;box-shadow:inset 3px 0 0 var(--now);padding:8px 10px;margin-top:8px}
.oc{margin:0}
.rh{display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:8px 12px;min-width:0}.rh>div{min-width:0}
.tc{display:flex;gap:14px;align-items:center}.slider{flex:1;height:4px;border-radius:2px;background:var(--line);position:relative}
.slider span{display:block;height:4px;border-radius:2px;background:var(--now)}
.rows{position:relative;margin-top:30px;--l:170px;--r:240px}
.axis{position:absolute;left:calc(var(--l) + 12px);right:calc(var(--r) + 12px);top:-22px;height:16px}
.axis span{position:absolute;transform:translateX(-50%);font:11px var(--mono);color:var(--faint)}
.row{display:grid;grid-template-columns:var(--l) minmax(0,1fr) var(--r);gap:12px;align-items:center;padding:7px 0;border-top:1px solid var(--line)}
.rl{display:flex;gap:8px;align-items:center;min-width:0}.rl>span{min-width:0}
.rl .mono{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.rl svg{flex:none;overflow:visible}
.rl b{display:block;font-size:17px;font-weight:400}
.tr{position:relative;height:18px}.rs{font-size:13px;color:var(--muted)}
.bar{position:absolute;top:2px;height:14px;border-radius:5px;border:1px solid var(--done);background:var(--fill-done)}
.bar.now{border-color:var(--now);background:var(--fill-now)}
.tk{position:absolute;top:5px;width:1px;height:8px;background:var(--ink);opacity:.7}
.phl{position:absolute;top:-6px;bottom:0;width:2px;background:var(--now);
  left:calc(var(--l) + 12px + (100% - var(--l) - var(--r) - 24px) * var(--x))}
.waiting{border-color:var(--now)}
.do{background:var(--fill-now,var(--sky-3));border-radius:12px;padding:12px 14px;margin:10px 0 0}
.do .hand{font-size:18px;color:var(--now)}
@media (max-width:900px){.bgrid{grid-template-columns:minmax(0,1fr)}.rail{order:3}}
@media (max-width:640px){.rows{--l:104px;--r:0px}.rs{display:none}.row{grid-template-columns:var(--l) minmax(0,1fr)}
  .axis{right:0}.axis span:nth-child(even){display:none}.phl{left:calc(var(--l) + 12px + (100% - var(--l) - 12px) * var(--x))}}
"""


def board():
    runs = [("now", "link-cache · task 9", "Review, round 1", "8m 41s"), ("bad", "link-cache · task 6", None, "6m 40s"),
            ("dest", "link-cache · task 7", None, "10m 34s")]
    rail = "".join(f'<li><div class="rn">{e(n)}</div><div class="rm">{chip(s, w)}<span class="mono faint">{t}</span></div></li>'
                   for s, n, w, t in runs)
    body = f"""
<div class="eb">specter · control room · live · as of 21:18</div>
<h1>The control room</h1>
<p class="lead">One task followed through the factory: where it is, how long each station took and what it cost, and what
the organizer picks next. You are called in only when a run escalates.</p>
<div class="bgrid">
  <section class="floor" aria-label="The task on the factory floor">{floor_svg()}{floor_vsvg()}
    <p class="oc">{chip("now", "Review: the Inspector is working")}</p></section>
  <aside class="panel rail">{up_next()}<h3>Runs</h3><div class="mono faint">3 runs · $2.47 today</div><ul>{rail}</ul>
  <h3>Stories</h3><ul><li><div class="rn">link-cache <span class="mono faint">#42</span></div>
  <div class="rm">{chip("in-progress", "Tasks")}<span class="mono faint">$3.09 of $15.00</span></div></li></ul></aside>
  <main class="stack">
    {trace_html()}
    <section class="panel waiting"><div class="rh"><h2 style="margin:0">Waiting on you</h2><span class="mono c-now">1</span></div>
      <div class="rh" style="margin-top:12px"><div><div class="mono faint">link-cache · task 6</div>
        <h3 style="font-size:17px;margin:6px 0">gates red twice: LinkCacheIT</h3></div>{chip("bad", "escalated 20:25")}</div>
      <div class="do"><span class="hand">Do this</span><p style="margin:4px 0 0">Edit the spec: the test expects a TTL the
      task text never names. A rerun starts a new run.</p></div>
    </section>
  </main>
</div>"""
    rules = ["The floor reads left to right in three zones: the story, this task's run, into the story. One <b>now</b>: the "
             "open station, with the ghost over it.",
             "The loop back to Build is dashed 6 6 in <b>bad</b> and says <i>a red check goes back to Build · 1 fix round</i>.",
             "The trace puts each run station on the run's own clock, a tick per tool call; the playhead is the one gold line.",
             "<i>Up next</i> is one line: the story the organizer carries next. Every other pick says why it waits in one word "
             "beside its star, and when it was picked.",
             "Hand font for zones, stations and <i>Do this</i>; ids, times and costs stay mono.",
             "At 390 px the floor turns vertical, the trace drops its right column, the rail follows the run; nothing scrolls "
             "sideways."]
    page("board.html", "specter: control room", body, rules,
         "The v240 board: the run as a constellation of stars on a sky, a step drawer beside it, no time axis to replay "
         "and no word on what the factory picks next.", BOARD_CSS)


# ---------------------------------------------------------------------------------------------------------------
# 2. Spec page (what v230's spec_view.py renders)
# ---------------------------------------------------------------------------------------------------------------
def what_changes_svg():
    o = [dust(960, 300, 40, 21, [(220, 150), (720, 150), (470, 150)], (190, 120))]
    # before: a long scroll of markdown
    o.append(penv("M90,48 h220 v196 h-220 z", "pen"))
    for i in range(11):
        w = 120 + (i * 37) % 60
        o.append(f'<path d="M110,{70 + i * 15} h{w}" stroke="var(--dim)" stroke-width="3" stroke-linecap="round"/>')
    o.append(f'<path d="M110,{70 + 10 * 15} h70" stroke="var(--bad)" stroke-width="3" stroke-linecap="round"/>')
    o.append(label(200, 30, "355-line design.md", None, "ink", size=18))
    o.append(label(200, 270, "Q1 to Q3 at the end", None, "bad", size=16))
    # arrow
    o.append(penv(S.ink_line(350, 150, 560, 150, 9), "pen"))
    o.append(penv("M548,140 L562,150 L548,160", "pen"))
    o.append(label(455, 134, "spec_view.py", None, "ink", size=17))
    # after: one page with cards and a graph
    o.append(penv("M610,48 h260 v196 h-260 z", "pen"))
    for i, x in enumerate((628, 712, 796)):
        o.append(f'<rect x="{x}" y="66" width="66" height="54" rx="8" fill="none" stroke="var(--line)"/>')
    o.append('<rect x="712" y="66" width="66" height="54" rx="8" fill="none" stroke="var(--pen)" stroke-width="2.5"/>')
    o.append('<path d="M728,93l7,7 14,-15" fill="none" stroke="var(--pen)" stroke-width="2" stroke-linecap="round"/>')
    o.append(S.glyph("done", 650, 190, 4) + S.glyph("done", 700, 170, 5) + S.glyph("todo", 750, 196) + S.glyph("todo", 800, 176))
    o.append(penv(S.ink_line(650, 190, 700, 170, 31), "pen") + penv(S.ink_line(700, 170, 750, 196, 32), "pen"))
    o.append(ahead((757, 192), (794, 178)))
    o.append(label(740, 30, "one page to look at", None, "ink", size=18))
    o.append(label(740, 270, "pick, then copy one line", None, "ink", size=16))
    return (f'<svg viewBox="0 0 960 290" width="100%" role="img" aria-labelledby="wt wd"><title id="wt">What changes</title>'
            f'<desc id="wd">Before: a 355-line design.md with the open questions at its end. After: spec_view.py renders one '
            f'page with option cards, a task graph and a copy line.</desc>{"".join(o)}</svg>')


def graph_svg():
    # snapshot 2026-12-10 21:00: tasks 1 and 2 merged, 3 being built, 4 and 6 ready, 5 and 7 waiting
    n = {1: ("done", 90, 170, "Leads + parser", "merged"), 2: ("done", 240, 170, "The page", "merged"),
         3: ("now", 420, 70, "Task graph", "now · Builder"), 4: ("todo", 420, 170, "ADR stubs", "ready"),
         6: ("todo", 420, 270, "Flow docs", "ready"), 5: ("todo", 600, 170, "Gate renders", "waiting on 3, 4"),
         7: ("todo", 780, 170, "Proof on specs", "waiting on 5, 6")}
    routes = {(1, 2): [], (2, 3): [(320, 170), (320, 70)], (2, 4): [], (2, 6): [(320, 170), (320, 270)],
              (3, 5): [(520, 70), (520, 170)], (4, 5): [], (5, 7): [], (6, 7): [(780, 270)]}
    o = [dust(960, 340, 40, 5, [(v[1], v[2]) for v in n.values()] + [(v[1], v[2] + 40) for v in n.values()] + [(920, 190)], (80, 30))]
    for (a, b), mid in routes.items():
        pts = [n[a][1:3]] + mid + [n[b][1:3]]
        if n[a][0] == "done":
            o.append("".join(walked(p, q, 500 + a * 10 + b + i) for i, (p, q) in enumerate(zip(pts, pts[1:]))))
        else:
            o.append(f'<path d="M{" L".join(f"{x},{y}" for x, y in pts)}" fill="none" stroke="var(--faint)" '
                     f'stroke-width="1.6" stroke-dasharray="4 8"/>')
    o.append(ahead((792, 170), (894, 170)))
    for k, (s_, x, y, name, word) in n.items():
        faint = word.startswith("waiting")
        if s_ == "todo":
            o.append(f'<circle cx="{x}" cy="{y}" r="11" fill="var(--sky-2)" stroke="var(--{S.STATES["waiting" if faint else "ready"][2]})" '
                     f'stroke-width="1.5" stroke-dasharray="3 3"/><text x="{x}" y="{y + 4}" text-anchor="middle" '
                     f'class="mono" font-size="12" fill="var(--muted)">{k}</text>')
        else:
            o.append(star(s_, x, y, 60 + k))
        o.append(label(x, y + (-44 if k == 7 else 38), f"{k} {name}", word, "now" if s_ == "now" else ("todo" if faint else "ink"), size=19, sub_size=13))
    o.append(star("dest", 920, 170, 9))
    o.append(label(920, 216, "story PR", "#513", "ink", size=19, sub_size=13))
    return (f'<svg viewBox="0 0 980 340" width="100%" role="img" aria-labelledby="gt gd"><title id="gt">Task graph, v230</title>'
            f'<desc id="gd">Tasks 1 and 2 merged; task 3 is being built; tasks 4 and 6 are ready; task 5 waits on 3 and 4; '
            f'task 7 waits on 5 and 6; then the story PR.</desc>{"".join(o)}</svg>')


def card(key, lab, trade, tags="", cls=""):
    return (f'<div class="opt {cls}"><div class="ok"><span class="mono key">{key}</span>{tags}</div>'
            f'<div class="ol">{e(lab)}</div><div class="ot muted">{e(trade)}</div></div>')


SPEC_CSS = """
.meta{display:flex;gap:22px;align-items:center;flex-wrap:wrap;margin:16px 0 8px}
.prog{display:inline-flex;align-items:center;gap:2px}.prog svg{overflow:visible}.prog .mono{margin-left:8px}
.sec{margin-top:24px}
.q{margin-bottom:16px}
.qh{display:flex;gap:12px;align-items:baseline;justify-content:space-between;flex-wrap:wrap}
.qh h3{flex:1;font-size:17px;margin:0}
.opts{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;margin-top:12px}
.opt{border:1px solid var(--line);border-radius:12px;padding:14px 16px;background:var(--sky)}
.opt .ok{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:6px}
.opt .key{border:1px solid var(--line);border-radius:6px;padding:1px 7px}
.opt .chip{white-space:normal}
.opt .ol{font-weight:600}.opt .ot{font-size:14px;margin-top:4px}
.opt.decided{border-color:var(--done);background:var(--fill-done,var(--sky))}
.opt.dim{opacity:.6}
.opt.picked{border:3px solid var(--now);background:var(--fill-now,var(--sky-3));padding:12px 14px}
.pick{font:700 12.5px var(--sans);color:var(--sky);background:var(--now);border-radius:999px;padding:3px 9px}
.tag{font:12px var(--mono);color:var(--muted);border:1px solid var(--line);border-radius:999px;padding:1px 8px}
.acts{display:flex;gap:10px;margin-top:14px;flex-wrap:wrap}
.disc{display:flex;gap:10px;align-items:baseline;margin-top:12px;font-size:14px}.disc .hand{font-size:18px}
.copy{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}
.copy code{display:inline-block;font-size:15px;margin-top:6px;padding:6px 10px;background:var(--sky);border:1px solid var(--line);border-radius:8px}
.legend{display:flex;gap:18px;flex-wrap:wrap;border-top:1px solid var(--line);padding-top:12px}
summary{cursor:pointer;list-style:none}summary::-webkit-details-marker{display:none}
table{width:100%;border-collapse:collapse;margin-top:12px;font-size:14px}
td{padding:9px 8px;border-top:1px solid var(--line);vertical-align:top}
"""


def spec():
    rec = '<span class="tag">recommended</span>'
    q1 = (card("a", "spec_lint calls spec_format.py, pin 977 to 982", "One lint wherever it already runs; five more lines "
               "in a pinned file.", rec + chip("done", "decided 2026-12-10 · maintainer"), "decided") +
          card("b", "A separate spec_view.py --check", "No pin change; every hook, playbook and gate gains a second lint command.",
               "", "dim"))
    q5 = (card("a", "Ticks in tasks.md, offline", "The gate can render it; on main the ticks lag until the story PR merges.",
               rec + '<span class="pick">✓ your pick</span>', "picked") +
          card("b", "--live reads GitHub issue state", "Current on any branch; network, a token, and a mode no gate can run."))
    acts = ('<div class="acts"><button class="btn" type="button" aria-pressed="true">Picked a</button>'
            '<button class="btn" type="button">Dismiss</button><button class="btn" type="button">Discuss</button></div>')
    tasks = [("done", 1), ("done", 2), ("now", 3), ("todo", 4), ("todo", 5), ("todo", 6), ("todo", 7)]
    trow = "".join(f'<svg width="22" height="22" viewBox="-11 -11 22 22" aria-hidden="true">{S.glyph(s)}</svg>' for s, _ in tasks)
    reqs = [("01", "Summaries live in the text that is already there.", "1"),
            ("02", "A decisions block in design.md.", "1"),
            ("04", "One command writes one local page and opens nothing.", "2"),
            ("07", "Decisions as option cards.", "2"),
            ("08", "The task graph.", "3"),
            ("10", "ADR stubs from decided entries.", "4"),
            ("15", "A pick is unmistakable and remembered.", "2, 7")]
    rrows = "".join(f'<tr><td class="mono">REQ-V230-{i}</td><td><b>{e(t)}</b></td><td class="mono muted">task {k}</td></tr>'
                    for i, t, k in reqs)
    body = f"""
<div class="eb">spec · v230-visual-spec-review · #513 · branch spec/v230-visual-spec-review</div>
<h1>Visual spec review: one local page per feature</h1>
<p class="lead">As the maintainer reviewing a spec, I want one local page per feature that shows what changes, lets me pick
or dismiss each open option and copy one line back, and draws the task order as a graph.</p>
<div class="meta">{chip("proposed", "waiting for your review")}<span class="prog">{trow}<span class="mono muted">2 of 7 tasks
merged</span></span><span class="mono faint">15 requirements · 5 decisions, 1 open</span></div>

<section class="panel sec"><h2>What changes</h2>{what_changes_svg()}</section>

<section class="sec"><h2>Decisions</h2>
  <div class="panel q"><div class="qh"><span class="mono">Q1</span><h3>Where does the lint check of the new fields run?</h3>
    {chip("done", "decided")}</div><p class="muted">spec_lint.py is pinned at 977 lines, over the 500-line budget, and a pin
    change is the maintainer's call.</p><div class="opts">{q1}</div></div>
  <div class="panel q open"><div class="qh"><span class="mono">Q5</span><h3>Where does a task's state come from?</h3>
    {chip("review", "open")}</div><p class="muted">Since v200 a task PR ticks its own line on the story's integration branch,
    so the ticks there are current.</p><div class="opts">{q5}</div>{acts}
    <div class="disc"><span class="hand">Discuss</span><span class="muted">a note for the planner, kept in design.md as a
    <span class="mono">discussion:</span> line</span></div></div>
  <div class="panel copy"><div><div class="eb">your line to paste into #513</div>
    <code class="mono">v230: Q5=a</code></div><button class="btn primary" type="button">Copy line</button></div>
</section>

<section class="panel sec"><div class="qh"><h2 style="margin:0">Task graph</h2><span class="mono faint">snapshot 2026-12-10
21:00 · ticks on story/visual-spec-review/integration</span></div>{graph_svg()}
  <div class="legend">{chip("done", "merged")}{chip("now", "building")}{chip("ready")}
  {chip("waiting")}{chip("dest", "story PR")}</div>
</section>

<section class="sec"><details class="panel" open><summary><h2 style="display:inline">Requirements</h2>
  <span class="mono faint">&nbsp; 15, showing 7 · the bold lead is the summary</span></summary>
  <table>{rrows}</table></details></section>
"""
    rules = ["A pick is unmistakable: a 3 px <b>now</b> border, a raised tint and a <i>✓ your pick</i> badge; "
             "a decided option carries a <b>done</b> star with date and who.",
             "Ready and waiting share the to-do ring and differ by word (and faintness), never by colour alone.",
             "Walked edges in the pen; edges ahead dashed 4 8 in <b>faint</b>; the story PR is the four-point star.",
             "Spec text stays sans and mono; hand only on the picture's labels and graph node names.",
             "One copy line in mono, one primary button. Requirements sit behind a <i>details</i> with the bold lead.",
             "Two golds only: the task being built and the reader's pick."]
    page("spec.html", "specter: spec page (v230)", body, rules,
         "The navy spec report: the right tokens but no pen and no stars; progress bars and colour-only status words "
         "(<i>Done</i>, <i>In progress</i>).", SPEC_CSS)


# ---------------------------------------------------------------------------------------------------------------
# 3. Status report
# ---------------------------------------------------------------------------------------------------------------
def burndown_svg():
    rows = json.loads((DATA / "burndown.json").read_text())
    import datetime as dt
    t0 = dt.datetime(2026, 12, 9)
    ts = lambda s: (dt.datetime.strptime("2026 " + s, "%Y %b %d %H:%M") - t0).total_seconds() / 3600
    X0, X1, Y0, Y1, H = 64, 830, 286, 30, 132.0  # plot box; H hours on x (Dec 09 00:00 to Dec 14 12:00)
    x = lambda h: X0 + (X1 - X0) * h / H
    y = lambda v: Y0 - (Y0 - Y1) * v / 45
    o = []
    for v in range(0, 50, 10):
        o.append(f'<path d="M{X0},{y(v):.1f}H{X1}" stroke="var(--line)" stroke-width="1"/>'
                 f'<text x="{X0 - 10}" y="{y(v) + 4:.1f}" text-anchor="end" class="mono" font-size="12" fill="var(--faint)">{v}</text>')
    for i, d in enumerate(("Dec 09", "Dec 10", "Dec 11", "Dec 12", "Dec 13", "Dec 14")):
        o.append(f'<path d="M{x(i * 24):.1f},{Y0}v5" stroke="var(--line)"/><text x="{x(i * 24):.1f}" y="{Y0 + 20}" '
                 f'text-anchor="middle" class="mono" font-size="12" fill="var(--faint)">{d}</text>')
    step = lambda col: "M" + " L".join(f"{x(ts(r[0])):.1f} {y(r[col]):.1f}" for r in _steps(rows, col))
    o.append(f'<path d="{step(1)}" fill="none" stroke="var(--muted)" stroke-width="1.2" stroke-dasharray="6 4"/>')
    nowx, nowy = x(ts("Dec 11 11:00")), y(24)
    endx = x(ts("Dec 13 23:11"))
    o.append(f'<path d="M{nowx:.1f},{nowy:.1f} L{endx:.1f},{Y0}" stroke="var(--faint)" stroke-width="1.6" stroke-dasharray="4 8"/>')
    o.append(penv(step(3), "pen"))
    o.append(f'<circle cx="{endx:.1f}" cy="{Y0}" r="5" fill="none" stroke="var(--faint)" stroke-width="1.5" stroke-dasharray="2 2"/>')
    o.append(f'<circle cx="{nowx:.1f}" cy="{nowy:.1f}" r="5" fill="var(--now)"/>' + penv(S.ink_ring(nowx, nowy, 9, 2), "now"))
    o.append(f'<text x="{nowx + 14:.1f}" y="{nowy - 10:.1f}" class="hand" font-size="17" fill="var(--now)">24 open now</text>')
    o.append(f'<text x="{x(ts("Dec 10 15:34")) + 12:.1f}" y="{y(43) - 8:.1f}" class="mono" font-size="12" fill="var(--muted)">scope 43</text>')
    o.append(f'<text x="{nowx + 10:.1f}" y="{Y0 - 32}" class="mono" font-size="12" fill="var(--muted)">projection Dec 13 23:11'
             f'</text><text x="{nowx + 10:.1f}" y="{Y0 - 16}" class="mono" font-size="12" fill="var(--muted)">48 h pace, no new scope</text>')
    o.append(f'<path d="M{X0},{Y1 - 8}V{Y0}H{X1}" fill="none" stroke="var(--line)" stroke-width="1"/>')
    return (f'<svg viewBox="0 0 860 320" width="100%" role="img" aria-labelledby="bt bd"><title id="bt">Milestone 0.14.0: '
            f'24 of 43 issues open</title><desc id="bd">Open issues rose from 9 at kickoff to 32 as v200 to v230 tasks were '
            f'filed, then fell to 24 by Dec 11 11:00. At the last 48 hours pace the milestone empties on Dec 13 23:11 if '
            f'no scope is added.</desc>{"".join(o)}</svg>')


def _steps(rows, col):
    out = [rows[0]]
    for r in rows[1:]:
        out.append([r[0]] + out[-1][1:])  # horizontal run to the new time, then the jump
        out.append(r)
    return [(r[0], *r[1:]) for r in out]


STATUS_CSS = """
.goal{margin:18px 0}
.phases{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.phase .pt{font:600 15px/1.3 var(--sans);margin-top:4px}
.sec{margin-top:24px}
.bh{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;flex-wrap:wrap;margin-bottom:8px}
.nums{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap}.big{font-size:44px;line-height:1;margin-left:14px}
.legend{display:flex;gap:18px;flex-wrap:wrap;border-top:1px solid var(--line);padding-top:12px}
.stories{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.sh{display:flex;justify-content:space-between;align-items:baseline}.sn{font-size:20px}
.tr{display:flex;gap:8px;margin:10px 0 4px}.t{display:flex;flex-direction:column;align-items:center}.t svg{overflow:visible}
.story p{margin:4px 0 0}
.panel.story{background:var(--fill-neutral,var(--sky-2))}
.two{display:grid;grid-template-columns:1.4fr 1fr;gap:20px;align-items:start}
.next{margin:0;padding:0;list-style:none}
.next li{display:grid;grid-template-columns:150px 1fr;gap:12px;padding:9px 0;border-top:1px solid var(--line);font-size:14px}
.next li:first-child{border-top:0}
.waiting{border-color:var(--now)}
@media (max-width:900px){.phases,.stories,.two{grid-template-columns:1fr}.next li{grid-template-columns:1fr}}
"""


def status():
    stories = [("v200", "integration-branch publishing", 368, ["done"] * 7 + ["now", "todo"], "7 of 9 merged · task 8 in flight"),
               ("v210", "organizer", 331, ["done"] * 3 + ["now"] + ["todo"] * 3, "3 of 7 merged · task 6 is the P2 exit test"),
               ("v220", "tracker structure", 492, ["done"] * 3 + ["now", "now", "todo"], "3 of 6 merged · tasks 4 and 5 in flight"),
               ("v230", "visual spec review", 513, ["done"] * 5 + ["review", "now"], "5 of 7 merged · task 6 needs your merge")]
    cards = ""
    for sid, name, num, ts_, note in stories:
        row = "".join(f'<span class="t"><svg width="22" height="22" viewBox="-11 -11 22 22" aria-hidden="true">{S.glyph(s, seed=i)}'
                      f'</svg><span class="mono">{i + 1}</span></span>' for i, s in enumerate(ts_))
        cards += (f'<div class="panel story"><div class="sh"><span class="hand sn">{sid} {name}</span>'
                  f'<span class="mono faint">#{num}</span></div><div class="tr">{row}</div><p class="mono muted">{note}</p></div>')
    phases = [("dest", "P1 · 0.13.0", "The factory delivers on specter",
               "19 of 19 closed · released 2026-12-09"),
              ("now", "P2 · 0.14.0", "Card to story PR", "19 of 43 closed · current"),
              ("todo", "P3 · 0.15.0", "Scale and see: 3 builders, watched live", "0 of 28 closed · not started"),
              ("todo", "P4 · 1.0", "Any repo, graded by you", "no milestone yet · after P2")]
    ph = "".join(f'<div class="panel phase{" cur" if s == "now" else ""}"><div class="mono faint">{a}</div>'
                 f'<div class="pt">{b}</div><div style="margin-top:8px">{chip(s, {"dest": None, "now": "current", "todo": None}[s])}</div>'
                 f'<div class="mono muted" style="margin-top:6px">{c}</div></div>' for s, a, b, c in phases)
    nxt = [("review", "#528 v230 flow docs: merge it, or say OK and the Organizer merges at the bar."),
           ("now", "v200 task 8: the live proof's final scratch-copy PR is gating; then v200's story PR."),
           ("now", "v210 tasks 4 to 7; task 6 carries P2's exit test."),
           ("todo", "#330 retro gate and #333 factory intake: each needs its spec first, so P2's scope grows."),
           ("todo", "#539 one look for specter: its own story after v230 (WIP limit).")]
    nl = "".join(f'<li>{chip(s, {"review": "for you", "now": "in flight", "todo": None}[s])}<span>{e(t)}</span></li>'
                 for s, t in nxt)
    body = f"""
<div class="eb">a sample status report · data frozen at 2026-12-11 10:33 UTC, before 0.14.0 shipped</div>
<h1>Where we are</h1>
<div class="panel goal"><div class="eb">end goal · #343</div><p style="margin:6px 0 0">On any repo with specter installed,
the maintainer picks a card. The factory specs it, builds it task by task into an integration branch, and escalates only
what needs him. He merges one story PR, and the retro turns lessons into kit rules.</p></div>
<div class="phases">{ph}</div>
<section class="panel sec"><div class="bh"><div><h2 style="margin:0">P2 burndown</h2><div class="mono faint">milestone 0.14.0</div></div>
  <div class="nums"><span class="big serif">24</span><span class="muted">open of 43</span><span class="big serif">19</span>
  <span class="muted">closed in the last 48 h</span></div></div>
  {burndown_svg()}
  <div class="legend"><span class="chip"><svg width="28" height="10" aria-hidden="true">{penv("M2,5 H26", "pen")}</svg>open issues</span>
  <span class="chip"><svg width="28" height="10" aria-hidden="true">
  <path d="M2,5H26" stroke="var(--muted)" stroke-width="1.2" stroke-dasharray="6 4"/></svg>scope</span>
  <span class="chip"><svg width="28" height="10" aria-hidden="true">
  <path d="M2,5H26" stroke="var(--faint)" stroke-width="1.6" stroke-dasharray="4 8"/></svg>projection, the path ahead</span>
  {chip("now", "where we stand")}</div>
  <p class="mono faint" style="margin:10px 0 0">The projection assumes no new scope; #330 and #333 are unstarted, so read it as a floor, not a date.</p>
</section>
<section class="sec"><h2>P2 stories, task by task</h2><div class="stories">{cards}</div>
  <div class="legend" style="border:0">{chip("done", "merged")}{chip("now", "in flight")}{chip("review", "needs your merge")}{chip("todo")}</div></section>
<div class="two sec">
  <section class="panel"><h2>Next</h2><ol class="next">{nl}</ol></section>
  <section class="panel waiting"><h2>Waiting on you</h2><p><b>#528</b> v230 flow docs: merge it, or say OK and the
  Organizer merges at the bar. It changes spec-rules §4: a new feature's design.md keeps a decisions block.</p>
  <p class="muted" style="margin:0">Older, still open: cleanupPeriodDays, and Journal Phase 1 (#488).</p></section>
</div>
"""
    rules = ["The data line is drawn with the pen; axes, grid and ticks stay crisp 1 px in <b>line</b>.",
             "The projection is the path ahead: dashed 4 8 in <b>faint</b>, the same dash the board uses.",
             "Gold marks live work only (in-flight tasks, where we stand, the current phase) and <i>Waiting on you</i>; "
             "the glow and ghost belong to the board's one live step, not to a snapshot.",
             "Every series and state is labelled in words on the chart or the legend; nothing relies on colour.",
             "Big numbers in the serif, counts and dates in mono, story names in the hand.",
             "A table view of the data stays one click away (as today); not repeated here."]
    page("status.html", "specter: status report", body, rules,
         "The dataviz-default status page: blue lines on #191919 grey, its own palette, progress bars and "
         "colour-only ✓ ◐ ○ glyphs.", STATUS_CSS)


# ---------------------------------------------------------------------------------------------------------------
# 4. Org chart and 5. GitHub-safe diagram
# ---------------------------------------------------------------------------------------------------------------
def org():
    body = """
<div class="eb">org chart · the kit's own page</div>
<h1>Who reports to whom</h1>
<p class="lead">The shipped page, framed here. Open it on its own: <a href="../../../kit/docs/org-chart.html">kit/docs/org-chart.html</a>.</p>
<iframe class="panel" src="../../../kit/docs/org-chart.html" title="specter factory org chart" loading="lazy"></iframe>
"""
    css = "iframe{width:100%;height:980px;padding:0;margin-top:16px;overflow:hidden}"
    rules = ["Boxes are panels: <b>sky-2</b>, 1 px <b>line</b>, no shadow; only the connectors use the pen.",
             "The legend names each seat <i>filled</i>, <i>partly filled</i> or <i>to fill</i>; each box says what its seat does today.",
             "A seat to fill is dashed, as the to-do ring is: not walked yet. A partly filled seat keeps a solid edge in <b>review</b>.",
             "Box names in the hand (2–4 words); model names, branches and counts in mono.",
             "One gold: the front door (you). Everything else is <b>done</b>, <b>faint</b> or ink."]
    page("org.html", "specter: org chart", body, rules,
         "The coral org chart: diagram-design's default palette (coral, cream, slate), state words <i>live / built / "
         "paper</i> as coloured fills only, a light-only page.", css)


def diagram_svg():
    t = D  # a GitHub-safe SVG cannot follow the page theme: dark set on its own panel
    ladder = [("bad", 180, 300, "Builder", "round 0 · gates red", 20, 15),
              ("bad", 340, 250, "Builder fix", "round 1 · gates red", 20, 15),
              ("bad", 490, 200, "Planner fix", "round 2 · blockers only", 20, 15),
              ("done", 640, 150, "Build manager", "release, Board or you", 20, 15)]
    p = [(s[1], s[2]) for s in ladder]
    busy = p + [(s[1] + 70, s[2] + 20) for s in ladder] + [(790, 110), (850, 116), (800, 310), (870, 316), (500, 350)]
    rng, o = random.Random(3), []
    for _ in range(60):
        x, y, r, op = rng.uniform(24, 936), rng.uniform(96, 372), rng.choice((0.6, 0.8, 1.1)), rng.uniform(.25, .6)
        if all(abs(x - bx) > 80 or abs(y - by) > 28 for bx, by in busy):
            o.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="{t["ink"]}" opacity="{op:.2f}"/>')
    o.append(f'<text x="32" y="48" class="serif ink" font-size="26">When the fix rounds run out</text>'
             f'<text x="32" y="72" class="sans muted" font-size="14">#343 · a red check gets one fix round, a review blocker two; then a '
             f'manager decides; if it reaches you, at most three options</text>')
    for a in range(3):
        o.append(S.pen(S.ink_line(*p[a], *p[a + 1], 700 + a)))
    o.append(S.pen(S.ink_line(640, 150, 776, 113, 711), t["review"]))
    for i, (s, x, y, name, sub, dx, dy) in enumerate(ladder):
        o.append(S.star(s, x, y, 90 + i))
        fill = t["bad"] if s == "bad" else t["ink"]
        o.append(f'<text x="{x + dx}" y="{y + dy}" class="hand" font-size="20" fill="{fill}">{name}</text>'
                 f'<text x="{x + dx}" y="{y + dy + 18}" class="mono muted" font-size="12">{sub}</text>')
    # you: waiting for a human, review ring
    o.append(S.pen(S.ink_ring(790, 110, 13, 5), t["review"]) + f'<circle cx="790" cy="110" r="5" fill="{t["review"]}"/>')
    o.append(f'<text x="812" y="108" class="hand" font-size="20" fill="{t["review"]}">You</text>'
             f'<text x="812" y="126" class="mono muted" font-size="12">pick a, b or c</text>')
    # any green round goes straight to its PR
    o.append(f'<path d="M186,314 C230,378 600,374 774,318" fill="none" stroke="{t["faint"]}" stroke-width="1.8" stroke-dasharray="4 8"/>')
    o.append(S.star("dest", 800, 310, 4))
    o.append(f'<text x="830" y="316" class="hand" font-size="20" fill="{t["ink"]}">PR</text>'
             f'<text x="830" y="334" class="mono muted" font-size="12">a green round</text>')
    # legend strip
    leg = [f'<path d="M24,384 H936" stroke="{t["line"]}" stroke-width="1"/>']
    x = 40
    for lab, mark in (("failed", S.star("bad", 0, 0)), ("done", f'<circle r="5" fill="{t["done"]}"/>'),
                      ("waiting for a human", S.pen(S.ink_ring(0, 0, 7, 2), t["review"])),
                      ("delivered", f'<path d="{S.ink_sparkle(0, 0, 10, 5)}" fill="none" stroke="{t["ink"]}" stroke-width="1.4"/>'),
                      ("path ahead", f'<path d="M-10,0H10" stroke="{t["faint"]}" stroke-width="1.8" stroke-dasharray="4 8"/>')):
        leg.append(f'<g transform="translate({x} 408)">{mark}</g><text x="{x + 18}" y="413" class="sans muted" font-size="13">{lab}</text>')
        x += 18 + 8 * len(lab) + 44
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="440" viewBox="0 0 960 440" role="img" '
           f'aria-labelledby="specter-ladder-title specter-ladder-desc">\n'
           f'<title id="specter-ladder-title">When the fix rounds run out (#343)</title>\n'
           f'<desc id="specter-ladder-desc">A task fails at Gates in round 0 with the Builder, again in the Builder fix '
           f'round 1. Gates still red then halt at the Build manager; the Planner fix round 2 takes review blockers only. The manager '
           f'releases it, calls the Board, or sends it to you with up to three options. Any round whose gates pass goes straight to its pull request.</desc>\n'
           f'<style>\n{S._style()}\n</style>\n'
           f'<rect x="0.5" y="0.5" width="959" height="439" rx="{T["radius"]}" fill="{t["sky"]}" stroke="{t["line"]}"/>\n'
           f'{"".join(o)}\n{"".join(leg)}\n</svg>\n')
    return svg


def diagram():
    svg = diagram_svg()
    (OUT / "diagram.svg").write_text(svg)
    kb = len(svg.encode()) / 1024
    body = f"""
<div class="eb">a diagram that renders on GitHub · stand-alone SVG · 960 viewBox · {kb:.1f} KB</div>
<h1>When the fix rounds run out</h1>
<p class="lead">One file, <a href="diagram.svg">diagram.svg</a>, shown through <span class="mono">&lt;img&gt;</span> as GitHub
does: no script, no link, the font embedded. Below on a white page and on a black one, then at phone width.</p>
<div class="gh"><div class="ghw"><div class="mono">github light</div><img src="diagram.svg" alt="When the fix rounds run out: three
rounds fell at Gates, the Build manager decides, you pick from up to three options; any green round goes to its PR."></div>
<div class="ghb"><div class="mono">github dark</div><img src="diagram.svg" alt="The same diagram on a dark page."></div></div>
<div class="phone"><div class="mono faint">390 px: shown at about 40 %</div><img src="diagram.svg" alt="The same diagram at phone width."></div>
"""
    css = """
.gh{display:grid;gap:16px;margin-top:20px}
.ghw,.ghb{border-radius:var(--radius);padding:20px;border:1px solid var(--line)}
.ghw{background:white;color:black}.ghb{background:black;color:white}
.gh .mono{margin-bottom:10px;opacity:.7}
.gh img{display:block;width:100%;max-width:960px}
.phone{margin-top:16px;width:390px;max-width:100%}.phone img{width:100%;display:block;margin-top:8px}
"""
    rules = ["Stands alone: no script, no link, the hand font embedded through <span class='mono'>font_face()</span>; "
             f"{kb:.0f} KB, under the 60 KB budget.",
             "Its own night-sky panel (sky, 16 px radius, line border), so it reads the same on GitHub light and dark.",
             "<span class='mono'>role=\"img\"</span> with a <i>title</i> and <i>desc</i> whose ids carry the diagram's name.",
             "Text 12 px or more on a 960 viewBox; hand only for the five step names.",
             "Legend strip at the bottom names every mark in words."]
    page("diagram.html", "specter: GitHub-safe diagram", body, rules,
         "A Mermaid block or a diagram drawn for one theme: black text on transparent that vanishes on GitHub dark, "
         "or a PNG with the words baked into pixels.", css)
    return kb


# ---------------------------------------------------------------------------------------------------------------
# 6. Explainer: a card becomes a story PR
# ---------------------------------------------------------------------------------------------------------------
EXPLAINER_CSS = """
.xt{position:relative;display:inline-block}.xt .ul{position:absolute;left:0;bottom:-10px;width:100%;height:14px}
.xgrid{display:grid;grid-template-columns:1.5fr 1fr;gap:28px;margin-top:28px;align-items:start}
.stage{position:sticky;top:16px;padding:16px}
.stage [data-s]{transition:opacity .35s}
.js .stage [data-s]{opacity:.12}
.js .stage [data-s].lit{opacity:1}
.js .stage .stamp:not(.lit),.js .stage .mover:not(.lit){opacity:0}
.note{margin-top:12px;background:var(--sky-3);border-radius:12px;padding:10px 14px;max-width:360px;transform:rotate(-1deg)}
.note .hand{font-size:18px}.note p{margin:2px 0 0;font-size:14px;color:var(--muted)}
.step{min-height:62vh;padding:18px 0 18px 22px;border-left:1px solid var(--line);opacity:.45;transition:opacity .3s}
.step.on,.nojs .step{opacity:1}.step.on{border-left:2px solid var(--pen)}
.step h2{font-size:24px;margin:6px 0 10px}
.step .num{color:var(--faint)}
.cap{font-family:var(--serif);font-size:19px;color:var(--ink)}
.basis{font-size:13px;color:var(--muted)}
.b{font:600 11px var(--mono);text-transform:uppercase;letter-spacing:.08em;border:1px solid var(--line);border-radius:6px;padding:1px 6px;margin-right:6px}
.b.code{color:var(--done)}.b.doc{color:var(--review)}
.step:last-child{min-height:40vh}
@media (max-width:860px){.xgrid{grid-template-columns:1fr}.stage{top:0;z-index:1}.step{min-height:auto}}
"""


def explainer():
    N = {"card": (90, 120), "spec": (230, 120), "t1": (380, 60), "t2": (380, 160), "t3": (380, 260),
         "int": (560, 160), "story": (720, 160), "main": (716, 300)}
    o = [dust(800, 380, 50, 17, list(N.values()), (70, 34))]
    o.append(f'<g data-s="0 1">{walked(N["card"], N["spec"], 1)}</g>')
    for i, k in enumerate(("t1", "t2", "t3")):
        o.append(f'<g data-s="0 3">{walked(N["spec"], N[k], 40 + i)}</g>')
        o.append(f'<g data-s="0 4">{walked(N[k], N["int"], 50 + i)}</g>')
    o.append(f'<g data-s="0 5">{walked(N["int"], N["story"], 3)}</g>')
    o.append(f'<g data-s="4">{fellback("M560,172 C520,230 440,262 392,262", "back to the Builder", 430, 238)}</g>')
    o.append(f'<g data-s="0 5"><rect x="636" y="262" width="160" height="110" rx="14" fill="none" stroke="var(--faint)" '
             f'stroke-dasharray="5 5"/></g>')
    o.append(f'<g data-s="0 5">{ahead((718, 186), (716, 286))}</g>')
    marks = {"card": ("done", "Card", "#331"), "spec": ("done", "Spec PR", "v230 page"),
             "t1": ("done", "Task 1", ""), "t2": ("now", "Task 2", ""), "t3": ("todo", "Task 3", ""),
             "int": ("todo", "Integration", "story/…/integration"), "story": ("dest", "Story PR", ""),
             "main": ("todo", "main", "you merge it")}
    steps_for = {"card": "0 1 2", "spec": "0 1 2 3", "t1": "0 3 4", "t2": "0 3 4", "t3": "0 3 4", "int": "0 4 5",
                 "story": "0 5", "main": "0 5"}
    for k, (s, name, sub) in marks.items():
        x, y = N[k]
        lx, ly, anc = {"t1": (x, y - 26, "middle"), "spec": (x - 4, y + 34, "end"), "int": (x + 12, y + 34, "start"),
                       "story": (x, y - 32, "middle")}.get(k, (x, y + 34, "middle"))
        o.append(f'<g data-s="{steps_for[k]}">{star(s, x, y, 20 + len(k))}'
                 f'{label(lx, ly, name, sub or None, s if s != "dest" else "ink", anc, 19, 13)}</g>')
    o.append('<g data-s="4" class="mover"><circle r="5" fill="var(--now)"><animateMotion dur="2.4s" repeatCount="indefinite" '
             'path="M380,160 Q470,150 560,160"/></circle></g>')
    o.append('<g data-s="5" class="stamp"><g transform="translate(740 96) rotate(-9)"><rect x="-46" y="-16" width="92" height="30" '
             'rx="6" fill="none" stroke="var(--done)" stroke-width="2"/><text y="5" text-anchor="middle" class="mono" '
             'font-size="13" font-weight="700" fill="var(--done)" letter-spacing="2">MERGED</text></g></g>')
    stage = (f'<svg viewBox="0 0 800 380" width="100%" role="img" aria-labelledby="xt xd"><title id="xt">A card becomes a '
             f'story PR</title><desc id="xd">A card becomes a spec PR, the spec splits into tasks, each task PR merges into '
             f'the integration branch, and the factory opens one story PR that you merge to main.</desc>{"".join(o)}</svg>')
    steps = [
        ("The components", "A card on the board. Its spec PR. The tasks. The integration branch. The story PR, and main.",
         "The factory moves the card from left to right.", '<span class="b doc">doc</span> #343, the operating model'),
        ("You pick a card", "You pick a card on the board. The Planner writes its spec and the factory opens a spec PR.",
         "One card, one spec PR.", '<span class="b code">code</span> orchestrator/spec_station.py'),
        ("You review the spec page", "You open the spec page. You pick one option for each open question. You copy one line back.",
         "Look and click, then paste one line.", '<span class="b code">code</span> REQ-V230-07, v230 spec_view.py'),
        ("The factory builds each task", "The Builder writes the code in a box. Your project's own gates run, then the Inspector reviews. "
         "A red check gets the Builder's fix round; a review blocker can also get the Planner's.",
         "One task at a time by default, in a box.", '<span class="b code">code</span> orchestrator/specter_run.py'),
        ("Task PRs merge at the bar", "A green task PR merges into the integration branch. A PR the bar refuses is held for a person.",
         "Green merges. Refused waits.", '<span class="b code">code</span> kit/scripts/merge_bar.py · #368 v200'),
        ("You merge one story PR", "The last task merges. The factory opens the story PR. You read one PR and merge it to main.",
         "You read one PR, not seven.", '<span class="b doc">doc</span> #343 merge authority'),
    ]
    sx = "".join(f'<section class="step" data-step="{i}"><div class="num mono">{i + 1:02d}</div><h2 class="hand">{h}</h2>'
                 f'<p>{t}</p><p class="cap">{c}</p><p class="basis">{b}</p></section>' for i, (h, t, c, b) in enumerate(steps))
    body = f"""
<div class="eb">explainer · journal reel · six steps</div>
<h1 class="xt">A card becomes a story PR <svg class="ul" viewBox="0 0 520 14" aria-hidden="true">{penv(S.ink_line(4, 8, 512, 6, 77), "pen")}</svg></h1>
<p class="lead">Scroll the steps. The stage on the left lights what each step talks about; the rest fades.</p>
<div class="xgrid"><div class="stage panel">{stage}
  <div class="note"><div class="hand">WIP limit</div><p>One story is built at a time. One that waits on you is passed by.</p></div></div>
  <div class="steps">{sx}</div></div>
"""
    js = """<script>
(function(){var d=document.documentElement;d.classList.add('js');var g=[].slice.call(document.querySelectorAll('.stage [data-s]'));
function show(n){g.forEach(function(el){el.classList.toggle('lit',el.getAttribute('data-s').split(' ').indexOf(String(n))>=0)});
document.querySelectorAll('.step').forEach(function(s){s.classList.toggle('on',s.dataset.step==String(n))})}
var o=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting)show(e.target.dataset.step)})},{rootMargin:'-45% 0px -45% 0px'});
document.querySelectorAll('.step').forEach(function(s){o.observe(s)});var q=location.hash.match(/step(\\d)/);show(q?q[1]:0)})();
</script>"""
    rules = ["Every step names one change on the stage and ends with a basis line (<span class='mono'>code</span> or "
             "<span class='mono'>doc</span>) that names its source.",
             "STE text: one topic per sentence, active voice, at most 20 words; the caption in the serif.",
             "Spotlight: what the step talks about stays lit; the rest fades to 12 %. Without JS everything shows.",
             "The sketch-explainer's paper grid, highlighter and coloured stamps become the night sky, a pen underline "
             "and a <b>done</b> stamp: no colour outside the tokens.",
             "The moving dot stops under <span class='mono'>prefers-reduced-motion</span>; the glow stops pulsing."]
    page("explainer.html", "specter: explainer, a card becomes a story PR", body, rules,
         "The sketch-explainer default: cream paper with a grid, a default blue, a yellow highlighter, rough.js boxes: "
         "a second look that shares nothing with the board.", EXPLAINER_CSS, js)


# ---------------------------------------------------------------------------------------------------------------
# 7. PR evidence  and  8. deck slide
# ---------------------------------------------------------------------------------------------------------------
def evidence():
    cap = (DATA / "g1.txt").read_text()
    term = "\n".join(TS.paint(l) for l in cap.rstrip("\n").split("\n"))
    rows = [("Spec decisions", "Q1 to Q3 at the end of a 355-line design.md", "option cards with a pick, a copy line"),
            ("Task order", "after: lines read by hand", "a graph: ready, waiting, merged"),
            ("ADRs", "copied out by hand", "<span class='mono'>spec_view.py --adr</span> prints the stubs")]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    body = f"""
<div class="eb">PR evidence · how the body of a task PR reads</div>
<h1>Evidence a reviewer can check</h1>
<p class="lead">GitHub renders the text and the table; only the pictures carry the specter look. The terminal card is a real
capture of <span class="mono">sh tests/gates.sh --only G1</span> on main, coloured and never changed.</p>
<article class="panel pr">
  <div class="prh"><span class="mono faint">#527 · v230 task 2 → story/visual-spec-review/integration</span></div>
  <p class="one"><b>The spec page now shows each decision as option cards you can pick, and remembers your pick.</b></p>
  <p><b>For you:</b> review a spec by clicking, then paste one line (<span class="mono">v230: Q5=a</span>) into #513.</p>
  <h3>Before → after</h3>
  <table><thead><tr><th></th><th>Before</th><th>After</th></tr></thead><tbody>{tr}</tbody></table>
  <h3>See it in action</h3>
  <div class="term"><div class="bar"><i style="background:var(--bad)"></i><i style="background:var(--now)"></i><i style="background:var(--done)"></i>
  <span class="mono faint">gates · G1</span></div><pre>{term}</pre></div>
  <p class="mono faint" style="margin-top:8px">↑ PNG made with docs/design/terminal_shot.py, transparent corners, 1280 px</p>
  <h3>Not in this PR</h3>
  <ul><li>The task graph (task 3).</li><li><span class="mono">--adr</span> (task 4).</li></ul>
</article>
"""
    css = """
.pr{margin-top:20px;max-width:900px}
.prh{border-bottom:1px solid var(--line);padding-bottom:10px;margin-bottom:14px}
.one{font-size:17px}
.pr h3{margin:20px 0 8px;font-size:16px}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{border:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}
th{background:var(--sky-3);font-weight:600}
.term{background:var(--sky-2);border:1px solid var(--line);border-radius:var(--radius);overflow:hidden;filter:none}
.pr .term{background:var(--sky)}
.term .bar{height:40px;display:flex;align-items:center;gap:8px;border-bottom:1px solid var(--line);padding:0 18px}
.term .bar i{width:12px;height:12px;border-radius:50%;display:block}.term .bar .mono{margin-left:10px}
.term pre{margin:0;padding:14px 22px 18px;font:13px/1.6 var(--mono);color:var(--ink);white-space:pre-wrap;overflow-wrap:anywhere}
.term .done{color:var(--done)}.term .bad{color:var(--bad)}.term .now{color:var(--now)}.term .muted{color:var(--muted)}.term .faint{color:var(--faint)}
.pr ul{margin:0;padding-left:20px}
"""
    rules = ["The PR opens with one line for the reader, then <i>For you</i>, then the before → after table.",
             "Terminal cards are real captures: the <span class='mono'>$ command</span> line, the output, the "
             "<span class='mono'>[exit N]</span> line; text coloured, never edited.",
             "Exit 0 and <i>pass</i> in <b>done</b>, FAIL in <b>bad</b>, advisories left ink: nothing is gold unless it needs you.",
             "Every picture has alt text and the claim it proves written next to it.",
             "<i>Not in this PR</i> closes the body, so the reviewer knows what not to look for."]
    page("evidence.html", "specter: PR evidence", body, rules,
         "A raw log pasted in a code block with no command and no exit code, or a screenshot of the IDE terminal "
         "in its own theme.", css)


def slide():
    pts = [("done", 120, 470, "Card", "#331"), ("done", 330, 420, "Spec PR", "v230 page"),
           ("now", 560, 460, "Tasks", "task 4 of 7"), ("todo", 790, 410, "Integration", "at the bar"),
           ("dest", 1040, 440, "Story PR", "you merge it")]
    p = [(s[1], s[2]) for s in pts]
    o = [dust(1280, 720, 90, 31, p + [(s[1], s[2] + 50) for s in pts] + [(400, 250), (300, 180)], (120, 60))]
    o += [walked(p[0], p[1], 1), walked(p[1], p[2], 2), ahead((580, 456), (780, 412)), ahead((800, 412), (1016, 438))]
    for i, (s, x, y, n, sub) in enumerate(pts):
        o.append(star(s, x, y, 40 + i))
        o.append(label(x + (40 if s == "now" else 0), y + (6 if s == "now" else 52), n, sub, s if s != "dest" else "ink",
                       "start" if s == "now" else "middle", 24))
    svg = "".join(o)
    body = f"""
<div class="eb">one deck slide · 1280 × 720 · sample data from 2026-12-11</div>
<div class="slide" role="img" aria-label="Slide: A card becomes a story PR. Card and spec PR done, tasks in progress, the
integration branch and the story PR ahead.">
  <svg viewBox="0 0 1280 720" width="100%">{svg}
  <text x="96" y="120" class="mono" font-size="16" letter-spacing="3" fill="var(--faint)">SPECTER · P2 · DECEMBER 2026</text>
  <text x="96" y="200" class="serif" font-size="64" fill="var(--ink)">A card becomes a story PR</text>
  <text x="96" y="252" font-size="24" fill="var(--muted)">You pick and you merge. The factory does the five steps between.</text>
  <path d="M96,640 H1184" stroke="var(--line)"/>
  <text x="96" y="672" class="mono" font-size="15" fill="var(--faint)">#343 · milestone 0.14.0 · 19 of 43 closed</text>
  <text x="1184" y="672" text-anchor="end" class="mono" font-size="15" fill="var(--faint)">7 / 12</text></svg>
</div>
"""
    css = """
.slide{margin-top:16px;aspect-ratio:16/9;background:var(--sky-2);border:1px solid var(--line);border-radius:var(--radius);overflow:hidden}
.slide svg{display:block}
"""
    rules = ["One idea per slide: a serif title of at most eight words and one sans line under it.",
             "The picture is the slide: a constellation, not a bullet list.",
             "One gold: the step the story is on now, with its ghost.",
             "Eyebrow and footer in mono, <b>faint</b>; slide number bottom right.",
             "Light and dark both work: the same SVG follows the theme toggle."]
    page("slide.html", "specter: deck slide", body, rules,
         "Today's deck: the right serif on a flat navy panel, no stars, no pen; or a default Slidev bullet slide.", css)


# ---------------------------------------------------------------------------------------------------------------
# index
# ---------------------------------------------------------------------------------------------------------------
SURFACES = [("board", "Control room", "One run's page as of v390: the floor, the trace with its playhead, Up next on the rail, "
             "Waiting on you. Since v470 the board opens on the stories, in this same look."),
            ("spec", "Spec page", "What v230's spec_view.py renders: picture, option cards, task graph, requirements."),
            ("status", "Status report", "Burndown drawn with the pen, story cards as star rows, the next list. Sample, 2026-12-11."),
            ("org", "Org chart", "The org chart, framed with its rules."),
            ("diagram", "GitHub-safe diagram", "Stand-alone SVG on a 960 viewBox: when the fix rounds run out."),
            ("explainer", "Explainer reel", "Six steps: a card becomes a story PR, stage and spotlight."),
            ("evidence", "PR evidence", "A PR body: one line, before → after, a real terminal card."),
            ("slide", "Deck slide", "One 16:9 slide: a title and a constellation. Sample, 2026-12-11.")]


def _lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def aa_misses(t):
    """Text inks under WCAG AA (4.5:1) on the surfaces and fills they are set on."""
    pairs = [(i, s_) for i in ("ink", "muted", "faint", "done", "review", "now", "bad") for s_ in ("sky", "sky-2", "sky-3")]
    pairs += [(i, f"fill-{f}") for f in ("done", "now", "review", "bad") for i in ("ink", "muted", f)]
    pairs += [("sky", "now")]  # the primary button's label
    return [f"{a}/{b} {contrast(t[a], t[b]):.2f}" for a, b in pairs if contrast(t[a], t[b]) < 4.5]


def _swatches():
    keys = ("sky", "sky-2", "sky-3", "line", "ink", "muted", "faint", "dim", "pen", "done", "review", "now", "bad", "ghost",
            "fill-done", "fill-now", "fill-review", "fill-bad", "fill-neutral")
    return '<div class="sws">' + "".join(
        f'<div class="sw"><span class="dot" style="background:var(--{k})"></span><span class="mono">{k}</span>'
        f'<span class="mono faint">{D[k]} · {T["light"][k]}</span></div>' for k in keys) + "</div>"


def _states():
    """The seven star states: the full star for the five drawn ones, the legend mark enlarged for the other two."""
    big = ("done", "bad", "now", "todo", "dest")
    cells = ""
    for k, note in (("done", "step ok · merged"), ("bad", "gates red · escalated"), ("now", "live step · glow"),
                    ("todo", "dashed ring"), ("dest", "PR pushed"), ("review", "review ring"), ("stopped", "ring + slash")):
        mark = star(k, 0, 4, 3).split("<g transform")[0] if k in big else f'<g transform="scale(1.5)">{S.glyph(k, 0, 3)}</g>'
        cells += (f'<div class="stt"><svg width="64" height="64" viewBox="-32 -32 64 64" aria-hidden="true">{mark}</svg>'
                  f'<div class="hand sw1">{S.STATES[k][1]}</div><div class="mono faint">{note}</div></div>')
    return cells


def _aa_rows():
    return "".join(f'<tr><td class="mono">{mode}</td><td class="mono">{"pass" if not (m := aa_misses(T[mode])) else ", ".join(m)}</td></tr>'
                   for mode in ("light", "dark"))


def index():
    grid = "".join(f'<a class="tile panel" href="{n}.html"><div class="tt">{t}</div><div class="td">{d}</div></a>'
                   for n, t, d in SURFACES)
    sw, states, aa = _swatches(), _states(), _aa_rows()
INDEX_CSS = """
.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-top:24px}
.tile{display:block;text-decoration:none;padding:16px;transition:border-color .2s}
.tile:hover{border-color:var(--faint)}
.tt{font:600 15px var(--sans)}.td{font-size:13px;color:var(--muted);margin-top:4px}
.sys{margin-top:40px}
.sysg{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.sysg>*{min-width:0}
.span2{grid-column:span 2}
.sws{display:grid;grid-template-columns:1fr 1fr;gap:6px 16px}
.sw{display:grid;grid-template-columns:22px 96px 1fr;align-items:center;gap:8px}
.dot{width:18px;height:18px;border-radius:6px;border:1px solid var(--line)}
.ty{display:flex;flex-direction:column;padding:6px 0;border-top:1px solid var(--line)}
.ty:first-of-type{border-top:0}
.states{display:grid;grid-template-columns:repeat(7,1fr);gap:8px;text-align:center}
.states svg{overflow:visible}.sw1{font-size:17px;line-height:1.2}
.dd{width:100%;border-collapse:collapse;font-size:14px}
.dd th,.dd td{text-align:left;padding:7px 10px;border-top:1px solid var(--line)}
.dd:not(.aa) td:first-child{color:var(--done)}.dd:not(.aa) td:last-child{color:var(--bad)}
@media (max-width:1000px){.tiles{grid-template-columns:1fr 1fr}.states{grid-template-columns:repeat(4,1fr)}}
@media (max-width:600px){.tiles,.sysg{grid-template-columns:1fr}.span2{grid-column:auto}.sws{grid-template-columns:1fr}.states{grid-template-columns:1fr 1fr}}
"""


def _system(sw, states, aa):
    pen_demo = (f'<svg viewBox="0 0 520 24" width="100%" aria-hidden="true">{penv(S.ink_line(10, 12, 510, 10, 12), "pen")}</svg>'
                '<div class="mono faint">pen: 2 px at 0.75, then 1 px offset at 0.35, seeded wobble</div>'
                '<div style="border-top:1px solid var(--line);margin-top:14px"></div>'
                '<div class="mono faint" style="margin-top:6px">crisp: 1 px line, for borders and rules</div>')
    return f"""<section class="sys"><h2>The system in one page</h2>
<div class="sysg">
  <div class="panel"><h3>Palette <span class="mono faint">dark · light</span></h3>{sw}</div>
  <div class="panel"><h3>Type</h3>
    <div class="ty"><span class="serif" style="font-size:32px">Where we are</span><span class="mono faint">display · serif · titles, big numbers</span></div>
    <div class="ty"><span class="hand" style="font-size:22px">Review, round 1</span><span class="mono faint">hand · names of 2–4 words</span></div>
    <div class="ty"><span style="font-size:15px">The factory specs it and builds it task by task.</span>
      <span class="mono faint">body · system sans</span></div>
    <div class="ty"><span class="mono">REQ-V230-07 · 6m 38s · $0.91</span><span class="mono faint">mono · ids, durations, costs</span></div>
    <h3 style="margin-top:16px">Pen</h3>{pen_demo}</div>
  <div class="panel span2"><h3>Seven states, one vocabulary</h3><div class="states">{states}</div></div>
  <div class="panel span2"><h3>Contrast check</h3><p class="muted" style="font-size:14px">WCAG AA lists any text ink under 4.5:1 on
  sky, sky-2, sky-3 or its fill, computed here from the tokens. <span class="mono">pass</span> means none.</p>
  <table class="dd aa"><tr><th>mode</th><th>AA misses</th></tr>{aa}</table></div>
  <div class="panel span2"><h3>Do and don't</h3><table class="dd">
    <tr><th>Do</th><th>Don't</th></tr>
    <tr><td>Take every colour from the tokens, through <span class="mono">css()</span></td><td>Hard-code a hex that is not a token</td></tr>
    <tr><td>Use <b>now</b> on one or two things per view</td><td>Paint every important thing gold</td></tr>
    <tr><td>Write state as a star plus a word</td><td>Use colour alone</td></tr>
    <tr><td>Hand labels: a name or two to four words</td><td>Paragraphs, ids or numbers in the hand font</td></tr>
    <tr><td>Embed the font with <span class="mono">font_face()</span></td><td>Link Google Fonts or any CDN</td></tr>
    <tr><td>Pen for drawn lines; borders crisp 1 px</td><td>Wobble text or panel borders; drop shadows</td></tr>
  </table></div>
</div></section>"""


def index():
    grid = "".join(f'<a class="tile panel" href="{n}.html"><div class="tt">{t}</div><div class="td">{d}</div></a>'
                   for n, t, d in SURFACES)
    body = f"""
<div class="eb">specter style gallery · what good looks like</div>
<h1>One look for everything specter draws</h1>
<p class="lead">Paper by day, a warm night by dark, with hand-inked stars. Eight surfaces built only from the kit's
<span class="mono">tokens.json</span> and <span class="mono">specter_style.py</span>, each with the rules it proves.
Open one, toggle the theme, check the list.</p>
<div class="tiles">{grid}</div>
{_system(_swatches(), _states(), _aa_rows())}
"""
    page("index.html", "specter style gallery", body, css=INDEX_CSS, home=False)


def build(out):
    """Write the nine pages and diagram.svg into `out`; return the file names."""
    global OUT
    OUT = out
    board(); spec(); status(); org(); diagram(); explainer(); evidence(); slide(); index()
    return sorted(p.name for p in out.iterdir() if p.suffix in (".html", ".svg"))


def check():
    """Exit 1 when a committed file differs from what build() writes."""
    here = OUT
    with tempfile.TemporaryDirectory() as tmp:
        names = build(Path(tmp))
        stale = [n for n in names if not (here / n).exists() or (here / n).read_bytes() != (Path(tmp) / n).read_bytes()]
    for n in stale:
        print(f"FAIL gallery/{n} differs: python3 docs/design/gallery/build.py")
    print(f"gallery: {len(names) - len(stale)} of {len(names)} files current")
    return 1 if stale else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        sys.exit(check())
    print(f"wrote {len(build(OUT))} files to docs/design/gallery")
