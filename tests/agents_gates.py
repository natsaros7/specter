#!/usr/bin/env python3
"""AGENTS.md's Gates rows G1 to G4 and G6 must run `sh tests/gates.sh --only Gn`, so gates.sh is their one source.

G5 keeps its own command (gates.sh does not run it) and is not checked. Usage: python3 tests/agents_gates.py [FILE]
(default: the repo's AGENTS.md). Exit 0 when every row is right, 1 on a wrong or missing row.
"""
import os
import re
import sys

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "AGENTS.md")
rows = re.findall(r"^\|\s*(G\d)\s*\|.*\|\s*`([^`]*)`\s*\|\s*$", open(path, encoding="utf-8").read(), re.M)
want = {g: "sh tests/gates.sh --only " + g for g in ("G1", "G2", "G3", "G4", "G6")}
bad = ["%s runs `%s`, want `%s`" % (g, c, want[g]) for g, c in rows if g in want and c != want[g]]
bad += ["%s: no row with a `command`" % g for g in want if g not in {g for g, _ in rows}]
for line in bad:
    print("FAIL " + path + ": " + line)
print("agents_gates: " + ("%d FAIL" % len(bad) if bad else "G1 to G4 and G6 run tests/gates.sh"))
sys.exit(1 if bad else 0)
