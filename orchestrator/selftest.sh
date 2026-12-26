#!/bin/sh
# Orchestrator selftest (G6): config validation, journal, stop file, plan. Leaves the tree untouched.
# ORCH_SELFTEST_ONLY="o1 o2" runs just those sections; a run that executes none fails.
set -eu
. "$(dirname "$0")/tests/lib.sh"  # O, TMP, the trap, fail, sect, run, repo, cfg4 and the other helpers every section shares
# Run order is load-bearing; tests/sections.order holds the ids in run order and the checks below fail on drift.
FILES="config line review container gates board escalate record screen props platform publish pr lint reconcile build egress organize taskloop storypr"
ids=$(for f in $FILES; do grep -o '^if sect [0-9a-z]* "' "$O/tests/sections/$f.sh" | cut -d' ' -f3; done)
[ "$ids" = "$(cat "$O/tests/sections.order")" ] || fail "section ids differ from orchestrator/tests/sections.order"
on_disk=$(cd "$O/tests/sections" && ls *.sh | sed 's/\.sh$//' | sort)
[ "$(printf '%s\n' $FILES | sort)" = "$on_disk" ] || fail "FILES differs from orchestrator/tests/sections/*.sh (list every section file)"
for n in ${ORCH_SELFTEST_ONLY:-}; do  # a typo must not turn into a green run of fewer sections
  printf '%s\n' "$ids" | grep -qxF -- "$n" || fail "unknown ORCH_SELFTEST_ONLY section: $n"
done
# GATES_PAR=1 (the gate container, which has spare cores) and no ORCH_SELFTEST_ONLY: GATES_SHARDS_G6 children (tests/gates.sh sets
# it from the CPUs), split by section seconds (tests/shard.sh). A guard run sets ORCH_SELFTEST_ONLY, so it never shards.
# shortcut: each section's seconds in a full sharded G6 run in the gate image (7 shards at once, the mean of two runs, 2026-12-26,
# #656); an unlisted section weighs 4. Re-measure when one shard runs 1.5x another.
G6_WEIGHT="o19:28 o11:25 o14:23 o7:22 o32:20 o4e:18 o31l:18 o30:16 o31:16 o22:16 o4c:16 o23:16 o4d:14 o17:13 o8:12 o17e:12 o5b:12"
G6_WEIGHT="$G6_WEIGHT o4b:12 o17j:12 o5c:12 o10:12 o15:11 o5d:10 o6b:10 o5e:10 o5:10 o1:8 o16:8 o24:8 o25:8 o17t:8 o6:7 o3:6 o33:5"
G6_WEIGHT="$G6_WEIGHT o4:5 o9:2 o12:2 o18:2 o21:0 lint:0 egress:0"
if [ "${GATES_PAR:-0}" = 1 ] && [ -z "${ORCH_SELFTEST_ONLY:-}" ]; then
  rc=0; sh "$O/../tests/shard.sh" G6 "${GATES_SHARDS_G6:-4}" ORCH_SELFTEST_ONLY "$G6_WEIGHT" 4 "$O/tests/sections.order" "$0" || rc=$?
  exit "$rc"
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
