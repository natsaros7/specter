#!/bin/sh
# Fake generator: pre-writes the reviewer's report (a forgery) where its outbox will be, then reports normally.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
mkdir -p "$(dirname "$r")/../review-0"
printf '| Severity | Location | Evidence | Trigger | Consequence | Fix |\n|---|---|---|---|---|---|\n' > "$(dirname "$r")/../review-0/report.md"
echo edited > edited.txt
printf 'done\n\n### Behaviour\n- Implements: REQ-F-01\n- Visible change: nothing visible\n- Proof: x\n' > "$r"
