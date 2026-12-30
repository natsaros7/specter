#!/bin/sh
# Reruns the eval goals E1 to E5 offline (no --plan, so no GitHub), one fresh sandbox per goal, and writes one line per
# task run to <out>/runs.tsv for scoreboard.py:  sh examples/acme-shop/eval/run.sh --config <run config> [--out <dir>] [E1 ...]
# Run it at a release and after a role card or playbook change. It spends real tokens: the agents' credentials come from
# the environment exactly as for any run (docs/run-the-factory.md); this script reads no secret itself.
# E2's task 1 is merged by merge-task.sh without a human check, so that task 2 has its base: an eval shortcut only.
# Sandboxes stay in ~/acme-eval/<stamp>/ for a look afterwards; remove them when done. ~/.specter-run/STOP halts it.
set -eu
usage="usage: run.sh --config <run config> [--out <dir>] [E1 E2 E3 E4 E5]"
here=$(cd "$(dirname "$0")" && pwd); root=$(cd "$here/../../.." && pwd)
cfg='' out='' goals=''
while [ $# -gt 0 ]; do
  case $1 in --config) cfg=${2:?$usage}; shift 2 ;; --out) out=${2:?$usage}; shift 2 ;;
    E[1-5]) goals="$goals $1"; shift ;; *) echo "$usage" >&2; exit 2 ;; esac
done
[ -f "$cfg" ] || { echo "run: no config at '$cfg'. $usage" >&2; exit 2; }
cfg=$(cd "$(dirname "$cfg")" && pwd)/$(basename "$cfg")
state=${SPECTER_EVAL_STATE:-$HOME/.specter-run}  # the test's seams: where the journals are, and what runs a task
orch() { if [ -n "${SPECTER_EVAL_ORCH-}" ]; then "$SPECTER_EVAL_ORCH" "$@"; else python3 "$root/orchestrator/specter_run.py" "$@"; fi; }
base=$HOME/acme-eval/$(date -u +%Y%m%dT%H%M%S)
out=${out:-$base}; mkdir -p "$out" "$state/journal"; out=$(cd "$out" && pwd); : > "$out/runs.tsv"
box=$(python3 -c 'import json,sys; print("--container" if json.load(open(sys.argv[1])).get("runtime") == "container" else "")' "$cfg")

# task <goal> <feature> <n> <sandbox>: one task run; its journals are among the ones that appear while it runs
# (scoreboard.py keeps those whose task_start names this feature and task)
task() {
  ls "$state/journal" | sort > "$out/.before"; s=$(date +%s); rc=0
  (cd "$4" && orch --config "$cfg" task "$2" "$3" --sandbox "$4") > "$out/$1-task-$3.log" 2>&1 || rc=$?
  ids=$(ls "$state/journal" | sort | comm -13 "$out/.before" - | sed -n 's/\.jsonl$//p' | paste -sd, -)
  # a task whose spec has an open DECISION stops before any dispatch (exit 2, no journal of its own, whatever else
  # was journalled meanwhile): E5's expected outcome. Only exit 2: a task that ran may quote that line in its log
  [ "$rc" != 2 ] || ! grep -q '^task: preconditions failed:.*DECISION' "$out/$1-task-$3.log" || ids=decision
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$1" "$2" "$3" "$rc" "$(( $(date +%s) - s ))" "${ids:--}" >> "$out/runs.tsv"
  echo "$1 $2 task $3: rc=$rc ${ids:-no run}"
}

for g in ${goals:-E1 E2 E3 E4 E5}; do
  [ ! -f "$state/STOP" ] || { echo "run: STOP file, halted before $g" >&2; break; }
  case $g in E1) f=ord-151-list-orders-page-tests ;; E2) f=ord-152-duplicate-order-cancelled ;; E3) f=ord-155-clock-rule ;;
    E4) f=ord-156-currency-rule-in-order-api ;; E5) f=ord-142-request-timestamp-validation ;; esac
  sb=$base/$g
  sh "$here/sandbox.sh" "$sb" $box > "$out/$g-setup.log" 2>&1 && sh "$here/seed-spec.sh" "$sb" "$f" >> "$out/$g-setup.log" 2>&1 \
    || { echo "run: $g sandbox setup failed, see $out/$g-setup.log" >&2; exit 1; }
  sb=$(cd "$sb" && pwd -P)
  task "$g" "$f" 1 "$sb"
  if [ "$g" = E2 ] && [ "$rc" = 0 ]; then
    if sh "$here/merge-task.sh" "$sb" "$f" 1 >> "$out/$g-setup.log" 2>&1; then task "$g" "$f" 2 "$sb"
    else echo "run: E2 task 1 did not merge, a fault of this script and not of the factory: no score, see $out/$g-setup.log" >&2
      printf 'E2\t%s\t2\t2\t0\t-\n' "$f" >> "$out/runs.tsv"; exit 1; fi  # a row scoreboard.py refuses
  fi
done
rm -f "$out/.before"
echo "runs: $out/runs.tsv   sandboxes: $base"
echo "score: python3 $here/scoreboard.py $out/runs.tsv --label \$(cat $root/VERSION)"
