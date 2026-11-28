#!/usr/bin/env python3
"""Sort a change's files into hot spot, logic and mechanical, and print a `### Where to look` block. Python 3.8+, stdlib only.

Usage: python3 .specs/kit/scripts/sort_diff.py --range BASE...HEAD [--specs DIR] [--json]
       default DIR = the .specs/ this script is installed in

A reviewer reads the hot spots and the logic; the mechanical files are folded with the reason each is mechanical.
Per file, first match wins: hot (a path the autonomy profile guards, or a `hot_globs` glob), generated (`generated_globs`),
logic (deleted, binary), mechanical (pure rename, whitespace only, imports only, version bump), else logic: a file it
cannot prove mechanical is logic. Hot beats mechanical. It never lowers a tier and feeds no cap; it only orders the review.
Hot spots also list their changed line ranges on the head side.
Config: `hot_globs` (replaces the built-in list) and `generated_globs` (default []) in spec-kit.json, read as committed at
the base and never from the change under review, so a change cannot declare itself generated. The profile is read at the
base too; without one only the always-guarded paths are hot.
--json prints {"files": [...], "mechanical_lines", "logic_lines", "hot_lines"}.
Exit 0: block printed. Exit 2: bad argument, unreadable profile or config, or a git failure, message on stderr.

shortcut: per file, not per hunk; a file with one logic hunk is all logic. Per-hunk when mechanical files with a stray
logic line start hiding real changes in the eval reports.
shortcut: copies are not detected (an added file is logic); renames only at similarity 100.
"""
import argparse
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tiers  # noqa: E402
from pathlib import Path  # noqa: E402

HOT = ["*.proto", "*.sql", "*/db/migration/*", "*openapi*", "*/security/*", "*Security*", "*/auth/*", "*Auth*", "*Crypto*",
       "Dockerfile*", ".github/*", "*/helm/*", "*application*.yml", "*application*.yaml", "*application*.properties"]
IMPORT = re.compile(r"^\s*(import\s|from\s+\S+\s+import\s|package\s|using\s)")
VERSION = re.compile(r'<version>[^<]*</version>|<[\w.-]+\.version>[^<]*</[\w.-]+\.version>|"version"\s*:')
BUILD = ("pom.xml", "build.gradle", "build.gradle.kts", "package.json")
HUNK = re.compile(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@")
QUIET = (*tiers.SUBS, "--no-ext-diff", "--no-textconv", "-M100%")


def refuse(msg):
    print("sort_diff: " + msg, file=sys.stderr)
    return 2


def diff(top, base, head, path, *flags):
    """-U0 diff of one file (literal path), header included: a mode change has a header and no hunk."""
    out = tiers.git(top, "--literal-pathspecs", "diff", *QUIET, "-U0", *flags, base, head, "--", path)
    if out is None:
        raise ValueError("git diff failed for " + path)
    return out


def patch(top, base, head, path):
    """The hunks only, so a header line is never read as content."""
    out = diff(top, base, head, path)
    return out[out.find("@@"):] if "@@" in out else ""


def changed(text):
    return [l for l in text.splitlines() if l[:1] in "+-" and l[1:].strip()]


def ranges(text):
    out = []
    for l in text.splitlines():
        m = HUNK.match(l)
        if m:
            start, n = int(m.group(1)), 1 if m.group(2) is None else int(m.group(2))
            out.append([start, start + n - 1] if n else [start, None])  # None end: a pure deletion after line `start`
    return out


def listing(top, base, head):
    """{path: {...}} from one numstat and one name-status, both -z and rename-aware."""
    ns = tiers.gitz(top, "--literal-pathspecs", "diff", *QUIET, "-z", "--numstat", base, head)
    st = tiers.gitz(top, "--literal-pathspecs", "diff", *QUIET, "-z", "--name-status", base, head)
    if ns is None or st is None:
        raise ValueError("git diff failed in " + str(top))
    rows, i, counts = [], 0, {}
    while i < len(ns):
        a, d, path = ns[i].split("\t", 2)
        i += 1
        if not path:  # a rename: the next two entries are old and new
            path, i = ns[i + 1], i + 2
        counts[path] = (None, None) if a == "-" else (int(a), int(d))
    i = 0
    while i < len(st):
        code = st[i][0]
        old, new = (st[i + 1], st[i + 2]) if code in "RC" else (st[i + 1], st[i + 1])
        i += 3 if code in "RC" else 2
        rows.append({"path": new, "old_path": old, "status": st[i - (3 if code in "RC" else 2)], "added": counts[new][0], "deleted": counts[new][1]})
    return rows


def sort_files(root, base, head, config, guarded):
    top = tiers.git(root, "rev-parse", "--show-toplevel") or str(root)
    hot, gen = config["hot_globs"], config["generated_globs"]
    out = []
    for r in listing(top, base, head):
        path, code = r["path"], r["status"][0]
        g = tiers.hit(path, guarded) or tiers.hit(r["old_path"], guarded)
        h = None if g else tiers.hit(path, hot) or tiers.hit(r["old_path"], hot)
        gn = None if g or h else tiers.hit(path, gen)
        r["ranges"] = []
        if g or h:
            cls, why = "hot", "guarded path" if g else "hot glob " + h
            if code != "D" and r["added"] is not None:
                r["ranges"] = ranges(patch(top, base, head, path))
        elif gn:
            cls, why = "mechanical", "generated " + gn
        elif code == "D" or r["added"] is None:
            cls, why = "logic", "deleted" if code == "D" else "binary"
        elif code == "R":
            cls, why = "mechanical", "pure rename"
        else:
            cls, why = "logic", "logic"
            body = patch(top, base, head, path)
            if code != "A" and not diff(top, base, head, path, "-w", "--ignore-blank-lines"):
                cls, why = "mechanical", "whitespace only"
            elif body and all(IMPORT.match(l[1:]) for l in changed(body)) and changed(body):
                cls, why = "mechanical", "imports only"
            elif os.path.basename(path) in BUILD and changed(body) and all(VERSION.search(l) for l in changed(body)):
                cls, why = "mechanical", "version bump"
        r["class"], r["reason"] = cls, why
        out.append(r)
    return out


def q(path):
    return "`" + re.sub(r"[`\x00-\x1f\x7f]", "?", path) + "`"


def entry(r):
    n = "(binary)" if r["added"] is None else "(+%d -%d)" % (r["added"], r["deleted"])
    line = "- " + q(r["path"]) + (" (was " + q(r["old_path"]) + ")" if r["old_path"] != r["path"] else "")
    if r["ranges"]:
        line += " lines " + ", ".join(
            "%d (deleted)" % a if b is None else str(a) if a == b else "%d-%d" % (a, b) for a, b in r["ranges"])
    return line + " " + n + (": " + r["reason"] if r["class"] != "logic" else "")


def total(rows):
    return sum((r["added"] or 0) + (r["deleted"] or 0) for r in rows)


def head_line(rows, title):
    plural = "file" if len(rows) == 1 else "files"
    return "%s (%d %s, +%d -%d):" % (title, len(rows), plural, sum(r["added"] or 0 for r in rows), sum(r["deleted"] or 0 for r in rows))


def render(rows):
    by = {c: [r for r in rows if r["class"] == c] for c in ("hot", "logic", "mechanical")}
    out = ["### Where to look"]
    for c, title, none in (("hot", "Hot spots, read these", "Hot spots: none."), ("logic", "Logic", "Logic: none.")):
        out += [head_line(by[c], title)] + [entry(r) for r in by[c]] if by[c] else [none]
    m = by["mechanical"]
    if m:
        out += [head_line(m, "Mechanical, folded"), "<details><summary>%d mechanical files</summary>" % len(m), ""]
        out += [entry(r) for r in m] + ["</details>"]
    else:
        out.append("Mechanical: none.")
    return "\n".join(out)


def read_config(root, base, cfg):
    try:
        text = tiers.profile_at(root, base, cfg)
        conf = json.loads(text) if text else {}
    except ValueError as err:
        raise ValueError("cannot read " + cfg + " at " + base[:7] + ": " + str(err))
    if not isinstance(conf, dict):
        raise ValueError(cfg + " at " + base[:7] + ": not a JSON object")
    out = {"hot_globs": HOT, "generated_globs": []}
    for k in out:
        v = conf.get(k, out[k])
        if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
            raise ValueError(cfg + " at " + base[:7] + ": " + k + " must be a list of glob strings")
        out[k] = v
    return out


def main(argv):
    ap = argparse.ArgumentParser(prog="sort_diff.py", description="Sort a change into hot spot, logic and mechanical.")
    ap.add_argument("--range", required=True, help="BASE...HEAD")
    ap.add_argument("--specs", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    a, sep, b = args.range.partition("...")
    if not sep or not a or not b or "." in (a[:1], b[:1]):
        return refuse("--range needs BASE...HEAD")
    specs = Path(args.specs).resolve()
    root = specs.parent
    try:
        a, head = tiers.end_commit(root, a), tiers.end_commit(root, b)
        base = tiers.git(root, "merge-base", a, head) if a and head else None
        if not base:
            return refuse("cannot resolve --range " + args.range + " in " + str(root))
        prefix = tiers.git(root, "rev-parse", "--show-prefix") or ""
        rel = (specs / "steering" / "autonomy.md").relative_to(root).as_posix()
        text = tiers.profile_at(root, base, rel) or ""
        guarded = tiers.guarded_globs(text, rel)
        guarded += [prefix + g for g in guarded] if prefix else []
        rows = sort_files(root, base, head, read_config(root, base, specs.name + "/spec-kit.json"), guarded)
    except (ValueError, OSError) as err:
        return refuse(str(err.args[0]) if err.args else repr(err))
    if args.json:
        sums = {c + "_lines": total([r for r in rows if r["class"] == c]) for c in ("mechanical", "logic", "hot")}
        print(json.dumps(dict(files=rows, **sums), indent=1))
    else:
        print(render(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
