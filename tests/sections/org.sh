# org_check.py: the operating-model drift check (REQ-V150-02), on fixture trees only
if sect 37 "org_check.py: roster, cards, playbooks, org chart, aliases, runner tiers (REQ-V150-02)"; then
O="$TMP/org"; OC="$KIT/tests/org_check.py"
mk() { # fresh clean tree at $O/t: 2 roles, 2 cards, 1 playbook, an org chart, one alias
  d="$O/t"; rm -rf "$d"; mkdir -p "$d/kit/roles" "$d/kit/playbooks" "$d/kit/docs"
  cat > "$d/kit/roles/README.md" <<'MD'
| Role | Card | Tier | Also runs on | Reports to | Owns | Never | Seat today |
|---|---|---|---|---|---|---|---|
| Planner | [planner.md](planner.md) | deep | - | Nikos | specs | code | planner |
| Builder | [builder.md](builder.md) | light | deep | Planner | code | specs | generator |
| Organizer | [organizer.md](organizer.md) | standard | - | Planner | board | code | - |

| Old name | New name | Pattern |
|---|---|---|
| `generator` | `Builder` | `[`]generator[`]` |
| `reviewer` | `Inspector` | `[`]reviewer[`]` |
| `controller` | `Organizer` | `\bcontroller\b` |
MD
  for c in planner builder organizer; do
    for h in Purpose Tier "Reports to" Owns "Decides alone" "Escalates when" Never "Inputs and outputs" "Rules that bind" "What good looks like"; do
      printf '## %s\n\ntext\n\n' "$h"; done > "$d/kit/roles/$c.md"
  done
  printf 'Owner: Planner\n\nAsk a fresh reviewer; the planner reviewed it.\n' > "$d/kit/playbooks/goal.md"
  printf '<html><body><p>Planner</p><p>Builder &amp; co</p><p>Organizer</p></body></html>\n' > "$d/kit/docs/org-chart.html"
}
oc() { out=$(python3 "$OC" --root "$O/t" "$@" 2>&1) && rc=0 || rc=$?; }
want() { # the last oc run must exit $1 and print exactly $2 (no extra finding); $3 names the case
  [ "$rc" = "$1" ] && [ "$out" = "$2" ] || fail "org_check $3: rc=$rc, want $1 with exactly '$2', got: $out"
}
T="$O/t/kit"; C="$O/c.json"; K="org: kit/roles/README.md"; P="org: kit/playbooks/goal.md"; OK="org: ok (3 roles, 1 playbooks)"
mk; oc; want 0 "$OK" "clean tree"
mk; rm "$T/roles/builder.md"; oc; want 1 "$K: no card for Builder: builder.md" "missing card"
mk; cp "$T/roles/builder.md" "$T/roles/extra.md"; oc; want 1 "org: kit/roles/extra.md: card kit/roles/extra.md has no roster row" "orphan card"
mk; echo "# generator" > "$T/roles/generator.md"; echo "# reviewer" > "$T/roles/reviewer.md"; oc; want 0 "$OK" "retired cards need no row or sections"
mk; sed -i.b '/^## Owns/d' "$T/roles/builder.md"; oc; want 1 'org: kit/roles/builder.md: missing section "## Owns"' "missing heading"
mk; printf 'no owner\n' > "$T/playbooks/goal.md"; oc; want 1 "$P: no Owner: line" "no owner"
mk; printf 'Owner: Nobody\n' > "$T/playbooks/goal.md"; oc; want 1 "$P: Owner \"Nobody\" is not a roster role" "bad owner"
mk; printf 'Owner: generator\n' > "$T/playbooks/goal.md"; oc; want 1 "$P: Owner \"generator\" is a retired name: use Builder" "retired owner"
mk; printf 'Owner: controller\n' > "$T/playbooks/goal.md"; oc
want 1 "$P: Owner \"controller\" is a retired name: use Organizer
$P:1: retired name \"controller\": use Organizer" "retired owner controller"
mk; printf '**Owner:** Planner.\n' > "$T/playbooks/goal.md"; oc; want 0 "$OK" "bold owner with a full stop"
mk; sed -i.b 's/(builder.md)/(.\/builder.md#purpose)/' "$T/roles/README.md"; oc; want 0 "$OK" "card link with ./ and fragment"
mk; printf 'Owner: Planner\n\nuse `generator` here\nthe retired `generator` ok\n' > "$T/playbooks/goal.md"; oc
want 1 "$P:3: retired name \"\`generator\`\": use Builder" "alias match, retired line exempt"
mk; printf 'Owner: Planner\n\nuse the `reviewer` runner\n' > "$T/playbooks/goal.md"; oc
want 1 "$P:3: retired name \"\`reviewer\`\": use Inspector" "reviewer alias match"
mk; echo '<p>Planner</p><p>Organizer</p>' > "$T/docs/org-chart.html"; oc; want 1 'org: kit/docs/org-chart.html: org chart lacks "Builder"' "org chart"
mk; echo '{"runners":{"planner":{"model":"claude-opus-5-5"},"generator":{"model":"claude-haiku-5-5"}}}' > "$C"; oc --config "$C"; want 0 "$OK" "config ok"
echo '{"runners":{"builder":{"model":"claude-sonnet-5-5"}}}' > "$C"; oc --config "$C"
want 1 "org: $C: runners.builder: standard model \"claude-sonnet-5-5\", but Builder runs on light, deep" "tier mismatch"
echo '{"runners":{"foo":{"model":"claude-opus-5-5"}}}' > "$C"; oc --config "$C"; want 1 "org: $C: runners.foo is not a roster role" "unknown key"
echo '{"runners":{"builder":{"model":"gpt-4"}}}' > "$C"; oc --config "$C"; want 1 "org: $C: runners.builder: model \"gpt-4\" has no known tier" "unknown family"
echo '{not json' > "$C"; oc --config "$C"; [ "$rc" = 2 ] && printf '%s\n' "$out" | grep -q '^org: ' || fail "org_check invalid config JSON: rc=$rc $out"
for v in '[]' 'null' '"x"'; do echo "{\"runners\":$v}" > "$C"; oc --config "$C"; want 2 "org: $C: runners is not an object" "runners $v"; done
mk; sed -i.b 's/`\[`\]generator\[`\]`/`(unclosed`/' "$T/roles/README.md"; oc
[ "$rc" = 2 ] && printf '%s\n' "$out" | grep -q '^org: ' || fail "org_check invalid regex: rc=$rc $out"
mk; sed -i.b '9s/.*/| `generator` | `Builder` | `x*` |/' "$T/roles/README.md"; oc; want 2 "$K:9: pattern matches the empty string" "empty-matching pattern"
mk; sed -i.b '9s/.*/| `generator` | `Builder` |  |/' "$T/roles/README.md"; oc; want 2 "$K:9: pattern matches the empty string" "empty pattern cell"
mk; rm "$T/roles/README.md"; oc; want 2 "org: kit/roles/README.md not found" "no README"
mk; printf 'Owner: Planner\n\nThe seat runs `orchestrator/organize.py` today.\n' > "$T/playbooks/goal.md"; oc
want 1 "$P:3: names orchestrator/ or tests/live/ without \"not installed\"" "specter-only path without 'not installed'"
mk; printf 'Owner: Planner\n\nThe seat runs `orchestrator/organize.py` (in the specter repo, not installed).\n' > "$T/playbooks/goal.md"
oc; want 0 "$OK" "'not installed' paragraph"
mk; printf 'Owner: Planner\ncaf\351\n' > "$T/playbooks/goal.md"; oc; want 2 "$P: not UTF-8" "non-UTF-8 playbook"
mk; sed -i.b '4s/.*/| Builder |/' "$T/roles/README.md"; oc; want 2 "$K:4: row has 1 cells, header has 8" "short roster row"
mk; sed -i.b '9s/.*/| `generator` |/' "$T/roles/README.md"; oc; want 2 "$K:9: row has 1 cells, header has 3" "short alias row"
fi
