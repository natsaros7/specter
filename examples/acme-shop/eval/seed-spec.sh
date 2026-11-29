#!/bin/sh
# Seeds one goal's approved spec into an eval sandbox and commits it:
#   sh examples/acme-shop/eval/seed-spec.sh ~/acme-eval-e1 ord-151-list-orders-page-tests
# The copy says "Status: In progress", the state specter_run.py's preconditions take as approved.
set -eu
usage="usage: seed-spec.sh <sandbox> <feature-id>"
sandbox=${1:?$usage}; id=${2:?$usage}
case $id in ''|-*|*[!a-z0-9-]*) echo "seed-spec: '$id' is not a feature id" >&2; exit 2 ;; esac
src=$(cd "$(dirname "$0")" && pwd)/specs/$id
[ -f "$src/requirements.md" ] || { echo "seed-spec: no spec at $src" >&2; exit 2; }
# Only a sandbox.sh sandbox: the rm below must never reach a real project.
[ -f "$sandbox/.specter-eval-sandbox" ] || { echo "seed-spec: $sandbox is not an eval sandbox (run sandbox.sh)" >&2; exit 2; }
dst=$sandbox/.specs/features/$id
rm -rf "$dst"  # E5 replaces the example's own ord-142 folder
cp -R "$src" "$dst"
sed -i.bak 's/^Status: Approved$/Status: In progress/' "$dst/requirements.md" && rm "$dst/requirements.md.bak"
grep -qx 'Status: In progress' "$dst/requirements.md" || { echo "seed-spec: $id has no 'Status: Approved' line" >&2; exit 1; }
git -C "$sandbox" add -A -- ".specs/features/$id"
git -C "$sandbox" -c user.name=specter-eval -c user.email=eval@example.invalid commit -qm "spec: approved input for $id"
echo "seeded: $dst"
