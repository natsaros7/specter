# uninstall, adopt and rollback safety
if sect 6 "uninstall keeps user content"; then
printf 'mine\n' >> "$P/.specs/.gitignore"; "$KIT/install.sh" "$P" --agents=claude,codex,cursor >/dev/null
[ "$(grep -c report.html "$P/.specs/.gitignore")" = 1 ] && grep -qx mine "$P/.specs/.gitignore" || fail "re-install changed .gitignore"
"$KIT/install.sh" "$P" --uninstall >/dev/null
[ ! -e "$P/.agents/skills/spec-first" ] || fail "codex skill left"
[ ! -e "$P/.specs/kit" ] && [ ! -e "$P/AGENTS.md" ] && [ ! -e "$P/.claude/agents/inspector.md" ] && [ ! -e "$P/.git/hooks/pre-commit" ] || fail "uninstall left kit files"
for f in .specs/kit/CHARTER.md .claude/agents/builder.md .claude/agents/planner.md; do [ ! -e "$P/$f" ] || fail "uninstall left $f"; done
grep -qx mine "$P/.specs/.gitignore" && ! grep -qE "report.html|kit.bak|__pycache__" "$P/.specs/.gitignore" || fail ".gitignore after uninstall"
grep -q "keep me" "$P/CLAUDE.md" && ! grep -q "specter" "$P/CLAUDE.md" || fail "CLAUDE.md not restored"
# REQ-V110-02: an edited file specter wrote survives uninstall. Each case is a subshell, so a red run names every one.
B6="$TMP/t6/base"; mkdir -p "$B6/.cursor"; gitq -C "$B6" init; "$KIT/install.sh" "$B6" --agents=claude,codex,cursor >/dev/null
E6=".claude/agents/inspector.md .claude/skills/spec-first/SKILL.md .git/hooks/pre-commit .cursor/rules/spec-first.mdc"
r6=0
( D="$TMP/t6/edited"; cp -R "$B6" "$D"
  for f in $E6; do echo "# mine" >> "$D/$f"; mkdir -p "$TMP/t6/e/${f%/*}"; cp "$D/$f" "$TMP/t6/e/$f"; done
  out=$("$KIT/install.sh" "$D" --uninstall 2>&1)
  for f in $E6; do
    cmp -s "$TMP/t6/e/$f" "$D/$f" && echo "$out" | grep "^Kept (edited):" | grep -qF "$f" || fail "6 (1): edited $f not kept and listed: $out"
  done
  [ ! -e "$D/.claude/agents/planner.md" ] && [ ! -e "$D/.agents/skills/spec-first" ] && [ ! -e "$D/.cursor/skills/spec-first" ] && [ ! -e "$D/.specs/kit" ] || fail "6 (1): an unedited file was kept: $out"
  grep -q " \.git/hooks/pre-commit$" "$B6/.specs/kit/MANIFEST" || fail "6 (1): MANIFEST has no hook row"
) || r6=1
( D="$TMP/t6/nomanifest"; cp -R "$B6" "$D"; rm "$D/.specs/kit/MANIFEST"; U="$D/.specter-uninstalled"
  (cd "$D" && find .claude .agents .cursor -type f | sort | xargs shasum) > "$TMP/t6/n.before"; cp "$D/.git/hooks/pre-commit" "$TMP/t6/n.hook"
  out=$("$KIT/install.sh" "$D" --uninstall 2>&1)
  (cd "$U" && find .claude .agents .cursor -type f | sort | xargs shasum) | cmp -s - "$TMP/t6/n.before" || fail "6 (2): agent, skill or rule not moved byte for byte: $out"
  cmp -s "$TMP/t6/n.hook" "$U/git-hooks/pre-commit" || fail "6 (2): hook not moved to git-hooks/pre-commit: $out"
  [ "$(find "$U" -type f -not -path "$U/.specs/*" | wc -l)" -eq $(($(wc -l < "$TMP/t6/n.before") + 1)) ] || fail "6 (2): more moved than specter's files"
  [ -f "$U/.specs/kit/CHARTER.md" ] && [ ! -e "$D/.specs/kit" ] || fail "6 (2): with no MANIFEST the kit files were not moved aside: $out"
  [ -z "$(find "$U" -iname .git)" ] || fail "6 (2): a .git entry under .specter-uninstalled"
  for f in .claude/agents/inspector.md git-hooks/pre-commit; do echo "$out" | grep "^Moved" | grep -qF ".specter-uninstalled/$f" || fail "6 (2): move of $f not listed: $out"; done
) || r6=1
for e in no yes; do
( D="$TMP/t6/norow-$e"; cp -R "$B6" "$D"; grep -v -e " \.git/hooks/pre-commit$" -e " \.claude/agents/builder\.md$" "$D/.specs/kit/MANIFEST" > "$TMP/t6/m.$e"; cp "$TMP/t6/m.$e" "$D/.specs/kit/MANIFEST"
  [ "$e" = no ] || echo "# mine" >> "$D/.git/hooks/pre-commit"; cp "$D/.git/hooks/pre-commit" "$TMP/t6/h.$e"
  out=$("$KIT/install.sh" "$D" --uninstall 2>&1)
  if [ "$e" = no ]; then [ ! -e "$D/.git/hooks/pre-commit" ] || fail "6 (3): unedited hook with no MANIFEST row kept: $out"
    [ -e "$D/.claude/agents/builder.md" ] && echo "$out" | grep "^Kept (no MANIFEST row):" | grep -qF .claude/agents/builder.md || fail "6 (3): agent with no MANIFEST row not kept under its own label: $out"
  else cmp -s "$TMP/t6/h.$e" "$D/.git/hooks/pre-commit" && echo "$out" | grep "^Kept (edited):" | grep -qF .git/hooks/pre-commit || fail "6 (3): edited hook with no MANIFEST row not kept and listed: $out"; fi
) || r6=1
done
( D="$TMP/t6/rehook"; cp -R "$B6" "$D"; echo "# mine" >> "$D/.git/hooks/pre-commit"; cp "$D/.git/hooks/pre-commit" "$TMP/t6/rh"
  "$KIT/install.sh" "$D" --uninstall >/dev/null; "$KIT/install.sh" "$D" --agents=claude,codex,cursor >/dev/null
  cmp -s "$TMP/t6/rh" "$D/.specs/kit.bak-fresh/project/git-hooks/pre-commit" || fail "6 (4): re-install replaced an edited hook with no backup: $(find "$D/.specs" -path '*kit.bak*' -type f)"
  [ -z "$(find "$D/.specs" -iname .git)" ] || fail "6 (4): a .git entry under .specs"
) || r6=1
( D="$TMP/t6/twice"; cp -R "$B6" "$D"; U="$D/.specter-uninstalled"; R=.claude/agents/inspector.md
  rm "$D/.specs/kit/MANIFEST"; "$KIT/install.sh" "$D" --uninstall >/dev/null; cp "$U/$R" "$TMP/t6/tw1"
  "$KIT/install.sh" "$D" --agents=claude,codex,cursor >/dev/null; echo "# second" >> "$D/$R"; cp "$D/$R" "$TMP/t6/tw2"; rm "$D/.specs/kit/MANIFEST"
  out=$("$KIT/install.sh" "$D" --uninstall 2>&1)
  cmp -s "$TMP/t6/tw1" "$U/$R" && cmp -s "$TMP/t6/tw2" "$D/$R" || fail "6 (5): a second uninstall with no MANIFEST lost a copy: $out"
  echo "$out" | grep "^Kept (already in .specter-uninstalled/):" | grep -qF "$R" || fail "6 (5): copy kept in place not listed under its own label: $out"
) || r6=1
( D="$TMP/t6/oldhook"; cp -R "$B6" "$D"; echo "# old kit" >> "$D/.git/hooks/pre-commit"; cp "$D/.git/hooks/pre-commit" "$D/.specs/kit/hooks/pre-commit"
  grep -v -e " \.git/hooks/pre-commit$" -e " \.specs/kit/hooks/pre-commit$" "$D/.specs/kit/MANIFEST" > "$TMP/t6/oh"
  echo "$(git hash-object "$D/.git/hooks/pre-commit") .specs/kit/hooks/pre-commit" >> "$TMP/t6/oh"; cp "$TMP/t6/oh" "$D/.specs/kit/MANIFEST"
  out=$("$KIT/install.sh" "$D" --agents=claude,codex,cursor 2>&1)
  [ -z "$(find "$D/.specs" -maxdepth 1 -name 'kit.bak-*')" ] || fail "6 (6): upgrade backed up a hook with no row that equals the old kit's copy: $out"
) || r6=1
( D="$TMP/t6/kitedit"; cp -R "$B6" "$D"; G=.specs/kit/playbooks/goal.md; echo "# ours" >> "$D/$G"; cp "$D/$G" "$TMP/t6/ke"
  mkdir -p "$D/.specs/kit/scripts/__pycache__"; : > "$D/.specs/kit/scripts/__pycache__/x.pyc"
  out=$("$KIT/install.sh" "$D" --uninstall 2>&1)
  cmp -s "$TMP/t6/ke" "$D/$G" && echo "$out" | grep "^Kept (edited):" | grep -qF "$G" || fail "6 (7): the edited playbook not kept and listed: $out"
  [ "$(cd "$D/.specs/kit" && find . | sort | tr '\n' ' ')" = ". ./playbooks ./playbooks/goal.md " ] || fail "6 (7): more left: $(find "$D/.specs/kit")"
  ! echo "$out" | grep -qE '^Removed:.* \.specs/kit/(,|$)' || fail "6 (7): .specs/kit/ reported removed with a file in it: $out"
  echo "$out" | grep "^Removed:" | grep -qE "[0-9]+ files under \.specs/kit/ \(the folder stays" || fail "6 (7): no kept-folder wording: $out"
) || r6=1
[ "$r6" = 0 ] || fail "6: a case above failed"

fi; if sect 7 "adopt: existing .specs untouched, dry run writes nothing, user-level agent kept, foreign kit refused, history demoted"; then
X="$TMP/adopt"; mkdir -p "$X/.specs/features/a-1" "$X/.specs/steering" "$X/.claude"; gitq -C "$X" init
printf '# Mine\n\nStatus: Proposed\n\n[REQ-A-01] x\n' > "$X/.specs/features/a-1/requirements.md"
printf '# Rules\nmine\n' > "$X/.specs/steering/spec-rules.md"; printf '# Specs\n' > "$X/.specs/README.md"
printf 'no trailing newline' > "$X/AGENTS.md"
xsnap() { (cd "$X" && find . -path ./.git -prune -o -type f -print | sort | xargs shasum | shasum); }
mkdir -p "$HOME/.claude/agents"; echo "mine" > "$HOME/.claude/agents/planner.md"
before=$(xsnap); (cd "$X" && find . -path ./.git -prune -o -type f -print | sort | xargs shasum) > "$TMP/x.before"
out=$("$KIT/install.sh" "$X" --dry-run) || fail "dry run failed"
[ "$before" = "$(xsnap)" ] || fail "dry run wrote a file"
[ ! -e "$X/.specs/kit" ] && [ ! -e "$X/.git/hooks/pre-commit" ] && [ ! -e "$X/.claude/skills" ] && [ ! -e "$X/.specs/.gitignore" ] || fail "dry run created paths"
echo "$out" | grep -q "mode: adopt" && echo "$out" | grep -q "create .specs/kit" && echo "$out" | grep -q "modify .*AGENTS.md" || fail "dry run list: $out"
dup=$(echo "$out" | awk '$1 ~ /^(create|modify|replace)$/ {print $2}' | sort | uniq -d)  # #736: .gitignore gets two lines
[ -z "$dup" ] || fail "7: the dry run lists a path twice: $dup"
echo "$out" | grep -q "user-level planner agent found: the project copy takes precedence in this project" || fail "dry run silent on user-level agent"
out=$("$KIT/install.sh" "$X") || fail "adopt install failed"
echo "$out" | grep -q "mode: adopt" || fail "adopt not announced"
(cd "$X" && sort "$TMP/x.before" | while read -r sum file; do printf '%s  %s\n' "$sum" "$file"; done | grep -v 'AGENTS.md' | shasum -c - >/dev/null) || fail "an existing file changed"
head -c 19 "$X/AGENTS.md" | grep -q "no trailing newline" && grep -q "specter:begin" "$X/AGENTS.md" || fail "AGENTS.md not append-only"
grep -q "^status: active" "$X/.specs/steering/project-profile.md" && grep -q "^adopted: " "$X/.specs/steering/project-profile.md" || fail "adopt profile"
cmp -s "$KIT/kit/adapters/claude/agents/planner.md" "$X/.claude/agents/planner.md" && [ -e "$X/.claude/agents/inspector.md" ] || fail "no planner or inspector"
grep -qx mine "$HOME/.claude/agents/planner.md" || fail "the user-level planner changed"
[ "$(cd "$X" && find .specs -type f -not -path '.specs/kit/*' | sort | tr '\n' ' ')" = ".specs/.gitignore .specs/README.md .specs/features/a-1/requirements.md .specs/spec-kit.json .specs/steering/project-profile.md .specs/steering/spec-rules.md " ] || fail "unexpected files under .specs"
rc=0; python3 "$X/.specs/kit/scripts/spec_lint.py" --specs "$X/.specs" >/dev/null || rc=$?; [ "$rc" = 1 ] || fail "incomplete live feature should FAIL"
printf '# Mine\n\nStatus: Done 2026-01-01 (x)\n\n[REQ-A-01] x\n' > "$X/.specs/features/a-1/requirements.md"
out=$(python3 "$X/.specs/kit/scripts/spec_lint.py" --specs "$X/.specs") || fail "history FAIL not demoted: $out"
echo "$out" | grep -q "WARN history: missing design.md" || fail "no history WARN: $out"
out=$("$KIT/install.sh" "$X") && echo "$out" | grep -q "mode:" && fail "re-install announced a mode" || true
F2="$TMP/foreign"; mkdir -p "$F2/.specs/kit"; echo keep > "$F2/.specs/kit/theirs.txt"
rc=0; out=$("$KIT/install.sh" "$F2" 2>&1) || rc=$?
[ "$rc" = 2 ] && echo "$out" | grep -q "isn't specter's" && [ "$(find "$F2" -type f | wc -l | tr -d ' ')" = 1 ] || fail "foreign kit: rc=$rc $out"
rc=0; "$KIT/install.sh" "$F2" --dry-run >/dev/null 2>&1 || rc=$?; [ "$rc" = 2 ] || fail "foreign kit dry run"
rc=0; "$KIT/install.sh" "$X" --uninstall --dry-run >/dev/null || rc=$?; [ "$rc" = 2 ] && [ -e "$X/.specs/kit" ] || fail "uninstall --dry-run must refuse"
H="$TMP/fresh-force"; mkdir -p "$H/.specs/steering"; gitq -C "$H" init
"$KIT/install.sh" "$H" --fresh >/dev/null; grep -q "status: setup-incomplete" "$H/.specs/steering/project-profile.md" || fail "--fresh did not force fresh"

fi; if sect 8 "review round: links under Done, config and .gitignore kept, hook, ownership, byte-exact uninstall"; then
printf '# Mine\n\nStatus: Done 2026-01-01 (x)\n\n[REQ-A-01] x [gone](nope.md)\n' > "$X/.specs/features/a-1/requirements.md"
rc=0; out=$(python3 "$X/.specs/kit/scripts/spec_lint.py" --specs "$X/.specs") || rc=$?
[ "$rc" = 1 ] && echo "$out" | grep -q "FAIL broken link" || fail "broken link under a Done feature must still FAIL"
Y="$TMP/partial"; mkdir -p "$Y/.specs/features" "$Y/src"; gitq -C "$Y" init
printf '{"tracker_pattern":"ABC-[0-9]+"}' > "$Y/.specs/spec-kit.json"; printf 'foo' > "$Y/.specs/.gitignore"
cp "$Y/.specs/spec-kit.json" "$TMP/y.json"
"$KIT/install.sh" "$Y" >/dev/null
cmp -s "$Y/.specs/spec-kit.json" "$TMP/y.json" || fail "existing spec-kit.json rewritten"
[ ! -e "$Y/.git/hooks/pre-commit" ] || fail "adopt installed a hook without --hook"
echo a > "$Y/src/a.java"; gitq -C "$Y" add src/a.java; gitq -C "$Y" commit -m "code" || fail "commit blocked after adopting a partial spec-kit.json"
g1=$(shasum < "$Y/.specs/.gitignore"); "$KIT/install.sh" "$Y" >/dev/null
cmp -s "$Y/.specs/spec-kit.json" "$TMP/y.json" && [ "$g1" = "$(shasum < "$Y/.specs/.gitignore")" ] || fail "second install changed spec-kit.json or .gitignore"
[ ! -e "$Y/.git/hooks/pre-commit" ] || fail "re-installing an adopted project added a hook without --hook"
"$KIT/install.sh" "$Y" --hook >/dev/null; [ -x "$Y/.git/hooks/pre-commit" ] || fail "--hook did not install the hook"
echo b > "$Y/src/b.java"; gitq -C "$Y" add src/b.java; gitq -C "$Y" commit -m "code 2" || fail "hook crashed on a partial spec-kit.json"
"$KIT/install.sh" "$Y" --uninstall >/dev/null
printf 'foo' > "$TMP/y.gi"
cmp -s "$Y/.specs/spec-kit.json" "$TMP/y.json" && cmp -s "$Y/.specs/.gitignore" "$TMP/y.gi" || fail "uninstall touched the user's config or .gitignore"
Z="$TMP/owned"; mkdir -p "$Z/.claude/skills/spec-first" "$Z/.cursor/rules" "$Z/.claude/agents"; gitq -C "$Z" init
echo mine > "$Z/.claude/skills/spec-first/SKILL.md"; echo mine > "$Z/.cursor/rules/spec-first.mdc"; echo mine > "$Z/.claude/agents/builder.md"
out=$("$KIT/install.sh" "$Z" --agents=claude,cursor)
for f in .claude/skills/spec-first/SKILL.md .cursor/rules/spec-first.mdc .claude/agents/builder.md; do
  [ "$(cat "$Z/$f")" = mine ] && echo "$out" | grep -q "$f exists and is yours: kept it" || fail "user-owned $f not kept"
done
echo "$out" | grep -q "agents: inspector / planner (sub" || fail "summary lists agents it did not write: $out"
echo "$out" | grep -q "skill spec-first -> .claude" && fail "summary claims a skill it did not write" || true
"$KIT/install.sh" "$Z" --uninstall >/dev/null
for f in .claude/skills/spec-first/SKILL.md .cursor/rules/spec-first.mdc .claude/agents/builder.md; do
  [ "$(cat "$Z/$f")" = mine ] || fail "uninstall removed user-owned $f"
done
W="$TMP/bytes"; mkdir -p "$W"; gitq -C "$W" init
printf 'a\r\nb' > "$W/AGENTS.md"; printf '\n\n# x\n\n' > "$W/CLAUDE.md"; cp "$W/AGENTS.md" "$TMP/w.agents"; cp "$W/CLAUDE.md" "$TMP/w.claude"
"$KIT/install.sh" "$W" --agents=claude >/dev/null; grep -q "specter:begin" "$W/AGENTS.md" || fail "block not added"
"$KIT/install.sh" "$W" --uninstall >/dev/null
cmp -s "$W/AGENTS.md" "$TMP/w.agents" && cmp -s "$W/CLAUDE.md" "$TMP/w.claude" || fail "install then uninstall changed AGENTS.md or CLAUDE.md bytes"
V="$TMP/foreignkit"; mkdir -p "$V/.specs/kit"; echo keep > "$V/.specs/kit/theirs.txt"; printf 'report.html\n' > "$V/.specs/.gitignore"
"$KIT/install.sh" "$V" --uninstall >/dev/null
[ -e "$V/.specs/kit/theirs.txt" ] && grep -qx report.html "$V/.specs/.gitignore" || fail "uninstall removed a foreign kit or the user's report.html line"
V2="$TMP/halfkit"; mkdir -p "$V2/.specs/kit"; echo 0.1.0 > "$V2/.specs/kit/VERSION"; echo theirs > "$V2/.specs/kit/AGENT_RULES.md"
rc=0; "$KIT/install.sh" "$V2" >/dev/null 2>&1 || rc=$?; [ "$rc" = 2 ] && [ "$(cat "$V2/.specs/kit/AGENT_RULES.md")" = theirs ] || fail "foreign kit with only a VERSION file"
H3="$TMP/fresh2"; mkdir -p "$H3/.specs/steering"; "$KIT/install.sh" "$H3" --fresh --dry-run | grep -q "forced by --fresh" || fail "--fresh claims no spec system"
Y2="$TMP/p2"; mkdir -p "$Y2/.specs/steering"; gitq -C "$Y2" init
"$KIT/install.sh" "$Y2" --from-go | grep -q "Setup interview skipped" || fail "--from-go in adopt mode"

fi; if sect 9 "rollback safety: edited config kept, version bump keeps config, byte-exact empty files, empty dirs, config types"; then
N2="$TMP/seed-clean"; mkdir -p "$N2"; gitq -C "$N2" init; "$KIT/install.sh" "$N2" --agents=claude >/dev/null
"$KIT/install.sh" "$N2" --uninstall >/dev/null
[ ! -e "$N2/.specs/spec-kit.json" ] && [ ! -e "$N2/.specs/steering/project-profile.md" ] && [ ! -e "$N2/AGENTS.md" ] && [ ! -e "$N2/CLAUDE.md" ] && [ ! -e "$N2/.specs/.gitignore" ] || fail "uninstall left files it created"
[ ! -d "$N2/.claude" ] && [ ! -d "$N2/.specs/steering" ] || fail "uninstall left empty directories"
N3="$TMP/seed-edit"; mkdir -p "$N3"; gitq -C "$N3" init; "$KIT/install.sh" "$N3" >/dev/null
sed 's/"spec_sync": "warn"/"spec_sync": "block"/' "$N3/.specs/spec-kit.json" > "$TMP/n3.json"; cmp -s "$TMP/n3.json" "$N3/.specs/spec-kit.json" && fail "test setup: spec_sync not edited"
cp "$TMP/n3.json" "$N3/.specs/spec-kit.json"; "$KIT/install.sh" "$N3" --uninstall >/dev/null
cmp -s "$TMP/n3.json" "$N3/.specs/spec-kit.json" || fail "uninstall removed an edited config"
Q="$TMP/bump"; mkdir -p "$Q/.specs/features"; gitq -C "$Q" init; printf '{ "drift_max_age_days" : 5 }' > "$Q/.specs/spec-kit.json"; cp "$Q/.specs/spec-kit.json" "$TMP/q.json"
"$KIT/install.sh" "$Q" >/dev/null; echo 0.0.1 > "$Q/.specs/kit/VERSION"; "$KIT/install.sh" "$Q" | grep -q "upgrade 0.0.1" || fail "version bump not seen"
cmp -s "$Q/.specs/spec-kit.json" "$TMP/q.json" || fail "version-bump re-install rewrote spec-kit.json"
E="$TMP/empties"; mkdir -p "$E/.specs"; gitq -C "$E" init; : > "$E/AGENTS.md"; printf '\r\n' > "$E/CLAUDE.md"; : > "$E/.specs/.gitignore"
printf '' > "$TMP/e.empty"; printf '\r\n' > "$TMP/e.crlf"
"$KIT/install.sh" "$E" --agents=claude >/dev/null; grep -q "specter:begin" "$E/AGENTS.md" || fail "block not added to an empty file"
"$KIT/install.sh" "$E" --uninstall >/dev/null
cmp -s "$E/AGENTS.md" "$TMP/e.empty" && cmp -s "$E/CLAUDE.md" "$TMP/e.crlf" && cmp -s "$E/.specs/.gitignore" "$TMP/e.empty" || fail "empty or whitespace-only files not restored byte for byte"
Z2="$TMP/skill2"; mkdir -p "$Z2/.claude/skills/spec-first"; gitq -C "$Z2" init
printf -- '---\nname: spec-first\n---\nuses .specs/kit/ but has no kit source line\n' > "$Z2/.claude/skills/spec-first/SKILL.md"; cp "$Z2/.claude/skills/spec-first/SKILL.md" "$TMP/z2.md"
"$KIT/install.sh" "$Z2" --agents=claude >/dev/null; cmp -s "$Z2/.claude/skills/spec-first/SKILL.md" "$TMP/z2.md" || fail "skill without the Kit source line was replaced"
S2="$TMP/badcfg"; mkdir -p "$S2/.specs/features" "$S2/src"; gitq -C "$S2" init; "$KIT/install.sh" "$S2" --hook >/dev/null
for body in 'null' '[1]' '"str"' '{"code_globs": null}' '{"spec_sync": 5}' '{"code_globs": [1]}' '[["spec_sync","block"],["code_globs",["src/*"]]]'; do
  printf '%s' "$body" > "$S2/.specs/spec-kit.json"; echo "$body" > "$S2/src/f.java"; gitq -C "$S2" add src/f.java
  gitq -C "$S2" commit -m "c" 2>/dev/null || fail "hook blocked a commit on config $body"
done

fi
