# track.py and provenance.py
if sect 32 "track.py: status label and board column in one call, audit, fake gh"; then
python3 "$KIT/tests/track_test.py" || fail "32: a track.py case failed (FAIL lines above)"
fi; if sect 32a "shots.py: a page showing a local path writes no PNG (tests/shots_privacy_test.py, no browser)"; then
python3 "$KIT/tests/shots_privacy_test.py" || fail "32a: a shots.py local-path guard case failed (FAIL lines above)"
fi; if sect 33 "provenance.py: the PR body's Gates and Review blocks agree with git at the head, or only clean merges of the base follow (fake gh)"; then
PV="$KIT/kit/scripts/provenance.py"; S="$TMP/prov"; G="$TMP/fakegh"; mkdir -p "$G/bin" "$G/d"
printf '#!/bin/sh\n# Fake gh: provenance.py reads only `pr view`, from canned JSON\ncat "$GH_DIR/pr-$3.json"\n' > "$G/bin/gh"; chmod +x "$G/bin/gh"
_p=$PATH; export PATH="$G/bin:$PATH" GH_DIR="$G/d" GH_LOG="$G/log"
sha() { git -C "$S" rev-parse HEAD; }
gitq init -q "$S"; mkdir -p "$S/.specs/steering"; echo a > "$S/a.txt"; echo m > "$S/m.txt"
printf '| # | Gate | Command |\n|---|---|---|\n| G1 | Lint | `true` |\n| G2 | Test | `true` |\n' > "$S/.specs/steering/spec-rules.md"
gitq -C "$S" add -A; gitq -C "$S" commit -m base; B0=$(sha)
gitq -C "$S" checkout -q -b side; echo o > "$S/o.txt"; gitq -C "$S" add o.txt; gitq -C "$S" commit -m side
gitq -C "$S" checkout -q main; gitq -C "$S" checkout -q -b feat; echo a2 > "$S/a.txt"; gitq -C "$S" commit -am feat; A=$(sha)
gitq -C "$S" checkout -q main; echo m2 > "$S/m.txt"; gitq -C "$S" commit -am main2; MAIN=$(sha)  # no origin/main: the base is gh's baseRefOid
gitq -C "$S" checkout -q -b merged "$A"; gitq -C "$S" merge --no-edit main; M=$(sha)
gitq -C "$S" checkout -q -b evil "$A"; gitq -C "$S" merge --no-edit main; echo evil >> "$S/a.txt"; gitq -C "$S" commit -a --amend --no-edit; E=$(sha)
gitq -C "$S" checkout -q -b fix "$A"; echo a3 > "$S/a.txt"; gitq -C "$S" commit -am fix; F=$(sha)
gitq -C "$S" checkout -q -b sidemerge "$A"; gitq -C "$S" merge --no-edit side; X=$(sha)
gitq -C "$S" checkout -q -b conf "$A"; echo mc > "$S/m.txt"; gitq -C "$S" commit -am conf; C=$(sha)
gitq -C "$S" merge --no-edit main 2>/dev/null && fail "33: the conflict fixture must conflict"; echo m3 > "$S/m.txt"; gitq -C "$S" commit -am resolved; R=$(sha)
# main with the reviewed commit merged in, and a head that reaches it only through that merge (first parent: the old base)
gitq -C "$S" checkout -q -b mainA "$MAIN"; gitq -C "$S" merge --no-ff --no-edit "$A"; MA=$(sha)
gitq -C "$S" checkout -q -b viamain "$B0"; gitq -C "$S" merge --no-ff --no-edit "$MA"; V=$(sha)
s7() { printf '%.7s' "$1"; }
# prb <n> <body> <head sha> [<base sha>]: gh's view of PR n, its base main at <base sha> (default the main tip)
prb() { python3 -c 'import json, sys; json.dump({"body": sys.argv[2], "headRefOid": sys.argv[3], "baseRefName": "main", "baseRefOid": sys.argv[4]}, open(sys.argv[1], "w"))' \
  "$G/d/pr-$1.json" "$2" "$3" "${4:-$MAIN}"; }
gb() { printf '### Gates\n- G1 Lint: pass (ok)\n- G2 Test: %s\n- commit: %s\n- verdict: ready (2 passed)\n' "${2:-pass (ok)}" "$(s7 "$1")"; }
rb() { printf '### Review\n- implementer: m-a\n- reviewer: m-b\n- reviewed at: %s\n' "$(s7 "$1")"; }
# pr <n> <reviewed sha> <gated sha> <head sha> [<base sha>]: the kit's Gates and Review blocks, short SHAs as PR bodies carry them
pr() { prb "$1" "$(gb "$3")

$(rb "$2")" "$4" "${5:-}"; }
pv() { rc=0; out=$(cd "$S" && python3 -I "$PV" --specs "$S/.specs" "$@" 2>&1) || rc=$?; }
pr 1 "$A" "$A" "$A"; pv 1; [ "$rc" = 0 ] && printf '%s\n' "$out" | grep -qF -- "--match-head-commit $A" \
  || fail "33: head = reviewed = gated wants exit 0 and the full head for gh pr merge --match-head-commit (rc=$rc): $out"
pr 2 "$A" "$F" "$F"; pv 2; [ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "$(s7 "$F")" || fail "33: an unreviewed fix commit wants exit 1, naming it (rc=$rc): $out"
pr 3 "$A" "$M" "$M"; pv 3; [ "$rc" = 0 ] || fail "33: only a clean merge of main after the review wants exit 0 (rc=$rc): $out"
pr 4 "$A" "$E" "$E"; pv 4; [ "$rc" = 1 ] || fail "33: a merge of main with an extra edit wants exit 1 (rc=$rc): $out"
pr 5 "$A" "$X" "$X"; pv 5; [ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "not in main at $(printf '%.10s' "$MAIN")" || fail "33: a merge of a branch other than main wants exit 1 (rc=$rc): $out"
pr 6 "$A" "$A" "$M"; pv 6; [ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qi gate || fail "33: gates not re-run at the head want exit 1 (rc=$rc): $out"
pr 7 "$F" "$A" "$A"; pv 7; [ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "does not contain" || fail "33: a head that dropped the reviewed commit wants exit 1 (rc=$rc): $out"
prb 8 "$(gb "$A")" "$A"; pv 8; [ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qi "reviewed at" || fail "33: no reviewed at item wants exit 1, naming it (rc=$rc): $out"
pr 9 deadbee "$A" "$A"; pv 9; [ "$rc" = 2 ] || fail "33: a reviewed SHA not in this clone wants exit 2 (rc=$rc): $out"
pr 10 "$C" "$R" "$R"; pv 10; [ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "conflict" || fail "33: a merge that resolves a conflict wants exit 1 (rc=$rc): $out"
prb 11 "$(gb "$A" "FAIL (exit 1)")

$(rb "$A")" "$A"; pv 11; [ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "G2 Test" || fail "33: a failed gate at the head wants exit 1, naming it (rc=$rc): $out"
prb 12 "### Gates
- G2 Test: pass (ok)
- commit: $(s7 "$A")
- verdict: ready (1 passed)

$(rb "$A")" "$A"; pv 12; [ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "G1 Lint" || fail "33: a run of some of the gates wants exit 1, naming the missing one (rc=$rc): $out"
prb 13 "Gates re-run by the controller at $(s7 "$A"): rc=0.

$(rb "$A")" "$A"; pv 13; [ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "### Gates" || fail "33: a gate claim in prose wants exit 1 (rc=$rc): $out"
prb 14 "$(gb "$A")

Reviewed at: \`$(s7 "$A")\` by the deep tier." "$A"; pv 14; [ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "reviewed at" \
  || fail "33: an old prose 'Reviewed at' line is no review claim (rc=$rc): $out"
prb 15 "$(gb "$A")

This was not reviewed at $(s7 "$A") yet." "$A"; pv 15; [ "$rc" = 1 ] || fail "33: 'reviewed at' inside a sentence is no claim (rc=$rc): $out"
pr 16 "$A" "$M" "$M" 0123456789abcdef0123456789abcdef01234567; pv 16; [ "$rc" = 2 ] && printf '%s\n' "$out" | grep -qF "git fetch origin main" \
  || fail "33: a base this clone lacks wants exit 2 and a fetch hint (rc=$rc): $out"
pr 17 "$A" "$M" "$M" "$B0"; pv 17; [ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "not in main" || fail "33: a merge of commits past gh's base wants exit 1 (rc=$rc): $out"
prb 18 "$(gb "$A")

### Review
- reviewed at: HEAD" "$A"; pv 18; [ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "is not a sha" || fail "33: a reviewed at item that is not a sha wants exit 1 (rc=$rc): $out"
# ready.py on its own: the reviewed at item is optional, and present it must be a sha (#137 review N3)
python3 -I -c 'import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1]); import ready
ok = ready.check_review("### Review\n- implementer: m-a\n- reviewer: m-b\n- reviewed at: abc1234\n", None)
bad = ready.check_review("### Review\n- implementer: m-a\n- reviewer: m-b\n- reviewed at: HEAD\n", None)
none = ready.check_review("### Review\n- implementer: m-a\n- reviewer: m-b\n", None)
assert ok["reviewed_at"] == "abc1234" and not [p for p in ok["problems"] if "reviewed at" in p], ok
assert any("not a sha" in p for p in bad["problems"]), bad
assert none["reviewed_at"] is None and not [p for p in none["problems"] if "reviewed at" in p], none' "$KIT/kit/scripts" \
  || fail "33: ready.check_review must accept a sha, refuse a non-sha, and allow no reviewed at item"
pv 1 --base-ref HEAD; [ "$rc" = 2 ] || fail "33: --base-ref is gone, the base is gh's (rc=$rc): $out"
pr 19 "$A" "$V" "$V" "$MA"; pv 19; [ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF "merged branch" || fail "33: a head that reaches the reviewed commit only through main wants exit 1 (rc=$rc): $out"
mkdir -p "$G/gitshim"; printf '#!/bin/sh\n[ "$1" = merge-tree ] && exit 0\nexec %s "$@"\n' "$(command -v git)" > "$G/gitshim/git"; chmod +x "$G/gitshim/git"
_q=$PATH; PATH="$G/gitshim:$PATH"; pv 3; PATH=$_q; [ "$rc" = 2 ] || fail "33: empty git merge-tree output is a tool error, exit 2 (rc=$rc): $out"
for bad in 0 x "1 2"; do pv "$bad"; [ "$rc" = 2 ] || fail "33: PR '$bad' wants exit 2 (rc=$rc): $out"; done
PATH=$_p; unset GH_DIR GH_LOG

fi; if sect 33b "pr_body.py: the PR-body check, filler and merge bar (tests/merge_bar_test.py, one line per case)"; then
python3 "$KIT/tests/merge_bar_test.py" || fail "33b: a merge bar case failed (FAIL lines above)"
python3 "$KIT/tests/lib_test.py" || fail "33b: a _lib case failed (FAIL lines above)"
fi; if sect 33c "handover.py: tick, evidence links, hygiene and the body check (tests/handover_test.py, one line per case)"; then
python3 "$KIT/tests/handover_test.py" || fail "33c: a handover case failed (FAIL lines above)"
fi; if sect 33d "main_bar.py: merge the base in, gate it, fill, check, provenance, the tip re-checked (tests/main_bar_test.py)"; then
python3 "$KIT/tests/main_bar_test.py" || fail "33d: a main bar case failed (FAIL lines above)"
fi; if sect 33e "inspection.py: the depth and brief from the label, the scoped re-review, the gates line, advisories (tests/inspection_test.py)"; then
python3 "$KIT/tests/inspection_test.py" || fail "33e: an inspection case failed (FAIL lines above)"
fi; if sect 33f "convene.py: the Board's lens briefs from a question and the card, the call counted from five answers (tests/convene_test.py)"; then
python3 "$KIT/tests/convene_test.py" || fail "33f: a convene case failed (FAIL lines above)"
fi
