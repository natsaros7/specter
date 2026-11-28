#!/bin/sh
# Fake runner: writes an empty report.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
: > "$r"
