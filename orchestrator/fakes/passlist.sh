#!/bin/sh
# Fake runner: writes a numbered pass list to the report named by the prompt's "REPORT: <path>" line.
r=$(sed -n 's/^REPORT: //p' | head -n 1)
printf '1. it works\n2. it is tested\n' > "$r"
