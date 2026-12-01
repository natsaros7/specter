#!/bin/sh
# Example platform.token_cmd for a GitHub App: prints one installation token for one repository (contents, pull requests and
# issues write). Usage: app-token.sh <app-id> <installation-id> <keychain-item> <repo-name>; the ids and the item name are the
# operator's configuration, never the repository's. The App's private key (PEM) sits in the macOS keychain, base64 on one
# line (`security` returns a multi-line secret as hex, and `security -i` reads one line), stored from stdin so it is never on
# argv: printf 'add-generic-password -U -s <item> -a %s -w %s\n' "$USER" "$(openssl base64 -A < key.pem)" | security -i
# Check it (security find-generic-password -s <item> -w | openssl base64 -d -A | openssl rsa -check -noout), then delete key.pem.
# It goes from `security` to `openssl` through a pipe, never into a file. The auth header goes to curl on stdin (-H @-).
set -eu
[ $# -eq 4 ] || { echo "usage: app-token.sh <app-id> <installation-id> <keychain-item> <repo-name>" >&2; exit 2; }
app=$1; inst=$2; item=$3; repo=$4
b64() { openssl base64 -A | tr '+/' '-_' | tr -d '='; }
now=$(date +%s)
unsigned=$(printf '{"alg":"RS256","typ":"JWT"}' | b64).$(printf '{"iat":%s,"exp":%s,"iss":"%s"}' $((now - 60)) $((now + 540)) "$app" | b64)
data=$(mktemp); trap 'rm -f "$data"' EXIT  # the unsigned JWT is not a secret; openssl wants the data as a file when the key is on stdin
printf %s "$unsigned" > "$data"
sig=$(security find-generic-password -s "$item" -w | openssl base64 -d -A | openssl dgst -sha256 -sign /dev/stdin "$data" | b64)
[ -n "$sig" ] || { echo "app-token.sh: signing failed (keychain item missing or not base64 PEM)" >&2; exit 1; }  # sh has no pipefail
hdr="Authorization: Bearer $unsigned.$sig"
body="{\"repositories\":[\"$repo\"],\"permissions\":{\"contents\":\"write\",\"pull_requests\":\"write\",\"issues\":\"write\"}}"
# --fail drops an error body, so a failure prints no response; the one output line is the token
resp=$(printf '%s\n' "$hdr" | curl -sS --fail -X POST -H @- -H 'Accept: application/vnd.github+json' -d "$body" \
  "https://api.github.com/app/installations/$inst/access_tokens")
printf '%s\n' "$resp" | sed -n 's/.*"token": *"\([^"]*\)".*/\1/p'
