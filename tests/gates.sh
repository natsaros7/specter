#!/bin/sh
# Runs G1-G4 and G6 (AGENTS.md) and prints "G<n> rc=<rc>". Exit: the first non-zero rc.
# usage: sh tests/gates.sh [--docker] [--only G<n>]
set -u
only=; docker=0
while [ $# -gt 0 ]; do
  case $1 in
    --docker) docker=1 ;;
    --only) shift; only=${1:?--only needs G1..G4 or G6}
      case $only in G1|G2|G3|G4|G6) ;; *) echo "gates: unknown gate '$only' (G1..G4, G6)" >&2; exit 2;; esac ;;
    *) echo "usage: sh tests/gates.sh [--docker] [--only G<n>]" >&2; exit 2 ;;
  esac
  shift
done
# Already inside a container (the factory's gate box, or this script's own --docker copy): no Docker there, run bare.
# shortcut: /.dockerenv is Docker's marker; Podman writes /run/.containerenv, add it when a Podman gate box exists
[ "$docker" = 1 ] && [ -f /.dockerenv ] && docker=0

# A release (VERSION differs from the merge base with origin/main, and is no X.Y.Z-dev label) must refresh docs/overview; empty when there is no merge base
# (skip). The merge base, not origin/main: a release landing there must not fail a task PR cut before it (#491).
# Computed here because the container copy may not carry a usable .git.
# shortcut: a shallow clone has no merge base, so a release there skips the overview check; deepen the fetch if gates ever run in CI.
top=$(cd "$(dirname "$0")/.." && pwd)
if [ -z "${BASE_VERSION+x}" ]; then
  mb=$(git -C "$top" merge-base HEAD origin/main 2>/dev/null) && BASE_VERSION=$(git -C "$top" show "$mb:VERSION" 2>/dev/null) || BASE_VERSION=
fi
export BASE_VERSION
# G3's property tests (tests/prop.py) draw from PROP_SEED: the first 8 hex of the tree, as a decimal, so the verdict is a function
# of the tree a marker names (kit/scripts/gates.py), not of the commit or the clock. An empty one lets prop.py draw its own.
[ -n "${PROP_SEED+x}" ] || PROP_SEED=$(printf %d "0x$(git -C "$top" rev-parse 'HEAD^{tree}' 2>/dev/null | cut -c1-8)" 2>/dev/null) || PROP_SEED=
export PROP_SEED
# G6 also runs the guards (kit/scripts/guards.py) on lines changed against origin/main: listed here for the same reason, and
# all of them when there is no merge base (fail closed).
if [ -z "${GUARDS+x}" ] && { [ -z "$only" ] || [ "$only" = G6 ]; }; then
  gl() { python3 "$(dirname "$0")/../kit/scripts/guards.py" --specs "$(dirname "$0")/../.specs" --list "$@"; }
  GUARDS=$(gl) || GUARDS=$(gl --all) || { echo "guards: cannot list (above), so G6 cannot run them" >&2; exit 2; }
fi
export GUARDS="${GUARDS:-}"

if [ "$docker" = 1 ]; then
  # Host security scanners inspect every write on the bind mount, so the files go to the VM's own /tmp first.
  here=$(cd "$(dirname "$0")/.." && pwd)
  git -C "$here" rev-parse --git-dir >/dev/null 2>&1 || { echo "gates: --docker needs a git checkout" >&2; exit 2; }
  # Docker before any gate: the caller's DOCKER_HOST wins, then the factory Colima profile (#438), then the current context.
  f=$HOME/.colima/factory/docker.sock
  if [ -z "${DOCKER_HOST:-}" ] && [ -S "$f" ] && docker -H "unix://$f" info >/dev/null 2>&1; then export DOCKER_HOST="unix://$f"; fi
  fix="colima start factory"; [ "$(uname -s)" = Darwin ] || fix="sudo systemctl start docker"  # the host's own way (#892)
  docker info >/dev/null 2>&1 || { echo "gates: no Docker ($fix), or run the bare sh tests/gates.sh on the host" >&2; exit 2; }
  # The gate image has no node, so G3 in it prints "SKIP node missing" for the page's logic cases: run them here first when node exists.
  # shortcut: no node in the python:3.12 image, so the logic cases run on the host only; add node to the image when it is pinned.
  if { [ -z "$only" ] || [ "$only" = G3 ]; } && command -v node >/dev/null 2>&1; then
    o=$(SPEC_VIEW_REQUIRE_NODE=1 PYTHONDONTWRITEBYTECODE=1 python3 "$here/tests/spec_view_test.py" 2>&1) ||
      { echo "$o"; echo "gates: tests/spec_view_test.py failed on the host" >&2; exit 1; }
  fi
  # .git stays out: no gate reads it in the container (BASE_VERSION is passed in). The container is named so a stop removes it.
  name=specter-gates-$$
  # G3 alone runs on the oldest Python the kit supports (3.8); every other gate, and a full run, on 3.12.
  # shortcut: a full --docker run (the pre-push path) stays on 3.12; `gates.py --head` runs one row per gate and is the run of record.
  # Pinned by digest (the multi-arch index), so a run of record is the same image on every machine. To move one:
  # docker buildx imagetools inspect python:3.12
  img=python:3.12@sha256:6a5147c10864953ec4f0bfb231392018cf6eef451f6226a1355f8009864d4a31
  [ "$only" != G3 ] || img=python:3.8@sha256:d411270700143fa2683cc8264d9fa5d3279fd3b6afff62ae81ea2f9d070e390c
  set -- --rm -i --name "$name" --memory 2g -e SELFTEST_ONLY="${SELFTEST_ONLY:-}" -e ORCH_SELFTEST_ONLY="${ORCH_SELFTEST_ONLY:-}"
  set -- "$@" -e BASE_VERSION="$BASE_VERSION" -e PROP_SEED="$PROP_SEED" -e GATES_PAR=1 -e GUARDS="$GUARDS"
  if [ -z "$(git -C "$here" status --porcelain)" ]; then
    # A clean tree streams HEAD over stdin: no mount, so a copy anywhere works on a runtime that shares only some folders.
    # With G3 in the run, the last release follows under .release/ for section 15r (the container has no .git to read the tag);
    # tar -i reads past the first archive's end, and the tree moves out of /tmp/s before any gate runs.
    rel=; [ -n "$only" ] && [ "$only" != G3 ] || rel=$(git -C "$here" describe --tags --abbrev=0 --match 'v[0-9]*' HEAD^ 2>/dev/null) || rel=
    feed() { git -C "$here" archive --format=tar HEAD && { [ -z "$rel" ] || git -C "$here" archive --format=tar --prefix=.release/ "$rel"; }; }
    set -- "$@" $img sh -c 'mkdir /tmp/s && tar -xif - -C /tmp/s && cd /tmp/s && { [ ! -d .release ] || { mv .release /tmp/release &&
      export SPECTER_RELEASE_TREE=/tmp/release; }; } && sh tests/gates.sh "$@"' sh
  else
    # A dirty tree keeps the mount so a hand run sees its edits; Colima and similar runtimes share only some folders, so a
    # tree elsewhere mounts empty, which the first command catches. Only tracked and unignored files go in (no stray
    # __pycache__); the list is made on the host because a worktree's .git file points outside the mount; -z keeps odd
    # names whole, --ignore-failed-read skips a tracked file deleted in the work tree.
    feed() { git -C "$here" ls-files -z --cached --others --exclude-standard; }
    set -- "$@" -v "$here":/src:ro $img sh -c \
      '[ -f /src/tests/gates.sh ] || { echo "gates: /src is empty (does your container runtime share this path?)" >&2; exit 2; }
       mkdir /tmp/s && cd /src && tar --null --ignore-failed-read -T - -cf - | tar -xf - -C /tmp/s && cd /tmp/s && sh tests/gates.sh "$@"' sh
  fi
  [ -z "$only" ] || set -- "$@" --only "$only"
  # In the background so a trapped INT or TERM interrupts the wait at once and removes the container.
  trap 'docker rm -f "$name" >/dev/null 2>&1; exit 130' INT
  trap 'docker rm -f "$name" >/dev/null 2>&1; exit 143' TERM
  feed | docker run "$@" &
  wait $!
  exit $?
fi

cd "$(dirname "$0")/.." || exit 2
export PYTHONDONTWRITEBYTECODE=1
first=0
# GATES_PAR=1 (set by --docker, where the VM has spare cores): G3 and G6 each work in their own mktemp dir, so they run in
# the background beside G1, G2 and G4 and their output is printed whole after those. Without it, every gate runs in line.
# Unset inside a container with 4+ CPUs (the factory's gate box, which passes no GATES_PAR): on, and exported so G3 and G6 shard
# (#659). The CPUs are the --cpus quota (cgroup v2 cpu.max), else nproc, which counts the VM's cores and ignores the quota.
c=$(awk '$1 != "max" { print int($1 / $2) }' /sys/fs/cgroup/cpu.max 2>/dev/null); [ -n "$c" ] || c=$(nproc 2>/dev/null || echo 1)
[ -n "${GATES_PAR:-}" ] || [ ! -f /.dockerenv ] || [ "$c" -lt 4 ] || export GATES_PAR=1
# Shards when parallel (#656): G3 a third of the CPUs (2 to 4), G6 the rest (4 to 8), so the two finish near the same time.
s3=$((c / 3)); [ "$s3" -ge 2 ] || s3=2; [ "$s3" -le 4 ] || s3=4
s6=$((c - s3)); [ "$s6" -ge 4 ] || s6=4; [ "$s6" -le 8 ] || s6=8
export GATES_SHARDS_G3="${GATES_SHARDS_G3:-$s3}" GATES_SHARDS_G6="${GATES_SHARDS_G6:-$s6}" GUARDS_JOBS="${GUARDS_JOBS:-$c}"
par=${GATES_PAR:-0}; ran=; po=$(mktemp -d) || exit 2; trap 'rm -rf "$po"' EXIT
gate() { # id command
  [ -z "$only" ] || [ "$only" = "$1" ] || return 0
  ran="$ran $1"
  if [ "$par" = 1 ] && { [ "$1" = G3 ] || [ "$1" = G6 ]; }; then
    ( rc=0; sh -c "$2" || rc=$?; echo "$1 rc=$rc"; echo $rc > "$po/$1.rc" ) > "$po/$1.out" 2>&1 &
    return 0
  fi
  rc=0; sh -c "$2" || rc=$?
  echo "$1 rc=$rc"
  echo $rc > "$po/$1.rc"
}
# G1: every shell file by find, never git ls-files (the --docker copy has no .git). Names reach the loop as arguments, so a
# space survives; one sh -n per file (sh -n a b checks only a), bash -n for a bash shebang, one loop per batch. Worktrees under
# .claude/ are other trees.
gate G1 'n=$(find . \( -name .git -o -name target -o -name node_modules -o -path ./.claude/worktrees \) -prune -o -type f \( -name "*.sh" -o -path "./.githooks/*" -o -path "./kit/hooks/*" \) -exec sh -c "for f do case \$(head -n 1 \"\$f\") in *bash*) bash -n \"\$f\";; *) sh -n \"\$f\";; esac || exit 1; done; echo \$#" sh {} +) || exit 1
  s=0; for c in $n; do s=$((s + c)); done; [ "$s" -gt 0 ] || { echo "G1: no shell files found" >&2; exit 1; }
  echo "G1: $s shell files parse"; python3 kit/scripts/hygiene.py --specs .specs'
gate G2 'd=$(mktemp -d) && trap "rm -rf \"\$d\"" EXIT && python3 kit/scripts/spec_view.py --specs examples/acme-shop/.specs --all --out-dir "$d" >/dev/null && python3 kit/scripts/spec_lint.py --specs examples/acme-shop/.specs && o=$(python3 kit/scripts/spec_lint.py --specs examples/acme-shop/.specs --cites) && echo "$o" && case $o in *" of 0 citation"*) exit 1;; esac'
gate G3 'sh tests/selftest.sh'
gate G4 'd=$(mktemp -d) && trap "rm -rf \"\$d\"" EXIT && python3 kit/scripts/spec_view.py --specs .specs --all --out-dir "$d" >/dev/null && python3 kit/scripts/spec_lint.py --specs .specs && python3 kit/scripts/spec_lint.py --specs .specs --cites && python3 tests/readme_check.py && python3 tests/agents_gates.py && python3 tests/org_check.py --root . --config orchestrator/config.example.json && python3 tests/org_check.py --root . --config orchestrator/config.container.example.json && python3 tests/look_check.py && python3 tests/docs_check.py && v=$(cat VERSION) && { [ -z "$BASE_VERSION" ] || [ "$BASE_VERSION" = "$v" ] || [ "${v%-dev}" != "$v" ] || { grep -q "Release $v shipped" docs/overview/deck/specter-overview.html && grep -q "today ($v)" docs/overview/roadmap.svg || { echo "overview: deck must say \"Release $v shipped\" and roadmap \"today ($v)\"" >&2; exit 1; }; }; }'
# G6: the guards run beside the selftest (#656), up to GUARDS_JOBS at once, the CPUs by default; their lines print after the
# selftest's, so the last line stays guards' count. A red selftest is G6's exit code, else the guards'.
# The guards run in the background, where a plain sh ignores Ctrl-C: a stop sends them TERM, and guards.py kills its runs.
gate G6 'g=$(mktemp) || exit 2; python3 kit/scripts/guards.py --specs .specs --only "$GUARDS" > "$g" 2>&1 & p=$!
  trap "kill \$p 2>/dev/null; rm -f \"\$g\"; exit 130" INT; trap "kill \$p 2>/dev/null; rm -f \"\$g\"; exit 143" TERM
  s=0; sh orchestrator/selftest.sh || s=$?; r=0; wait "$p" || r=$?; cat "$g"; rm -f "$g"; [ "$s" = 0 ] || exit "$s"; exit "$r"'
wait
for g in G3 G6; do [ ! -f "$po/$g.out" ] || cat "$po/$g.out"; done
for g in $ran; do # the first non-zero rc, in gate order; a gate with no rc file (killed, disk full) is red, never green
  r=$(cat "$po/$g.rc" 2>/dev/null) || r=; [ -n "$r" ] || { echo "$g rc=? (no result)"; r=1; }
  [ "$first" != 0 ] || first=$r
done
# A partial selftest is not a green G3: say so and fail overall.
if [ -n "${SELFTEST_ONLY:-}" ] && { [ -z "$only" ] || [ "$only" = G3 ]; }; then
  echo "G3 PARTIAL (SELFTEST_ONLY=$SELFTEST_ONLY)"; [ "$first" != 0 ] || first=1
fi
if [ -n "${ORCH_SELFTEST_ONLY:-}" ] && { [ -z "$only" ] || [ "$only" = G6 ]; }; then
  echo "G6 PARTIAL (ORCH_SELFTEST_ONLY=$ORCH_SELFTEST_ONLY)"; [ "$first" != 0 ] || first=1
fi
exit "$first"
