#!/bin/sh
# shard.sh <label> <shards> <only var> "<id:seconds ...>" <default seconds> <order file> <script> ["<needer:needed ...>"]
# Runs <script> as <shards> children at once, each with <only var> set to its ids (in run order) and GATES_PAR=0 so it cannot
# shard again. An id and the ids it needs (the optional pairs, followed through chains) form one unit that goes to one
# child, so no id runs twice (#656); a pair naming an id the order file lacks is ignored. The units go longest first onto
# the child with the fewest seconds so far (LPT), so the children end near the same time; an id not in the list weighs
# <default>, and a child left with no ids is not started. Each child's output is printed whole, in child order, and the
# worst rc is the exit code. Used by G3 (tests/selftest.sh) and G6 (#656).
set -eu
label=$1 n=$2 var=$3 w=$4 d=$5 order=$6 script=$7 deps=${8:-}
case $n in '' | *[!0-9]* | 0*) echo "shard.sh: $label: the shard count must be a whole number from 1, not '$n'" >&2; exit 2;; esac
t=$(mktemp -d) || exit 2; trap 'rm -rf "$t"' EXIT
awk -v k="$n" -v w="$w" -v d="$d" -v deps="$deps" '
function top(x) { while (up[x] != x) x = up[x]; return x }
BEGIN { m = split(w, p, " "); for (i = 1; i <= m; i++) { split(p[i], q, ":"); wt[q[1]] = q[2] + 0 } }
NF { c++; id[c] = $1; up[$1] = $1; s[$1] = ($1 in wt) ? wt[$1] : d + 0 }
END {
  m = split(deps, p, " "); for (i = 1; i <= m; i++) { split(p[i], q, ":"); if ((q[1] in up) && (q[2] in up)) up[top(q[1])] = top(q[2]) }
  for (i = 1; i <= c; i++) { r = top(id[i]); if (!(r in u)) { nu++; unit[nu] = r; u[r] = 0 } u[r] += s[id[i]] }
  for (r = 1; r <= nu; r++) {
    b = 0; for (i = 1; i <= nu; i++) if (!(i in to) && (!b || u[unit[i]] > u[unit[b]])) b = i
    l = 1; for (j = 2; j <= k; j++) if (load[j] + 0 < load[l] + 0) l = j
    to[b] = l; load[l] += u[unit[b]]; on[unit[b]] = l
  }
  for (j = 1; j <= k; j++) { o = ""; for (i = 1; i <= c; i++) if (on[top(id[i])] == j) o = o " " id[i]; print o }
}' "$order" > "$t/ids"
pids=; k=0
while IFS= read -r ids; do
  k=$((k + 1)); [ -n "$ids" ] || continue
  env GATES_PAR=0 "$var=$ids" sh "$script" > "$t/$k" 2>&1 < /dev/null & pids="$pids $k:$!"
done < "$t/ids"
[ -n "$pids" ] || { echo "shard.sh: $label: no ids in $order, so nothing ran" >&2; exit 2; }
worst=0
for e in $pids; do
  rc=0; wait "${e#*:}" || rc=$?; echo "$label shard ${e%%:*}/$n rc=$rc"; cat "$t/${e%%:*}"; [ "$rc" -le "$worst" ] || worst=$rc
done
exit "$worst"
