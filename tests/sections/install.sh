# what an install writes, the hook, the multi-repo and agent choices
if sect 1b "cite-demo: two citations fail on purpose, exit 1"; then
out=$(python3 "$KIT/kit/scripts/spec_lint.py" --specs "$KIT/examples/cite-demo/.specs" --cites) && fail "cite-demo passed"
echo "$out" | grep -q "OrderService.java:142.* past end of file (39 lines)" || fail "cite-demo past-end: $out"
echo "$out" | grep -q "RateLimiter.java:12.* no such file" || fail "cite-demo no-such-file: $out"
echo "$out" | grep -q "2 FAIL of 3 citation(s)" || fail "cite-demo count: $out"

fi; if sect 2 "single repo: install, re-install, compare"; then
P="$TMP/single"; mkdir -p "$P/src" "$P/.cursor"; gitq -C "$P" init
printf '# Mine\nkeep me\n' > "$P/CLAUDE.md"
"$KIT/install.sh" "$P" --agents=claude,codex,cursor >/dev/null
snap() { (cd "$P" && find . -path ./.git -prune -o -type f -print | sort | xargs cat | shasum); }
first=$(snap); "$KIT/install.sh" "$P" --agents=claude,codex,cursor >/dev/null; [ "$first" = "$(snap)" ] || fail "install not idempotent"
grep -q "keep me" "$P/CLAUDE.md" || fail "user CLAUDE.md content lost"
[ "$(grep -c 'specter:begin' "$P/AGENTS.md")" = 1 ] || fail "duplicate marker block"
for f in .agents/skills/spec-first/SKILL.md .specs/kit/roles/inspector.md .claude/agents/inspector.md .specs/kit/playbooks/setup.md .specs/spec-kit.json \
  .cursor/rules/spec-first.mdc .claude/skills/spec-first/SKILL.md .git/hooks/pre-commit; do
  [ -e "$P/$f" ] || fail "missing $f"
done
for f in .specs/kit/CHARTER.md .specs/kit/roles/builder.md .specs/kit/roles/maintainer.md .claude/agents/builder.md .claude/agents/planner.md; do [ -e "$P/$f" ] || fail "missing $f"; done
for f in roles/generator.md roles/reviewer.md; do [ ! -e "$P/.specs/kit/$f" ] || fail "retired card installed: $f"; done
[ ! -e "$P/.claude/agents/generator.md" ] && [ ! -e "$P/.claude/agents/reviewer.md" ] || fail "retired agent installed"
grep -qx "report.html" "$P/.specs/.gitignore" && [ "$(grep -c report.html "$P/.specs/.gitignore")" = 1 ] &&
  grep -qx "__pycache__/" "$P/.specs/.gitignore" || fail ".specs/.gitignore lines"
[ ! -e "$P/.specs/kit/scripts/install.py" ] || fail "installer copied into project"
[ -z "$(find "$P" -path "$P/.git" -prune -o -iname "*orchestrator*" -print -o -name specter_run.py -print)" ] || fail "install copied an orchestrator file"

mkdir -p "$P/.claude/agents"; echo "mine" > "$P/.claude/agents/planner.md"; "$KIT/install.sh" "$P" --agents=claude,codex,cursor >/dev/null
grep -q "^mine$" "$P/.claude/agents/planner.md" || fail "user agent overwritten"; rm "$P/.claude/agents/planner.md"; "$KIT/install.sh" "$P" --agents=claude,codex,cursor >/dev/null

fi; if sect 3 "hook warns on code without spec change"; then
echo "x" > "$P/src/a.java"; gitq -C "$P" add src/a.java
out=$(cd "$P" && python3 .specs/kit/scripts/spec_sync_check.py); echo "$out" | grep -q "spec-sync WARN" || fail "no warning: $out"
gitq -C "$P" commit -m "code only"
# REQ-V255-03: block mode through the real hook, on a non-ASCII name; a .specs/ change and SPEC_SYNC_SKIP pass; --range alone is usage
sed -i.bak 's/"spec_sync": "warn"/"spec_sync": "block"/' "$P/.specs/spec-kit.json"
echo "x" > "$P/src/Café.java"; gitq -C "$P" add src/Café.java
out=$(cd "$P" && git -c user.name=t -c user.email=t@t commit -m "block me" 2>&1) && rc=0 || rc=$?
[ "$rc" != 0 ] && echo "$out" | grep -q "spec-sync BLOCK" || fail "3: block mode must stop a non-ASCII code file (rc=$rc): $out"
echo "n" > "$P/.specs/note.md"; gitq -C "$P" add .specs/note.md
( cd "$P" && git -c user.name=t -c user.email=t@t commit -qm "with a spec change" >/dev/null 2>&1 ) || fail "3: a .specs/ change must pass block mode"
echo "y" > "$P/src/Café.java"; gitq -C "$P" add src/Café.java
( cd "$P" && SPEC_SYNC_SKIP=1 git -c user.name=t -c user.email=t@t commit -qm "skipped" >/dev/null 2>&1 ) || fail "3: SPEC_SYNC_SKIP=1 must pass block mode"
out=$(cd "$P" && python3 .specs/kit/scripts/spec_sync_check.py --range 2>&1) && rc=0 || rc=$?
[ "$rc" = 2 ] && echo "$out" | grep -q "^usage: spec_sync_check.py" || fail "3: --range alone wants the usage and exit 2 (rc=$rc): $out"
# a staged name that is not UTF-8 (a Latin-1 name): never a traceback, WARN in warn mode, BLOCK in block mode
H1=$(printf 'x\n' | git -C "$P" hash-object -w --stdin); git -C "$P" update-index --add --cacheinfo "100644,$H1,$(printf 'src/caf\351.java')"
out=$(cd "$P" && python3 .specs/kit/scripts/spec_sync_check.py 2>&1) && rc=0 || rc=$?
[ "$rc" = 1 ] && echo "$out" | grep -q "spec-sync BLOCK" && ! echo "$out" | grep -q Traceback || fail "3: a non-UTF-8 name in block mode (rc=$rc): $out"
mv "$P/.specs/spec-kit.json.bak" "$P/.specs/spec-kit.json"
out=$(cd "$P" && git -c user.name=t -c user.email=t@t commit -m "latin-1 name" 2>&1) && rc=0 || rc=$?
[ "$rc" = 0 ] && echo "$out" | grep -q "spec-sync WARN" && ! echo "$out" | grep -q Traceback ||
  fail "3: a non-UTF-8 name in warn mode must warn and commit (rc=$rc): $out"
gitq -C "$P" commit -qam "restore warn mode" || true
# #736: every worktree shares .git/hooks, so a checkout without .specs/kit (the root commit here) must still commit
W3="$TMP/t3-nokit"; gitq -C "$P" worktree add --quiet --detach "$W3" "$(git -C "$P" rev-list --max-parents=0 HEAD)"
[ ! -e "$W3/.specs/kit" ] || fail "3: the no-kit worktree has .specs/kit"
echo "n" > "$W3/n.txt"; gitq -C "$W3" add n.txt
out=$(cd "$W3" && git -c user.name=t -c user.email=t@t commit -qm "no kit here" 2>&1) && rc=0 || rc=$?
[ "$rc" = 0 ] || fail "3: the hook must let a checkout without .specs/kit commit (rc=$rc): $out"
gitq -C "$P" worktree remove --force "$W3"
# #736 also: the line printed for a hook that isn't ours skips a checkout without the kit, and still blocks where it runs
F3="$TMP/t3-foreign"; mkdir -p "$F3/src"; gitq -C "$F3" init; printf '#!/bin/sh\nexit 0\n' > "$F3/.git/hooks/pre-commit"
out=$("$KIT/install.sh" "$F3" --agents=claude); line=$(echo "$out" | sed -n '/add this line to it yourself/{n;s/^ *//;p;}')
gitq init "$TMP/t3-bare-repo"; ( cd "$TMP/t3-bare-repo" && sh -c "$line" ) || fail "3: the foreign-hook line fails without the kit: $line"
sed -i.bak 's/"spec_sync": "warn"/"spec_sync": "block"/' "$F3/.specs/spec-kit.json"; echo x > "$F3/src/a.java"; gitq -C "$F3" add src/a.java
! ( cd "$F3" && sh -c "$line" ) >/dev/null 2>&1 || fail "3: the foreign-hook line must still block where the kit is (line: $line)"

fi; if sect 4 "lint in a fresh install: setup-incomplete warning, exit 0"; then
out=$(python3 "$P/.specs/kit/scripts/spec_lint.py"); echo "$out" | grep -q "setup incomplete" || fail "no setup warning"

fi; if sect 5 "multi-repo workspace: no hook, spec_sync off"; then
W="$TMP/ws"; mkdir -p "$W/svc-a" "$W/svc-b"; gitq -C "$W/svc-a" init; gitq -C "$W/svc-b" init
out=$("$KIT/install.sh" "$W"); echo "$out" | grep -q "multi-repo workspace" || fail "workspace not detected"
grep -q '"spec_sync": "off"' "$W/.specs/spec-kit.json" || fail "spec_sync not off"

fi; if sect 5b "agent override: codex only gets no Claude files"; then
C="$TMP/codex"; mkdir -p "$C"; gitq -C "$C" init
"$KIT/install.sh" "$C" --agents=codex >/dev/null
[ -e "$C/.agents/skills/spec-first/SKILL.md" ] && [ ! -e "$C/CLAUDE.md" ] && [ ! -e "$C/.claude" ] || fail "codex-only install"
grep -q "{{KIT_HOME}}" "$C/.agents/skills/spec-first/SKILL.md" && fail "KIT_HOME not substituted" || true

fi; if sect 5c "no agent files in the project: nothing agent-specific wired, profile seeded"; then
N="$TMP/plain"; mkdir -p "$N"; gitq -C "$N" init
"$KIT/install.sh" "$N" >/dev/null
[ ! -e "$N/CLAUDE.md" ] && [ ! -e "$N/.claude" ] && [ ! -e "$N/.agents" ] || fail "machine-only detection wired agents"
grep -q "status: setup-incomplete" "$N/.specs/steering/project-profile.md" || fail "profile not seeded"

fi; if sect 5d "antigravity detected from project files"; then
A="$TMP/agy"; mkdir -p "$A/.agents/rules"; gitq -C "$A" init
"$KIT/install.sh" "$A" --detect | grep -q "agents: antigravity" || fail "antigravity not detected"

fi
