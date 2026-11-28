#!/bin/sh
# Orchestrator selftest (G6): config validation, journal, stop file. Leaves the tree untouched.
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

if sect o1 "config, journal, stop file"; then
C="$TMP/config.json"
cat > "$C" <<'JSON'
{"runtime": "host", "timeout_s": 2700,
 "runners": {"planner": {"cmd": ["claude", "-p"], "model": "claude-opus-5-5", "report": "file"},
             "generator": {"cmd": ["claude", "-p"], "model": "claude-sonnet-5-5", "report": "file"},
             "reviewer": {"cmd": ["claude", "-p"], "model": "claude-opus-5-5", "report": "file"}}}
JSON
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
# a good config passes validation and reaches the plan stub (exit 2, not implemented)
rc=0; out=$(run --config "$C" plan f 2>&1) || rc=$?
[ "$rc" = 2 ] && printf '%s\n' "$out" | grep -qF "not implemented yet" || fail "o1: good config (rc=$rc): $out"
rc=0; out=$(run --config "$C" task f 1 --sandbox "$TMP/sb" 2>&1) || rc=$?
[ "$rc" = 2 ] && printf '%s\n' "$out" | grep -qF "not implemented yet" || fail "o1: task stub (rc=$rc): $out"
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
[ "$ran" -gt 0 ] || fail "no section ran (ORCH_SELFTEST_ONLY=${ORCH_SELFTEST_ONLY:-})"
echo "orchestrator selftest: OK"
