#!/usr/bin/env bash
# Live test of the control room's web address (v530): bash tests/live/remote/run.sh
# Two throwaway servers in privileged containers run the real web.sh and factory.sh; only GitHub is a stand-in. By hand, never a gate:
# needs Docker, and network for the images. LOGIN_IMAGE and CADDY_IMAGE name local copies when a registry is out of reach.
# Prints one PASS or FAIL line per check. Exit 0: all passed. Exit 1: one failed. Exit 2: it couldn't start.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../../.." && pwd)
W=crlive-web F=crlive-factory N=crlive fails=0
pin() { sed -n "s/^ *image: //p" "$ROOT/orchestrator/remote/templates/$1"; }
LOGIN_IMAGE=${LOGIN_IMAGE:-$(pin login.yml)} CADDY_IMAGE=${CADDY_IMAGE:-$(pin proxy.yml)}
stop() { echo "$*" >&2; exit 2; }
clean() { docker rm -fv "$W" "$F"; docker network rm "$N"; docker rmi crlive-login crlive-caddy; } >/dev/null 2>&1
on() { local c=$1; shift; docker exec -i "$c" "$@"; }
check() {  # WHAT WANTED GOT
  if [ "$2" = "$3" ]; then echo "PASS $1: $3"; else echo "FAIL $1: wanted $2, got $3"; fails=$((fails + 1)); fi
}
clean; trap clean EXIT

# --- two servers
docker build -q ${BUILD_ARGS:-} -t crlive-server "$HERE" >/dev/null || stop "the server image doesn't build"
for i in "$LOGIN_IMAGE" "$CADDY_IMAGE"; do docker image inspect "$i" >/dev/null 2>&1 || docker pull -q "$i" || stop "no image $i"; done
docker tag "$LOGIN_IMAGE" crlive-login; docker tag "$CADDY_IMAGE" crlive-caddy
docker network create "$N" >/dev/null || stop "no network"
for c in "$W" "$F"; do docker run -d --name "$c" --hostname "$c" --network "$N" --privileged --cgroupns private crlive-server >/dev/null || stop "no $c"; done
for c in "$W" "$F"; do
  for _ in $(seq 40); do on "$c" docker info >/dev/null 2>&1 && break; sleep 1; done
  docker save crlive-login crlive-caddy | on "$c" docker load -q >/dev/null || stop "$c has no Docker"
  on "$c" mkdir -p /srv/specter; for d in orchestrator kit; do docker cp -q "$ROOT/$d" "$c:/srv/specter/$d"; done
  # The copies differ from the real templates in the images' local names and in a certificate that needs no internet.
  on "$c" sh -c 'cd /srv/specter/orchestrator/remote/templates &&
    sed -i "s#image: caddy@.*#image: crlive-caddy#; s#image: quay.*#image: crlive-login#; s#caddy@sha256:.*#crlive-caddy#" *.yml *.service &&
    sed -i "/^\$ADDRESS {/a tls internal" site.caddy'
done
ip() { docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$1"; }
WEB=$(ip "$W") FAC=$(ip "$F")
on "$W" sh -c 'ssh-keygen -A >/dev/null; systemctl restart ssh; mkdir -p /opt/control-room/sites'
printf 'http://other.example.com {\n\trespond "the other site"\n}\n' | on "$W" tee /opt/control-room/sites/other.caddy >/dev/null
docker cp -q "$HERE/fake_github.py" "$W:/srv/fake_github.py"
on "$W" systemd-run -q --unit fake-github python3 /srv/fake_github.py
on "$F" useradd -m specter
on "$F" su specter -c 'python3 -' < "$HERE/stories.py"
on "$F" systemd-run -q --unit room-of-all --uid specter --setenv HOME=/home/specter python3 -B /srv/specter/orchestrator/specter_run.py serve

# --- two addresses: "main" shows every repository and brings its own Caddy, "shop" shows one and joins a Caddy that runs
HOSTKEY=$(on "$W" cut -d' ' -f1,2 /etc/ssh/ssh_host_ed25519_key.pub)
common="WEB_HOST=$WEB\nWEB_HOST_KEY=$HOSTKEY\nFACTORY_IP=$FAC"
one="ROOM_PORT=9001\nVIEW_PORT=9002\nPROXY_CONTAINER=control-room-proxy\nREPO=example/shop\nFACTORY_USER=specter\nSPECTER_DIR=/srv/specter"
for c in "$W" "$F"; do
  printf "NAME=main\nADDRESS=main.example.com\nGITHUB_USERS=octocat\n$common\n" | on "$c" tee /srv/main.env >/dev/null
  printf "NAME=shop\nADDRESS=shop.example.com\nGITHUB_USERS=shopkeeper\n$common\n$one\n" | on "$c" tee /srv/shop.env >/dev/null
done
R=/srv/specter/orchestrator/remote
web() { on "$W" "$R/web.sh" "$@"; }; factory() { on "$F" "$R/factory.sh" "$@"; }
for n in main shop; do
  factory key /srv/$n.env | on "$W" tee /srv/$n.pub >/dev/null
  out=$(web setup /srv/$n.env /srv/$n.pub 2>&1); check "$n: web.sh setup" 0 $? ; case $out in *"serves $n"*) ;; *) echo "$out" ;; esac
  out=$(printf 'made-up-id\nmade-up-secret\n' | web login /srv/$n.env 2>&1); check "$n: web.sh login" 0 $?
  check "$n: the secret isn't printed" 0 "$(echo "$out" | grep -c made-up-secret)"
  check "$n: login.env is root's alone" "600 root" "$(on "$W" stat -c '%a %U' /opt/control-room/control-room-$n/login.env)"
  printf 'OAUTH2_PROXY_%s\n' "LOGIN_URL=http://$WEB:7001/login/oauth/authorize" "REDEEM_URL=http://$WEB:7001/token" "VALIDATE_URL=http://$WEB:7001/" |
    on "$W" tee -a /opt/control-room/control-room-$n/login.env >/dev/null
  out=$(web setup /srv/$n.env /srv/$n.pub 2>&1); check "$n: setup again" 0 $?
  out=$(factory start /srv/$n.env 2>&1); check "$n: factory.sh start" 0 $?
done
[ "$fails" = 0 ] || { echo "The addresses aren't up, so nothing else was checked."; exit 1; }
. "$HERE/checks.sh"
[ "$fails" = 0 ] && echo "all passed" || { echo "$fails failed"; exit 1; }
