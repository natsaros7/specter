#!/usr/bin/env python3
"""Renders captured command output into a specter-styled terminal frame (docs/design/style.md), as an HTML page.

    python3 docs/design/terminal_shot.py OUT.txt WIDTH HEIGHT > frame.html

OUT.txt is the real capture: a `$ command` line, the output, a `[exit N]` line. The page is WIDTH x HEIGHT CSS px with a
transparent surround; screenshot it with a transparent background so the rounded corners sit on any page.
The text is only coloured, never changed. Python 3.8+, stdlib plus specter_style.
"""
import html
import re
import sys

import specter_style as S

GOOD = re.compile(r"\b(pass|ok|ready|eligible|declared)\b")
BAD = re.compile(r"(?<!0 )\b(FAIL|breach|fell|escalated)\b")
WARN = re.compile(r"\b(hold|demote)\b")


def paint(line):
    s = html.escape(line, quote=False)
    if s.startswith("$ "):
        cmd, _, note = s[2:].partition("   # ")
        return f'<span class="done">$</span> {cmd}' + (f'   <span class="faint"># {note}</span>' if note else "")
    m = re.fullmatch(r"\[exit (\d+)\]", s)
    if m:
        return f'<span class="{"done" if m.group(1) == "0" else "bad"}">{s}</span>'
    if s.startswith("###"):
        return f'<span class="now">{s}</span>'
    if s.startswith(">>"):
        return f'<span class="faint">{s}</span>'
    s = re.sub(r"^(- [a-z][^:]*:)", r'<span class="muted">\1</span>', s)
    for rx, cls in ((GOOD, "done"), (BAD, "bad"), (WARN, "now")):
        s = rx.sub(rf'<span class="{cls}">\1</span>', s)
    return s


def page(text, w, h):
    body = "\n".join(paint(l) for l in text.rstrip("\n").split("\n"))
    return f"""<!doctype html><meta charset="utf-8"><title>terminal</title><style>
{S.css()}
html{{background:transparent}}body{{margin:0;width:{w}px;height:{h}px;background:transparent}}
.win{{box-sizing:border-box;width:{w}px;height:{h}px;background:var(--sky-2);border:1px solid var(--line);
border-radius:var(--radius);padding:0 24px;
overflow:hidden}}
.bar{{height:44px;display:flex;align-items:center;gap:8px;border-bottom:1px solid var(--line);margin:0 -24px;
padding:0 20px}}
.bar i{{width:12px;height:12px;border-radius:50%;display:block}}
pre{{margin:16px 0 0;font:13px/1.6 var(--mono);color:var(--ink);white-space:pre}}
.done{{color:var(--done)}}.bad{{color:var(--bad)}}
.now{{color:var(--now)}}.muted{{color:var(--muted)}}.faint{{color:var(--faint)}}
</style><div class="win"><div class="bar"><i style="background:var(--bad)"></i>
<i style="background:var(--now)"></i><i style="background:var(--done)"></i></div><pre>{body}</pre></div>
"""


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    sys.stdout.write(page(open(sys.argv[1], encoding="utf-8").read(), int(sys.argv[2]), int(sys.argv[3])))
