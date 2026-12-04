if sect o18 "a dispatch retries once on a network error (R2 run 1, E4), and on nothing else"; then
S="$TMP/o18"; export SPECTER_RETRY_WAIT_S=0
flaky() { # <mode>: the pass-list inspector runs flaky.sh <mode>; sets rc, out, esc, jr and n (its call count)
  rm -f "$HOME/flaky.n"; fx "$S/$1" 'test -f edited.txt'; cfg4 gen.sh edit.sh "/bin/sh $F/flaky.sh $1"; task4 "$S/$1"; n=$(cat "$HOME/flaky.n")
}
flaky once
[ "$n" = 3 ] && printf '%s\n' "$jr" | grep -q '"event": "dispatch_retry"' && [ "$(printf '%s\n' "$jr" | grep -c '"role": "inspector", "pid"')" = 3 ] \
  || fail "o18: EAI_AGAIN once wanted one retry journaled and three reviewer dispatches (the failed, the retry, the review; n=$n rc=$rc): $out $jr"
printf '%s\n' "$esc" | grep -qi "exited 1" && fail "o18: the retry did not carry the run on: $esc"
flaky twice; [ "$n" = 2 ] && [ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qx -- "- category: infra fault" \
  || fail "o18: EAI_AGAIN twice wanted 2 calls and an infra escalation (n=$n rc=$rc): $esc"
flaky other; [ "$n" = 1 ] && [ "$rc" = 1 ] && ! printf '%s\n' "$jr" | grep -q dispatch_retry \
  || fail "o18: a non-network failure must not retry (n=$n rc=$rc): $jr"
unset SPECTER_RETRY_WAIT_S
fi
