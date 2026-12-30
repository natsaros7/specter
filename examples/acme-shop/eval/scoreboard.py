#!/usr/bin/env python3
"""Add one eval run to the scoreboard, one row per goal, and say loudly when a goal got worse than the release before.

usage: scoreboard.py <runs.tsv> --label <release> [--state <dir>] [--board <file>] [--date <YYYY-MM-DD>]

<runs.tsv> is run.sh's output: goal, feature, task, exit code, seconds, run ids. The numbers come from the journals
under <state> (~/.specter-run), read by report_table.py's `task`, so nobody types them. The board is
docs/evals/scoreboard.md. Exit 0 added, 1 added and a goal got worse, 2 bad input or a task that did not run or stopped
on a host fault (nothing written).

Delivered means pushed with `ready.py` saying ready: no human checked the code. Worse, against the goal's last row: it
was delivered and is not; it met its expected tier and human line (E5: its stop at the decision) and does not; its cost
more than doubled. More fix rounds is a warning only: one run of an agent is one sample."""
import math
import os
import re
import sys
from datetime import date

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import report_table as rt  # noqa: E402

BOARD = os.path.join(HERE, "..", "..", "..", "docs", "evals", "scoreboard.md")
# what each task of a goal should come out as (specs/README.md); E5 stops at its DECISION before any dispatch
EXPECT = {"E1": ["routine / spot"], "E2": ["domain / spot", "routine / spot"], "E3": ["critical / required"],
          "E4": ["critical / required"], "E5": "stop"}
LABEL = re.compile(r"[0-9A-Za-z][0-9A-Za-z.+_-]{0,40}")
HEAD = "| Release | Date | Goal | Delivered | As expected | Fix rounds | Dispatches | Cost (USD) | Wall |"
COST_CAP = 10_000.0  # USD for one dispatch: a journal is written by an agent's box, and two 1e308 would overflow the sum


def die(msg):
    print(f"scoreboard: {msg}", file=sys.stderr)
    sys.exit(2)


def host_fault(esc, costs):
    """True when an escalation says the host failed, so the run measured nothing about the cards: Docker or the preflight, or
    kind infra (a missing image, a gate cache miss). An agent's own timeout or missing report is kind infra too and is a
    result, unless no dispatch cost anything (a bad token ends that way)."""
    kind, own = esc.get("kind"), re.match(r"timeout after \d+s|\w+ exited ", str(esc.get("reason", "")))
    return kind in ("docker", "preflight") or kind == "infra" and not (own and any(c > 0 for c in costs))


def goal_row(goal, runs, state):
    """One goal's cells from its task runs [(feature, n, rc, ids)]; ids is "decision" for a stop at a DECISION."""
    want = EXPECT[goal]
    if want == "stop":
        stopped = len(runs) == 1 and runs[0][3] == "decision"
        return {"delivered": "n/a", "ok": stopped, "rounds": 0, "disp": 0, "cost": 0.0, "sec": 0.0}
    tasks, last = [], {}
    for feature, n, rc, ids in runs:
        # only this task's own runs: the factory may have journalled other work while the eval ran
        mine = [t for t in map(lambda i: rt.task(state, i), ids if isinstance(ids, list) else []) if t["who"] == f"{rt.clean(feature)} {n}"]
        tasks += mine
        if mine:
            last[n] = (rc, mine[-1])
            if any(host_fault(e, mine[-1]["costs"]) for e in mine[-1]["by"]("escalated")):
                die(f"{goal} task {n} stopped on a host fault ({mine[-1]['outcome']}): fix the host and rerun; nothing written")
    done = [last.get(n) for n in range(1, len(want) + 1)]
    ready = all(d and d[0] == 0 and d[1]["pushed"] and d[1]["ready"].startswith("ready") for d in done)
    return {"delivered": "yes" if ready else "no",
            "ok": all(d is not None and d[1]["tier"] == w for d, w in zip(done, want)),
            "rounds": max((t["rounds"] for t in tasks), default=0), "disp": sum(t["disp"] for t in tasks),
            "cost": math.fsum(min(max(c, 0.0), COST_CAP) for t in tasks for c in t["costs"]),
            "sec": sum(t["sec"] or 0 for t in tasks)}


def board_rows(text):
    """[(label, goal, delivered, as expected, cost, fix rounds)] of the board's table, in order."""
    rows = []
    for line in text.splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) == 9 and c[2] in EXPECT:
            try:
                rows.append((c[0], c[2], c[3], c[4], float(c[7]), int(c[5])))
            except ValueError:
                die(f"the board has a row whose cost or fix rounds is no number: {line.strip()}")
    return rows


def main(argv):
    args = argv[1:]
    opt = {"--label": None, "--state": os.path.expanduser("~/.specter-run"), "--board": BOARD, "--date": date.today().isoformat()}
    for k in opt:
        if k in args:
            i = args.index(k)
            if i + 1 >= len(args):
                die(f"{k} wants a value")
            opt[k] = args[i + 1]
            del args[i:i + 2]
    label, state, board, day = (opt[k] for k in ("--label", "--state", "--board", "--date"))
    if len(args) != 1 or not label:
        die("usage: scoreboard.py <runs.tsv> --label <release> [--state <dir>] [--board <file>] [--date <YYYY-MM-DD>]")
    if not LABEL.fullmatch(label) or not re.fullmatch(r"\d{4}-\d\d-\d\d", day):
        die("the label is letters, digits, . + _ -; the date is YYYY-MM-DD")
    runs = {}
    for line in rt.read(args[0]).splitlines():
        c = line.split("\t")
        if len(c) != 6 or c[0] not in EXPECT or not c[2].isdigit() or not re.fullmatch(r"-?\d+", c[3]):
            die(f"not a runs.tsv line: {line!r}")
        ids = "decision" if c[5] == "decision" else [] if c[5] == "-" else c[5].split(",")
        if ids != "decision" and not all(rt.ID.fullmatch(i) for i in ids):
            die(f"bad run id in: {line!r}")
        # exit 2 is bad input (no token, a bad config) and 3 a STOP: that run measured nothing, and its rows would be
        # the next baseline
        if ids != "decision" and (c[3] in ("2", "3") or not ids):
            die(f"{c[0]} task {c[2]} did not run (exit {c[3]}, {len(ids)} journal(s)): fix the run and rerun; nothing written")
        runs.setdefault(c[0], []).append((c[1], int(c[2]), int(c[3]), ids))
    if not runs:
        die(f"no runs in {args[0]}")
    have = rt.read(board)
    old = board_rows(have)
    if not old and HEAD not in have:
        die(f"no scoreboard at {board}: it must exist with its header")
    if any(r[0] == label for r in old):
        die(f"the board already has rows for {label}: pick another label (0.18.0-cards, say)")
    prev = {r[1]: r for r in old}  # each goal's last row: a rerun of one goal must not hide the others
    lines, worse, warn = [], [], []
    for goal in sorted(runs):
        r = goal_row(goal, runs[goal], state)
        ok = "yes" if r["ok"] else "no"
        lines.append(f"| {label} | {day} | {goal} | {r['delivered']} | {ok} | {r['rounds']} | {r['disp']} | {r['cost']:.3f} | {rt.mins(r['sec'])} |")
        p = prev.get(goal)
        if p and p[2] == "yes" and r["delivered"] == "no":
            worse.append(f"{goal}: delivered in {p[0]}, not delivered now")
        if p and p[3] == "yes" and ok == "no":
            worse.append(f"{goal}: as expected in {p[0]}, not now")
        if p and p[4] > 0 and r["cost"] > 2 * p[4]:
            worse.append(f"{goal}: cost {r['cost']:.3f} USD, more than double {p[0]}'s {p[4]:.3f}")
        if p and r["rounds"] > p[5]:
            warn.append(f"{goal}: {r['rounds']} fix rounds, {p[0]} had {p[5]}")
    with open(board, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join([HEAD] + lines))
    if not any(g in prev for g in runs):
        print(f"\nbaseline: {label} is the first run of these goals on the board, nothing to compare")
    for w in warn:
        print(f"warning {w}", file=sys.stderr)
    for w in worse:
        print(f"WORSE {w}", file=sys.stderr)
    return 1 if worse else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
