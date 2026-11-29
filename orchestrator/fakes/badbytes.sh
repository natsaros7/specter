#!/bin/sh
# Fake runner: a report that is not UTF-8.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
printf '\377\376 done\n' > "$r"
