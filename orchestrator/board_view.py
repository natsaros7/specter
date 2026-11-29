"""Factory board HTML: board_model's dicts in, one self-contained page out. Every journal, report and gate value is
untrusted: it reaches the page only through esc(), links only as http(s), and a CSP allows no script but SCRIPT."""
import base64
import hashlib
import json
import re
import time
from html import escape

from board_model import blocks, gate_id, ts

AGENT = {"planner": "Architect", "generator": "Builder", "reviewer": "Inspector", None: "Foreman"}
OPEN_HISTORY = 2  # the newest finished runs start open
EVENT_TEXT = 300  # a raw event value is cut here: the file holds the rest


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


def run_cost(r):
    return money(r["cost"]) if r["costs"] else "not reported"


def clock(t, fmt="%H:%M"):
    return time.strftime(fmt, time.localtime(t)) if t is not None else ""


def tokens(n):
    return "" if not n else f"{n / 1000:.1f}k tok" if n >= 1000 else f"{n} tok"


def dom_id(*parts):
    return re.sub(r"[^A-Za-z0-9_-]", "_", "-".join(map(str, parts)))


def plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


# --- steps and stages -------------------------------------------------------------------------------------------------

def agent_html(role, models, seen):
    """'Builder (generator)' on its first mention in a lane, 'Builder' after; the model (or 'script') below it."""
    name, first = AGENT.get(role, str(role)), role not in seen
    seen.add(role)
    sub = f' ({esc(role or "orchestrator")})' if first else ""
    model = models.get(role, "model ?") if role else "script"
    return f'<span class="agent">{esc(name)}{sub}</span><code class="model">{esc(model)}</code>'


def chips(rows):
    if not rows:
        return ""
    return '<span class="chips">' + "".join(
        f'<span class="chip {st}" title="{esc(name)}">{esc(gate_id(name))}</span>' for name, st in rows) + "</span>"


def event_line(e):
    rest = " ".join(f"{k}={v if isinstance(v, str) else json.dumps(v)}" for k, v in e.items() if k not in ("ts", "event"))
    rest = rest if len(rest) <= EVENT_TEXT else rest[:EVENT_TEXT] + " …"
    t = ts(e.get("ts"))
    return f'<li><time>{esc(clock(t, "%H:%M:%S"))}</time> <b>{esc(e.get("event", "?"))}</b> {esc(rest)}</li>'


def step_detail(s):
    rows = "".join(f'<li class="{st}"><span class="lamp"></span>{esc(n)}</li>' for n, st in s["gates"] or [])
    gates = f'<ul class="gate-rows">{rows}</ul>' if rows else \
        '<p class="mut">No gate rows in the output: see the file.</p>' if s["kind"] == "gates" and s["events"] else ""
    paths = "".join(f"<li><code>{esc(p)}</code></li>" for p in s["paths"])
    events = "".join(event_line(e) for e in s["events"])
    return (f'<div class="detail">{gates}' + (f'<ul class="paths">{paths}</ul>' if paths else "")
            + (f'<ol class="events">{events}</ol>' if events else "") + "</div>")


def step_html(s, run_id, i, models, seen):
    live = ' aria-current="step"' if s["state"] == "live" else ""
    head = (f'<span class="lamp"></span><b class="label">{esc(s["label"])}</b><span class="t">{esc(dur(s["seconds"]))}</span>'
            f'{agent_html(s["role"], models, seen)}<span class="meta">{esc(" · ".join(x for x in (money(s["cost"]), tokens(s["tokens"])) if x))}</span>'
            f'<span class="note">{esc(s["note"])}</span>{chips(s["gates"])}')
    attrs = f'class="step {s["state"]}" data-kind="{esc(s["kind"])}"{live}'
    if not (s["events"] or s["paths"]):
        return f'<li><div {attrs}><div class="sum">{head}</div></div></li>'
    return f'<li><details {attrs} id="{dom_id("s", run_id, i)}"><summary class="sum">{head}</summary>{step_detail(s)}</details></li>'


def track(run, models):
    seen, out, i = set(), [], 0
    for title, state, steps in blocks(run["steps"]):
        cost = sum(s["cost"] or 0 for s in steps)
        secs = sum(s["seconds"] or 0 for s in steps if s["state"] != "todo")
        meta = " · ".join(x for x in (dur(secs) if secs else "", money(cost) if cost else "") if x)
        items = []
        for s in steps:
            items.append(step_html(s, run["id"], i, models, seen))
            i += 1
        out.append(f'<li class="stage {state}"><h4><span>{esc(title)}</span><small>{esc(meta)}</small></h4>'
                   f'<ol class="steps">{"".join(items)}</ol></li>')
    return f'<ol class="track">{"".join(out)}</ol>' if out else '<p class="mut">No steps yet.</p>'


# --- runs -------------------------------------------------------------------------------------------------------------

def outcome_state(r):
    return {"running": "live", "PR pushed": "ok"}.get(r["outcome"], "bad")


def run_attrs(r):
    return (f'data-outcome="{esc(r["outcome"])}" data-rounds="{esc(r["rounds"])}" data-cost="{r["cost"]:.2f}"')


def run_facts(r):
    facts = [("started", clock(r["start"])), ("elapsed" if r["live"] else "wall", dur(r["wall"])),
             ("fix rounds", r["rounds"]), ("dispatches", r["dispatches"]), ("cost", run_cost(r))]
    return '<dl class="facts">' + "".join(f"<div><dt>{k}</dt><dd>{esc(v)}</dd></div>" for k, v in facts) + "</dl>"


def run_title(r):
    return f'<b>{esc(r["feature"])}</b> <span class="task">task {esc(r["n"])}</span>'


def where(s):
    """'Build, fix round 1 · Builder · 1m 12s': the live step in one line."""
    if s is None:
        return "between steps"
    rnd = "" if s["round"] is None else ", round 0" if s["round"] == 0 else f', fix round {s["round"]}'
    return f'{s["label"]}{rnd} · {AGENT.get(s["role"], "")} · {dur(s["seconds"])}'


def live_lane(r, models):
    cur = next((s for s in r["steps"] if s["state"] == "live"), None)
    now = f'<p class="now-line">Now: {esc(where(cur))}</p>' if cur else ""
    return (f'<section class="run lane live" {run_attrs(r)}><header class="lane-head"><span class="lamp"></span>'
            f'<h3>{run_title(r)}</h3><code class="rid">{esc(r["id"])}</code>{run_facts(r)}</header>{now}'
            f'{track(r, models)}</section>')


def mini_rail(r):
    return '<span class="mini" aria-hidden="true">' + "".join(f'<i class="{st}"></i>' for _, st, _ in blocks(r["steps"])) + "</span>"


def history_run(r, models, open_):
    st = outcome_state(r)
    reason = f'<p class="reason">{esc(r["reason"])}</p>' if r["reason"] else ""
    return (f'<details class="run hist {st}" id="{dom_id("run", r["id"])}" {run_attrs(r)}{" open" if open_ else ""}>'
            f'<summary><span class="lamp"></span><span class="ttl">{run_title(r)}</span>'
            f'<span class="out">{esc(r["outcome"])}</span>{mini_rail(r)}'
            f'<span class="n">{esc(plural(r["rounds"], "fix round"))}</span><span class="n">{esc(run_cost(r) if r["costs"] else "no cost")}</span>'
            f'<span class="n">{esc(dur(r["wall"]))}</span><span class="n when">{esc(clock(r["start"], "%d %b %H:%M"))}</span></summary>'
            f'<div class="hist-body"><code class="rid">{esc(r["id"])}</code>{reason}{track(r, models)}</div></details>')


# --- page sections ----------------------------------------------------------------------------------------------------

def topbar(b):
    live = bool(b["live"])
    state = "live · refreshes every 5 s" if live else "idle"
    demo = '<span class="demo">demo data</span>' if b.get("demo") else ""
    return (f'<header class="top"><h1>Factory board</h1>{demo}<p class="status {"live" if live else ""}"><span class="lamp"></span>'
            f'{state} · as of {clock(b["now"], "%H:%M:%S")}</p></header>')


def overview(b):
    cur = b["live"][0] if b["live"] else None
    step = next((s for s in cur["steps"] if s["state"] == "live"), None) if cur else None
    running = f'<dd>{run_title(cur)}</dd><dd class="sub">{esc(where(step))}</dd>' if cur else \
        '<dd>Idle</dd><dd class="sub">nothing running</dd>'
    more = f' <span class="sub">+{len(b["live"]) - 1} more</span>' if len(b["live"]) > 1 else ""
    n_esc, n_pr = len(b["escalations"]), len(b["prs"])
    waits = f'<dd class="{"bad" if n_esc else ""}">{n_esc + n_pr}</dd><dd class="sub">' + \
        (" · ".join(x for x in (plural(n_esc, "escalation") if n_esc else "", plural(n_pr, "open PR") if n_pr else "") if x) or "nothing") + "</dd>"
    counts = {}
    for r in b["runs_today"]:
        counts[r["outcome"]] = counts.get(r["outcome"], 0) + 1
    mix = " · ".join(f"{v} {k}" for k, v in counts.items()) or "none yet"
    cells = [("Running now", running + more), ("Waiting on you", waits),
             ("Cost today", f'<dd>{esc(money(b["cost_today"]))}</dd><dd class="sub">{"reported by the agents" if b["cost_today"] else "no usage reported today"}</dd>'),
             ("Runs today", f'<dd>{len(b["runs_today"])}</dd><dd class="sub">{esc(mix)}</dd>')]
    return '<dl class="overview">' + "".join(f'<div><dt>{k}</dt>{v}</div>' for k, v in cells) + "</dl>"


def pr_link(p):
    title = f'#{esc(p["number"])} {esc(p["title"])}'
    url = p["url"]
    link = f'<a href="{esc(url)}" rel="noopener noreferrer">{title}</a>' if url.startswith(("https://", "http://")) else title
    return f'<li>{link} <small>{esc(p["author"])}</small></li>'


def waiting(b):
    if not (b["escalations"] or b["prs"]):
        return ""
    h = ['<section class="wait"><h2>Waiting on you</h2>']
    if b["escalations"]:
        h.append("<h3>Escalations</h3><ul class=\"esc\">" + "".join(
            f'<li><span class="lamp bad"></span><div>{run_title(r)}<p class="reason">{esc(r["reason"])}</p>'
            f'<code>{esc(r["work"])}/escalation.md</code></div></li>' for r in b["escalations"]) + "</ul>")
    if b["prs"]:
        h.append('<h3>Open pull requests</h3><ul class="prs">' + "".join(pr_link(p) for p in b["prs"]) + "</ul>")
    return "".join(h) + "</section>"


def now_section(b):
    lanes = "".join(live_lane(r, b["models"]) for r in b["live"])
    empty = ('<p class="empty">Idle. Start a task with <code>python3 orchestrator/specter_run.py task &lt;feature&gt; &lt;n&gt; '
             '--sandbox &lt;dir&gt;</code>; it shows here as it runs.</p>')
    return f'<section class="now"><h2>Now</h2>{lanes or empty}</section>'


def history(b):
    done = [r for r in b["runs"] if not r["live"]]
    if not done:
        return ""
    return '<section class="history"><h2>History</h2>' + "".join(
        history_run(r, b["models"], i < OPEN_HISTORY) for i, r in enumerate(done)) + "</section>"


SCRIPT = """(function(){var K='board:'+location.pathname,s={};
try{s=JSON.parse(sessionStorage.getItem(K)||'{}')||{};}catch(e){}
var o=s.open||{};Object.keys(o).forEach(function(id){var d=document.getElementById(id);if(d)d.open=!!o[id];});
if(s.y)window.scrollTo(0,s.y);
function save(){try{s.y=window.scrollY;s.open=o;sessionStorage.setItem(K,JSON.stringify(s));}catch(e){}}
document.addEventListener('click',function(e){var m=e.target.closest&&e.target.closest('summary');var d=m&&m.parentElement;
if(d&&d.id)setTimeout(function(){o[d.id]=d.open;save();},0);});
addEventListener('pagehide',save);})();"""
SCRIPT_HASH = base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()

CSS = """
:root{color-scheme:light dark;
  --bg:#f3f2ee;--panel:#fbfaf8;--ink:#1c1e21;--ink2:#4f535a;--ink3:#686c73;--rule:#dedbd3;--rule2:#c4c0b6;--hover:#ecebe5;
  --ok:#1f7a4a;--bad:#b42630;--bad-bg:#f8e3e1;--live:#9a5800;--live-bg:#fbefd9;--focus:#2d5fb8;
  --sans:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
@media (prefers-color-scheme:dark){:root{
  --bg:#111316;--panel:#171a1e;--ink:#e6e4de;--ink2:#a8aaab;--ink3:#8d9094;--rule:#25292e;--rule2:#3a3f46;--hover:#1e2227;
  --ok:#55c48a;--bad:#f2666e;--bad-bg:#2c1719;--live:#f2ab45;--live-bg:#2b2213;--focus:#7aa7ff}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 var(--sans);font-variant-numeric:tabular-nums;
  -webkit-text-size-adjust:100%}
::selection{background:var(--live-bg);color:var(--ink)}
main{max-width:1320px;margin:0 auto;padding:20px 24px 48px}
h1{font-size:17px;margin:0;letter-spacing:-.01em}
h2{font-size:13px;font-weight:600;color:var(--ink2);margin:32px 0 10px;padding-bottom:6px;border-bottom:1px solid var(--rule)}
h3{font-size:14px;margin:0}
code,.mono{font-family:var(--mono);font-size:12px}
a{color:inherit;text-underline-offset:3px;text-decoration-color:var(--rule2)}a:hover{text-decoration-color:currentColor}
summary{cursor:pointer;list-style:none}summary::-webkit-details-marker{display:none}
summary:focus-visible,a:focus-visible{outline:2px solid var(--focus);outline-offset:2px;border-radius:4px}
.mut,small{color:var(--ink3)}
.lamp{flex:none;width:9px;height:9px;border-radius:50%;background:var(--ink3);position:relative;display:inline-block}
.ok>.lamp,.ok>.sum>.lamp,.lamp.ok,li.ok>.lamp,.hist.ok>summary>.lamp{background:var(--ok)}
.bad>.lamp,.bad>.sum>.lamp,.lamp.bad,li.bad>.lamp,.hist.bad>summary>.lamp{background:var(--bad)}
.live>.lamp,.live>.sum>.lamp,.status.live .lamp,.lane.live>.lane-head>.lamp{background:var(--live)}
.todo>.sum>.lamp,li.todo>.lamp{background:none;box-shadow:inset 0 0 0 1.5px var(--rule2)}
.live>.sum>.lamp::after,.status.live .lamp::after{content:"";position:absolute;inset:-4px;border-radius:50%;
  border:2px solid var(--live);opacity:0;animation:pulse 1.8s cubic-bezier(.16,1,.3,1) infinite}
@keyframes pulse{0%{transform:scale(.5);opacity:.7}100%{transform:scale(1.5);opacity:0}}
@media (prefers-reduced-motion:reduce){.live>.sum>.lamp::after,.status.live .lamp::after{animation:none;opacity:.5;transform:none}}
/* top bar and overview */
.top{display:flex;flex-wrap:wrap;align-items:center;gap:6px 14px}
.status{margin:0 0 0 auto;display:flex;align-items:center;gap:8px;color:var(--ink2);font-size:13px}
.demo{font-size:12px;font-weight:600;color:var(--live);border:1px solid currentColor;border-radius:4px;padding:0 6px}
.overview{display:grid;grid-template-columns:2fr 1fr 1fr 1fr;margin:16px 0 0;background:var(--panel);
  border:1px solid var(--rule);border-radius:8px}
.overview>div{padding:10px 14px;min-width:0}.overview>div+div{border-left:1px solid var(--rule)}
.overview dt{font-size:12px;color:var(--ink3)}.overview dd{margin:2px 0 0;font-size:15px;font-weight:600;overflow-wrap:anywhere}
.overview dd.sub,.overview .sub{font-size:12px;font-weight:400;color:var(--ink2)}.overview dd.bad{color:var(--bad)}
.task{font-weight:400;color:var(--ink2)}
/* waiting on you */
.wait h3{font-size:12px;color:var(--ink3);font-weight:600;margin:12px 0 6px}
.esc,.prs{list-style:none;margin:0;padding:0}
.esc li{display:flex;gap:10px;align-items:baseline;padding:8px 0;border-bottom:1px solid var(--rule)}
.reason{margin:2px 0;color:var(--bad);overflow-wrap:anywhere}
.esc code{color:var(--ink2);overflow-wrap:anywhere}.prs li{padding:4px 0}
/* lanes */
.lane{background:var(--panel);border:1px solid var(--rule);border-radius:8px;padding:14px 16px 10px;margin-bottom:14px}
.lane-head{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px}
.lane-head h3{font-size:15px;overflow-wrap:anywhere}
.rid{color:var(--ink3)}
.facts{display:flex;flex-wrap:wrap;gap:4px 16px;margin:0 0 0 auto}
.facts div{display:flex;gap:6px;align-items:baseline}.facts dt{font-size:12px;color:var(--ink3)}.facts dd{margin:0;font:12px var(--mono)}
.now-line{margin:8px 0 0;font-size:13px;color:var(--live)}
.track{list-style:none;margin:14px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px 12px}
.stage{border-top:2px solid var(--ink3);padding-top:6px;min-width:0}
.stage.bad{border-top-color:var(--bad)}.stage.live{border-top-color:var(--live)}
.stage.todo{border-top:2px dashed var(--rule2)}
.stage h4{display:flex;justify-content:space-between;gap:8px;margin:0 0 4px;font-size:12px;font-weight:600;color:var(--ink2)}
.stage h4 small{font:11px var(--mono);white-space:nowrap}
.steps{list-style:none;margin:0;padding:0}
.sum{display:grid;grid-template-columns:9px minmax(0,1fr) auto;column-gap:8px;align-items:baseline;padding:6px 6px 7px;
  border-radius:6px;margin:0 -6px}
.sum .lamp{align-self:center}
details.step>summary:hover{background:var(--hover)}
.step.live>.sum{background:var(--live-bg)}
.step.todo{color:var(--ink3)}
.label{font-weight:600;grid-column:2}.t{grid-column:3;text-align:right;font:12px var(--mono);color:var(--ink2);white-space:nowrap}
.agent{grid-column:2/4;font-size:13px;color:var(--ink2)}
.model,.meta{grid-column:2/4;color:var(--ink3);font-size:11px;overflow-wrap:anywhere}.meta{font-family:var(--mono);color:var(--ink2)}
.meta:empty{display:none}
.note{grid-column:2/4;font-size:12px;color:var(--ink2);overflow-wrap:anywhere}.note:empty{display:none}
.bad>.sum>.note{color:var(--bad)}.live>.sum>.note{color:var(--live)}
.step.todo .agent,.step.todo .model,.step.todo .t{color:var(--ink3)}
details.step>summary .label::after{content:"";display:inline-block;width:5px;height:5px;margin:0 0 2px 7px;
  border:solid var(--ink3);border-width:0 1.5px 1.5px 0;transform:rotate(-45deg);transition:transform .15s}
details.step[open]>summary .label::after{transform:rotate(45deg)}
.chips{grid-column:2/4;display:flex;flex-wrap:wrap;gap:3px;margin-top:4px}
.chip{font:600 11px/1 var(--mono);padding:3px 5px;border-radius:3px;background:var(--ok);color:var(--panel)}
.chip.bad{background:var(--bad)}
.chip.todo{background:none;color:var(--ink3);box-shadow:inset 0 0 0 1px var(--rule2)}
.detail{margin:2px 0 8px 17px;font-size:12px}
.gate-rows,.paths,.events{list-style:none;margin:6px 0;padding:0}
.gate-rows li{display:flex;gap:7px;align-items:baseline;padding:1px 0;overflow-wrap:anywhere}
.gate-rows .lamp{width:7px;height:7px}
.paths code{color:var(--ink2);overflow-wrap:anywhere;font-size:11px}
.events{border-left:1px solid var(--rule);padding-left:8px}
.events li{font:11px/1.5 var(--mono);color:var(--ink2);overflow-wrap:anywhere}.events time{color:var(--ink3)}
.events b{color:var(--ink);font-weight:600}
/* history */
.hist{border-bottom:1px solid var(--rule)}
.hist>summary{display:flex;flex-wrap:wrap;align-items:center;gap:4px 14px;padding:9px 6px;margin:0 -6px;border-radius:6px}
.hist>summary:hover{background:var(--hover)}
.ttl{flex:1 1 260px;min-width:0;overflow-wrap:anywhere}
.out{font-size:12px;font-weight:600;min-width:72px}.hist.bad .out{color:var(--bad)}.hist.ok .out{color:var(--ok)}
.n{font:12px var(--mono);color:var(--ink2);min-width:52px;text-align:right}.when{min-width:96px}
.mini{display:flex;gap:2px}.mini i{width:14px;height:3px;background:var(--ink3);border-radius:1px}
.mini i.bad{background:var(--bad)}.mini i.live{background:var(--live)}.mini i.todo{background:var(--rule2)}
.hist-body{padding:2px 0 14px 23px}.hist-body .reason{font-size:13px}
.empty{color:var(--ink2);margin:0;padding:14px 16px;border:1px dashed var(--rule2);border-radius:8px}
footer{margin-top:28px;font-size:12px;color:var(--ink3)}
@media (max-width:760px){
  main{padding:14px 16px 40px}
  .overview{grid-template-columns:1fr 1fr}.overview>div:nth-child(1){grid-column:1/3}
  .overview>div+div{border-left:0;border-top:1px solid var(--rule)}.overview>div:nth-child(4){border-left:1px solid var(--rule)}
  .facts{margin:0;width:100%}.lane{padding:12px}.hist-body{padding-left:0}
  .when,.mini{display:none}.status{margin:0;width:100%}.hist .n,.out{min-width:0}
}"""


def render(b):
    live = bool(b["live"])
    csp = f"default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-{SCRIPT_HASH}'"
    note = ("Synthetic run for reviewing the design; your journals are untouched." if b.get("demo") else
            "From the run journals. Models come from the current config.json, not the one a past run used.")
    return ("<!doctype html><html lang=en><meta charset=utf-8>"
            "<meta name=viewport content='width=device-width,initial-scale=1'>"
            f'<meta http-equiv="Content-Security-Policy" content="{csp}">'
            + ('<meta http-equiv="refresh" content="5">' if live else "")
            + f"<title>{'Factory board · live' if live else 'Factory board'}</title><style>{CSS}</style>"
            f"<main>{topbar(b)}{overview(b)}{now_section(b)}{waiting(b)}{history(b)}<footer>{note}</footer></main>"
            f"<script>{SCRIPT}</script></html>")
