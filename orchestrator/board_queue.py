"""Factory board queue: what the factory will pick up next, from the GitHub Project board.
Only refresh() touches the network (one read-only `gh project item-list`, run by `board --refresh-queue`); the board reads
queue.json, which holds the items without their bodies. Project text is untrusted: titles are escaped, links are kept
only for https://github.com/, and a title kit/scripts/scan_text.py flags is marked."""
import importlib.util
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ORDER = ("In progress", "In review", "Waiting on Nikos", "Blocked", "Backlog")  # Done is collapsed to a count
ICON = {"In progress": "live", "In review": "review", "Waiting on Nikos": "wait", "Blocked": "bad", "Backlog": "todo", "Done": "ok"}
OWNER = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}")  # a GitHub login: also never an option to gh
GITHUB = "https://github.com/"
MAX_ITEMS, MAX_TEXT = 500, 300
SCAN_TEXT = Path(__file__).resolve().parent.parent / "kit" / "scripts" / "scan_text.py"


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
    return str(v)[:MAX_TEXT] if isinstance(v, (str, int)) and not isinstance(v, bool) else ""


def _dicts(v):
    return [x for x in v[:MAX_ITEMS] if isinstance(x, dict)] if isinstance(v, list) else []


def _item_of(number, title, url, status, milestone, prs):
    return {"number": number if type(number) is int else None, "title": _text(title), "url": _text(url),
            "status": _text(status) or "No status", "milestone": _text(milestone),
            "prs": [_text(u) for u in prs[:10]] if isinstance(prs, list) else []}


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


def refresh(state):
    """Run gh once and write queue.json atomically; 0 on success, 1 when gh fails (the old file stays), 2 without config."""
    cfg = config(state)
    if cfg is None:
        print('queue: add "queue": {"owner": "<login>", "project": <number>} to config.json', file=sys.stderr)
        return 2
    owner, project = cfg
    cmd = ["gh", "project", "item-list", str(project), "--owner", owner, "--format", "json", "--limit", "200"]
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
    import board  # its writer is atomic and leaves no tmp file behind
    data = {"fetched": time.time(), "owner": owner, "project": project, "items": trim(raw)}
    board.write_file(Path(state) / "queue.json", json.dumps(data, indent=1) + "\n")
    print(f"queue: {len(data['items'])} items from {owner}/projects/{project}")
    return 0


def load(state):
    """The queue for the page: None without config (no pane), {"items": None} when queue.json is missing or odd."""
    cfg = config(state)
    if cfg is None:
        return None
    try:
        data = json.loads((Path(state) / "queue.json").read_text())
        fetched = data.get("fetched")
        items = sanitize(data["items"]) if isinstance(data.get("items"), list) else None
        fetched = fetched if isinstance(fetched, (int, float)) and not isinstance(fetched, bool) and 9e8 < fetched < 4e9 else None
    except (OSError, ValueError, AttributeError, KeyError, RecursionError):
        items, fetched = None, None
    return {"owner": cfg[0], "project": cfg[1], "fetched": fetched, "items": items}


_scan = None


def flagged(title):
    """True when scan_text.py would flag the title; False when the kit's scanner is not next to this checkout."""
    global _scan
    if _scan is None:
        try:
            spec = importlib.util.spec_from_file_location("specter_scan_text", SCAN_TEXT)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            _scan = mod.scan
        except (OSError, ImportError, AttributeError):
            _scan = False
    return bool(_scan and _scan(title, []))


def groups(items):
    """[(status, [items])] in board order, unknown statuses after Backlog, Done last."""
    by = {}
    for it in items:
        by.setdefault(it["status"], []).append(it)
    rest = sorted(k for k in by if k not in ORDER and k != "Done")
    return [(k, by[k]) for k in (*ORDER, *rest) if k in by] + ([("Done", by["Done"])] if "Done" in by else [])


# --- HTML (board_view's helpers and CSS) -------------------------------------------------------------------------------

def _link(url, inner, cls):
    import board_view as v
    return f'<a class="{cls}" href="{v.esc(url)}" rel="noopener noreferrer">{inner}</a>' if url.startswith(GITHUB) else \
        f'<span class="{cls}">{inner}</span>'


def _item(it):
    import board_view as v
    num = f'#{it["number"]}' if it["number"] is not None else "draft"
    flag = '<span class="flag" title="scan_text.py flagged this title; shown as data">flagged</span>' if flagged(it["title"]) else ""
    prs = it["prs"]
    pr = _link(prs[0], f'{v.icon("pr")}{len(prs) if len(prs) > 1 else ""}', "qpr") if prs else '<span class="qpr"></span>'
    ms = f'<span class="qm" title="{v.esc(it["milestone"])}">{v.esc(it["milestone"].split(" — ")[0])}</span>' if it["milestone"] else ""
    return (f'<li class="qi"><span class="qn">{v.esc(num)}</span><span class="qtc">{_link(it["url"], v.esc(it["title"]), "qt")}{flag}</span>'
            f'<span class="qmeta">{ms}{pr}</span></li>')


def open_count(q):
    return sum(it["status"] != "Done" for it in q["items"] or [])


def rail_entry(q, selected):
    import board_view as v
    cur = ' aria-current="page"' if selected else ""
    return (f'<a href="#queue"{cur} class="ri qlink">{v.icon("list")}<span class="ri-t"><b>Queue</b>'
            f'<small>Project board</small></span><span class="count">{open_count(q)}</span></a>')


def pane(q, default):
    import board_view as v
    when = v.clock(q["fetched"], "%H:%M" if q["fetched"] and datetime.fromtimestamp(q["fetched"]).date() == datetime.now().date() else "%d %b %H:%M")
    sub = (f'{v.esc(q["owner"])} · project {v.esc(q["project"])} · queue as of {when or "never"}, refresh with '
           '<code>board --refresh-queue</code>')
    if q["items"] is None:
        body = '<div class="empty">No queue yet. Run <code>python3 orchestrator/specter_run.py board --refresh-queue</code>.</div>'
    else:
        boxes = []
        for status, items in groups(q["items"]):
            if status == "Done":
                boxes.append(f'<p class="qdone">{v.icon("ok")}Done <span class="count">{len(items)}</span></p>')
                continue
            boxes.append(f'<div class="box qgroup" data-status="{v.esc(status)}"><div class="box-head">{v.icon(ICON.get(status, "todo"))}'
                         f'<h3>{v.esc(status)}</h3><span class="count">{len(items)}</span></div>'
                         f'<ul class="qlist">{"".join(_item(it) for it in items)}</ul></div>')
        body = "".join(boxes) or '<div class="empty">The project board has no items.</div>'
    return (f'<section class="run view-queue{" default" if default else ""}" id="queue"><header class="run-head">'
            f'<div class="rh-title"><h2>Queue</h2></div><p class="rh-sub">{sub}</p></header>{body}</section>')
