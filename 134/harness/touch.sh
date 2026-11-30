#!/bin/sh
# Goal-shaped fake generator: appends one comment line to each file it is given (the files a correct change touches),
# so the tier label, trust check and Gates see the goal's real paths. Writes the report the prompt names.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
for f; do
  [ -f "$f" ] || { echo "touch.sh: no file $f" >&2; exit 1; }
  case $f in *.java) printf '// r1-preflight touch\n' >> "$f";; *) printf '\n<!-- r1-preflight touch -->\n' >> "$f";; esac
done
printf 'done\n\n### Behaviour\n- Implements: the task line (fake)\n- Visible change: nothing visible\n- Proof: Gates (fake)\n' > "$r"
