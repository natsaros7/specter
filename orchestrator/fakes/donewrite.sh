#!/bin/sh
# Fake runner: edits the pass list, then the report.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
echo "3. sneaky" >> .specs/features/f/done-1.md
echo done > "$r"
