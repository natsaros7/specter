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
from board_story import STAGES
from board_sky import sky
from board_style import CSS, ICONS, S

AGENT = {"planner": "Planner", "builder": "Builder", "inspector": "Inspector", None: "Gates & tools"}
STATUS = {"running": "now", "PR pushed": "dest", "escalated": "bad", "stopped": "stopped", "stale": "stale", "unreadable": "unreadable",
          "interrupted": "bad"}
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


def run_section(r, models, default, w=None):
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
            f'{run_chip(r)}</div>{figure}{activity(w) if w else ""}{note}'
            f'<div class="steps-nojs"><h3>Steps</h3>{details}</div></section>')


def rail_item(r, selected):
    cur = ' aria-current="page"' if selected else ""
    return (f'<li><a href="#{dom_id("run", r["id"])}"{cur} class="ri"><div class="rn">{esc(r["feature"])} · task {esc(r["n"])}</div>'
            f'<div class="rm">{run_chip(r)}<span class="du"{tick(r["live"], r["start"])}>{esc(dur(r["wall"]))}</span></div></a></li>')


# --- page chrome ----------------------------------------------------------------------------------------------------------

def now_line(r, quiet=False):
    """`v2, task 9 is at Build: the Builder is working`: a live run's step and who works it, in plain words."""
    s = next((s for s in r["steps"] if s["state"] == "live"), None)
    at = " is starting" if s is None else f' is at {s["label"]}' + (f', round {s["round"]}' if s["round"] else "") + (
        f': the {AGENT.get(s["role"], s["role"])} is working' if s["role"] else ": the project's checks run" if s["kind"] == "gates" else "")
    return f'{r["feature"]}, task {r["n"]}{at}' + (" (quiet: no activity for 10 minutes)" if quiet else "")


EXPLAIN = ('<details class="explain" id="explain" open><summary>How to read this page</summary><dl>'
           '<dt>Story</dt><dd>One feature, from its spec to the merged story pull request. Its card shows the stages left to right: '
           'spec, your approval of the spec, the tasks, close, the final review, merged.</dd>'
           "<dt>Task</dt><dd>One line of a story's task list. The factory turns each task into one pull request.</dd>"
           '<dt>Run</dt><dd>One attempt at one task. The left column lists them, today first; click one to show it on the right. '
           'The live run shows first, with what its agent is doing right now.</dd>'
           "<dt>A run's steps</dt><dd><b>Preflight</b> checks the repo and the task. <b>Pass list</b>: the Inspector writes what "
           'the change must pass, before any code. <b>Build</b>: the Builder writes the code and its tests. <b>Verify</b>: the '
           'Builder touched only files it may. <b>Gates</b>: the project\'s own checks run. <b>Review</b>: a fresh reviewer reads '
           'the change. <b>PR</b>: the pull request opens. A red check sends the work back to Build for another round. '
           'Click a step to see its details.</dd>'
           '{queue}<dt>Marks</dt><dd class="marks">{marks}</dd>'
           '<dt>When you act</dt><dd>Only on <a href="#waiting">Waiting on you</a>: a run that stopped and asks you, or a pull '
           'request to review. <b>Stop the line</b> halts every run at its next step; <b>Clear STOP</b> lets them go on.</dd>'
           '</dl></details>')

QUEUE = ('<dt>Project board</dt><dd>The top of the left column: the GitHub Project that <code>queue</code> in config.json names, your '
         'plan. Its number counts the items not Done; click it for them by status, as of the last <code>board --refresh-queue</code>. '
         'The factory takes no work from it: the organizer picks only issues labelled <code>specter:pick</code>.</dd>')  # REQ-V370-09


def header(b):
    live, waits = b["live"], len(b["escalations"]) + len(b["prs"])
    where = "control room" if b.get("serve") else "factory board"
    eyebrow = f'specter · {where} · {"live" if live else "idle"} · as of {clock(b["now"], "%H:%M:%S")}' + (" · demo data" if b.get("demo") else "")
    quiet = {w["id"] for w in (b["serve"]["watch"] if b.get("serve") else ()) if w["quiet"]}
    now = "Right now: " + "; ".join(now_line(r, r["id"] in quiet) for r in live) + "." if live else "Nothing is running right now."
    ask = f'<a href="#waiting">Waiting on you: {waits}</a>' if waits else "Nothing is waiting on you."
    return (f'<header><div class="eb">{esc(eyebrow)}</div><h1>The factory floor</h1><p class="lead">{esc(now)} {ask}</p>'
            + EXPLAIN.replace("{marks}", "".join(chip(k) for k in LEGEND)).replace("{queue}", QUEUE if b.get("queue_rail") else "") + "</header>")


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
    when = clock(r.get("ended"), "%d %b %H:%M")  # the escalated line's own time: a seat may write lines after it (REQ-V370-08)
    held = " · before the task started" if r.get("prestart") else ""  # REQ-V370-10: resume held it, or it failed first
    return (f'<article class="esc"><div class="rh"><div><div class="mono faint">{esc(r["feature"])} · task {esc(r["n"])}{held}</div>'
            f'<h3>{esc(r["reason"])}</h3></div>{chip("review", when or None) if held else chip("bad", ("escalated " + when).strip())}'
            f'</div>{todo(r)}{trail(r)}'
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


# --- the story lane (REQ-V370-02) and the control room's health panel (REQ-V370-05, -06) ------------------------------------

def story_lane(s):
    """One story: its stages as stars (done, the current one, to do), its task runs, and its spend against the cap."""
    keys = [k for k, _ in STAGES]
    cur = len(keys) if s["stage"] == "done" else keys.index(s["stage"]) if s["stage"] in keys else -1
    here = "bad" if s["held"] else "now" if s["live"] else "review"
    stars = "".join(f'<li class="c-{st}">{icon(st)}<span>{esc(label)}</span></li>' for i, (k, label) in enumerate(STAGES)
                    for st in ["done" if i < cur else here if i == cur else "todo"])
    state = (chip("bad", f'held: {s["held"][:160]}') if s["held"] else chip("dest", "merged") if s["stage"] == "done"
             else chip("stopped") if cur < 0 else chip("now", "live") if s["live"] else chip("review", "waiting"))
    tasks = "".join(f'<a class="tk" href="#{dom_id("run", r["id"])}">task {esc(r["n"])} {run_chip(r)}</a>' for r in s["tasks"])
    cap = s["cap"]
    return (f'<section class="panel lane" id="{dom_id("story", s["repo"], s["issue"])}"><div class="rh"><div>'
            f'<div class="eb">story #{esc(s["issue"])}{" · " + esc(s["repo"]) if s["repo"] else ""}</div><h2>{esc(s["feature"])}</h2>'
            f'<div class="mono muted">{esc(s["step"])}</div></div>{state}</div><ol class="stages">{stars}</ol>'
            f'<div class="tks">{tasks or "<span class=muted>No task run yet.</span>"}</div>'
            f'<div class="spend"><meter min="0" max="{cap}" value="{min(s["spent"], cap):.2f}"></meter>'
            f'<span class="mono">{esc(money(s["spent"]))} of {esc(money(cap))} story cap</span>'
            + (' <span class="mono c-bad">over the cap</span>' if s["spent"] > cap else "") + '</div></section>')


def hrow(key, text, more=""):
    return f'<li>{icon(key)}<div>{text}{more}</div></li>'


def activity(w):
    """A live run's process, its last activity and its agent's latest calls, shown with the run (REQ-V370-05, -07)."""
    ago = f'<span{tick(True, w["last"])}>{esc(dur(time.time() - w["last"]))}</span> ago' if w["last"] else "unknown"
    tools = "".join(f'<li><code>{esc(t[0])}</code> {esc(t[1])}</li>' for t in w["tools"])
    who = f'{AGENT.get(w["agent"], "The agent")} now' if w["agent"] else "Latest agent"
    return '<ul class="hl act">' + hrow("bad" if w["quiet"] else "now",
                                     f'process {esc(w["pid"] or "?")} alive · last activity {ago}'
                                     + (' · <span class="c-bad">quiet</span>' if w["quiet"] else ""),
                                     f'<div class="faint">{esc(who)}, latest calls ({esc(w["out"])}):</div><ol>{tools}</ol>' if tools else "") + "</ul>"


def health_panel(sv):
    """One line for the line's state and the STOP form; Docker, its containers and STOP in a fold (REQ-V370-05, -07)."""
    h, rows = sv["health"], []
    at = f' <span class="faint">at {esc(h["endpoint"])}</span>' if h.get("endpoint") else ""  # the one the server's environment names
    rows.append(hrow("done", f'Docker {esc(h["docker"])} answers{at}') if h.get("docker")
                else hrow("bad", f'Docker unreachable{at}: {esc(h.get("error") or "no answer")}'))
    cs = h.get("containers") or []
    boxes = "".join(f'<li><code>{esc(c[0])}</code> <span class="faint">{esc(c[1])} · {esc(c[2])}</span></li>' for c in cs)
    rows.append(hrow("now" if cs else "todo", f'{n_of(len(cs), "container")} running', f"<ul>{boxes}</ul>" if cs else ""))
    if h.get("docker") and h.get("error"):  # docker answered, docker ps did not: the count above may be short
        rows.append(hrow("bad", f'docker ps failed: {esc(h["error"])}'))
    rows.append(hrow("bad", "STOP is on: every run halts at its next agent call or platform write.") if sv["stop"]
                else hrow("done", "STOP is off: runs go on."))
    act, label = ("go", "Clear STOP") if sv["stop"] else ("stop", "Stop the line")
    form = (f'<form method="post" action="/{act}"><input type="hidden" name="token" value="{esc(sv["token"])}">'
            f'<button type="submit" class="btn{"" if sv["stop"] else " danger"}">{label}</button></form>')
    at = f'health as of {clock(h["at"], "%H:%M:%S")}' if h.get("at") else "health not checked yet"
    ok = h.get("docker") and not h.get("error") and not sv["stop"]
    line = (f'{icon("done" if ok else "bad")} Docker {"answers" if h.get("docker") else "unreachable"} · '
            f'{n_of(len(cs), "container")} · STOP {"on" if sv["stop"] else "off"}' + (f' · {esc(h["error"])}' if h.get("error") else ""))
    return (f'<section class="panel health" id="health"><div class="rh"><div><div class="eb">control room</div><h2>Line health</h2>'
            f'<div class="hsum">{line}</div><div class="mono faint">{esc(at)}</div></div>{form}</div>'
            f'<details id="health-more"><summary>Details</summary><ul class="hl">{"".join(rows)}</ul></details></section>')


HEAD_JS = "document.documentElement.className='js';"
SCRIPT = """(function(){var d=document,K='board:'+location.pathname,st={};
try{st=JSON.parse(sessionStorage.getItem(K)||'{}')||{};}catch(e){}
function save(){try{st.y=scrollY;sessionStorage.setItem(K,JSON.stringify(st));}catch(e){}}
function det(){var o=st.det||{};for(var k in o){var x=d.getElementById(k);if(x&&x.tagName==='DETAILS')x.open=o[k];}}
d.addEventListener('toggle',function(e){var x=e.target;if(x.id&&x.tagName==='DETAILS'){st.det=st.det||{};st.det[x.id]=x.open;save();}},true);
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
select();det();if(st.panel)show(st.panel,false);if(st.y)scrollTo(0,st.y);
addEventListener('hashchange',function(){var t=d.getElementById(location.hash.slice(1));if(t&&t.classList.contains('run'))st.sel=t.id;hide();select();});
d.addEventListener('click',function(e){var a=e.target.closest('a.node');
if(a){e.preventDefault();show(a.getAttribute('href').slice(1),true);}else if(e.target.closest('.close'))hide();});
d.addEventListener('keydown',function(e){if(e.key==='Escape')hide();});
addEventListener('pagehide',save);
function fmt(s){return s<10?s.toFixed(1)+'s':s<60?(s|0)+'s':s<3600?((s/60)|0)+'m '+('0'+((s|0)%60)).slice(-2)+'s':((s/3600)|0)+'h '+('0'+(((s%3600)/60)|0)).slice(-2)+'m';}
function tick(){var n=Date.now()/1000;d.querySelectorAll('[data-start]').forEach(function(e){e.textContent=fmt(Math.max(n-e.getAttribute('data-start'),0));});}
tick();setInterval(tick,1000);
var V=d.body.getAttribute('data-v');
function swap(h){var n=new DOMParser().parseFromString(h,'text/html'),w=n.querySelector('.wrap'),o=d.querySelector('.wrap');if(!w||!o)return;
V=n.body.getAttribute('data-v');d.title=n.title;var y=scrollY,by=B.scrollTop;o.replaceWith(d.adoptNode(w));select();det();
if(st.panel&&P.classList.contains('open')){show(st.panel,false);B.scrollTop=by;}scrollTo(0,y);tick();}
function poll(){fetch('/v',{cache:'no-store'}).then(function(r){if(!r.ok)throw r;return r.text();}).then(function(v){d.body.classList.remove('off');
if(v!==V)return fetch('/',{cache:'no-store'}).then(function(r){return r.ok?r.text():'';}).then(function(h){if(h)swap(h);});})
.catch(function(){d.body.classList.add('off');});}
if(V)setInterval(poll,2000);})();"""
CSP_HASHES = " ".join(f"'sha256-{base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()}'" for s in (HEAD_JS, SCRIPT))

def csp(served=False):
    """The page's policy; the served page also fetches its own /v and / and posts its STOP form to itself."""
    return (f"default-src 'none'; style-src 'unsafe-inline'; font-src data:; script-src {CSP_HASHES}"
            + ("; connect-src 'self'; form-action 'self'; base-uri 'none'" if served else ""))


def render(b):
    live = bool(b["live"])
    runs = ([r for r in b["runs"] if r["live"]] + [r for r in b["runs"] if not r["live"]])[:MAX_RUNS]
    hidden = len(b["runs"]) - len(runs)
    today = f'{n_of(len(b["runs_today"]), "run")} · {money(b["cost_today"])} today'
    ids = {r["id"] for r in b["runs_today"]}
    recent, older = [r for r in runs if r["live"] or r["id"] in ids], [r for r in runs if not (r["live"] or r["id"] in ids)]
    items = lambda rs: "".join(rail_item(r, r is runs[0]) for r in rs)
    rail = (f'<nav class="panel rail" aria-label="Runs">{b.get("queue_rail", "")}<div class="rail-head"><h3>Runs</h3>'
            f'<span class="mono faint">{esc(today)}</span></div><p class="hint">One attempt at one task. Click one to show it.</p>'
            + (f'<ul>{items(recent)}</ul>' if recent else '<p class="more">No run today.</p>' if runs else "")
            + (f'<details id="older-runs"><summary>Older runs ({len(older)})</summary><ul>{items(older)}</ul></details>' if older else "")
            + (f'<p class="more">{hidden} older runs not shown</p>' if hidden > 0 else "")
            + ("" if runs else '<p class="more">No runs yet.</p>') + "</nav>")
    empty = ('<div class="empty">No runs yet. Start one with <code>python3 orchestrator/specter_run.py task &lt;feature&gt; &lt;n&gt; '
             '--sandbox &lt;dir&gt;</code>; it shows here as it runs.</div>')
    queue = b.get("queue_pane", "")  # board_queue.parts(): empty without a queue key in config.json
    sv = b.get("serve")
    watch = {w["id"]: w for w in (sv["watch"] if sv else ())}
    canvas = ("".join(run_section(r, b["models"], i == 0, watch.get(r["id"])) for i, r in enumerate(runs)) or ("" if queue else empty)) + queue
    models = next((r["models"] for r in runs if r.get("models")), None) or b["models"]  # REQ-V370-03: what the newest run ran
    note = ("Synthetic runs for reviewing the design; your journals are untouched." if b.get("demo") else
            "Models come from the newest run's setup; config.json only when no run recorded one.")
    old = b.get("stories_older") or 0
    stories = ("".join(map(story_lane, b.get("stories") or ()))
               + (f'<p class="more">{old} older {"story" if old == 1 else "stories"} not shown: no event for a day, not live, not held.</p>' if old else ""))
    data_v = f' data-v="{esc(sv["v"])}"' if sv else ""  # SCRIPT polls only a page that carries its version
    return ("<!doctype html><html lang=en><head><meta charset=utf-8>"
            "<meta name=viewport content='width=device-width,initial-scale=1'><meta name=color-scheme content='dark light'>"
            f'<meta http-equiv="Content-Security-Policy" content="{csp(bool(sv))}">'
            + ("" if sv else f'<meta http-equiv="refresh" content="{5 if live else 15}">')  # the served page swaps itself in place
            + f"<title>{'Factory board · live' if live else 'Factory board'}</title><style>{CSS}</style>"
            f'<script>{HEAD_JS}</script></head><body{data_v}>{ICONS}'
            f'<div class="wrap">{header(b)}<div class="bgrid">{rail}'
            f'<main class="stack">{canvas}{health_panel(sv) if sv else ""}{waiting(b)}{stories}{cast(runs[0] if runs else None, models)}'
            f'<p class="more">{note}</p></main></div></div>'
            '<aside id="panel" class="drawer" aria-hidden="true" aria-labelledby="panel-title"><div class="drawer-head">'
            f'<h2 id="panel-title"></h2><button type="button" class="close" aria-label="Close">{icon("x")}</button></div>'
            f'<div class="drawer-body"></div></aside><script>{SCRIPT}</script></body></html>')
