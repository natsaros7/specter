#!/bin/sh
# shard.sh <label> <shards> <only var> "<id:seconds ...>" <default seconds> <order file> <script>
# Runs <script> as <shards> children at once, each with <only var> set to its ids (in run order) and GATES_PAR=0 so it cannot
# shard again. The ids go longest first onto the child with the fewest seconds so far (LPT), so the children end near the
# same time; an id not in the list weighs <default>, and a child left with no ids is not started. Each child's output is
# printed whole, in child order, and the worst rc is the exit code. Used by G3 (tests/selftest.sh) and G6 (#656).
set -eu
label=$1 n=$2 var=$3 w=$4 d=$5 order=$6 script=$7
t=$(mktemp -d) || exit 2; trap 'rm -rf "$t"' EXIT
awk -v k="$n" -v w="$w" -v d="$d" '
BEGIN { m = split(w, p, " "); for (i = 1; i <= m; i++) { split(p[i], q, ":"); wt[q[1]] = q[2] + 0 } }
{ id[NR] = $1; s[NR] = ($1 in wt) ? wt[$1] : d + 0 }
END {
  for (r = 1; r <= NR; r++) {
    b = 0; for (i = 1; i <= NR; i++) if (!(i in to) && (!b || s[i] > s[b])) b = i
    l = 1; for (j = 2; j <= k; j++) if (load[j] + 0 < load[l] + 0) l = j
    to[b] = l; load[l] += s[b]
  }
  for (j = 1; j <= k; j++) { o = ""; for (i = 1; i <= NR; i++) if (to[i] == j) o = o " " id[i]; print o }
}' "$order" > "$t/ids"
pids=; k=0
while IFS= read -r ids; do
  k=$((k + 1)); [ -n "$ids" ] || continue
  env GATES_PAR=0 "$var=$ids" sh "$script" > "$t/$k" 2>&1 < /dev/null & pids="$pids $k:$!"
done < "$t/ids"
worst=0
for e in $pids; do
  rc=0; wait "${e#*:}" || rc=$?; echo "$label shard ${e%%:*}/$n rc=$rc"; cat "$t/${e%%:*}"; [ "$rc" -le "$worst" ] || worst=$rc
done
exit "$worst"
