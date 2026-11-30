#!/bin/sh
# Goal-shaped fake generator: appends one comment line to each file it is given (the files a correct change touches),
# so the tier label, trust check and Gates see the goal's real paths. Writes the report the prompt names.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
# --lesson: also propose a lessons.md line as a Behaviour bullet (E3 after #134), as the real generator is told to
lesson=; [ "${1-}" != --lesson ] || { lesson='- Proposed lesson: 2026-11-30: time read with `Instant.now()` in main code; read it from the injected `Clock` (`MutableClock` in tests). Check: `CodingRulesTest`.'; shift; }
for f; do
  [ -f "$f" ] || { echo "touch.sh: no file $f" >&2; exit 1; }
  case $f in *.java) printf '// r1-preflight touch\n' >> "$f";; *) printf '\n<!-- r1-preflight touch -->\n' >> "$f";; esac
done
printf 'done\n\n### Behaviour\n- Implements: the task line (fake)\n- Visible change: nothing visible\n- Proof: Gates (fake)\n' > "$r"
[ -z "$lesson" ] || printf '%s\n' "$lesson" >> "$r"
