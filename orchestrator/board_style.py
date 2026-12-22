"""The board's look: the module's tokens and font plus the gallery board page's rules, and the icon sprite drawn from the module's
glyphs. The module is the one board_sky loads, so one specter_style.py serves the board and every other surface. If it does not
load, importing this raises; Journal.write already swallows board errors, so a run never fails on the page."""
from board_sky import S

STATE_CSS = "".join(f".c-{k}{{color:var(--{v[2]})}}" for k, v in S.STATES.items())  # one colour class per table key
STATE_ICONS = ("done", "bad", "now", "todo", "dest", "review", "stopped")  # the sprite's state symbols, from glyph()
LINE_ICONS = {  # not states: line icons in currentColor
    "x": '<path d="M4 4l8 8m0-8l-8 8" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>',
    "pr": '<g fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">'
          '<circle cx="4" cy="3.5" r="1.6"/><circle cx="4" cy="12.5" r="1.6"/><circle cx="12" cy="12.5" r="1.6"/>'
          '<path d="M4 5.1v5.8M12 10.9V6.5a2 2 0 0 0-2-2H7.6M9.2 2.9 7.6 4.5l1.6 1.6"/></g>',
    "list": '<path d="M6 4h7.5M6 8h7.5M6 12h7.5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>'
            '<circle cx="3" cy="4" r="1" fill="currentColor"/><circle cx="3" cy="8" r="1" fill="currentColor"/>'
            '<circle cx="3" cy="12" r="1" fill="currentColor"/>',
}
ICONS = ('<svg width="0" height="0" style="position:absolute" aria-hidden="true">'
         + "".join(f'<symbol id="i-{k}" viewBox="-9 -9 18 18">{S.glyph(k)}</symbol>' for k in STATE_ICONS)
         + "".join(f'<symbol id="i-{k}" viewBox="0 0 16 16">{v}</symbol>' for k, v in LINE_ICONS.items()) + "</svg>")

BOARD_CSS = """
*{box-sizing:border-box}
html{background:var(--sky);color-scheme:dark light}
body{margin:0;background:var(--sky);color:var(--ink);font:15px/1.55 var(--sans);font-variant-numeric:tabular-nums}
a{color:var(--ink);text-underline-offset:3px;text-decoration-color:var(--faint)}
a.ri,a.node,a.qlink{text-decoration:none}
:focus-visible{outline:2px solid var(--focus);outline-offset:2px;border-radius:6px}
h1,h2,h3,h4,p{margin:0}
code{font:12.5px var(--mono);overflow-wrap:anywhere}
.wrap{max-width:1180px;margin:0 auto;padding:20px 40px 72px}
.eb{font:600 12px/1.4 var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--faint)}
h1{font:400 40px/1.15 var(--serif);margin:8px 0 10px;letter-spacing:-.01em}
h2{font:400 26px/1.2 var(--serif);margin:6px 0 4px;overflow-wrap:anywhere}
h3{font:600 15px/1.3 var(--sans);margin:0 0 8px}
.lead{color:var(--muted);max-width:70ch;font-size:16px;margin-bottom:10px}
.hand{font-family:var(--hand)}.mono{font:12.5px var(--mono);overflow-wrap:anywhere}
.muted{color:var(--muted)}.faint{color:var(--faint)}
.panel{background:var(--sky-2);border:1px solid var(--line);border-radius:var(--radius);padding:20px 24px;min-width:0}
.chip{display:inline-flex;align-items:center;gap:6px;font:12.5px/1.3 var(--mono);color:var(--muted);white-space:nowrap}
.chip svg{flex:none;overflow:visible}
""" + STATE_CSS + """
.ic{width:16px;height:16px;flex:none;overflow:visible}
.bgrid{display:grid;grid-template-columns:300px minmax(0,1fr);gap:20px;margin-top:24px;align-items:start}
.stack{display:grid;grid-template-columns:minmax(0,1fr);gap:20px;min-width:0}
.rail ul{list-style:none;margin:0;padding:0}
.ri{display:block;padding:10px 8px;border-top:1px solid var(--line);border-radius:6px}
.rail li:first-child .ri{border-top:0}
.ri:hover,.ri[aria-current]{background:var(--sky-3)}
.rn{font:600 14px var(--sans);margin-bottom:4px;overflow-wrap:anywhere}
.rm{display:flex;justify-content:space-between;align-items:center;gap:4px 8px;flex-wrap:wrap}
.du,.el{font:12.5px var(--mono);color:var(--faint);white-space:nowrap}
.rail-head{display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:4px 8px;margin-bottom:8px}
.rail-head h3{margin:0}.more{margin:12px 0 0;color:var(--faint);font:12.5px var(--mono)}
.qlink{margin-bottom:12px;background:var(--sky-3)}.qlink .count,.qgroup .count{font:12.5px var(--mono);color:var(--muted)}
.rh{display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:8px 12px;min-width:0}.rh>div{min-width:0}
.tall{display:none}.skywrap{margin:8px 0}
@media (max-width:640px){.wide{display:none}.tall{display:block;max-width:330px}}
.node{cursor:pointer}.node.on text{text-decoration:underline}.node:focus-visible{outline-offset:4px}
.node.now circle[r="28"]{transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-in-out infinite}
@keyframes pulse{50%{opacity:.04;transform:scale(1.15)}}
@media (prefers-reduced-motion:reduce){.node.now circle[r="28"]{animation:none}.drawer,.drawer.open{transition:none}}
svg text{font-family:var(--sans)}svg .hand{font-family:var(--hand)}svg .mono{font-family:var(--mono)}
.legend{display:flex;gap:6px 18px;flex-wrap:wrap;border-top:1px solid var(--line);padding-top:12px}
.note{margin-top:12px}.note p{color:var(--muted);overflow-wrap:anywhere;margin-top:6px}
.waiting{border-color:var(--now)}
.esc{border-top:1px solid var(--line);margin-top:16px;padding-top:16px}.waiting h2{margin:0}
.esc h3{font-size:17px;margin:6px 0;overflow-wrap:anywhere}.esc code{color:var(--muted)}
.do{background:var(--fill-now);border-radius:12px;padding:12px 14px;margin:10px 0}
.do .hand{font-size:18px;color:var(--now)}.do p{margin:4px 0 0;overflow-wrap:anywhere}
.trail{display:flex;justify-content:space-between;gap:8px 12px;padding:8px 0;border-top:1px solid var(--line);font-size:14px;flex-wrap:wrap}
.trail>div{min-width:0;overflow-wrap:anywhere}.gates{display:flex;gap:10px;flex-wrap:wrap;list-style:none;margin:0;padding:0}
.g{display:inline-flex;flex-direction:column;align-items:center;gap:2px}
.pr{display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:4px 12px;border-top:1px solid var(--line);padding:8px 0}
.castg{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(220px,100%),1fr));gap:12px}
.cast{background:var(--fill-neutral);border-radius:12px;padding:12px 14px;min-width:0}.cn{font-size:20px}.cast .chip{margin-top:8px}
.empty{padding:20px;border:1px dashed var(--line);border-radius:var(--radius);color:var(--muted)}
.steps-nojs{margin-top:24px}.sd{border:1px solid var(--line);border-radius:8px;margin-bottom:8px}
.sd>summary{display:flex;align-items:center;gap:8px;padding:8px 12px;cursor:pointer;font-weight:600}.sd>.pc{padding:0 16px 12px}
.drawer{display:none;position:fixed;z-index:10;top:0;right:0;bottom:0;width:min(440px,100%);flex-direction:column;background:var(--sky-2);
  border-left:1px solid var(--line);transform:translateX(105%);visibility:hidden;transition:transform .2s ease-out,visibility 0s .2s}
.drawer.open{transform:none;visibility:visible;transition:transform .2s ease-out}
.drawer-head{display:flex;align-items:center;gap:8px;padding:16px;border-bottom:1px solid var(--line)}
.drawer-head h2{font:600 16px/1.3 var(--sans);flex:1;margin:0}
.close{display:grid;place-items:center;width:32px;height:32px;border:0;border-radius:8px;background:none;color:var(--muted);cursor:pointer}
.close:hover{background:var(--sky-3);color:var(--ink)}.drawer-body{overflow-y:auto;padding:16px}
.props{display:grid;grid-template-columns:auto minmax(0,1fr);gap:8px 16px;margin:0}.props div{display:contents}
.props dt{color:var(--muted)}.props dd{margin:0;overflow-wrap:anywhere}
.out.bad{color:var(--bad)}.out.live{color:var(--now)}.out.ok{color:var(--done)}.out.todo{color:var(--faint)}
.pc h4{font:600 12px var(--mono);color:var(--faint);margin:20px 0 8px}
.glist,.files{list-style:none;margin:0;padding:0}.glist li{display:flex;gap:10px;align-items:center;padding:3px 0;overflow-wrap:anywhere}
.files li{padding:2px 0}.files code{color:var(--muted)}
.raw{margin:0;padding:12px;border-radius:8px;background:var(--sky);border:1px solid var(--line);font:11px/1.6 var(--mono);
  white-space:pre-wrap;overflow-wrap:anywhere;color:var(--muted)}
.run{display:none}
.js .run.sel,html:not(.js) .run.default,html:not(.js) .run:target,html:not(.js) .run:has(:target){display:block}
html:not(.js) main:has(.run:target,.run :target) .run.default:not(:target):not(:has(:target)){display:none}
.js .steps-nojs{display:none}.js .drawer{display:flex}
.view-queue .ic{width:16px;height:16px}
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
.stages{display:flex;flex-wrap:wrap;gap:6px 18px;list-style:none;margin:14px 0 10px;padding:0}
.stages li{display:inline-flex;align-items:center;gap:6px;font:600 13px var(--sans)}
.tks{display:flex;flex-wrap:wrap;gap:6px 16px;margin:6px 0}.tk{display:inline-flex;gap:8px;align-items:center;text-decoration:none;font:600 13px var(--sans)}
.spend{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:8px}.spend meter{width:180px;height:10px}
.hl{list-style:none;margin:12px 0 0;padding:0}.hl>li{display:flex;gap:10px;align-items:flex-start;padding:8px 0;border-top:1px solid var(--line)}
.hl>li>div{min-width:0;overflow-wrap:anywhere}.hl ul,.hl ol{margin:4px 0 0;padding-left:18px;font-size:13px;color:var(--muted)}
.btn{font:600 14px var(--sans);border:1px solid var(--line);border-radius:8px;padding:8px 14px;background:var(--sky-3);color:var(--ink);cursor:pointer}
.btn.danger{border-color:var(--bad);color:var(--bad)}
.explain{margin:4px 0 0;max-width:110ch;color:var(--muted);font-size:14.5px}
.explain summary,.rail summary,.health summary{cursor:pointer;color:var(--ink);font-weight:600}
.explain dl{display:grid;grid-template-columns:max-content 1fr;gap:6px 16px;margin:10px 0 0}.explain dt{color:var(--ink);font-weight:600}.explain dd{margin:0}
.explain .marks{display:flex;flex-wrap:wrap;gap:4px 14px}.hint{color:var(--faint);font-size:12.5px;margin:0 0 8px}
.hsum{display:flex;gap:8px;align-items:center;margin:4px 0}.lead a{white-space:nowrap}
.rail details{margin-top:12px}.rail details ul{margin-top:8px}.health details{margin-top:10px}.act{margin-top:14px}
body.off header .eb::after{content:" · control room unreachable";color:var(--bad)}
@media (max-width:900px){.bgrid{grid-template-columns:minmax(0,1fr)}.rail ul{max-height:200px;overflow-y:auto}}
@media (max-width:760px){.wrap{padding:16px 18px 56px}h1{font-size:32px}.panel{padding:16px}.drawer{width:100%;border-left:0}
  .qi{grid-template-columns:40px minmax(0,1fr)}.qmeta{grid-column:2;justify-content:flex-start;margin-top:4px}}"""

CSS = S.css() + "\n" + S.font_face() + "\n" + BOARD_CSS
