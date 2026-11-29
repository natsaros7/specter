#!/bin/sh
# Fake runner: writes a pass list, then drops the STOP file (a human stopping the run mid-way).
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
printf '1. it works\n' > "$r"
touch "$HOME/.specter-run/STOP"
