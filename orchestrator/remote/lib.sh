# Shared by web.sh and factory.sh: root, the env file, the rendered templates in $TMP. Sourced, never run.
set -euo pipefail
die() { echo "$*" >&2; exit 1; }
setting() { python3 -I "$HERE/settings.py" get "$ENV_FILE" "$1"; }

load() {  # ENV_FILE NAME...: checks the file, renders the templates and sets the variables named
  ENV_FILE=$1; shift
  [ "$(id -u)" = 0 ] || die "Run as root."
  python3 -I "$HERE/settings.py" check "$ENV_FILE" || exit 2
  TMP=$(mktemp -d); trap 'rm -rf "${TMP:?}"' EXIT
  python3 -I "$HERE/settings.py" render "$ENV_FILE" "$TMP"
  local key value
  for key; do value=$(setting "$key"); printf -v "$key" %s "$value"; done
}

add_user() {  # USER HOME_DIR: a system user without password, shell or sudo
  id "$1" >/dev/null 2>&1 || useradd --system --user-group --no-create-home --home-dir "$2" --shell /usr/sbin/nologin "$1"
}
