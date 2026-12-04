# org_check.py: the operating-model drift check (REQ-V150-02), on fixture trees only
if sect 37 "org_check.py: roster, cards, playbooks, org chart, aliases, runner tiers (REQ-V150-02)"; then
O="$TMP/org"; OC="$KIT/kit/scripts/org_check.py"
mk() { # fresh clean tree at $O/t: 2 roles, 2 cards, 1 playbook, an org chart, one alias
  d="$O/t"; rm -rf "$d"; mkdir -p "$d/kit/roles" "$d/kit/playbooks" "$d/kit/docs"
  cat > "$d/kit/roles/README.md" <<'MD'
| Role | Card | Tier | Also runs on | Reports to | Owns | Never | Seat today |
|---|---|---|---|---|---|---|---|
| Planner | [planner.md](planner.md) | deep | - | Nikos | specs | code | planner |
| Builder | [builder.md](builder.md) | light | deep | Planner | code | specs | generator |

| Old name | New name | Pattern |
|---|---|---|
| `generator` | `Builder` | `[`]generator[`]` |
MD
  for c in planner builder; do
    for h in Purpose Tier "Reports to" Owns "Decides alone" "Escalates when" Never "Inputs and outputs" "Rules that bind" "What good looks like"; do
      printf '## %s\n\ntext\n\n' "$h"; done > "$d/kit/roles/$c.md"
  done
  printf 'Owner: Planner\n\nAsk a fresh reviewer; the planner reviewed it.\n' > "$d/kit/playbooks/goal.md"
  printf '<html><body><p>Planner</p><p>Builder &amp; co</p></body></html>\n' > "$d/kit/docs/org-chart.html"
}
oc() { out=$(python3 "$OC" --root "$O/t" "$@" 2>&1) && rc=0 || rc=$?; }
want() { # the last oc run must exit $1 and print $2; $3 names the case
  [ "$rc" = "$1" ] && printf '%s\n' "$out" | grep -qF -- "$2" || fail "org_check $3: rc=$rc, want $1 with '$2', got: $out"
}
T="$O/t/kit"; C="$O/c.json"
mk; oc; want 0 "org: ok (2 roles, 1 playbooks)" "clean tree"
mk; rm "$T/roles/builder.md"; oc; want 1 "org: kit/roles/README.md: no card for Builder: builder.md" "missing card"
mk; cp "$T/roles/builder.md" "$T/roles/extra.md"; oc; want 1 "org: kit/roles/extra.md: card kit/roles/extra.md has no roster row" "orphan card"
mk; cp "$T/roles/builder.md" "$T/roles/generator.md"; oc; want 0 "org: ok" "alias-named card"
mk; sed -i.b '/^## Owns/d' "$T/roles/builder.md"; oc; want 1 'org: kit/roles/builder.md: missing section "## Owns"' "missing heading"
mk; printf 'no owner\n' > "$T/playbooks/goal.md"; oc; want 1 "org: kit/playbooks/goal.md: no Owner: line" "no owner"
mk; printf 'Owner: Nobody\n' > "$T/playbooks/goal.md"; oc; want 1 'Owner "Nobody" is not a roster role' "bad owner"
mk; printf 'Owner: generator\n' > "$T/playbooks/goal.md"; oc; want 1 'Owner "generator" is a retired name: use Builder' "retired owner"
mk; printf 'Owner: Planner\n\nuse `generator` here\nthe retired `generator` ok\n' > "$T/playbooks/goal.md"; oc
want 1 'kit/playbooks/goal.md:3: retired name "`generator`": use Builder' "alias match"
! printf '%s\n' "$out" | grep -q 'goal.md:4:' || fail "org_check: a line saying 'retired' must be exempt"
mk; echo '<p>Planner</p>' > "$T/docs/org-chart.html"; oc; want 1 'org: kit/docs/org-chart.html: org chart lacks "Builder"' "org chart"
mk; echo '{"runners":{"planner":{"model":"claude-opus-5-5"},"generator":{"model":"claude-haiku-5-5"}}}' > "$C"; oc --config "$C"; want 0 "org: ok" "config ok"
echo '{"runners":{"builder":{"model":"claude-sonnet-5-5"}}}' > "$C"; oc --config "$C"
want 1 'runners.builder: standard model "claude-sonnet-5-5", but Builder runs on light, deep' "tier mismatch"
echo '{"runners":{"foo":{"model":"claude-opus-5-5"}}}' > "$C"; oc --config "$C"; want 1 "runners.foo is not a roster role" "unknown key"
echo '{"runners":{"builder":{"model":"gpt-4"}}}' > "$C"; oc --config "$C"; want 1 'runners.builder: model "gpt-4" has no known tier' "unknown family"
echo '{not json' > "$C"; oc --config "$C"; want 2 "org:" "invalid config JSON"
mk; sed -i.b 's/`\[`\]generator\[`\]`/`(unclosed`/' "$T/roles/README.md"; oc; want 2 "org:" "invalid regex"
mk; rm "$T/roles/README.md"; oc; want 2 "org:" "no README"
fi
