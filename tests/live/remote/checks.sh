# The checks of run.sh, sourced by it: what an address gives to whom, and what is left after remove.
get() { on "$W" curl -sk --max-time 15 --resolve "*:443:127.0.0.1" --resolve "*:80:127.0.0.1" "$@"; }
code() { get -o /tmp/body -w '%{http_code}' "$@"; }
stories() { on "$W" grep -oE 'SHOPSTORY|BANKSTORY' /tmp/body | sort -u | tr '\n' ' '; }
sign_in() {  # ADDRESS USER: the final status; the page is in /tmp/body, the cookies in /tmp/USER.jar
  echo "$2" | on "$W" tee /tmp/who >/dev/null; on "$W" rm -f "/tmp/$2.jar"
  code -L -c "/tmp/$2.jar" -b "/tmp/$2.jar" "https://$1.example.com/oauth2/start?rd=/"
}
until_code() { local got; for _ in $(seq 30); do got=$(code "${@:2}"); [ "$got" = "$1" ] && break; sleep 1; done; echo "$got"; }
other() { check "the other site, $1" "the other site" "$(get http://other.example.com/)"; }

# Nothing without signing in (REQ-V530-02)
check "signed out" "403 " "$(code https://main.example.com/) $(stories)"
check "signed out, forged headers" "403 " \
  "$(code -H 'X-Forwarded-User: octocat' -H 'X-Auth-Request-User: octocat' -H 'X-Forwarded-For: 127.0.0.1' https://main.example.com/) $(stories)"
check "signed out, /v" 403 "$(code https://main.example.com/v)"
for who in someone-else octocat-x shopkeeper; do check "main as $who" "500 " "$(sign_in main $who) $(stories)"; done
check "shop as octocat" "500 " "$(sign_in shop octocat) $(stories)"

# One factory, or one repository (REQ-V530-05)
check "main as octocat" "200 BANKSTORY SHOPSTORY " "$(sign_in main octocat) $(stories)"
token=$(on "$W" sed -n 's/.*name="token" value="\([^"]*\)".*/\1/p' /tmp/body | head -1)
check "shop as shopkeeper" "200 SHOPSTORY " "$(sign_in shop shopkeeper) $(stories)"
check "shop: a story of the other repository" "404 " "$(code -b /tmp/shopkeeper.jar 'https://shop.example.com/?story=7&repo=example/bank') $(stories)"
check "main's cookie at shop" "403 " "$(code -H "Cookie: $(on "$W" awk '/__Host/{print $6"="$7}' /tmp/octocat.jar)" https://shop.example.com/) $(stories)"

# Watch, not steer (REQ-V530-03)
check "the page has a token" yes "$([ -n "$token" ] && echo yes)"
check "signed in, POST /stop with it" 403 \
  "$(code -b /tmp/octocat.jar -H 'Origin: https://main.example.com' --data-urlencode "token=$token" https://main.example.com/stop)"
check "at the filter, POST /stop with it" 403 \
  "$(on "$F" curl -s -o /dev/null -w '%{http_code}' -H 'Origin: http://127.0.0.1:8765' --data-urlencode "token=$token" http://127.0.0.1:8767/stop)"
check "no STOP file" no "$(on "$F" test -e /home/specter/.specter-run/STOP && echo yes || echo no)"
check "signed in, another path" 403 "$(code -b /tmp/octocat.jar https://main.example.com/etc)"

# The tunnel's key can leave its socket and nothing else (REQ-V530-04)
K=/etc/control-room-main
tun() { on "$F" timeout 6 ssh -F none -i $K/key -o BatchMode=yes -o UserKnownHostsFile=$K/known_hosts -o ExitOnForwardFailure=yes "$@" 2>&1 </dev/null; }
refused() {  # WHAT SSH-ARGS: refused means that ssh ends by itself with an error; 124 means that the forward was held
  local out rc; out=$(tun "${@:2}"); rc=$?; check "tunnel key, $1" refused "$([ $rc != 0 ] && [ $rc != 124 ] && echo refused || echo "rc $rc: $out")"
}
refused "a command" "cr-main@$WEB" id
refused "a TCP port" -N -R 9999:127.0.0.1:1 "cr-main@$WEB"
refused "a socket in the login's place" -N -R /opt/control-room/sites/main/login.sock:127.0.0.1:1 "cr-main@$WEB"
refused "the other address's socket" -N -R /opt/control-room/control-room-shop/tunnel/room.sock:127.0.0.1:1 "cr-main@$WEB"
refused "a connection into the server" -W 127.0.0.1:7001 "cr-main@$WEB"
# The same call with its own socket is held, so the refusals above are about what was asked for.
own=$(tun -N -R /opt/control-room/control-room-main/tunnel/room.sock:127.0.0.1:8767 "cr-main@$WEB"); check "tunnel key, its own socket: held" "124 " "$? $own"
on "$F" systemctl restart control-room-main-tunnel
AK=/opt/control-room/control-room-main/.ssh/authorized_keys
on "$W" cp "$AK" /tmp/ak.good; on "$W" sed -i 's/from="[^"]*"/from="192.0.2.1"/' "$AK"
refused "from another address" -N "cr-main@$WEB"
on "$W" cp /tmp/ak.good "$AK"
check "root's SSH login is not locked out" 0 "$(on "$W" sshd -T | grep -c '^allowusers')"
check "ports open on the factory host" "" "$(on "$F" sh -c "ss -Hltn" | awk '{print $4}' | grep -vE '^127\.|:22$|^\[::1\]' | grep : | tr '\n' ' ')"

# It stands apart, and comes back (REQ-V530-06)
other "both addresses up"
on "$F" systemctl stop control-room-main-tunnel
check "main without its tunnel" 502 "$(until_code 502 -b /tmp/octocat.jar https://main.example.com/)"
other "without the tunnel"
check "shop without main's tunnel" 200 "$(code -b /tmp/shopkeeper.jar https://shop.example.com/)"
on "$F" systemctl start control-room-main-tunnel
check "main with its tunnel again" 200 "$(until_code 200 -b /tmp/octocat.jar https://main.example.com/)"
on "$W" docker stop control-room-main-login >/dev/null
check "main without its login" 502 "$(code -b /tmp/octocat.jar https://main.example.com/)"; other "without the login"
on "$W" docker start control-room-main-login >/dev/null
check "main with its login again" 200 "$(until_code 200 -b /tmp/octocat.jar https://main.example.com/)"

# It can be taken away (REQ-V530-08)
web remove /srv/main.env >/dev/null 2>&1; check "web.sh remove main" 0 $?
factory remove /srv/main.env >/dev/null 2>&1; check "factory.sh remove main" 0 $?
left() {  # SERVER NAME: every file, user and container of that name
  on "$1" sh -c "ls -d /etc/ssh/sshd_config.d/*-$2.conf /opt/control-room/*-$2 /opt/control-room/sites/$2* \
    /etc/control-room-$2 /etc/systemd/system/control-room-$2* 2>/dev/null
    grep -o '^cr-$2[a-z-]*' /etc/passwd; docker ps -a --format '{{.Names}}' | grep -- -$2" | tr '\n' ' '
}
check "left of main on the web server" "" "$(left "$W" main)"; check "left of main on the factory host" "" "$(left "$F" main)"
check "shop after main is gone" "200 SHOPSTORY " "$(code -b /tmp/shopkeeper.jar https://shop.example.com/) $(stories)"; other "after main is gone"
check "the room of all still runs" active "$(on "$F" systemctl is-active room-of-all)"
web remove /srv/main.env >/dev/null 2>&1; check "remove again" 0 $?
web remove /srv/shop.env >/dev/null 2>&1; check "web.sh remove shop" 0 $?; factory remove /srv/shop.env >/dev/null 2>&1; check "factory.sh remove shop" 0 $?
check "left of shop" "" "$(left "$W" shop)$(left "$F" shop)"; other "after both are gone"
