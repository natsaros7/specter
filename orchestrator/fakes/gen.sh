#!/bin/sh
# Fake generator: edits a file in cwd and writes a report with a "### Behaviour" section.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
echo edited > edited.txt
printf 'done\n\n### Behaviour\n- Implements: REQ-F-01\n- Visible change: nothing visible\n- Proof: check.sh (gates: green)\n' > "$r"
