#!/bin/sh
# Fake runner for the pass-list dispatch, mode in $1: once (fails with EAI_AGAIN on the first call, then answers), twice (fails every
# call with EAI_AGAIN), other (fails every call with a non-network error). Counts its calls in $HOME/flaky.n.
p=$(cat); r=$(printf '%s\n' "$p" | sed -n 's/^REPORT: //p' | tail -n 1)
n=$(($(cat "$HOME/flaky.n" 2>/dev/null || echo 0) + 1)); echo "$n" > "$HOME/flaky.n"
case $1 in
  once) [ "$n" -gt 1 ] || { echo "API Error: Can't reach the API server (EAI_AGAIN)"; exit 1; };;
  twice) echo "API Error: Can't reach the API server (EAI_AGAIN)"; exit 1;;
  other) echo "API Error: invalid request"; exit 1;;
esac
printf '1. it works\n2. it is tested\n' > "$r"
