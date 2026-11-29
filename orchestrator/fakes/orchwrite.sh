#!/bin/sh
# Fake runner: writes a file under orchestrator/, then the report.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
mkdir -p orchestrator; echo x > orchestrator/x
echo done > "$r"
