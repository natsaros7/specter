"""The board's look: the module's tokens and font plus the gallery board page's rules, and the icon sprite drawn from the module's
glyphs. One specter_style.py serves the board and every other surface, loaded by path (kit/scripts is not a package). If it does
not load, importing this raises; Journal.write already swallows board errors, so a run never fails on the page."""
import importlib.util
from pathlib import Path

_PATH = Path(__file__).resolve().parent.parent / "kit" / "scripts" / "specter_style.py"
_spec = importlib.util.spec_from_file_location("specter_style_for_board", _PATH)
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)

STATE_CSS = "".join(f".c-{k}{{color:var(--{v[2]})}}" for k, v in S.STATES.items())  # one colour class per table key
STATE_ICONS = ("done", "bad", "now", "todo", "dest", "review", "stopped")  # the sprite's state symbols, from glyph()
LINE_ICONS = {  # not states: line icons in currentColor
    "x": '<path d="M4 4l8 8m0-8l-8 8" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>',
    "pr": '<g fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">'
          '<circle cx="4" cy="3.5" r="1.6"/><circle cx="4" cy="12.5" r="1.6"/><circle cx="12" cy="12.5" r="1.6"/>'
          '<path d="M4 5.1v5.8M12 10.9V6.5a2 2 0 0 0-2-2H7.6M9.2 2.9 7.6 4.5l1.6 1.6"/></g>',
    "prev": '<path d="M3 2v12M13 2 5 8l8 6z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"/>',
    "play": '<path d="M4 2l10 6-10 6z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>',
    "pause": '<path d="M5 2.5v11M11 2.5v11" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
    "next": '<path d="M13 2v12M3 2l8 6-8 6z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"/>',
}
GHOST = (f'<symbol id="i-ghost" viewBox="-13 -16 26 34"><path d="{S.GHOST}" fill="var(--ghost)"/>'  # the ghost marks the open station
         '<circle cx="-4" cy="-2" r="1.8" fill="var(--sky)"/><circle cx="4" cy="-2" r="1.8" fill="var(--sky)"/></symbol>')
ICONS = ('<svg width="0" height="0" style="position:absolute" aria-hidden="true">'
         + "".join(f'<symbol id="i-{k}" viewBox="-9 -9 18 18">{S.glyph(k)}</symbol>' for k in STATE_ICONS)
         + "".join(f'<symbol id="i-{k}" viewBox="0 0 16 16">{v}</symbol>' for k, v in LINE_ICONS.items()) + GHOST + "</svg>")

BOARD_CSS = """
*{box-sizing:border-box}[hidden]{display:none!important}
html{background:var(--sky);color-scheme:dark light}
body{margin:0;background:var(--sky);color:var(--ink);font:14.5px/1.5 var(--sans);font-variant-numeric:tabular-nums}
a{color:var(--ink);text-underline-offset:3px;text-decoration-color:var(--faint)}
:focus-visible{outline:2px solid var(--focus);outline-offset:2px;border-radius:6px}
h1,h2,h3,h4,p{margin:0}
code{font:12.5px var(--mono);overflow-wrap:anywhere}
.hand{font-family:var(--hand)}.mono{font:12.5px var(--mono);overflow-wrap:anywhere}
.muted{color:var(--muted)}.faint{color:var(--faint)}
.chip{display:inline-flex;align-items:center;gap:6px;font:12.5px/1.3 var(--mono);color:var(--muted);min-width:0;overflow-wrap:anywhere}
.chip svg{flex:none;overflow:visible}
""" + STATE_CSS + """
.ic{width:16px;height:16px;flex:none;overflow:visible}
.wrap{max-width:1480px;margin:0 auto;padding:0 28px 64px}
.top{display:flex;align-items:center;gap:6px 18px;flex-wrap:wrap;padding:14px 0 13px;border-bottom:1px solid var(--line)}
.top h1{font:400 26px/1.2 var(--serif);white-space:nowrap}
.ctx{flex:1 1 300px;min-width:0;color:var(--muted);overflow-wrap:anywhere}.ctx b{color:var(--ink);font-weight:600}
.hb{display:flex;align-items:center;gap:6px 16px;flex-wrap:wrap;font-size:12.5px;color:var(--muted)}
.hb a{color:var(--muted)}.hb .wl{color:var(--now);font-weight:600}.hb .asof{color:var(--faint);font-family:var(--mono)}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px;background:var(--done)}.dot.bad{background:var(--bad)}
.btn{font:600 13px var(--sans);border:1px solid var(--line);border-radius:8px;padding:5px 12px;background:var(--sky-3);color:var(--ink);cursor:pointer}
.btn.danger{border-color:var(--bad);color:var(--bad);background:none}
body.off .top .asof::after{content:" · control room unreachable";color:var(--bad)}
.top h1 a{text-decoration:none}
.stack{margin-top:20px;display:grid;grid-template-columns:minmax(0,1fr);gap:18px;min-width:0}
.panel{background:var(--sky-2);border:1px solid var(--line);border-radius:var(--radius);padding:16px 20px;min-width:0}
.rail{font-size:13px;min-width:0;margin-top:10px}
.rail h3{font:600 12px var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--faint);margin:14px 0 6px}
.rail h3+.mono{display:block;color:var(--faint);margin:-4px 0 6px;font-size:11.5px}
.rail ul{list-style:none;margin:0 0 14px;padding:0}
.ri{display:block;padding:7px 8px;border-radius:8px;text-decoration:none;color:var(--ink)}
a.ri:hover,.ri[aria-current]{background:var(--sky-3)}.ri[aria-current]{box-shadow:inset 3px 0 0 var(--now)}
.rn{font-weight:600;overflow-wrap:anywhere}.rm{display:flex;justify-content:space-between;gap:4px 8px;flex-wrap:wrap;align-items:center}
.du{font:11.5px var(--mono);color:var(--faint);white-space:nowrap}
.rail details{margin:0 0 14px}.rail summary,.fold>summary{cursor:pointer;color:var(--muted);font-weight:600}
.sec{display:grid;grid-template-columns:minmax(0,1fr);gap:10px;margin-bottom:10px}.sec h2,.shead h2{font:400 20px/1.3 var(--serif)}
.card,.shead{display:grid;grid-template-columns:minmax(0,1fr);gap:8px}.card.asks{border-color:var(--now)}
.card h3{font-size:16px;line-height:1.4;overflow-wrap:anywhere}.card .do,.shead .do{margin:0}.foot{display:flex;flex-wrap:wrap;gap:6px 18px;align-items:center}
.shead h2{font-size:26px;overflow-wrap:anywhere}.shead p:empty{display:none}.back{display:flex;flex-wrap:wrap;gap:4px 18px}
a.btn{text-decoration:none;display:inline-block}
.sf .star{margin-bottom:8px}.sf .st+.st::before{z-index:1;pointer-events:none}.sf div.sb{cursor:default}.sf div.sb:hover{background:none}
.sf .st .who{min-height:0;margin-top:2px}.sf .md,.sf .md i{display:inline!important}.sf .who,.sf .mt{font-size:12px}
.sf .st.review .sn{color:var(--review)}.sf .st.now .sn{color:var(--now)}
.sf .sb[aria-pressed=true]{background:var(--sky-3);box-shadow:inset 0 0 0 1px var(--line)}
.lane{padding:10px 8px}.pane{display:grid;grid-template-columns:minmax(0,1fr);gap:12px}.pane h3{font-size:20px;font-weight:400}
.task{background:var(--sky);border:1px solid var(--line);border-radius:12px;padding:12px 18px;min-width:0}
.task>summary{cursor:pointer;display:flex;flex-wrap:wrap;gap:4px 16px;justify-content:space-between;align-items:baseline}
.task>summary b{font-size:19px;font-weight:400;overflow-wrap:anywhere;min-width:0}.task>summary .rm{gap:4px 14px}.task>*+*{margin-top:8px}
.task .trace{background:none;border:0;padding:0}.task .tr,.task .bar,.task .rl{cursor:default}
.upnext{margin:0 0 14px}.nx{padding:6px 8px}.upnext>.nx{background:var(--sky-3);border-radius:8px;box-shadow:inset 3px 0 0 var(--now)}
.rail .waits{margin:2px 0 0}.waits .nx{border-top:1px solid var(--line)}.waits .rn{font-weight:400;color:var(--muted)}
.qlink{display:flex;justify-content:space-between;gap:8px;align-items:center;padding:7px 8px;border-radius:8px;text-decoration:none;color:var(--muted)}
.qlink .rn{display:flex;gap:6px;align-items:center;font-weight:400}.qlink .rm{gap:6px}
.qlink .count,.qgroup .count{font:12.5px var(--mono);color:var(--muted)}
.floor{display:grid;grid-template-columns:2.7fr 7.6fr 1.9fr;gap:10px}
.zone{position:relative;background:var(--sky-2);border:1px solid var(--line);border-radius:var(--radius);padding:10px 4px 8px;min-width:0}
.zl{color:var(--faint);font-size:15px;padding:0 12px}
.sts{list-style:none;margin:0;padding:0;display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr)}
.st{position:relative;min-width:0}
.st+.st::before{content:"";position:absolute;top:47px;left:calc(-50% + 22px);right:calc(50% + 22px);border-top:2px solid var(--pen);opacity:.75}
.st.todo::before{border-top:2px dashed var(--dim);opacity:1}
.sb{all:unset;box-sizing:border-box;position:relative;display:flex;flex-direction:column;align-items:center;width:100%;padding:28px 2px 6px;
  cursor:pointer;text-align:center;border-radius:12px}
.sb:hover{background:var(--sky-3)}.sb:focus-visible{outline:2px solid var(--focus);outline-offset:-2px}
.star{width:40px;height:40px;overflow:visible;margin-bottom:44px}
.st.now .star{filter:drop-shadow(0 0 9px var(--now))}
.gh{position:absolute;top:-4px;left:calc(50% + 6px);width:24px;height:31px;display:none;overflow:visible}
.st.now .gh{display:block;animation:bob 2.6s ease-in-out infinite}
@keyframes bob{50%{transform:translateY(-3px)}}
@media (prefers-reduced-motion:reduce){.st.now .gh{animation:none}}
.sn{font-size:18px;line-height:1.15;font-weight:400}.st.todo .sn{color:var(--faint)}
.who{font-size:11px;color:var(--muted);max-width:100%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.st .who{min-height:2.9em}.st .md{display:block}.st .md i{display:none}
.mt{font-size:11px;color:var(--faint);min-height:3em;white-space:pre-line;line-height:1.45}
.zl .mono{display:block;font-size:11px}
.loop{position:absolute;top:96px;left:calc(4px + (100% - 8px) * 2.5 / 7);width:calc((100% - 8px) * 2 / 7);height:22px;margin:0;
  border:1.5px dashed var(--dim);border-top:0;border-radius:0 0 999px 999px;pointer-events:none}
.loop>span{position:absolute;top:22px;left:50%;transform:translateX(-50%);white-space:nowrap;font:13px var(--hand);color:var(--faint)}
.loop.hot{border-color:var(--bad)}.loop.hot>span{color:var(--bad)}
.oc{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:baseline;color:var(--muted);margin:10px 2px 0}.oc>span{overflow-wrap:anywhere;min-width:0}
.oc .do .hand{color:var(--now);font-size:16px}
.trace{--lw:150px;--rw:270px;background:var(--sky-2);border:1px solid var(--line);border-radius:var(--radius);padding:12px 18px 12px;min-width:0}
.ctl{display:grid;grid-template-columns:var(--lw) minmax(0,1fr) var(--rw);align-items:center}
.atw{display:flex;gap:8px;align-items:center;min-width:0;flex-wrap:wrap}.atw .btn{padding:2px 10px}
.btns{display:flex;align-items:center;gap:2px}
.btns button{all:unset;display:grid;place-items:center;width:30px;height:30px;border-radius:8px;cursor:pointer;color:var(--ink)}
.btns button:hover{background:var(--sky-3)}.btns button:focus-visible{outline:2px solid var(--focus)}
.btns .hand{margin-left:6px;color:var(--muted);font-size:16px}
#ph{width:100%;margin:0;accent-color:var(--now);cursor:pointer}
#at{padding-left:14px;font-size:12.5px;color:var(--ink);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.axis{position:relative;height:22px;margin:4px var(--rw) 0 var(--lw);font:11.5px var(--mono);color:var(--faint)}
.axis span{position:absolute;top:2px;white-space:nowrap}
.rows{position:relative;display:grid;grid-template-columns:var(--lw) minmax(0,1fr) var(--rw);touch-action:pan-y}
.row{display:contents}
.row>div{min-height:50px;border-top:1px solid var(--line);display:flex;align-items:center;min-width:0}
.rl{gap:10px;cursor:pointer;padding-right:8px;overflow:hidden}.rl b{display:block;font-size:17px;font-weight:400;line-height:1.2}.rl .who{display:block}
.row.todo .rl b{color:var(--faint)}.row.sel>div{background:var(--sky-3)}
.tr{position:relative;cursor:ew-resize}
.bar{position:absolute;top:15px;height:20px;min-width:3px;border-radius:6px;border:1px solid var(--done);background:var(--fill-done);cursor:pointer}
.bar.now{border-color:var(--now);background:var(--fill-now)}.bar.bad{border-color:var(--bad);background:var(--fill-bad)}
.bar.on{box-shadow:0 0 0 2px var(--sky-2),0 0 0 3px var(--ink)}
.tk{position:absolute;top:19px;width:1.5px;height:12px;margin-left:-.75px;background:var(--ink);opacity:.5;pointer-events:none}
.rs{padding:0 0 0 14px;color:var(--muted);font-size:12.5px;line-height:1.35}
.phl{position:absolute;top:-5px;bottom:0;left:calc(var(--lw) + (100% - var(--lw) - var(--rw)) * var(--x));width:10px;margin-left:-5px;
  pointer-events:none;z-index:2;background:linear-gradient(var(--now),var(--now)) 50% 0/2px 100% no-repeat,
  radial-gradient(circle at 50% 5px,var(--now) 4.5px,transparent 5px)}
.det{grid-column:1/-1;position:relative;z-index:3;margin:6px 0 12px var(--lw);display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.25fr);
  gap:8px 22px;background:var(--sky);border:1px solid var(--line);border-radius:12px;padding:14px 18px}
.pd h3{font-size:20px;font-weight:400;color:var(--now)}
.kv{display:flex;flex-wrap:wrap;gap:6px 22px;margin:8px 0 10px}.kv div{min-width:0}
.kv dt{font-size:11.5px;color:var(--muted)}.kv dd{margin:0;font:13.5px var(--mono);overflow-wrap:anywhere}
.made{display:grid;gap:8px;color:var(--muted);font-size:13px}.made p{overflow-wrap:anywhere}
.glist{list-style:none;margin:0;padding:0;display:grid;gap:2px}.glist li{display:flex;gap:8px;align-items:center;overflow-wrap:anywhere}
.rep{margin:0;padding:10px 12px;border-radius:8px;background:var(--sky-2);border:1px solid var(--line);font:11.5px/1.55 var(--mono);
  white-space:pre-wrap;overflow-wrap:anywhere;color:var(--muted);max-height:180px;overflow:auto}
.cl h4{font-size:15px;font-weight:400;color:var(--muted);margin-bottom:4px}
.calls{list-style:none;margin:0;padding:0;max-height:300px;overflow:auto;font-size:12.5px}
.calls li{display:grid;grid-template-columns:54px minmax(0,1fr) auto;gap:10px;padding:4px 0;border-top:1px solid var(--line)}
.calls b{color:var(--muted);font-weight:600}.calls li>span{color:var(--faint);font-size:11.5px}
.calls li.live,.calls li.live b,.calls li.live code{color:var(--now)}
.hint{color:var(--faint);font-size:12px;margin-top:8px}
.health h2{font:400 20px var(--serif)}
.esc,.sec>.pr{background:var(--sky-2);border:1px solid var(--now);border-radius:var(--radius);padding:14px 20px;min-width:0}
.esc h3{font-size:15px;margin:4px 0;overflow-wrap:anywhere}.esc code{color:var(--muted)}
.rh{display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:6px 12px;min-width:0}.rh>div{min-width:0}
.do{background:var(--fill-now);border-radius:10px;padding:10px 12px;margin:8px 0}
.do .hand{font-size:16px;color:var(--now)}.do p{margin:4px 0 0;overflow-wrap:anywhere}
.trail{display:flex;justify-content:space-between;gap:6px 12px;padding:6px 0;border-top:1px solid var(--line);font-size:13px;flex-wrap:wrap}
.trail>div{min-width:0;overflow-wrap:anywhere}.gates{display:flex;gap:10px;flex-wrap:wrap}
.g{display:inline-flex;flex-direction:column;align-items:center;gap:2px}
.pr{display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:4px 12px;border-top:1px solid var(--line);padding:8px 0}
.pr.stale,.pr.stale a,.pr.stale .muted{color:var(--faint)}
.hl{list-style:none;margin:8px 0 0;padding:0}.hl>li{display:flex;gap:10px;align-items:flex-start;padding:6px 0;border-top:1px solid var(--line)}
.hl>li>div{min-width:0;overflow-wrap:anywhere}.hl ul{margin:4px 0 0;padding-left:18px;font-size:13px;color:var(--muted)}
.fold{padding:12px 20px}.fold[open]{padding-bottom:16px}
.explain dl{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:6px 16px;margin:10px 0 0;color:var(--muted)}
.explain dt{color:var(--ink);font-weight:600}.explain dd{margin:0}.explain .marks{display:flex;flex-wrap:wrap;gap:4px 14px}
.empty{padding:20px;border:1px dashed var(--line);border-radius:var(--radius);color:var(--muted)}
.more{color:var(--faint);font:12px var(--mono)}
.view-queue .ic{width:16px;height:16px}.view-queue h2{font:400 20px var(--serif)}
.qgroup{margin-top:16px}.qh{display:flex;align-items:center;gap:8px;border-bottom:1px solid var(--line);padding-bottom:6px}.qh h3{margin:0}
.qlist{list-style:none;margin:0;padding:0}
.qi{display:grid;grid-template-columns:48px minmax(0,1fr) auto;column-gap:8px;align-items:baseline;padding:8px 0;border-top:1px solid var(--line)}
.qi:first-child{border-top:0}.qn{font:12.5px var(--mono);color:var(--muted)}
.qtc{min-width:0;overflow-wrap:anywhere}.qt{font-weight:600}
.qmeta{display:flex;align-items:center;justify-content:flex-end;gap:10px}
.qm{font:12px var(--mono);color:var(--muted);border:1px solid var(--line);border-radius:999px;padding:0 7px;line-height:18px;white-space:nowrap}
.qpr{display:flex;align-items:center;gap:2px;min-width:16px;font-size:12px;color:var(--muted)}
.flag{display:inline-block;margin-left:8px;font:600 11px/16px var(--mono);color:var(--bad);border:1px solid currentColor;border-radius:999px;padding:0 6px}
.qdone{display:flex;align-items:center;gap:8px;padding:12px 0 0;color:var(--muted);font-size:13px}.qnote{margin:12px 0 0;font-size:12.5px;color:var(--now)}
@media (max-width:900px){.floor{grid-template-columns:minmax(0,1fr)}.trace{--rw:8px}#at{display:none}
  .row>.rs{font-size:0;padding:0}.det{grid-template-columns:minmax(0,1fr)}
  .task .trace{--rw:0px}.task .rows{grid-template-columns:var(--lw) minmax(0,1fr)}
  .task .row>.rs{grid-column:1/-1;font-size:12.5px;padding:0 0 8px 26px;min-height:0;border-top:0}}
@media (max-width:640px){.wrap{padding:0 14px 48px}.top h1{font-size:22px}
  .sts{grid-auto-flow:row;padding:0 6px}
  .sb{display:grid;grid-template-columns:30px 84px minmax(0,1fr) auto;align-items:center;gap:0 10px;padding:6px 6px;text-align:left}
  .star{width:28px;height:28px;margin:0}.sn{font-size:17px}.who{font-size:12px}.mt{min-height:0;text-align:right;white-space:normal}
  .st .who{min-height:0}.st .md{display:inline}.st .md i{display:inline}
  .st+.st::before{top:-9px;left:20px;right:auto;height:16px;border-top:0;border-left:2px solid var(--pen)}
  .st.todo::before{border-top:0;border-left:2px dashed var(--dim)}
  .gh{top:-6px;left:24px;width:15px;height:20px}
  .loop{position:static;width:auto;height:auto;border:0;margin:4px 12px 0}.loop>span{position:static;transform:none;white-space:normal}
  .trace{--lw:100px;padding:10px 10px}.fold .panel{border:0;padding:0;background:none}
  .qi{grid-template-columns:40px minmax(0,1fr)}.qmeta{grid-column:2;justify-content:flex-start;margin-top:4px}
  .sts.sf{grid-auto-flow:column;padding:0}.sf .sb{display:flex;padding:26px 0 6px;text-align:center}.sf .who,.sf .mt{display:none}
  .sf .star{width:30px;height:30px}.sf .sn{font-size:15px}.sf .gh{top:-2px;left:calc(50% + 4px);width:18px;height:24px}
  .sf .st+.st::before{top:41px;left:calc(-50% + 18px);right:calc(50% + 18px);height:0;border-left:0;border-top:2px solid var(--pen)}
  .sf .st.todo::before{border-left:0;border-top:2px dashed var(--dim)}.task{padding:12px}
 .ctl{display:flex;gap:8px}#ph{flex:1;min-width:0}
  .rl .who{display:none}.rl b{font-size:15px}.btns .hand{display:none}.det{margin-left:0;padding:12px}}"""

CSS = S.css() + "\n" + S.font_face() + "\n" + BOARD_CSS
