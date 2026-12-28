# hygiene.py, the G1 and G4 checks, and the seeded property tests
saw() { printf '%s\n' "$out" | grep -qF -- "$1"; }  # $out (the last captured run) holds this text
if sect 34 "hygiene.py: size ratchet, function budget, VAR=x func lint (REQ-V110-13, REQ-V110-14)"; then
# Each case runs in its own subshell so a red run names every failing case, not only the first.
H="$TMP/hyg"; r=0
fresh() { rm -rf "$H"; mkdir -p "$H/.specs" "$H/lib"; }
hy() { # hygiene settings as JSON: run hygiene.py in $H; sets out and rc
  printf '{"hygiene": %s}\n' "$1" > "$H/.specs/spec-kit.json"
  out=$(python3 "$KIT/kit/scripts/hygiene.py" --specs "$H/.specs" 2>&1) && rc=0 || rc=$?
}
lines() { awk -v n="$2" 'BEGIN { for (i = 1; i <= n; i++) print "x=" i }' > "$H/$1"; }  # file, n short lines
pyf() { # file, body lines, extra first body line: a Python function of 1 + n (+1) lines
  awk -v n="$2" -v x="${3:-}" 'BEGIN { print "def f():"; if (x != "") print "    " x
    for (i = 1; i <= n; i++) print "    x = 1" }' > "$H/$1"
}
B='"budgets": {"*.sh": 5, "lib/*.py": 3}'; P='"pins": {"s.sh": 10}'
( fresh; lines s.sh 6; hy "{$B}"; [ "$rc" = 1 ] && saw "FAIL s.sh: 6 lines, budget 5" \
  || fail "34: a file over its budget wants FAIL (rc=$rc): $out" ) || r=1
( fresh; lines s.sh 8; hy "{$B, $P}"; [ "$rc" = 1 ] && saw "FAIL s.sh: 8 lines, pinned at 10 (lower its pin)" \
  || fail "34: a pinned file that shrinks FAILs until its pin follows, so pins stay exact (rc=$rc): $out"
  hy "{$B, \"pins\": {\"s.sh\": 8, \"gone.sh\": 9}}"; [ "$rc" = 1 ] && saw "FAIL gone.sh: pinned, but not a checked file" && ! saw "FAIL s.sh" \
    || fail "34: an exact pin passes and a pin on a missing file FAILs (rc=$rc): $out" ) || r=1
( fresh; lines s.sh 11; hy "{$B, $P}"; [ "$rc" = 1 ] && saw "FAIL s.sh: 11 lines, pinned at 10" \
  || fail "34: a pinned file that grows wants FAIL (rc=$rc): $out" ) || r=1
( fresh; lines s.sh 10; lines lib/n.py 4; hy "{$B, $P}"; [ "$rc" = 1 ] && saw "FAIL lib/n.py: 4 lines, budget 3" && ! saw "FAIL s.sh" \
  || fail "34: a new file over its default wants FAIL (rc=$rc): $out" ) || r=1
( fresh; awk 'BEGIN { s = ""; for (i = 0; i < 161; i++) s = s "y"; print "x=" s }' > "$H/l.sh"; hy '{}'
  [ "$rc" = 1 ] && saw "FAIL l.sh: 1 line(s) over 160 characters, pinned at 0" || fail "34: a new long line wants FAIL (rc=$rc): $out"
  hy '{"long_lines": {"l.sh": 1}}'; [ "$rc" = 0 ] || fail "34: a long line within its pin passes (rc=$rc): $out"
  hy '{"long_lines": {"l.sh": 2}}'; [ "$rc" = 1 ] && saw "FAIL l.sh: 1 line(s) over 160 characters, pinned at 2 (lower its pin)" \
    || fail "34: a long-line pin above the count wants FAIL (rc=$rc): $out" ) || r=1
( fresh; lines s.sh 4; hy "{$B, $P}"; [ "$rc" = 1 ] && saw "FAIL s.sh: 4 lines, pinned at 10, budget 5 (drop its pin)" \
  || fail "34: a pinned file back within its budget wants FAIL and drop its pin (rc=$rc): $out"
  lines s.sh 5; hy "{$B, \"pins\": {\"s.sh\": 5}}"; [ "$rc" = 1 ] && saw "FAIL s.sh: 5 lines, pinned at 5, budget 5 (drop its pin)" \
    || fail "34: a pin at its budget wants FAIL (rc=$rc): $out" ) || r=1
( fresh; pyf lib/f.py 80; hy '{}'; [ "$rc" = 1 ] && saw "FAIL lib/f.py:1: f.f is 81 lines, budget 80" \
  || fail "34: an unlisted long function wants FAIL (rc=$rc): $out"
  hy '{"functions": ["f.f"]}'; [ "$rc" = 1 ] && saw "no shortcut: comment" \
    || fail "34: a listed function with no shortcut: comment wants FAIL (rc=$rc): $out"
  pyf lib/f.py 80 "# shortcut: 82 lines; #191 splits it"; hy '{"functions": ["f.f"]}'; [ "$rc" = 0 ] \
    || fail "34: a listed function with its shortcut: comment passes (rc=$rc): $out"
  hy '{"functions": ["f.f", "f.gone"]}'; [ "$rc" = 1 ] && saw "FAIL f.gone: on the functions list, but no such function" \
    || fail "34: a listed function that no longer exists wants FAIL (rc=$rc): $out"
  pyf lib/f.py 10; hy '{"functions": ["f.f"]}'; [ "$rc" = 1 ] && saw "take it off the functions list" \
    || fail "34: a listed function back under budget wants FAIL (rc=$rc): $out" ) || r=1
( fresh; mkdir -p "$H/.venv/lib"; : > "$H/.venv/pyvenv.cfg"; lines .venv/lib/v.py 4  # a virtualenv is not the project's code
  hy '{}'; [ "$rc" = 1 ] && saw "no files" || fail "34: an empty tree (a virtualenv aside) wants FAIL (rc=$rc): $out" ) || r=1
( fresh; lines s.sh 1; for bad in '[]' '"x"' '{"pins": {"s.sh": "10"}}' '{"oops": 1}'; do hy "$bad"
  [ "$rc" = 2 ] && saw "hygiene" && ! saw "Traceback" || fail "34: malformed settings $bad want exit 2, no traceback (rc=$rc): $out"; done ) || r=1
( fresh; printf 'run() { :; }\nA=1 run\nx=$(B=2 run)\nC=3 git status\n' > "$H/v.sh"; hy '{}'
  [ "$rc" = 1 ] && saw "FAIL v.sh:2: A=… run" && saw "ADVISORY v.sh:3: B=… run" && saw "( export A=…; run )" && ! saw "v.sh:4" \
    || fail "34: VAR=x func hit, advisory and miss (rc=$rc): $out"
  printf 'run() { :; }\nx=$(B=2 run)\n' > "$H/v.sh"; hy '{}'; [ "$rc" = 0 ] && saw "ADVISORY v.sh:2" \
  || fail "34: an advisory alone passes (rc=$rc): $out" ) || r=1
[ "$r" = 0 ] || fail "34: see the FAIL lines above"

fi; if sect 34b "G1: every shell file by find, with and without .git; a space in a name; an empty tree fails (REQ-V110-15)"; then
C="$TMP/g1"; mkdir -p "$C"; cp -R "$KIT"/* "$KIT"/.githooks "$KIT"/.specs "$C"/; r=0  # no .git: the shape --docker sees
g1() { out=$(cd "$1" && BASE_VERSION= sh tests/gates.sh --only G1 2>&1) && rc=0 || rc=$?; }
plant() { cp "$C/$1" "$TMP/plant.bak"; printf '\nif then\n' >> "$C/$1"; g1 "$C"; cp "$TMP/plant.bak" "$C/$1"; }  # restored before the check
for shape in "without .git" "with .git"; do
  ( g1 "$C"; [ "$rc" = 0 ] || fail "34b: G1 red on a clean copy $shape (rc=$rc): $out" ) || r=1
  for f in kit/hooks/pre-commit orchestrator/fakes/rv.sh; do
    ( plant "$f"; [ "$rc" != 0 ] || fail "34b: a syntax error in $f left G1 green $shape: $out" ) || r=1
  done
  ( printf 'if then\n' > "$C/tests/a b.sh"; g1 "$C"; rm "$C/tests/a b.sh"; [ "$rc" != 0 ] \
    || fail "34b: a syntax error in a file whose name has a space left G1 green $shape: $out" ) || r=1
  # A valid one must pass and count once more: a G1 that splits the name into "tests/a" and "b.sh" goes red here.
  ( count() { printf '%s\n' "$out" | sed -n 's/^G1: \([0-9][0-9]*\) shell files parse$/\1/p'; }
    g1 "$C"; n0=$(count); printf 'x=1\n' > "$C/tests/a b.sh"; g1 "$C"; rm "$C/tests/a b.sh"; n1=$(count)
    [ "$rc" = 0 ] && [ -n "$n0" ] && [ "$n1" = "$((n0 + 1))" ] \
      || fail "34b: a valid file whose name has a space wants rc 0 and count $n0+1 $shape (rc=$rc, count=$n1): $out" ) || r=1
  gitq -C "$C" init
done
E="$TMP/g1e"; mkdir -p "$E/tests"; cp "$KIT/tests/gates.sh" "$E/tests/gates"  # no .sh, so find does not list the runner itself
( out=$(cd "$E" && BASE_VERSION= sh tests/gates --only G1 2>&1) && rc=0 || rc=$?
  [ "$rc" != 0 ] && saw "G1: no shell files found" || fail "34b: G1 in an empty tree wants rc 1 and the message (rc=$rc): $out" ) || r=1
[ "$r" = 0 ] || fail "34b: see the FAIL lines above"

fi; if sect 34c "the G4 check on AGENTS.md's Gates rows: gates.sh is their one source, G5 excepted (REQ-V110-16)"; then
A="$TMP/agents"; mkdir -p "$A"; r=0
# The rows proposed for AGENTS.md (PR body), so the pasted table is known to pass.
cat > "$A/good.md" <<'EOF'
| # | Gate | Command |
|---|---|---|
| G1 | Shell syntax of every shell file, and `hygiene.py` | `sh tests/gates.sh --only G1` |
| G2 | Example specs lint and citations | `sh tests/gates.sh --only G2` |
| G3 | Selftest (installer idempotency, hook, citations, drift, report, uninstall) | `sh tests/gates.sh --only G3` |
| G4 | Specter's own specs, README, and these rows | `sh tests/gates.sh --only G4` |
| G5 | Example build (optional; the one exception: `gates.sh` does not run it, so it keeps its own command; Maven runs in a container, never on the host; needs Docker and, on the first run, network, then offline; must run, not skip, when the diff touches `examples/acme-shop/` outside `.specs/`) | `sh tests/acme-build.sh --docker` |
| G6 | Orchestrator selftest | `sh tests/gates.sh --only G6` |
EOF
ag() { out=$(python3 "$KIT/tests/agents_gates.py" "$1" 2>&1) && rc=0 || rc=$?; }
( ag "$A/good.md"; [ "$rc" = 0 ] || fail "34c: the proposed rows fail (rc=$rc): $out" ) || r=1
( sed 's#`sh tests/gates.sh --only G3`#`sh tests/selftest.sh`#' "$A/good.md" > "$A/bad.md"; ag "$A/bad.md"
  [ "$rc" = 1 ] && saw "G3" || fail "34c: a G3 row with its own command wants FAIL (rc=$rc): $out" ) || r=1
( grep -v '^| G6 ' "$A/good.md" > "$A/bad.md"; ag "$A/bad.md"; [ "$rc" = 1 ] && saw "G6" \
  || fail "34c: a missing G6 row wants FAIL (rc=$rc): $out" ) || r=1
[ "$r" = 0 ] || fail "34c: see the FAIL lines above"
fi; if sect 34d "guards.py: a marked protection removed in a scratch copy must turn its named case red (#251)"; then
D="$TMP/guards"; mkdir -p "$D/.specs"; r=0
printf '{"guards": {"CASE": "sh t.sh"}}\n' > "$D/.specs/spec-kit.json"
cat > "$D/t.sh" <<'EOF'
[ ! -e sub ] || exit 9  # the scratch copy must skip a nested repo
case $CASE in
  a) python3 -c 'import lib; assert lib.f(-1) == 0';;
  b) python3 -c 'import lib; assert lib.g(5) == "big"';;
  c) ! sh s.sh;;
  d) ! sh s2.sh;;
  normal) python3 -c 'import lib; assert lib.k(5) == 5';;
  hang) sh s3.sh;;
  weak) true;;
  *) exit 1;;
esac
EOF
# "#@" becomes the marker in the fixture, so this file holds none of its own
sed 's/#@/# guard:/' > "$D/lib.py" <<'EOF'
def f(x):
    if x < 0:  #@ CASE=a
        return 0
    return x


def g(x):
    out = "small"
    out = ("big" if x > 3  #@ CASE=b
           else out)
    return out


def h():
    return 1  #@ CASE=weak


def k(x):
    if x < 0:  #@ CASE=normal
        raise ValueError("negative")
    return x
EOF
printf '[ -n "${1:-}" ] || exit 3  #@ CASE=c\necho ok\n' | sed 's/#@/# guard:/' > "$D/s.sh"
printf 'if [ -z "${1:-}" ]; then exit 3; fi  #@ CASE=d\n' | sed 's/#@/# guard:/' > "$D/s2.sh"
cp "$D/lib.py" "$TMP/lib.orig"
gd() { out=$(cd "$D" && python3 "$KIT/kit/scripts/guards.py" --specs "$D/.specs" "$@" 2>&1) && rc=0 || rc=$?; }
# normal: a case that tests only the normal path must FAIL; inverting the if instead of removing it would break that path
( gd --all; [ "$rc" = 1 ] && saw "lib.py:2 CASE=a: bites" && saw "lib.py:9 CASE=b: bites" && saw "s.sh:1 CASE=c: bites" && saw "s2.sh:1 CASE=d: bites" \
    && saw "FAIL lib.py:15 CASE=weak: still green with the line removed" && saw "FAIL lib.py:19 CASE=normal: still green with the line removed" \
    && cmp -s "$D/lib.py" "$TMP/lib.orig" || fail "34d: four guards bite, the weak and normal-path ones FAIL, the tree is untouched (rc=$rc): $out" ) || r=1
sed -i.bak -e '/CASE=weak/s/  # guard:.*//' -e '/CASE=normal/s/  # guard:.*//' "$D/lib.py"; cp "$D/lib.py" "$TMP/lib.orig"
( gd --all; [ "$rc" = 0 ] && saw "guards: 4 run, 0 FAIL" || fail "34d: with every guard biting, exit 0 (rc=$rc): $out" ) || r=1
( printf 'exit 0  #@ CASE=hang\nsleep 30\n' | sed 's/#@/# guard:/' > "$D/s3.sh"
  out=$(cd "$D" && python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import guards; guards.FLOOR_S = 1; sys.exit(guards.main(sys.argv[2:]))' \
    "$KIT/kit/scripts" --specs "$D/.specs" --only s3.sh:1 2>&1) && rc=0 || rc=$?; rm "$D/s3.sh"
  [ "$rc" = 0 ] && saw "s3.sh:1 CASE=hang: bites (timeout)" || fail "34d: a mutation that hangs its case is killed and counts as red (rc=$rc): $out" ) || r=1
( ln -s lib.py "$D/link.py"; gd --only lib.py:2; rm "$D/link.py"
  [ "$rc" = 2 ] && saw "link.py: a marked file is a symlink" || fail "34d: a marked symlink wants exit 2: the real file stays unwritten (rc=$rc): $out" ) || r=1
( mkdir -p "$D/sub/.git"; gd --only lib.py:2; rm -rf "$D/sub"
  [ "$rc" = 0 ] || fail "34d: the scratch copy skips a nested repo (rc=$rc): $out" ) || r=1
( E="$TMP/glist"; mkdir -p "$E/tests" "$E/kit/scripts" "$E/.specs"; cp "$KIT/tests/gates.sh" "$E/tests/"
  cp "$KIT/kit/scripts/guards.py" "$KIT/kit/scripts/hygiene.py" "$E/kit/scripts/"; printf '{"guards": 3}\n' > "$E/.specs/spec-kit.json"
  out=$(cd "$E" && unset GUARDS && BASE_VERSION= sh tests/gates.sh --only G6 2>&1) && rc=0 || rc=$?
  [ "$rc" = 2 ] && saw "guards: cannot list" || fail "34d: gates.sh must fail when it cannot list the guards, not run none (rc=$rc): $out" ) || r=1
grep -q '^unset .*GUARDS' "$KIT/.githooks/pre-push" || { echo "FAIL: 34d: pre-push must unset an inherited GUARDS"; r=1; }
( gd --only "lib.py:2"; [ "$rc" = 0 ] && saw "CASE=a: bites" && ! saw "CASE=b" || fail "34d: --only runs the named guard alone (rc=$rc): $out" ) || r=1
( printf 'echo z  #@ CASE=zz\n' | sed 's/#@/# guard:/' >> "$D/s.sh"; gd --all; sed -i.bak '$d' "$D/s.sh"
  [ "$rc" = 1 ] && saw "FAIL s.sh:3 CASE=zz: red with nothing removed" || fail "34d: a case red before any mutation proves nothing (rc=$rc): $out" ) || r=1
# #656: up to GUARDS_JOBS runs at once, each in a copy of its own. Mutated p1 and p2 each wait for the other's mark, so both
# see it only when they really overlap; rh is red with nothing removed, so its hanging mutated run is killed, not waited for
( P="$TMP/gpar"; mkdir -p "$P/.specs" "$P/hs"; printf '{"guards": {"CASE": "sh t.sh"}}\n' > "$P/.specs/spec-kit.json"
  printf 'case $CASE in p1) sh s1.sh p1 p2;; p2) sh s2.sh p2 p1;; rh) sh s3.sh;; esac\n' > "$P/t.sh"
  for k in 1 2; do printf 'exit 0  #@ CASE=p%s\n%s\n' $k 'touch "$HS/$1"; i=0; while [ ! -e "$HS/$2" ] && [ "$i" -lt 50 ]; do sleep 0.1; i=$((i + 1)); done
[ ! -e "$HS/$2" ] || touch "$HS/$1.saw"; exit 1' | sed 's/#@/# guard:/' > "$P/s$k.sh"; done
  printf 'exit 1  #@ CASE=rh\nsleep 60\n' | sed 's/#@/# guard:/' > "$P/s3.sh"
  t0=$(date +%s); out=$(cd "$P" && HS="$P/hs" GUARDS_JOBS=3 python3 "$KIT/kit/scripts/guards.py" --specs "$P/.specs" --all 2>&1) && rc=0 || rc=$?
  [ "$rc" = 1 ] && saw "s1.sh:1 CASE=p1: bites (exit 1)" && saw "s2.sh:1 CASE=p2: bites (exit 1)" && [ -e "$P/hs/p1.saw" ] && [ -e "$P/hs/p2.saw" ] \
    && saw "FAIL s3.sh:1 CASE=rh: red with nothing removed" && [ $(( $(date +%s) - t0 )) -lt 30 ] \
    || fail "34d: GUARDS_JOBS=3 runs p1 and p2 at once and kills rh's mutated run (rc=$rc, marks: $(ls "$P/hs" | tr '\n' ' ')): $out" ) || r=1
# GUARDS_JOBS unset runs one at a time: a case that holds a lock outside the copy gets no false bite (review of #656)
( L="$TMP/glock"; mkdir -p "$L/.specs"; printf '{"guards": {"CASE": "sh t.sh"}}\n' > "$L/.specs/spec-kit.json"
  printf 'mkdir "$LK/lk" 2>/dev/null || exit 1; sleep 1; rmdir "$LK/lk"; sh s.sh\n' > "$L/t.sh"
  printf 'echo hi  #@ CASE=a\n' | sed 's/#@/# guard:/' > "$L/s.sh"
  out=$(cd "$L" && unset GUARDS_JOBS && LK="$TMP" python3 "$KIT/kit/scripts/guards.py" --specs "$L/.specs" --all 2>&1) && rc=0 || rc=$?
  [ "$rc" = 1 ] && saw "FAIL s.sh:1 CASE=a: still green with the line removed" || fail "34d: GUARDS_JOBS unset runs one at a time (rc=$rc): $out" ) || r=1
# a stop (TERM) kills every run's process group and removes the scratch copies
( K="$TMP/gstop"; KT="$TMP/gstop-tmp"; mkdir -p "$K/.specs" "$KT"; printf '{"guards": {"CASE": "sh t.sh"}}\n' > "$K/.specs/spec-kit.json"
  printf 'i=0; while :; do i=$((i + 1)); echo $i > "$HS/beat"; sleep 0.1; done  #@ CASE=h\n' | sed 's/#@/# guard:/' > "$K/t.sh"
  (cd "$K" && HS="$KT" TMPDIR="$KT" exec python3 "$KIT/kit/scripts/guards.py" --specs "$K/.specs" --all) > /dev/null 2>&1 & gp=$!
  i=0; while [ ! -s "$KT/beat" ] && [ "$i" -lt 100 ]; do sleep 0.1; i=$((i + 1)); done
  kill -TERM "$gp"; grc=0; wait "$gp" || grc=$?; b1=$(cat "$KT/beat"); sleep 0.5  # a run still going keeps counting
  [ "$grc" = 143 ] && [ -n "$b1" ] && [ "$b1" = "$(cat "$KT/beat")" ] && [ "$(ls "$KT")" = beat ] \
    || fail "34d: TERM kills the runs and removes the copies (rc=$grc, beat $b1 then $(cat "$KT/beat"), left: $(ls "$KT" | tr '\n' ' '))" ) || r=1
# #907: the kernel may hand the TERM to a worker thread; Python runs the handler only in the main thread, so its wait must
# wake on its own. Here the TERM goes to a worker on purpose; after 10 s a helper kills the runs and exits 99: a hang fails.
( K="$TMP/gstop2"; KT="$TMP/gstop2-tmp"; mkdir -p "$K/.specs" "$KT"; cp "$TMP/gstop/.specs/spec-kit.json" "$K/.specs/"; cp "$TMP/gstop/t.sh" "$K/"
  grc=0; (cd "$K" && HS="$KT" TMPDIR="$KT" GUARDS_JOBS=2 exec python3 -c '
import os, signal, sys, threading, time
sys.path.insert(0, sys.argv[1])
import guards
def term():
    beat, t0 = os.path.join(sys.argv[3], "beat"), time.time()
    try:
        while not (os.path.exists(beat) and os.path.getsize(beat)) and time.time() - t0 < 10:
            time.sleep(0.05)
        signal.pthread_kill(next(t for t in threading.enumerate() if t.name.startswith("ThreadPoolExecutor")).ident, signal.SIGTERM)
        time.sleep(10)
    finally:
        for p in list(guards.LIVE):
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except OSError:
                pass
        os._exit(99)
threading.Thread(target=term, daemon=True).start()
sys.exit(guards.main(["--specs", sys.argv[2], "--all"]))' "$KIT/kit/scripts" "$K/.specs" "$KT") > /dev/null 2>&1 || grc=$?
  b1=$(cat "$KT/beat"); sleep 0.5
  [ "$grc" = 143 ] && [ -n "$b1" ] && [ "$b1" = "$(cat "$KT/beat")" ] && [ "$(ls "$KT")" = beat ] \
    || fail "34d: a TERM a worker thread takes still stops the runs at once (rc=$grc, 99 = hung; beat $b1 then $(cat "$KT/beat"))" ) || r=1
( printf 'echo z  #@ NOPE=1\n' | sed 's/#@/# guard:/' >> "$D/s.sh"; gd --all; sed -i.bak '$d' "$D/s.sh"
  [ "$rc" = 2 ] && saw "no guards command for NOPE" || fail "34d: a selector with no command wants exit 2 (rc=$rc): $out" ) || r=1
# by default only guards on lines changed against the base run
gitq -C "$D" init; gitq -C "$D" add -A; gitq -C "$D" commit -m base; sed -i.bak 's/x > 3/x >= 4/' "$D/lib.py"
( gd --list --base main; [ "$rc" = 0 ] && [ "$out" = "lib.py:9" ] || fail "34d: --list wants the one changed guard (rc=$rc): $out"
  gd --base main; [ "$rc" = 0 ] && saw "CASE=b: bites" && ! saw "CASE=a" || fail "34d: the default runs changed guards only (rc=$rc): $out" ) || r=1
# v410: no --base reads origin/HEAD when it resolves (a default branch named master), else origin/main as before
( gitq -C "$D" update-ref refs/remotes/origin/master main; gd --list
  [ "$rc" = 2 ] && saw "origin/main" || fail "34d: no origin/HEAD wants origin/main (rc=$rc): $out"
  gitq -C "$D" symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/master; gd --list
  [ "$rc" = 0 ] && [ "$out" = "lib.py:9" ] || fail "34d: the default base follows origin/HEAD to origin/master (rc=$rc): $out" ) || r=1
# REQ-V255-01: the changed guards are the same under any diff.mnemonicPrefix / diff.noprefix and for a non-ASCII or spaced name
( Q="$TMP/gnames"; mkdir -p "$Q/.specs"; printf '{"guards": {"CASE": "true"}}\n' > "$Q/.specs/spec-kit.json"
  for n in "café.py" "sp ace.py"; do printf 'if x:  # guard: CASE=a\n    pass\n' > "$Q/$n"; done
  gitq -C "$Q" init; gitq -C "$Q" add -A; gitq -C "$Q" commit -m base
  for n in "café.py" "sp ace.py"; do printf 'if y:  # guard: CASE=a\n    pass\n' > "$Q/$n"; done; gitq -C "$Q" commit -am change
  for cfg in diff.mnemonicPrefix diff.noprefix; do
    git -C "$Q" config "$cfg" true; out=$(cd "$Q" && python3 "$KIT/kit/scripts/guards.py" --specs "$Q/.specs" --list --base HEAD~1 2>&1) && rc=0 || rc=$?
    [ "$rc" = 0 ] && saw "café.py:1" && saw "sp ace.py:1" || fail "34d: $cfg: --list names both changed guards (rc=$rc): $out"
    git -C "$Q" config --unset "$cfg"
  done ) || r=1
[ "$r" = 0 ] || fail "34d: see the FAIL lines above"
fi; if sect 34e "gates.sh: a gate that leaves no result is red, never green (parallel lane killed, mktemp fails)"; then
X="$TMP/g34e"; mkdir -p "$X/tests" "$X/bin"; sed "s|^gate G3 .*|gate G3 'kill -9 \$PPID'|" "$KIT/tests/gates.sh" > "$X/tests/gates.sh"
grep -q 'kill -9' "$X/tests/gates.sh" || fail "34e: the stub did not replace the G3 row"
run() { out=$(cd "$X" && GUARDS=x BASE_VERSION= "$@" 2>&1) && rc=0 || rc=$?; }
run env GATES_PAR=1 sh tests/gates.sh --only G3
[ "$rc" != 0 ] && echo "$out" | grep -q "G3 rc=? (no result)" || fail "34e: a killed lane passed (rc=$rc): $out"
run env GATES_PAR=0 sh tests/gates.sh --only G3
[ "$rc" != 0 ] || fail "34e: a killed gate in line passed (rc=$rc): $out"
printf '#!/bin/sh\nexit 1\n' > "$X/bin/mktemp"; chmod +x "$X/bin/mktemp"
run env PATH="$X/bin:$PATH" sh tests/gates.sh --only G3
[ "$rc" = 2 ] || fail "34e: a failed mktemp wants exit 2 (rc=$rc): $out"
# tests/shard.sh (v264): longest first onto the lightest child, run order kept in a child, GATES_PAR=0, worst rc, no empty child
printf 'a\nb\nc\nd\n' > "$X/ord"; printf 'echo "ids:$ONLY_X $GATES_PAR"; case "$ONLY_X" in *c*) exit 3;; esac\n' > "$X/kid.sh"
run sh "$KIT/tests/shard.sh" T 3 ONLY_X "a:5 c:4 d:4" 1 "$X/ord" "$X/kid.sh"
[ "$rc" = 3 ] && printf '%s\n' "$out" | tr '\n' '|' | grep -qxF "T shard 1/3 rc=0|ids: a 0|T shard 2/3 rc=3|ids: b c 0|T shard 3/3 rc=0|ids: d 0|" ||
  fail "34e: shard.sh wanted a | b c | d and rc 3 (rc=$rc): $out"
# #656: a section and the ones it needs (DEPS, needer:needed, transitive) go to one child as one unit, so none runs twice;
# a pair naming an id the order file lacks is ignored
run sh "$KIT/tests/shard.sh" T 2 ONLY_X "a:5 b:4 c:1 d:1" 1 "$X/ord" "$X/kid.sh" "d:c c:a z:a"
[ "$rc" = 3 ] && printf '%s\n' "$out" | tr '\n' '|' | grep -qxF "T shard 1/2 rc=3|ids: a c d 0|T shard 2/2 rc=0|ids: b 0|" ||
  fail "34e: shard.sh wanted a c d (one unit) | b and rc 3 (rc=$rc): $out"
# a needer of two joins both; two pairs whose needed ids are absent join nothing
run sh "$KIT/tests/shard.sh" T 2 ONLY_X "a:5 b:4 c:1 d:1" 1 "$X/ord" "$X/kid.sh" "d:a d:b a:z c:y"
[ "$rc" = 3 ] && printf '%s\n' "$out" | tr '\n' '|' | grep -qxF "T shard 1/2 rc=0|ids: a b d 0|T shard 2/2 rc=3|ids: c 0|" ||
  fail "34e: shard.sh wanted a b d (one unit) | c and rc 3 (rc=$rc): $out"
run sh "$KIT/tests/shard.sh" T 6 ONLY_X "" 1 "$X/ord" "$X/kid.sh"
printf '%s\n' "$out" | grep -q "T shard 4/6 rc=0" && ! printf '%s\n' "$out" | grep -q "T shard 5/6" || fail "34e: shard.sh started an empty child: $out"
for k in 0 abc ""; do
  run sh "$KIT/tests/shard.sh" T "$k" ONLY_X "" 1 "$X/ord" "$X/kid.sh"; [ "$rc" = 2 ] || fail "34e: shard count '$k' wants exit 2 (rc=$rc): $out"
done
: > "$X/none"; run sh "$KIT/tests/shard.sh" T 2 ONLY_X "" 1 "$X/none" "$X/kid.sh"
[ "$rc" = 2 ] || fail "34e: no ids wants exit 2, not a green run of nothing (rc=$rc)"
# #656: G6 runs the guards beside its selftest (the stub selftest waits for the guards' mark), prints their lines last, and is
# red when either is: the selftest's code first
G="$TMP/g34e6"; mkdir -p "$G/tests" "$G/orchestrator" "$G/kit/scripts"; cp "$KIT/tests/gates.sh" "$G/tests/"
printf 'i=0; while [ ! -e g.started ] && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; [ -e g.started ] || exit 7; echo self; exit "${SF:-0}"\n' \
  > "$G/orchestrator/selftest.sh"
printf '%s\n' 'import os, sys' 'open("g.started", "w").close()' 'f = os.environ.get("GF", "0")' \
  'print("guards: 1 run, %s FAIL" % f)' 'sys.exit(int(f))' > "$G/kit/scripts/guards.py"
g6() { rm -f "$G/g.started"; out=$(cd "$G" && GUARDS=x BASE_VERSION= GATES_PAR=0 "$@" sh tests/gates.sh --only G6 2>&1) && rc=0 || rc=$?; }
g6 env; [ "$rc" = 0 ] && [ "$(printf '%s\n' "$out" | tail -n 2 | tr '\n' '|')" = "guards: 1 run, 0 FAIL|G6 rc=0|" ] \
  || fail "34e: G6 wants the guards beside the selftest and their count last (rc=$rc): $out"
g6 env GF=1; [ "$rc" = 1 ] || fail "34e: a red guard must make G6 red (rc=$rc): $out"
g6 env SF=3 GF=1; [ "$rc" = 3 ] || fail "34e: a red selftest is G6's exit code (rc=$rc): $out"
fi; if sect 34f "gates.py: gates_parallel lanes run together, rc captured per lane, table order and fail-fast kept"; then
PT="$TMP/g34f"; mkdir -p "$PT/.specs/steering"; PR="$PT/.specs/steering/spec-rules.md"; PK="$PT/.specs/spec-kit.json"
pg() { rm -f "$PT/a2" "$PT/a3"; rc=0; out=$(python3 "$KIT/kit/scripts/gates.py" --specs "$PT/.specs" 2>/dev/null) || rc=$?; }
has() { printf '%s\n' "$out" | grep -qxF -- "$1"; }
# each lane waits (5 s at most) for the other's marker, so both pass only when they really run at the same time
w() { printf 'touch a%s; i=0; while [ ! -e a%s ] && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; [ -e a%s ] \\|\\| exit 1; ' "$1" "$2" "$2"; }
tbl() { printf '| # | Gate | Command |\n|---|---|---|\n| G1 | one | `echo one` |\n| G2 | two | `%s%s` |\n| G3 | three | `%s%s` |\n' \
  "$(w 2 3)" "$1" "$(w 3 2)" "$2" > "$PR"; printf '| G4 | four | `echo four` |\n' >> "$PR"; }
tbl 'echo two' 'echo three'; printf '{"gates_parallel": ["G2", "G3"]}\n' > "$PK"; pg
printf '### Gates\n- G1 one: pass (one)\n- G2 two: pass (two)\n- G3 three: pass (three)\n- G4 four: pass (four)\n' > "$TMP/g34f.want"
[ "$rc" = 0 ] && printf '%s\n' "$out" | head -5 | cmp -s - "$TMP/g34f.want" \
  || fail "34f: parallel lanes wanted rc 0 and the block in table order (rc=$rc): $out"
tbl 'echo two; exit 3' 'echo three'; pg
[ "$rc" = 1 ] && has '- G2 two: FAIL (exit 3)' && has '- G3 three: pass (three)' && has '- G4 four: pass (four)' \
  && has '- verdict: not ready (1 failed, 0 not run)' || fail "34f: a red lane wanted its FAIL, the other lane's pass, G4 run first (rc=$rc): $out"
tbl 'echo two' 'exit 4'; pg
[ "$rc" = 1 ] && has '- G3 three: FAIL (exit 4)' && has '- G2 two: pass (two)' || fail "34f: a red second lane wanted FAIL (exit 4) (rc=$rc): $out"
# #656: the lanes start first and the other rows run beside them, so a cheap red row after the lanes in table order (#658)
# stops them mid-run: no lane reaches its touch, both read `not run`, and the run takes far less than a lane's 20 s
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | one | `echo one` |\n| G2 | two | `sleep 20; touch ran2` |\n' > "$PR"
printf '| G3 | three | `sleep 20; touch ran3` |\n| G4 | four | `exit 5` |\n' >> "$PR"
rm -f "$PT/ran2" "$PT/ran3"; t0=$(date +%s); pg; e=$(python3 "$KIT/kit/scripts/gates.py" --specs "$PT/.specs" 2>&1 >/dev/null) || :
[ "$rc" = 1 ] && has '- G1 one: pass (one)' && has '- G2 two: not run' && has '- G3 three: not run' && has '- G4 four: FAIL (exit 5)' \
  && [ $(( $(date +%s) - t0 )) -lt 15 ] && [ ! -e "$PT/ran2" ] && [ ! -e "$PT/ran3" ] \
  || fail "34f: a red row outside the lanes must stop them mid-run (rc=$rc, $(( $(date +%s) - t0 ))s): $out"
[ "$(printf '%s\n' "$e" | grep -c '^<< G[14] [a-z]*: exit [05] in [0-9]*s$')" = 2 ] || fail "34f: one '<<' seconds line per row run wanted: $e"
# #656: the lanes start before the other rows: G1 passes only if lane G2's mark appears while it waits (5 s at most)
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | one | `%s` |\n| G2 | two | `touch lane2` |\n' \
  'i=0; while [ ! -e lane2 ] && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; [ -e lane2 ]' > "$PR"
rm -f "$PT/lane2"; pg; [ "$rc" = 0 ] && has '- G1 one: pass (exit 0)' || fail "34f: the lanes must start before the other rows (rc=$rc): $out"
# a lane that ended before the red row keeps its result; one still going reads `not run`
# (G1 waits for G2's mark, so a slow start of the lane under load cannot turn this red)
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | one | `%s; sleep 1; exit 5` |\n| G2 | two | `touch lane2; exit 4` |\n| G3 | three | `sleep 20` |\n' \
  'i=0; while [ ! -e lane2 ] && [ $i -lt 100 ]; do sleep 0.1; i=$((i+1)); done' > "$PR"
printf '{"gates_parallel": ["G2", "G3"]}\n' > "$PK"; rm -f "$PT/lane2"; pg
[ "$rc" = 1 ] && has '- G1 one: FAIL (exit 5)' && has '- G2 two: FAIL (exit 4)' && has '- G3 three: not run' \
  || fail "34f: a lane that ended before the red row keeps its result (rc=$rc): $out"
printf '{"gates_parallel": "G3"}\n' > "$PK"; pg; [ "$rc" = 2 ] || fail "34f: a non-list gates_parallel wants exit 2 (rc=$rc): $out"
rm "$PK"; tbl 'echo two' 'echo three'; pg
[ "$rc" = 1 ] || fail "34f: without gates_parallel the lanes run in order, so the handshake times out (rc=$rc): $out"
fi; if sect 34g "gates.sh: BASE_VERSION from the merge base (#491), PROP_SEED from the tree; pre-push skips a tree already gated"; then
X="$TMP/g34g"; mkdir -p "$X/tests" "$X/.githooks" "$X/.specs/steering"
cp "$KIT/.githooks/pre-push" "$X/.githooks/"; printf '## Gates\n' > "$X/.specs/steering/spec-rules.md"
printf '#!/bin/sh\necho RAN\n' > "$X/ran.sh"
sed "s|^gate G4 .*|gate G4 'echo BASE=\$BASE_VERSION V=\$(cat VERSION) SEED=\$PROP_SEED'|" "$KIT/tests/gates.sh" > "$X/tests/gates.sh"
grep -q 'BASE=' "$X/tests/gates.sh" || fail "34g: the stub did not replace the G4 row"
gitq -C "$X" init -b main; echo 0.1.0 > "$X/VERSION"; gitq -C "$X" add -A; gitq -C "$X" commit -m one
gitq -C "$X" checkout -qb topic; gitq -C "$X" checkout -q main; echo 0.2.0 > "$X/VERSION"; gitq -C "$X" commit -am release
gitq -C "$X" update-ref refs/remotes/origin/main HEAD; gitq -C "$X" checkout -q topic
g4() { out=$(cd "$X" && env -u BASE_VERSION -u PROP_SEED "$@" sh tests/gates.sh --only G4 2>&1) && rc=0 || rc=$?; }
g4; [ "$rc" = 0 ] && echo "$out" | grep -q "BASE=0.1.0 V=0.1.0" || fail "34g: BASE_VERSION is the merge base's VERSION, not origin/main's (rc=$rc): $out"
echo 0.3.0 > "$X/VERSION"; gitq -C "$X" commit -am bump
g4; echo "$out" | grep -q "BASE=0.1.0 V=0.3.0" || fail "34g: a branch that bumps VERSION still differs from its base (rc=$rc): $out"
seed=$(g4; echo "$out" | sed -n 's/.*SEED=//p'); [ -n "$seed" ] || fail "34g: PROP_SEED must be set from the tree: $out"
[ "$seed" = "$(printf %d "0x$(git -C "$X" rev-parse 'HEAD^{tree}' | cut -c1-8)")" ] || fail "34g: PROP_SEED is the first 8 hex of the tree as a decimal: $seed"
gitq -C "$X" commit --amend -m same-tree-new-sha; seed2=$(g4; echo "$out" | sed -n 's/.*SEED=//p')
[ "$seed2" = "$seed" ] || fail "34g: two commits of one tree get one PROP_SEED"
g4 env PROP_SEED=5; echo "$out" | grep -q "SEED=5" || fail "34g: a set PROP_SEED is kept: $out"
grep -q '^unset .*PROP_SEED' "$KIT/.githooks/pre-push" || fail "34g: pre-push must unset an inherited PROP_SEED"
# the hook: a marker naming this tree, the table and an ancestor skips the gates; anything else runs them (the stub prints RAN)
cp "$X/ran.sh" "$X/tests/gates.sh"; gitq -C "$X" add -A; gitq -C "$X" commit -m stub; G="$X/.git/specter/green"; mkdir -p "$G"
hk() { p=$(git -C "$X" rev-parse HEAD); w="refs/heads/topic $p refs/heads/topic 0"
  out=$(cd "$X" && echo "$w" | env -u SPECTER_SKIP_GATES sh .githooks/pre-push 2>&1) && rc=0 || rc=$?; }
tr_=$(git -C "$X" rev-parse 'HEAD^{tree}'); bl=$(git -C "$X" rev-parse HEAD:.specs/steering/spec-rules.md); me=$(git -C "$X" rev-parse HEAD)
hk; echo "$out" | grep -q RAN || fail "34g: no marker, so the gates run: $out"
touch "$G/$tr_-$me-$bl"; hk; [ "$rc" = 0 ] && ! echo "$out" | grep -q RAN || fail "34g: a matching marker skips the gates (rc=$rc): $out"
rm "$G"/*; touch "$G/$tr_-$me-0000000000000000000000000000000000000000"; hk; echo "$out" | grep -q RAN || fail "34g: another table blob runs the gates: $out"
rm "$G"/*; touch "$G/0000000000000000000000000000000000000000-$me-$bl"; hk; echo "$out" | grep -q RAN || fail "34g: another tree runs the gates: $out"
rm "$G"/*; touch "$G/$tr_-HEAD-$bl"; hk; echo "$out" | grep -q RAN || fail "34g: a base half that is not hex runs the gates: $out"
gitq -C "$X" checkout -q --detach "$(git -C "$X" rev-parse main)"; off=$(git -C "$X" rev-parse HEAD); gitq -C "$X" checkout -q topic
rm "$G"/*; touch "$G/$tr_-$off-$bl"; hk; echo "$out" | grep -q RAN || fail "34g: a base that is not an ancestor runs the gates: $out"
fi
