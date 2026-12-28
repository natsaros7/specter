# the platform layer: members, registry, cross-repo REQ ids and tasks
if sect 27 "platform layer: layer and members_root keys, the repo registry, member lookup"; then
LINT="$KIT/kit/scripts/spec_lint.py"
p27() { # dir: platform + orders + billing, no git; the platform lists both members
  mkdir -p "$1/platform/.specs/steering" "$1/platform/.specs/system"
  printf '{"layer": "platform"}' > "$1/platform/.specs/spec-kit.json"
  printf '# Repos\n\n| Repo | Spec path | Owns |\n|---|---|---|\n| orders | .specs | orders |\n| billing | .specs | billing |\n' > "$1/platform/.specs/system/repos.md"
  printf 'status: active\n' > "$1/platform/.specs/steering/project-profile.md"
  for m in orders billing; do
    mkdir -p "$1/$m/.specs/steering" "$1/$m/.specs/domains/d"
    printf '{"layer": "member"}' > "$1/$m/.specs/spec-kit.json"
    printf 'status: active\n' > "$1/$m/.specs/steering/project-profile.md"
  done
  printf '## Cap\n[REQ-ORD-1] orders cap\n' > "$1/orders/.specs/domains/d/requirements.md"
  printf '## Cap\n[REQ-BIL-1] billing cap\n' > "$1/billing/.specs/domains/d/requirements.md"
}
lintp() { python3 "$LINT" --specs "$1/.specs" 2>&1; }
P="$TMP/p27"; p27 "$P"
out=$(lintp "$P/platform") || fail "27: clean platform: $out"
printf '{"layer": "plat"}' > "$P/platform/.specs/spec-kit.json"
rc=0; out=$(lintp "$P/platform") || rc=$?; [ "$rc" != 0 ] && echo "$out" | grep -qF 'layer must be "platform", "member" or null' || fail "27a: bad layer rc=$rc: $out"
printf '{"layer": "platform", "members_root": 3}' > "$P/platform/.specs/spec-kit.json"
rc=0; out=$(lintp "$P/platform") || rc=$?; [ "$rc" != 0 ] && echo "$out" | grep -qF 'members_root must be a path string' || fail "27b: bad members_root rc=$rc: $out"
printf '{"layer": "platform"}' > "$P/platform/.specs/spec-kit.json"
mv "$P/platform/.specs/system/repos.md" "$TMP/repos.md.keep"
rc=0; out=$(lintp "$P/platform") || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -qF 'FAIL system/repos.md: no registry table (Repo, Spec path)' || fail "27c: no registry rc=$rc: $out"
printf '# Repos\n\n| Repo | Spec path |\n|---|---|\n| ../evil | .specs |\n| pay | /abs |\n| ship | ../x |\n| billing | .specs |\n| billing | .specs |\n' > "$P/platform/.specs/system/repos.md"
rc=0; out=$(lintp "$P/platform") || rc=$?
[ "$rc" = 1 ] && [ "$(echo "$out" | grep -c '^FAIL system/repos.md:[0-9]*: ')" = 4 ] || fail "27d: want 4 registry FAILs, rc=$rc: $out"
echo "$out" | grep -qF "system/repos.md:5: repo '../evil'" && echo "$out" | grep -qF "system/repos.md:6: spec path '/abs'" && echo "$out" | grep -qF "system/repos.md:7: spec path '../x'" && echo "$out" | grep -qF "system/repos.md:9: repo 'billing' is listed twice (first on line 8)" || fail "27d: messages: $out"
cp "$KIT/kit/templates/system/repos.md" "$P/platform/.specs/system/repos.md"
rc=0; out=$(lintp "$P/platform") || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -qF "system/repos.md:9: repo '<repo>' is not a folder name" || fail "27e: repos.md template rc=$rc: $out"
cp "$KIT/kit/templates/system/contracts.md" "$P/platform/.specs/system/contracts.md"; cp "$TMP/repos.md.keep" "$P/platform/.specs/system/repos.md"
out=$(lintp "$P/platform") || fail "27e: contracts.md template: $out"
a=$(lintp "$P/orders") || fail "27f: orders: $a"; rm -rf "$P/platform"
[ "$a" = "$(lintp "$P/orders")" ] || fail "27f: orders changed without the platform"
mkdir -p "$TMP/p27n/.specs/system"; printf '| Repo | Spec path |\n|---|---|\n| ../x | /y |\n' > "$TMP/p27n/.specs/system/repos.md"
out=$(lintp "$TMP/p27n") || fail "27f: no layer, broken repos.md must lint as today: $out"
P="$TMP/p27x"; p27 "$P"; mkdir -p "$TMP/elsewhere"; mv "$P/orders" "$TMP/elsewhere/"
out=$(python3 - "$LINT" "$P/platform/.specs" "$TMP/elsewhere" <<'PY'
import sys, importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location("spec_lint", sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
specs = Path(sys.argv[2]).resolve(); cfg = m.load_config(specs)
name = lambda got: [(r, d is not None) for r, d in got]
print(name(m.members(specs, cfg)), name(m.members(specs, cfg, sys.argv[3])))
PY
)
[ "$out" = "[('orders', False), ('billing', True)] [('orders', True), ('billing', False)]" ] || fail "27g: member lookup: $out"

P="$TMP/p27h"; p27 "$P"
printf '# Repos\n\n| Repo | Spec path | Owns |\n|---|---|---|\n| orders |\n| billing | | b |\n' > "$P/platform/.specs/system/repos.md"
rc=0; out=$(lintp "$P/platform") || rc=$?
[ "$rc" = 1 ] && echo "$out" | grep -qF 'system/repos.md:5: row has 1 cells, no Spec path' && [ "$(echo "$out" | grep -c '^FAIL system/repos.md')" = 1 ] || fail "27h: short row, blank Spec path means .specs, rc=$rc: $out"
printf '# Repos\n\n| Repo | Spec path | Owns |\n|---|---|---|\n| orders | .specs | o |\n| billing | nope/x | b |\n' > "$P/platform/.specs/system/repos.md"
rc=0; out=$(lintp "$P/platform") || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -qF 'system/repos.md:6: billing is checked out but nope/x is not a folder' || fail "27h: checkout without spec dir rc=$rc: $out"
fi; if sect 27b "platform layer: --members lints the platform and every member"; then
LINT="$KIT/kit/scripts/spec_lint.py"
lintm() { p=$1; shift; python3 "$LINT" --specs "$p/platform/.specs" --members "$@" 2>&1; }
P="$TMP/p27m"; p27 "$P"
rc=0; out=$(lintm "$P") || rc=$?; heads=$(echo "$out" | grep '^== ' | tr '\n' ' ')
[ "$rc" = 0 ] && [ "$heads" = "== platform == orders == billing " ] && [ "$(echo "$out" | tail -n 1)" = "spec-lint --members: 0 FAIL across 3 repo(s)" ] || fail "27b(a): clean rc=$rc: $out"
mkdir -p "$P/orders/.specs/features/nodesign"; printf '# F\n' > "$P/orders/.specs/features/nodesign/requirements.md"
rc=0; out=$(lintm "$P") || rc=$?
[ "$rc" = 1 ] && echo "$out" | sed -n '/^== orders/,/^== billing/p' | grep -q 'FAIL nodesign' && echo "$out" | tail -n 1 | grep -q 'spec-lint --members: [1-9][0-9]* FAIL across 3 repo(s)' || fail "27b(b): member FAIL rc=$rc: $out"
jout=$(python3 "$LINT" --specs "$P/platform/.specs" --members --json) && fail "27b(g): json on (b) exited 0"
echo "$jout" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert set(d)=={"platform","members","unchecked"} and d["unchecked"]==[] and d["members"]["orders"]["fails"]>0 and "features" in d["platform"]' || fail "27b(g): json shape: $jout"
rm -rf "$P/orders/.specs/features"
mv "$P/billing" "$TMP/billing.gone"
rc=0; out=$(lintm "$P") || rc=$?
[ "$rc" = 0 ] && echo "$out" | grep -q '^WARN member billing: no checkout at ' && echo "$out" | tail -n 1 | grep -qF '; 1 not checked: billing' || fail "27b(c): missing member rc=$rc: $out"
jout=$(python3 "$LINT" --specs "$P/platform/.specs" --members --json) || fail "27b(g): json on (c) must exit 0"
echo "$jout" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["unchecked"]==["billing"] and d["members"]["billing"] is None and d["members"]["orders"] is not None' || fail "27b(g): json unchecked: $jout"
mv "$TMP/billing.gone" "$P/billing"
printf '{"layer": "member", "required_sections": {"requirements": ["## Nope"]}}' > "$P/orders/.specs/spec-kit.json"
mkdir -p "$P/orders/.specs/features/f" "$P/billing/.specs/features/f"
for m in orders billing; do printf '# F\n\n## Why\nx\n' > "$P/$m/.specs/features/f/requirements.md"; done
out=$(lintm "$P") || :; [ "$(echo "$out" | sed -n '/^== orders/,/^== billing/p' | grep -c 'Nope')" -ge 1 ] && [ "$(echo "$out" | sed -n '/^== billing/,$p' | grep -c 'Nope')" = 0 ] && [ "$(echo "$out" | sed -n '/^== platform/,/^== orders/p' | grep -c 'Nope')" = 0 ] || fail "27b(d): own config: $out"
P="$TMP/p27e"; p27 "$P"; mkdir -p "$TMP/elsewhere2"; mv "$P/orders" "$P/billing" "$TMP/elsewhere2/"
out=$(lintm "$P" --members-root "$TMP/elsewhere2"); echo "$out" | tail -n 1 | grep -qF 'across 3 repo(s)' && ! echo "$out" | grep -q 'not checked' || fail "27b(e): --members-root: $out"
printf '{"layer": "platform", "members_root": "../../elsewhere2"}' > "$P/platform/.specs/spec-kit.json"
out=$(lintm "$P"); ! echo "$out" | grep -q 'not checked' || fail "27b(e): members_root key: $out"
printf '{"layer": "platform"}' > "$P/platform/.specs/spec-kit.json"
out=$(lintm "$P"); echo "$out" | tail -n 1 | grep -qF '; 2 not checked: orders, billing' || fail "27b(e): neither: $out"
mkdir -p "$P/platform/.specs/features/x"
for a in "--cites" "x"; do rc=0; out=$(lintm "$P" $a) || rc=$?; [ "$rc" = 2 ] && echo "$out" | grep -qF -- '--members' || fail "27b(f): $a rc=$rc: $out"; done
rc=0; out=$(python3 "$LINT" --specs "$TMP/elsewhere2/orders/.specs" --members 2>&1) || rc=$?; [ "$rc" = 2 ] && echo "$out" | grep -qF -- '--members' || fail "27b(f): no layer rc=$rc: $out"
fi; if sect 27c "platform layer: platform features resolve member REQ ids"; then
LINT="$KIT/kit/scripts/spec_lint.py"
P="$TMP/p27c"; p27 "$P"; S="$P/platform/.specs"; mkdir -p "$S/features/cross-a" "$P/billing/.specs/features/b"
printf '# B\n\n[REQ-BIL-2] billing feature cap\n' > "$P/billing/.specs/features/b/requirements.md"
printf '# Cross\n\nStatus: Proposed\n\n[REQ-PLT-1] cross cap, builds on REQ-ORD-1\n' > "$S/features/cross-a/requirements.md"
printf '# D\n\nREQ-PLT-1 uses [REQ-ORD-1] and [REQ-BIL-2]\n' > "$S/features/cross-a/design.md"
printf -- '- [ ] 1 platform: x [REQ-PLT-1] [REQ-ORD-1] [REQ-BIL-2]\n' > "$S/features/cross-a/tasks.md"
out=$(lintp "$P/platform") || fail "27c(a): member ids must resolve: $out"
printf -- '- [ ] 1 platform: x [REQ-PLT-1] [REQ-ORD-1] [REQ-BIL-2] [REQ-NOPE-9]\n' > "$S/features/cross-a/tasks.md"
rc=0; out=$(lintp "$P/platform") || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -qF 'referenced but never defined: REQ-NOPE-9' || fail "27c(b): undefined id rc=$rc: $out"
printf -- '- [ ] 1 platform: x [REQ-PLT-1] [REQ-ORD-1] [REQ-BIL-2]\n' > "$S/features/cross-a/tasks.md"
mv "$P/billing" "$TMP/billing.gone27c"
rc=0; out=$(lintp "$P/platform") || rc=$?; [ "$rc" = 0 ] && echo "$out" | grep -q 'WARN.*REQ-BIL-2.*not checked: billing$' && ! echo "$out" | grep -q 'WARN.*REQ-ORD-1' || fail "27c(c): unchecked member rc=$rc: $out"
mv "$TMP/billing.gone27c" "$P/billing"
printf '## Cap\n[REQ-ORD-1] dup\n' > "$P/billing/.specs/domains/d/requirements.md"
rc=0; out=$(lintp "$P/platform") || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -qF 'REQ-ORD-1 is ambiguous: defined in billing, orders' || fail "27c(d): ambiguous rc=$rc: $out"
printf '## Cap\n[REQ-BIL-1] billing cap\n' > "$P/billing/.specs/domains/d/requirements.md"
printf 'Uses REQ-ORD-1 and REQ-BIL-2.\n' > "$S/system/architecture.md"
out=$(lintp "$P/platform") || fail "27c(e): arch cite: $out"; ! echo "$out" | grep -q 'cited but defined in no' || fail "27c(e): arch WARN: $out"
printf '# D\n\nREQ-PLT-1 uses [REQ-BIL-2]\n' > "$S/features/cross-a/design.md"
printf '# Cross\n\nStatus: Proposed\n\n[REQ-PLT-1] cross cap, builds on [REQ-ORD-1]\n' > "$S/features/cross-a/requirements.md"
rc=0; out=$(lintp "$P/platform") || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -qF 'design.md does not trace REQ-ORD-1' || fail "27c(f): bracket defines rc=$rc: $out"
printf '# C\n\nStatus: Proposed\n\n[REQ-PLT-1] x\n[REQ-ORD-1] clash\n' > "$S/features/cross-a/requirements.md"
printf 'REQ-PLT-1 REQ-ORD-1\n' > "$S/features/cross-a/design.md"; printf -- '- [ ] 1 platform: x [REQ-PLT-1] [REQ-ORD-1]\n' > "$S/features/cross-a/tasks.md"
rc=0; out=$(lintp "$P/platform") || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -qF 'REQ-ORD-1 is ambiguous: defined in orders, platform' || fail "27c(g): bracketed member id rc=$rc: $out"
fi; if sect 27d "platform layer: cross-repo task lines"; then
LINT="$KIT/kit/scripts/spec_lint.py"
P="$TMP/p27t"; p27 "$P"; S="$P/platform/.specs"; F="$S/features/cross-b"; T="$F/tasks.md"
mkdir -p "$F" "$P/orders/.specs/features/f"
printf '# B\nStatus: Proposed\n[REQ-PLT-1] x\n' > "$F/requirements.md"; printf '# D\nREQ-PLT-1\n' > "$F/design.md"
good() { printf '%s\n' '- [ ] 1 platform: decision — [REQ-PLT-1]' \
  '- [ ] 2 orders: a → orders/.specs/features/f/ · after: 1 — [REQ-PLT-1]' \
  '- [ ] 3 billing: b → https://example.invalid/pull/12 · after: 2 — [REQ-PLT-1]' \
  '- [ ] 4 billing: c → billing#13 · after: 1, 3 — [REQ-PLT-1]' \
  '- [ ] 5 orders: wrapped' '  -> orders#7 · after: 4 — [REQ-PLT-1]' > "$T"; }
tl() { # sed expr, appended line: rewrite the good file, then lint it
  good; [ -z "$1" ] || { sed "$1" "$T" > "$TMP/t27d" && cat "$TMP/t27d" > "$T"; }; [ -z "$2" ] || printf '%s\n' "$2" >> "$T"
  python3 "$LINT" --specs "$S" cross-b 2>&1
}
t27() { rc=0; out=$(tl "$2" "$3") || rc=$?; [ "$rc" = "$1" ] && echo "$out" | grep -qF -- "$4" || fail "27d($5): rc=$rc want $1 and '$4': $out"; }
t27 0 '' '' 'OK   cross-b' clean
t27 1 '' '- [ ] 6 shipping: x → shipping#1 — [REQ-PLT-1]' "task 6: unknown repo 'shipping' (not in system/repos.md)" a
t27 1 '2s/ → orders[^ ]*//' '' "task 2: no child (→ orders/.specs/features/<f>/ or a PR)" b
t27 1 '2s#orders/.specs#billing/.specs#' '' "task 2: child is not an orders feature or PR" c1
t27 1 '2s#→ [^ ]*#→ billing\#2#' '' "task 2: child is not an orders feature or PR" c2
t27 1 '2s#features/f#features/nope#' '' "task 2: child orders/.specs/features/nope/ not found" d1
mv "$P/orders" "$P/orders.off"; t27 0 '2s#features/f#features/nope#' '' 'OK   cross-b' d2; mv "$P/orders.off" "$P/orders"
t27 1 's/after: 4/after: 9/' '' "task 5: after 9: no such task" e
t27 0 '2s/after: 1/after: none/' '' 'OK   cross-b' n  # v490: after: none names no task
t27 1 '2s/after: 1/after: 3/;3s/after: 2/after: 2/' '' "after: cycle 2 → 3 → 2" f1
[ "$(echo "$out" | grep -c 'cycle')" = 1 ] || fail "27d(f): cycle reported once: $out"
t27 1 '4s/after: 1, 3/after: 4/' '' "after: cycle 4 → 4" f2
t27 1 '' '- [ ] foo: no number' "task line without a number: '- [ ] foo: no number'" g1
t27 1 '4s/- \[ \] 4/- [ ] 3/' '' "task 3: number used twice" g2
sed 's/^Status: Proposed/Status: Done 2026-11-25 (#1)/' "$F/requirements.md" > "$TMP/t27d" && cat "$TMP/t27d" > "$F/requirements.md"
t27 0 's/\[ \]/[x]/' '- [x] 6 shipping: x → shipping#1 — [REQ-PLT-1]' "history: task 6: unknown repo" h
printf '{}' > "$S/spec-kit.json"; out=$(tl '' '- [ ] foo: no number') || fail "27d(i): no layer lints as today: $out"
mkdir -p "$TMP/t27j/.specs/features/f"; printf '{}' > "$TMP/t27j/.specs/spec-kit.json"
sed 's/<FEAT>/F/g' "$KIT/kit/templates/feature/tasks.md" > "$TMP/t27j/.specs/features/f/tasks.md"
[ "$(grep -c '^ *- \[ \]' "$TMP/t27j/.specs/features/f/tasks.md")" = 6 ] || fail "27d(j): the template comment adds tasks"
fi
