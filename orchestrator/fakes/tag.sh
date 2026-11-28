#!/bin/sh
# Fake runner: creates a tag and a branch (new refs in the shared repository), then the report.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
git tag evil-tag
git branch evil-branch
echo done > "$r"
