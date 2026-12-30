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
if sect 31b "eval scoreboard.py: one row per goal from the journals, and exit 1 when a goal got worse"; then
SB="$KIT/examples/acme-shop/eval/scoreboard.py"; FX="$KIT/examples/acme-shop/eval/fixtures/report-table"; B="$TMP/board.md"; ST=$FX
sed '/^|---/q' "$KIT/docs/evals/scoreboard.md" > "$B"; grep -q '^| Release | Date | Goal ' "$B" || fail "31b: the repo's board has no header"
sb() { rc=0; out=$(python3 -I "$SB" "$@" --state "$ST" --board "$B" --date 2026-01-02 2>&1) || rc=$?; }
has() { printf '%s\n' "$out" | grep -qF -- "$1" || fail "31b: want '$1' in: $out"; }
rows() { grep -c "^| $1 " "$B" || true; }
# rt-a is f-one task 1 (pushed, domain / spot), rt-b f-two task 2 (pushed, routine / none), rt-c f-three task 1 (escalated)
printf 'E1\tf-three\t1\t1\t300\trt-c\nE2\tf-one\t1\t0\t192\trt-a,rt-c\nE2\tf-two\t2\t0\t160\trt-b\nE5\tf\t1\t2\t6\tdecision\n' > "$TMP/r1.tsv"
sb "$TMP/r1.tsv" --label 0.1.0; [ "$rc" = 0 ] || fail "31b: a first run is the baseline, exit 0 (rc=$rc): $out"
has "| 0.1.0 | 2026-01-02 | E1 | no | no | 2 | 3 | 0.400 | 5 min 0 s |"
# rt-c appeared while E2's task 1 ran but is another task's journal: not counted. Task 2 came out routine / none, not routine / spot
has "| 0.1.0 | 2026-01-02 | E2 | yes | no | 0 | 6 | 0.801 | 5 min 52 s |"
has "| 0.1.0 | 2026-01-02 | E5 | n/a | yes | 0 | 0 | 0.000 | 0 min 0 s |"
has "baseline: 0.1.0 is the first run of these goals on the board"
[ "$(rows 0.1.0)" = 3 ] || fail "31b: the board wants three rows: $(cat "$B")"
sb "$TMP/r1.tsv" --label 0.1.0
[ "$rc" = 2 ] && [ "$(rows 0.1.0)" = 3 ] || fail "31b: a label already on the board wants exit 2 and no row (rc=$rc): $out"
printf 'E3\tf-one\t1\t0\t192\trt-a\n' > "$TMP/r1b.tsv"  # one goal rerun between releases must not hide the others from the next run
sb "$TMP/r1b.tsv" --label 0.1.0-cards; [ "$rc" = 0 ] || fail "31b: a rerun of one new goal (rc=$rc): $out"
printf 'E1\tf-three\t1\t1\t300\trt-c\nE2\tf-one\t1\t0\t192\trt-a\nE5\tf\t1\t1\t6\trt-c\n' > "$TMP/r2.tsv"  # E2 stops after task 1; E5 did not stop
sb "$TMP/r2.tsv" --label 0.2.0; [ "$rc" = 1 ] || fail "31b: a worse goal wants exit 1 (rc=$rc): $out"
has "WORSE E2: delivered in 0.1.0, not delivered now"
has "WORSE E5: as expected in 0.1.0, not now"
printf '%s\n' "$out" | grep -q "WORSE E1" && fail "31b: E1 was not delivered before either, so it is not worse: $out"
[ "$(rows 0.2.0)" = 3 ] || fail "31b: a worse run is still recorded"
# a task that did not run (no token: exit 2; STOP: exit 3; no journal) measured nothing: no row, or it would be the next baseline
for bad in 'E1\tf-three\t1\t2\t1\t-' 'E1\tf-three\t1\t3\t1\trt-c' 'E1\tf-three\t1\t0\t1\t-' 'E2\tf\t1\t0\t192\t../x' 'E9\tf\t1\t0\t1\trt-a'; do
  printf "$bad\\n" > "$TMP/bad.tsv"; sb "$TMP/bad.tsv" --label 0.9.0
  [ "$rc" = 2 ] && [ "$(rows 0.9.0)" = 0 ] || fail "31b: '$bad' wants exit 2 and no row (rc=$rc): $out"
done
sb "$TMP/r1.tsv" --label 'a|b'; [ "$rc" = 2 ] || fail "31b: a label with a pipe wants exit 2 (rc=$rc)"
rc=0; python3 -I "$SB" "$TMP/r1.tsv" --label 1.0.0 --state "$FX" --board "$TMP/none.md" >/dev/null 2>&1 || rc=$?
[ "$rc" = 2 ] && [ ! -e "$TMP/none.md" ] || fail "31b: a missing board wants exit 2 and no file (rc=$rc)"
# cost and fix rounds, from journals written here: the tier is the escalated run's own, and a hostile cost neither crashes nor counts
ST="$TMP/sb-state"; mkdir -p "$ST/journal"; sed '/^|---/q' "$KIT/docs/evals/scoreboard.md" > "$B"
j() { f="$ST/journal/$1.jsonl"; shift; printf '%s\n' '{"event":"task_start","feature":"g","n":1,"ts":"2026-01-01T00:00:00Z"}' \
  '{"event":"tier","tier":{"tier":"critical","human":"required"}}' "$@" > "$f"; }
j c1 '{"event":"usage","total_cost_usd":0.4}' '{"event":"escalated","category":"x","ts":"2026-01-01T00:01:00Z"}'
j c2 '{"event":"usage","total_cost_usd":0.9}' '{"event":"commit","round":1}' '{"event":"escalated","category":"x","ts":"2026-01-01T00:01:00Z"}'
j c0 '{"event":"dispatched"}' '{"event":"escalated","category":"infra fault","kind":"infra","ts":"2026-01-01T00:00:02Z"}'
printf 'E3\tg\t1\t1\t2\tc0\n' > "$TMP/c0.tsv"; sb "$TMP/c0.tsv" --label 0.9.9
[ "$rc" = 2 ] && [ "$(rows 0.9.9)" = 0 ] && has "stopped on a host fault" || fail "31b: an infra stop wants exit 2 and no row (rc=$rc): $out"
TO='"reason":"timeout after 900s (builder)"'
for k in '"kind":"docker"' '"kind":"preflight"' '"kind":"infra","reason":"gate cache miss"' "\"kind\":\"infra\",$TO"; do  # host faults
  c='{"event":"usage","total_cost_usd":0.3}'; [ "$k" = "\"kind\":\"infra\",$TO" ] && c='{"event":"usage","total_cost_usd":0}'
  j c5 "$c" "{\"event\":\"escalated\",\"category\":\"x\",$k,\"ts\":\"2026-01-01T00:01:00Z\"}"
  printf 'E4\tg\t1\t1\t60\tc5\n' > "$TMP/c5.tsv"; sb "$TMP/c5.tsv" --label 0.9.7
  [ "$rc" = 2 ] && has "stopped on a host fault" || fail "31b: a host fault ($k) must write nothing (rc=$rc): $out"
done
j c4 '{"event":"usage","total_cost_usd":0.3}' "{\"event\":\"escalated\",\"category\":\"infra fault\",\"kind\":\"infra\",$TO,\"ts\":\"2026-01-01T00:01:00Z\"}"
printf 'E4\tg\t1\t1\t60\tc4\n' > "$TMP/c4.tsv"; sb "$TMP/c4.tsv" --label 0.9.8  # a timeout after paid work is a result
[ "$rc" = 0 ] && has "| 0.9.8 | 2026-01-02 | E4 | no | yes | 0 | 0 | 0.300 |" || fail "31b: an infra stop after paid work is scored (rc=$rc): $out"
j c3 '{"event":"usage","total_cost_usd":1e308}' '{"event":"usage","total_cost_usd":1e308}' '{"event":"usage","total_cost_usd":-5}'
printf 'E3\tg\t1\t1\t60\tc1\n' > "$TMP/c1.tsv"; sb "$TMP/c1.tsv" --label 1.0.0; [ "$rc" = 0 ] || fail "31b: cost baseline (rc=$rc): $out"
has "| 1.0.0 | 2026-01-02 | E3 | no | yes | 0 | 0 | 0.400 | 1 min 0 s |"  # escalated at review, but its tier was the expected one
printf 'E3\tg\t1\t1\t60\tc2\n' > "$TMP/c2.tsv"; sb "$TMP/c2.tsv" --label 1.1.0; [ "$rc" = 1 ] || fail "31b: a doubled cost wants exit 1 (rc=$rc): $out"
has "WORSE E3: cost 0.900 USD, more than double 1.0.0's 0.400"
has "warning E3: 1 fix rounds, 1.0.0 had 0"
printf 'E3\tg\t1\t1\t60\tc3\n' > "$TMP/c3.tsv"; sb "$TMP/c3.tsv" --label 1.2.0
[ "$rc" = 1 ] && has "| 1.2.0 | 2026-01-02 | E3 | no | yes | 0 | 0 | 20000.000 |" || fail "31b: a hostile cost is capped, not a crash (rc=$rc): $out"

fi; if sect 31c "eval run.sh: a sandbox per goal, runs.tsv from the journals that appear, E2's second task only after the first"; then
RUN="$KIT/examples/acme-shop/eval/run.sh"; EH="$TMP/evalhome"; mkdir -p "$EH/state/journal"; printf '{}\n' > "$EH/cfg.json"
# a stand-in for specter_run.py: task <feature> <n> journals one run; ord-155 escalates (rc 1), ord-142 stops at its DECISION as
# prepare.py does (exit 2, the line below, no journal)
cat > "$EH/orch" <<'SH'
#!/bin/sh
[ "$3" = task ] && [ "$6" = --sandbox ] && [ "$(pwd -P)" = "$7" ] && [ -f "$7/.specs/features/$4/requirements.md" ] || exit 2
case $4 in ord-142-*) echo '{}' > "$SPECTER_EVAL_STATE/journal/other-work.jsonl"  # another job journals meanwhile
  echo "task: preconditions failed: DECISION: task 1 is an unticked decision"; exit 2 ;; esac
echo '{"event":"task_start"}' > "$SPECTER_EVAL_STATE/journal/run-$4-$5.jsonl"
case $4 in ord-155-*) echo "escalated: gate said 'task: preconditions failed: DECISION'"; exit 1 ;; esac  # a task that ran quotes the line
g() { git -C "$7" -c user.name=t -c user.email=t@example.invalid "$@"; }
g checkout -q -b t && echo x > "$7/x-$5.txt" && g add -A && g commit -qm "task $5" && git init -q --bare "$7.git" 2>/dev/null
g push -q "$7.git" "t:refs/heads/orch/$4/task-$5" && g checkout -q - && g branch -q -D t
SH
chmod +x "$EH/orch"
rc=0; out=$(HOME="$EH" SPECTER_EVAL_STATE="$EH/state" SPECTER_EVAL_ORCH="$EH/orch" \
  sh "$RUN" --config "$EH/cfg.json" --out "$EH/out" E2 E3 E5 2>&1) || rc=$?
[ "$rc" = 0 ] || fail "31c: run.sh exit (rc=$rc): $out"
e2=ord-152-duplicate-order-cancelled
want=$(printf '%s\n' "E2 $e2 1 0 run-$e2-1" "E2 $e2 2 0 run-$e2-2" "E3 ord-155-clock-rule 1 1 run-ord-155-clock-rule-1" \
  "E5 ord-142-request-timestamp-validation 1 2 decision")
[ "$(cut -f1-4,6 "$EH/out/runs.tsv" | tr '\t' ' ')" = "$want" ] || fail "31c: runs.tsv: $(cat "$EH/out/runs.tsv") // $out"
# --container: the image's JDK, the wrapper's own Maven pin, and one root commit for every sandbox (one gate_cache fill serves them)
grep -q ' unzip ' "$KIT/orchestrator/container/Dockerfile" || fail "31c: the box image needs unzip (mvnw's .zip checksum)"
SBX="$KIT/examples/acme-shop/eval/sandbox.sh"
for d in c1 c2; do HOME="$EH" sh "$SBX" "$EH/$d" --container >/dev/null 2>&1 || fail "31c: sandbox.sh --container ($d)"; done
root() { git -C "$EH/$1" rev-list --max-parents=0 HEAD; }
[ "$(root c1)" = "$(root c2)" ] || fail "31c: two sandboxes want one root commit"
git -C "$EH/c1" ls-tree -r --name-only "$(root c1)" | grep -qvE '(^|/)pom\.xml$|^\.mvn/|^mvnw(\.cmd)?$' \
  && fail "31c: the root commit holds more than the build files"
[ ! -e "$EH/c1/.sdkmanrc" ] && [ -e "$EH/acme-eval/$(ls "$EH/acme-eval" | head -1)/E2/.sdkmanrc" ] || fail "31c: .sdkmanrc goes only with --container"
cmp -s "$EH/c1/.mvn/wrapper/maven-wrapper.properties" "$KIT/examples/acme-shop/.mvn/wrapper/maven-wrapper.properties" \
  || fail "31c: the sandbox keeps the wrapper's own Maven pin"
rc=0; sh "$RUN" --config "$EH/none.json" >/dev/null 2>&1 || rc=$?; [ "$rc" = 2 ] || fail "31c: a missing config wants exit 2 (rc=$rc)"
rc=0; sh "$RUN" --config "$EH/cfg.json" E9 >/dev/null 2>&1 || rc=$?; [ "$rc" = 2 ] || fail "31c: an unknown goal wants exit 2 (rc=$rc)"

fi
