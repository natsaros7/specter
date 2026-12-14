# tiers.py guardrails, human none and the fix-round cap
if sect 13c "tiers.py guardrails: undeclared rows turn Human none into spot; declared rows keep it; --check lists rows; bad header exits 2"; then
C="$TMP/t13c"; mkdir -p "$C/docs" "$C/src"; gitq -C "$C" init; "$KIT/install.sh" "$C" >/dev/null
TIERS='| routine | `docs/*` | standard | none |\n| domain | `src/*` | standard | spot |\n| critical | `*/security/*` | deep | required |'
printf '{"merged_ref": "trunk"}' > "$C/.specs/spec-kit.json"; echo a > "$C/docs/d.md"; echo a > "$C/src/s.txt"
cl() { python3 "$C/.specs/kit/scripts/tiers.py" --specs "$C/.specs" "$@" 2>&1; }
# cset <Guardrails section or empty>: commit the profile as the base, then stage a docs change
cset() { printf '# Autonomy\n\n## Tiers\n| Tier | Paths | Reviewer | Human |\n|---|---|---|---|\n%b\n%b' "$TIERS" "$1" > "$C/.specs/steering/autonomy.md"
  gitq -C "$C" add -A; gitq -C "$C" commit -m p; gitq -C "$C" branch -f trunk; echo "$((UQ=UQ+1))" > "$C/docs/d.md"; gitq -C "$C" add -A; }
GH='\n## Guardrails\n| Guardrail | Enforced by | Verified |\n|---|---|---|\n'
cset ''; out=$(cl)
echo "$out" | grep -q "human: spot" && echo "$out" | grep -q "guardrails: no Guardrails section, none → spot" || fail "13c: no Guardrails section did not downgrade none: $out"
echo "$out" | tail -1 | grep -q "^- autonomy: human spot" || fail "13c: autonomy line not last: $out"
cset "${GH}| Protected branch | branch rule main | 2026-01-02 |\n| Untrusted jobs | <platform setting> | 2026-01-02 |\n"; out=$(cl)
echo "$out" | grep -q "human: spot" && echo "$out" | grep -q "guardrails: 1 of 2 undeclared, none → spot" || fail "13c: placeholder row did not downgrade: $out"
cset "${GH}| Protected branch | branch rule main | 2026-01-02 |\n| Untrusted jobs | no such job, checked CI workflows | 2026-01-02 |\n"; out=$(cl)
echo "$out" | grep -q "tier: routine (reviewer: standard, human: spot)" && echo "$out" | grep -q "guardrails: 2 declared$" && ! echo "$out" | grep -q "guardrails: .*none → spot" || fail "13c: declared rows changed the label: $out"
js=$(cl --json); printf '%s' "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["human"]=="spot" and d["guardrails"]=={"rows":2,"undeclared":0,"downgraded":False}, d' || fail "13c: --json declared: $js"
cset "${GH}| Protected branch | branch rule main | 2026-13-45 |\n| Untrusted jobs | no such job, checked CI | 2026-01-02 |\n"; out=$(cl)
echo "$out" | grep -q "guardrails: 1 of 2 undeclared, none → spot" || fail "13c: bad date was not undeclared: $out"
js=$(cl --json); printf '%s' "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["human"]=="spot" and d["tier"]=="routine" and d["guardrails"]=={"rows":2,"undeclared":1,"downgraded":True}, d' || fail "13c: --json downgraded: $js"
cset "${GH}| A | TBD | 2026-01-02 |\n| B | N/A | 2026-01-02 |\n| C | - | 2026-01-02 |\n| D | x | 2099-01-01 |\n| E | none | 2026-01-02 |\n| F | — | 2026-01-02 |\n| G | – | 2026-01-02 |\n| H | ? | 2026-01-02 |\n| I | TBD. | 2026-01-02 |\n| J | Pending | 2026-01-02 |\n| K | na | 2026-01-02 |\n"; out=$(cl --check)
[ "$(echo "$out" | grep -c 'undeclared (no Enforced by)')" = 10 ] && echo "$out" | grep -q "undeclared (Verified is in the future)" || fail "13c: TBD/N/A/-/future date are declared: $out"
cset "${GH}| Protected branch | | 2026-01-02 |\n"; out=$(cl --check)
echo "$out" | grep -q "guardrail .*autonomy.md:[0-9]*: undeclared (no Enforced by)" || fail "13c: --check lacks the undeclared row with file:line: $out"
cset "${GH}| A | x | 2026-01-02 |\n| B | y | soon |\n| C | <z> | 2026-01-02 |\n"; rc=0; out=$(cl --check) || rc=$?
[ "$rc" = 0 ] && echo "$out" | grep -q "autonomy.md:[0-9]*: declared" && echo "$out" | grep -q "undeclared (Verified is not a YYYY-MM-DD date)" && echo "$out" | grep -q "undeclared (placeholder in Enforced by)" || fail "13c: --check rows (exit $rc): $out"
cset "${GH}| A | x | 2026-01-02 |\n"; sed -i.bak 's/^| Guardrail | Enforced by | Verified |/| Guardrail | Enforced | Date |/' "$C/.specs/steering/autonomy.md"; rm -f "$C/.specs/steering/autonomy.md.bak"
rc=0; out=$(cl --check) || rc=$?; [ "$rc" = 2 ] && echo "$out" | grep -q "autonomy.md:[0-9]*: header must be" || fail "13c: bad Guardrails header --check exits $rc: $out"
gitq -C "$C" add -A; gitq -C "$C" commit -m badhead; gitq -C "$C" branch -f trunk; echo q > "$C/docs/d.md"; gitq -C "$C" add -A
rc=0; out=$(cl) || rc=$?; [ "$rc" = 2 ] && echo "$out" | grep -q "header must be" || fail "13c: bad Guardrails header label exits $rc: $out"
cset "${GH}| A | <x> | 2026-01-02 |\n"; echo b > "$C/src/s.txt"; gitq -C "$C" add -A; out=$(cl)
echo "$out" | grep -q "tier: domain (reviewer: standard, human: spot)" && echo "$out" | grep -q "guardrails: 1 of 1 undeclared$" && ! echo "$out" | grep -q "none → spot" || fail "13c: a spot change was touched by the downgrade: $out"
# a fenced or commented example is not a section: a ```markdown block or <!-- --> holding a Guardrails section declares nothing, and a fenced ## Tiers does not join the real table
EXG='## Guardrails\n| Guardrail | Enforced by | Verified |\n|---|---|---|\n| Protected branch | branch rule main | 2026-01-02 |\n'
cset "\n"'```markdown\n'"${EXG}"'```\n'; out=$(cl)
echo "$out" | grep -q "guardrails: no Guardrails section, none → spot" || fail "13c: a fenced Guardrails example counted as a section: $out"
cset "\n<!--\n${EXG}-->\n"; out=$(cl)
echo "$out" | grep -q "guardrails: no Guardrails section, none → spot" || fail "13c: a commented Guardrails example counted as a section: $out"
cset "\n<!--\n${GH}| Protected branch | branch rule main | 2026-01-02 |\n"; out=$(cl)
echo "$out" | grep -q "guardrails: no Guardrails section, none → spot" || fail "13c: an unclosed comment still showed a Guardrails section: $out"
cset "\n"'~~~\n## Tiers\n| Tier | Paths | Reviewer | Human |\n|---|---|---|---|\n| routine | `docs/*` | deep | required |\n~~~\n'"${GH}| Protected branch | branch rule main | 2026-01-02 |\n"; rc=0; out=$(cl) || rc=$?
[ "$rc" = 0 ] && echo "$out" | grep -q "tier: routine (reviewer: standard, human: spot)" && echo "$out" | grep -q "guardrails: 1 declared$" || fail "13c: a fenced Tiers example changed the real table (exit $rc): $out"
# Knowledge keeps reading raw lines: a link inside a comment stays guarded
cset "\n## Knowledge\n"'<!-- [x](../../docs/d.md) -->\n'; out=$(cl)
echo "$out" | grep -q "tier: critical" || fail "13c: a commented Knowledge link left docs/d.md unguarded: $out"
fi; if sect 13c2 "human none by tier: only the lowest row, guardrails declared and evidence eligible keep it; labels_only false; ready.py same family bars it"; then
python3 "$KIT/tests/tiers_attr_test.py" || fail "13c2: tiers.attrs fallback for git without --source (FAIL lines above)"
F="$TMP/t13f"; mkdir -p "$F/docs" "$F/src"; gitq -C "$F" init; "$KIT/install.sh" "$F" >/dev/null
printf '{"merged_ref": "trunk"}' > "$F/.specs/spec-kit.json"; echo a > "$F/src/s.txt"
fl() { python3 "$F/.specs/kit/scripts/tiers.py" --specs "$F/.specs" "$@" 2>&1; }
# fset <tiers> <min merged>: commit a profile with declared guardrails and a routine Evidence row, two routine commits, then stage a docs change
fset() { printf '# Autonomy\n\n## Tiers\n| Tier | Paths | Reviewer | Human |\n|---|---|---|---|\n%b\n\n## Guardrails\n| Guardrail | Enforced by | Verified |\n|---|---|---|\n| Protected branch | branch rule main | 2026-01-02 |\n\n## Evidence\n| Tier | Window (days) | Min merged | Max reverted %% | Max escaped %% | Max human-caught %% |\n|---|---|---|---|---|---|\n| routine | 30 | %s | - | - | - |\n' "$1" "$2" > "$F/.specs/steering/autonomy.md"
  printf '# Rules\n\n| # | Gate | Command |\n|---|---|---|\n| G1 | Lint | `echo a` |\n' > "$F/.specs/steering/spec-rules.md"
  gitq -C "$F" add -A; gitq -C "$F" commit -m "p$2$n"; for i in 1 2; do echo "$((UQ=UQ+1))" > "$F/docs/m$i"; gitq -C "$F" add -A; gitq -C "$F" commit -m "m$i"; done
  gitq -C "$F" branch -f trunk; echo "$((UQ=UQ+1))" > "$F/docs/d.md"; gitq -C "$F" add -A; }
T1='| routine | `docs/*` | standard | none |\n| domain | `src/*` | standard | spot |\n| critical | `*/security/*` | deep | required |'
n=1; fset "$T1" 2; out=$(fl)
echo "$out" | grep -q "tier: routine (reviewer: standard, human: none)" && ! echo "$out" | grep -q "none → spot" && echo "$out" | grep -q "^- autonomy: human none.*auto-merge" || fail "13c2: lowest tier, declared, eligible lost none: $out"
js=$(fl --json); printf '%s' "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["human"]=="none" and d["labels_only"] is False and d["reasons"]==[], d' || fail "13c2: --json eligible: $js"
n=2; fset "$T1" 20; out=$(fl)
echo "$out" | grep -q "human: spot" && echo "$out" | grep -q "none → spot (evidence: hold (merged [0-9]* < min 20))" || fail "13c2: evidence hold did not give spot: $out"
js=$(fl --json); printf '%s' "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["human"]=="spot" and d["reasons"] and d["reasons"][0].startswith("evidence: hold"), d' || fail "13c2: --json hold: $js"
n=3; fset "$T1" 2; sed -i.bak 's/^| Tier | Window (days) | Min merged/| Tier | Window | Min merged/' "$F/.specs/steering/autonomy.md"; rm -f "$F/.specs/steering/autonomy.md.bak"
# the bad header must be in the base's profile (the label reads the base, never the working tree): commit it, move trunk, stage a change
gitq -C "$F" add -A; gitq -C "$F" commit -m badhdr; gitq -C "$F" branch -f trunk; echo "$((UQ=UQ+1))" > "$F/docs/e.md"; gitq -C "$F" add -A
rc=0; out=$(fl) || rc=$?; [ "$rc" = 0 ] && echo "$out" | grep -q "human: spot" && echo "$out" | grep -q "none → spot (evidence: " || fail "13c2: a refusing evidence run did not fail closed to spot (exit $rc): $out"
n=4; fset '| routine | `docs/*` | standard | none |\n| domain | `src/*` | standard | none |\n| critical | `*/security/*` | deep | required |' 2; echo b > "$F/src/s.txt"; gitq -C "$F" add -A; out=$(fl)
echo "$out" | grep -q "tier: domain (reviewer: standard, human: spot)" && echo "$out" | grep -q "none → spot (not the lowest tier)" || fail "13c2: none on a non-lowest row kept none: $out"
# ready.py: a shared family and Human none reports spot, exit unchanged
n=5; fset "$T1" 2; FH=$(git -C "$F" rev-parse --short HEAD)
fr() { m=$1; shift; printf '### Gates\n- G1 Lint: pass (a)\n- commit: %s+dirty\n- verdict: ready (1 passed)\n\n### Review\n- implementer: claude-sonnet-5-5\n- reviewer: %s (deep)\n- rules: %s\n- complexity: trivial\n'"$VT" "$FH" "$m" "$FH" | python3 "$F/.specs/kit/scripts/ready.py" --specs "$F/.specs" "$@" 2>&1; }
rc=0; out=$(fr claude-opus-5-5) || rc=$?; [ "$rc" = 0 ] && echo "$out" | grep -q "human: none → spot (same family)" || fail "13c2: ready.py same family kept none (exit $rc): $out"
rc=0; out=$(fr gpt-5-1) || rc=$?; [ "$rc" = 0 ] && ! echo "$out" | grep -q "same family" && echo "$out" | grep -q "human: none" || fail "13c2: ready.py other family lost none (exit $rc): $out"
js=$(fr claude-opus-5-5 --json); printf '%s' "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["tier"]["human"]=="spot" and d["tier"]["human_why"]=="same family", d' || fail "13c2: ready --json same family: $js"
# ready.py agrees with the label: evidence on hold bars none whatever the reviewer's family
n=6; fset "$T1" 20; FH=$(git -C "$F" rev-parse --short HEAD)
rc=0; out=$(fr gpt-5-1) || rc=$?; [ "$rc" = 0 ] && echo "$out" | grep -q "human: none → spot (evidence: hold (merged [0-9]* < min 20))" || fail "13c2: ready.py kept none on held evidence (exit $rc): $out"
# v061 task 23: Human none only for a small change that adds tests only and that the reviewer calls trivial
E="$TMP/t13e20"; mkdir -p "$E/docs" "$E/tests"; gitq -C "$E" init; "$KIT/install.sh" "$E" >/dev/null; printf '{"merged_ref": "trunk"}' > "$E/.specs/spec-kit.json"
F0=$F; F=$E; n=7; fset '| routine | `docs/*`, `tests/*`, `pkg/*`, `spec/*`, `.specs/features/*` | standard | none |\n| domain | `src/*` | standard | spot |\n| critical | `*/security/*` | deep | required |' 2; F=$F0
printf 'a\nb\n' > "$E/tests/x_test.py"; : > "$E/tests/empty_test.py"; mkdir -p "$E/pkg/tests" "$E/spec"; printf 'assert 1\n' > "$E/pkg/tests/test_a.py"; : > "$E/pkg/__init__.py"; echo a > "$E/spec/a"
mkdir -p "$E/.specs/features/f"; printf -- '- [ ] 1 x\n' > "$E/.specs/features/f/tasks.md"; echo a > "$E/docs/latest.md"
gitq -C "$E" add -A; gitq -C "$E" commit -m t0; gitq -C "$E" branch -f trunk
el() { python3 "$E/.specs/kit/scripts/tiers.py" --specs "$E/.specs" --range trunk...HEAD "$@" 2>&1; }
ec() { gitq -C "$E" reset -q --hard trunk; "$@"; gitq -C "$E" add -A; gitq -C "$E" commit -qm c; }
eq() { ex=$1; shift; printf '### Gates\n- G1 Lint: pass (a)\n- commit: %s\n- verdict: ready (1 passed)\n\n### Review\n- implementer: claude-sonnet-5-5\n- reviewer: gpt-5-1 (deep)\n- rules: %s\n- rounds: 1\n'"$VT"'%s' "$(git -C "$E" rev-parse --short HEAD)" "$(git -C "$E" merge-base trunk HEAD | cut -c1-7)" "$ex" | python3 "$E/.specs/kit/scripts/ready.py" --specs "$E/.specs" --range trunk...HEAD --auto-merge "$@" 2>&1; }
four() { for i in 1 2 3 4; do echo "$i" > "$E/docs/f$i"; done; }
ec four; out=$(el)
echo "$out" | grep -q "human: spot" && echo "$out" | grep -q "none → spot (size 4 files / 4 lines > cap 3/50)" || fail "13c2 t23: 4 files kept none: $out"
js=$(el --json); printf '%s' "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["human"]=="spot" and d["reasons"]==["size 4 files / 4 lines > cap 3/50"], d' || fail "13c2 t23: --json size: $js"
rc=0; out=$(eq '- complexity: trivial
') || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "^auto-merge: no (human spot: size 4 files" || fail "13c2 t23: ready.py kept none on size (exit $rc): $out"
ec sh -c 'echo a > "$0/tests/x_test.py"' "$E"; out=$(el)
echo "$out" | grep -q "none → spot (tests changed, not only added: tests/x_test.py)" || fail "13c2 t23: a deleted test line kept none: $out"
ec sh -c 'printf "a\nb\nc\n" > "$0/tests/x_test.py"; echo n > "$0/tests/y_test.py"' "$E"; out=$(el)
echo "$out" | grep -q "tier: routine (reviewer: standard, human: none)" && ! echo "$out" | grep -q "none → spot" || fail "13c2 t23: tests added within the cap lost none: $out"
rc=0; out=$(eq '- complexity: trivial
') || rc=$?; [ "$rc" = 0 ] && echo "$out" | grep -q "^auto-merge: yes" || fail "13c2 t23: small, tests added, trivial lost auto-merge (exit $rc): $out"
rc=0; out=$(eq '- complexity: non-trivial
') || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "^auto-merge: no (human spot: reviewer: complexity non-trivial)" || fail "13c2 t23: complexity non-trivial kept auto-merge (exit $rc): $out"
rc=0; out=$(eq '') || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "reviewer: complexity missing" || fail "13c2 t23: a missing complexity kept auto-merge (exit $rc): $out"
rc=0; out=$(eq '- complexity: trivial
- complexity: non-trivial
') || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "not ready: .*complexity.*repeated" || fail "13c2 t23: a repeated complexity line was ready (exit $rc): $out"
# a test that was removed, re-moded or kept out of the defaults' layouts, a suite switched on or off by a conftest.py or an __init__.py, a gitlink, a binary file, the `## Tests` section and the staged size check all keep none from a human
t23() { w=$1; shift; ec "$@"; out=$(el); echo "$out" | grep -q "none → spot ($w" || fail "13c2 t23: $w kept none: $out"; }
t23 "tests changed, not only added: tests/empty_test.py" gitq -C "$E" rm tests/empty_test.py
t23 "tests changed, not only added: tests/x_test.py" chmod +x "$E/tests/x_test.py"
t23 "tests changed, not only added: pkg/tests/test_a.py" sh -c 'echo pass > "$0/pkg/tests/test_a.py"' "$E"
t23 "tests changed, not only added: tests/conftest.py" sh -c 'echo a > "$0/tests/conftest.py"' "$E"
t23 "tests changed, not only added: pkg/__init__.py" gitq -C "$E" rm pkg/__init__.py
t23 "size 1 files / 0+ lines" sh -c 'printf "\0\1" > "$0/docs/b.bin"' "$E"
t23 "size 1 files / 1+ lines" sh -c 'mkdir "$0/docs/vendor"; git -C "$0/docs/vendor" -c user.name=t -c user.email=t@t init -q; git -C "$0/docs/vendor" -c user.name=t -c user.email=t@t commit -q --allow-empty -m s' "$E"
rm -rf "$E/docs/vendor"
# v061 task 31: the default globs are test paths, not any path containing "test" or "spec"
ec sh -c 'printf -- "- [x] 1 x\n" > "$0/.specs/features/f/tasks.md"; echo b > "$0/docs/latest.md"' "$E"; out=$(el)
echo "$out" | grep -q "human: none" && ! echo "$out" | grep -q "none → spot" || fail "13c2 t31: a ticked task or an edited docs/latest.md lost none: $out"
ec sh -c 'echo a > "$0/docs/spec_notes.md"' "$E"; out=$(el)
echo "$out" | grep -q "human: none" && ! echo "$out" | grep -q "none → spot" || fail "13c2 t23: an added file named like a test lost none: $out"
gitq -C "$E" reset -q --hard trunk; printf '\n## Tests\n`spec/*`\n' >> "$E/.specs/steering/autonomy.md"; gitq -C "$E" add -A; gitq -C "$E" commit -qm tests; gitq -C "$E" branch -f trunk
t23 "tests changed, not only added: spec/a" sh -c 'echo a2 > "$0/spec/a"' "$E"
ec sh -c 'echo b > "$0/tests/x_test.py"' "$E"; out=$(el)
echo "$out" | grep -q "none → spot" && fail "13c2 t23: a test outside the custom ## Tests globs kept the default: $out"
gitq -C "$E" reset -q --hard trunk; four; gitq -C "$E" add -A
out=$(python3 "$E/.specs/kit/scripts/tiers.py" --specs "$E/.specs" 2>&1); echo "$out" | grep -q "none → spot (size 4 files" || fail "13c2 t23: staged four files kept none: $out"
gitq -C "$E" reset -q --hard trunk
# the caps are the profile's: Max lines 1 turns a 2-line change into spot, a bad cap is exit 2 with file:line in --evidence
sed -i.bak 's/^| Tier | Window (days) | Min merged | Max reverted % | Max escaped % | Max human-caught % |$/& Max files | Max lines |/; s/^|---|---|---|---|---|---|$/&---|---|/; s/^| routine | 30 | 2 | - | - | - |$/& - | 1 |/' "$E/.specs/steering/autonomy.md"; rm -f "$E/.specs/steering/autonomy.md.bak"
gitq -C "$E" add -A; gitq -C "$E" commit -qm caps; gitq -C "$E" branch -f trunk; ec sh -c 'printf "1\n2\n" > "$0/docs/g"' "$E"; out=$(el)
echo "$out" | grep -q "none → spot (size 1 files / 2 lines > cap 3/1)" || fail "13c2 t23: Max lines column was not read: $out"
sed -i.bak 's/ - | 1 |$/ - | many |/' "$E/.specs/steering/autonomy.md"; rm -f "$E/.specs/steering/autonomy.md.bak"; gitq -C "$E" add -A; gitq -C "$E" commit -qm badcap; gitq -C "$E" branch -f trunk
rc=0; out=$(python3 "$E/.specs/kit/scripts/tiers.py" --specs "$E/.specs" --evidence 2>&1) || rc=$?; [ "$rc" = 2 ] && echo "$out" | grep -q "autonomy.md at [0-9a-f]*:[0-9]*: Max lines must be" || fail "13c2 t23: a bad Max lines was not exit 2 with file:line (exit $rc): $out"
# v070 task 13: Human none counts changed bytes and refuses Git LFS pointers (fixture t70b)
B="$TMP/t70b"; mkdir -p "$B/docs"; gitq -C "$B" init; "$KIT/install.sh" "$B" >/dev/null; printf '{"merged_ref": "trunk"}' > "$B/.specs/spec-kit.json"
OID=$(printf '%064d' 7); OID2=$(printf '%064d' 8)
bset() { printf '# Autonomy\n\n## Tiers\n| Tier | Paths | Reviewer | Human |\n|---|---|---|---|\n| routine | `docs/*` | standard | none |\n| domain | `src/*` | standard | spot |\n| critical | `*/security/*` | deep | required |\n\n## Guardrails\n| Guardrail | Enforced by | Verified |\n|---|---|---|\n| Protected branch | branch rule main | 2026-01-02 |\n\n## Evidence\n| Tier | Window (days) | Min merged | Max reverted %% | Max escaped %% | Max human-caught %% |%s\n|---|---|---|---|---|---|%s\n| routine | 30 | 2 | - | - | - |%s\n' "$1" "$2" "$3" > "$B/.specs/steering/autonomy.md"
  printf '# Rules\n\n| # | Gate | Command |\n|---|---|---|\n| G1 | Lint | `echo a` |\n' > "$B/.specs/steering/spec-rules.md"; printf 'version https://git-lfs.github.com/spec/v1\noid sha256:%s\nsize 5\n' "$OID" > "$B/docs/old.bin"; printf 'a\nb\nc\n' > "$B/docs/three.md"
  gitq -C "$B" add -A; gitq -C "$B" commit -qm p; for i in 1 2; do echo "$i$3" > "$B/docs/m$i"; gitq -C "$B" add -A; gitq -C "$B" commit -qm m$i; done; gitq -C "$B" branch -f trunk; }
bl() { python3 "$B/.specs/kit/scripts/tiers.py" --specs "$B/.specs" --range trunk...HEAD "$@" 2>&1; }
bc() { gitq -C "$B" reset -q --hard trunk; "$@"; gitq -C "$B" add -A; gitq -C "$B" commit -qm c; }
bset "" "" ""
bc sh -c 'head -c 200000 /dev/zero | tr "\0" a > "$0/docs/big.md"; echo >> "$0/docs/big.md"' "$B"; out=$(bl)
echo "$out" | grep -q "none → spot (bytes " || fail "13c2 t70b: a one-line 200 KB file kept none: $out"
bc sh -c 'printf "version https://git-lfs.github.com/spec/v1\noid sha256:%s\nsize 5\n" "$1" > "$0/docs/x.bin"' "$B" "$OID"; out=$(bl)
echo "$out" | grep -q "none → spot (LFS pointer: docs/x.bin)" || fail "13c2 t70b: an added LFS pointer kept none: $out"
bc sh -c 'printf "version https://git-lfs.github.com/spec/v1\noid sha256:%s\nsize 5\n" "$1" > "$0/docs/old.bin"' "$B" "$OID2"; out=$(bl)
echo "$out" | grep -q "none → spot (LFS pointer: docs/old.bin)" || fail "13c2 t70b: an oid swap in a pointer kept none: $out"
bc sh -c 'printf "++ %04500d\n" 1 > "$0/docs/h.md"' "$B"; out=$(bl)
echo "$out" | grep -q "none → spot (bytes " || fail "13c2 t70b: an added '++ x' line was read as a header: $out"
bc sh -c 'printf "a1\nb2\nc3\n" > "$0/docs/three.md"' "$B"; out=$(bl)
echo "$out" | grep -q "human: none" && ! echo "$out" | grep -q "none → spot" || fail "13c2 t70b: a three-line docs edit lost none: $out"
bset " Max files | Max lines | Max bytes |" "---|---|---|" " - | - | 10 |"; bc sh -c 'printf "a1\nb2\nc3\n" > "$0/docs/three.md"' "$B"; out=$(bl)
echo "$out" | grep -q "none → spot (bytes [0-9]* > cap 10)" || fail "13c2 t70b: Max bytes 10 was not read: $out"
bset " Max files | Max lines | Max bytes |" "---|---|---|" " - | - | x |"
rc=0; out=$(python3 "$B/.specs/kit/scripts/tiers.py" --specs "$B/.specs" --evidence 2>&1) || rc=$?; [ "$rc" = 2 ] && echo "$out" | grep -q "autonomy.md at [0-9a-f]*:[0-9]*: Max bytes must be" || fail "13c2 t70b: a bad Max bytes was not exit 2 with file:line (exit $rc): $out"
bc sh -c 'echo z > "$0/docs/z.md"' "$B"; out=$(bl); echo "$out" | grep -q "none → spot (.*Max bytes must be" || fail "13c2 t70b: a bad Max bytes did not label spot: $out"
# v070 task 23b: CRLF and alias LFS pointers, a symlink, an attribute file and an inherited GIT_CONFIG_PARAMETERS (fixture t70b)
bset "" "" ""
bc sh -c 'printf "version https://hawser.github.com/spec/v1\r\noid sha256:%s\r\nsize 5\r\n" "$1" > "$0/docs/x.bin"' "$B" "$OID"; out=$(bl)
echo "$out" | grep -q "none → spot (LFS pointer: docs/x.bin)" || fail "13c2 t70c: an added CRLF pointer kept none: $out"
bc sh -c 'printf "version https://git-lfs.github.com/spec/v1\r\noid sha256:%s\r\nsize 5\r\n" "$1" > "$0/docs/old.bin"' "$B" "$OID"; gitq -C "$B" branch -f trunk
bc sh -c 'printf "version https://git-lfs.github.com/spec/v1\r\noid sha256:%s\r\nsize 5\r\n" "$1" > "$0/docs/old.bin"' "$B" "$OID2"; out=$(bl)
echo "$out" | grep -q "none → spot (LFS pointer: docs/old.bin)" || fail "13c2 t70c: an oid swap in a CRLF pointer kept none: $out"
bc ln -s three.md "$B/docs/l"; out=$(bl)
echo "$out" | grep -q "none → spot (size 1 files / 1+ lines" || fail "13c2 t70c: a symlink kept none: $out"
bc sh -c 'echo "*.psd filter=lfs diff=lfs merge=lfs -text" > "$0/docs/.gitattributes"' "$B"; out=$(bl)
echo "$out" | grep -q "tier: critical (reviewer: deep, human: required)" || fail "13c2 t70c: docs/.gitattributes did not take the last tier: $out"
for m in spec_lint tiers; do
  out=$(cd "$B" && GIT_CONFIG_PARAMETERS="'core.commitgraph'='true'" python3 -c 'import sys, os, subprocess; sys.path.insert(0, ".specs/kit/scripts"); __import__(sys.argv[1]); print(subprocess.check_output(["git", "config", "core.commitGraph"], text=True).strip(), os.environ["GIT_CONFIG_PARAMETERS"].count("false"))' "$m")
  [ "$out" = "false 1" ] || fail "13c2 t70c: an inherited GIT_CONFIG_PARAMETERS turned the commit-graph on in $m (want 'false 1'): $out"
done
# v070 task 24a: the base's submodule ignore settings hide no gitlink; a filtered path is over the cap (fixture t70b)
S1=$(printf '%040d' 1); S2=$(printf '%040d' 2); gitq -C "$B" reset -q --hard trunk; gitq -C "$B" config diff.ignoreSubmodules all
printf '[submodule "a"]\n\tpath = src/security/mod\n\turl = ./a\n\tignore = all\n[submodule "b"]\n\tpath = docs/mod\n\turl = ./b\n\tignore = all\n' > "$B/.gitmodules"
echo "docs/an.md filter=annex" > "$B/.gitattributes"; echo a > "$B/docs/an.md"; gitq -C "$B" add -A
for p in src/security/mod docs/mod; do gitq -C "$B" update-index --add --cacheinfo "160000,$S1,$p"; done
gitq -C "$B" -c core.autocrlf=false commit -qm sub; gitq -C "$B" branch -f trunk
# bg <gitlink path or -> <docs/ file to edit or ->: one commit on trunk; the bump goes through the index, a work tree has no submodule
bg() { gitq -C "$B" reset -q --hard trunk; [ "$1" = - ] || gitq -C "$B" update-index --cacheinfo "160000,$S2,$1"
  [ "$2" = - ] || { echo b >> "$B/$2"; gitq -C "$B" add -- "$2"; }; gitq -C "$B" -c core.autocrlf=false commit -q --allow-empty -m g; }
bq() { printf '### Gates\n- G1 Lint: pass (a)\n- commit: %s\n- verdict: ready (1 passed)\n\n### Review\n- implementer: claude-sonnet-5-5\n- reviewer: gpt-5-1 (deep)\n- rules: %s\n- rounds: 1\n- complexity: trivial\n'"$VT" "$(git -C "$B" rev-parse --short HEAD)" "$(git -C "$B" merge-base trunk HEAD | cut -c1-7)" | python3 "$B/.specs/kit/scripts/ready.py" --specs "$B/.specs" --range trunk...HEAD --auto-merge 2>&1; }
bg - docs/three.md; out=$(bl)
echo "$out" | grep -q "human: none" && ! echo "$out" | grep -q "none → spot" || fail "13c2 t70d: a docs edit next to the ignored gitlinks lost none: $out"
bg src/security/mod docs/three.md; out=$(bl)
echo "$out" | grep -q "tier: critical (reviewer: deep, human: required)" || fail "13c2 t70d: a gitlink bump under ignore = all in a critical path was not critical: $out"
rc=0; out=$(bq) || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "^auto-merge: no (human required" || fail "13c2 t70d: ready.py auto-merged a hidden gitlink bump (exit $rc): $out"
bg docs/mod -; out=$(bl)
echo "$out" | grep -q "none → spot (size 1 files / 2+ lines" || fail "13c2 t70d: a gitlink bump under ignore = all in a none path kept none: $out"
bg - docs/an.md; out=$(bl)
echo "$out" | grep -q "none → spot (filter annex on docs/an.md)" || fail "13c2 t70d: a one-line change to a filter=annex path kept none: $out"
fi; if sect 13d "fix-round cap: rounds <= 2 ready, > 2, malformed or repeated not ready, missing a warning (the demote line is in 13c, on its evidence fixture)"; then
fk() { printf '### Gates\n- G1 Lint: pass (a)\n- commit: %s+dirty\n- verdict: ready (1 passed)\n\n### Review\n- implementer: claude-sonnet-5-5\n- reviewer: gpt-5-1 (deep)\n- rules: %s\n'"$VT"'%s' "$FH" "$FH" "$1" | python3 "$F/.specs/kit/scripts/ready.py" --specs "$F/.specs" ${2:+"$2"} 2>&1; }
rc=0; out=$(fk '- rounds: 3
') || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "^- verdict: not ready" && echo "$out" | grep -q "not ready: fix-round cap" || fail "13c2: rounds 3 was not capped (exit $rc): $out"
rc=0; out=$(fk '- rounds: 2
') || rc=$?; [ "$rc" = 0 ] && echo "$out" | grep -q "^- verdict: ready" && ! echo "$out" | grep -q "rounds" || fail "13c2: rounds 2 not ready or warned (exit $rc): $out"
rc=0; out=$(fk '') || rc=$?; [ "$rc" = 0 ] && echo "$out" | grep -q "warning: .*rounds" || fail "13c2: missing rounds gave no warning (exit $rc): $out"
rc=0; out=$(fk '- rounds: two
') || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "not ready: .*rounds" || fail "13c2: malformed rounds did not fail closed (exit $rc): $out"
rc=0; out=$(fk '- rounds: 3
- rounds: 1
') || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "not ready: .*rounds.*repeated" || fail "13c2: a repeated rounds line overrode the cap (exit $rc): $out"
js=$(fk '- rounds: 1
' --json); printf '%s' "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["review"]["rounds"]==1, d' || fail "13c2: --json review.rounds: $js"
fi
