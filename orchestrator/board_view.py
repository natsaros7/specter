"""The control room's page in the specter look: a one-line top bar and one of three pages under it (v470): the stories
(board_home), one story (board_lane), or one run (its floor and its trace, board_floor's); then line health and the folds.
The static board.html shows the stories and the followed run. board_model's dicts in, one self-contained page
out. Every journal, report and gate value is untrusted: it reaches the page only through esc(), links only as http(s), and
a CSP allows no script but ours; the timeline rides along as JSON, which no CSP runs."""
import base64
import hashlib

import board_home
import board_journey
import board_lane
from board_floor import clock, context, esc, icon, money, n_of, view
from board_style import CSS, ICONS, S

chip = S.chip
LEGEND = ("done", "bad", "now", "todo", "dest")


def hrow(key, text, more=""):
    return f'<li>{icon(key)}<div>{text}{more}</div></li>'


def health(sv):
    """Docker, its containers and STOP in a fold; the top bar carries the one-line summary (REQ-V370-05, -07)."""
    h, rows = sv["health"], []
    at = f' <span class="faint">at {esc(h["endpoint"])}</span>' if h.get("endpoint") else ""  # the one the server's environment names
    rows.append(hrow("done", f'Docker {esc(h["docker"])} answers{at}') if h.get("docker")
                else hrow("bad", f'Docker unreachable{at}: {esc(h.get("error") or "no answer")}'))
    cs = h.get("containers") or []
    named = h.get("containers") is not None  # None: a page of one repository can't say whose a container is
    boxes = "".join(f'<li><code>{esc(c[0])}</code> <span class="faint">{esc(c[1])} · {esc(c[2])}</span></li>' for c in cs)
    if named:
        rows.append(hrow("now" if cs else "todo", f'{n_of(len(cs), "container")} running', f"<ul>{boxes}</ul>" if cs else ""))
    if h.get("docker") and h.get("error"):  # docker answered, docker ps did not: the count above may be short
        rows.append(hrow("bad", f'docker ps failed: {esc(h["error"])}'))
    rows.append(hrow("bad", "STOP is on: every run halts at its next agent call or platform write.") if sv["stop"]
                else hrow("done", "STOP is off: runs go on."))
    at = f'health as of {clock(h["at"], "%H:%M:%S")}' if h.get("at") else "health not checked yet"
    return (f'<details class="panel fold health" id="health"><summary>Line health</summary><ul class="hl">{"".join(rows)}</ul>'
            f'<p class="more">{esc(at)}</p></details>')


def place(b, tl):
    """The top bar's words for the page: the story, the run, or the repositories the stories are of."""
    if b.get("lane"):
        s = b["lane"]
        repo = esc(s["repo"].split("/")[-1]) + " · " if s["repo"] else ""
        return f'{repo}story <b>#{esc(s["issue"])}</b>'
    if tl:
        return context(tl)
    return esc(" · ".join(sorted({s["repo"].split("/")[-1] for s in b["stories"] if s["repo"]}))) or ("" if b["runs"] or b["lanes"] else "no run yet")


def top(b, tl):
    """One line: what this page is of, the day's cost, the line's health, what waits on you, and STOP."""
    sv, waits = b.get("serve"), b["waits"]
    hb = [f'<span class="asof">{"live" if b["live"] or any(s["live"] for s in b["lanes"]) else "idle"} · as of {esc(clock(b["now"], "%H:%M:%S"))}'
          f' · {esc(money(b["cost_today"]))} today' + (" · demo data" if b.get("demo") else "") + "</span>"]
    if sv:
        h, cs = sv["health"], sv["health"].get("containers")
        ok = h.get("docker") and not h.get("error")
        hb.append(f'<a href="/#health"><i class="dot{"" if ok else " bad"}"></i>Docker{"" if h.get("docker") else " unreachable"}'
                  f'{"" if cs is None else " · " + n_of(len(cs), "container")}</a><span>STOP {"on" if sv["stop"] else "off"}</span>')
    hb.append('<button type="button" class="btn specter-theme">theme</button>')  # S.THEME_JS labels it, and again after a swap
    hb.append(f'<a class="wl" href="{"/" if sv else ""}#waiting">Waiting on you · {waits}</a>' if waits else '<span>Nothing waits on you</span>')
    if sv:
        act, label = ("go", "Clear STOP") if sv["stop"] else ("stop", "Stop the line")
        hb.append(f'<form method="post" action="/{act}"><input type="hidden" name="token" value="{esc(sv["token"])}">'
                  f'<button type="submit" class="btn{"" if sv["stop"] else " danger"}">{label}</button></form>')
    name = '<a href="/">Control room</a>' if sv and (b.get("lane") or tl) else "Control room"
    return f'<header class="top"><h1>{name}</h1><p class="ctx">{place(b, tl)}</p><div class="hb">{"".join(hb)}</div></header>'


EXPLAIN = ('<details class="panel fold explain" id="explain"><summary>How to read this page</summary><dl>'
           '<dt>The stories</dt><dd>A story is one issue on its way to your merge: the Planner writes its spec, you approve it, its tasks are '
           'built one by one, the checks run on all of them, and you merge it. The ghost sits on the station working now. '
           'Open a story for the time and the cost of each station, and its tasks.</dd>'
           "<dt>A task's bars</dt><dd>Its steps on its own clock. A second Build bar is a fix round after a red check. "
           '<b>Tool calls and replay</b> opens the run.</dd>'
           '<dt>The floor</dt><dd>One task, left to right: the story picks it and specs it, the run builds it, then it merges into '
           'the story. The ghost sits on the station working now. A red check sends the work back to Build; the loop counts those '
           'fix rounds. A story station reads <b>not organizer-driven</b> when no story lane started the task.</dd>'
           "<dt>The trace</dt><dd>The run's stations on its real clock: a bar is the time a station took, a tick is one tool "
           'call. Drag the line or press play to replay the run; the station under the line opens with its calls and what it made. '
           'While the run is live the line follows it, until you drag it.</dd>'
           '{queue}<dt>Marks</dt><dd class="marks">{marks}</dd>'
           '<dt>When you act</dt><dd>Only on <b>Waiting on you</b>: a spec to approve, a story to merge, a task that stopped and asks '
           'you, or a pull request to review. <b>Stop the line</b> halts every run at its next step; <b>Clear STOP</b> lets them go on.</dd>'
           '</dl></details>')

QUEUE = ('<dt>Project board</dt><dd>The GitHub Project that <code>queue</code> in config.json names, '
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
function lane(){var f=d.getElementById('lane');if(!f)return;var k=st.stn||f.getAttribute('data-at');
// a story's open station: the one clicked, kept through a swap
f.querySelectorAll('[data-s]').forEach(function(b){b.setAttribute('aria-pressed',b.getAttribute('data-s')===k);});
d.querySelectorAll('.pane').forEach(function(p){p.hidden=p.getAttribute('data-p')!==k;});}
d.addEventListener('click',function(e){var b=e.target.closest('#lane [data-s]');if(b){st.stn=b.getAttribute('data-s');lane();save();}});
sync(d.body);det();lane();init();tick();if(st.y)scrollTo(0,st.y);
var F=0;function fin(){F=0;}// a live run past its drawn span: fetch the page now, its scale grows with the run (#857)
setInterval(function(){tick();if(T&&T.live){if(V&&!F&&!drag&&E()>T.D-2){F=1;load().then(fin,fin);}
if(st.follow!==false&&!P&&!drag)t=E();draw();}},1000);
var V=d.body.getAttribute('data-v');
function swap(h){var n=new DOMParser().parseFromString(h,'text/html'),w=n.querySelector('.wrap'),o=d.querySelector('.wrap');if(!w||!o)return;
V=n.body.getAttribute('data-v');sync(n.body);d.title=n.title;var y=scrollY;o.replaceWith(d.adoptNode(w));det();lane();init();scrollTo(0,y);tick();}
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


def run_block(b, tl, quiet):
    return (f'<div class="followed" data-outcome="{esc(tl["outcome"])}" data-rounds="{esc(tl["rounds"])}" data-cost="{tl["cost"]:.2f}">'
            f'{view(tl)}</div>' + ('<p class="oc c-bad">quiet: no journal line or agent output for 10 minutes</p>' if tl["id"] in quiet else ""))


def back(b, tl):
    """REQ-V470-04: the way from a run back to its story, and to the story's other tasks; to the stories when it has none."""
    s = next((s for s in b["lanes"] if any(r["id"] == tl["id"] for r in s["tasks"])), None)
    if s is None:
        return '<p class="back"><a href="/">All stories</a></p>'
    to = board_lane.href(s)
    name = f'Story #{esc(s["issue"])}: {board_lane.title(s)}'
    more = "".join(f' <a href="/?run={esc(r["id"])}">task {esc(r["n"])}</a>' for r in reversed(s["tasks"]) if r["id"] != tl["id"])
    name = f'<a href="{esc(to)}">{name}</a>' if to else name
    more = f'<span class="muted">its other tasks:{more}</span>' if more else ""
    return f'<p class="back">{name}{more}</p>'


HINT = ('<div class="empty">No runs yet. Start one with <code>python3 orchestrator/specter_run.py task &lt;feature&gt; &lt;n&gt; '
        '--sandbox &lt;dir&gt;</code>; it shows here as it runs.</div>')


def body(b, tl):
    """The page under the top bar: b["lane"] is one story, b["run"] a run asked for; else the stories, and on the static page the
    followed run under them."""
    sv, queue = b.get("serve"), b.get("queue_pane", "")  # board_queue.parts(): empty without a queue key in config.json
    quiet = {w["id"] for w in (sv["watch"] if sv else ()) if w["quiet"]}
    if b.get("lane"):
        return board_lane.page(b["lane"], b.get("timelines") or (), b["now"], bool(sv), lambda r: board_home.esc_item(r, bool(sv), b.get("state")))
    if sv and tl:
        loose = any(r["id"] == tl["id"] for r in b["loose"])
        return back(b, tl) + run_block(b, tl, quiet) + (board_home.runs(b, tl["id"], True) if loose else "")
    b = {**b, "repos": len({s["repo"] for s in b["stories"]})}
    explain = EXPLAIN.replace("{marks}", "".join(chip(k) for k in LEGEND)).replace("{queue}", QUEUE if queue else "")
    return ((board_home.stories(b, bool(sv), quiet) if b["runs"] or b["lanes"] or b["waits"] else HINT + board_home.stories(b, bool(sv)))
            + (run_block(b, tl, quiet) if tl else "") + board_home.folds(b, tl["id"] if tl else None, bool(sv), quiet) + (health(sv) if sv else "")
            + (f'<details class="panel fold" id="queue-fold"><summary>'
               f'Project board ({n_of(b.get("queue_open") or 0, "open item")})</summary>{queue}</details>' if queue else "")
            + explain)


def render(b):
    live, sv = bool(b["live"]), b.get("serve")
    tl = None if b.get("lane") or sv and not b.get("run") else followed(b, [r for r in b["runs"] if r["live"]] + [r for r in b["runs"] if not r["live"]])
    note = ("Synthetic runs for reviewing the design; your journals are untouched." if b.get("demo") else
            f"Cost per agent is exact once it ends; a running agent shows its tokens. Run {esc(tl['id'])}." if tl else "")
    data_v = (f' data-v="{esc(sv["v"])}"' if sv else "") + f' data-now="{b["now"]:.0f}"'  # SCRIPT polls only a versioned page; data-now: #853
    return ("<!doctype html><html lang=en><head><meta charset=utf-8>"
            "<meta name=viewport content='width=device-width,initial-scale=1'><meta name=color-scheme content='dark light'>"
            f'<meta http-equiv="Content-Security-Policy" content="{csp(bool(sv))}">'
            + ("" if sv else f'<meta http-equiv="refresh" content="{5 if live else 15}">')  # the served page swaps itself in place
            + f"<title>{'Control room · live' if live else 'Control room'}</title><style>{CSS}</style>"
            f'<script>{HEAD_JS}</script>{S.theme_script()}</head><body{data_v}>{ICONS}'
            f'<div class="wrap">{top(b, tl)}<main class="stack">{body(b, tl)}<p class="more">{note}</p></main></div><script>{SCRIPT}</script></body></html>')
