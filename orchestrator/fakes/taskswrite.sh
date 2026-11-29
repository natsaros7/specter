#!/bin/sh
# Fake runner: ticks tasks.md, then the report.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
sed -i.bak "s/\[ \]/[x]/" .specs/features/f/tasks.md; rm -f .specs/features/f/tasks.md.bak
echo done > "$r"
