"""Factory board queue: the open items of the GitHub Project named in config.json's queue, the maintainer's plan; the factory
picks work only from specter:pick issues (organize.py), never from this board.
Only refresh() touches the network (one read-only `gh project item-list`, run by `board --refresh-queue`); the board reads
queue.json, which holds the items without their bodies. Project text is untrusted: titles are escaped, links are kept
only for https://github.com/, and a title kit/scripts/scan_text.py flags is marked.
board.py asks parts() for the rail entry and pane, and hands them to board_view.render; the look is board_style's."""
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import scan

try:  # the view needs kit/scripts/specter_style.py; without the kit the queue still loads and flags fail open (REQ-V110-04)
    from board_view import clock, esc, icon
except (ImportError, OSError):  # rendering then raises, and Journal.write swallows board errors
    clock = esc = icon = None

OWNER = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}")  # a GitHub login: also never an option to gh
ORDER = ("In progress", "In review", "Waiting on Nikos", "Blocked", "Backlog")  # Done is collapsed to a count
ICON = {"In progress": "now", "In review": "review", "Waiting on Nikos": "review", "Blocked": "bad", "Backlog": "todo", "Done": "done"}  # state table keys
GITHUB = "https://github.com/"
MAX_ITEMS, MAX_TEXT, MAX_FILE = 500, 300, 5_000_000


# --- config, gh, queue.json -------------------------------------------------------------------------------------------

def queue_of(q):
    """(owner, project) of a valid `queue` section, else None: the one rule; core.load_config refuses a bad section, the board hides its pane."""
    if not isinstance(q, dict) or not isinstance(q.get("owner"), str) or not OWNER.fullmatch(q["owner"]):
        return None
    p = q.get("project")
    return (q["owner"], p) if type(p) is int and p > 0 else None


def config(state, path=None):
    """(owner, project) from the config file's "queue" key (path, else state/config.json), or None: read leniently, so a bad key
    only hides the pane; core.load_config refuses it for a run."""
    try:
        q = json.loads((Path(path) if path else Path(state) / "config.json").read_text()).get("queue")
    except (OSError, ValueError, AttributeError, RecursionError):
        return None
    return queue_of(q)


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


def refresh(state, write_file, path=None):
    """Run gh once and write queue.json with write_file (atomic); 0 on success, 1 when gh fails (the old file stays),
    2 without config. path: the --config file."""
    cfg = config(state, path)
    if cfg is None:
        print('queue: add "queue": {"owner": "<login>", "project": <number>} to config.json', file=sys.stderr)
        return 2
    owner, project = cfg
    cmd = ["gh", "project", "item-list", str(project), "--owner", owner, "--format", "json", "--limit", str(MAX_ITEMS)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)  # noqa: env - the user's own gh login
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


def load(state, path=None):
    """The queue for the page: None without config (no pane), "items": None when queue.json is missing, huge or odd."""
    cfg = config(state, path)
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


_said = False


def flagged(title):
    """True when scan_text.py would flag the title; False (fail open, said once on stderr; the title is escaped anyway) when
    the kit's scanner is missing or broken."""
    global _said
    mod = scan.load()
    if mod is None and not _said:
        _said = True
        print(f"queue: scan_text.py not loaded, text is not flagged: {scan.error}", file=sys.stderr)
    try:
        return bool(mod and mod.scan(title, []))
    except Exception:  # noqa: BLE001 - an edited scanner must not break the page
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
    return (f'<a href="#queue"{cur} class="ri qlink"><div class="rn">{icon("list")} Project board</div>'
            f'<div class="rm"><span class="mono faint">open items</span><span class="count">{n}</span></div></a>')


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
                boxes.append(f'<p class="qdone">{icon("done")}Done <span class="count">{len(items)}</span></p>')
                continue
            boxes.append(f'<div class="qgroup" data-status="{esc(status)}"><div class="qh">{icon(ICON.get(status, "todo"))}'
                         f'<h3>{esc(status)}</h3><span class="count">{len(items)}</span></div>'
                         f'<ul class="qlist">{"".join(_item(it) for it in items)}</ul></div>')
        body = "".join(boxes) or '<div class="empty">The project board has no items.</div>'
    return (f'<section class="panel run view-queue{" default" if default else ""}" id="queue"><div class="eb">queue</div>'
            f'<h2>Project board</h2><p class="mono muted">{sub}</p>{body}</section>')


def parts(q, has_runs):
    """What board_view.render adds for the queue: the rail entry and the pane. Empty strings without config. The queue is
    the default view only when there are no runs."""
    if q is None:
        return {"queue_rail": "", "queue_pane": ""}
    return {"queue_rail": rail_entry(q, not has_runs), "queue_pane": pane(q, not has_runs)}

