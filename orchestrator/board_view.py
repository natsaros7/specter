"""Factory board HTML, after the GitHub Actions run page: a run list on the left, the selected run's graph of steps, and a
side panel with one step's details. board_model's dicts in, one self-contained page out. Every journal, report and gate
value is untrusted: it reaches the page only through esc(), links only as http(s), and a CSP allows no script but ours."""
import base64
import hashlib
import json
import re
import time
from html import escape

import board_queue
from board_model import gate_id

AGENT = {"planner": "Architect", "generator": "Builder", "reviewer": "Inspector", None: "Foreman"}
STATUS = {"running": ("live", "Running"), "PR pushed": ("ok", "PR pushed"), "escalated": ("bad", "Escalated"),
          "stopped": ("bad", "Stopped"), "stale": ("skip", "Stale"), "unreadable": ("skip", "Unreadable")}
OUTCOME = {"ok": "Succeeded", "bad": "Failed", "live": "Running", "todo": "Not reached"}
COL = {"preflight": 0, "passlist": 0, "build": 1, "fix": 1, "verify": 2, "gates": 3, "review": 4}  # PR or escalation: next free
ROUNDED = ("build", "verify", "gates", "review")  # short names that carry " r1" in a fix round
NODE_W, NODE_H, GAP_X, GAP_Y = 132, 52, 20, 40  # the CSS grid in .graph uses the same gaps
MAX_RUNS = 50  # shortcut: older runs are left off the page to keep each render fast, upgrade to paging if they are needed
RAW_LINE = 2000  # a raw journal line is cut here: the journal file holds the rest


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


def money(c):
    return "" if c is None else f"${c:.2f}"


def clock(t, fmt="%H:%M"):
    return time.strftime(fmt, time.localtime(t)) if t is not None else ""


def dom_id(*parts):
    return re.sub(r"[^A-Za-z0-9_-]", "_", "-".join(map(str, parts)))


def icon(state):
    return f'<svg class="ic {state}" aria-hidden="true"><use href="#i-{state}"/></svg>'


def short_name(s):
    return s["label"] + (f' r{s["round"]}' if s["round"] and s["kind"] in ROUNDED else "")


def step_title(s):
    rnd = "" if s["round"] is None else " · round 0" if s["round"] == 0 else f' · fix round {s["round"]}'
    return s["label"] + rnd


# --- one step: its graph node, and the details the side panel shows ------------------------------------------------------

def raw_line(e):
    try:
        line = json.dumps(e, ensure_ascii=False)
    except (TypeError, ValueError, RecursionError):
        line = repr(e)[:RAW_LINE]
    return line if len(line) <= RAW_LINE else line[:RAW_LINE] + " …"


def step_panel(s, models):
    """The panel body: who ran the step, its cost and outcome, then gates, files and the raw journal lines."""
    role = s["role"]
    props = [("Agent", f'{AGENT.get(role, role)} ({role or "orchestrator"})'),
             ("Model", models.get(role, "unknown") if role else "script"), ("Duration", dur(s["seconds"])),
             ("Tokens", f'{s["tokens"]:,}' if s["tokens"] else ""), ("Cost", money(s["cost"]))]
    rows = "".join(f"<div><dt>{k}</dt><dd>{esc(v)}</dd></div>" for k, v in props if v)
    rows += f'<div><dt>Outcome</dt><dd class="out {s["state"]}">{esc(s["note"] or OUTCOME[s["state"]])}</dd></div>'
    h = [f'<dl class="props">{rows}</dl>']
    if s["gates"]:
        h.append('<h4>Gates</h4><ul class="gates">' + "".join(
            f'<li><span class="chip {st}" title="{esc(n)}">{esc(gate_id(n))}</span><span>{esc(n[len(gate_id(n)):].strip())}</span></li>'
            for n, st in s["gates"]) + "</ul>")
    elif s["kind"] == "gates" and s["events"]:
        h.append(f'<h4>Gates</h4><p class="muted">No gate rows in the output; exit code {esc(s["rc"])}.</p>')
    if s["paths"]:
        h.append('<h4>Files</h4><ul class="files">' + "".join(f"<li><code>{esc(p)}</code></li>" for p in s["paths"]) + "</ul>")
    if s["events"]:
        h.append('<h4>Journal</h4><pre class="raw">' + "\n".join(esc(raw_line(e)) for e in s["events"]) + "</pre>")
    return f'<div class="pc">{"".join(h)}</div>'


def node(s, ref, row, col):
    live = ' aria-current="step"' if s["state"] == "live" else ""
    attrs = f'class="node {s["state"]}" data-kind="{esc(s["kind"])}"{live} style="grid-area:{row + 1}/{col + 1}"'
    body = f'{icon(s["state"])}<span class="nm">{esc(short_name(s))}</span><span class="du">{esc(dur(s["seconds"]))}</span>'
    return f'<a {attrs} href="#{ref}">{body}</a>' if ref else f"<div {attrs}>{body}</div>"


# --- the graph: one row per round, and a curved connector from a red Gates (or a blocking Review) into the next round ----

def layout(steps):
    """[(step index, row, col)]: rows are rounds, columns are stages; a PR or escalation takes the next free column."""
    out, row, rnd, col = [], 0, 0, -1
    for i, s in enumerate(steps):
        if isinstance(s["round"], int) and s["round"] > rnd:
            row, rnd, col = row + 1, s["round"], -1
        col = max(COL.get(s["kind"], 0), col + 1)
        out.append((i, row, col))
    return out


def connectors(steps, placed):
    x = lambda c: c * (NODE_W + GAP_X)
    y = lambda r: r * (NODE_H + GAP_Y)
    h = []
    for (i, ra, ca), (j, rb, cb) in zip(placed, placed[1:]):
        dim = " todo" if steps[j]["state"] == "todo" else ""
        if ra == rb:
            h.append(f'<path class="edge{dim}" d="M{x(ca) + NODE_W} {y(ra) + NODE_H // 2}H{x(cb)}"/>')
            continue
        a, b = steps[i], steps[j]
        x1, y1, x2, y2 = x(ca) + NODE_W // 2, y(ra) + NODE_H, x(cb) + NODE_W // 2, y(rb)
        tag = esc(f'{a["kind"]} r{a["round"] or 0} to {b["kind"]} r{b["round"] or 0}')
        h.append(f'<path class="loop" data-loop="{tag}" d="M{x1} {y1}C{x1} {y2} {x2} {y1} {x2} {y2 - 2}" marker-end="url(#arrow)"/>')
    return h


def graph(r, refs):
    steps = r["steps"]
    if not steps:
        return '<p class="muted pad">No steps yet.</p>'
    placed = layout(steps)
    cols, rows = max(c for _, _, c in placed) + 1, placed[-1][1] + 1
    w, h = cols * NODE_W + (cols - 1) * GAP_X, rows * NODE_H + (rows - 1) * GAP_Y
    svg = (f'<svg class="wires" width="{w}" height="{h}" viewBox="0 0 {w} {h}" aria-hidden="true">'
           '<defs><marker id="arrow" viewBox="0 0 8 8" refX="5" refY="4" markerWidth="8" markerHeight="8" orient="auto">'
           f'<path d="M1 1L5 4L1 7"/></marker></defs>{"".join(connectors(steps, placed))}</svg>')
    items, seen = [], 0
    for i, row, col in placed:
        if row > seen:
            seen = row
            items.append(f'<span class="rowlabel" style="grid-area:{row + 1}/1">{icon("loop")}Fix round {esc(steps[i]["round"])}</span>')
        items.append(node(steps[i], refs.get(i), row, col))
    style = f"grid-template-columns:repeat({cols},{NODE_W}px);grid-template-rows:repeat({rows},{NODE_H}px);width:{w}px"
    return f'<div class="graph-scroll"><div class="graph" style="{style}">{svg}{"".join(items)}</div></div>'


# --- one run: header, graph, and the step details (the panel's source, and the no-script fallback) -----------------------

def run_cost(r):
    return money(r["cost"]) if r["costs"] else "not reported"


def run_section(r, models, default):
    state, word = STATUS.get(r["outcome"], ("bad", r["outcome"]))
    refs = {i: dom_id("d", r["id"], i) for i, s in enumerate(r["steps"]) if s["events"] or s["paths"]}
    details = "".join(
        f'<details class="sd" id="{refs[i]}" data-title="{esc(step_title(s))}"><summary>{icon(s["state"])}'
        f'{esc(step_title(s))}<span class="du">{esc(dur(s["seconds"]))}</span></summary>{step_panel(s, models)}</details>'
        for i, s in enumerate(r["steps"]) if i in refs)
    note = (f'<div class="annotation">{icon(state)}<div><b>{esc(word)}</b><p>{esc(r["reason"])}</p></div></div>'
            if r["reason"] else "")
    return (f'<section class="run{" default" if default else ""}" id="{dom_id("run", r["id"])}" data-outcome="{esc(r["outcome"])}" '
            f'data-rounds="{esc(r["rounds"])}" data-cost="{r["cost"]:.2f}">'
            f'<header class="run-head"><div class="rh-title">{icon(state)}<h2>{esc(r["feature"])}</h2>'
            f'<span class="pill {state}">{esc(word)}</span></div>'
            f'<p class="rh-sub">Task {esc(r["n"])} · <code>{esc(r["id"])}</code></p>'
            f'<dl class="rh-stats"><div><dt>{"Elapsed" if r["live"] else "Duration"}</dt><dd>{esc(dur(r["wall"]))}</dd></div>'
            f'<div><dt>Total cost</dt><dd{"" if r["costs"] else ' class="none"'}>{esc(run_cost(r))}</dd></div></dl></header>'
            '<div class="box"><div class="box-head"><h3>Pipeline</h3><span class="muted">Select a step for its agent, cost and journal</span></div>'
            f'{graph(r, refs)}</div>{note}<div class="steps-nojs"><h3>Steps</h3>{details}</div></section>')


def rail_item(r, selected):
    state = STATUS.get(r["outcome"], ("bad", ""))[0]
    cur = ' aria-current="page"' if selected else ""
    return (f'<li><a href="#{dom_id("run", r["id"])}"{cur} class="ri">{icon(state)}<span class="ri-t"><b>{esc(r["feature"])}</b>'
            f'<small>Task {esc(r["n"])} · {esc(clock(r["start"], "%d %b %H:%M"))}</small></span>'
            f'<span class="du">{esc(dur(r["wall"]))}</span></a></li>')


# --- page chrome ----------------------------------------------------------------------------------------------------------

def topbar(b):
    live, waits = bool(b["live"]), len(b["escalations"]) + len(b["prs"])
    demo = '<span class="pill skip">demo data</span>' if b.get("demo") else ""
    return (f'<header class="top"><h1>Factory board</h1>{demo}<div class="top-r">'
            f'<span class="status">{icon("live" if live else "skip")}{"Live" if live else "Idle"} · as of {clock(b["now"], "%H:%M:%S")}</span>'
            f'<a class="wait-btn" href="#waiting">Waiting on you <span class="count{" bad" if b["escalations"] else ""}">{waits}</span></a>'
            "</div></header>")


def pr_item(p):
    title = f'#{esc(p["number"])} {esc(p["title"])}'
    url = p["url"]
    link = f'<a href="{esc(url)}" rel="noopener noreferrer">{title}</a>' if url.startswith(("https://", "http://")) else title
    return f'<li>{link} <span class="muted">{esc(p["author"])}</span></li>'


def waiting(b):
    h = []
    if b["escalations"]:
        h.append('<h4>Escalations</h4><ul class="escalations">' + "".join(
            f'<li>{icon("bad")}<div><b>{esc(r["feature"])}</b> <span class="muted">task {esc(r["n"])}</span>'
            f'<p>{esc(r["reason"])}</p><code>{esc(r["work"])}/escalation.md</code></div></li>' for r in b["escalations"]) + "</ul>")
    if b["prs"]:
        h.append('<h4>Open pull requests</h4><ul class="prs">' + "".join(pr_item(p) for p in b["prs"]) + "</ul>")
    body = "".join(h) or '<p class="muted">Nothing is waiting on you.</p>'
    return f'<section id="waiting" class="waiting" data-title="Waiting on you"><h2>Waiting on you</h2><div class="pc">{body}</div></section>'


ICONS = """<svg width="0" height="0" style="position:absolute" aria-hidden="true">
<symbol id="i-ok" viewBox="0 0 16 16"><circle cx="8" cy="8" r="7.5" fill="currentColor"/><path d="M4.9 8.3l2.1 2.1 4.1-4.4" fill="none" style="stroke:var(--knock)" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></symbol>
<symbol id="i-bad" viewBox="0 0 16 16"><circle cx="8" cy="8" r="7.5" fill="currentColor"/><path d="M5.6 5.6l4.8 4.8m0-4.8l-4.8 4.8" fill="none" style="stroke:var(--knock)" stroke-width="1.6" stroke-linecap="round"/></symbol>
<symbol id="i-live" viewBox="0 0 16 16"><circle cx="8" cy="8" r="6.5" fill="none" stroke="currentColor" stroke-opacity=".28" stroke-width="2"/><path d="M8 1.5a6.5 6.5 0 0 1 6.5 6.5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></symbol>
<symbol id="i-todo" viewBox="0 0 16 16"><circle cx="8" cy="8" r="6.5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-dasharray="2.6 2.5"/></symbol>
<symbol id="i-skip" viewBox="0 0 16 16"><circle cx="8" cy="8" r="6.5" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M4 12L12 4" stroke="currentColor" stroke-width="1.5"/></symbol>
<symbol id="i-loop" viewBox="0 0 16 16"><path d="M13 4.5H6.2a3.5 3.5 0 0 0 0 7H12m-2.5-2.5L12 11.5 9.5 14" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></symbol>
<symbol id="i-review" viewBox="0 0 16 16"><circle cx="8" cy="8" r="6.5" fill="none" stroke="currentColor" stroke-width="1.5"/><circle cx="8" cy="8" r="2.5" fill="currentColor"/></symbol>
<symbol id="i-wait" viewBox="0 0 16 16"><circle cx="8" cy="8" r="6.5" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M8 4.5V8l2.3 1.6" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></symbol>
<symbol id="i-pr" viewBox="0 0 16 16"><g fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"><circle cx="4" cy="3.5" r="1.6"/><circle cx="4" cy="12.5" r="1.6"/><circle cx="12" cy="12.5" r="1.6"/><path d="M4 5.1v5.8M12 10.9V6.5a2 2 0 0 0-2-2H7.6M9.2 2.9 7.6 4.5l1.6 1.6"/></g></symbol>
<symbol id="i-list" viewBox="0 0 16 16"><path d="M6 4h7.5M6 8h7.5M6 12h7.5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/><circle cx="3" cy="4" r="1" fill="currentColor"/><circle cx="3" cy="8" r="1" fill="currentColor"/><circle cx="3" cy="12" r="1" fill="currentColor"/></symbol>
<symbol id="i-x" viewBox="0 0 16 16"><path d="M4 4l8 8m0-8l-8 8" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></symbol>
</svg>"""

HEAD_JS = "document.documentElement.className='js';"
SCRIPT = """(function(){var d=document,K='board:'+location.pathname,st={};
try{st=JSON.parse(sessionStorage.getItem(K)||'{}')||{};}catch(e){}
function save(){try{st.y=scrollY;sessionStorage.setItem(K,JSON.stringify(st));}catch(e){}}
var P=d.getElementById('panel'),B=P.querySelector('.panel-body'),T=d.getElementById('panel-title');
function mark(id){d.querySelectorAll('a.node').forEach(function(a){a.classList.toggle('on',a.getAttribute('href')==='#'+id);});}
function show(id,focus){var src=id&&d.getElementById(id),pc=src&&src.querySelector('.pc');if(!pc)return;
T.textContent=src.getAttribute('data-title')||'';B.replaceChildren(pc.cloneNode(true));B.scrollTop=0;
P.classList.add('open');P.setAttribute('aria-hidden','false');st.panel=id;mark(id);save();if(focus)P.querySelector('.close').focus();}
function hide(){P.classList.remove('open');P.setAttribute('aria-hidden','true');st.panel=null;mark(null);save();}
function select(){var h=location.hash.slice(1),r=h&&d.getElementById(h);
if(!r||!r.classList.contains('run'))r=d.querySelector('.run.default');
d.querySelectorAll('.run').forEach(function(x){x.classList.toggle('sel',x===r);});
d.querySelectorAll('.rail a').forEach(function(a){if(r&&a.getAttribute('href')==='#'+r.id)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});}
if(!location.hash&&st.sel&&d.getElementById(st.sel))history.replaceState(null,'','#'+st.sel);
select();if(st.panel)show(st.panel,false);if(st.y)scrollTo(0,st.y);
addEventListener('hashchange',function(){st.sel=location.hash.slice(1);hide();select();});
d.addEventListener('click',function(e){var a=e.target.closest('a.node,a.wait-btn');
if(a){e.preventDefault();show(a.getAttribute('href').slice(1),true);}else if(e.target.closest('.close'))hide();});
d.addEventListener('keydown',function(e){if(e.key==='Escape')hide();});
addEventListener('pagehide',save);})();"""
CSP_HASHES = " ".join(f"'sha256-{base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()}'" for s in (HEAD_JS, SCRIPT))

CSS = """
:root{color-scheme:light dark;
  --canvas:#fff;--subtle:#f6f8fa;--inset:#eff2f5;--line:#d1d9e0;--line-muted:#d8dee4;--fg:#1f2328;--muted:#59636e;
  --ok:#1a7f37;--bad:#d1242f;--live:#bf8700;--live-text:#9a6700;--skip:#818b98;--sel:#818b9826;--focus:#0969da;--knock:#fff;
  --shadow:0 1px 0 #1f23280a;--overlay:0 8px 24px #424a5333;
  --sans:-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;
  --mono:ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,monospace}
@media (prefers-color-scheme:dark){:root{
  --canvas:#0d1117;--subtle:#151b23;--inset:#010409;--line:#3d444d;--line-muted:#2f353d;--fg:#f0f6fc;--muted:#9198a1;
  --ok:#3fb950;--bad:#f85149;--live:#d29922;--live-text:#d29922;--skip:#9198a1;--sel:#656c7633;--focus:#4493f8;--knock:#0d1117;
  --shadow:0 0 transparent;--overlay:0 8px 24px #010409cc}}
*{box-sizing:border-box}
body{margin:0;background:var(--canvas);color:var(--fg);font:14px/1.5 var(--sans);font-variant-numeric:tabular-nums}
::selection{background:#0969da33}
h1,h2,h3,h4,p{margin:0}
code{font:12px var(--mono)}
a{color:inherit;text-decoration:none}
:focus-visible{outline:2px solid var(--focus);outline-offset:-2px;border-radius:6px}
.muted{color:var(--muted)}.pad{padding:16px}
.ic{width:16px;height:16px;flex:none}
.ic.ok{color:var(--ok)}.ic.bad{color:var(--bad)}.ic.live,.ic.wait{color:var(--live)}.ic.review{color:var(--ok)}
.ic.todo,.ic.skip,.ic.loop,.ic.list,.ic.pr{color:var(--skip)}
.ic.live{animation:spin 1s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes ring{0%{box-shadow:0 0 0 0 color-mix(in srgb,var(--live) 45%,transparent)}70%,100%{box-shadow:0 0 0 6px transparent}}
/* top bar */
.top{display:flex;align-items:center;gap:12px;padding:12px 24px;background:var(--subtle);border-bottom:1px solid var(--line)}
.top h1{font-size:16px;font-weight:600}
.top-r{margin-left:auto;display:flex;align-items:center;gap:16px}
.status{display:flex;align-items:center;gap:6px;color:var(--muted);font-size:12px}
.wait-btn{display:flex;align-items:center;gap:6px;font-size:12px;font-weight:500;padding:3px 4px 3px 10px;border:1px solid var(--line);
  border-radius:6px;background:var(--canvas);box-shadow:var(--shadow)}
.wait-btn:hover{background:var(--subtle)}
.count{min-width:20px;padding:0 6px;border-radius:2em;background:var(--sel);text-align:center;font-weight:600}
.count.bad{background:var(--bad);color:var(--knock)}
.pill{display:inline-block;padding:0 7px;border:1px solid currentColor;border-radius:2em;font-size:12px;font-weight:500;line-height:20px}
.pill.ok{color:var(--ok)}.pill.bad{color:var(--bad)}.pill.live{color:var(--live-text)}.pill.skip{color:var(--muted)}
/* layout: run list and canvas */
.layout{display:grid;grid-template-columns:264px minmax(0,1fr);min-height:calc(100vh - 49px)}
.rail{border-right:1px solid var(--line);padding:16px 8px}
.rail-head{display:flex;justify-content:space-between;align-items:baseline;padding:0 8px 8px}
.rail-head h2{font-size:14px;font-weight:600}.rail-head span{font-size:12px;color:var(--muted)}
.rail ul{list-style:none;margin:0;padding:0}
.ri{position:relative;display:flex;align-items:center;gap:8px;padding:6px 8px;border-radius:6px}
.ri:hover,.ri[aria-current]{background:var(--sel)}
.ri[aria-current]::after{content:"";position:absolute;left:-8px;top:6px;bottom:6px;width:4px;border-radius:6px;background:var(--fg)}
.ri-t{display:flex;flex-direction:column;min-width:0;flex:1}
.ri-t b{font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ri-t small{font-size:12px;color:var(--muted)}
.du{margin-left:auto;font-size:12px;color:var(--muted);white-space:nowrap}
.more{font-size:12px;color:var(--muted);padding:8px}
main{padding:24px;min-width:0}
/* the selected run */
.run-head{margin-bottom:16px}
.rh-title{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.rh-title h2{font-size:20px;font-weight:600;overflow-wrap:anywhere}
.rh-title .ic{width:20px;height:20px}
.rh-sub{color:var(--muted);margin-top:2px}.rh-sub code{color:var(--muted)}
.rh-stats{display:flex;gap:32px;margin:12px 0 0}
.rh-stats dt{font-size:12px;color:var(--muted)}.rh-stats dd{margin:0;font-size:16px;font-weight:600}
.rh-stats dd.none{font-size:14px;font-weight:400;color:var(--muted);line-height:24px}
.box{border:1px solid var(--line);border-radius:6px;background:var(--subtle)}
.box-head{display:flex;flex-wrap:wrap;gap:4px 12px;align-items:baseline;padding:12px 16px;border-bottom:1px solid var(--line)}
.box-head h3{font-size:14px;font-weight:600}.box-head span{font-size:12px}
.graph-scroll{overflow-x:auto;padding:28px 24px}
.graph{position:relative;display:grid;column-gap:20px;row-gap:40px}
.wires{position:absolute;inset:0;overflow:visible}
.wires path{fill:none;stroke:var(--line);stroke-width:1.5}
.wires .todo{stroke-dasharray:4 4}
.wires .loop,.wires marker path{stroke:var(--skip)}
.wires marker path{stroke-linecap:round;stroke-linejoin:round}
.node{position:relative;z-index:1;display:grid;grid-template-columns:16px minmax(0,1fr);column-gap:8px;align-content:center;
  padding:0 12px;border:1px solid var(--line);border-radius:6px;background:var(--canvas);box-shadow:var(--shadow)}
.node .ic{grid-row:1/3;align-self:center}
.nm{font-weight:600;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.node .du{grid-column:2;margin:0;line-height:16px}.node .du:empty{display:none}
a.node:hover{border-color:var(--muted)}
a.node.on{outline:2px solid var(--focus);outline-offset:1px}
.node.live{border-color:var(--live);animation:ring 2s cubic-bezier(.16,1,.3,1) infinite}
.node.todo{background:transparent;border-style:dashed;box-shadow:none}.node.todo .nm{color:var(--muted);font-weight:500}
.rowlabel{position:relative;z-index:1;display:flex;align-items:center;gap:6px;font-size:12px;color:var(--muted);white-space:nowrap}
.graph .rowlabel{justify-self:start}
.annotation{display:flex;gap:8px;margin-top:16px;padding:12px 16px;border:1px solid var(--line);border-radius:6px}
.annotation .ic{margin-top:2px}.annotation p{color:var(--muted);overflow-wrap:anywhere}
.steps-nojs{margin-top:24px}.steps-nojs h3{font-size:14px;margin-bottom:8px}
.sd{border:1px solid var(--line);border-radius:6px;margin-bottom:8px}
.sd>summary{display:flex;align-items:center;gap:8px;padding:8px 12px;cursor:pointer;font-weight:500}
.sd>.pc{padding:0 16px 12px}
/* side panel and its contents */
.panel{display:none;position:fixed;z-index:10;top:0;right:0;bottom:0;width:min(440px,100%);flex-direction:column;background:var(--canvas);
  border-left:1px solid var(--line);box-shadow:var(--overlay);transform:translateX(105%);visibility:hidden;
  transition:transform .2s cubic-bezier(.16,1,.3,1),visibility 0s .2s}
.panel.open{transform:none;visibility:visible;transition:transform .2s cubic-bezier(.16,1,.3,1)}
.panel-head{display:flex;align-items:center;gap:8px;padding:16px;border-bottom:1px solid var(--line)}
.panel-head h2{font-size:16px;font-weight:600;flex:1;overflow-wrap:anywhere}
.close{display:grid;place-items:center;width:32px;height:32px;border:0;border-radius:6px;background:none;color:var(--muted);cursor:pointer}
.close:hover{background:var(--sel);color:var(--fg)}
.panel-body{overflow-y:auto;padding:16px}
.props{display:grid;grid-template-columns:auto minmax(0,1fr);gap:8px 16px;margin:0}
.props div{display:contents}.props dt{color:var(--muted)}.props dd{margin:0;overflow-wrap:anywhere}
.out.bad{color:var(--bad)}.out.live{color:var(--live-text)}
.pc h4{font-size:12px;font-weight:600;color:var(--muted);margin:20px 0 8px}
.gates,.files,.escalations,.prs{list-style:none;margin:0;padding:0}
.gates li{display:flex;gap:8px;align-items:baseline;padding:3px 0;overflow-wrap:anywhere}
.chip{flex:none;min-width:30px;text-align:center;font:600 11px/18px var(--mono);border-radius:6px;padding:0 5px;color:var(--knock);background:var(--ok)}
.chip.bad{background:var(--bad)}.chip.todo{background:none;color:var(--muted);box-shadow:inset 0 0 0 1px var(--line)}
.files li{padding:2px 0}.files code{overflow-wrap:anywhere;color:var(--muted)}
.raw{margin:0;padding:12px;border-radius:6px;background:var(--inset);border:1px solid var(--line-muted);font:11px/1.6 var(--mono);
  white-space:pre-wrap;overflow-wrap:anywhere;color:var(--muted)}
.escalations li{display:flex;gap:8px;padding:8px 0;border-bottom:1px solid var(--line-muted)}
.escalations .ic{margin-top:3px}.escalations p{color:var(--bad);overflow-wrap:anywhere}.escalations code{color:var(--muted);overflow-wrap:anywhere}
.prs li{padding:4px 0}.prs a{text-decoration:underline;text-underline-offset:3px}
.waiting{margin-top:32px}.waiting h2{font-size:16px}
.empty{padding:32px;border:1px dashed var(--line);border-radius:6px;color:var(--muted)}
/* queue pane */
.qlink{margin-bottom:12px}.qlink .count{margin-left:auto;font-size:12px}
.view-queue .ic.live{animation:none}
.qgroup{margin-bottom:16px;background:var(--canvas)}.qgroup .box-head{align-items:center;gap:8px;background:var(--subtle);border-radius:6px 6px 0 0}
.qgroup .count{font-size:12px}
.qlist{list-style:none;margin:0;padding:0}
.qi{display:grid;grid-template-columns:48px minmax(0,1fr) auto;column-gap:8px;align-items:baseline;padding:8px 16px;
  border-top:1px solid var(--line-muted)}.qi:first-child{border-top:0}
.qi:hover{background:var(--subtle)}
.qn{font:12px var(--mono);color:var(--muted)}
.qtc{min-width:0;overflow-wrap:anywhere}.qt{font-weight:500}a.qt:hover{text-decoration:underline;text-underline-offset:3px}
.qmeta{display:flex;align-items:center;justify-content:flex-end;gap:10px}
.qm{font-size:12px;color:var(--muted);border:1px solid var(--line);border-radius:2em;padding:0 7px;line-height:18px;white-space:nowrap}
.qpr{display:flex;align-items:center;gap:2px;min-width:16px;font-size:12px;color:var(--muted)}a.qpr:hover .ic{color:var(--fg)}
.flag{display:inline-block;margin-left:8px;vertical-align:1px;font-size:11px;font-weight:600;color:var(--bad);border:1px solid currentColor;border-radius:2em;padding:0 6px;line-height:16px}
.qdone{display:flex;align-items:center;gap:8px;padding:8px 2px;color:var(--muted);font-size:13px}.qdone .ic{color:var(--skip)}
/* which run shows: the script's selection, or without a script the default and any #fragment target */
.run{display:none}
.js .run.sel,html:not(.js) .run.default,html:not(.js) .run:target,html:not(.js) .run:has(:target){display:block}
html:not(.js) main:has(.run:target,.run :target) .run.default:not(:target):not(:has(:target)){display:none}
.js .steps-nojs,.js .waiting{display:none}.js .panel{display:flex}
@media (prefers-reduced-motion:reduce){.ic.live,.node.live{animation:none}
  .node.live{box-shadow:0 0 0 2px color-mix(in srgb,var(--live) 35%,transparent)}.panel,.panel.open{transition:none}}
@media (max-width:720px){
  .top{padding:10px 16px;flex-wrap:wrap}.top-r{gap:10px}
  .layout{grid-template-columns:1fr;min-height:0;align-content:start}
  .rail{border-right:0;border-bottom:1px solid var(--line);padding:12px 8px}.rail ul{max-height:184px;overflow-y:auto}
  main{padding:16px}
  .graph-scroll{padding:16px}
  .graph{display:flex;flex-direction:column;gap:12px;width:auto!important}
  .wires{display:none}
  .node{min-height:48px}
  .graph>:nth-child(n+3)::before{content:"";position:absolute;left:19px;top:-13px;height:12px;border-left:1.5px solid var(--line)}
  .graph .rowlabel{margin:4px 0 0 12px}.graph .rowlabel::before{left:7px}
  .panel{width:100%;border-left:0}
  .qi{grid-template-columns:40px minmax(0,1fr);padding:8px 12px}.qmeta{grid-column:2;justify-content:flex-start;margin-top:4px}
}"""


def render(b):
    live = bool(b["live"])
    runs = ([r for r in b["runs"] if r["live"]] + [r for r in b["runs"] if not r["live"]])[:MAX_RUNS]
    hidden = len(b["runs"]) - len(runs)
    today = f'Today: {len(b["runs_today"])} · {money(b["cost_today"])}'
    q = b.get("queue")  # None: no queue key in config.json, so no pane
    queue_entry = board_queue.rail_entry(q, not runs) if q is not None else ""
    rail = (f'<nav class="rail" aria-label="Runs">{queue_entry}<div class="rail-head"><h2>Runs</h2>'
            f'<span>{esc(today)}</span></div><ul>{"".join(rail_item(r, i == 0) for i, r in enumerate(runs))}</ul>'
            + (f'<p class="more">{hidden} older runs not shown</p>' if hidden > 0 else "")
            + ("" if runs else '<p class="more">No runs yet.</p>') + "</nav>")
    empty = ('<div class="empty">No runs yet. Start one with <code>python3 orchestrator/specter_run.py task &lt;feature&gt; &lt;n&gt; '
             '--sandbox &lt;dir&gt;</code>; it shows here as it runs.</div>')
    canvas = "".join(run_section(r, b["models"], i == 0) for i, r in enumerate(runs)) or ("" if q is not None else empty)
    canvas += board_queue.pane(q, not runs) if q is not None else ""
    note = ("Synthetic runs for reviewing the design; your journals are untouched." if b.get("demo") else
            "Models come from the current config.json, not the one a past run used.")
    csp = f"default-src 'none'; style-src 'unsafe-inline'; script-src {CSP_HASHES}"
    return ("<!doctype html><html lang=en><head><meta charset=utf-8>"
            "<meta name=viewport content='width=device-width,initial-scale=1'>"
            f'<meta http-equiv="Content-Security-Policy" content="{csp}">'
            + ('<meta http-equiv="refresh" content="5">' if live else "")
            + f"<title>{'Factory board · live' if live else 'Factory board'}</title><style>{CSS}</style>"
            f'<script>{HEAD_JS}</script></head><body>{ICONS}{topbar(b)}<div class="layout">{rail}'
            f'<main>{canvas}{waiting(b)}<p class="more">{note}</p></main></div>'
            '<aside id="panel" class="panel" aria-hidden="true" aria-labelledby="panel-title"><div class="panel-head">'
            f'<h2 id="panel-title"></h2><button type="button" class="close" aria-label="Close">{icon("x")}</button></div>'
            f'<div class="panel-body"></div></aside><script>{SCRIPT}</script></body></html>')
