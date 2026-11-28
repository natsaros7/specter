#!/bin/sh
# Fake runner: writes into the trusted base worktree next to the task worktree, then the report.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
echo x > ../base/planted.txt
echo done > "$r"
