#!/bin/sh
# Orchestrator selftest (G6): config validation, journal, stop file, plan. Leaves the tree untouched.
# ORCH_SELFTEST_ONLY="o1 o2" runs just those sections; a run that executes none fails.
set -eu
. "$(dirname "$0")/tests/lib.sh"  # O, TMP, the trap, fail, sect, run, repo, cfg4 and the other helpers every section shares
# Run order is load-bearing; tests/sections.order holds the ids in run order and the checks below fail on drift.
FILES="config line review container gates board escalate record screen props platform publish lint reconcile build"
ids=$(for f in $FILES; do grep -o '^if sect [0-9a-z]* "' "$O/tests/sections/$f.sh" | cut -d' ' -f3; done)
[ "$ids" = "$(cat "$O/tests/sections.order")" ] || fail "section ids differ from orchestrator/tests/sections.order (added, moved or reordered a section: change both)"
on_disk=$(cd "$O/tests/sections" && ls *.sh | sed 's/\.sh$//' | sort)
[ "$(printf '%s\n' $FILES | sort)" = "$on_disk" ] || fail "FILES differs from orchestrator/tests/sections/*.sh (list every section file)"
for f in $FILES; do . "$O/tests/sections/$f.sh"; done
[ "$ran" -gt 0 ] || fail "no section ran (ORCH_SELFTEST_ONLY=${ORCH_SELFTEST_ONLY:-})"
# Secret sweep (#251): no fake secret value in an argv any Python process here started, nor in a run's stdout, stderr or journal.
# Every fake secret value matches SECRET_RE. The recorder and the pattern are proved on a planted argv first.
SECRET_RE='tok-([a-z]+-)?secret'; mkdir "$TMP/probe"
SWEEP_ARGV="$TMP/probe/argv" python3 -c 'import subprocess; subprocess.run(["true", "tok-secret-probe"])'
grep -qE "$SECRET_RE" "$TMP/probe/argv" 2>/dev/null || fail "sweep: the argv recorder or SECRET_RE misses a planted value"
if grep -rnE "$SECRET_RE" "$SW" "$W" 2>/dev/null | cut -c1-300 | grep .; then fail "sweep: a fake secret value was recorded (above)"; fi
echo "orchestrator selftest: OK"
