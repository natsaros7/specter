#!/bin/sh
# Fake runner: writes an empty report.
r=$(sed -n 's/^REPORT: //p' | head -n 1)
: > "$r"
