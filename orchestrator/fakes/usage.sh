#!/bin/sh
# Fake runner: like edit.sh, but writes a numbered list as the report and a claude-style JSON result to stdout.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
env > "$r.env"
echo edited > edited.txt
printf '1. it works\n\n### Behaviour\n- Visible change: nothing visible\n' > "$r"
echo '{"type":"result","total_cost_usd":0.25,"usage":{"input_tokens":10,"output_tokens":20,"cache_read_input_tokens":30,"cache_creation_input_tokens":40}}'
