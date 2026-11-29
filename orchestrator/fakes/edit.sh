#!/bin/sh
# Fake runner: edits a file in cwd, writes its env and the report named by the prompt's "REPORT: <path>" line.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
env > "$r.env"
echo edited > edited.txt
echo "done" > "$r"
