#!/bin/sh
# Fake runner: edits a file in cwd, writes its env and the report named by the prompt's "REPORT: <path>" line, which ends in a
# "### Behaviour" section (REQ-V280-06 halts a writer without one); $1 nobeh: no Behaviour section.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
env > "$r.env"
echo edited > edited.txt
case ${1:-} in
  nobeh) echo "done" > "$r";;
  *) printf 'done\n\n### Behaviour\n- Implements: REQ-F-01\n- Visible change: nothing visible\n- Proof: check.sh\n' > "$r";;
esac
