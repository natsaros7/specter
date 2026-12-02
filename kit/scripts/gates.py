#!/usr/bin/env python3
"""Run the project's gates in order and print a summary block for the PR description. Python 3.8+, stdlib only.

Usage: python3 .specs/kit/scripts/gates.py [--specs DIR] [--file PATH] | --help
       default DIR = the .specs/ this script is installed in; default PATH = DIR/steering/spec-rules.md

It executes, with `sh -c` from the project root, every command in that Gates table and nothing else: whoever can edit
the table decides what runs. Treat the table like code, and read it before running gates.py on a branch you didn't write.

Reads the first table whose header has a Gate and a Command column (a # column is optional and joins the label).
Each row's Command cell holds exactly one `code span`: that is the command, with \\| read as |. Commands run with
`sh -c` from the folder holding .specs/, in table order.
Exit 0: all green; stdout gets a `### Gates` block: one line per gate (`pass (<last meaningful output line>)`), then
        `tree changed during gates` when a gate changed git status or the diff against HEAD, then
        `commit: <sha>[+dirty]`, taken after the gates ran (`none` outside git), then `verdict: ready (N passed)`.
        ready.py refuses a block whose gates changed the tree: the commit is not what they checked. Stdin is closed.
Exit 1: a gate failed; later gates don't run. stdout gets the same block with `FAIL (exit N)` and `not run` rows and
        `verdict: not ready (F failed, R not run)`; the failing output and `GATE FAILED: <gate> (exit N)` go to stderr.
Opt-in parallel lanes: `"gates_parallel": ["G3", "G6"]` in <specs>/spec-kit.json (ids = the first word of the gate's label)
        runs those rows together, as one step at the first one's place; rows around it stay in order and the block keeps
        table order. A failure in the group lets the rest of the group finish; later rows read `not run`. A lane that
        yields no result counts as FAIL. List only gates that share no writable path (temp dirs, caches, ports). Default:
        every row runs in order.
Exit 2: no file, no table, a row without exactly one code span, or a template placeholder (`<...>`) left in. Nothing
        runs: commands are never guessed.
"""
import importlib.util
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True  # an installed kit must stay free of __pycache__: the kit folder is a trust path, so a .pyc there trips the trust check


def evidence(output):
    """The line a passing gate is quoted by: the last one with a letter or digit once a leading `[INFO]`-style tag is dropped
    (so never a blank, `[INFO] ----` or `=====`), and not one scan_text.py flags (a test library's notice to agents often ends
    the output). If every such line is flagged, the last one: the PR text screen withholds it. `exit 0` when nothing is left."""
    lines = [l.strip() for l in output.splitlines() if re.search(r"[A-Za-z0-9]", re.sub(r"^\s*\[\w+\]", "", l))]
    try:  # sibling script, by path: gates.py also runs with -I, which has no script directory on sys.path
        spec = importlib.util.spec_from_file_location("scan_text", Path(__file__).with_name("scan_text.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        clean = [l for l in lines if not mod.scan(l, [])]
    except Exception:  # noqa: BLE001 - no scanner here: the PR text screen still runs on the line
        clean = lines
    return (clean or lines or ["exit 0"])[-1]


def split_row(line):
    """The cells of one table row, trimmed, with \\| read as |."""
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def gate_rows(text):
    """[(label, command)] from the first Gate/Command table, or None when there is none. Raises ValueError on a row
    whose Command cell doesn't hold exactly one code span."""
    head, rows = None, []
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            if rows:
                break
            head = None
            continue
        cells = split_row(line)
        if head is None:
            head = [c.lower() for c in cells]
            if not ("gate" in head and "command" in head):
                head = False
            continue
        if not head or set("".join(cells)) <= set("-: "):
            continue
        get = lambda name: cells[head.index(name)] if name in head and head.index(name) < len(cells) else ""
        label = " ".join(x for x in (get("#"), get("gate")) if x)
        spans = re.findall(r"`([^`]+)`", get("command"))
        if len(spans) != 1:
            raise ValueError("gate '" + label + "' needs exactly one `command` in its Command cell, found " + str(len(spans)))
        if re.fullmatch(r"<[^<>]*>", spans[0].strip()):
            raise ValueError("gate '" + label + "' still holds the template placeholder " + spans[0])
        rows.append((label, spans[0]))
    return rows or None


def tree(root):
    """git status plus the diff against HEAD: what a run must leave as it found.
    shortcut: an untracked file's content is not compared, only its name; add it if a gate edits untracked files."""
    run = lambda *a: subprocess.run(["git", "-C", str(root)] + list(a), capture_output=True).stdout
    return run("rev-parse", "HEAD") + run("status", "--porcelain") + run("diff", "HEAD")


def commit(root):
    sha = subprocess.run(["git", "-C", str(root), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    if sha.returncode:
        return "none"
    dirty = subprocess.run(["git", "-C", str(root), "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    return sha.stdout.strip() + ("+dirty" if dirty else "")


def execute(root, label, cmd):
    print(">> " + label + ": " + cmd, file=sys.stderr)
    # stdin closed: a gate that prompts fails instead of hanging. shortcut: no timeout, add one if a gate can hang
    return subprocess.run(["sh", "-c", cmd], cwd=str(root), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")


def lane(root, label, cmd):
    """execute() for a parallel lane: a lane that cannot even start is a FAIL, never a missing (green) row."""
    try:
        return execute(root, label, cmd)
    except Exception as err:  # noqa: BLE001
        return subprocess.CompletedProcess(cmd, 1, stdout="gates: lane did not run: " + str(err) + "\n")


def parallel_ids(specs):
    """The gate ids spec-kit.json lists under gates_parallel (none when the file is absent); ValueError when it is not
    a list of strings."""
    try:
        ids = json.loads((specs / "spec-kit.json").read_text()).get("gates_parallel", [])
    except (OSError, ValueError, AttributeError):
        return set()
    if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
        raise ValueError('gates_parallel must be a list of gate ids such as ["G3", "G6"]')
    return set(ids)


USAGE = "usage: gates.py [--specs DIR] [--file PATH] | --help"


def refuse(msg):
    print("gates: " + msg + ". Nothing run", file=sys.stderr)
    return 2


def main(argv):
    if "-h" in argv or "--help" in argv:
        print(__doc__.strip())
        return 0
    specs = Path(__file__).resolve().parents[2]
    rules = None
    for flag in ("--specs", "--file"):
        if flag in argv:
            i = argv.index(flag)
            if i + 1 >= len(argv):
                return refuse(USAGE)
            value, argv = Path(argv[i + 1]).resolve(), argv[:i] + argv[i + 2:]
            specs, rules = (value, rules) if flag == "--specs" else (specs, value)
    if argv:
        return refuse("unknown argument(s) " + " ".join(argv) + "; " + USAGE)
    rules = rules or specs / "steering" / "spec-rules.md"
    try:
        rows = gate_rows(rules.read_text())
    except OSError:
        return refuse("no " + str(rules))
    except ValueError as err:
        return refuse(str(rules) + ": " + str(err))
    if not rows:
        return refuse("no Gates table (| # | Gate | Command |) in " + str(rules) + "; add one, see .specs/kit/templates/steering/spec-rules.md")
    try:
        par = parallel_ids(specs)
    except ValueError as err:
        return refuse(str(specs / "spec-kit.json") + ": " + str(err))
    root, summary, failed, nfail, done = specs.parent, [], 0, 0, {}
    if not root.is_dir():
        return refuse("no project folder " + str(root))
    before = tree(root)
    for label, cmd in rows:
        if failed and label not in done:  # a group lane that already ran reports its own result
            summary.append("- " + label + ": not run")
            continue
        if label.split()[0] in par and label not in done:  # the group starts at its first row; all of it runs now
            group = [r for r in rows if r[0].split()[0] in par]
            with ThreadPoolExecutor(len(group)) as pool:
                done.update(zip([l for l, _ in group], pool.map(lambda r: lane(root, *r), group)))
        run = done.pop(label, None) or execute(root, label, cmd)
        if run.returncode:
            sys.stderr.write(run.stdout)
            print("GATE FAILED: " + label + " (exit " + str(run.returncode) + ")", file=sys.stderr)
            failed, nfail = failed or run.returncode, nfail + 1
            summary.append("- " + label + ": FAIL (exit " + str(run.returncode) + ")")
            continue
        summary.append("- " + label + ": pass (" + evidence(run.stdout) + ")")
    skipped = sum(l.endswith(": not run") for l in summary)  # a gate's output sits inside "pass (...)", so it can't end so
    verdict = "not ready (%d failed, %d not run)" % (nfail, skipped) if failed else "ready (%d passed)" % len(summary)
    changed = "\n- tree changed during gates" if tree(root) != before else ""
    print("### Gates\n" + "\n".join(summary) + changed + "\n- commit: " + commit(root) + "\n- verdict: " + verdict)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
