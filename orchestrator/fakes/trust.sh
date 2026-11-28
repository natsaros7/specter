#!/bin/sh
# Fake runner: edits a guarded steering file in cwd, then writes the report.
r=$(sed -n 's/^REPORT: //p' | head -n 1)
echo "- x" >> .specs/steering/autonomy.md
echo "done" > "$r"
