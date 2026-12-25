"""The control room's page in the specter look (v380): a one-line top bar, a rail of runs and stories, the followed task (its
floor and its trace, board_floor's), then Waiting on you, line health and the folds. board_model's dicts in, one
self-contained page out. Every journal, report and gate value is untrusted: it reaches the page only through esc(), links
only as http(s), and a CSP allows no script but ours; the timeline rides along as JSON, which no CSP runs."""
import base64
import hashlib

import board_journey
import board_prs
from board_floor import STATUS, clock, context, dur, esc, icon, money, n_of, tick, view  # noqa: F401 - board_queue imports clock, esc, icon from here
from board_model import MAX_RUNS, gate_id
from board_story import STAGES
from board_style import CSS, ICONS, S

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


def todo(r):
    """The brief's category and next action, when the journal carries them (orchestrator escalations since #125)."""
    return (f'<div class="do"><span class="hand">Do this</span><p><b>{esc(r["category"])}.</b> {esc(r["action"])}</p></div>'
            if r.get("category") and r.get("action") else "")


def gate_cell(name, st):
    key = {"ok": "done", "bad": "bad", "live": "now"}.get(st, "todo")
    return f'<span class="g" title="{esc(name)}">{icon(key)}<span class="mono">{esc(gate_id(name))}</span></span>'


# --- the rail: runs (live first, today, older folded) and stories; a click follows one (REQ-V380-07) --------------------------

def follow_link(rid, served, inner, cur=False):
    """A served page follows a run by ?run=<id>; the static board.html shows the newest run only, so its rail does not link."""
    attr = ' aria-current="page"' if cur else ""
    return (f'<a class="ri" href="?run={esc(rid)}"{attr}>{inner}</a>' if served else f'<div class="ri"{attr}>{inner}</div>')


def rail_item(r, served, cur):
    inner = (f'<div class="rn">{esc(r["feature"])} · task {esc(r["n"])}</div>'
             f'<div class="rm">{run_chip(r)}<span class="du"{tick(r["live"], r["start"])}>{esc(dur(r["wall"]))}</span></div>')
    return f'<li>{follow_link(r["id"], served, inner, cur)}</li>'


def story_item(s, served):
    """One story: its stage, its spend against the cap, its task runs to follow."""
    keys = [k for k, _ in STAGES]
    stage = dict(STAGES).get(s["stage"], s["stage"])
    state = (chip("bad", "held") if s["held"] else chip("dest", "merged") if s["stage"] == "done" else chip("now", stage) if s["live"]
             else chip("review", stage) if s["stage"] in keys else chip("stopped"))
    tasks = "".join((f'<a href="?run={esc(r["id"])}">task {esc(r["n"])}</a>' if served else f'<span>task {esc(r["n"])}</span>')
                    for r in s["tasks"])
    over = ' <span class="c-bad">over the cap</span>' if s["spent"] > s["cap"] else ""
    return (f'<div class="story"><div class="rn">{esc(s["feature"])} <span class="du">#{esc(s["issue"])}</span></div>'
            f'<div class="rm">{state}<span class="du">{esc(money(s["spent"]))} of {esc(money(s["cap"]))}{over}</span></div>'
            f'<div class="tks">{tasks}</div></div>')


def rail(b, runs, tl, served):
    ids = {r["id"] for r in b["runs_today"]}
    recent, older = [r for r in runs if r["live"] or r["id"] in ids], [r for r in runs if not (r["live"] or r["id"] in ids)]
    cur = tl["id"] if tl else None
    items = lambda rs: "".join(rail_item(r, served, r["id"] == cur) for r in rs)
    hidden = len(b["runs"]) - len(runs)
    opened = " open" if any(r["id"] == cur for r in older) else ""  # the followed run stays in sight
    old = b.get("stories_older") or 0
    return (f'<nav class="rail" id="rail" aria-label="Up next, runs and stories">{b.get("next_rail", "")}<h3>Runs</h3>'
            f'<span class="mono">{esc(n_of(len(b["runs_today"]), "run"))} · {esc(money(b["cost_today"]))} today</span>'
            + (f'<ul>{items(recent)}</ul>' if recent else '<p class="more">No run today.</p>' if runs else '<p class="more">No runs yet.</p>')
            + (f'<details id="older-runs"{opened}><summary>Older runs ({len(older)})</summary><ul>{items(older)}</ul></details>' if older else "")
            + (f'<p class="more">{hidden} older runs not shown</p>' if hidden > 0 else "")
            + (f'<h3>Stories</h3>{"".join(story_item(s, served) for s in b.get("stories") or ())}' if b.get("stories") else "")
            + (f'<p class="more">{old} older {"story" if old == 1 else "stories"} not shown</p>' if old else "")
            + b.get("queue_rail", "") + "</nav>")


# --- Waiting on you and line health, under the followed task --------------------------------------------------------------

def pr_item(p):
    title = f'#{esc(p["number"])} {esc(p["title"])}'
    url = p["url"]
    link = f'<a href="{esc(url)}" rel="noopener noreferrer">{title}</a>' if url.startswith("https://") else title
    old = p.get("stale") and ("as of " + clock(p["fetched"], "%d %b") if p.get("fetched") else "of unknown age")
    said = " · ".join(esc(x) for x in (p["author"], p.get("why"), old) if x)
    return f'<div class="pr{" stale" if p.get("stale") else ""}"><span>{link} <span class="muted">{said}</span></span>{chip("review")}</div>'


def prs_asof(fetched, now):
    """REQ-V400-02: how old the PR list is, and the command that refreshes it."""
    f = list(fetched.values())
    o = min(f) if f and None not in f else None
    when = ("PRs never fetched" if not f else "PRs of unknown age" if o is None
            else f'PRs as of {clock(o, "%H:%M" if now - o < 43200 else "%d %b %H:%M")}' + (" (over a day old)" if now - o > board_prs.STALE_S else ""))
    return f'<p class="mono faint">{when} · refresh with <code>board --refresh-prs</code></p>'


def trail(r):
    """One row per round that ran gates: what the round did and each gate's mark."""
    rows = []
    for s in r["steps"]:
        if s["kind"] == "gates" and s["gates"]:
            said = f'<div>{esc(s["note"])}</div>' if s["note"] else ""
            rows.append(f'<div class="trail"><div><div class="mono faint">round {esc(s["round"] or 0)} · Gates</div>{said}</div>'
                        f'<div class="gates">{"".join(gate_cell(n, st) for n, st in s["gates"])}</div></div>')
    return "".join(rows)


def where_work(work, state):
    """The work dir as the page shows it: home read as ~, else from the state dir; never the machine's own path."""
    p, root = board_journey.fold(str(work)), (state or "").rstrip("/") + "/"
    return p[len(root):] if len(root) > 1 and p.startswith(root) else p


def esc_item(r, served, state=None):
    when = clock(r.get("ended"), "%d %b %H:%M")  # the escalated line's own time: a seat may write lines after it (REQ-V370-08)
    held = " · before the task started" if r.get("prestart") else ""  # REQ-V370-10: resume held it, or it failed first
    name = f'{esc(r["feature"])} · task {esc(r["n"])}{held}'
    name = f'<a href="?run={esc(r["id"])}">{name}</a>' if served and not r.get("prestart") else name
    mark = chip("review", when or None) if held else chip("bad", ("escalated " + when).strip())
    return (f'<article class="esc"><div class="rh"><div><div class="mono faint">{name}</div>'
            f'<h3>{esc(board_journey.fold(str(r["reason"])))}</h3></div>{mark}'
            f'</div>{todo(r)}{trail(r)}<code>{esc(where_work(r["work"], state))}/escalation.md</code></article>')


def waiting(b, served):
    body = "".join(esc_item(r, served, b.get("state")) for r in b["escalations"]) + "".join(map(pr_item, b["prs"])) \
        or '<p class="muted">Nothing is waiting on you.</p>'
    return (f'<section id="waiting" class="panel waiting"><div class="rh"><h2>Waiting on you</h2>'
            f'<span class="mono c-now">{len(b["escalations"]) + len(b["prs"])}</span></div>{body}'
            f'{prs_asof(b.get("prs_fetched") or {}, b["now"])}</section>')


def hrow(key, text, more=""):
    return f'<li>{icon(key)}<div>{text}{more}</div></li>'


def health(sv):
    """Docker, its containers and STOP in a fold; the top bar carries the one-line summary (REQ-V370-05, -07)."""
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
    at = f'health as of {clock(h["at"], "%H:%M:%S")}' if h.get("at") else "health not checked yet"
    return (f'<details class="panel fold health" id="health"><summary>Line health</summary><ul class="hl">{"".join(rows)}</ul>'
            f'<p class="more">{esc(at)}</p></details>')


def top(b, tl):
    """One line: what this is, which task it follows, the line's health, what waits on you, and STOP."""
    sv, waits = b.get("serve"), len(b["escalations"]) + len(b["prs"])
    ctx = context(tl) if tl else "no run yet"
    hb = [f'<span class="asof">{"live" if b["live"] else "idle"} · as of {esc(clock(b["now"], "%H:%M:%S"))}'
          + (" · demo data" if b.get("demo") else "") + "</span>"]
    if sv:
        h, cs = sv["health"], len(sv["health"].get("containers") or [])
        ok = h.get("docker") and not h.get("error")
        hb.append(f'<a href="#health"><i class="dot{"" if ok else " bad"}"></i>Docker{"" if h.get("docker") else " unreachable"} · '
                  f'{n_of(cs, "container")}</a><span>STOP {"on" if sv["stop"] else "off"}</span>')
    hb.append('<a class="rj" href="#rail">Runs</a>')  # the rail drops under the floor below 1100 px
    hb.append('<button type="button" class="btn specter-theme">theme</button>')  # S.THEME_JS labels it, and again after a swap
    hb.append(f'<a class="wl" href="#waiting">Waiting on you · {waits}</a>' if waits else '<span>Nothing waits on you</span>')
    if sv:
        act, label = ("go", "Clear STOP") if sv["stop"] else ("stop", "Stop the line")
        hb.append(f'<form method="post" action="/{act}"><input type="hidden" name="token" value="{esc(sv["token"])}">'
                  f'<button type="submit" class="btn{"" if sv["stop"] else " danger"}">{label}</button></form>')
    return f'<header class="top"><h1>Control room</h1><p class="ctx">{ctx}</p><div class="hb">{"".join(hb)}</div></header>'


EXPLAIN = ('<details class="panel fold explain" id="explain"><summary>How to read this page</summary><dl>'
           '<dt>The floor</dt><dd>One task, left to right: the story picks it and specs it, the run builds it, then it merges into '
           'the story. The ghost sits on the station working now. A red check sends the work back to Build; the loop counts those '
           'fix rounds. A story station reads <b>not organizer-driven</b> when no story lane started the task.</dd>'
           "<dt>The trace</dt><dd>The run's stations on its real clock: a bar is the time a station took, a tick is one tool "
           'call. Drag the line or press play to replay the run; the station under the line opens with its calls and what it made. '
           'While the run is live the line follows it, until you drag it.</dd>'
           "<dt>The rail</dt><dd>Today's runs and the stories; click one to follow it.</dd>"
           '{queue}<dt>Marks</dt><dd class="marks">{marks}</dd>'
           '<dt>When you act</dt><dd>Only on <a href="#waiting">Waiting on you</a>: a run that stopped and asks you, or a pull '
           'request to review. <b>Stop the line</b> halts every run at its next step; <b>Clear STOP</b> lets them go on.</dd>'
           '</dl></details>')

QUEUE = ('<dt>Project board</dt><dd>The line at the rail\'s foot: the GitHub Project that <code>queue</code> in config.json names, '
         'your plan. Its number counts the items not Done, as of the last <code>board --refresh-queue</code>. '
         'The factory takes no work from it: the organizer picks only issues labelled <code>specter:pick</code>.</dd>')  # REQ-V370-09

HEAD_JS = "document.documentElement.className='js';"
SCRIPT = """(function(){var d=document,K='cr:'+location.pathname+location.search,st={};
try{st=JSON.parse(sessionStorage.getItem(K)||'{}')||{};}catch(e){}
function save(){try{st.y=scrollY;sessionStorage.setItem(K,JSON.stringify(st));}catch(e){}}
function det(){var o=st.det||{};for(var k in o){var x=d.getElementById(k);if(x&&x.tagName==='DETAILS')x.open=o[k];}}
d.addEventListener('toggle',function(e){var x=e.target;if(x.id&&x.tagName==='DETAILS'){st.det=st.det||{};st.det[x.id]=x.open;save();}},true);
function fmt(s){return s<10?s.toFixed(1)+'s':s<60?(s|0)+'s':
s<3600?((s/60)|0)+'m '+('0'+((s|0)%60)).slice(-2)+'s':((s/3600)|0)+'h '+('0'+(((s%3600)/60)|0)).slice(-2)+'m';}
var O=0;function sync(b){var v=+b.getAttribute('data-now');O=v?v-Date.now()/1000:0;}// the page's clock: its render time, then real seconds (#853)
function now(){return Date.now()/1000+O;}
function tick(){var n=now();d.querySelectorAll('[data-start]').forEach(function(e){e.textContent=fmt(Math.max(n-e.getAttribute('data-start'),0));});}
var T=null,t=0,P=null,drag=false;
function p2(n){return('0'+n).slice(-2);}
function tail(p){if(p.length<=60||p.indexOf('/')<0||p.indexOf(' ')>=0)return p;var a=p.split('/'),o='';
while(a.length&&a[a.length-1].length+o.length+1<=58)o=a.pop()+(o?'/'+o:'');return '…/'+(o||p.slice(-58));}
function clk(x){var z=new Date((T.t0+x)*1000);return p2(z.getHours())+':'+p2(z.getMinutes())+':'+p2(z.getSeconds());}
function E(){return T.live?Math.max(now()-T.t0,T.T):T.T;}
function at(o,x){return o.s==null||x<o.s?'todo':o.e==null||x<o.e?'now':o.f;}
function cur(x){var a=null,b=null;T.steps.forEach(function(o,i){if(o.s!=null&&o.s<=x){b=i;if(at(o,x)==='now')a=i;}});return a!=null?a:b;}
function stn(k,x,e){var l=null,du=0,c=0,cn=0;T.steps.forEach(function(o){if(o.k===k&&o.s!=null&&o.s<=x){l=o;du+=Math.min(o.e==null?e:o.e,x)-o.s;
if(o.e!=null&&o.e<=x&&o.c!=null){c+=o.c;cn=1;}}});if(!l)return['todo',''];var s=at(l,x);
return[s,fmt(Math.max(du,0))+(s==='now'?' so far':'')+(cn?'\\n$'+c.toFixed(2):'')];}
function mark(el,s,q){['done','bad','now','todo'].forEach(function(c){el.classList.toggle(c,c===s);});
var u=el.querySelector(q);if(u)u.setAttribute('href','#i-'+s);}
function draw(){if(!T)return;var e=E(),x=Math.min(t,e),sel=st.sel!=null&&T.steps[st.sel]?st.sel:cur(x),n=0;
d.querySelectorAll('#floor .st').forEach(function(li){var z=li.getAttribute('data-z'),s;
if(z==='run'){var r=stn(li.getAttribute('data-k'),x,e);s=r[0];li.querySelector('.mt').textContent=r[1];}
else s=z==='after'&&x<e-0.5?'todo':li.getAttribute('data-f');
mark(li,s,'.star use');if(s==='now')li.setAttribute('aria-current','step');else li.removeAttribute('aria-current');});
T.steps.forEach(function(o){if(o.k==='build'&&o.r>0&&o.s!=null&&o.s<=x)n++;});
var L=d.getElementById('loop');if(L){L.classList.toggle('hot',n>0);L.firstChild.textContent='a red check goes back to Build · '+n+' fix round'+(n===1?'':'s');}
d.querySelectorAll('#trace .row').forEach(function(r){var k=r.getAttribute('data-k'),v=stn(k,x,e),rs=r.querySelector('.rs');mark(r,v[0],'.rl use');
if(rs){var m=rs.getAttribute('data-m'),n=0;T.steps.forEach(function(o){if(o.k===k)o.calls.forEach(function(c){if(c[0]<=x&&o.s!=null&&o.s<=x)n++;});});
rs.textContent=[v[1].replace('\\n',' · '),
v[0]==='now'?(n?'working · '+n+' tool call'+(n===1?'':'s'):'running'):v[0]==='todo'?'':m].filter(Boolean).join(' · ');}
r.classList.toggle('sel',sel!=null&&T.steps[sel].k===k);});
d.querySelectorAll('#trace .bar').forEach(function(b){var i=+b.getAttribute('data-i'),o=T.steps[i],on=o.s!=null&&o.s<=x;b.hidden=!on;
if(on){b.style.width=Math.max((Math.min(o.e==null?e:o.e,x)-o.s)/T.D*100,0)+'%';b.className='bar '+at(o,x)+(i===sel?' on':'');}});
d.querySelectorAll('#trace .tk').forEach(function(i){i.hidden=+i.getAttribute('data-t')>x;});
var R=d.querySelector('#trace .rows');if(R)R.style.setProperty('--x',x/T.D);
var ph=d.getElementById('ph');if(ph){ph.max=Math.floor(T.D);ph.value=Math.round(x);}
d.querySelectorAll('.oc').forEach(function(p){p.hidden=x<e-1;});var A=d.getElementById('at');if(A)A.textContent=clk(x)+(x>=e-1?(T.live?' · live':' · '+T.o):'');
var L=d.querySelector('[data-a="live"]');if(L)L.hidden=!T.live||st.follow!==false;
var D=d.getElementById('det');if(!D||sel==null)return;var o=T.steps[sel],s=at(o,x),row=d.querySelector('#trace .row[data-k="'+o.k+'"]');
if(row&&row.nextElementSibling!==D)row.after(D);
D.querySelectorAll('.pd').forEach(function(p){p.hidden=+p.getAttribute('data-i')!==sel;});
var pd=D.querySelector('.pd[data-i="'+sel+'"]');if(pd){var du=pd.querySelector('[data-du]');
if(du&&o.s!=null){du.firstChild.textContent=s==='now'?'running':'took';
du.lastChild.textContent=fmt(Math.max(Math.min(o.e==null?e:o.e,x)-o.s,0))+(s==='now'?' so far':'');}
var m=pd.querySelector('.made');if(m)m.hidden=s==='now'||s==='todo';var c=pd.querySelector('[data-cost]');if(c)c.hidden=o.c!=null&&s==='now';}
var cs=o.calls.filter(function(c){return c[0]<=x;}),ol=d.getElementById('calls'),key=sel+':'+cs.length+':'+s;
if(ol&&ol.getAttribute('data-key')!==key){ol.setAttribute('data-key',key);ol.replaceChildren.apply(ol,cs.map(function(c,j){
var li=d.createElement('li'),b=d.createElement('b'),cd=d.createElement('code'),sp=d.createElement('span');
b.textContent=c[2];cd.textContent=tail(c[3]);cd.title=c[3];
sp.className='mono';sp.textContent=clk(c[0]);li.append(b,cd,sp);if(s==='now'&&j===cs.length-1&&(c[1]==null||c[0]+c[1]>x))li.className='live';return li;}));
fit(ol);var nc=pd&&pd.querySelector('[data-nc] dd');if(nc)nc.textContent=cs.length;}
var H=d.getElementById('calls-h');if(H)H.textContent=cs.length?
(s==='now'?'calls so far':'its tool calls'):s==='todo'?'not started yet':o.w?'a script: no agent calls':'no tool calls yet';}
function fit(ol){ol.style.maxHeight='';var M=parseFloat(getComputedStyle(ol).maxHeight)||300,h=0,li=ol.lastElementChild;
while(li&&h+li.getBoundingClientRect().height<=M){h+=li.getBoundingClientRect().height;li=li.previousElementSibling;}if(li&&h)ol.style.maxHeight=h+'px';
ol.scrollTop=ol.scrollHeight;}// whole rows, the newest at the bottom
function go(x,user){var e=E();t=Math.max(0,Math.min(x,e));if(user){st.follow=t>=e-1;st.sel=null;}st.at=t;draw();save();}
function bounds(){var b=[0,E()];T.steps.forEach(function(o){if(o.s!=null)b.push(o.s);if(o.e!=null)b.push(o.e);});return b;}
function pick(k){var b=null,f=null;T.steps.forEach(function(o,i){if(o.k===k){if(f==null)f=i;if(o.s!=null&&o.s<=t)b=i;}});return b!=null?b:f;}
function setPlay(on){var b=d.querySelector('[data-a="play"]');if(b){b.setAttribute('aria-label',on?'Pause':'Play the run');
var u=b.querySelector('use');if(u)u.setAttribute('href',on?'#i-pause':'#i-play');}}
function stop(){if(P){clearInterval(P);P=null;setPlay(false);}}
function play(){if(t>=E()-1)t=0;st.follow=false;st.sel=null;setPlay(true);P=setInterval(function(){go(t+Math.max(T.D/600,0.25),false);
if(t>=E()-0.01){stop();st.follow=true;save();}},50);}
function init(){var j=d.getElementById('tl');T=j?JSON.parse(j.textContent):null;if(!T)return;
if(st.run!==T.id){st.run=T.id;st.follow=true;st.sel=null;st.at=null;}t=st.follow!==false||st.at==null?E():Math.min(st.at,E());setPlay(!!P);draw();}
d.addEventListener('input',function(e){if(e.target.id==='ph'&&T){stop();go(+e.target.value,true);}});
d.addEventListener('click',function(e){if(!T)return;var a=e.target.closest('[data-a]');if(a){var w=a.getAttribute('data-a');
if(w==='play'){if(P)stop();else play();return;}
if(w==='live'){stop();go(E(),true);return;}stop();var b=bounds(),x=t;
go(w==='prev'?Math.max.apply(null,b.filter(function(v){return v<x-0.5;}).concat([0])):
Math.min.apply(null,b.filter(function(v){return v>x+0.5;}).concat([E()])),true);return;}
var s=e.target.closest('#floor .sb,#trace .rl,#trace .bar');if(!s)return;
var i=s.classList.contains('bar')?+s.getAttribute('data-i'):pick(s.closest('[data-k]').getAttribute('data-k'));if(i!=null){st.sel=i;draw();save();}});
function fromX(cx){var tr=d.querySelector('#trace .tr');if(!tr)return;var r=tr.getBoundingClientRect();go((cx-r.left)/r.width*T.D,true);}
d.addEventListener('pointerdown',function(e){if(T&&e.target.closest('#trace .tr')){drag=true;stop();fromX(e.clientX);}});
d.addEventListener('pointermove',function(e){if(drag)fromX(e.clientX);});
addEventListener('pointerup',function(){drag=false;});
addEventListener('pagehide',save);
sync(d.body);det();init();tick();if(st.y)scrollTo(0,st.y);
var F=0;function fin(){F=0;}// a live run past its drawn span: fetch the page now, its scale grows with the run (#857)
setInterval(function(){tick();if(T&&T.live){if(V&&!F&&!drag&&E()>T.D-2){F=1;load().then(fin,fin);}
if(st.follow!==false&&!P&&!drag)t=E();draw();}},1000);
var V=d.body.getAttribute('data-v');
function swap(h){var n=new DOMParser().parseFromString(h,'text/html'),w=n.querySelector('.wrap'),o=d.querySelector('.wrap');if(!w||!o)return;
V=n.body.getAttribute('data-v');sync(n.body);d.title=n.title;var y=scrollY;o.replaceWith(d.adoptNode(w));det();init();scrollTo(0,y);tick();}
function load(){return fetch(location.pathname+location.search,{cache:'no-store'})
.then(function(r){return r.ok?r.text():'';}).then(function(h){if(h)swap(h);});}
function poll(){fetch('/v',{cache:'no-store'}).then(function(r){if(!r.ok)throw r;return r.text();}).then(function(v){d.body.classList.remove('off');
if(v!==V&&!drag)return load();})
.catch(function(){d.body.classList.add('off');});}
if(V)setInterval(poll,2000);})();"""
CSP_HASHES = " ".join(f"'sha256-{base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()}'" for s in (HEAD_JS, S.THEME_JS, SCRIPT))


def csp(served=False):
    """The page's policy; the served page also fetches its own /v and / and posts its STOP form to itself."""
    return (f"default-src 'none'; style-src 'unsafe-inline'; font-src data:; script-src {CSP_HASHES}"
            + ("; connect-src 'self'; form-action 'self'; base-uri 'none'" if served else ""))


def followed(b, runs):
    """b["follow"] when board.model chose it; else the live run, or the newest, without its files (no state dir here)."""
    if "follow" in b:
        return b["follow"]
    r = next((r for r in runs if r["live"]), None) or (runs[0] if runs else None)
    return board_journey.follow({**r, "models": r["models"] or b.get("models") or {}}, None, b.get("lanes") or b.get("stories") or ()) if r else None


def render(b):
    live, sv = bool(b["live"]), b.get("serve")
    runs = ([r for r in b["runs"] if r["live"]] + [r for r in b["runs"] if not r["live"]])[:MAX_RUNS]
    tl = followed(b, runs)
    quiet = {w["id"] for w in (sv["watch"] if sv else ()) if w["quiet"]}
    if tl:
        main = (f'<div class="followed" data-outcome="{esc(tl["outcome"])}" data-rounds="{esc(tl["rounds"])}" data-cost="{tl["cost"]:.2f}">'
                f'{view(tl)}</div>' + ('<p class="oc c-bad">quiet: no journal line or agent output for 10 minutes</p>' if tl["id"] in quiet else ""))
    else:
        main = ('<div class="empty">No runs yet. Start one with <code>python3 orchestrator/specter_run.py task &lt;feature&gt; &lt;n&gt; '
                '--sandbox &lt;dir&gt;</code>; it shows here as it runs.</div>')
    queue = b.get("queue_pane", "")  # board_queue.parts(): empty without a queue key in config.json
    note = ("Synthetic runs for reviewing the design; your journals are untouched." if b.get("demo") else
            f"Cost per agent is exact once it ends; a running agent shows its tokens. Run {esc(tl['id'])}." if tl else "")
    data_v = (f' data-v="{esc(sv["v"])}"' if sv else "") + f' data-now="{b["now"]:.0f}"'  # SCRIPT polls only a versioned page; data-now: #853
    explain = EXPLAIN.replace("{marks}", "".join(chip(k) for k in LEGEND)).replace("{queue}", QUEUE if b.get("queue_rail") else "")
    return ("<!doctype html><html lang=en><head><meta charset=utf-8>"
            "<meta name=viewport content='width=device-width,initial-scale=1'><meta name=color-scheme content='dark light'>"
            f'<meta http-equiv="Content-Security-Policy" content="{csp(bool(sv))}">'
            + ("" if sv else f'<meta http-equiv="refresh" content="{5 if live else 15}">')  # the served page swaps itself in place
            + f"<title>{'Control room · live' if live else 'Control room'}</title><style>{CSS}</style>"
            f'<script>{HEAD_JS}</script>{S.theme_script()}</head><body{data_v}>{ICONS}'
            f'<div class="wrap">{top(b, tl)}<div class="cr">{rail(b, runs, tl, bool(sv))}'
            f'<main class="stack">{main}{waiting(b, bool(sv))}{health(sv) if sv else ""}'
            + (f'<details class="panel fold" id="queue-fold"><summary>Project board</summary>{queue}</details>' if queue else "")
            + f'{explain}<p class="more">{note}</p></main></div></div><script>{SCRIPT}</script></body></html>')
