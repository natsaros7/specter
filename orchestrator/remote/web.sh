#!/usr/bin/env bash
# The web server's half of the control room's web address: a login, and a socket the factory host's tunnel ends in.
# Run on the web server as root, from a copy of this folder:
#   sudo ./web.sh setup ENV_FILE TUNNEL_KEY.pub   user, SSH rule, folders, the site, and a Caddy if the file names none
#   sudo ./web.sh login ENV_FILE                  asks for the GitHub client ID and secret, starts the login
#   sudo ./web.sh remove ENV_FILE                 takes this address away, and nothing else
# Safe to repeat. The secret stays in login.env (mode 600) under /opt/control-room and is never printed.
HERE=$(cd "$(dirname "$0")" && pwd)
. "$HERE/lib.sh"
PROXY=/opt/control-room/proxy.yml

in_proxy() { docker exec "${PROXY_CONTAINER:-control-room-proxy}" "$@"; }
sites_ok() { in_proxy caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile >/dev/null 2>&1; }
reload_proxy() { in_proxy caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile >/dev/null 2>&1; }

compose() {
  ROOM_UID=$(id -u "$LOGIN_USER") ROOM_GID=$(id -g "$ROOM_USER") docker compose -f "$BASE/login.yml" "$@"
}

ssh_rule() {
  local conf=/etc/ssh/sshd_config.d/10-$UNIT.conf
  # Where the server lists who may log in, the tunnel's user joins that list. Where it doesn't, a list would lock everyone else out.
  if sshd -T | sed -n 's/^allowusers //p' | grep -qv '^cr-'; then sed -i "1a AllowUsers $ROOM_USER" "$TMP/sshd.conf"; fi
  install -m 644 "$TMP/sshd.conf" "$conf"
  if ! sshd -t; then rm -f "${conf:?}"; die "sshd refuses the new rule; it was taken out again."; fi
  systemctl reload ssh
}

own_proxy() {  # one Caddy for every address of this server
  if [ -f "$PROXY" ]; then
    grep -qF -- "- $SITES_DIR:$SITES_MOUNT:ro" "$PROXY" || die "Another address here uses other SITES_DIR and SITES_MOUNT values: use the same."
  fi
  install -m 644 "$TMP/proxy.yml" "$PROXY"
  docker compose -f "$PROXY" up -d
}

site() {
  local new=$SITES_DIR/$NAME.caddy
  if [ -f "$new" ]; then cp "$new" "$TMP/site.before"; fi
  install -m 644 "$TMP/site.caddy" "$new"
  if [ -z "$PROXY_CONTAINER" ]; then own_proxy
  elif ! in_proxy test -d "$SITES_MOUNT" 2>/dev/null; then
    echo "$PROXY_CONTAINER has no $SITES_MOUNT yet: mount $SITES_DIR there, import $SITES_MOUNT/*.caddy, and recreate it."; return 0
  fi
  if ! sites_ok; then  # the other sites of this proxy come first
    if [ -f "$TMP/site.before" ]; then cp "$TMP/site.before" "$new"; else rm -f "${new:?}"; fi
    die "The proxy refuses the site, so it was taken out again: is $ADDRESS already in use there?"
  fi
  reload_proxy; echo "The proxy serves $ADDRESS."
}

setup() {
  [ "$(ssh-keygen -l -f "$1" | wc -l)" = 1 ] || die "Not one public key: $1"
  add_user "$ROOM_USER" "$BASE"
  add_user "$LOGIN_USER" "$BASE"
  usermod -p '*' "$ROOM_USER"  # no password, but not locked: sshd refuses the keys of locked users
  install -d -m 755 "$BASE" "$BASE/.ssh" "$SITES_DIR"
  install -d -m 750 -o "$ROOM_USER" -g "$ROOM_USER" "$BASE/tunnel"
  install -d -m 755 -o "$LOGIN_USER" -g "$LOGIN_USER" "$SITES_DIR/$NAME"
  install -m 644 "$TMP/login.yml" "$BASE/login.yml"
  # The key works from the factory host only and gives no shell. The file is root's, so the user can't change it.
  printf 'from="%s",restrict,port-forwarding,command="/bin/false" %s\n' "$FACTORY_IP" "$(cat "$1")" > "$TMP/authorized_keys"
  install -m 644 "$TMP/authorized_keys" "$BASE/.ssh/authorized_keys"
  ssh_rule
  site
  if [ -f "$BASE/login.env" ]; then compose up -d; fi  # a changed file, such as another login, reaches a login that runs
}

login() {
  local id secret
  [ -f "$BASE/login.yml" ] || die "Run '$0 setup' first."
  read -rp "GitHub client ID: " id
  read -rsp "GitHub client secret (hidden): " secret; echo
  [[ $id =~ ^[A-Za-z0-9._-]+$ && $secret =~ ^[A-Za-z0-9._-]+$ ]] || die "Both are needed, as GitHub shows them; nothing changed."
  (umask 077; printf 'OAUTH2_PROXY_CLIENT_ID=%s\nOAUTH2_PROXY_CLIENT_SECRET=%s\nOAUTH2_PROXY_COOKIE_SECRET=%s\n' \
    "$id" "$secret" "$(openssl rand -hex 16)" > "$BASE/login.env.new")
  mv "$BASE/login.env.new" "$BASE/login.env"
  compose up -d --force-recreate
}

remove() {
  rm -f "${SITES_DIR:?}/${NAME:?}.caddy"
  if [ -z "$PROXY_CONTAINER" ] && [ -f "$PROXY" ] && ! compgen -G "$SITES_DIR/*.caddy" >/dev/null; then
    docker compose -f "$PROXY" down -v; rm -f "${PROXY:?}"
  elif in_proxy test -d "$SITES_MOUNT" 2>/dev/null; then
    reload_proxy || echo "The proxy did not reload; it serves $ADDRESS until it does." >&2
  fi
  if id "$ROOM_USER" >/dev/null 2>&1; then
    if [ -f "$BASE/login.yml" ]; then compose down; fi
    rm -f "/etc/ssh/sshd_config.d/10-${UNIT:?}.conf"; systemctl reload ssh
    pkill -u "$ROOM_USER" || true
    for _ in 1 2 3 4 5; do pgrep -u "$ROOM_USER" >/dev/null || break; sleep 1; done
    userdel "$ROOM_USER"
  fi
  if id "$LOGIN_USER" >/dev/null 2>&1; then userdel "$LOGIN_USER"; fi
  rm -rf "${BASE:?}" "${SITES_DIR:?}/${NAME:?}"
  echo "Removed. Also delete the DNS record of $ADDRESS and the OAuth app on GitHub."
}

case "${1:-}:$#" in setup:3 | login:2 | remove:2) ;; *) die "Usage: $0 setup ENV_FILE TUNNEL_KEY.pub | login ENV_FILE | remove ENV_FILE" ;; esac
load "$2" NAME ADDRESS FACTORY_IP PROXY_CONTAINER SITES_DIR SITES_MOUNT UNIT ROOM_USER LOGIN_USER BASE
"$1" "${@:3}"
