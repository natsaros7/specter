#!/bin/sh
# Evidence screenshots at 1280 px and 390 px (tests/shots.py). Not a gate; see docs/design/style.md "Evidence".
#   sh tests/shots.sh [--docker] [--allow-local-paths] FILE OUTDIR   FILE: an .html page or an .svg, inside this repo
#   sh tests/shots.sh [--docker] [--allow-local-paths] --md FILE OUTDIR   FILE: Markdown, rendered by GitHub's API first
# A page that shows a local path (a home folder, /private/var/, .specter-run) writes no PNG unless --allow-local-paths.
# Runs in the pinned Playwright image (repo read-only, no network) unless a host Playwright is set up:
# SPECTER_PLAYWRIGHT_PY=<python with playwright>, else ~/.specter-run/venv-playwright. --docker forces the image.
set -u
BASE=mcr.microsoft.com/playwright/python:v1.52.0-noble
IMAGE=specter-shots:v1.52.0 # BASE ships the browsers but not the Python package; built once, then offline
docker=0 md=0 allow=
while [ $# -gt 0 ]; do
  case $1 in
    --docker) docker=1 ;;
    --md) md=1 ;;
    --allow-local-paths) allow=--allow-local-paths ;;
    -*) echo "shots: unknown option $1" >&2; exit 2 ;;
    *) break ;;
  esac
  shift
done
[ $# -eq 2 ] || { sed -n '3,4p' "$0" >&2; exit 2; }
root=$(cd "$(dirname "$0")/.." && pwd)
[ -f "$1" ] || { echo "shots: no such file: $1" >&2; exit 2; }
src="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
case $src in "$root"/*) rel=${src#"$root"/} ;; *) echo "shots: $1 is outside the repo" >&2; exit 2 ;; esac
mkdir -p "$2" && out=$(cd "$2" && pwd) || exit 2

py=${SPECTER_PLAYWRIGHT_PY:-}
[ -z "$py" ] && [ -x "$HOME/.specter-run/venv-playwright/bin/python" ] && py=$HOME/.specter-run/venv-playwright/bin/python
[ "$docker" = 1 ] || [ "${SPECTER_SHOTS_DOCKER:-}" = 1 ] && py=
if [ -n "$py" ]; then
  "$py" -c 'import playwright' 2>/dev/null || { echo "shots: $py has no playwright module" >&2; exit 2; }
  in_root=$root in_out=$out
else
  command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1 || {
    echo "shots: needs Docker (not found, or its daemon is not running), or a host Playwright via SPECTER_PLAYWRIGHT_PY" >&2
    exit 2; }
  docker image inspect "$IMAGE" >/dev/null 2>&1 || {
    # the package version must match BASE's browser build
    printf 'FROM %s\nRUN pip3 install --no-cache-dir --break-system-packages playwright==1.52.0\n' "$BASE" |
      docker build -q -t "$IMAGE" - >/dev/null || { echo "shots: building $IMAGE from $BASE failed (network?)" >&2; exit 2; }; }
  in_root=/repo in_out=/out
fi

target=$in_root/$rel extra=
if [ "$md" = 1 ]; then
  stem=$(basename "$rel" .md)
  # GitHub's renderer in file mode: mode=gfm is comment mode, where every newline becomes a <br>
  gh api -X POST markdown -f mode=markdown -F text=@"$src" > "$out/$stem.html" ||
    { echo "shots: gh api markdown failed (gh installed and logged in?)" >&2; exit 1; }
  target=$in_out/$stem.html extra="--md file://$in_root/$(dirname "$rel")/"
fi

first=$out/$(basename "${rel%.*}")$([ "$md" = 1 ] && echo -md)-1280.png
rm -f "$first"
if [ -n "$py" ]; then
  # shellcheck disable=SC2086 # $extra is two words or none, $allow one or none
  "$py" "$root/tests/shots.py" "$target" "$in_out" $extra $allow; rc=$?
else
  # shellcheck disable=SC2086
  docker run --rm --network none --user "$(id -u):$(id -g)" -e HOME=/tmp --shm-size=1g \
    -v "$root:/repo:ro" -v "$out:/out" "$IMAGE" python3 /repo/tests/shots.py "$target" /out $extra $allow; rc=$?
fi
[ "$md" = 1 ] && rm -f "$out/$stem.html"
if [ -z "$py" ] && [ ! -f "$first" ]; then
  # Colima and Docker Desktop share only some host folders; elsewhere the container writes into its VM
  echo "shots: the container's PNGs never reached $out; use an OUTDIR under \$HOME" >&2; exit 1
fi
[ "$rc" = 0 ] && echo "shots: PNGs in $out ($([ -n "$py" ] && echo "host $py" || echo "$IMAGE"))"
exit "$rc"
