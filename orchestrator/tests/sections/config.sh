if sect o1 "config, journal, stop file"; then
ut=$(python3 -B "$O/tests/config_test.py" 2>&1) || fail "o1: config_test.py failed: $ut"
rc=0; out=$(ORCH_SELFTEST_ONLY="o2 o99" sh "$O/selftest.sh" 2>&1) || rc=$?  # not o1: a broken check would recurse into this line
[ "$rc" = 2 ] && printf '%s\n' "$out" | grep -qF "unknown ORCH_SELFTEST_ONLY section: o99" || fail "o1: an unknown id is bad input, exit 2 (rc=$rc): $out"
# sect_ids (tests/sect.sh, shared with G3): the ids in run order, or exit 1 on a drift from the order file or the folder
D1="$TMP/o1-sect"; mkdir -p "$D1"; printf 'if sect a "x"; then\nfi; if sect b "y"; then\nfi\n' > "$D1/one.sh"; printf 'if sect c "z"; then\nfi\n' > "$D1/two.sh"
si() { # <order file text> [asked ids]: rc and out of sect_ids over one.sh and two.sh in $D1
  printf '%b' "$1" > "$D1.order"; rc=0
  out=$(O1V="${2:-}" sh -c '. "$1"; fail() { echo "FAIL: $*"; exit 1; }; sect_ids "$2" "$3" O1V "$O1V" one two && echo "ids=$(echo $ids)"' \
    sh "$O/../tests/sect.sh" "$D1" "$D1.order" 2>&1) || rc=$?
}
si 'a\nb\nc\n' "b c"; [ "$rc" = 0 ] && [ "$out" = "ids=a b c" ] || fail "o1: sect_ids wanted ids a b c (rc=$rc): $out"
si 'b\na\nc\n'; [ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "section ids differ" || fail "o1: a reordered order file must fail (rc=$rc): $out"
touch "$D1/three.sh"; si 'a\nb\nc\n'; rm "$D1/three.sh"
[ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "FILES differs" || fail "o1: an unlisted section file must fail (rc=$rc): $out"
si 'a\nb\nc\n' "a q"; [ "$rc" = 2 ] && printf '%s\n' "$out" | grep -qF "unknown O1V section: q" || fail "o1: an unknown id wanted exit 2 (rc=$rc): $out"
mk() { python3 -c 'import json,sys; c=json.load(open(sys.argv[1])); exec(sys.argv[2]); json.dump(c,open(sys.argv[1],"w"))' "$C" "$1"; }
# bad <key> <python edit>: the edited good config must exit 2 naming <key>
bad() {
  cp "$C" "$C.good"; mk "$2"; rc=0; out=$(run --config "$C" plan f 2>&1) || rc=$?; mv "$C.good" "$C"
  [ "$rc" = 2 ] && printf '%s\n' "$out" | grep -qF "config: $1" || fail "o1: '$2' wanted exit 2 with 'config: $1' (rc=$rc): $out"
}
rc=0; out=$(run --config "$TMP/none.json" plan f 2>&1) || rc=$?
[ "$rc" = 2 ] && printf '%s\n' "$out" | grep -q "^config: " || fail "o1: missing file (rc=$rc): $out"
printf '{nope' > "$TMP/bad.json"; rc=0; out=$(run --config "$TMP/bad.json" plan f 2>&1) || rc=$?
[ "$rc" = 2 ] && printf '%s\n' "$out" | grep -q "^config: " || fail "o1: bad JSON (rc=$rc): $out"
bad runners.inspector 'del c["runners"]["inspector"]'
bad runners.inspector.cmd 'c["runners"]["inspector"]["cmd"]=[]'
bad runners.inspector.cmd 'c["runners"]["inspector"]["cmd"]="claude -p"'
bad runners.inspector.cmd 'c["runners"]["inspector"]["cmd"]=["claude", 1]'
bad runners.planner.env_pass 'c["runners"]["planner"]["env_pass"]="API_KEY"'
bad runners.planner.env_pass 'c["runners"]["planner"]["env_pass"]=["lower"]'
bad runners.planner.env_pass 'c["runners"]["planner"]["env_pass"]=["A B"]'
bad runners.planner.env_pass 'c["runners"]["planner"]["env_pass"]=[1]'
bad runners.planner.model 'c["runners"]["planner"]["model"]="opus"'
bad runners.planner.model 'c["runners"]["planner"]["model"]="claude-opus-5"'
bad runners.inspector.model 'c["runners"]["inspector"]["model"]=c["runners"]["builder"]["model"]'
bad timeout_s 'c["timeout_s"]=59'
bad timeout_s 'c["timeout_s"]=14401'
bad timeout_s 'c["timeout_s"]="900"'
bad timeout_s 'c["timeout_s"]=True'
bad runners.planner.model 'c["runners"]["planner"]["model"]="claude-opus-5-5\n"'
bad runners.planner.model 'c["runners"]["planner"]["model"]="claude-opus-\u06645-5"'
bad max_dispatches 'c["max_dispatches"]=0'
bad max_dispatches 'c["max_dispatches"]=8'
bad max_dispatches 'c["max_dispatches"]=True'
bad max_dispatches 'c["max_dispatches"]="6"'
bad preflight 'c["preflight"]="docker info"'
bad preflight 'c["preflight"]=[]'
bad preflight 'c["preflight"]=["docker", 1]'
bad gate_image 'c["gate_image"]=""'
bad gate_image 'c["gate_image"]=3'
bad runtime 'c["runtime"]="vm"'
bad runtime 'c["runtime"]="container"'
bad container_allowed 'c["container_allowed"]=True'
bad container_allowed 'c["container_allowed"]=1'
bad container_allowed 'c["container_allowed"]=["x"]'
bad container_allowed 'c["container_allowed"]="yes"'
bad container_allowed 'c["container_allowed"]="2026-99-99 x"'
bad organize.story_usd 'c["organize"]={"story_usd":0}'
bad organize.story_usd 'c["organize"]={"story_usd":"15"}'
bad queue 'c["queue"]={"owner":"a b","project":6}'
# REQ-V255-24: a --config file's queue section reaches the board (it read only the state folder's config.json)
mkdir -p "$TMP/o1q/bin"; printf '#!/bin/sh\necho "{\\"items\\":[],\\"totalCount\\":0}"\n' > "$TMP/o1q/bin/gh"; chmod +x "$TMP/o1q/bin/gh"
cp "$C" "$C.good"; mk 'c["queue"]={"owner":"o","project":6}'; cp "$C" "$TMP/o1q/x.json"; mv "$C.good" "$C"
rc=0; out=$( (PATH="$TMP/o1q/bin:$PATH"; export PATH; run --config "$TMP/o1q/x.json" board --refresh-queue) 2>&1) || rc=$?
[ "$rc" = 0 ] && [ -s "$W/queue.json" ] || fail "o1: board --refresh-queue wanted the queue section of --config (rc=$rc): $out"
rm -f "$W/queue.json"
for v in '"api.anthropic.com"' 'None' '[]' '["a.test"]*11' '[1]' '[True]' '[""]' '["*.anthropic.com"]' '["api.anthropic.com:443"]' \
         '["https://api.anthropic.com"]' '["160.79.104.10"]' '["[::1]"]' '["localhost"]' '["API.anthropic.com"]' '["api.anthropic.com."]' \
         '["a_b.test"]' '["-a.test"]' '["a.test","b.1"]' '["a.test\n"]' '["a"*64+".test"]' '["a."+"b"*64]'; do
  bad egress_allow "c[\"egress_allow\"]=$v"
done
cp "$C" "$C.good"; mk 'c["egress_allow"]=["api.anthropic.com", "b.example.test"]'
rc=0; out=$(run --config "$C" task f 1 --sandbox "$TMP/sb" 2>&1) || rc=$?; mv "$C.good" "$C"
[ "$rc" = 2 ] && printf '%s\n' "$out" | grep -qF sandbox && ! printf '%s\n' "$out" | grep -qF egress_allow || fail "o1: good egress_allow (rc=$rc): $out"
cp "$C" "$C.good"; mk 'c["runners"]["plannr"]={}'; rc=0; out=$(run --config "$C" task f 1 --sandbox "$TMP/sb" 2>&1) || rc=$?; mv "$C.good" "$C"
printf '%s\n' "$out" | grep -qF "unknown key: runners.plannr" || fail "o1: unknown role must warn: $out"
# REQ-V150-04: the new role keys load silently; the old ones load with one warning each; both spellings of one role are refused
cp "$C" "$C.good"; rc=0; out=$(run --config "$C" task f 1 --sandbox "$TMP/sb" 2>&1) || rc=$?
! printf '%s\n' "$out" | grep -qF "retired name" || fail "o1: the new keys must load with no warning: $out"
mk 'r=c["runners"]; r["generator"]=r.pop("builder"); r["reviewer"]=r.pop("inspector")'; rc=0; out=$(run --config "$C" task f 1 --sandbox "$TMP/sb" 2>&1) || rc=$?; mv "$C.good" "$C"
printf '%s\n' "$out" | grep -qxF "config: warning: runners.generator is a retired name: use runners.builder" \
  && printf '%s\n' "$out" | grep -qxF "config: warning: runners.reviewer is a retired name: use runners.inspector" && [ "$rc" = 2 ] \
  && ! printf '%s\n' "$out" | grep -qF "unknown key" || fail "o1: old keys must load with the exact warning, then reach the sandbox check (rc=$rc): $out"
for pair in generator:builder reviewer:inspector; do
  cp "$C" "$C.good"; mk "r=c['runners']; r['${pair%:*}']=dict(r['${pair#*:}'])"; rc=0; out=$(run --config "$C" plan f 2>&1) || rc=$?; mv "$C.good" "$C"
  [ "$rc" = 2 ] && printf '%s\n' "$out" | grep -qxF "config: runners.${pair%:*} and runners.${pair#*:} both set: keep runners.${pair#*:}" \
    || fail "o1: both ${pair%:*} and ${pair#*:} wanted exit 2 and the keep message (rc=$rc): $out"
done
cp "$C" "$C.good"; mk 'c["bogus"]=1; c["runners"]["planner"]["extra"]=1'; rc=0; out=$(run --config "$C" task f 1 --sandbox "$TMP/sb" 2>&1) || rc=$?; mv "$C.good" "$C"
printf '%s\n' "$out" | grep -qF "unknown key: bogus" && printf '%s\n' "$out" | grep -qF "unknown key: runners.planner.extra" && [ "$rc" = 2 ] || fail "o1: unknown keys must warn on stderr and continue (rc=$rc): $out"
cp "$C" "$C.good"; mk 'c["runtime"]="container"'; rc=0; out=$(run --config "$C" plan f 2>&1) || rc=$?; mv "$C.good" "$C"
[ "$rc" = 2 ] && printf '%s\n' "$out" | grep -qF container_allowed && ! printf '%s\n' "$out" | grep -qF "later slice" || fail "o1: container without flag must name container_allowed, not 'later slice' (rc=$rc): $out"
cp "$C" "$C.good"; mk 'c["runtime"]="container"; c["container_allowed"]="2026-11-29 nikos"'
rc=0; out=$(env -u CLAUDE_CODE_OAUTH_TOKEN python3 "$O/specter_run.py" --config "$C" plan f 2>&1) || rc=$?; mv "$C.good" "$C"
[ "$rc" = 2 ] && printf '%s\n' "$out" | grep -qF "CLAUDE_CODE_OAUTH_TOKEN" && ! printf '%s\n' "$out" | grep -qF "later slice" || fail "o1: container allowed but no token must name the token (rc=$rc): $out"
# a good config passes validation and reaches task, which refuses a sandbox that is not a git repo (exit 2)
rc=0; out=$(run --config "$C" task f 1 --sandbox "$TMP/sb" 2>&1) || rc=$?
[ "$rc" = 2 ] && printf '%s\n' "$out" | grep -qF "sandbox" || fail "o1: good config, bad sandbox (rc=$rc): $out"
run --help | grep -q "plan" || fail "o1: --help"
# journal: one parseable JSON line per write, with event and ts; stop file flips stop_requested
(cd "$O" && python3 -c '
import json, sys
from pathlib import Path
import core as s
root = Path(sys.argv[1]); j = s.Journal("r1", root); j.write("start", feature="f"); j.write("end", n=2, ts="x")
lines = (root / "journal" / "r1.jsonl").read_text().splitlines()
assert len(lines) == 2, lines
a, b = map(json.loads, lines)
assert a["event"] == "start" and a["feature"] == "f" and a["ts"].endswith("Z"), a
assert b["event"] == "end" and b["n"] == 2 and b["ts"].endswith("Z"), b
assert not s.stop_requested(root)
(root / "STOP").write_text("")
assert s.stop_requested(root)
' "$TMP/state") || fail "o1: journal or stop file"
fi
if sect o2 "plan: preconditions and ready set"; then
# plan_in <dir>: sets rc and out
plan_in() { rc=0; out=$(cd "$1" && run --config "$C" plan f 2>&1) || rc=$?; }
GOOD='- [x] 1 first — [REQ-F-01]
- [ ] 2 second · after: 1 — [REQ-F-01]
- [ ] 3 third · after: 2 — [REQ-F-01]'
R="$TMP/r"
DESIGN='### Task 1: first

- **Touches:** `z.py`

### Task 2: second

- **Touches:** `a.py`,
  `b.py` (wrapped)
- **Fix:** x

### Task 3: third

- **Fix:** nothing declared'
repo "$R/ok" "In progress" "$GOOD" "$DESIGN"
before=$(cd "$R/ok" && git status --porcelain; find . -path ./.git -prune -o -type f -print | sort | xargs cksum)
plan_in "$R/ok"
[ "$rc" = 0 ] && printf '%s\n' "$out" | grep -qF "ready: 2" && ! printf '%s\n' "$out" | grep -qE "ready:.*[13]" \
  && printf '%s\n' "$out" | grep -qF 'task 2: touches: `a.py`, `b.py` (wrapped)' && ! printf '%s\n' "$out" | grep -qF z.py || fail "o2: good spec wanted exit 0, ready [2], touches (rc=$rc): $out"
after=$(cd "$R/ok" && git status --porcelain; find . -path ./.git -prune -o -type f -print | sort | xargs cksum)
[ "$before" = "$after" ] || fail "o2: plan changed the repo tree"
printf '%s\n' "$out" | grep -qxF "batch: 2 (max_agents 1; worst case 7 dispatches)" || fail "o2: plan must print the batch, one task by default: $out"
python3 -c 'import json,sys; c=json.load(open(sys.argv[1])); c["max_agents"]=2; json.dump(c, open(sys.argv[2], "w"))' "$C" "$TMP/c2.json"
repo "$R/two" "In progress" '- [x] 1 first — [REQ-F-01]
- [ ] 2 second · after: 1 — [REQ-F-01]
  wrapped, so its checkbox line is not next to task 3 (v090 task 14)
- [ ] 3 third · after: 1 — [REQ-F-01]' '### Task 2: second

- **Touches:** `a.py` (`main`)

### Task 3: third

- **Touches:** `b/c.py`'
rc=0; out=$(cd "$R/two" && run --config "$TMP/c2.json" plan f 2>&1) || rc=$?
[ "$rc" = 0 ] && printf '%s\n' "$out" | grep -qxF "batch: 2, 3 (max_agents 2; worst case 14 dispatches)" \
  || fail "o2: max_agents 2 wanted the disjoint tasks 2 and 3 in one batch (rc=$rc): $out"
[ -z "$(ls -A "$HOME/.specter-run/work" 2>/dev/null)" ] || fail "o2: leftover work dir: $(ls "$HOME/.specter-run/work")"
[ ! -e "$HOME/.specter-run/journal" ] || fail "o2: plan wrote a journal"
[ -z "$(git -C "$R/ok" worktree list | sed 1d)" ] || fail "o2: leftover git worktree"
repo "$R/nt" "In progress" "$GOOD"
plan_in "$R/nt"
[ "$rc" = 0 ] && printf '%s\n' "$out" | grep -qF "touches: none declared (runs alone)" || fail "o2: no touches (rc=$rc): $out"
repo "$R/gd" "In progress" '- [ ] 1 write it and drop the settled rows of `.specs/features/f/requirements.md` — [REQ-F-01]'; plan_in "$R/gd"
[ "$rc" = 0 ] && printf '%s\n' "$out" | grep -qF "Task 1 touches .specs/features/f/requirements.md: a by-hand task" \
  || fail "o2: plan must name a ready task whose text names a guarded path (#754) (rc=$rc): $out"
repo "$R/prop" "Proposed" "$GOOD"; plan_in "$R/prop"
[ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "Status" || fail "o2: Proposed wanted exit 1 naming Status (rc=$rc): $out"
repo "$R/dec" "In progress" "$GOOD
- [ ] 4 DECISION: pick a queue — [REQ-F-01]"; plan_in "$R/dec"
[ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "DECISION" || fail "o2: DECISION wanted exit 1 naming it (rc=$rc): $out"
repo "$R/lint" "In progress" "- [ ] 1 first — [REQ-NOPE-99]"; plan_in "$R/lint"
[ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "spec_lint" || fail "o2: lint failure wanted exit 1 naming spec_lint (rc=$rc): $out"
repo "$R/bad" "In progress" "- [x] 1 first — [REQ-F-01]
- [ ] 2 second · after: soon — [REQ-F-01]"; plan_in "$R/bad"
printf '%s\n' "$out" | grep -qx "ready: none" || fail "o2: unparseable after: must not be ready (rc=$rc): $out"
# spec_lint dying without a FAIL line (a committed malformed spec-kit.json) still names the cause, not an empty message
repo "$R/mal" "In progress" "$GOOD"; printf '{nope' > "$R/mal/.specs/spec-kit.json"; git -C "$R/mal" add -A; git -C "$R/mal" -c user.name=t -c user.email=t@t commit -q -m bad; plan_in "$R/mal"
[ "$rc" = 1 ] && printf '%s\n' "$out" | grep -E "spec_lint exit [0-9]+: .*[^ :]$" | grep -qv "exit [0-9]*: *$" || fail "o2: lint crash wanted a non-empty reason (rc=$rc): $out"
# lint failure keeps only FAIL lines, no WARN noise
! printf '%s\n' "$(cd "$R/lint" && run --config "$C" plan f 2>&1)" | grep -q WARN || fail "o2: lint message must keep only FAIL lines"
# an uncommitted bad tasks.md must not fail plan when HEAD is clean
repo "$R/dirty" "In progress" "$GOOD"; printf -- '- [ ] 1 x — [REQ-NOPE-99]\n' > "$R/dirty/.specs/features/f/tasks.md"; plan_in "$R/dirty"
[ "$rc" = 0 ] && printf '%s\n' "$out" | grep -qx "ready: 2" || fail "o2: plan must judge HEAD, not the working tree (rc=$rc): $out"
# a sub-numbered task id (11.1) is refused by name, never read as task 11 (#297); ids are integers end to end
repo "$R/sub" "In progress" "- [x] 1 a — [REQ-F-01]
- [ ] 2.1 b — [REQ-F-01]"; plan_in "$R/sub"
[ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "task 2.1" && ! printf '%s\n' "$out" | grep -q "^ready:" \
  || fail "o2: a sub-numbered task wanted exit 1 naming 'task 2.1' (rc=$rc): $out"
# wrapped task: after: on a continuation line still blocks; DECISION on a continuation line still refuses
repo "$R/wrap" "In progress" "- [ ] 1 a — [REQ-F-01]
- [ ] 2 b
  · after: 1 — [REQ-F-01]"; plan_in "$R/wrap"
printf '%s\n' "$out" | grep -qx "ready: 1" || fail "o2: wrapped after: must block task 2 (rc=$rc): $out"
repo "$R/wdec" "In progress" "- [ ] 1 a
  DECISION: pick one — [REQ-F-01]"; plan_in "$R/wdec"
[ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "DECISION" || fail "o2: DECISION on a continuation line (rc=$rc): $out"
# implicit order: without after:, a task waits for every lower-numbered open task
repo "$R/seq" "In progress" "- [x] 1 a — [REQ-F-01]
- [ ] 2 b — [REQ-F-01]
- [ ] 3 c — [REQ-F-01]
- [ ] 4 d — [REQ-F-01]"; plan_in "$R/seq"
[ "$rc" = 0 ] && printf '%s\n' "$out" | grep -qx "ready: 2" || fail "o2: implicit order wanted ready [2] (rc=$rc): $out"
rc=0; out=$(cd "$R/ok" && run --config "$C" plan nope 2>&1) || rc=$?
[ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "feature" || fail "o2: missing feature (rc=$rc): $out"
rc=0; out=$(cd "$R/ok" && run --config "$C" plan ../x 2>&1) || rc=$?
[ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "feature" || fail "o2: bad feature name (rc=$rc): $out"
fi
if sect o3 "runners: env, timeout, process groups"; then
ut=$(python3 -B "$O/tests/dispatch_test.py" 2>&1) || fail "o3: dispatch_test.py failed: $ut"
ut=$(python3 -B "$O/tests/limits_test.py" 2>&1) || fail "o3: limits_test.py failed (v500 the limits before a run): $ut"
ut=$(python3 -B "$O/tests/spend_test.py" 2>&1) || fail "o3: spend_test.py failed (v500 the money limits): $ut"
F="$O/fakes"; D="$TMP/o3"; mkdir -p "$D/cwd"; echo "REPORT: $D/report.md" > "$D/prompt"
# drive <fake> <timeout_s> [env_pass]: runs run_role, prints the result dict as JSON
drive() {
  (cd "$O" && SECRET_O3=leak PASS_O3=ok python3 -c '
import json, sys
sys.dont_write_bytecode = True
from pathlib import Path
import core as s
fake, t, env_pass, d = sys.argv[1], int(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
runner = {"cmd": ["sh", fake], "model": "claude-sonnet-5-5", "report": "file"}
if env_pass: runner["env_pass"] = [env_pass]
print(json.dumps(s.run_role("builder", runner, d / "prompt", d / "cwd", d / "report.md", t, s.Journal("o3", d / "state"), grace_s=0.5)))
' "$F/$1" "$2" "${3:-}" "$D")
}
gone() { ! kill -0 "$1" 2>/dev/null; }
jget() { printf '%s' "$1" | python3 -c 'import json,sys; print(json.load(sys.stdin)[sys.argv[1]])' "$2"; }
res=$(drive edit.sh 5 PASS_O3) || fail "o3: edit.sh"
[ "$(jget "$res" rc)" = 0 ] && [ "$(jget "$res" report_exists)" = True ] && [ "$(jget "$res" timed_out)" = False ] || fail "o3: edit.sh result: $res"
[ -f "$D/cwd/edited.txt" ] || fail "o3: edit.sh did not run in cwd"
grep -qx "PASS_O3=ok" "$D/report.md.env" || fail "o3: env_pass var missing in child"
grep -q "^SECRET_O3=" "$D/report.md.env" && fail "o3: non-allowlisted var leaked into child"
grep -qx "PYTHONDONTWRITEBYTECODE=1" "$D/report.md.env" || fail "o3: PYTHONDONTWRITEBYTECODE not set"
grep -q "^TMPDIR=.\+" "$D/report.md.env" || fail "o3: TMPDIR not set"
tmpd=$(sed -n 's/^TMPDIR=//p' "$D/report.md.env"); [ ! -e "$tmpd" ] || fail "o3: per-dispatch TMPDIR not cleaned"
grep -q '"event": "dispatch"' "$D/state/journal/o3.jsonl" && grep -q '"pgid"' "$D/state/journal/o3.jsonl" || fail "o3: pgid not journaled"
rm -f "$D/report.md"
res=$(drive fail.sh 5) || fail "o3: fail.sh"
[ "$(jget "$res" rc)" = 1 ] && [ "$(jget "$res" report_exists)" = False ] || fail "o3: fail.sh result: $res"
grep -q boom "$D/report.md.stderr" || fail "o3: stderr not captured next to report"
res=$(drive no-report.sh 5) || fail "o3: no-report.sh"
[ "$(jget "$res" rc)" = 0 ] && [ "$(jget "$res" report_exists)" = False ] || fail "o3: no-report.sh result: $res"
res=$(drive hang.sh 1) || fail "o3: hang.sh"
[ "$(jget "$res" timed_out)" = True ] && gone "$(jget "$res" pid)" || fail "o3: hang.sh must time out and be gone (SIGTERM ignored): $res"
res=$(drive fork-and-hang.sh 2) || fail "o3: fork-and-hang.sh"
i=0; while [ ! -s "$D/report.md.child" ] && [ $i -lt 50 ]; do sleep 0.1; i=$((i + 1)); done  # a slow start is not a pass: wait, then fail
[ -s "$D/report.md.child" ] || fail "o3: fork-and-hang.sh never wrote its child pid"
child=$(cat "$D/report.md.child")
[ "$(jget "$res" timed_out)" = True ] && gone "$(jget "$res" pid)" && gone "$child" || fail "o3: fork-and-hang.sh: parent and child must be gone: $res child=$child"
# an interrupted or terminated orchestrator must not leave the agent alive in its own session
for sig in INT TERM; do
  rm -f "$D/report.md.child" "$D/state/journal/o3.jsonl"
  (cd "$O"; python3 -c '
import signal, sys
sys.dont_write_bytecode = True
from pathlib import Path
import core as s
signal.signal(signal.SIGINT, signal.default_int_handler)  # a backgrounded sh starts python with SIGINT ignored
s._term_to_exit()
d = Path(sys.argv[1])
s.run_role("builder", {"cmd": ["sh", sys.argv[2]], "model": "claude-sonnet-5-5"}, d / "prompt", d / "cwd", d / "report.md", 60, s.Journal("o3", d / "state"), grace_s=0.5)
' "$D" "$F/fork-and-hang.sh" >/dev/null 2>&1 & echo $! > "$D/driver.pid")
  i=0; while { [ ! -s "$D/report.md.child" ] || [ ! -s "$D/state/journal/o3.jsonl" ]; } && [ "$i" -lt 100 ]; do sleep 0.1; i=$((i + 1)); done
  [ -s "$D/report.md.child" ] || fail "o3: $sig: fork-and-hang never started"
  child=$(cat "$D/report.md.child"); lead=$(python3 -c 'import json,sys; print(json.loads(open(sys.argv[1]).readline())["pid"])' "$D/state/journal/o3.jsonl")
  kill -$sig "$(cat "$D/driver.pid")"; i=0
  while { ! gone "$child" || ! gone "$lead"; } && [ "$i" -lt 50 ]; do sleep 0.1; i=$((i + 1)); done
  gone "$child" && gone "$lead" || { kill -9 "$child" "$lead" 2>/dev/null; fail "o3: SIG$sig left the agent alive (leader $lead, child $child)"; }
done
# a SIGTERM landing once the child exists, before Popen() returns, must still kill the agent (one-bytecode window after the fork stays, see run_role)
rm -f "$D/report.md.child" "$D/racy.pid"; rc=0
(cd "$O"; python3 -c '
import os, signal, subprocess, sys
sys.dont_write_bytecode = True
from pathlib import Path
import core as s
s._term_to_exit()
class Racy(subprocess.Popen):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        open(sys.argv[3], "w").write(str(self.pid))  # the leader pid, written before the signal so the shell can check it
        os.kill(os.getpid(), signal.SIGTERM)  # lands once the child exists, before Popen() returns
subprocess.Popen = Racy
d = Path(sys.argv[1])
s.run_role("builder", {"cmd": ["sh", sys.argv[2]], "model": "claude-sonnet-5-5"}, d / "prompt", d / "cwd", d / "report.md", 60, s.Journal("o3r", d / "state"), grace_s=0.5)
' "$D" "$F/fork-and-hang.sh" "$D/racy.pid" >/dev/null 2>&1) || rc=$?
[ -s "$D/racy.pid" ] || fail "o3: the racy case never started its agent (no leader pid), so it tested nothing"
lead=$(cat "$D/racy.pid"); i=0; while ! gone "$lead" && [ "$i" -lt 50 ]; do sleep 0.1; i=$((i + 1)); done
[ "$rc" = 143 ] && gone "$lead" || { kill -9 "$lead" 2>/dev/null; fail "o3: SIGTERM after Popen left the agent alive (rc=$rc, leader=$lead)"; }
# a runner that cannot start is journaled as dispatch_failed and the error propagates
rc=0; (cd "$O" && python3 -c '
import sys
sys.dont_write_bytecode = True
from pathlib import Path
import core as s
d = Path(sys.argv[1])
s.run_role("builder", {"cmd": ["/nonexistent/agent"], "model": "claude-sonnet-5-5"}, d / "prompt", d / "cwd", d / "report.md", 5, s.Journal("o3f", d / "state"))
' "$D" >/dev/null 2>&1) || rc=$?
[ "$rc" != 0 ] && grep -q '"event": "dispatch_failed"' "$D/state/journal/o3f.jsonl" && grep -q '"reason"' "$D/state/journal/o3f.jsonl" || fail "o3: nonexistent cmd wanted a raise and a dispatch_failed journal line (rc=$rc)"
fi
