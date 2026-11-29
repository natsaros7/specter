#!/bin/sh
# Fake runner: edits the feature requirements, then the report.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
echo "- [REQ-F-02] extra" >> .specs/features/f/requirements.md
echo done > "$r"
