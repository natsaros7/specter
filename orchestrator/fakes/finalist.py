#!/usr/bin/env python3
"""Fake inspector for the final step (G6 o34), told apart by its prompt. finalist.py <dir>: each proof and final review adds a line to
<dir>/calls; <dir>/proof is check (default) or nothing; <dir>/review holds the coming answers, one word per line, used up from the top:
clean (also when empty), blocker, guarded (a blocker in a guarded file), noparts (no PR text), notable (no table at all)."""
import re
import sys
from pathlib import Path

d, p = Path(sys.argv[1]), sys.stdin.read()
report = Path(re.findall(r"^REPORT: (.+)$", p, re.M)[-1])
HEAD = "| Severity | Location | Evidence | Trigger | Consequence | Fix |\n|---|---|---|---|---|---|\n"
PARTS = """- complexity: trivial

### Final PR section 1
**In one line:** the thing works.

- **For you:** nothing to do but merge.

| Area | Before | After |
|---|---|---|
| the thing | does not work | works |

**See it in action:** the proof below.

**Not in this PR:** None.

### Final PR section 2
- it works: the proof below

### Final PR section 5
1. the new file: it is the change
"""


def said(what, answer):
    with open(d / "calls", "a") as f:
        f.write(what + "\n")
    report.write_text(answer)


def nxt(name):
    f = d / name
    words = f.read_text().split() if f.exists() else []
    f.write_text("\n".join(words[1:]))
    return words[0] if words else ""


if "You prove ONE finished story" in p:
    if nxt("proof") == "nothing":
        said("proof", "### Nothing visible\nOnly a build file changed.\n")
    else:
        said("proof", "### Check\n```ts\ntest('it works', async () => {})\n```\n")
elif "BEGIN OLD REPORT" in p:
    said("reformat", HEAD + PARTS)
elif "You review ONE finished story" in p:
    word = nxt("review")
    row = {"blocker": "| blocker | `scripts/limit.sh:1` | \"one story\" | two stories | the second fails | handle two |\n",
           "guarded": "| blocker | `.specs/steering/spec-rules.md:1` | \"Gates\" | any run | no rules | set them |\n"}.get(word, "")
    said("review", "looks fine" if word == "notable" else HEAD + row + ("" if word in ("noparts", "blocker", "guarded") else PARTS))
elif "pass-list inspector" in p:
    report.write_text("1. it works\n2. it is tested\n")
else:
    report.write_text(HEAD + "- complexity: trivial\n")
