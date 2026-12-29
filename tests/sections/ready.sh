# ready.py, and tiers end to end in an installed repo
if sect 11b "ready.py: Gates block vs the base's table and the head commit; no command run; --json; usage errors"; then
R="$TMP/t11b"; mkdir -p "$R/.specs/steering" "$R/src" "$R/.specs/kit"; gitq -C "$R" init; cp -R "$KIT/kit/scripts" "$R/.specs/kit/scripts"
printf '# Rules\n\n| # | Gate | Command |\n|---|---|---|\n| G1 | Lint | `echo a` |\n| G2 | Tests | `echo b` |\n' > "$R/.specs/steering/spec-rules.md"
echo a > "$R/src/a.txt"; gitq -C "$R" add -A; gitq -C "$R" commit -m base; RB=$(git -C "$R" rev-parse HEAD)
echo b > "$R/src/a.txt"; gitq -C "$R" add -A; gitq -C "$R" commit -m head; RH=$(git -C "$R" rev-parse --short HEAD)
rd() { python3 "$R/.specs/kit/scripts/ready.py" --specs "$R/.specs" --range "$RB..HEAD" "$@" 2>&1; }
RV() { printf '### Review\n- implementer: claude-sonnet-5-5\n- reviewer: gpt-5-1 (deep)\n- rules: %s\n- rounds: 1\n| Severity | Location | Evidence | Trigger | Consequence | Fix |\n|---|---|---|---|---|---|\n%b\n' "$(echo "$RB" | cut -c1-7)" "$1"; }
blk() { printf 'Body text\n\n### Gates\n%b\n- commit: %s\n- verdict: %s\n\n%s\nafter\n' "$1" "$2" "$3" "$(RV '| advisory | a.txt:1 | | | | follow-up |')"; }
OK='- G1 Lint: pass (a)\n- G2 Tests: pass (b)'
blk "$OK" "$RH" "ready (2 passed)" > "$R/pr.md"
out=$(rd --pr "$R/pr.md") && echo "$out" | grep -q "^### Readiness" && echo "$out" | grep -q "gates: 2/2 pass at $RH" && echo "$out" | grep -q "verdict: ready" && echo "$out" | grep -q "tier: human" || fail "11b: ready block: $out"
out=$(blk "$OK" "$RH" "ready (2 passed)" | rd) || fail "11b: stdin PR text: $out"
nr() { rc=0; out=$(printf '%s' "$2" | rd) || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "verdict: not ready" && echo "$out" | grep -q "$3" || fail "11b: $1 (exit $rc, want 1 and '$3'): $out"; }
nr "missing lane" "$(blk '- G1 Lint: pass (a)' "$RH" 'ready (1 passed)')" "G2 Tests"
nr "not-run lane" "$(blk '- G1 Lint: pass (a)\n- G2 Tests: not run' "$RH" 'ready (1 passed)')" "G2 Tests"
nr "failed lane" "$(blk '- G1 Lint: pass (a)\n- G2 Tests: FAIL (exit 1)' "$RH" 'not ready (1 failed, 0 not run)')" "G2 Tests"
nr "stale commit" "$(blk "$OK" "$(git -C "$R" rev-parse --short "$RB")" 'ready (2 passed)')" "commit"
nr "dirty commit" "$(blk "$OK" "$RH+dirty" 'ready (2 passed)')" "dirty"
nr "no verdict ready" "$(blk "$OK" "$RH" 'not ready (1 failed, 0 not run)')" "verdict"
nr "no Gates block" "just prose" "Gates"
nr "forged extra row" "$(blk '- G1 Lint: pass (a)\n- G2 Tests: FAIL (exit 1)\n- G2 Tests: pass (b)\n- G9 Forged: pass (x)' "$RH" 'ready (3 passed)')" "G2 Tests"
out=$(blk "$OK"'\n- G9 Forged: pass (x)' "$RH" 'ready (3 passed)' | rd) && echo "$out" | grep -q "G9 Forged" || fail "11b: extra row not reported: $out"
js=$(blk "$OK" "$RH" "ready (2 passed)" | rd --json) && printf '%s' "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["verdict"]=="ready" and d["gates"]["passed"]==2 and d["gates"]["total"]==2 and d["gates"]["commit"] and d["tier"]["tier"]=="human" and d["warnings"]==[] and "review" in d and "verification" in d, d' || fail "11b: --json shape: $js"
# a PR that edits the table is checked against the base's table; text never runs: a gate-looking command stays inert
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | Lint | `touch pwned` |\n' > "$R/.specs/steering/spec-rules.md"; gitq -C "$R" add -A; gitq -C "$R" commit -m edit; RH=$(git -C "$R" rev-parse --short HEAD)
nr "head table instead of base" "$(blk '- G1 Lint: pass (a)' "$RH" 'ready (1 passed)')" "G2 Tests"
[ ! -e "$R/pwned" ] || fail "11b: ready.py ran a command"
nr "gate removed at the head, honest block" "$(blk "$OK" "$RH" 'ready (2 passed)')" "Gates table changed in this change"
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | Lint | `echo lint ok` |\n| G2 | Tests | `echo b` |\n' > "$R/.specs/steering/spec-rules.md"; gitq -C "$R" add -A; gitq -C "$R" commit -m cmd; RH=$(git -C "$R" rev-parse --short HEAD)
nr "gate command changed at the head, honest block" "$(blk "$OK" "$RH" 'ready (2 passed)')" "Gates table changed in this change"
printf '| # | Gate | Command |\n|---|---|---|\n| G0 | Format | `echo fmt` |\n| G1 | Lint | `echo a` |\n| G2 | Tests | `echo b` |\n' > "$R/.specs/steering/spec-rules.md"; gitq -C "$R" add -A; gitq -C "$R" commit -m prepend; RH=$(git -C "$R" rev-parse --short HEAD)
nr "gate prepended at the head, base rows unchanged" "$(blk "$OK\n- G0 Format: pass (fmt)" "$RH" 'ready (3 passed)')" "Gates table changed in this change"
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | Lint | `true` |\n| G1 | Lint | `echo a` |\n| G2 | Tests | `echo b` |\n' > "$R/.specs/steering/spec-rules.md"; gitq -C "$R" add -A; gitq -C "$R" commit -m dup; RH=$(git -C "$R" rev-parse --short HEAD)
nr "duplicate label at the head" "$(blk "$OK" "$RH" 'ready (2 passed)')" "Gates table changed in this change"
printf '# Rules\n\n| # | Gate | Command |\n|---|---|---|\n| G1 | Lint | `echo a` |\n| G2 | Tests | `echo b` |\n' > "$R/.specs/steering/spec-rules.md"; gitq -C "$R" add -A; gitq -C "$R" commit -m restore; RH=$(git -C "$R" rev-parse --short HEAD)
nr "tree changed during gates" "$(blk "$OK\n- tree changed during gates" "$RH" 'ready (2 passed)')" "gates changed the tree"
nr "FAIL with a negative exit" "$(blk '- G1 Lint: pass (a)\n- G2 Tests: FAIL (exit -9)' "$RH" 'not ready (1 failed, 0 not run)')" "G2 Tests' is FAIL"
# staged mode: block commit must be HEAD, +dirty allowed
echo s > "$R/src/s.txt"; gitq -C "$R" add -A; H=$(git -C "$R" rev-parse --short HEAD)
{ printf '### Gates\n- G1 Lint: pass (a)\n- G2 Tests: pass (b)\n- commit: %s+dirty\n- verdict: ready (2 passed)\n' "$H"; printf '### Review\n- implementer: claude-sonnet-5-5\n- reviewer: gpt-5-1 (deep)\n- rules: %s\n'"$VT" "$H"; } | python3 "$R/.specs/kit/scripts/ready.py" --specs "$R/.specs" >/dev/null 2>&1; rc=$?
[ "$rc" = 0 ] || fail "11b: staged mode with +dirty exits $rc, want 0"
for a in "--bogus" "--range" "--range nodots" "--pr" "--pr $R/nosuch.md"; do
  rc=0; python3 "$R/.specs/kit/scripts/ready.py" --specs "$R/.specs" $a </dev/null >/dev/null 2>&1 || rc=$?; [ "$rc" = 2 ] || fail "11b: 'ready.py $a' exits $rc, want 2"
done
rc=0; python3 "$R/.specs/kit/scripts/ready.py" --specs "$R/.specs" --range nosuch..HEAD </dev/null >/dev/null || rc=$?; [ "$rc" = 2 ] || fail "11b: unresolvable range exits $rc, want 2"
printf '{bad' > "$R/.specs/spec-kit.json"; rc=0; blk "$OK" "$RH" 'ready (2 passed)' | rd >/dev/null || rc=$?; rm "$R/.specs/spec-kit.json"; [ "$rc" = 2 ] || fail "11b: --range with a bad spec-kit.json exits $rc, want 2"

fi; if sect 11c "ready.py: ### Review block: model ids, families, rules at the base, blocker form, --json review"; then
rv() { blk "$OK" "$RH" "ready (1 passed)" | sed '/^### Review/,$d'; RV "$1"; }
RO=$(rv '| advisory | a.txt:1 | | | | follow-up: tasks.md task 9 |'); out=$(printf '%s' "$RO" | rd) && echo "$out" | grep -q "verdict: ready" || fail "11c: valid review: $out"
nr "no review block" "$(blk "$OK" "$RH" 'ready (1 passed)' | sed '/^### Review/,$d')" "Review"
nr "missing reviewer id" "$(printf '%s' "$RO" | sed 's/^- reviewer: .*/- reviewer: /')" "reviewer"
nr "rules not the base" "$(printf '%s' "$RO" | sed "s/^- rules: .*/- rules: $RH/")" "rules"
out=$(printf '%s' "$RO" | sed 's/gpt-5-1/claude-opus-5-5/' | rd) && echo "$out" | grep -q "warning: .*family" || fail "11c: same family is a warning only: $out"
for rf in claude_opus_5_5 opus-5-5 anthropic:claude-opus; do
  out=$(printf '%s' "$RO" | sed "s/gpt-5-1/$rf/" | rd) && echo "$out" | grep -q "warning: .*family" || fail "11c: $rf is the implementer's family: $out"
done
nr "repeated implementer line" "$(printf '%s' "$RO" | sed 's/^- implementer: .*/&\n&/')" "review implementer repeated: one line per Review block"
nr "repeated rules line" "$(printf '%s' "$RO" | sed 's/^- rules: .*/&\n&/')" "review rules repeated"
BL='| blocker | src/a.c:42 | "if (t > 0)" | total 0 | ships free | >= 0 |'
nr "open blocker" "$(rv "$BL")" "blocker at src/a.c:42"
out=$(rv '| blocker | src/a.c:42 | | total 0 | ships free | x |' | rd) && echo "$out" | grep -q "advisory (no evidence)" || fail "11c: blocker without evidence is advisory: $out"
nr "blocker with an unreadable location" "$(rv '| blocker | nowhere | "q" | t | c | x |')" "blocker location unreadable: nowhere"
nr "blocker with a list location" "$(rv '| blocker | src/a.c:1,7 | "q" | t | c | x |')" "blocker location unreadable: src/a.c:1,7"
out=$(rv '| blocker | | "q" | t | c | x |' | rd) && echo "$out" | grep -q "advisory (no location)" || fail "11c: blocker without a location is advisory: $out"
js=$(rv "$BL" | rd --json) || true; printf '%s' "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); r=d["review"]; assert d["verdict"]=="not ready" and r["implementer"]=="claude-sonnet-5-5" and r["reviewer"]=="gpt-5-1" and r["same_family"] is False and len(r["blockers"])==1 and r["advisories"]==[] and r["problems"], d' || fail "11c: --json review shape: $js"
# a verdict row outside the table is never lost: list, quote, indent, no leading pipe or a prefixed severity (#211)
python3 -I -c 'import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1]); import ready
T = ("### Review\n- implementer: m-a\n- reviewer: n-b\n- rules: abc1234\n| Severity | Location | Evidence | Trigger | Consequence | Fix |\n"
     "|---|---|---|---|---|---|\n| advisory | a.txt:1 | \"a \\| b\" | | | f |\n")
ok = ready.check_review(T, "abc1234")
assert ok["problems"] == [] and ok["advisories"] == ["a.txt:1"], ok
B = "| blocker | src/a.c:42 | \"q\" | t | c | x |"
for s in ["1. " + B, "- " + B, "> " + B, "  " + B, B[2:], B.replace("| blocker", "| P1 blocker")]:
    assert ready.check_review(T + s + "\n", "abc1234")["problems"], s
assert ready.check_review(T + "Grepped for `foo|bar`: only a.txt:1 (advisory above).\n", "abc1234")["problems"] == []  # a quoted pattern (#931)
for s in [B.replace("blocker", "`blocker`"), "`" + B + "`", "| `a` | blocker | `b` |"]:
    assert ready.check_review(T + s + "\n", "abc1234")["problems"], s
d = ready.check_review(T + B.replace("blocker", "_blocker_") + "\n", "abc1234")
assert d["blockers"] == ["src/a.c:42"] and "open blocker at src/a.c:42" in d["problems"], d
for h in ["#### Found in round 2\n" + T[T.index("| Severity"):], "#2 is the last round:\n"]:  # only a level 1-3 heading ends the block (#218)
    assert "open blocker at src/a.c:42" in ready.check_review(T + h + B + "\n", "abc1234")["problems"], h
for t in ["", "| Severity |\n", "| Severity | Count |\n"]:  # no header, or not the six columns
    assert "review has no verdict table" in ready.check_review(T[:T.index("| Severity")] + t, "abc1234")["problems"], t
OUT = "verdict row outside the ### Review block"  # a level 1-3 heading ends the block; a row after it still counts (#232)
for h in ["## Review at fix round 1\n", "# Notes\n", "### Skipped\n"]:
    for row in [B, B.replace("blocker", "_advisory_"), B.replace("blocker", "**Blocker**"), "- " + B, "> " + B, "1. " + B, "  - > " + B]:
        assert OUT in ready.check_review(T + h + row + "\n", "abc1234")["problems"], (h, row)
G = "### Gates\n- G1 Lint: pass (x)\n- commit: abc1234\n- verdict: ready (1 passed)\n\n"
TO = "## Trade-offs\n| Option | Pro |\n|---|---|\n| fix | removes the blocker |\n| Do nothing | advisory only |\n"
for tail in ["\n" + TO, "\n### Skipped\n- the blocker | advisory split\n"]:  # first cell only: a severity named elsewhere is fine
    assert ready.check_review(G + T + tail, "abc1234")["problems"] == [], tail
assert ready.check_review(TO + G + T, "abc1234")["problems"] == []
# visible(): a fence closes only on a run of its own character, at least as long, with no info string (#232)
R = "| blocker | src/b.c:9 | \"q\" | t | c | x |"
for fenced, seen in [("````\n```\n| advisory | h.c:1 | | | | f |\n```\n| advisory | h.c:2 | | | | f |\n````\n", ""),
                     ("```\n```python\nX\n```\n", ""), ("```\nX\n`````\n", ""), ("~~~\n```\nX\n~~~~\n", ""),
                     ("```x```\n", "```x```\n"), ("````\nX\n```\n", None), ("   ```\nX\n```\n", ""),
                     ("    ```\n", "    ```\n"), ("\t```\n", "\t```\n")]:  # 4+ spaces or a tab: indented code, not a fence
    v = ready.visible(fenced + R + "\n")
    assert v == (seen + R if seen is not None else ""), (fenced, v)
d = ready.check_review(ready.visible(T + "````\n```\n" + B.replace("42", "1") + "\n```\n````\n" + R + "\n"), "abc1234")
assert d["blockers"] == ["src/b.c:9"], d
for ind in ["    ", "\t"]:
    assert "open blocker at src/b.c:9" in ready.check_review(ready.visible(T + ind + "```\n" + R + "\n"), "abc1234")["problems"], ind' "$KIT/kit/scripts" \
  || fail "11c: ready.check_review must fail closed on a verdict row outside the table, a sub-heading in the block or no table"

fi; if sect 11d "ready.py: ### Verification lines: REQ defined, path at the head, URL declared not fetched, --json verification"; then
mkdir -p "$R/.specs/features/f" "$R/docs"; printf '### [REQ-F-01] x\n' > "$R/.specs/features/f/requirements.md"; echo png > "$R/docs/a.png"; ln -s /etc/hosts "$R/docs/link.png"
gitq -C "$R" add -A; gitq -C "$R" commit -m art; RH=$(git -C "$R" rev-parse --short HEAD)
vb() { blk "$OK" "$RH" "ready (2 passed)" | sed '/^### Review/,$d'; RV '| advisory | a.txt:1 | | | | f |'; printf '\n### Verification\n%b\n' "$1"; }
out=$(vb '- [REQ-F-01] docs/a.png: shows it\n- [REQ-F-01] https://ci.example/r/1.mp4: video' | rd) && echo "$out" | grep -q "https://ci.example/r/1.mp4: declared, not fetched" && echo "$out" | grep -q "docs/a.png: ok" || fail "11d: valid lines: $out"
nr "unknown REQ" "$(vb '- [REQ-F-99] docs/a.png: x')" "REQ-F-99"
nr "missing path" "$(vb '- [REQ-F-01] docs/none.png: x')" "missing at the head"
nr "path with .." "$(vb '- [REQ-F-01] ../etc/hosts: x')" "outside the repository"
nr "absolute path" "$(vb '- [REQ-F-01] /etc/hosts: x')" "outside the repository"
nr "symlink out" "$(vb '- [REQ-F-01] docs/link.png: x')" "symlink or not a file"
nr "malformed line" "$(vb '- REQ-F-01 docs/a.png')" "verification line"
out=$(vb '- [REQ-F-01] ./docs/a.png: x' | rd) && echo "$out" | grep -q "./docs/a.png: ok" || fail "11d: ./ path to a real file: $out"
for t in docs docs/ .; do nr "directory target $t" "$(vb "- [REQ-F-01] $t: x")" "not a file"; done
js=$(vb '- [REQ-F-01] docs/a.png: s' | rd --json) && printf '%s' "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["verification"]=={"lines":[{"req":"REQ-F-01","target":"docs/a.png","status":"ok"}],"problems":[]}, d' || fail "11d: --json verification shape: $js"
js=$(blk "$OK" "$RH" "ready (2 passed)" | rd --json) && printf '%s' "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["verdict"]=="ready" and d["verification"]["lines"]==[], d' || fail "11d: no block is ready: $js"
echo g > "$R/docs/αβγ-é.png"; gitq -C "$R" add -A; gitq -C "$R" commit -m greek; GH=$(git -C "$R" rev-parse --short HEAD)
GN="docs/αβγ-é.png"; RH=$GH; out=$(vb "- [REQ-F-01] $GN: x" | rd) && echo "$out" | grep -q "$GN: ok" || fail "11d: non-ASCII path: $out"

fi; if sect 11e "ready.py: head gate commands, staged base and stale block, blocker forms, tiers, ids, hidden blocks, no __pycache__"; then
rv() { blk "$OK" "$RH" "ready (1 passed)" | sed '/^### Review/,$d'; RV "$1"; }
for loc in 'src/a.c:42–45' 'src/a.c:42-45' 'src/a.c:42:7' '`src/a.c:42`' 'src/a.c#L42' 'src/a.c#L42-L45'; do
  nr "blocker location $loc" "$(rv "| blocker | $loc | \"q\" | t | c | x |")" "open blocker"
done
RO=$(rv '| advisory | a.txt:1 | | | | f |')
out=$(printf '%s' "$RO" | sed 's/(deep)/(standard)/' | rd) && echo "$out" | grep -q "reviewer tier below the label's reviewer" || fail "11e: reviewer tier below the label is not warned: $out"
for id in anthropic/claude-opus-5-5 us.anthropic.claude-opus-5-5-v1:0 bedrock/claude-opus-5-5 bedrock/anthropic.claude-opus-5-5; do
  out=$(printf '%s' "$RO" | sed "s|gpt-5-1|$id|" | rd) && echo "$out" | grep -q "warning: .*family" || fail "11e: provider-prefixed id $id not compared by family: $out"
done
GOOD=$(blk "$OK" "$RH" "ready (2 passed)")
out=$(printf '%s\n<!--\n### Gates\n- G1 Lint: pass (x)\n-->\n```\n### Gates\n- G1 Lint: pass (y)\n```\n' "$GOOD" | rd) || fail "11e: a Gates block in a comment or fence is counted: $out"
nr "Gates block only in a comment" "$(printf 'x\n<!--\n%s\n-->\n' "$GOOD")" "exactly one ### Gates"
# staged mode: base = merge-base with merged_ref, head = index
S2="$TMP/t11e"; mkdir -p "$S2/.specs/steering" "$S2/.specs/features/f" "$S2/docs" "$S2/src" "$S2/.specs/kit"; gitq -C "$S2" init; cp -R "$KIT/kit/scripts" "$S2/.specs/kit/scripts"
printf '{"merged_ref": "main"}' > "$S2/.specs/spec-kit.json"; printf '### [REQ-F-01] x\n' > "$S2/.specs/features/f/requirements.md"; echo p > "$S2/docs/a.png"
printf '# Rules\n\n| # | Gate | Command |\n|---|---|---|\n| G1 | Lint | `echo a` |\n| G2 | Tests | `echo b` |\n' > "$S2/.specs/steering/spec-rules.md"
echo a > "$S2/src/a.txt"; gitq -C "$S2" add -A; gitq -C "$S2" commit -m base; MB=$(git -C "$S2" rev-parse --short HEAD); gitq -C "$S2" checkout -b work
sr() { python3 "$S2/.specs/kit/scripts/ready.py" --specs "$S2/.specs" 2>&1; }
sg() { printf '### Gates\n- G1 Lint: pass (a)\n%b- commit: %s\n- verdict: ready (%s passed)\n\n### Review\n- implementer: claude-sonnet-5-5\n- reviewer: gpt-5-1 (deep)\n- rules: %s\n'"$VT"'%s' "$2" "$1" "$3" "$MB" "${4:-}"; }
snr() { rc=0; out=$(printf '%s' "$2" | sr) || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "$3" || fail "11e: staged $1 (exit $rc, want 1 and '$3'): $out"; }
echo s > "$S2/src/s.txt"; gitq -C "$S2" add -A; W=$(git -C "$S2" rev-parse --short HEAD)
G2='- G2 Tests: pass (b)\n'
snr "clean-HEAD block with staged files" "$(sg "$W" "$G2" 2)" "staged"
out=$(sg "$W+dirty" "$G2" 2 | sr) || fail "11e: staged +dirty block should be ready: $out"
snr "directory target in the index" "$(sg "$W+dirty" "$G2" 2; printf '\n### Verification\n- [REQ-F-01] docs: x\n')" "not a file"
GN="docs/αβγ-é.png"; mkdir -p "$S2/docs"; echo g > "$S2/$GN"; gitq -C "$S2" add -A
out=$({ sg "$W+dirty" "$G2" 2; printf '\n### Verification\n- [REQ-F-01] %s: x\n' "$GN"; } | sr) && echo "$out" | grep -q "$GN: ok" || fail "11e: staged: $out"
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | Lint | `echo a` |\n' > "$S2/.specs/steering/spec-rules.md"; gitq -C "$S2" add -A; gitq -C "$S2" commit -m drop-g2; W=$(git -C "$S2" rev-parse --short HEAD)
snr "worker-committed gate removal, block lists both" "$(sg "$W+dirty" "$G2" 2)" "Gates table changed in this change"
snr "worker-committed gate removal, block lists one" "$(sg "$W+dirty" "" 1)" "G2 Tests"
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | Lint | `echo ok` |\n| G2 | Tests | `echo b` |\n' > "$S2/.specs/steering/spec-rules.md"; gitq -C "$S2" add -A; gitq -C "$S2" commit -m cmd; W=$(git -C "$S2" rev-parse --short HEAD)
snr "worker-committed command change" "$(sg "$W+dirty" "$G2" 2)" "Gates table changed in this change"
python3 "$S2/.specs/kit/scripts/spec_lint.py" --specs "$S2/.specs" >/dev/null 2>&1 || true
python3 "$S2/.specs/kit/scripts/tiers.py" --specs "$S2/.specs" >/dev/null 2>&1 || true
[ -z "$(find "$S2/.specs/kit/scripts" "$R/.specs/kit/scripts" -name __pycache__)" ] || fail "11e: a kit script left a __pycache__ in the installed kit"

fi; if sect 14 "end to end: the acme Tiers table in an installed repo labels real paths, and ready.py gives the verdict"; then
E="$TMP/t14"; mkdir -p "$E"; gitq -C "$E" init; "$KIT/install.sh" "$E" >/dev/null
cp "$KIT/examples/acme-shop/.specs/steering/autonomy.md" "$E/.specs/steering/autonomy.md"
python3 "$E/.specs/kit/scripts/tiers.py" --specs "$E/.specs" --check >/dev/null || fail "14: acme Tiers table fails --check"
printf '# Rules\n\n| # | Gate | Command |\n|---|---|---|\n| G1 | Lint | `echo a` |\n' > "$E/.specs/steering/spec-rules.md"
gitq -C "$E" add -A; gitq -C "$E" commit -m base; EB=$(git -C "$E" rev-parse HEAD)
et() { python3 "$E/.specs/kit/scripts/tiers.py" --specs "$E/.specs" --range "$EB..HEAD" 2>&1; }
chg() { git -C "$E" reset -q --hard "$EB"; for f in "$@"; do mkdir -p "$E/$(dirname "$f")"; echo x >> "$E/$f"; done; gitq -C "$E" add -A; gitq -C "$E" commit -m chg; }
chg orders-api/src/test/java/com/acme/shop/orders/order/rest/FooTest.java; et | grep -q "tier: routine" || fail "14: test file not routine: $(et)"
chg orders-api/src/main/java/com/acme/shop/orders/order/OrderService.java; et | grep -q "tier: domain" || fail "14: order source not domain: $(et)"
chg orders-api/src/main/java/com/acme/shop/orders/order/OrderService.java shop-common/src/main/java/com/acme/shop/security/GrpcSecurityFilter.java
et | grep -q "tier: critical" && et | grep -q "GrpcSecurityFilter" || fail "14: GrpcSecurityFilter does not win: $(et)"
EH=$(git -C "$E" rev-parse --short HEAD)
pr() { printf '### Gates\n- G1 Lint: pass (a)\n- commit: %s\n- verdict: ready (1 passed)\n\n### Review\n- implementer: claude-sonnet-5-5\n- reviewer: gpt-5-1 (deep)\n- rules: %s\n'"$VT" "$1" "$(echo "$EB" | cut -c1-7)"; }
out=$(pr "$EH" | python3 "$E/.specs/kit/scripts/ready.py" --specs "$E/.specs" --range "$EB..HEAD" 2>&1) && echo "$out" | grep -q "verdict: ready" && echo "$out" | grep -q "tier: critical" || fail "14: ready verdict: $out"
rc=0; pr "$EB" | python3 "$E/.specs/kit/scripts/ready.py" --specs "$E/.specs" --range "$EB..HEAD" >/dev/null 2>&1 || rc=$?; [ "$rc" = 1 ] || fail "14: stale commit exits $rc, want 1"

fi; if sect 14b "the eight guardrail rows: template undeclared, acme declared; an undeclared row seven turns none into spot"; then
python3 -I - "$KIT/kit/scripts" "$KIT/kit/templates/steering/autonomy.md" "$E/.specs/steering/autonomy.md" <<'PY2' || fail "14b: guardrail rows"
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1])
import tiers
t = tiers.parse_guardrails(open(sys.argv[2]).read()); a = tiers.parse_guardrails(open(sys.argv[3]).read())
assert len(t) == 8 and all(r[4] for r in t), ("template: eight undeclared rows", t)
assert len(a) == 8 and not any(r[4] for r in a), ("acme: eight declared rows", a)
assert "untrusted text" in t[6][0] and "clean clone" in t[7][0], "rows seven and eight"
assert a[6][1].startswith("no such job, checked"), "acme row seven: no such job, dated"
PY2
chg orders-api/src/test/java/com/acme/shop/orders/order/rest/FooTest.java; et | grep -q "human: spot" && et | grep -q "guardrails: 8 declared$" || fail "14b: acme declared rows (no earned evidence in a sandbox) did not give spot: $(et)"
git -C "$E" reset -q --hard "$EB"
python3 - "$E/.specs/steering/autonomy.md" <<'PY2'
import sys; p = sys.argv[1]; s = open(p).read().splitlines(True)
i = next(n for n, l in enumerate(s) if "untrusted text" in l)
s[i] = s[i].split("|")[0] + "|" + s[i].split("|")[1] + "| <CI permissions and the platform's safe-output step> | <YYYY-MM-DD> |\n"
open(p, "w").write("".join(s))
PY2
gitq -C "$E" commit -qam "row seven undeclared"; E7=$(git -C "$E" rev-parse HEAD)
mkdir -p "$E/docs"; echo x >> "$E/docs/x.md"; gitq -C "$E" add -A; gitq -C "$E" commit -qm docs
out=$(python3 "$E/.specs/kit/scripts/tiers.py" --specs "$E/.specs" --range "$E7..HEAD" 2>&1) && echo "$out" | grep -q "tier: routine (reviewer: standard, human: spot)" && echo "$out" | grep -q "guardrails: 1 of 8 undeclared, none → spot" || fail "14b: undeclared row seven did not downgrade none: $out"
out=$(python3 "$E/.specs/kit/scripts/tiers.py" --specs "$E/.specs" --check 2>&1) && echo "$out" | grep -q "autonomy.md:[0-9]*: undeclared (placeholder in Enforced by)" || fail "14b: --check did not list row seven: $out"
# the none recipe binds approve and merge to the checked sha (text only: no live platform here)
RL="$KIT/kit/docs/review-loop.md"
for k in '--match-head-commit' 'commit_id' 'sha=' 'cancel-in-progress: false' 'resource_group'; do grep -qF -e "$k" "$RL" || fail "14b: review-loop.md does not name $k"; done
! grep -F 'GITHUB_TOKEN' "$RL" | grep -vF 'never `GITHUB_TOKEN`' | grep -q . || fail "14b: review-loop.md offers GITHUB_TOKEN"
# the shipped workflow is the recipe as a file: same keys as the prose, every action pinned by sha, a timeout, no push/schedule/workflow_run trigger, and no GITHUB_TOKEN outside comments
AM="$KIT/kit/templates/github/specter-auto-merge.yml"
for k in 'pull_request_target' 'environment:' 'persist-credentials: false' 'commit_id' '--match-head-commit' '--body-file' 'cancel-in-progress: false' '--disable-auto' 'timeout-minutes:'; do grep -qF -e "$k" "$AM" || fail "14b: specter-auto-merge.yml does not name $k"; done
# a failed re-check (the body edited after a pass) revokes: the steps on rc != 0 dismiss the App's approvals and disable auto-merge
awk "/if: steps.check.outputs.rc != '0'/{f=1} f" "$AM" | grep -qF -e 'dismissals' && awk "/if: steps.check.outputs.rc != '0'/{f=1} f" "$AM" | grep -qF -e '--disable-auto' || fail "14b: specter-auto-merge.yml has no failed-check path that dismisses and disables auto-merge"
# a fork PR is a stranger's text: the job runs only for a same-repo head and a trusted author
for k in 'head.repo.full_name' 'author_association'; do grep -E '^[[:space:]]*if:' "$AM" | grep -qF -e "$k" || fail "14b: specter-auto-merge.yml job if: does not name $k"; done
# #376: a final story PR (head <prefix>/<story>/integration) is the maintainer's merge-commit merge: the job never runs for it
grep -E '^[[:space:]]*if:' "$AM" | grep -qF -e "!endsWith(github.event.pull_request.head.ref, '/integration')" \
  || fail "14b: specter-auto-merge.yml job if: does not skip a head ending in /integration"
grep -qF -e '`<prefix>/<story>/integration`' "$RL" || fail "14b: review-loop.md does not say the job skips an integration head"
# v410: any default branch: the job runs for a PR into it, fetches and reads it by the event's name, and names no main
grep -E '^[[:space:]]*if:' "$AM" | grep -qF -e 'github.event.pull_request.base.ref == github.event.repository.default_branch' \
  && ! grep -qE 'heads/main|origin/main|\[main\]' "$AM" || fail "14b: specter-auto-merge.yml must follow the default branch, not main"
! grep -E '^[[:space:]]*(- )?uses:' "$AM" | grep -vE '@[0-9a-f]{40}( |$)' | grep -q . || fail "14b: specter-auto-merge.yml has an action not pinned by sha"
! grep -vE '^[[:space:]]*#' "$AM" | grep -E 'GITHUB_TOKEN|^[[:space:]]*(push|schedule|workflow_run):' | grep -q . || fail "14b: specter-auto-merge.yml uses GITHUB_TOKEN or a push/schedule/workflow_run trigger"
# the lessons ship in the kit: setup.md names the container wrap and the empty-mount note
for k in 'docker run --rm --memory 2g' 'Colima' 'only `$HOME`' 'SECURITY.md'; do grep -qF -e "$k" "$KIT/kit/playbooks/setup.md" || fail "14b: setup.md does not name $k"; done
# an empty mount (gates.sh with no tests/ beside it) refuses with exit 2; needs Docker, which the gates container lacks
if docker info >/dev/null 2>&1; then
  mkdir -p "$TMP/t14m/x"; cp "$KIT/tests/gates.sh" "$TMP/t14m/x/"; git init -q "$TMP/t14m"  # a checkout, dirty: the mount path (#892)
  rc=0; out=$(sh "$TMP/t14m/x/gates.sh" --docker 2>&1) || rc=$?
  [ "$rc" = 2 ] && echo "$out" | grep -qF "gates: /src is empty (does your container runtime share this path?)" || fail "14b: empty mount gave rc=$rc: $out"
else echo "14b: empty-mount row skipped, no Docker reachable"; fi

fi
