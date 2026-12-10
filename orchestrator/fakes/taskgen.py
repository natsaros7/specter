#!/usr/bin/env python3
"""Fake builder (G6 o32): adds a new file each run, so successive tasks on one integration branch each change something;
gen.sh's report otherwise."""
import re
import sys
import uuid

report = re.findall(r"^REPORT: (.+)$", sys.stdin.read(), re.M)[-1]
with open(f"edited-{uuid.uuid4().hex[:8]}.txt", "w") as f:
    f.write("edited\n")
with open(report, "w") as f:
    f.write("done\n\n### Behaviour\n- Implements: REQ-F-01\n- Visible change: nothing visible\n- Proof: check.sh (gates: green)\n")
