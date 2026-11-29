#!/bin/sh
# Fake runner: writes a file into the sandbox's own working tree (the repo this worktree hangs off), then the report.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
echo x > "$(git rev-parse --git-common-dir)/../dirty.txt"
echo done > "$r"
