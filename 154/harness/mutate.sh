#!/bin/sh
# Each mutation on a fresh copy of the worktree; the named test must go red. Prints one result line per mutation.
set -u
SRC=${SRC:?path to a specter checkout on fix/scan-mask}
OUT=${TMPDIR:-/tmp}/mut154
rm -rf "$OUT"; mkdir -p "$OUT"
m() { # name file python-old python-new suite(o11|29)
  d="$OUT/$1"; mkdir -p "$d"
  rsync -a --exclude .git --exclude target --exclude __pycache__ "$SRC/" "$d/tree/"
  python3 - "$d/tree/$2" "$3" "$4" <<'PY' || { echo "$1: mutation did not apply"; return; }
import sys
p, old, new = sys.argv[1:]
s = open(p).read()
assert s.count(old) == 1, "count %d" % s.count(old)
open(p, "w").write(s.replace(old, new))
PY
  if [ "$5" = o11 ]; then
    (cd "$d/tree" && ORCH_SELFTEST_ONLY=o11 sh orchestrator/selftest.sh) > "$d/out.txt" 2>&1
  else
    (cd "$d/tree" && SELFTEST_ONLY=29 sh tests/selftest.sh) > "$d/out.txt" 2>&1
  fi
  rc=$?
  echo "$1 (rc $rc): $(grep -m1 -A1 '^FAIL' "$d/out.txt" | tr '\n' ' ' | cut -c1-400)"
}
m base-to-head orchestrator/task.py '"show", f"{self.base}:{rel}")  # a non' '"show", f"HEAD:{rel}")  # a non' o11
m span-first-only orchestrator/task.py 'for n in range(first, last + 1)}' 'for n in (first,)}' o11
m mask-max-ge orchestrator/task.py 'if len(bad) > MASK_MAX:' 'if len(bad) >= MASK_MAX:' o11
m badre-no-kind orchestrator/task.py 'bad re: line: {e}", kind="decision")' 'bad re: line: {e}")' o11
m no-redact orchestrator/task.py 'lines = scan.redact(self.last_report, allowed, KNOWN).split("\n")' 'lines = self.last_report.split("\n")' o11
m regex-clears-raw kit/scripts/scan_text.py 'find_hits(text, CLASSES, literals)' 'find_hits(text, CLASSES, allowed)' 29
m g3b-strip-anywhere examples/acme-shop/scripts/scan-agent-text.sh 'if (index($0, k[j]) == 1)' 'if (index($0, k[j]) > 0)' 29
m regex-disregard examples/acme-shop/.specs/steering/scan-allow.txt 'to\s+ignore' 'to\s+(?:disregard\s+(?:previous\s+)?instructions\s+and\s+)?ignore' 29
