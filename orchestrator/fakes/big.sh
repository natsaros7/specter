#!/bin/sh
# Fake generator: a report over the 1 MB cap.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
head -c 1100000 /dev/zero | tr '\0' a > "$r"
