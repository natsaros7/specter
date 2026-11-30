#!/usr/bin/env python3
"""Print an eval run report's numbers from the orchestrator's journals, so nobody types them.

usage: report_table.py <state-dir> [<run-id>...] [--since <iso>]     (state dir: ~/.specter-run)

Reads <state>/journal/<id>.jsonl and <state>/runs/<id>/{pr.md,dispatch/*.stdout}. All of it is data written by agents'
boxes: every read is capped, nothing is executed, control characters are stripped before anything is printed."""
import json
import math
import os
import re
import sys
from datetime import datetime, timezone

CAP = 8_000_000  # bytes read from one file; the orchestrator keeps at most 2 MB of a .stdout
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
CTRL = re.compile(r"[\x00-\x1f\x7f-\x9f]+")
RED = re.compile(r"Failures: [1-9]|Errors: [1-9]|BUILD FAILURE|<<< (?:FAILURE|ERROR)")
CLASS = re.compile(r"-- in ([\w.$]+)|\[ERROR\]\s+([\w.$]+)\.\w+:\d+")  # Maven's failing class, either line shape
GREEN = re.compile(r"Tests run: \d+, Failures: 0, Errors: 0|BUILD SUCCESS")


def die(msg):
    print(f"report_table: {msg}", file=sys.stderr)
    sys.exit(2)


def clean(v):
    return CTRL.sub(" ", str(v)).replace("|", "/").strip()


def read(path):
    if os.path.islink(path) or not os.path.isfile(path):
        return ""
    with open(path, "rb") as f:
        return f.read(CAP).decode("utf-8", "replace")


def jsonl(path):
    for line in read(path).splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if isinstance(e, dict):
            yield e


def ts(e):
    return datetime.strptime(e["ts"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def mins(sec):
    return f"{int(sec // 60)} min {int(sec % 60)} s"


def red_green(stdout):
    """(failing call, passing call, failing class) for the first failing test run and the first passing one after it, 1-based, or None."""
    uses, red, cls, n = {}, None, "", 0
    for line in stdout.splitlines():
        try:
            e = json.loads(line)
            blocks = e["message"]["content"]
        except (ValueError, KeyError, TypeError):
            continue
        for b in blocks if isinstance(blocks, list) else []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use" and b.get("name") == "Bash":
                n += 1
                uses[b.get("id")] = n
            elif b.get("type") == "tool_result" and b.get("tool_use_id") in uses:
                c = b.get("content")
                text = c if isinstance(c, str) else " ".join(x.get("text", "") for x in c if isinstance(x, dict)) if isinstance(c, list) else ""
                k = uses[b["tool_use_id"]]
                if RED.search(text):
                    if not red:
                        m = next(filter(None, (CLASS.search(x) for x in text.splitlines() if RED.search(x) or x.startswith("[ERROR] "))), None)
                        red, cls = k, (m.group(1) or m.group(2)).rsplit(".", 1)[-1] if m else "class not named"
                elif red and GREEN.search(text):
                    return red, k, cls
    return None


def task(state, rid):
    evs = list(jsonl(f"{state}/journal/{rid}.jsonl"))
    by = lambda name: [e for e in evs if e.get("event") == name]
    start = next(iter(by("task_start")), None)
    end = next(iter(by("pushed") + by("escalated")), None)
    tiers = [e["tier"] for e in by("tier") if isinstance(e.get("tier"), dict)]
    pr = re.search(r"^- verdict: (.+)$", read(f"{state}/runs/{rid}/pr.md"), re.M)
    esc = by("escalated")
    if by("pushed"):
        outcome = "pushed"
    elif esc:
        outcome = f"escalated ({clean(esc[0].get('category', 'no category'))})"
    else:
        outcome = "stopped (no pushed or escalated event)"
    return {
        "id": rid, "start": start, "evs": evs, "by": by,
        "who": f"{clean(start.get('feature'))} {clean(start.get('n'))}" if start else clean(rid),
        "outcome": outcome, "pushed": bool(by("pushed")), "esc": len(esc),
        "tier": f"{clean(tiers[-1].get('tier'))} / {clean(tiers[-1].get('human'))}" if tiers else "n/a",
        "ready": clean(pr.group(1)) if pr else "n/a",
        "disp": len(by("dispatched")),
        "rounds": max([e["round"] for e in by("commit") if isinstance(e.get("round"), int)], default=0),
        "wall": mins((ts(end) - ts(start)).total_seconds()) if start and end else "n/a",
        "costs": [e["total_cost_usd"] for e in by("usage") if isinstance(e.get("total_cost_usd"), (int, float))],
    }


def main(argv):
    args, since, state = argv[1:], None, os.path.expanduser("~/.specter-run")
    if "--since" in args:
        i = args.index("--since")
        try:
            since = datetime.strptime(args[i + 1], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        except (IndexError, ValueError):
            die("--since wants an ISO time like 2026-11-30T10:45:00Z")
        del args[i:i + 2]
    if args:
        state, args = args[0], args[1:]
    for a in args:
        if not ID.fullmatch(a):
            die(f"bad run id {a!r}")
    ids = args or sorted(f[:-6] for f in os.listdir(f"{state}/journal") if f.endswith(".jsonl") and ID.fullmatch(f[:-6]))
    runs = [task(state, i) for i in ids]
    runs = [r for r in runs if r["evs"] and (since is None or (r["start"] and ts(r["start"]) >= since))]
    if not runs:
        die("no journal for those run ids")
    out = ["| Feature task | Outcome | Tier / human | Ready | Dispatches | Fix rounds | Wall | Cost (USD) |", "|---|---|---|---|---|---|---|---|"]
    out += [f"| {r['who']} | {r['outcome']} | {r['tier']} | {r['ready']} | {r['disp']} | {r['rounds']} | {r['wall']} | {math.fsum(r['costs']):.3f} |" for r in runs]
    pushed = [r for r in runs if r["pushed"]]
    goals = {r["start"].get("feature") for r in pushed if r["start"]}
    exact = math.fsum(c for r in runs for c in r["costs"])
    out += ["", f"**Totals: {sum(r['disp'] for r in runs)} dispatches, {exact:.3f} USD exact (sum of the unrounded `usage` costs, not of the rows above), "
            f"{len(pushed)} pushed branches over {len(goals)} goals, {sum(r['esc'] for r in runs)} escalations.**", "",
            "Wall: `task_start` to the `pushed` or `escalated` event, from the journal's `ts` (1 s resolution); n/a when neither exists.",
            "Fix rounds: the highest `round` of a `commit` event. Cost: unrounded per-dispatch `usage` costs, summed, then rounded.", "",
            "### Tool use", "", "| Run | Dispatch | Bash calls | A test failed, then passed (call numbers) |", "|---|---|---|---|"]
    den = masked = lines = withheld = 0
    cov = {"unmasked": 0, "masked": 0, "withheld": 0}
    for r in runs:
        for e in r["by"]("tools"):
            name = clean(e.get("dispatch"))
            counts = e.get("counts") if isinstance(e.get("counts"), dict) else {}
            bash = counts.get("Bash") or 0
            rg = red_green(read(f"{state}/runs/{r['id']}/dispatch/{name}.md.stdout")) if bash and ID.fullmatch(name) else None
            out.append(f"| {r['id']} | {name} | {bash} | {f'{rg[0]} → {rg[1]} ({clean(rg[2])})' if rg else 'not shown'} |")
            if e.get("role") == "reviewer" and isinstance(e.get("denials"), list):
                den += len(e["denials"])
        m, w = r["by"]("masked"), r["by"]("withheld")
        masked, withheld = masked + len(m), withheld + len(w)
        lines += sum(e["lines"] for e in m if isinstance(e.get("lines"), int))
        for e in r["by"]("review"):
            f = f"review-{e.get('round')}.report.md"
            cov["withheld" if any(x.get("file") == f for x in w) else "masked" if any(x.get("file") == f for x in m) else "unmasked"] += 1
    n = sum(cov.values())
    out += ["", "Call numbers are numbered from 1, in the order of the dispatch's `.stdout`: `5 → 12 (X)` is a failing test run naming class X at Bash call 5 (a result with a failure or `BUILD FAILURE`),",
            "then a passing run (`Failures: 0, Errors: 0` or `BUILD SUCCESS`) at call 12, in the same dispatch; `not shown` when there is none. The `tools` event is reported by the box: evidence, not a verdict.",
            "**This is not evidence of a new test failing on the base.** The failing class may be an existing test broken by the change. The report author confirms it from `dispatch/*.stdout`, or writes \"not shown\".", "",
            f"- masked: {masked} ({lines} lines); withheld: {withheld}", f"- reviewer denials: {den}", "",
            "### Inspector coverage (the Builder's report as the reviewer saw it)", "",
            f"unmasked {cov['unmasked']} of {n}, masked {cov['masked']}, withheld {cov['withheld']}"]
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv)
