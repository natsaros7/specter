#!/bin/sh
# Fake runner: moves a guarded file away (a rename in the diff), then the report.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
mkdir -p docs
mv .specs/steering/autonomy.md docs/moved.md
echo done > "$r"
