#!/bin/sh
# Orchestrator selftest (G6): config validation, journal, stop file, plan. Leaves the tree untouched.
# ORCH_SELFTEST_ONLY="o1 o2" runs just those sections; a run that executes none fails.
set -eu
O=$(cd "$(dirname "$0")" && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/home"; export HOME="$TMP/home" PYTHONDONTWRITEBYTECODE=1
fail() { echo "FAIL: $*"; exit 1; }
ONLY=" ${ORCH_SELFTEST_ONLY:-} "; ran=0
sect() { [ "$ONLY" = "  " ] || case "$ONLY" in *" $1 "*) ;; *) return 1;; esac; ran=$((ran + 1)); echo "$1. $2"; }
run() { python3 "$O/specter_run.py" "$@"; }

C="$TMP/config.json"
cat > "$C" <<'JSON'
{"runtime": "host", "timeout_s": 2700,
 "runners": {"planner": {"cmd": ["claude", "-p"], "model": "claude-opus-5-5", "report": "file"},
             "generator": {"cmd": ["claude", "-p"], "model": "claude-sonnet-5-5", "report": "file"},
             "reviewer": {"cmd": ["claude", "-p"], "model": "claude-opus-5-5", "report": "file"}}}
JSON

if sect o1 "config, journal, stop file"; then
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
bad runners.reviewer 'del c["runners"]["reviewer"]'
bad runners.reviewer.cmd 'c["runners"]["reviewer"]["cmd"]=[]'
bad runners.reviewer.cmd 'c["runners"]["reviewer"]["cmd"]="claude -p"'
bad runners.reviewer.cmd 'c["runners"]["reviewer"]["cmd"]=["claude", 1]'
bad runners.planner.model 'c["runners"]["planner"]["model"]="opus"'
bad runners.planner.model 'c["runners"]["planner"]["model"]="claude-opus-5"'
bad runners.reviewer.model 'c["runners"]["reviewer"]["model"]=c["runners"]["generator"]["model"]'
bad timeout_s 'c["timeout_s"]=59'
bad timeout_s 'c["timeout_s"]=14401'
bad timeout_s 'c["timeout_s"]="900"'
bad timeout_s 'c["timeout_s"]=True'
bad runners.planner.model 'c["runners"]["planner"]["model"]="claude-opus-5-5\n"'
bad runners.planner.model 'c["runners"]["planner"]["model"]="claude-opus-\u06645-5"'
bad max_dispatches 'c["max_dispatches"]=0'
bad max_dispatches 'c["max_dispatches"]=7'
bad max_dispatches 'c["max_dispatches"]=True'
bad max_dispatches 'c["max_dispatches"]="6"'
bad gate_image 'c["gate_image"]=""'
bad gate_image 'c["gate_image"]=3'
bad runtime 'c["runtime"]="vm"'
bad runtime 'c["runtime"]="container"'
cp "$C" "$C.good"; mk 'c["runtime"]="container"'; rc=0; out=$(run --config "$C" plan f 2>&1) || rc=$?; mv "$C.good" "$C"
[ "$rc" = 2 ] && printf '%s\n' "$out" | grep -qF container_allowed && ! printf '%s\n' "$out" | grep -qF "later slice" || fail "o1: container without flag must name container_allowed, not 'later slice' (rc=$rc): $out"
cp "$C" "$C.good"; mk 'c["runtime"]="container"; c["container_allowed"]="2026-11-29 nikos"'
rc=0; out=$(run --config "$C" plan f 2>&1) || rc=$?; mv "$C.good" "$C"
[ "$rc" = 2 ] && printf '%s\n' "$out" | grep -qF "container runtime arrives in a later slice" || fail "o1: container allowed (rc=$rc): $out"
# a good config passes validation and reaches the task stub (exit 2, not implemented)
rc=0; out=$(run --config "$C" task f 1 --sandbox "$TMP/sb" 2>&1) || rc=$?
[ "$rc" = 2 ] && printf '%s\n' "$out" | grep -qF "not implemented yet" || fail "o1: good config, task stub (rc=$rc): $out"
run --help | grep -q "plan" || fail "o1: --help"
# journal: one parseable JSON line per write, with event and ts; stop file flips stop_requested
(cd "$O" && python3 -c '
import json, sys
from pathlib import Path
import specter_run as s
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
SPEC_KIT="$O/../kit"
# repo <dir> <status> <tasks.md body> [touches]: a committed sandbox with the kit's linter and one feature "f"
repo() {
  mkdir -p "$1/.specs/kit" "$1/.specs/features/f"
  cp -R "$SPEC_KIT/scripts" "$1/.specs/kit/scripts"; rm -rf "$1/.specs/kit/scripts/__pycache__"
  printf '{}\n' > "$1/.specs/spec-kit.json"
  printf '# F-1 Feature\n\nStatus: %s\n\n## Requirements\n\n- [REQ-F-01] it works\n' "$2" > "$1/.specs/features/f/requirements.md"
  printf '# F-1 Feature — Design\n\n## Approach ([REQ-F-01])\n\n%s\n' "${4:-}" > "$1/.specs/features/f/design.md"
  printf '# F-1 — Tasks\n\n%s\n' "$3" > "$1/.specs/features/f/tasks.md"
  git -C "$1" init -q; git -C "$1" add -A
  git -C "$1" -c user.name=t -c user.email=t@t commit -q -m fixture
}
# plan_in <dir>: sets rc and out
plan_in() { rc=0; out=$(cd "$1" && run --config "$C" plan f 2>&1) || rc=$?; }
GOOD='- [x] 1 first — [REQ-F-01]
- [ ] 2 second · after: 1 — [REQ-F-01]
- [ ] 3 third · after: 2 — [REQ-F-01]'
R="$TMP/r"
repo "$R/ok" "In progress" "$GOOD" '**Touches:** a.py, b.py'
before=$(cd "$R/ok" && git status --porcelain; find . -path ./.git -prune -o -type f -print | sort | xargs cksum)
plan_in "$R/ok"
[ "$rc" = 0 ] && printf '%s\n' "$out" | grep -qF "ready: 2" && ! printf '%s\n' "$out" | grep -qE "ready:.*[13]" \
  && printf '%s\n' "$out" | grep -qF "a.py, b.py" || fail "o2: good spec wanted exit 0, ready [2], touches (rc=$rc): $out"
after=$(cd "$R/ok" && git status --porcelain; find . -path ./.git -prune -o -type f -print | sort | xargs cksum)
[ "$before" = "$after" ] || fail "o2: plan changed the repo tree"
[ -z "$(ls -A "$HOME/.specter-run/work" 2>/dev/null)" ] || fail "o2: leftover work dir: $(ls "$HOME/.specter-run/work")"
[ ! -e "$HOME/.specter-run/journal" ] || fail "o2: plan wrote a journal"
[ -z "$(git -C "$R/ok" worktree list | sed 1d)" ] || fail "o2: leftover git worktree"
repo "$R/nt" "In progress" "$GOOD"
plan_in "$R/nt"
[ "$rc" = 0 ] && printf '%s\n' "$out" | grep -qF "touches: none declared (runs alone)" || fail "o2: no touches (rc=$rc): $out"
repo "$R/prop" "Proposed" "$GOOD"; plan_in "$R/prop"
[ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "Status" || fail "o2: Proposed wanted exit 1 naming Status (rc=$rc): $out"
repo "$R/dec" "In progress" "$GOOD
- [ ] 4 DECISION: pick a queue — [REQ-F-01]"; plan_in "$R/dec"
[ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "DECISION" || fail "o2: DECISION wanted exit 1 naming it (rc=$rc): $out"
repo "$R/lint" "In progress" "- [ ] 1 first — [REQ-NOPE-99]"; plan_in "$R/lint"
[ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "spec_lint" || fail "o2: lint failure wanted exit 1 naming spec_lint (rc=$rc): $out"
repo "$R/bad" "In progress" "- [ ] 1 first · after: soon — [REQ-F-01]
- [ ] 2 second — [REQ-F-01]"; plan_in "$R/bad"
printf '%s\n' "$out" | grep -qF "ready: 2" && ! printf '%s\n' "$out" | grep -qE "ready:.*1" || fail "o2: unparseable after: must not be ready (rc=$rc): $out"
rc=0; out=$(cd "$R/ok" && run --config "$C" plan nope 2>&1) || rc=$?
[ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "feature" || fail "o2: missing feature (rc=$rc): $out"
rc=0; out=$(cd "$R/ok" && run --config "$C" plan ../x 2>&1) || rc=$?
[ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "feature" || fail "o2: bad feature name (rc=$rc): $out"
fi
[ "$ran" -gt 0 ] || fail "no section ran (ORCH_SELFTEST_ONLY=${ORCH_SELFTEST_ONLY:-})"
echo "orchestrator selftest: OK"
