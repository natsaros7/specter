#!/bin/sh
# Simulates the maintainer's merge of one orchestrator task in an eval sandbox, so the next task runs on top of it:
#   sh examples/acme-shop/eval/merge-task.sh ~/acme-eval-e2 ord-152-duplicate-order-cancelled 1
# Merges orch/<feature>/task-<n> from <sandbox>.git (where specter_run.py pushed it) into the sandbox's checked-out
# branch with a merge commit, then ticks task n in tasks.md in a second commit: the batch tick PR of decision O3.
# Run it only after the task passed its human check; it never runs the merged code.
set -eu
usage="usage: merge-task.sh <sandbox> <feature-id> <task-number>"
[ $# -eq 3 ] || { echo "$usage" >&2; exit 2; }
sandbox=$1 id=$2 n=$3
case $id in ''|-*|*[!a-z0-9-]*) echo "merge-task: '$id' is not a feature id" >&2; exit 2 ;; esac
case $n in ''|*[!0-9]*) echo "merge-task: '$n' is not a task number" >&2; exit 2 ;; esac
[ -f "$sandbox/.specter-eval-sandbox" ] || { echo "merge-task: $sandbox is not an eval sandbox (run sandbox.sh)" >&2; exit 2; }
sandbox=$(cd "$sandbox" && pwd -P)  # specter_run.py pushes to <resolved sandbox>.git
remote=$sandbox.git branch=orch/$id/task-$n tasks=$sandbox/.specs/features/$id/tasks.md
g() { git -C "$sandbox" -c user.name=specter-eval -c user.email=eval@example.invalid -c core.hooksPath=/dev/null "$@"; }
[ -z "$(g status --porcelain)" ] || { echo "merge-task: $sandbox has uncommitted changes" >&2; exit 2; }
open="^([[:space:]]*)- \[ \] $n([^0-9]|\$)"  # specter_run.py's TASK pattern for an open task n
grep -Eq "$open" "$tasks" || { echo "merge-task: no open task $n (a line '- [ ] $n ...') in $tasks" >&2; exit 2; }
g fetch -q --no-tags "$remote" "refs/heads/$branch" || { echo "merge-task: no $branch in $remote (did the task push?)" >&2; exit 1; }
g merge -q --no-ff --no-edit -m "Merge $branch (maintainer merge, simulated)" FETCH_HEAD \
  || { g merge --abort 2>/dev/null || true; echo "merge-task: $branch does not merge cleanly" >&2; exit 1; }
sed -E -i.bak "s/$open/\\1- [x] $n\\2/" "$tasks" && rm "$tasks.bak"
g commit -qam "chore($id): tick task $n (batch tick, O3)"
echo "merged: $branch into $(g rev-parse --abbrev-ref HEAD) and ticked task $n"
