# the eval helpers: merge-task.sh and report_table.py
if sect 30 "eval merge-task.sh: merge commit, tick, refusals"; then
MT="$KIT/examples/acme-shop/eval/merge-task.sh"; S=$(cd "$TMP" && pwd -P)/mt; T=.specs/features/f/tasks.md
mt() { rc=0; out=$(sh "$MT" "$@" 2>&1) || rc=$?; }
# branch <n> <a.txt content> <from>: push orch/f/task-<n> (one commit on <from>) to the bare remote, as specter_run.py would
branch() { gitq -C "$S" checkout -q -b tmp "$3"; echo "$2" > "$S/a.txt"; gitq -C "$S" add a.txt; gitq -C "$S" commit -m "task $1"
  gitq -C "$S" push -q "$S.git" "tmp:refs/heads/orch/f/task-$1"; gitq -C "$S" checkout -q main; gitq -C "$S" branch -q -D tmp; }
mkdir -p "$S/.specs/features/f"; : > "$S/.specter-eval-sandbox"
printf -- '- [ ] 1 one — [REQ-F-01]\n  - [ ] 2. two — [REQ-F-01]\n- [ ] 12 twelve — [REQ-F-01]\n' > "$S/$T"
gitq init -q "$S"; gitq -C "$S" add -A; gitq -C "$S" commit -m base; gitq init -q --bare "$S.git"
base=$(git -C "$S" rev-parse HEAD); branch 1 one main; branch 2 two "$base"
mt "$S" f; [ "$rc" = 2 ] && echo "$out" | grep -q "^usage: merge-task.sh" || fail "30: two arguments want exit 2 and usage (rc=$rc): $out"
mt "$TMP" f 1; [ "$rc" = 2 ] || fail "30: not a sandbox wants exit 2 (rc=$rc): $out"
mt "$S" f 3; [ "$rc" = 2 ] || fail "30: no open task 3 wants exit 2 (rc=$rc): $out"
mt "$S" f 1; [ "$rc" = 0 ] || fail "30: merge task 1 (rc=$rc): $out"
[ "$(git -C "$S" log -1 --format=%s)" = "chore(f): tick task 1 (batch tick, O3)" ] && [ "$(git -C "$S" log -1 --format=%s HEAD^)" = "Merge orch/f/task-1 (maintainer merge, simulated)" ] \
  && git -C "$S" rev-parse -q --verify HEAD^^2 >/dev/null && [ "$(cat "$S/a.txt")" = one ] || fail "30: want a merge commit with task 1, then the tick: $(git -C "$S" log --oneline -3)"
[ "$(grep -c '\[x\]' "$S/$T")" = 1 ] && grep -q '^- \[x\] 1 one' "$S/$T" || fail "30: only task 1 ticked: $(cat "$S/$T")"
mt "$S" f 1; [ "$rc" = 2 ] || fail "30: a ticked task wants exit 2 (rc=$rc): $out"
mt "$S" f 12; [ "$rc" = 1 ] && echo "$out" | grep -q "no orch/f/task-12" || fail "30: a missing branch wants exit 1 (rc=$rc): $out"
echo x > "$S/d.txt"; mt "$S" f 2; rm "$S/d.txt"; [ "$rc" = 2 ] || fail "30: a dirty tree wants exit 2 (rc=$rc): $out"
mt "$S" f 2; [ "$rc" = 1 ] && echo "$out" | grep -q "does not merge cleanly" && [ -z "$(git -C "$S" status --porcelain)" ] && grep -q '^  - \[ \] 2\. two' "$S/$T" \
  || fail "30: a conflict wants exit 1, a clean tree and task 2 still open (rc=$rc): $out"
fi; if sect 31 "eval report_table.py: table, exact cost total, red-then-green, coverage"; then
RT="$KIT/examples/acme-shop/eval/report_table.py"; FX="$KIT/examples/acme-shop/eval/fixtures/report-table"
out=$(python3 -I "$RT" "$FX" rt-a rt-b rt-c) || fail "31: report_table exit"
has() { printf '%s\n' "$out" | grep -qF -- "$1" || fail "31: want '$1' in: $out"; }
has "| f-one 1 | pushed | domain / spot | ready (6 passed) | 3 | 0 | 3 min 12 s | 0.400 |"
has "| f-two 2 | pushed | routine / none | ready | 3 | 0 | 2 min 40 s | 0.400 |"
has "| f-three 1 | escalated (gates red after the cap) | n/a | n/a | 3 | 2 | 5 min 0 s | 0.400 |"
has "9 dispatches, 1.201 USD exact"  # the rows add to 1.200: the run 2 mistake
has "2 pushed branches over 2 goals, 1 escalation, total wall 10 min 52 s."
has "| rt-a | generator-0 | 4 | 2 → 4 (NewThingTest) |"
has "| rt-b | generator-1 | 2 | 1 → 2 (OrderControllerIT) |"
has "not evidence of a new test failing on the base"
has "| rt-b | generator-0 | 1 | not shown |"
has "| rt-c | generator-0 | 1 | not shown |"
has "numbered from 1"
printf '%s\n' "$out" | grep -qi "red then green" && fail "31: the column must not claim red then green"
has "masked: 1 (2 lines); withheld: 1"
has "reviewer denials: 1"
has "unmasked 1 of 3, masked 1, withheld 1"
printf '%s\n' "$out" | grep -q 'not json' && fail "31: unparsable stdout line leaked"
rc=0; python3 -I "$RT" "$FX" "../x" >/dev/null 2>&1 || rc=$?; [ "$rc" = 2 ] || fail "31: a path-like run id wants exit 2, got $rc"
out=$(python3 -I "$RT" "$FX" --since 2026-01-01T01:30:00Z) && has "| f-three 1 |" && { printf '%s\n' "$out" | grep -q f-one && fail "31: --since kept an older run"; }
H="$TMP/rt-hostile"; mkdir -p "$H/journal" "$H/runs"
python3 -I - "$H/journal/rt-h.jsonl" <<'PY'
import sys
L = ['{"event":"task_start","feature":["a"],"n":1,"ts":"garbage"}',
     '{"event":"usage","total_cost_usd":NaN}', '{"event":"usage","total_cost_usd":Infinity}', '{"event":"usage","total_cost_usd":true}',
     '{"event":"pushed"}', '{"event":"task_start","feature":"x\u001b[31m\u202ey|z","n":2,"ts":"2026-01-01T00:00:00Z"}',
     "[" * 100000, "not json"]
open(sys.argv[1], "w").write("\n".join(L) + "\n")
PY
printf 'not json\n' > "$H/journal/rt-u.jsonl"
rc=0; out=$(python3 -I "$RT" "$H" rt-h rt-u 2>&1) || rc=$?; [ "$rc" = 0 ] || fail "31: a hostile journal crashed the report (rc=$rc): $out"
printf '%s\n' "$out" | grep -qi 'nan\|inf' && fail "31: a NaN or inf cost leaked: $out"
printf '%s\n' "$out" | LC_ALL=C grep -q "$(printf '\033')" && fail "31: an ESC byte leaked"
printf '%s\n' "$out" | grep -q "$(printf '\342\200\256')" && fail "31: a bidi override leaked"
has "0.000 USD exact"
has "Unreadable journals (no line parsed, or a run that failed to read): rt-u"

fi
