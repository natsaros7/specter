#!/bin/sh
# Orchestrator selftest (G6): config validation, journal, stop file, plan. Leaves the tree untouched.
# ORCH_SELFTEST_ONLY="o1 o2" runs just those sections; a run that executes none fails.
set -eu
. "$(dirname "$0")/tests/lib.sh"  # O, TMP, the trap, fail, sect, run, repo, cfg4 and the other helpers every section shares
# Run order is load-bearing; tests/sections.order holds the ids in run order and the checks below fail on drift.
FILES="config line review container gates board escalate record screen props platform publish lint reconcile build egress organize taskloop"
ids=$(for f in $FILES; do grep -o '^if sect [0-9a-z]* "' "$O/tests/sections/$f.sh" | cut -d' ' -f3; done)
[ "$ids" = "$(cat "$O/tests/sections.order")" ] || fail "section ids differ from orchestrator/tests/sections.order"
on_disk=$(cd "$O/tests/sections" && ls *.sh | sed 's/\.sh$//' | sort)
[ "$(printf '%s\n' $FILES | sort)" = "$on_disk" ] || fail "FILES differs from orchestrator/tests/sections/*.sh (list every section file)"
for n in ${ORCH_SELFTEST_ONLY:-}; do  # a typo must not turn into a green run of fewer sections
  printf '%s\n' "$ids" | grep -qxF -- "$n" || fail "unknown ORCH_SELFTEST_ONLY section: $n"
done
# GATES_PAR=1 (the gate container, which has spare cores) and no ORCH_SELFTEST_ONLY: 4 children, each every 4th id of sections.order
# in its own ORCH_SELFTEST_ONLY, output shown whole per shard, the worst rc wins. A guard run sets ORCH_SELFTEST_ONLY, so it never
# shards, and a child gets GATES_PAR=0 so it cannot. shortcut: sections.order under 4 ids leaves a shard empty, which runs all; ignore.
if [ "${GATES_PAR:-0}" = 1 ] && [ -z "${ORCH_SELFTEST_ONLY:-}" ]; then
  pids=; for k in 1 2 3 4; do
    GATES_PAR=0 ORCH_SELFTEST_ONLY=$(awk -v k="$k" 'NR % 4 == k % 4' "$O/tests/sections.order" | tr '\n' ' ') sh "$0" > "$TMP/shard$k" 2>&1 & pids="$pids $!"
  done
  worst=0; k=0; for p in $pids; do
    k=$((k + 1)); rc=0; wait "$p" || rc=$?; echo "G6 shard $k/4 rc=$rc"; cat "$TMP/shard$k"; [ "$rc" -le "$worst" ] || worst=$rc
  done
  exit "$worst"
fi
for f in $FILES; do . "$O/tests/sections/$f.sh"; done
sect_end
[ "$ran" -gt 0 ] || fail "no section ran (ORCH_SELFTEST_ONLY=${ORCH_SELFTEST_ONLY:-})"
# Secret sweep (#251): no fake secret value in an argv any Python process here started, nor in a run's stdout, stderr or journal.
# Every fake secret value matches SECRET_RE. The recorder and the pattern are proved on a planted argv first.
SECRET_RE='tok-([a-z]+-)?secret'; mkdir "$TMP/probe"
SWEEP_ARGV="$TMP/probe/argv" python3 -c 'import subprocess; subprocess.run(["true", "tok-secret-probe"])'
grep -qE "$SECRET_RE" "$TMP/probe/argv" 2>/dev/null || fail "sweep: the argv recorder or SECRET_RE misses a planted value"
if grep -rnE "$SECRET_RE" "$SW" "$W" 2>/dev/null | cut -c1-300 | grep .; then fail "sweep: a fake secret value was recorded (above)"; fi
echo "orchestrator selftest: OK"
