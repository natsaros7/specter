"""Fake inspector (G6 o11, #477): Python, because agents never write .sh files. Reads the prompt's last `REPORT: <path>` line.
As the pass-list runner (its outbox starts with `passlist`) it writes a numbered list whose check quotes `nosuch:design.md:152`,
a citation spec_lint --cites fails and no build can cure (an unknown repo prefix); mode ($1) once: the retry (outbox
`passlist-cites`) writes a clean list; twice: it stays bad; newfile: the list cites a file the build will create, a FAIL the
check leaves to the gates. Any other dispatch (the review) gets a plain report."""
import sys
from pathlib import Path

mode = sys.argv[1]
report = Path([l[len("REPORT: "):] for l in sys.stdin.read().splitlines() if l.startswith("REPORT: ")][-1])
name = report.parent.name
bad = "1. it works\n2. no `nosuch:design.md:152` or similar remains\n"
if not name.startswith("passlist"):
    report.write_text("done\n")
elif mode == "newfile":
    report.write_text("1. it works\n2. `docs/new.md:3` says hello\n")
else:
    report.write_text("1. it works\n2. no stale line cite remains\n" if mode == "once" and name == "passlist-cites" else bad)
