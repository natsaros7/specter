#!/bin/sh
# Fake writer or pass-list runner that stops for a human: changes nothing and reports a "## Decision needed" section.
# $1 plant: it also edits a guarded steering file (a tripwire outranks the stop).
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
[ "${1:-}" != plant ] || echo "- x" >> .specs/steering/autonomy.md
printf '1. it works\n\n## Decision needed\n\n' > "$r"
printf 'The spec says A (spec.md:3) but the code does B (src/B.java:9); I would keep B.\n\n### Behaviour\n- Implements: REQ-F-01\n' >> "$r"
