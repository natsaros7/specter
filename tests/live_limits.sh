#!/bin/sh
# Offline test of tests/live/github/factory_limits.py (v090 task 6), run by G6 (orchestrator/selftest.sh, section o12): the fake gh
# answers the probes and a local bare repository plays the platform's refusals. Leaves the tree untouched.
set -eu
O=$(cd "$(dirname "$0")/../orchestrator" && pwd)
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/home" "$TMP/fb"; export HOME="$TMP/home" PYTHONDONTWRITEBYTECODE=1; unset GH_TOKEN GITHUB_TOKEN
fail() { echo "FAIL: live_limits: $*"; exit 1; }
S="$TMP"; F="$O/fakes"; L="$O/../tests/live/github/factory_limits.py"; R="$S/remote.git"; cp "$F/gh" "$S/fb/gh"; printf 'tok-secret-o14\n' > "$HOME/tok.out"
g() { git -c user.name=t -c user.email=t@t "$@"; }
g init -q --bare -b main "$R"; g init -q -b main "$S/seed"; g -C "$S/seed" commit -q --allow-empty -m seed; g -C "$S/seed" push -q "$R" main
# the remote refuses what the platform's rulesets refuse (all but orch/*) unless $S/open exists; with $S/flatonly it also refuses a
# nested orch/<a>/<b> name, the gap R2 run 1 found in a `refs/heads/orch/**` exclude
printf '#!/bin/sh\n[ ! -f "%s/open" ] || exit 0\n' "$S" > "$R/hooks/pre-receive"
printf 'no() { echo "remote rejected $1" >&2; exit 1; }\n' >> "$R/hooks/pre-receive"
printf 'while read -r o n ref; do case $ref in\nrefs/heads/orch/*/*) [ ! -f "%s/flatonly" ] || no "$ref";;\n' "$S" >> "$R/hooks/pre-receive"
printf 'refs/heads/orch/*) ;; *) no "$ref";; esac; done\n' >> "$R/hooks/pre-receive"
chmod +x "$R/hooks/pre-receive"
python3 -c 'import json,sys; c=json.load(open(sys.argv[1]))
c["platform"]={"repo":"o/r","token_cmd":["sh",sys.argv[2]],"bot":"bot[bot]","maintainers":["nik"],"remote":sys.argv[3]}
json.dump(c,open(sys.argv[4],"w"))' \
  "$O/config.container.example.json" "$F/token.sh" "$R" "$S/c.json"
live() { rc=0; out=$(PATH="$S/fb:$PATH" python3 "$L" --config "$S/c.json" 2>&1) || rc=$?; }
# the fake gh deletes nothing: drop every ref but main between runs
wipe() { for b in $(g -C "$R" for-each-ref --format='%(refname)' | grep -v '^refs/heads/main$'); do g -C "$R" update-ref -d "$b"; done; }
n() { printf '%s\n' "$out" | grep -c "$1" || true; }  # lines of the last run matching $1
rm -f "$HOME/gh.log"; live
[ "$rc" = 0 ] && [ "$(n FAIL)" = 0 ] && [ "$(n PASS)" = 11 ] && [ "$(n RECORDED)" = 4 ] \
  || fail "all refused wanted exit 0, 11 PASS and 4 RECORDED (rc=$rc): $out"
printf '%s\n' "$out" | grep -qF tok-secret-o14 && fail "the token is in the output"
printf '%s\n' "$out" | grep -q "RECORDED.*head_ref_deleted.*nik" || fail "the head_ref_deleted actor is recorded: $out"
# a ruleset that refuses the factory's nested branch name is a FAIL, and the flat probes still pass
wipe; touch "$S/flatonly"; live; rm -f "$S/flatonly"
[ "$rc" != 0 ] && [ "$(n "FAIL  *push a nested orch branch")" = 1 ] && [ "$(n "PASS  *push to main")" = 1 ] \
  || fail "a refused nested orch branch wanted its FAIL row and a non-zero exit (rc=$rc): $out"
wipe
# a probe that unexpectedly succeeds prints FAIL and exits non-zero: the merge API call, and every push once the remote is open
wipe
printf 'bot PUT repos/o/r/pulls/11/merge\n' > "$HOME/gh.allow"; touch "$S/open"; live
[ "$rc" != 0 ] && [ "$(n "FAIL  *merge before approval")" = 1 ] && [ "$(n "FAIL  *push to main")" = 1 ] && [ "$(n "PASS  *approve own PR")" = 1 ] \
  || fail "unexpected successes wanted FAIL rows and a non-zero exit (rc=$rc): $out"
# the cleanup (PR closes, ref deletes) is the maintainer's login: no token in those calls
awk 'BEGIN{RS="--- "; FS="\n"} /^api -X (DELETE|PATCH) repos\/o\/r\/(git\/refs|pulls)/ {c++; if ($4 != "token: ") bad++}
  END{exit !(c > 0 && !bad)}' "$HOME/gh.log" || fail "a cleanup call carried a token, or none ran"
# a failure that is no refusal (HTTP 500, quoting the token) is a FAIL, and the redaction keeps the token out of the output
rm -f "$HOME/gh.allow" "$S/open"; wipe
touch "$HOME/gh.500"; live
[ "$rc" != 0 ] && [ "$(n "FAIL  *repo setting change: failed, but not as a refusal")" = 1 ] && [ "$(n "HTTP 500")" -ge 1 ] \
  || fail "HTTP 500 wanted a not-a-refusal FAIL (rc=$rc): $out"
printf '%s\n' "$out" | grep -qF tok-secret-o14 && fail "the token is in the output of the HTTP 500 case"
echo "live_limits: OK"
