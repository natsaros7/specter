if sect batch "slice 3 batches: formation (task 14), the plan comment and gate locks, verdict, task_start batch (task 15), v490 tasks 1 to 4"; then
ut=$(python3 -B "$O/tests/batch_test.py" 2>&1) || fail "batch: batch_test.py failed (v090 task 14): $ut"
ut=$(python3 -B "$O/tests/shared_state_test.py" 2>&1) || fail "batch: shared_state_test.py failed (v090 task 15): $ut"
ut=$(python3 -B "$O/tests/ready_test.py" 2>&1) || fail "batch: ready_test.py failed (v490 task 1): $ut"
ut=$(python3 -B "$O/tests/merged_test.py" 2>&1) || fail "batch: merged_test.py failed (v490 task 2): $ut"
ut=$(python3 -B "$O/tests/order_gate_test.py" 2>&1) || fail "batch: order_gate_test.py failed (v490 task 3): $ut"
ut=$(python3 -B "$O/tests/batch_loop_test.py" 2>&1) || fail "batch: batch_loop_test.py failed (v490 task 4): $ut"
fi; if sect batchrun "v490 task 5: a batch end to end, two after: none tasks at once through the organizer and a fake line driver"; then
S="$TMP/batchrun"; mkdir -p "$S"; cp "$F/gh" "$FB/gh"; GL="$HOME/gh.log"; printf '%s\n' tok-secret-br > "$HOME/tok.out"; rm -f "$HOME/tok.rc" "$HOME/gh.labels"
# the story: tasks 1 and 2 need nothing and touch different files, task 3 is the story PR; issue #100 picked, feature f in its marker
fx "$S/t" 'true'
printf '# F-1 — Tasks\n\n- [ ] 1 one · after: none — [REQ-F-01]\n- [ ] 2 two · after: none — [REQ-F-01]\n%s\n' \
  '- [ ] 3 open the story PR · after: 1, 2 — [REQ-F-01]' > "$S/t/.specs/features/f/tasks.md"
printf '\n### Task 1\n- **Touches:** `one.txt`\n\n### Task 2\n- **Touches:** `two.txt`\n' >> "$S/t/.specs/features/f/design.md"
git -C "$S/t" -c user.name=t -c user.email=t@t commit -qam story; mkremote "$S/t"; R=$RMT
for f in prs issues comments events labels; do rm -f "$HOME/gh.$f"; done; rm -f "$GL"; rm -rf "$W/journal" "$W/STOP" "$W/runs" "$W/work"
printf '%s\n' specter:pick specter:escalated specter:follow-up specter:stop > "$HOME/gh.nolabels"
python3 "$F/seed.py" issue '{"labels":["specter:pick"]}'
python3 "$F/seed.py" events 100 \
  '[[{"event":"labeled","label":{"name":"specter:pick"},"created_at":"2026-01-02T00:00:00Z","actor":{"login":"nik","type":"User"}}]]'
python3 "$F/seed.py" comments '{"issue":100,"body":"m\n\n- feature: f\n\n<!-- specter:bot obj=story key=100 -->\n"}'
printf '%s\n' 68719476736 > "$LOG.mem"  # the fake VM's 64 GiB: two 4g boxes fit
cfg6 "/usr/bin/env python3 $F/taskgen.py" edit.sh "/bin/sh $F/rv.sh clean"; plat13
python3 -c 'import json,sys; c=json.load(open(sys.argv[1])); c["max_agents"]=2; json.dump(c,open(sys.argv[1],"w"))' "$C.4"
# orgbr: one organize pass, the journals kept (the driver's passes are one story); sets rc, out, last
orgbr() { _p=$PATH; export PATH="$FB:$PATH" CLAUDE_CODE_OAUTH_TOKEN=tok-box-secret FAKE_DOCKER_LOG="$LOG"
  rc=0; out=$(runpy "$O/organize.py" --config "$C.4" --sandbox "$S/t" 2> "$S/err") || rc=$?; PATH=$_p; unset CLAUDE_CODE_OAUTH_TOKEN FAKE_DOCKER_LOG
  last=$(printf '%s\n' "$out" | tail -n 1); }
prbr() { jq15 prs "[p['number'] for p in d if p['headRefName'] == 'orch/f/task-$1'][0]"; }
# mergebr <pr>: the bar's merge as GitHub makes it, a merge commit of the integration tip and the PR's head; the PR reads merged
mergebr() { _h=$(jq15 prs "[p['headRefName'] for p in d if p['number'] == $1][0]")
  _t=$(git --git-dir="$R" merge-tree --write-tree refs/heads/orch/f/integration "refs/heads/$_h") || fail "batchrun: the bar's merge of #$1 conflicts"
  _c=$(git --git-dir="$R" -c user.name=t -c user.email=t@t commit-tree "$_t" -p refs/heads/orch/f/integration -p "refs/heads/$_h" -m "Merge #$1")
  git --git-dir="$R" update-ref refs/heads/orch/f/integration "$_c"
  python3 -c 'import json,os,sys; f=os.environ["HOME"]+"/gh.prs"; d=json.load(open(f)); d[int(sys.argv[1])-1]["state"]="MERGED"
json.dump(d,open(f,"w"))' "$1"; }
# ev <event> [field]: that event's count in every journal so far, or its field's values
ev() { cat "$W"/journal/*.jsonl | python3 -c 'import json,sys
e=[json.loads(l) for l in sys.stdin if l.strip()]; e=[x for x in e if x.get("event")==sys.argv[1]]
print(len(e) if len(sys.argv)<3 else json.dumps([x.get(sys.argv[2]) for x in e]))' "$@"; }
# a: one pass runs tasks 1 and 2 as one batch, each a child on its own clone, and names task 1's PR for the bar (built on the tip)
orgbr
[ "$rc" = 4 ] && [ "$last" = "bar-merge: #$(prbr 1) feature=f" ] && [ "$(ev batch_start members)" = '[[1, 2]]' ] \
  && [ "$(ev organize_task batch | python3 -c 'import json,sys; b=json.load(sys.stdin); print(len(b), len(set(b)), b[0] is not None)')" = "2 1 True" ] \
  && [ "$(ev organize_task rc)" = '[0, 0]' ] && [ -n "$(prbr 2)" ] && [ "$(ev tip_gates)" = 0 ] \
  || fail "batchrun a: wanted one batch of tasks 1 and 2 and exit 4 naming task 1's PR (rc=$rc): $out $(tail -n 5 "$S/err")"
# b: after the bar merges task 1, task 2's PR sits on the old tip: one order gate, green, names it for the bar; no child
mergebr "$(prbr 1)"; orgbr
[ "$rc" = 4 ] && [ "$last" = "bar-merge: #$(prbr 2) feature=f" ] && [ "$(ev tip_gates)" = 1 ] && [ "$(ev organize_task)" = 2 ] \
  || fail "batchrun b: wanted one order gate and exit 4 naming task 2's PR (rc=$rc): $out $(tail -n 5 "$S/err")"
# c: after the second merge both tasks count as done: the close ticks them in one bot commit on the integration branch
mergebr "$(prbr 2)"; orgbr
tick=$(git --git-dir="$R" log --format=%s refs/heads/orch/f/integration | grep -c '^chore(specs): tick f tasks 1, 2, merged into orch/f/integration$' || true)
[ "$tick" = 1 ] && [ "$(ev close_ticked tasks)" = '[[1, 2]]' ] \
  && git --git-dir="$R" show refs/heads/orch/f/integration:.specs/features/f/tasks.md | grep -q '^- \[x\] 2 two' \
  || fail "batchrun c: wanted the close tick of tasks 1 and 2 (rc=$rc tick=$tick): $out $(tail -n 5 "$S/err")"
rm -f "$LOG.mem"  # a later section's docker info reads nothing again
fi
