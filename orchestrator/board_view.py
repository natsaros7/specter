"""Factory board HTML in the specter look: a header, a rail of runs, the selected run as a constellation, Waiting on you, the
cast, and a side drawer with one step's details. board_model's dicts in, one self-contained page out. Every journal, report
and gate value is untrusted: it reaches the page only through esc(), links only as http(s), and a CSP allows no script but ours."""
import base64
import hashlib
import json
import re
import time
from html import escape

from board_model import MAX_RUNS, gate_id
from board_sky import sky
from board_style import CSS, ICONS, S

AGENT = {"planner": "Planner", "builder": "Builder", "inspector": "Inspector", None: "Gates & tools"}
STATUS = {"running": "now", "PR pushed": "dest", "escalated": "bad", "stopped": "stopped", "stale": "stale", "unreadable": "unreadable"}
KEY = {"ok": "done", "bad": "bad", "live": "now", "todo": "todo"}  # board_model step or gate state -> state table key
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


def tick(live, start):
    """data-start (epoch s) lets SCRIPT count a live duration up each second; without script the rendered text stays."""
    return f' data-start="{int(start)}"' if live and start is not None else ""


def money(c):
    return "" if c is None else f"${c:.2f}"


def clock(t, fmt="%H:%M"):
    return time.strftime(fmt, time.localtime(t)) if t is not None else ""


def n_of(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def dom_id(*parts):
    return re.sub(r"[^A-Za-z0-9_-]", "_", "-".join(map(str, parts)))


def icon(key):
    return f'<svg class="ic" aria-hidden="true"><use href="#i-{key}"/></svg>'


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


def gate_cell(name, st):
    return f'<span class="g" title="{esc(name)}">{icon(KEY.get(st, "todo"))}<span class="mono">{esc(gate_id(name))}</span></span>'


def step_panel(s, models):
    """The panel body: who ran the step, its cost and outcome, then gates, files and the raw journal lines."""
    role = s["role"]
    props = [("Agent", f'{AGENT.get(role, role)} ({role or "orchestrator"})'),
             ("Model", next((e["model"] for e in s["events"] if e.get("event") == "dispatch" and e.get("model")), models.get(role, "unknown"))
              if role else "script"), ("Duration", dur(s["seconds"])),
             ("Tokens", f'{s["tokens"]:,}' if s["tokens"] else ""), ("Cost", money(s["cost"]))]
    rows = "".join(f"<div><dt>{k}</dt><dd>{esc(v)}</dd></div>" for k, v in props if v)
    rows += f'<div><dt>Outcome</dt><dd class="out {s["state"]}">{esc(s["note"] or S.STATES[KEY[s["state"]]][1])}</dd></div>'
    h = [f'<dl class="props">{rows}</dl>']
    if s["gates"]:
        h.append('<h4>Gates</h4><ul class="glist">' + "".join(
            f'<li>{gate_cell(n, st)}<span>{esc(n[len(gate_id(n)):].strip())}</span></li>' for n, st in s["gates"]) + "</ul>")
    elif s["kind"] == "gates" and s["events"]:
        h.append(f'<h4>Gates</h4><p class="muted">No gate rows in the output; exit code {esc(s["rc"])}.</p>')
    if s["paths"]:
        h.append('<h4>Files</h4><ul class="files">' + "".join(f"<li><code>{esc(p)}</code></li>" for p in s["paths"]) + "</ul>")
    if s["events"]:
        h.append('<h4>Journal</h4><pre class="raw">' + "\n".join(esc(raw_line(e)) for e in s["events"]) + "</pre>")
    return f'<div class="pc">{"".join(h)}</div>'


chip = S.chip
LEGEND = ("done", "bad", "now", "todo", "dest")


def where(r):
    """The step a live run is on, or an escalated or stopped run fell at: `Review, round 1`; None when it has none."""
    want = "live" if r["live"] else "bad"  # the run's own end marker (Escalated, Stopped) is not where it fell
    s = next((s for s in reversed(r["steps"]) if s["state"] == want and s["kind"] not in ("escalated", "stopped")), None)
    return None if s is None else s["label"] + ("" if s["round"] is None else f', round {s["round"]}')


def run_chip(r):
    key = STATUS.get(r["outcome"], "bad")
    at = where(r) if key in ("now", "bad", "stopped") else None
    return chip(key, None if at is None else at if key == "now" else f"at {at}")


# --- one run: header, constellation, and the step details (the drawer's source, and the no-script fallback) -----------------

def run_cost(r):
    return money(r["cost"]) if r["costs"] else "not reported"


def todo(r):
    """The brief's category and next action, when the journal carries them (orchestrator escalations since #125)."""
    return (f'<div class="do"><span class="hand">Do this</span><p><b>{esc(r["category"])}.</b> {esc(r["action"])}</p></div>'
            if r.get("category") and r.get("action") else "")


def run_section(r, models, default):
    refs = {i: dom_id("d", r["id"], i) for i, s in enumerate(r["steps"]) if s["events"] or s["paths"]}
    details = "".join(
        f'<details class="sd" id="{refs[i]}" data-title="{esc(step_title(s))}"><summary>{icon(KEY[s["state"]])}'
        f'{esc(step_title(s))}<span class="du"{tick(s["state"] == "live", s["start"])}>{esc(dur(s["seconds"]))}</span></summary>'
        f'{step_panel(s, r.get("models") or models)}</details>'
        for i, s in enumerate(r["steps"]) if i in refs)
    uid = dom_id(r["id"])  # the wide and the vertical variant are both in the page; their title ids differ
    figure = (f'<div class="skywrap">{sky(r["steps"], refs, True, uid + "-w")}{sky(r["steps"], refs, False, uid + "-t")}</div>'
              f'<div class="legend">{"".join(chip(k) for k in LEGEND)}</div>' if r["steps"] else '<p class="muted">No steps yet.</p>')
    note = f'<div class="note"><p>{esc(r["reason"])}</p>{todo(r)}</div>' if r["reason"] else ""
    return (f'<section class="panel run{" default" if default else ""}" id="{dom_id("run", r["id"])}" data-outcome="{esc(r["outcome"])}" '
            f'data-rounds="{esc(r["rounds"])}" data-cost="{r["cost"]:.2f}">'
            f'<div class="rh"><div><div class="eb">{"live run" if r["live"] else "run"} · task {esc(r["n"])}</div><h2>{esc(r["feature"])}</h2>'
            f'<div class="mono muted">{esc(r["id"])} · {"Elapsed" if r["live"] else "Duration"} '
            f'<span class="el"{tick(r["live"], r["start"])}>{esc(dur(r["wall"]))}</span> · Cost {esc(run_cost(r))}</div></div>'
            f'{run_chip(r)}</div>{figure}{note}'
            f'<div class="steps-nojs"><h3>Steps</h3>{details}</div></section>')


def rail_item(r, selected):
    cur = ' aria-current="page"' if selected else ""
    return (f'<li><a href="#{dom_id("run", r["id"])}"{cur} class="ri"><div class="rn">{esc(r["feature"])} · task {esc(r["n"])}</div>'
            f'<div class="rm">{run_chip(r)}<span class="du"{tick(r["live"], r["start"])}>{esc(dur(r["wall"]))}</span></div></a></li>')


# --- page chrome ----------------------------------------------------------------------------------------------------------

def header(b):
    live, esc_n, pr_n = len(b["live"]), len(b["escalations"]), len(b["prs"])
    eyebrow = f'specter · factory board · {"live" if live else "idle"} · as of {clock(b["now"], "%H:%M:%S")}' + (" · demo data" if b.get("demo") else "")
    lead = (f'{n_of(live, "run")} live. ' if live else "Nothing is running. ") + (f'{n_of(esc_n, "run")} escalated. ' if esc_n else "") \
        + (f'{n_of(pr_n, "pull request")} open. ' if pr_n else "") + "You are called in only when a run escalates or a branch needs a human."
    return (f'<header><div class="eb">{esc(eyebrow)}</div><h1>The factory floor</h1><p class="lead">{esc(lead)} '
            f'<a href="#waiting">Waiting on you: {esc_n + pr_n}</a></p></header>')


def pr_item(p):
    title = f'#{esc(p["number"])} {esc(p["title"])}'
    url = p["url"]
    link = f'<a href="{esc(url)}" rel="noopener noreferrer">{title}</a>' if url.startswith(("https://", "http://")) else title
    return f'<div class="pr"><span>{link} <span class="muted">{esc(p["author"])}</span></span>{chip("review")}</div>'


def trail(r):
    """One row per round that ran gates: what the round did and each gate's mark."""
    rows = []
    for s in r["steps"]:
        if s["kind"] == "gates" and s["gates"]:
            said = f'<div>{esc(s["note"])}</div>' if s["note"] else ""
            rows.append(f'<div class="trail"><div><div class="mono faint">round {esc(s["round"] or 0)} · Gates</div>{said}</div>'
                        f'<div class="gates">{"".join(gate_cell(n, st) for n, st in s["gates"])}</div></div>')
    return "".join(rows)


def esc_item(r):
    return (f'<article class="esc"><div class="rh"><div><div class="mono faint">{esc(r["feature"])} · task {esc(r["n"])}</div>'
            f'<h3>{esc(r["reason"])}</h3></div>{chip("bad", "escalated")}</div>{todo(r)}{trail(r)}'
            f'<code>{esc(r["work"])}/escalation.md</code></article>')


def waiting(b):
    body = "".join(map(esc_item, b["escalations"])) + "".join(map(pr_item, b["prs"])) or '<p class="muted">Nothing is waiting on you.</p>'
    return (f'<section id="waiting" class="panel waiting"><div class="rh"><h2>Waiting on you</h2>'
            f'<span class="mono c-now">{len(b["escalations"]) + len(b["prs"])}</span></div>{body}</section>')


def cast(run, models):
    """The four roles: `now` for the one on the live step, `to do · idle` for the rest."""
    busy = {s["role"] for s in run["steps"] if s["state"] == "live"} if run and run["live"] else set()
    return '<section class="panel"><h3>The cast</h3><div class="castg">' + "".join(
        f'<div class="cast"><div class="hand cn">{AGENT[role]}</div><div class="mono faint">{esc(models.get(role, "unknown") if role else "a script")}</div>'
        f'{chip("now") if role in busy else chip("todo", "idle")}</div>' for role in ("planner", "builder", "inspector", None)) + "</div></section>"


HEAD_JS = "document.documentElement.className='js';"
SCRIPT = """(function(){var d=document,K='board:'+location.pathname,st={};
try{st=JSON.parse(sessionStorage.getItem(K)||'{}')||{};}catch(e){}
function save(){try{st.y=scrollY;sessionStorage.setItem(K,JSON.stringify(st));}catch(e){}}
var P=d.getElementById('panel'),B=P.querySelector('.drawer-body'),T=d.getElementById('panel-title');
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
addEventListener('hashchange',function(){var t=d.getElementById(location.hash.slice(1));if(t&&t.classList.contains('run'))st.sel=t.id;hide();select();});
d.addEventListener('click',function(e){var a=e.target.closest('a.node');
if(a){e.preventDefault();show(a.getAttribute('href').slice(1),true);}else if(e.target.closest('.close'))hide();});
d.addEventListener('keydown',function(e){if(e.key==='Escape')hide();});
addEventListener('pagehide',save);
function fmt(s){return s<10?s.toFixed(1)+'s':s<60?(s|0)+'s':s<3600?((s/60)|0)+'m '+('0'+((s|0)%60)).slice(-2)+'s':((s/3600)|0)+'h '+('0'+(((s%3600)/60)|0)).slice(-2)+'m';}
function tick(){var n=Date.now()/1000;d.querySelectorAll('[data-start]').forEach(function(e){e.textContent=fmt(Math.max(n-e.getAttribute('data-start'),0));});}
tick();setInterval(tick,1000);})();"""
CSP_HASHES = " ".join(f"'sha256-{base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()}'" for s in (HEAD_JS, SCRIPT))

def render(b):
    live = bool(b["live"])
    runs = ([r for r in b["runs"] if r["live"]] + [r for r in b["runs"] if not r["live"]])[:MAX_RUNS]
    hidden = len(b["runs"]) - len(runs)
    today = f'{n_of(len(b["runs_today"]), "run")} · {money(b["cost_today"])} today'
    rail = (f'<nav class="panel rail" aria-label="Runs">{b.get("queue_rail", "")}<div class="rail-head"><h3>Runs</h3>'
            f'<span class="mono faint">{esc(today)}</span></div><ul>{"".join(rail_item(r, i == 0) for i, r in enumerate(runs))}</ul>'
            + (f'<p class="more">{hidden} older runs not shown</p>' if hidden > 0 else "")
            + ("" if runs else '<p class="more">No runs yet.</p>') + "</nav>")
    empty = ('<div class="empty">No runs yet. Start one with <code>python3 orchestrator/specter_run.py task &lt;feature&gt; &lt;n&gt; '
             '--sandbox &lt;dir&gt;</code>; it shows here as it runs.</div>')
    queue = b.get("queue_pane", "")  # board_queue.parts(): empty without a queue key in config.json
    canvas = ("".join(run_section(r, b["models"], i == 0) for i, r in enumerate(runs)) or ("" if queue else empty)) + queue
    models = (runs[0].get("models") if runs else None) or b["models"]
    note = ("Synthetic runs for reviewing the design; your journals are untouched." if b.get("demo") else
            "Models come from the current config.json, not the one a past run used.")
    csp = f"default-src 'none'; style-src 'unsafe-inline'; font-src data:; script-src {CSP_HASHES}"
    return ("<!doctype html><html lang=en><head><meta charset=utf-8>"
            "<meta name=viewport content='width=device-width,initial-scale=1'><meta name=color-scheme content='dark light'>"
            f'<meta http-equiv="Content-Security-Policy" content="{csp}">'
            f'<meta http-equiv="refresh" content="{5 if live else 15}">'
            f"<title>{'Factory board · live' if live else 'Factory board'}</title><style>{CSS}</style>"
            f'<script>{HEAD_JS}</script></head><body>{ICONS}<div class="wrap">{header(b)}<div class="bgrid">{rail}'
            f'<main class="stack">{canvas}{waiting(b)}{cast(runs[0] if runs else None, models)}<p class="more">{note}</p></main></div></div>'
            '<aside id="panel" class="drawer" aria-hidden="true" aria-labelledby="panel-title"><div class="drawer-head">'
            f'<h2 id="panel-title"></h2><button type="button" class="close" aria-label="Close">{icon("x")}</button></div>'
            f'<div class="drawer-body"></div></aside><script>{SCRIPT}</script></body></html>')
