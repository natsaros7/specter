# tiers.py --check, label and guards
if sect 13b "tiers.py --check: valid table passes; bad rows exit 2 with file:line; a guarded path in a lower row exits 1; profile read at the base"; then
B="$TMP/t13b"; mkdir -p "$B"; gitq -C "$B" init; "$KIT/install.sh" "$B" >/dev/null
tprof() { printf '# Autonomy\n\n## Knowledge\n| Knowledge | Where | Read |\n|---|---|---|\n| Decisions | [adrs](../../docs/adr/) | start |\n\n## Tiers\n| Tier | Paths | Reviewer | Human |\n|---|---|---|---|\n%b\n\n## Guardrails\n| Guardrail | Enforced by | Verified |\n|---|---|---|\n| Protected branch | branch rule on main | 2026-01-02 |\n' "$1" > "$B/.specs/steering/autonomy.md"; }
tchk() { python3 "$B/.specs/kit/scripts/tiers.py" --specs "$B/.specs" --check 2>&1; }
GOOD='| routine | `tests/*` `docs/*` | standard | none |\n| domain | `src/*` | standard | spot |\n| critical | `*/security/*` `CODEOWNERS` | deep | required |'
rc=0; out=$(tchk) || rc=$?; [ "$rc" = 0 ] || fail "13b: --check without a profile exits $rc, want 0: $out"
tprof "$GOOD"; rc=0; out=$(tchk) || rc=$?; [ "$rc" = 0 ] || fail "13b: valid table exits $rc: $out"
bad() { tprof "$2"; rc=0; out=$(tchk) || rc=$?; [ "$rc" = "$3" ] || fail "13b: $1 exits $rc, want $3: $out"; case "$out" in *autonomy.md:*) ;; *) fail "13b: $1 lacks file:line: $out";; esac; }
bad "unknown reviewer" '| routine | `tests/*` | medium | none |\n| critical | `*` | deep | required |' 2
bad "unknown human" '| routine | `tests/*` | standard | maybe |\n| critical | `*` | deep | required |' 2
bad "decreasing human" '| domain | `src/*` | standard | spot |\n| routine | `tests/*` | standard | none |\n| critical | `*` | deep | required |' 2
bad "last row not required" '| routine | `tests/*` | standard | none |\n| domain | `src/*` | standard | spot |' 2
bad "duplicate tier" '| routine | `tests/*` | standard | none |\n| routine | `src/*` | deep | required |' 2
bad "no code span in Paths" '| routine | tests | standard | none |\n| critical | `*` | deep | required |' 2
bad "placeholder left in" '| routine | `<tests glob>` | standard | none |\n| critical | `*` | deep | required |' 2
bad "short row" '| routine | `tests/*` |\n| critical | `*` | deep | required |' 2
bad "guarded path in a lower row" '| routine | `docs/adr/*` | standard | none |\n| critical | `*` | deep | required |' 1
bad "agent file in a lower row" '| routine | `CLAUDE.md` | standard | none |\n| critical | `*` | deep | required |' 1
bad "folded agent file in a lower row" '| routine | `AGENTſ.md` | standard | none |\n| critical | `*` | deep | required |' 1
bad "override agent file in a lower row" '| routine | `AGENTS.override.md` | standard | none |\n| critical | `*` | deep | required |' 1
python3 "$B/.specs/kit/scripts/tiers.py" --bogus >/dev/null 2>&1 && fail "13b: unknown flag exits 0"
tprof "$GOOD"; gitq -C "$B" add .; gitq -C "$B" commit -m profile; tprof '| critical | `*` | deep | required |'
python3 -I - "$B" "$KIT/kit/scripts" <<'PY' || fail "13b: guarded globs or base read"
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[2])
import tiers, install
root = sys.argv[1]
txt = tiers.profile_at(root, "HEAD", ".specs/steering/autonomy.md")
assert txt and "src/*" in txt, "profile_at must read the committed text, not the working tree"
assert tiers.profile_at(root, "HEAD", ".specs/steering/none.md") is None
g = tiers.guarded_globs(txt, ".specs/steering/autonomy.md")
assert "docs/adr/*" in g and ".specs/steering/*" in g and tiers.hit("AGENTS.md", g), g
import unicodedata
k = tiers.guarded_globs("## Knowledge\n| D | [d](../../docs/d\u00e9cisions.md) | start |\n", ".specs/steering/autonomy.md")
assert tiers.hit(unicodedata.normalize("NFD", "docs/d\u00e9cisions.md"), k), "an NFD path must hit its NFC Knowledge target (APFS opens one as the other)"
for a in install.AGENTS.values():
    assert any(x.startswith(a[3].split("/")[0] + "/") for x in g), ("agent dir not guarded", a[3])
PY
fi; if sect 13b2 "tiers.py label: staged and --range, strictest file wins, guarded path takes the last row, base table rules, --json, usage errors"; then
tl() { python3 "$B/.specs/kit/scripts/tiers.py" --specs "$B/.specs" "$@" 2>&1; }
mkdir -p "$B/tests" "$B/src/security" "$B/docs"; echo a > "$B/tests/a.txt"; echo a > "$B/docs/d.md"; echo a > "$B/src/s.txt"
tprof "$GOOD"; printf '{"merged_ref": "trunk"}' > "$B/.specs/spec-kit.json"; gitq -C "$B" add -A; gitq -C "$B" commit -m base2; BASE=$(git -C "$B" rev-parse HEAD); gitq -C "$B" branch trunk
echo b > "$B/docs/d.md"; gitq -C "$B" add -A
out=$(tl) && echo "$out" | grep -q "tier: routine (reviewer: standard, human: spot)" && echo "$out" | grep -q "^### Risk tier" || fail "13b: staged docs change not routine: $out"
echo b > "$B/src/s.txt"; gitq -C "$B" add -A
out=$(tl) && echo "$out" | grep -q "tier: domain" && echo "$out" | grep -q "files: 2 (routine 1, domain 1)" && echo "$out" | grep -q 'set by: src/s.txt (`src/\*`)' || fail "13b: strictest file did not win: $out"
echo b > "$B/src/security/k.txt"; gitq -C "$B" add -A
out=$(tl) && echo "$out" | grep -q "tier: critical (reviewer: deep, human: required)" || fail "13b: security file not critical: $out"
gitq -C "$B" reset -q; gitq -C "$B" add docs/d.md; echo c > "$B/AGENTS.md"; gitq -C "$B" add AGENTS.md
out=$(tl) && echo "$out" | grep -q "tier: critical" && echo "$out" | grep -q "set by: AGENTS.md" || fail "13b: guarded AGENTS.md not critical: $out"
gitq -C "$B" reset -q --hard; gitq -C "$B" clean -fdq; gitq -C "$B" mv tests/a.txt tests/b.txt
out=$(tl) && echo "$out" | grep -q "files: 2" || fail "13b: rename not counted under both paths: $out"
gitq -C "$B" reset -q --hard; gitq -C "$B" clean -fdq
echo z > "$B/tests/z.txt"; gitq -C "$B" add -A; gitq -C "$B" commit -m z
out=$(tl --range "$BASE..HEAD") && echo "$out" | grep -q "tier: routine" && echo "$out" | grep -q "profile: .specs/steering/autonomy.md at ${BASE%"${BASE#???????}"}" || fail "13b: --range label: $out"
js=$(tl --range "$BASE...HEAD" --json) && printf '%s' "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["tier"]=="routine" and d["reviewer"]=="standard" and d["human"]=="spot" and d["set_by"]["file"]=="tests/z.txt" and d["set_by"]["glob"]=="tests/*" and d["counts"]=={"routine":1} and d["profile_commit"]=="'"$BASE"'" and d["labels_only"] is False, d' || fail "13b: --json shape: $js"
# a branch that rewrites the Tiers table is labelled by the base's table
tprof '| critical | `*` | deep | required |'; ( cd "$B" && echo q > docs/e.md ); gitq -C "$B" add -A; gitq -C "$B" commit -m rewrite
out=$(tl --range "$BASE..HEAD") && echo "$out" | grep -q "tier: critical" || fail "13b: guarded profile edit not critical: $out"
tprof '| critical | `*` | deep | required |'; gitq -C "$B" add -A; gitq -C "$B" commit -q -m same || true
echo w > "$B/docs/w.md"; gitq -C "$B" add docs/w.md
out=$(tl) && echo "$out" | grep -q "at ${BASE%"${BASE#???????}"}" && echo "$out" | grep -q "tier: critical" && ! echo "$out" | grep -q "no merge base" || fail "13b: staged mode did not use the merge-base table after the branch committed a profile change: $out"
out=$(tl) && echo "$out" | grep -q "files: 4" || fail "13b: staged mode dropped committed-and-staged branch changes: $out"
printf '{bad' > "$B/.specs/spec-kit.json"; gitq -C "$B" commit -qam bad; rc=0; tl >/dev/null || rc=$?; [ "$rc" = 2 ] || fail "13b: bad committed spec-kit.json exits $rc, want 2"
gitq -C "$B" reset -q --hard HEAD~1
fi; if sect 13b3 "tiers.py guards: case-folded, nested, quoted paths, subfolder .specs"; then
G="$TMP/t13b-g"; mkdir -p "$G"; gitq -C "$G" init; "$KIT/install.sh" "$G" >/dev/null
printf '# Autonomy\n\n## Tiers\n| Tier | Paths | Reviewer | Human |\n|---|---|---|---|\n| routine | `*` | standard | none |\n| critical | `*/security/*` | deep | required |\n' > "$G/.specs/steering/autonomy.md"
printf '{"merged_ref": "main"}' > "$G/.specs/spec-kit.json"; echo r > "$G/readme"; gitq -C "$G" add -A; gitq -C "$G" commit -m g
tg() { python3 "$G/.specs/kit/scripts/tiers.py" --specs "$G/.specs" 2>&1; }
echo x > "$G/readme2"; gitq -C "$G" add -A; out=$(tg) && echo "$out" | grep -q "tier: routine" && echo "$out" | grep -q "base: $(git -C "$G" rev-parse --short HEAD) (merge base with refs/heads/main)" || fail "13b: control file not routine at the merge base: $out"
gitq -C "$G" reset -q --hard; gitq -C "$G" clean -fdq
# Names a folding filesystem opens as a guarded or critical path (APFS: s-long, st-ligature, NFD; NTFS: dotless i).
# Staged by blob so the folding checkout never rewrites them; a mixed reset leaves the work tree alone.
XB=$(echo x | git -C "$G" hash-object -w --stdin)
for f in "AGENTſ.md" ".ſpecs/kit/x" ".specs/ﬆeering/x.md" ".clınerules" "src/Security/Bypass.java"; do
  git -C "$G" update-index --add --cacheinfo "100644,$XB,$f"
  out=$(tg) && echo "$out" | grep -q "tier: critical" || fail "13b: folded name '$f' escaped the last tier: $out"
  gitq -C "$G" reset -q
done
for f in AGENTS.override.md CLAUDE.local.md pkg/.claude/skills/x/SKILL.md pkg/.cursor/rules/x.mdc pkg/.github/copilot-instructions.md .Claude/skills/x/SKILL.md claude.md a/b/AGENTS.md sub/CLAUDE.md .github/instructions/x.md .github/prompts/x.md .github/agents/x.md .github/copilot-instructions.md .clinerules .windsurfrules .cursorrules .mcp.json CODEOWNERS docs/CODEOWNERS .github/CODEOWNERS .specs/README.md .specs/steering/x.md .specs/kit/x.py ".claude/é.md" ".claude/a
b.md"; do
  mkdir -p "$G/$(dirname "$f")"; echo x > "$G/$f"; gitq -C "$G" add -A
  out=$(tg) && echo "$out" | grep -q "tier: critical" && echo "$out" | grep -q "files: 1 " || fail "13b: guarded path '$f' did not take the last tier with 1 file: $out"
  gitq -C "$G" reset -q --hard; gitq -C "$G" clean -fdq
done
# a diff whose only path is the .specs/kit link (repointed, or added as on specter) is guarded (v310)
L="$TMP/t13b-link"; mkdir -p "$L/.specs/steering"; gitq -C "$L" init; cp "$G/.specs/steering/autonomy.md" "$L/.specs/steering/"
printf '{"merged_ref": "main"}' > "$L/.specs/spec-kit.json"; echo r > "$L/readme"; gitq -C "$L" add -A; gitq -C "$L" commit -m l
git -C "$L" update-index --add --cacheinfo "120000,$(printf ../kit | git -C "$L" hash-object -w --stdin),.specs/kit"
out=$(python3 "$G/.specs/kit/scripts/tiers.py" --specs "$L/.specs" 2>&1) && echo "$out" | grep -q "tier: critical" && echo "$out" | grep -q "files: 1 " \
  || fail "13b: a staged .specs/kit link did not take the last tier with 1 file: $out"
# staged base: merged_ref as committed at HEAD, never the work tree; no merge base fails closed to the last tier
gitq -C "$G" checkout -q -b feat
printf '# Autonomy\n\n## Tiers\n| Tier | Paths | Reviewer | Human |\n|---|---|---|---|\n| routine | `*` | standard | none |\n| critical | `nothing` | deep | required |\n' > "$G/.specs/steering/autonomy.md"; gitq -C "$G" commit -qam loosen
mkdir -p "$G/src/security"; echo x > "$G/src/security/k.java"; gitq -C "$G" add src/security/k.java
printf '{"merged_ref": "feat"}' > "$G/.specs/spec-kit.json"
out=$(tg) && echo "$out" | grep -q "tier: critical" && echo "$out" | grep -q "(merge base with refs/heads/main)" || fail "13b: a work-tree merged_ref edit moved the staged base: $out"
gitq -C "$G" reset -q --hard; printf '{"merged_ref": null}' > "$G/.specs/spec-kit.json"; gitq -C "$G" commit -qam nobase
echo x > "$G/readme3"; gitq -C "$G" add readme3
out=$(tg) && echo "$out" | grep -q "tier: critical" && echo "$out" | grep -q "base: HEAD (no merge base: last tier)" || fail "13b: no merge base did not fail closed to the last tier: $out"
gitq -C "$G" reset -q --hard; gitq -C "$G" clean -fdq; gitq -C "$G" checkout -q main
S="$TMP/t13b-sub"; mkdir -p "$S/proj"; gitq -C "$S" init; "$KIT/install.sh" "$S/proj" >/dev/null
cp "$G/.specs/steering/autonomy.md" "$S/proj/.specs/steering/autonomy.md"; echo r > "$S/readme"; gitq -C "$S" add -A; gitq -C "$S" commit -m s
mkdir -p "$S/.claude"; echo x > "$S/.claude/settings.json"; gitq -C "$S" add -A
out=$(python3 "$S/proj/.specs/kit/scripts/tiers.py" --specs "$S/proj/.specs" 2>&1) && echo "$out" | grep -q "tier: critical" && echo "$out" | grep -q "files: 1 " || fail "13b: root file outside a subfolder .specs not counted as guarded: $out"
N="$TMP/t13b-none"; mkdir -p "$N/.specs/steering"; gitq -C "$N" init; echo x > "$N/x"; gitq -C "$N" add -A; gitq -C "$N" commit -m x; echo y > "$N/x"; gitq -C "$N" add -A
out=$(python3 "$B/.specs/kit/scripts/tiers.py" --specs "$N/.specs" 2>&1) && echo "$out" | grep -q "no autonomy profile at" && echo "$out" | grep -q "human: required" || fail "13b: no profile at base is not the human tier: $out"
for a in "--range" "--range nodots" "--check --range a..b" "--json --check" "--range a..b --range c..d"; do
  rc=0; tl $a >/dev/null || rc=$?; [ "$rc" = 2 ] || fail "13b: 'tiers.py $a' exits $rc, want 2"
done
rc=0; tl --range nosuch..HEAD >/dev/null || rc=$?; [ "$rc" = 2 ] || fail "13b: unresolvable range exits $rc, want 2"

fi
