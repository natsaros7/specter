"""Factory board: one self-contained HTML page of the journals' runs. Stdlib only; never runs gh or touches the network.
Journal text is untrusted: every value reaches the page through esc()."""
import json
import os
import time
from datetime import datetime, timezone
from html import escape
from pathlib import Path

END = ("pushed", "escalated", "stopped")
STALE_S = 4 * 3600  # shortcut: a run killed without a final event reads as stale after the longest runner timeout, upgrade to a pid check


def esc(v):
    return escape(str(v), quote=True)


def _ts(s):
    try:
        return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    except (TypeError, ValueError):
        return None


def _events(path):
    out = []
    try:
        for line in path.read_text(errors="replace").splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue  # a half-written last line
            if isinstance(e, dict):
                out.append(e)
    except OSError:
        pass
    return out


def summarize(run_id, ev, now):
    first = next((e for e in ev if e.get("event") == "task_start"), {})
    ts = [t for t in (_ts(e.get("ts")) for e in ev) if t is not None]
    last = next((e for e in reversed(ev) if e.get("event") in END), None)
    cost = sum(e["total_cost_usd"] for e in ev if e.get("event") == "usage" and isinstance(e.get("total_cost_usd"), (int, float)))
    rounds = max([e["round"] for e in ev if isinstance(e.get("round"), int)] or [0])
    steps, built, committed = [], 0, False
    for e in ev:
        k, role = e.get("event"), e.get("role")
        if k == "commit":
            committed = True
        elif k == "dispatch":
            label = "Pass list" if role == "reviewer" and not committed else "Inspector" if role == "reviewer" else \
                    "Architect" if role == "planner" else f"Builder {built}"
            built += role == "generator"
            steps.append([label, "cur"])
        elif k == "dispatch_failed":
            if steps and steps[-1][1] == "cur":
                steps[-1][1] = "bad"
            else:
                steps.append([f"{role} failed", "bad"])
        elif k == "dispatched" and steps and steps[-1][1] == "cur":
            steps[-1][1] = "ok" if e.get("rc") == 0 and e.get("report_exists") else "bad"
        elif k == "gate":
            steps.append([f"Gates r{e.get('round')}", "ok" if e.get("rc") == 0 else "bad"])
        elif k in END:
            steps.append([{"pushed": "PR", "escalated": "Escalated", "stopped": "Stopped"}[k], "ok" if k == "pushed" else "bad"])
    t_end = ts[-1] if ts else now
    stale = last is None and bool(ts) and now - t_end > STALE_S
    outcome = {"pushed": "PR pushed", "escalated": "escalated", "stopped": "stopped"}[last["event"]] if last else "stale" if stale else "running"
    return {"id": run_id, "feature": first.get("feature", "?"), "n": first.get("n", "?"), "outcome": outcome,
            "live": last is None and not stale, "dispatches": sum(e.get("event") == "dispatch" for e in ev), "rounds": rounds,
            "cost": cost, "wall": (now if last is None and not stale else t_end) - (ts[0] if ts else now), "steps": steps,
            "work": first["work"] if isinstance(first.get("work"), str) else None, "reason": last.get("reason") if last and last["event"] != "pushed" else None}


def _dur(s):
    s = int(max(s, 0))
    return f"{s // 3600}h {s % 3600 // 60}m" if s >= 3600 else f"{s // 60}m {s % 60}s"


def _chips(steps):
    return "".join(f'<li class="{s}">{esc(l)}</li>' for l, s in steps) or '<li class="todo">starting</li>'


def _prs(state):
    try:
        prs = json.loads((Path(state) / "prs.json").read_text())
    except (OSError, ValueError):
        return ""
    rows = []
    for p in prs if isinstance(prs, list) else []:
        if not isinstance(p, dict):
            continue
        url = str(p.get("url", ""))
        who = p.get("author", {}).get("login", "") if isinstance(p.get("author"), dict) else ""
        title = f"#{esc(p.get('number', '?'))} {esc(p.get('title', ''))}"
        link = f'<a href="{esc(url)}">{title}</a>' if url.startswith(("https://", "http://")) else title
        rows.append(f"<li>{link} <small>{esc(who)}</small></li>")
    return "<h3>Open PRs</h3><ul>" + "".join(rows) + "</ul>" if rows else ""


CSS = """:root{--bg:#fafafa;--fg:#1b1b1f;--mut:#6b6b76;--card:#fff;--line:#dcdce2;--ok:#1a7f37;--bad:#cf222e;--cur:#9a6700}
@media(prefers-color-scheme:dark){:root{--bg:#16161a;--fg:#e8e8ee;--mut:#9a9aa6;--card:#1f1f25;--line:#34343c;--ok:#3fb950;--bad:#f85149;--cur:#d29922}}
body{margin:0;padding:16px;background:var(--bg);color:var(--fg);font:15px/1.4 system-ui,sans-serif}
main{max-width:960px;margin:auto}h1{font-size:1.3em}h2{font-size:1.1em;margin:1.4em 0 .5em}h3{font-size:1em}
section{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px}
.pipe{list-style:none;padding:0;margin:.6em 0;display:flex;flex-wrap:wrap;gap:6px}
.pipe li{border:1px solid var(--line);border-radius:14px;padding:2px 10px;font-size:.9em}
.ok{border-color:var(--ok)!important;color:var(--ok)}.bad{border-color:var(--bad)!important;color:var(--bad)}
.cur{border-color:var(--cur)!important;color:var(--cur)}.todo{color:var(--mut)}
.tbl{overflow-x:auto}table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:4px 8px;border-bottom:1px solid var(--line);white-space:nowrap}
small,.mut{color:var(--mut)}code{word-break:break-all}"""


def render(state_dir, now=None):
    state, now = Path(state_dir), now or time.time()
    runs = [summarize(p.stem, _events(p), now) for p in sorted((state / "journal").glob("*.jsonl"), reverse=True)]
    live = next((r for r in runs if r["live"]), None)
    h = ["<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
         "<title>Factory board</title>" + ('<meta http-equiv="refresh" content="5">' if live else "") + f"<style>{CSS}</style>"
         "<main><h1>Factory board</h1><h2>Now</h2><section>"]
    if live:
        cur = live["steps"][-1][0] if live["steps"] else "starting"
        h.append(f'<b>{esc(live["feature"])} task {esc(live["n"])}</b> <small>{esc(live["id"])}</small>'
                 f'<ul class="pipe">{_chips(live["steps"])}</ul>elapsed {_dur(live["wall"])} (as of {time.strftime("%H:%M:%S", time.localtime(now))}), cost ${live["cost"]:.2f}, now: {esc(cur)}')
    else:
        h.append('<span class="mut">idle</span>')
    h.append("</section><h2>Waiting on you</h2><section>")
    waits = []
    for r in runs:
        if r["outcome"] == "escalated" and r["work"] and (Path(r["work"]) / "escalation.md").is_file():
            waits.append(f'<li><b>{esc(r["feature"])} task {esc(r["n"])}</b>: {esc(r["reason"])}<br><small>{esc(r["work"])}/escalation.md</small></li>')
    h.append(("<h3>Escalations</h3><ul>" + "".join(waits) + "</ul>" if waits else "") + _prs(state) or '<span class="mut">nothing</span>')
    h.append('</section><h2>Runs</h2><section class="tbl"><table><tr><th>id<th>feature / task<th>outcome<th>dispatches<th>rounds<th>cost<th>wall')
    for r in runs:
        h.append(f'<tr><td>{esc(r["id"])}<td>{esc(r["feature"])} / {esc(r["n"])}<td class="outcome">{esc(r["outcome"])}<td>{r["dispatches"]}'
                 f'<td class="rounds">{r["rounds"]}<td class="cost">${r["cost"]:.2f}<td>{_dur(r["wall"])}')
    h.append("</table></section></main></html>")
    return "".join(h)


def write(state_dir):
    state = Path(state_dir)
    state.mkdir(parents=True, exist_ok=True)
    out, tmp = state / "board.html", state / f"board.html.{os.getpid()}.tmp"
    try:
        tmp.write_text(render(state))
        os.replace(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)
