#!/usr/bin/env python3
"""Add one eval run to the scoreboard, one row per goal, and say loudly when a goal got worse than the release before.

usage: scoreboard.py <runs.tsv> --label <release> [--state <dir>] [--board <file>] [--date <YYYY-MM-DD>]

<runs.tsv> is run.sh's output: goal, feature, task, exit code, seconds, run ids. The numbers come from the journals
under <state> (~/.specter-run), read by report_table.py's `task`, so nobody types them. The board is
docs/evals/scoreboard.md. Exit 0 added, 1 added and a goal got worse, 2 bad input (nothing written).

Worse, against the same goal's row of the label before: it was delivered and is not; it met its expected tier and human
line (E5: its stop at the decision) and does not; its cost more than doubled. More fix rounds is a warning only: one run
of an agent is one sample."""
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
TOP = f"""# Eval scoreboard

One row per goal for each run of the eval set (`examples/acme-shop/eval/run.sh`, then `scoreboard.py`), newest last. Run
it at a release and after a role card or playbook change. `scoreboard.py` exits 1 when a goal is worse than in the
release above it: delivered before and not now, expected tier and human line met before and not now, or cost more than
doubled. Generated: don't type a row.

{HEAD}
|---|---|---|---|---|---|---|---|---|
"""


def die(msg):
    print(f"scoreboard: {msg}", file=sys.stderr)
    sys.exit(2)


def goal_row(goal, runs, state):
    """One goal's cells from its task runs [(n, rc, ids)]."""
    want = EXPECT[goal]
    if want == "stop":
        ok = len(runs) == 1 and runs[0][1] == 1 and not runs[0][2]
        return {"delivered": "n/a", "ok": ok, "rounds": 0, "disp": 0, "cost": 0.0, "sec": 0.0}
    tasks = [rt.task(state, i) for _, _, ids in runs for i in ids]
    last = {n: rt.task(state, ids[-1]) for n, rc, ids in runs if rc == 0 and ids}
    done = [last.get(n) for n in range(1, len(want) + 1)]
    delivered = all(t and t["pushed"] and t["ready"].startswith("ready") for t in done)
    return {"delivered": "yes" if delivered else "no",
            "ok": all(t is not None and t["tier"] == w for t, w in zip(done, want)),
            "rounds": max((t["rounds"] for t in tasks), default=0), "disp": sum(t["disp"] for t in tasks),
            "cost": math.fsum(c for t in tasks for c in t["costs"]), "sec": sum(t["sec"] or 0 for t in tasks)}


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
    args, opt = argv[1:], {"--label": None, "--state": os.path.expanduser("~/.specter-run"), "--board": BOARD, "--date": date.today().isoformat()}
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
        ids = [] if c[5] == "-" else c[5].split(",")
        if not all(rt.ID.fullmatch(i) for i in ids):
            die(f"bad run id in: {line!r}")
        runs.setdefault(c[0], []).append((int(c[2]), int(c[3]), ids))
    if not runs:
        die(f"no runs in {args[0]}")
    have = rt.read(board)
    old = board_rows(have)
    if any(r[0] == label for r in old):
        die(f"the board already has rows for {label}: pick another label (0.18.0-cards, say)")
    prev_label = old[-1][0] if old else None
    prev = {r[1]: r for r in old if r[0] == prev_label}
    lines, worse, warn = [], [], []
    for goal in sorted(runs):
        r = goal_row(goal, runs[goal], state)
        ok = "yes" if r["ok"] else "no"
        lines.append(f"| {label} | {day} | {goal} | {r['delivered']} | {ok} | {r['rounds']} | {r['disp']} | {r['cost']:.3f} | {rt.mins(r['sec'])} |")
        p = prev.get(goal)
        if p and p[2] == "yes" and r["delivered"] == "no":
            worse.append(f"{goal}: delivered in {prev_label}, not delivered now")
        if p and p[3] == "yes" and ok == "no":
            worse.append(f"{goal}: as expected in {prev_label}, not now")
        if p and p[4] > 0 and r["cost"] > 2 * p[4]:
            worse.append(f"{goal}: cost {r['cost']:.3f} USD, more than double {prev_label}'s {p[4]:.3f}")
        if p and r["rounds"] > p[5]:
            warn.append(f"{goal}: {r['rounds']} fix rounds, {prev_label} had {p[5]}")
    worse += [f"{g}: ran in {prev_label}, missing from this run" for g in sorted(set(prev) - set(runs))]
    with open(board, "a", encoding="utf-8") as f:
        f.write(("" if have.strip() else TOP) + "\n".join(lines) + "\n")
    print("\n".join([HEAD] + lines))
    if not prev:
        print(f"\nbaseline: {label} is the first run on the board, nothing to compare")
    for w in warn:
        print(f"warning {w}", file=sys.stderr)
    for w in worse:
        print(f"WORSE {w}", file=sys.stderr)
    return 1 if worse else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
