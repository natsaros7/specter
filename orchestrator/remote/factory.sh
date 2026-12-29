#!/usr/bin/env bash
# The factory host's half of the control room's web address: an outgoing tunnel, so no port opens here.
# Run on the factory host as root, from this folder of the checkout:
#   sudo ./factory.sh key ENV_FILE      makes the tunnel's key once and prints its public half
#   sudo ./factory.sh start ENV_FILE    the read-only filter and the tunnel, and with REPO a control room of that repository
#   sudo ./factory.sh remove ENV_FILE   takes this address away, and nothing else
# Safe to repeat. It never touches the factory itself or a control room it didn't start.
HERE=$(cd "$(dirname "$0")" && pwd)
. "$HERE/lib.sh"
UNITS=/etc/systemd/system

key() {
  add_user "$ROOM_USER" "$KEY_DIR"
  install -d -m 750 -o root -g "$ROOM_USER" "$KEY_DIR"
  if [ ! -f "$KEY_DIR/key" ]; then
    ssh-keygen -q -t ed25519 -N '' -C "$UNIT" -f "$KEY_DIR/key"
    chown "$ROOM_USER:$ROOM_USER" "$KEY_DIR/key"
  fi
  cat "$KEY_DIR/key.pub"
}

drop_unit() {  # PART
  if [ -f "$UNITS/$UNIT-$1.service" ]; then
    systemctl disable --now "$UNIT-$1"; rm -f "${UNITS:?}/${UNIT:?}-$1.service"
  fi
}

start() {
  local part parts="view tunnel"
  [ -f "$KEY_DIR/key" ] || die "Run '$0 key' first."
  if [ -n "$REPO" ]; then
    [ -f "$SPECTER_DIR/orchestrator/specter_run.py" ] || die "No specter checkout in $SPECTER_DIR."
    id "$FACTORY_USER" >/dev/null 2>&1 || die "No user $FACTORY_USER here."
    parts="room $parts"
  else
    drop_unit room  # REPO was taken out of the file
  fi
  install -m 644 "$TMP/known_hosts" "$KEY_DIR/known_hosts"
  install -m 644 "$TMP/view.Caddyfile" "$KEY_DIR/view.Caddyfile"
  for part in $parts; do install -m 644 "$TMP/$part.service" "$UNITS/$UNIT-$part.service"; done
  systemctl daemon-reload
  for part in $parts; do systemctl enable "$UNIT-$part"; systemctl restart "$UNIT-$part"; done
}

remove() {
  local part
  for part in tunnel view room; do drop_unit "$part"; done
  systemctl daemon-reload
  if id "$ROOM_USER" >/dev/null 2>&1; then userdel "$ROOM_USER"; fi
  rm -rf "${KEY_DIR:?}"
  echo "Removed."
}

case "${1:-}:$#" in key:2 | start:2 | remove:2) ;; *) die "Usage: $0 key|start|remove ENV_FILE" ;; esac
load "$2" REPO FACTORY_USER SPECTER_DIR UNIT ROOM_USER KEY_DIR
"$1"
