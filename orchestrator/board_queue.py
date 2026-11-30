"""Factory board queue: what the factory will pick up next, from the GitHub Project board.
Only refresh() touches the network (one read-only `gh project item-list`, run by `board --refresh-queue`); the board reads
queue.json, which holds the items without their bodies. Project text is untrusted: titles are escaped, links are kept
only for https://github.com/, and a title kit/scripts/scan_text.py flags is marked.
board.py asks parts() for the pane's CSS, rail entry and pane, and hands them to board_view.render."""
import importlib.util
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from board_view import clock, esc, icon

ORDER = ("In progress", "In review", "Waiting on Nikos", "Blocked", "Backlog")  # Done is collapsed to a count
ICON = {"In progress": "live", "In review": "review", "Waiting on Nikos": "wait", "Blocked": "bad", "Backlog": "todo", "Done": "ok"}
OWNER = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}")  # a GitHub login: also never an option to gh
GITHUB = "https://github.com/"
MAX_ITEMS, MAX_TEXT, MAX_FILE = 500, 300, 5_000_000
SCAN_TEXT = Path(__file__).resolve().parent.parent / "kit" / "scripts" / "scan_text.py"


# --- config, gh, queue.json -------------------------------------------------------------------------------------------

def config(state):
    """(owner, project) from config.json's "queue" key, or None: read leniently, so a bad key only hides the pane."""
    try:
        q = json.loads((Path(state) / "config.json").read_text()).get("queue")
    except (OSError, ValueError, AttributeError, RecursionError):
        return None
    if not isinstance(q, dict) or not isinstance(q.get("owner"), str) or not OWNER.fullmatch(q["owner"]):
        return None
    p = q.get("project")
    return (q["owner"], p) if type(p) is int and p > 0 else None


def _text(v):
    """A short display string; what UTF-8 cannot encode (a lone surrogate) is replaced, so writing the page never fails."""
    return str(v)[:MAX_TEXT].encode("utf-8", "replace").decode() if isinstance(v, (str, int)) and not isinstance(v, bool) else ""


def _count(v):
    return v if type(v) is int and 0 <= v < 10**9 else None


def _dicts(v):
    return [x for x in v[:MAX_ITEMS] if isinstance(x, dict)] if isinstance(v, list) else []


def _item_of(number, title, url, status, milestone, prs):
    return {"number": _count(number), "title": _text(title), "url": _text(url), "status": _text(status) or "No status",
            "milestone": _text(milestone), "prs": [_text(u) for u in prs[:10]] if isinstance(prs, list) else []}


def trim(raw):
    """The fields the pane shows, from `gh project item-list --format json`; bodies and ids are dropped."""
    out = []
    for it in _dicts(raw.get("items") if isinstance(raw, dict) else None):
        c = it.get("content") if isinstance(it.get("content"), dict) else {}
        m = it.get("milestone") if isinstance(it.get("milestone"), dict) else {}
        out.append(_item_of(c.get("number"), it.get("title") or c.get("title"), c.get("url"), it.get("status"), m.get("title"),
                            it.get("linked pull requests")))
    return out


def sanitize(items):
    """queue.json's items, checked again on read: the file is plain JSON anyone could have written."""
    return [_item_of(it.get("number"), it.get("title"), it.get("url"), it.get("status"), it.get("milestone"), it.get("prs"))
            for it in _dicts(items)]


def refresh(state, write_file):
    """Run gh once and write queue.json with write_file (atomic); 0 on success, 1 when gh fails (the old file stays),
    2 without config."""
    cfg = config(state)
    if cfg is None:
        print('queue: add "queue": {"owner": "<login>", "project": <number>} to config.json', file=sys.stderr)
        return 2
    owner, project = cfg
    cmd = ["gh", "project", "item-list", str(project), "--owner", owner, "--format", "json", "--limit", str(MAX_ITEMS)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
        raw = json.loads(r.stdout) if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, ValueError, RecursionError) as e:
        r, raw = None, None
        print(f"queue: gh failed: {e}", file=sys.stderr)
    if raw is None:
        if r is not None:
            print(f"queue: gh exited {r.returncode}: {r.stderr.strip()[-300:]}", file=sys.stderr)
        return 1
    items = trim(raw)
    total = _count(raw.get("totalCount")) if isinstance(raw, dict) else None
    if total is not None and total > len(items):
        print(f"queue: warning: the project has {total} items, gh returned {len(items)}; showing {len(items)} of {total}", file=sys.stderr)
    write_file(Path(state) / "queue.json", json.dumps({"fetched": time.time(), "owner": owner, "project": project,
                                                       "total": total, "items": items}, indent=1) + "\n")
    print(f"queue: {len(items)} items from {owner}/projects/{project}")
    return 0


def load(state):
    """The queue for the page: None without config (no pane), "items": None when queue.json is missing, huge or odd."""
    cfg = config(state)
    if cfg is None:
        return None
    items = fetched = total = None
    try:
        path = Path(state) / "queue.json"
        data = json.loads(path.read_text(errors="replace")) if path.stat().st_size <= MAX_FILE else {}
        if isinstance(data, dict) and isinstance(data.get("items"), list):
            items, total = sanitize(data["items"]), _count(data.get("total"))
            f = data.get("fetched")
            fetched = f if isinstance(f, (int, float)) and not isinstance(f, bool) and 9e8 < f < 4e9 else None
    except (OSError, ValueError, RecursionError):
        pass
    return {"owner": cfg[0], "project": cfg[1], "fetched": fetched, "total": total, "items": items}


_scan = None


def scanner():
    """The kit's scan_text.py as a module, or None (fail open, said once on stderr) when it is missing or broken."""
    global _scan
    if _scan is None:
        try:
            spec = importlib.util.spec_from_file_location("specter_scan_text", SCAN_TEXT)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            _scan = mod
        except Exception as e:  # noqa: BLE001 - an edited scanner must not break the page
            print(f"queue: scan_text.py not loaded, text is not flagged: {e}", file=sys.stderr)
            _scan = False
    return _scan or None


def flagged(title):
    """True when scan_text.py would flag the title; False (fail open, the title is escaped anyway) when the kit's scanner
    is missing or broken."""
    try:
        return bool(scanner() and _scan.scan(title, []))
    except Exception:  # noqa: BLE001 - same
        return False


def groups(items):
    """[(status, [items])] in board order, unknown statuses after Backlog, Done last."""
    by = {}
    for it in items:
        by.setdefault(it["status"], []).append(it)
    rest = sorted(k for k in by if k not in ORDER and k != "Done")
    return [(k, by[k]) for k in (*ORDER, *rest) if k in by] + ([("Done", by["Done"])] if "Done" in by else [])


# --- HTML -------------------------------------------------------------------------------------------------------------

def _link(url, inner, cls):
    return f'<a class="{cls}" href="{esc(url)}" rel="noopener noreferrer">{inner}</a>' if url.startswith(GITHUB) else \
        f'<span class="{cls}">{inner}</span>'


def _item(it):
    num = f'#{it["number"]}' if it["number"] is not None else "draft"
    flag = '<span class="flag" title="scan_text.py flagged this title; shown as data">flagged</span>' if flagged(it["title"]) else ""
    prs = it["prs"]
    pr = _link(prs[0], f'{icon("pr")}{len(prs) if len(prs) > 1 else ""}', "qpr") if prs else '<span class="qpr"></span>'
    ms = f'<span class="qm" title="{esc(it["milestone"])}">{esc(it["milestone"].split(" — ")[0])}</span>' if it["milestone"] else ""
    return (f'<li class="qi"><span class="qn">{esc(num)}</span><span class="qtc">{_link(it["url"], esc(it["title"]), "qt")}{flag}</span>'
            f'<span class="qmeta">{ms}{pr}</span></li>')


def rail_entry(q, selected):
    cur = ' aria-current="page"' if selected else ""
    n = sum(it["status"] != "Done" for it in q["items"] or [])
    return (f'{ICONS}<a href="#queue"{cur} class="ri qlink">{icon("list")}<span class="ri-t"><b>Queue</b>'
            f'<small>Project board</small></span><span class="count">{n}</span></a>')


def pane(q, default):
    f = q["fetched"]
    when = clock(f, "%H:%M" if f and datetime.fromtimestamp(f).date() == datetime.now().date() else "%d %b %H:%M")
    sub = (f'{esc(q["owner"])} · project {esc(q["project"])} · queue as of {when or "never"}, refresh with '
           '<code>board --refresh-queue</code>')
    if q["items"] is None:
        body = '<div class="empty">No queue yet. Run <code>python3 orchestrator/specter_run.py board --refresh-queue</code>.</div>'
    else:
        boxes = []
        if q["total"] is not None and q["total"] > len(q["items"]):
            boxes.append(f'<p class="qnote">Showing {len(q["items"])} of {q["total"]} items: gh returned no more.</p>')
        for status, items in groups(q["items"]):
            if status == "Done":
                boxes.append(f'<p class="qdone">{icon("ok")}Done <span class="count">{len(items)}</span></p>')
                continue
            boxes.append(f'<div class="box qgroup" data-status="{esc(status)}"><div class="box-head">{icon(ICON.get(status, "todo"))}'
                         f'<h3>{esc(status)}</h3><span class="count">{len(items)}</span></div>'
                         f'<ul class="qlist">{"".join(_item(it) for it in items)}</ul></div>')
        body = "".join(boxes) or '<div class="empty">The project board has no items.</div>'
    return (f'<section class="run view-queue{" default" if default else ""}" id="queue"><header class="run-head">'
            f'<div class="rh-title"><h2>Queue</h2></div><p class="rh-sub">{sub}</p></header>{body}</section>')


def parts(q, has_runs):
    """What board_view.render adds for the queue: CSS, the rail entry (with the icons it and the pane use), and the pane.
    Empty strings without config. The queue is the default view only when there are no runs."""
    if q is None:
        return {"queue_css": "", "queue_rail": "", "queue_pane": ""}
    return {"queue_css": CSS, "queue_rail": rail_entry(q, not has_runs), "queue_pane": pane(q, not has_runs)}


ICONS = """<svg width="0" height="0" style="position:absolute" aria-hidden="true">
<symbol id="i-review" viewBox="0 0 16 16"><circle cx="8" cy="8" r="6.5" fill="none" stroke="currentColor" stroke-width="1.5"/><circle cx="8" cy="8" r="2.5" fill="currentColor"/></symbol>
<symbol id="i-wait" viewBox="0 0 16 16"><circle cx="8" cy="8" r="6.5" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M8 4.5V8l2.3 1.6" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></symbol>
<symbol id="i-pr" viewBox="0 0 16 16"><g fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"><circle cx="4" cy="3.5" r="1.6"/><circle cx="4" cy="12.5" r="1.6"/><circle cx="12" cy="12.5" r="1.6"/><path d="M4 5.1v5.8M12 10.9V6.5a2 2 0 0 0-2-2H7.6M9.2 2.9 7.6 4.5l1.6 1.6"/></g></symbol>
<symbol id="i-list" viewBox="0 0 16 16"><path d="M6 4h7.5M6 8h7.5M6 12h7.5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/><circle cx="3" cy="4" r="1" fill="currentColor"/><circle cx="3" cy="8" r="1" fill="currentColor"/><circle cx="3" cy="12" r="1" fill="currentColor"/></symbol>
</svg>"""

CSS = """
/* queue pane (board_queue.py) */
.ic.wait{color:var(--live)}.ic.review{color:var(--ok)}.ic.list,.ic.pr{color:var(--skip)}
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
.flag{display:inline-block;margin-left:8px;vertical-align:1px;font-size:11px;font-weight:600;color:var(--bad);border:1px solid currentColor;
  border-radius:2em;padding:0 6px;line-height:16px}
.qdone{display:flex;align-items:center;gap:8px;padding:8px 2px;color:var(--muted);font-size:13px}.qdone .ic{color:var(--skip)}
.qnote{margin:0 0 12px;font-size:12px;color:var(--live-text)}
@media (max-width:720px){.qi{grid-template-columns:40px minmax(0,1fr);padding:8px 12px}
  .qmeta{grid-column:2;justify-content:flex-start;margin-top:4px}}"""
