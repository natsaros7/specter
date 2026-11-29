#!/bin/sh
# Fake generator: a "### Behaviour" section with a prose line that is not a bullet.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
echo edited > edited.txt
printf 'done\n\n### Behaviour\n- Implements: REQ-F-01\nINJECTED prose line\n- Visible change: nothing visible\n' > "$r"
