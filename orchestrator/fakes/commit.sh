#!/bin/sh
# Fake runner: commits an edit in cwd, then writes the report.
r=$(sed -n 's/^REPORT: //p' | head -n 1)
echo committed > committed.txt
git add committed.txt
git -c user.name=fake -c user.email=fake@fake commit -q -m "fake: commit"
echo "done" > "$r"
