#!/bin/sh
# Builds a disposable acme-shop sandbox for one eval goal: sh examples/acme-shop/eval/sandbox.sh ~/acme-eval-e1 [--container]
# Same as the README sandbox recipe, then the Maven Gates rows go through the JDK container so Maven never runs on
# the host. The example's own Gates table is left as a real project would have it. Needs docker only at gate time.
# --container: for the orchestrator's runtime container, whose gate container already holds the JDK and has no docker
#   and no network: the Maven rows stay `./mvnw ...` and run directly in it, offline from the config's `gate_cache` (v420:
#   the gate adds --offline; a row's own -o would stop `specter_run.py cache` from filling it).
set -eu
dir=${1:?usage: sandbox.sh <dir under \$HOME> [--container]}
case ${2-} in '') to='sh scripts/mvnw-docker.sh '; how='run in the container' ;;
  --container) to='./mvnw '; how='left as ./mvnw, run offline from gate_cache (for runtime container)' ;;
  *) echo "sandbox: unknown option ${2-} (usage: sandbox.sh <dir> [--container])" >&2; exit 2 ;; esac
# Resolve before the check ("$HOME/../../tmp/x" is text-under-$HOME but not real-under-$HOME), and never delete what
# this script did not make: a non-empty dir needs the marker it writes below.
mkdir -p "$dir"
d=$(cd "$dir" && pwd -P); h=$(cd "$HOME" && pwd -P)
case $d in "$h"/?*) ;; *) echo "sandbox: $d must be a path under $h" >&2; exit 2 ;; esac
[ -z "$(ls -A "$d")" ] || [ -f "$d/.specter-eval-sandbox" ] || { echo "sandbox: $d is not empty and not a previous sandbox" >&2; exit 2; }
dir=$d
root=$(cd "$(dirname "$0")/../../.." && pwd)
rm -rf "$dir"
cp -R "$root/examples/acme-shop" "$dir"
: > "$dir/.specter-eval-sandbox"
rm -rf "$dir/target" "$dir"/*/target
# --container: no root .sdkmanrc, so the box and the gate use the image's JDK 21. sdkman has no one Temurin 21 id for macOS
# and Linux ARM64 both, so the example's pin makes the run's toolchain install (Linux, in a container) fail before any agent.
[ -z "${2-}" ] || rm -f "$dir/.sdkmanrc"
git -C "$dir" init -q
g() { git -C "$dir" -c user.name=specter-eval -c user.email=eval@example.invalid "$@"; }
# The root commit is the build files alone, at a fixed date: it changes only when they do. A gate_cache's stamp names the root
# (depcache.py refuses a cache filled from another repository), so one fill serves every sandbox until the poms change.
g add -- pom.xml '*/pom.xml' .mvn mvnw mvnw.cmd
( export GIT_AUTHOR_DATE=2026-01-01T00:00:00Z GIT_COMMITTER_DATE=2026-01-01T00:00:00Z; g commit -qm "chore: acme-shop build files" )
"$root/install.sh" "$dir" >/dev/null
rules=$dir/.specs/steering/spec-rules.md
# Gates rows only: the prose above the table also names ./mvnw.
sed -i.bak "/^| G[0-9b]* |/s|\\./mvnw |$to|" "$rules" && rm "$rules.bak"
n=$(grep '^| G[0-9b]* |' "$rules" | grep -cF "$to" || true)
left=$(grep '^| G[0-9b]* |' "$rules" | grep -F './mvnw ' | grep -cvF "$to" || true)
[ "$n" = 3 ] && [ "$left" = 0 ] || { echo "sandbox: expected 3 Maven Gates rows rewritten, got $n (left $left)" >&2; exit 1; }
git -C "$dir" add -A
g commit -qm "chore: acme-shop eval sandbox from specter $(git -C "$root" rev-parse --short HEAD)"
echo "sandbox ready: $dir (3 Maven Gates rows $how)"
