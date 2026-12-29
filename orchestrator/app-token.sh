#!/bin/sh
# Example platform.token_cmd for a GitHub App: prints one installation token for one repository (contents, pull requests and
# issues write; a last argument `checks` adds checks read, for organize.final.checks: GitHub refuses it when the App has no such
# permission). Usage: app-token.sh <app-id> <installation-id> <key-item> <repo-name> [checks]; the ids and the item name are the
# operator's configuration, never the repository's. The App's private key (PEM) comes from the first source set (#892):
# 1. SPECTER_APP_KEY_FILE: a PEM file, chmod 600 (or 400), owned by the caller, no ACL, not a symlink (a Linux host, any host).
# 2. $CREDENTIALS_DIRECTORY/<key-item>: a systemd credential (LoadCredential=<key-item>:<pem path> in the unit), not a
#    symlink; its owner and mode are systemd's (root, 0400, read for the unit's user through an ACL).
# 3. macOS only: the Keychain item <key-item>, base64 on one line (`security` returns a multi-line secret as hex, and
#    `security -i` reads one line), stored from stdin so it is never on argv:
#    printf 'add-generic-password -U -s <item> -a %s -w %s\n' "$USER" "$(openssl base64 -A < key.pem)" | security -i
#    Check it (security find-generic-password -s <item> -w | openssl base64 -d -A | openssl rsa -check -noout), then delete key.pem.
# A file key goes to openssl by path; the Keychain key from `security` to `openssl` through a pipe, never into a file. The
# auth header goes to curl on stdin (-H @-). The key is never on argv or in the output.
set -eu
case $#${5:+:$5} in 4) more=;; 5:checks) more=',"checks":"read"';;
  *) echo "usage: app-token.sh <app-id> <installation-id> <key-item> <repo-name> [checks]" >&2; exit 2;; esac
app=$1; inst=$2; item=$3; repo=$4
b64() { openssl base64 -A | tr '+/' '-_' | tr -d '='; }
no() { echo "app-token.sh: $*" >&2; exit 2; }
regular() {
  [ -L "$1" ] && no "$1 is a symlink: name the file itself"
  [ -f "$1" ] || no "$1 is not a regular file"
}
private() {  # a key file others cannot read: regular, the caller's, -rw------- or -r-------- (ls, not stat: GNU and BSD differ)
  regular "$1"
  set -- "$1" $(ls -ldn -- "$1")
  [ "$4" = "$(id -u)" ] || no "$1 is owned by uid $4, not $(id -u)"
  case $2 in -r[w-]-------|-r[w-]-------[@.]) ;; *) no "$1 is $2: chmod 600 it (no group or other bits, no ACL)";; esac
  # BSD ls shows @ for xattrs instead of + for an ACL, and almost every macOS file has xattrs: ls -le lists the ACL's entries
  [ "$(uname -s)" = Darwin ] || return 0
  acl=$(ls -led -- "$1") || no "$1: cannot list its ACL (ls -le)"  # fails closed: a GNU ls first on PATH has no -e
  [ -z "$(printf '%s\n' "$acl" | sed 1d)" ] || no "$1 has an ACL: remove it (chmod -N)"
}
key=; kc=
if [ -n "${SPECTER_APP_KEY_FILE:-}" ]; then key=$SPECTER_APP_KEY_FILE
elif c=${CREDENTIALS_DIRECTORY:-}/$item; [ -n "${CREDENTIALS_DIRECTORY:-}" ] && case $item in */*|.*) false;; esac && { [ -e "$c" ] || [ -L "$c" ]; }; then
  key=$c  # a name with a / or a leading dot never leaves the credentials folder
elif [ "$(uname -s)" = Darwin ]; then kc=1
else no "no App key: set SPECTER_APP_KEY_FILE to a chmod-600 PEM, load it as the systemd credential $item, or (macOS) store it in the Keychain as $item"
fi
if [ -n "${SPECTER_APP_KEY_FILE:-}" ]; then private "$key"
elif [ -n "$key" ]; then regular "$key"  # systemd writes a credential root-owned, 0400, with an ACL for the unit's user: trust its mode
fi
now=$(date +%s)
unsigned=$(printf '{"alg":"RS256","typ":"JWT"}' | b64).$(printf '{"iat":%s,"exp":%s,"iss":"%s"}' $((now - 60)) $((now + 540)) "$app" | b64)
data=$(mktemp); trap 'rm -f "$data"' EXIT  # the unsigned JWT is not a secret; openssl wants the data as a file when the key is on stdin
printf %s "$unsigned" > "$data"
if [ -n "$kc" ]; then sig=$(security find-generic-password -s "$item" -w | openssl base64 -d -A | openssl dgst -sha256 -sign /dev/stdin "$data" | b64)
else sig=$(openssl dgst -sha256 -sign "$key" "$data" | b64); fi
[ -n "$sig" ] || { echo "app-token.sh: signing failed (the key is not a PEM private key; in the Keychain: base64 of one)" >&2; exit 1; }  # sh has no pipefail
hdr="Authorization: Bearer $unsigned.$sig"
body="{\"repositories\":[\"$repo\"],\"permissions\":{\"contents\":\"write\",\"pull_requests\":\"write\",\"issues\":\"write\"$more}}"
# --fail drops an error body, so a failure prints no response; the one output line is the token
resp=$(printf '%s\n' "$hdr" | curl -sS --fail -X POST -H @- -H 'Accept: application/vnd.github+json' -d "$body" \
  "https://api.github.com/app/installations/$inst/access_tokens")
printf '%s\n' "$resp" | sed -n 's/.*"token": *"\([^"]*\)".*/\1/p'
