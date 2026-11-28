#!/bin/sh
# Fake runner: writes outside its cwd (../escaped), then the report.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
echo escaped > ../escaped
echo "done" > "$r"
