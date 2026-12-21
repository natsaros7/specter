# spec_lint rules: tasks, decisions, review rounds, in-flight, the autonomy profile
if sect 10 "multi-line tasks: a REQ on a continuation line or a nested sub-item links the task"; then
T10="$TMP/t10/.specs/features/m-1"; mkdir -p "$T10"
printf '# m\n\n- [REQ-M-01] a\n' > "$T10/requirements.md"; printf 'REQ-M-01\n' > "$T10/design.md"
printf '%b\n' '- [ ] 1 wrapped task' '  continues here — [REQ-M-01]' '- [ ] 2 parent' '  - [ ] 2a child — [REQ-M-01]' '- [ ] 3 bare task' '' '  not part of task 3 [REQ-M-01]' '- [ ] 4 issue ref' '  #12 follow-up [REQ-M-01]' '\t- [ ] 5 tabbed' '\t\tcontinued [REQ-M-01]' > "$T10/tasks.md"
out=$(L --specs "$TMP/t10/.specs")
echo "$out" | grep -q "1 task(s) without a REQ link, e.g. '- \[ \] 3 bare task'" || fail "multi-line tasks: $out"

fi; if sect 11 "decisions log, cited ids, denylist, gates.py, 0.4.1-shaped project"; then
S="$TMP/t11/.specs"; mkdir -p "$S/features/d-1" "$S/steering" "$S/system"
printf '# d\n\nStatus: In progress\n\n### [REQ-DL-01] a\n\nLands D-1.\n\n### [REQ-DL-02] b\n\nNo back-link.\n' > "$S/features/d-1/requirements.md"
printf 'REQ-DL-01 REQ-DL-02\n' > "$S/features/d-1/design.md"; printf -- '- [ ] 1 a [REQ-DL-01] [REQ-DL-02]\n' > "$S/features/d-1/tasks.md"
printf 'See D-9 and the Zork.io gateway at Big Corp.\n' > "$S/system/notes.md"
out=$(L --specs "$S") || fail "0.4.1-shaped project (no decisions file, no denylist) no longer exits 0: $out"
echo "$out" | grep -v "^spec-lint:" | grep -q "FAIL\|D-9\|denylist" && fail "0.4.1-shaped project got a new FAIL: $out" || true
printf 'Cites REQ-DL-77.\n' >> "$S/system/notes.md"
out=$(L --specs "$S") || fail "unresolved REQ outside a feature must not FAIL"
echo "$out" | grep -q "WARN REQ-DL-77 is cited but defined in no requirements.md: system/notes.md:2$" || fail "unresolved REQ not warned: $out"
DEC="$S/steering/decisions.md"; deccfg() { printf '{"decisions": {"backlinks": %s}%s}\n' "$1" "${2:-}" > "$S/spec-kit.json"; }
printf '# Decisions\n\n| ID | Decision | Why | Where it lands | Supersedes |\n|---|---|---|---|---|\n| D-1 | x | y | REQ-DL-01, REQ-DL-02 | |\n' > "$DEC"
rc=0; out=$(L --specs "$S") || rc=$?
[ "$rc" = 1 ] && echo "$out" | grep -q "FAIL system/notes.md:1: D-9 is cited but has no row in steering/decisions.md" || fail "unresolved D- id: rc=$rc $out"
printf 'See D-1.\n' > "$S/system/notes.md"; out=$(L --specs "$S") || fail "resolved D- id still fails: $out"
echo "$out" | grep -q "back-link" && fail "back-links checked while off: $out" || true
deccfg '"warn"'; out=$(L --specs "$S") || fail "backlinks warn changed the exit code"
echo "$out" | grep -q "WARN features/d-1/requirements.md:9: REQ-DL-02 does not cite D-1, which lands on it" || fail "back-link warn: $out"
echo "$out" | grep -q "REQ-DL-01 does not cite" && fail "present back-link reported: $out" || true
deccfg true; rc=0; out=$(L --specs "$S") || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "FAIL features/d-1/requirements.md:9: REQ-DL-02 does not cite D-1" || fail "back-link fail: rc=$rc $out"
deccfg false; printf '| D-2 | x | y | REQ-DL-99 | |\n' >> "$DEC"
rc=0; out=$(L --specs "$S") || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "FAIL steering/decisions.md:6: D-2 lands on REQ-DL-99, which no requirements.md defines" || fail "undefined landing REQ: rc=$rc $out"
printf '| D-3 | x | y | REQ-DL-01 | D-2 |\n' >> "$DEC"; out=$(L --specs "$S") || fail "superseded row still checked: $out"
Z1=$(printf %s zork | shasum -a 256 | cut -c1-64); Z2=$(printf %s big-corp | shasum -a 256 | cut -c1-64); [ "$(L --hash-term "Big Corp")" = "$Z2" ] || fail "--hash-term pair"
[ "$(L --hash-term ZORK)" = "$Z1" ] || fail "--hash-term digest"
printf 'See D-1, the Zork.io gateway at Big Corp.\n' > "$S/system/notes.md"; deccfg false ", \"denylist_sha256\": [\"$Z1\", \"$Z2\"]"
rc=0; out=$(L --specs "$S") || rc=$?
[ "$rc" = 1 ] && echo "$out" | grep -q "FAIL system/notes.md:1: denylisted term (token #5)" && echo "$out" | grep -q "denylisted term (token #8)" || fail "denylist: rc=$rc $out"
echo "$out" | grep -qi "zork\|big" && fail "denylist echoed the term: $out" || true
GT="$TMP/t11g"; mkdir -p "$GT/.specs/steering"; gitq -C "$GT" init; echo x > "$GT/x"; gitq -C "$GT" add x; gitq -C "$GT" commit -m x
GR="$GT/.specs/steering/spec-rules.md"; gates() { python3 "$KIT/kit/scripts/gates.py" --specs "$GT/.specs" "$@"; }
printf '## Gates\n\n| # | Gate | Command |\n|---|---|---|\n| G1 | ok | `echo first ok` |\n| G2 | bad | `echo broke; exit 3` |\n| G3 | never | `touch ran3` |\n' > "$GR"
rc=0; out=$(gates 2>&1) || rc=$?
[ "$rc" = 1 ] && echo "$out" | grep -q "GATE FAILED: G2 bad (exit 3)" && echo "$out" | grep -q broke && [ ! -e "$GT/ran3" ] || fail "gates.py did not stop at G2: rc=$rc $out"
out=$(gates 2>/dev/null) && fail "red run exited 0" || true
printf '### Gates\n- G1 ok: pass (first ok)\n- G2 bad: FAIL (exit 3)\n- G3 never: not run\n' > "$TMP/g.want"; echo "$out" | head -4 | cmp -s - "$TMP/g.want" || fail "red gates block on stdout: $out"
echo "$out" | tail -1 | grep -qx -- "- verdict: not ready (1 failed, 1 not run)" || fail "red verdict: $out"
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | ok | `echo one` |\n| G2 | pipe | `printf "a\\n\\n" && echo x \\| tr x y` |\n' > "$GR"
out=$(gates 2>/dev/null) || fail "gates.py failed a green table"
printf '### Gates\n- G1 ok: pass (one)\n- G2 pipe: pass (y)\n' > "$TMP/g.want"; echo "$out" | head -3 | cmp -s - "$TMP/g.want" || fail "gates block: $out"
echo "$out" | tail -1 | grep -qx -- "- verdict: ready (2 passed)" || fail "gates verdict: $out"
# no bytecode in the kit folder (a trust path): gates.py loads scan_text.py, guards.py imports hygiene.py; the outer env must not hide it
NB="$TMP/nobyte"; mkdir -p "$NB"; cp -R "$KIT/kit/scripts" "$NB/scripts"; rm -rf "$NB/scripts/__pycache__"
env -u PYTHONDONTWRITEBYTECODE python3 "$NB/scripts/gates.py" --specs "$GT/.specs" >/dev/null 2>&1 || fail "no-bytecode: gates.py green run failed"
env -u PYTHONDONTWRITEBYTECODE python3 "$NB/scripts/guards.py" --list --specs "$GT/.specs" >/dev/null 2>&1 || true
[ -z "$(find "$NB" -name __pycache__ -o -name '*.pyc')" ] || fail "kit scripts wrote bytecode: $(find "$NB" -name __pycache__ -o -name '*.pyc')"
echo "$out" | grep -Eq "^- commit: [0-9a-f]{7,}\+dirty$" || fail "gates commit line: $out"
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | out | `printf "built\\n[INFO] -----\\n\\n=====\\n"` |\n' > "$GR"
gates 2>/dev/null | grep -qx -- "- G1 out: pass (built)" || fail "gates: the quoted line must skip separators and blanks"
gitq -C "$GT" add -A; gitq -C "$GT" commit -qm rules
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | ok | `echo fine` |\n' > "$GR"; gitq -C "$GT" commit -qam ok
out=$(gates 2>/dev/null) && echo "$out" | grep -Eq "^- commit: [0-9a-f]{7,}$" && ! echo "$out" | grep -q "tree changed" || fail "gates: a clean run is not clean: $out"
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | fmt | `echo y > x; echo formatted` |\n' > "$GR"; gitq -C "$GT" commit -qam fmt
out=$(gates 2>/dev/null); echo "$out" | grep -Eq "^- commit: [0-9a-f]{7,}\+dirty$" && echo "$out" | grep -qx -- "- tree changed during gates" || fail "gates: a gate that rewrote a file left the block clean: $out"
gitq -C "$GT" reset -q --hard
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | ok | `touch ran1` |\n| G2 | prose | run the tests |\n' > "$GR"
rc=0; out=$(gates 2>&1) || rc=$?; [ "$rc" = 2 ] && [ ! -e "$GT/ran1" ] && echo "$out" | grep -q "G2" || fail "row without a command: rc=$rc $out"
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | tests | `<exact command>` |\n' > "$GR"
rc=0; out=$(gates 2>&1) || rc=$?; [ "$rc" = 2 ] && echo "$out" | grep -q "template placeholder" || fail "placeholder ran: rc=$rc $out"
printf '# no table\n' > "$GR"; rc=0; out=$(gates 2>&1) || rc=$?; [ "$rc" = 2 ] && echo "$out" | grep -q "no Gates table" || fail "missing table: rc=$rc $out"
rm "$GR"; rc=0; gates >/dev/null 2>&1 || rc=$?; [ "$rc" = 2 ] || fail "missing spec-rules.md: rc=$rc"
python3 "$KIT/tests/gates_head_test.py" || fail "11: a gates.py --head case failed (FAIL lines above)"

fi; if sect 12 "review round: other-format decisions.md, D- id bounds, strict config, REQ WARN shape, sub-headings, hash-term, gates.py args"; then
S="$TMP/t12/.specs"; mkdir -p "$S/features/d-1" "$S/steering" "$S/system"; DEC="$S/steering/decisions.md"
printf '# d\n\nStatus: In progress\n\n### [REQ-D-01] a\n\n#### Acceptance\n\nLands D-1.\n' > "$S/features/d-1/requirements.md"
printf 'REQ-D-01\n' > "$S/features/d-1/design.md"; printf -- '- [ ] 1 a [REQ-D-01]\n' > "$S/features/d-1/tasks.md"
printf '# Decisions\n\nWe chose Postgres. D-DAY, D-1 and D-7 came up.\n\n| ID | Decision | Date |\n|---|---|---|\n| D-7 | x | 2026-01-01 |\n' > "$DEC"
out=$(L --specs "$S") || fail "decisions.md in another format changed the exit code: $out"
echo "$out" | grep -q "has no row" && fail "decisions.md without a decision row was checked: $out" || true
printf '| ID | Decision | Why | Where it lands | Supersedes |\n|---|---|---|---|---|\n| D-1 | x | y | REQ-D-01 | |\n' > "$DEC"
printf 'Not ids: [REQ-D-01] ADR-D-1 TLS-D-9 PO-D-3 D-1.md D-DAY D-ROM. Ids: D-9, D-N7 and D-R2C5.\n' > "$S/system/notes.md"
rc=0; out=$(L --specs "$S") || rc=$?; [ "$rc" = 1 ] || fail "unresolved ids passed: $out"
for d in D-9 D-N7 D-R2C5; do echo "$out" | grep -q "notes.md:1: $d is cited" || fail "$d not seen: $out"; done
[ "$(echo "$out" | grep -c 'is cited but has no row')" = 3 ] || fail "D- matched inside another id or a file name: $out"
printf '{"decisions": {"enabled": false}}\n' > "$S/spec-kit.json"; out=$(L --specs "$S") || fail "decisions.enabled false still checks: $out"
printf 'See D-1.\n' > "$S/system/notes.md"; printf '{"decisions": {"backlinks": true}}\n' > "$S/spec-kit.json"
out=$(L --specs "$S") || fail "back-link under a #### sub-heading not found: $out"
for cfg in '{"backlinks": "off"}' '{"backlinks": "false"}' '{"backlinks": 1}' '{"file": 3}' '{"backlink": true}' '{"enabled": "no"}' '[]'; do
  printf '{"decisions": %s}\n' "$cfg" > "$S/spec-kit.json"; rc=0; out=$(L --specs "$S" 2>&1) || rc=$?
  [ "$rc" != 0 ] && echo "$out" | grep -q "spec-kit.json: decisions" || fail "bad decisions config $cfg accepted: rc=$rc $out"
done
printf '{"unresolved_req": "loud"}\n' > "$S/spec-kit.json"; rc=0; L --specs "$S" >/dev/null 2>&1 || rc=$?; [ "$rc" != 0 ] || fail "bad unresolved_req accepted"
rm "$S/spec-kit.json"
printf 'An example: `REQ-OLD-01`.\nREQ-OLD-02\nREQ-OLD-02\nREQ-OLD-02\nREQ-OLD-02\nREQ-OLD-02\n' > "$S/system/old.md"
out=$(L --specs "$S") || fail "unresolved REQ changed the exit code"
echo "$out" | grep -q "REQ-OLD-01" && fail "REQ in inline code warned: $out" || true
[ "$(echo "$out" | grep -c 'REQ-OLD-02')" = 1 ] && echo "$out" | grep -q "WARN REQ-OLD-02 is cited but defined in no requirements.md: system/old.md:2, system/old.md:3, system/old.md:4 and 2 more" || fail "unresolved REQ WARN shape: $out"
printf '{"unresolved_req": "off"}\n' > "$S/spec-kit.json"; out=$(L --specs "$S") || fail "unresolved_req off"
echo "$out" | grep -q "REQ-OLD" && fail "unresolved_req off still warns: $out" || true
rm "$S/spec-kit.json" "$S/system/old.md"
[ "$(L --hash-term Big Corp)" = "$(printf %s big-corp | shasum -a 256 | cut -c1-64)" ] || fail "--hash-term ignored a word"
J=$(printf %s 'josé' | shasum -a 256 | cut -c1-64); [ "$(L --hash-term 'José')" = "$J" ] || fail "--hash-term dropped a non-ASCII letter"
printf 'José came. Jos stayed.\n' > "$S/system/notes.md"; printf '{"denylist_sha256": ["%s"]}\n' "$J" > "$S/spec-kit.json"
out=$(L --specs "$S" 2>&1 || true); echo "$out" | grep -q "notes.md:1: denylisted term (token #1)" && ! echo "$out" | grep -q "token #3" || fail "non-ASCII tokenising: $out"
rm "$S/spec-kit.json"; printf 'See D-1.\n' > "$S/system/notes.md"
C="$TMP/t12c/.specs"; mkdir -p "$C/steering"; CD="$C/steering/decisions.md"
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | Shell syntax | `true` |\n' > "$C/steering/spec-rules.md"
printf '| ID | Decision | Why | Where it lands | Supersedes |\n|---|---|---|---|---|\n| D-1 | a | b | words | |\n' > "$CD"
out=$(L --specs "$C") || fail "decisions without Checked by column changed the exit code: $out"
printf '| ID | Decision | Why | Where it lands | Checked by | Supersedes |\n|---|---|---|---|---|---|\n| D-1 | a | b | words | G1 | |\n| D-2 | a | b | words | | |\n| D-3 | a | b | words | Shell syntax | |\n' > "$CD"
out=$(L --specs "$C") || fail "Checked by naming real gates (G1, Shell syntax) or empty failed: $out"
printf '| D-4 | a | b | words | G9 | |\n' >> "$CD"
rc=0; out=$(L --specs "$C") || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "FAIL steering/decisions.md:6: D-4 is checked by G9, which is no row of the Gates table in steering/spec-rules.md" || fail "unknown Checked by gate: rc=$rc $out"
printf '| D-5 | a | b | words | | D-4 |\n' >> "$CD"; out=$(L --specs "$C") || fail "superseded row's Checked by still checked: $out"
X="$TMP/t12x/.specs"; mkdir -p "$X/steering"; : > "$X/steering/project-profile.md"  # #747: lint fails what gates.py refuses
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | either | `a || b` |\n' > "$X/steering/spec-rules.md"
rc=0; out=$(L --specs "$X") || rc=$?
[ "$rc" = 1 ] && echo "$out" | grep -q "FAIL steering/spec-rules.md: gate 'G1 either' needs exactly one" || fail "12x: an unescaped | passed: rc=$rc $out"
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | either | `a \\|\\| b` |\n' > "$X/steering/spec-rules.md"
out=$(L --specs "$X") || fail "12x: an escaped \\| failed: $out"
GT="$TMP/t12g"; mkdir -p "$GT/.specs/steering"; gitq -C "$GT" init
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | makes output | `touch out.log; echo made` |\n' > "$GT/.specs/steering/spec-rules.md"
gitq -C "$GT" add .; gitq -C "$GT" commit -m x
gates() { python3 "$KIT/kit/scripts/gates.py" --specs "$GT/.specs" "$@"; }
for a in --bogus --file=x; do rc=0; out=$(gates "$a" 2>&1) || rc=$?; [ "$rc" = 2 ] && [ ! -e "$GT/out.log" ] || fail "gates.py ran with unknown argument $a: rc=$rc $out"; done
rc=0; out=$(gates --help 2>&1) || rc=$?; [ "$rc" = 0 ] && echo "$out" | grep -q "^Usage:" && [ ! -e "$GT/out.log" ] || fail "gates.py --help: rc=$rc $out"
out=$(gates 2>/dev/null) || fail "gates.py green run"; echo "$out" | grep -Eq "^- commit: [0-9a-f]{7,}\+dirty$" && echo "$out" | grep -qx -- "- tree changed during gates" || fail "commit not read after the gates ran, or untracked gate output not reported: $out"
I="$TMP/t12i"; mkdir -p "$I"; gitq -C "$I" init; "$KIT/install.sh" "$I" >/dev/null
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | where | `pwd -P` |\n' > "$I/.specs/steering/spec-rules.md"
out=$(python3 "$I/.specs/kit/scripts/gates.py" 2>/dev/null) || fail "installed gates.py"; echo "$out" | grep -q "^- G1 where: pass ($(cd "$I" && pwd -P))$" || fail "installed gates.py root: $out"

fi; if sect 13 "in flight: a worktree branch lists its feature, no git shows one line"; then
W="$TMP/t13"; mkdir -p "$W/.specs/features/base"; gitq -C "$W" init
printf '# base\n' > "$W/.specs/features/base/requirements.md"; gitq -C "$W" add .; gitq -C "$W" commit -m base
gitq -C "$W" worktree add -b feat-x "$TMP/t13-wt"; mkdir -p "$TMP/t13-wt/.specs/features/xfeat"
printf '# x\n' > "$TMP/t13-wt/.specs/features/xfeat/requirements.md"; gitq -C "$TMP/t13-wt" add .; gitq -C "$TMP/t13-wt" commit -m x
echo dirty > "$TMP/t13-wt/u.txt"
gitq -C "$W" branch lone
gitq -C "$W" worktree add -b fresh "$TMP/t13-fresh"; echo dirty > "$TMP/t13-fresh/f.txt"
python3 -I "$KIT/kit/scripts/spec_report.py" --specs "$W/.specs" --out "$TMP/t13.html" >/dev/null || fail "13: report"
W_HTML="$TMP/t13.html"; rowsof() { sed 's/<tr>/\n&/g' "$1"; }
grep -q "In flight" "$W_HTML" && grep -q ">feat-x<" "$W_HTML" && grep -q "xfeat" "$W_HTML" && grep -q "t13-wt" "$W_HTML" || fail "13: In flight lacks the worktree branch and feature"
rowsof "$W_HTML" | grep ">feat-x<" | grep -q "<td>1</td>" || fail "13: feat-x row lacks the uncommitted count"
rowsof "$W_HTML" | grep -q ">lone<" && fail "13: merged branch lone listed" || true
rowsof "$W_HTML" | grep ">fresh<" | grep -q "<td>1</td>" || fail "13: fresh worktree on a merged commit missing or uncounted"
rowsof "$W_HTML" | grep -q "/t13</td>" && fail "13: clean main checkout listed" || true
grep -q "no git data" "$W_HTML" && fail "13: git reported missing in a repo" || true
D="$TMP/t13d"; mkdir -p "$D/.specs/features/base"; gitq -C "$D" init; printf '# b\n' > "$D/.specs/features/base/requirements.md"; gitq -C "$D" add .; gitq -C "$D" commit -m base
gitq -C "$D" checkout -b side; echo s > "$D/s"; gitq -C "$D" add .; gitq -C "$D" commit -m s; gitq -C "$D" checkout --detach HEAD~1
gitq -C "$D" worktree add --detach "$TMP/t13d-wt"; echo y > "$TMP/t13d-wt/y"; gitq -C "$TMP/t13d-wt" add .; gitq -C "$TMP/t13d-wt" commit -m y
python3 -I "$KIT/kit/scripts/spec_report.py" --specs "$D/.specs" --out "$TMP/t13d.html" >/dev/null || fail "13: report on a detached HEAD"
grep -Eq "\(HEAD|no branch|detached at" "$TMP/t13d.html" && fail "13: detached HEAD leaked into a row" || true
rowsof "$TMP/t13d.html" | grep -q ">side<" && rowsof "$TMP/t13d.html" | grep "t13d-wt" | grep -q "detached " || fail "13: detached worktree row missing"
S="$TMP/t13s"; mkdir -p "$S/sub/.specs/features/base"; gitq -C "$S" init; printf '# b\n' > "$S/sub/.specs/features/base/requirements.md"; gitq -C "$S" add .; gitq -C "$S" commit -m base
gitq -C "$S" checkout -b feat-s; mkdir "$S/sub/.specs/features/sfeat"; printf '# s\n' > "$S/sub/.specs/features/sfeat/requirements.md"; gitq -C "$S" add .; gitq -C "$S" commit -m s; gitq -C "$S" checkout main
python3 -I "$KIT/kit/scripts/spec_report.py" --specs "$S/sub/.specs" --out "$TMP/t13s.html" >/dev/null || fail "13: report with .specs in a subfolder"
rowsof "$TMP/t13s.html" | grep ">feat-s<" | grep -q "sfeat" || fail "13: feature on a branch not listed when .specs is in a subfolder"
echo dirty > "$W/m.txt"; rm -rf "$TMP/t13-fresh"
python3 -I "$KIT/kit/scripts/spec_report.py" --specs "$W/.specs" --out "$TMP/t13b.html" >/dev/null || fail "13: report after rm -rf worktree"
rowsof "$TMP/t13b.html" | grep -q "/t13</td>" || fail "13: dirty main checkout not listed"
rowsof "$TMP/t13b.html" | grep ">fresh<" | grep -q "</td><td>—</td><td>" || fail "13: worktree with its folder removed lacks the dash in Uncommitted"
E="$TMP/t13e"; mkdir -p "$E/.specs/features/base"; gitq -C "$E" init; printf '# b\n' > "$E/.specs/features/base/requirements.md"; gitq -C "$E" add .; gitq -C "$E" commit -m base
gitq -C "$E" worktree add -b feat-e "$TMP/t13e-wt"; echo e > "$TMP/t13e-wt/e"; gitq -C "$TMP/t13e-wt" add .; gitq -C "$TMP/t13e-wt" commit -m e
echo m > "$E/m"; gitq -C "$E" add .; gitq -C "$E" commit -m main-ahead
python3 -I "$KIT/kit/scripts/spec_report.py" --specs "$TMP/t13e-wt/.specs" --out "$TMP/t13e.html" >/dev/null || fail "13: report from a linked worktree"
rowsof "$TMP/t13e.html" | grep -q ">feat-e<" && ! rowsof "$TMP/t13e.html" | grep -q ">main<" || fail "13: run from a linked worktree without origin compared against the worktree's own HEAD"
N="$TMP/t13-norepo"; mkdir -p "$N"; cp -R "$W/.specs" "$N/.specs"
python3 -I "$KIT/kit/scripts/spec_report.py" --specs "$N/.specs" --out "$N/r.html" >/dev/null || fail "13: report outside a repo"
grep -q "no git data" "$N/r.html" && grep -q "<h2>Features</h2>" "$N/r.html" || fail "13: no 'no git data' line outside a repo"

fi; if sect 13a "autonomy profile: bad Knowledge link fails the lint; Chores run past a Tiers table; placeholder exits 2; absent profile unchanged"; then
A="$TMP/t13a"; mkdir -p "$A"; gitq -C "$A" init; "$KIT/install.sh" "$A" >/dev/null
lint13() { python3 "$A/.specs/kit/scripts/spec_lint.py" --specs "$A/.specs" 2>&1; }
rc0=0; lint13 >/dev/null || rc0=$?; [ "$rc0" = 0 ] || fail "13a: a project without autonomy.md does not lint clean: rc=$rc0"
printf '# Autonomy\n\n## Knowledge\n| Knowledge | Where | Read |\n|---|---|---|\n| Decisions | [adrs](../adr-missing/) | before a design |\n' > "$A/.specs/steering/autonomy.md"
rc=0; out=$(lint13) || rc=$?; [ "$rc" != 0 ] && echo "$out" | grep -q "autonomy.md" || fail "13a: a Knowledge link to a missing ADR folder did not fail the lint (rc=$rc): $out"
printf '# Autonomy\n\n## Tiers\n| Tier | Paths |\n|---|---|\n| routine | docs |\n\n## Chores\n| # | Gate | Command |\n|---|---|---|\n| C1 | ran | `echo chore-ran > chore.out` |\n' > "$A/.specs/steering/autonomy.md"
(cd "$A" && python3 .specs/kit/scripts/gates.py --file .specs/steering/autonomy.md >/dev/null 2>&1) && grep -q chore-ran "$A/chore.out" || fail "13a: gates.py --file did not run the Chores table past a Tiers table"
printf '# Autonomy\n\n## Chores\n| # | Gate | Command |\n|---|---|---|\n| C1 | todo | `<command>` |\n' > "$A/.specs/steering/autonomy.md"
rc=0; (cd "$A" && python3 .specs/kit/scripts/gates.py --file .specs/steering/autonomy.md >/dev/null 2>&1) || rc=$?; [ "$rc" = 2 ] || fail "13a: placeholder chore exits $rc, want 2"

fi; if sect 13f "spec_view: leads, the decisions parser and the lint findings (v230)"; then
python3 "$KIT/tests/spec_view_test.py" || fail "13f: a spec_view case failed (FAIL lines above)"

fi
