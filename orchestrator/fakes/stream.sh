#!/bin/sh
# Fake runner in claude's `--output-format stream-json` shape: runs the gate's check red, writes edited.txt, runs it green,
# is denied WebFetch, writes a report with a Behaviour section, then prints the result line. $1 big: 2.5 MB on stderr and stdout too.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
[ "${1:-}" != big ] || head -c 2500000 /dev/zero | tr '\0' x >&2
call() { printf '{"type":"assistant","message":{"content":[{"type":"tool_use","id":"%s","name":"%s","input":%s}]}}\n' "$1" "$2" "$3"; }
res() { printf '{"type":"user","message":{"content":[{"type":"tool_result","tool_use_id":"%s","content":"%s","is_error":%s}]}}\n' "$1" "$2" "$3"; }
check() {  # <id> <command json>: runs scripts/check.sh for real and reports it the way the CLI's Bash tool does
  call "$1" Bash "$2"; rc=0; sh scripts/check.sh >/dev/null 2>&1 || rc=$?
  if [ "$rc" = 0 ]; then res "$1" "" false; else res "$1" "Exit code $rc" true; fi
}
pm=; for a in "$@"; do case $a in mode=*) pm=",\"permissionMode\":\"${a#mode=}\"";; esac; done  # mode=X: the init event reports it
printf '{"type":"system","subtype":"init","model":"claude-sonnet-5-5"%s,"tools":["Bash","Write","WebFetch"]}\n' "$pm"
[ "${1:-}" != big ] || { x=$(head -c 100000 /dev/zero | tr '\0' x); i=0; while [ $i -lt 25 ]; do res z "$x" false; i=$((i + 1)); done; }
check t1 '{"command":"sh scripts/check.sh\necho red first"}'
echo edited > edited.txt
call t2 Write '{"file_path":"edited.txt","content":"edited"}'; res t2 "File created" false
check t3 '{"command":"sh scripts/check.sh"}'
call t4 WebFetch '{"url":"https://example.com"}'; res t4 "Permission to use WebFetch has been denied." true
printf 'done\n\n### Behaviour\n- Implements: REQ-F-01\n- Visible change: nothing visible\n- Proof: check.sh (red, then green)\n' > "$r"
printf '%s\n' '{"type":"result","subtype":"success","is_error":false,"total_cost_usd":0.5,"usage":{"input_tokens":1,"output_tokens":2,"cache_read_input_tokens":3,"cache_creation_input_tokens":4},"permission_denials":[{"tool_name":"WebFetch","tool_use_id":"t4","tool_input":{"url":"https://example.com"}}]}'
