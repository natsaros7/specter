#!/usr/bin/env python3
"""Slice 3 batch formation (v090 task 14, [REQ-V090-05]): which ready tasks of one feature may run at once. Offline: it reads the
ready set, each task's Touches bullet and tasks.md, and runs nothing; `plan` prints its answer.
shortcut: the orchestrator has its own Touches rule (REQ-V090-01: no import of kit logic; spec_lint uses the same globs for a
warning only and has no folder rule), upgrade when the kit exposes a parser module."""
import sys
sys.dont_write_bytecode = True
import fnmatch
import posixpath
import re

import core

WILD = re.compile(r"[*?[]")


def paths(line):
    """The paths a Touches line names, or None (the task runs alone) when there is no line or an item names no path. Items split on
    commas and semicolons outside parentheses and backticks; a backticked token outside parentheses is a path, one inside a symbol."""
    if not line:
        return None
    out, item, text, depth, tick, start = [], [], "", 0, False, 0
    for i, ch in enumerate(line + ","):  # the sentinel comma closes the last item
        if ch == "`":
            if tick and not depth and line[start:i].strip():
                item.append(line[start:i])
            tick, start = not tick, i + 1
        elif not tick and ch in "()":
            depth = max(0, depth + (1 if ch == "(" else -1))
        elif not tick and not depth and ch in ",;":
            if not item and text.strip(" ."):  # prose with no path: a file could hide in it
                return None
            out, item, text = out + item, [], ""
            continue
        text += ch
    return out if out and not tick and not depth else None  # an unclosed backtick or parenthesis: the rest was never read


def norm(path):
    """A `<...>` placeholder reads as `*`; a folder (a trailing `/`) as everything under it (fnmatch's `*` crosses `/`); `./`, `..`
    and a leading `/` are folded first, so one file never reads as two."""
    path = re.sub(r"<[^>]*>", "*", path.strip())
    clean = posixpath.normpath(path).lstrip("/")
    return "*" if clean in ("", ".") else clean + "/*" if path.endswith("/") else clean  # `/` or `.`: the whole tree


def overlap(a, b):
    """Pair by pair, with no expansion against the tree, so a new file under a declared folder or glob overlaps it."""
    a, b = norm(a), norm(b)
    if fnmatch.fnmatchcase(a, b) or fnmatch.fnmatchcase(b, a):
        return True
    for x, y in ((a, b), (b, a)):  # a bare name can be anywhere
        if "/" not in x and (fnmatch.fnmatchcase(y.rsplit("/", 1)[-1], x) or WILD.search(y)):
            return True
    if WILD.search(a) and WILD.search(b):
        la, lb = (WILD.split(p, 1)[0] for p in (a, b))
        return la.startswith(lb) or lb.startswith(la)
    return False


def checkbox_lines(tasks_md):
    """{n: line index} of each task's checkbox line (the kit's number grammar): each task PR ticks its own line, and git conflicts on
    changed lines that touch, so two tasks whose lines are adjacent never share a batch (v200's slice 3 amendment)."""
    at = {}
    for i, line in enumerate(tasks_md.splitlines()):
        m = core.kit("spec_graph").NUM.match(line)
        if m:
            at.setdefault(int(m.group(2)), i)
    return at


def form(ready, touches, tasks_md, max_agents):
    """The first batch: ready tasks in number order while they fit, at most max_agents. touches(n) is task n's Touches line or None.
    A task that overlaps one already in waits for a later batch; one with no path list runs alone: it starts a batch only when the
    batch is empty, and closes it."""
    at, batch = checkbox_lines(tasks_md), {}
    for n in sorted(ready):
        if len(batch) == max_agents:
            break
        mine = paths(touches(n))
        if mine is None:
            return list(batch) or [n]
        if not any(abs(at.get(n, -9) - at.get(m, -99)) == 1 or any(overlap(p, q) for p in mine for q in batch[m]) for m in batch):
            batch[n] = mine
    return list(batch)
