# track.py and provenance.py
if sect 32 "track.py: status label and board column in one call, audit, fake gh"; then
TK="$KIT/kit/scripts/track.py"; G="$TMP/fakegh"; mkdir -p "$G/bin" "$G/d"
cat > "$G/bin/gh" <<'SH'
#!/bin/sh
# Fake gh: logs each call's argv on one line in $GH_LOG, answers reads from canned JSON in $GH_DIR; writes print nothing.
printf '%s\n' "$*" >> "$GH_LOG"
case "$1 $2" in
  "pr view") cat "$GH_DIR/pr-$3.json";;
  "issue view") cat "$GH_DIR/issue-$3.json";;
  "issue list") cat "$GH_DIR/issues.json";;
  "label list") cat "$GH_DIR/labels.json";;
  "project field-list") cat "$GH_DIR/fields.json";;
  "project view") echo '{"id":"PVT_p","number":6}';;
  "project item-list") cat "$GH_DIR/items.json";;
  "project item-add") echo '{"id":"PVTI_new"}';;
  "issue edit") echo "https://github.com/o/r/issues/$3";;  # the real gh prints the URL, not JSON
  "project item-edit") ;;
  *) echo "fake gh: unexpected call: $*" >&2; exit 1;;
esac
SH
chmod +x "$G/bin/gh"; _p=$PATH; export PATH="$G/bin:$PATH" GH_DIR="$G/d" GH_LOG="$G/log"
python3 - "$G/d" <<'PY'
import json, sys
d = sys.argv[1]
u = lambda n, r="o/r": "https://github.com/%s/issues/%d" % (r, n)
w = lambda name, v: open("%s/%s" % (d, name), "w").write(json.dumps(v))
lab = lambda *n: [{"name": x} for x in n]
opts = {"Backlog": "o_back", "In progress": "o_prog", "In review": "o_rev", "Waiting on Nikos": "o_wait", "Blocked": "o_block", "Done": "o_done"}
w("fields.json", {"fields": [{"id": "F_t", "name": "Title", "type": "ProjectV2Field"}, {"id": "F_s", "name": "Status",
  "type": "ProjectV2SingleSelectField", "options": [{"id": i, "name": n} for n, i in opts.items()]}]})
# 1 agrees; 2 column In progress, no label; 3 off the board; 4 closed, not Done; 5 Blocked by a closed issue; 6 closed, Done;
# 7 blocked by an open and a closed one (named in a comment); 8 a project's own status label beside ours; 9 natively blocked
# by closed #6 while its text names open #1; 10 text only: another repo's #1, "not blocked by #1", unknown #99999;
# 11 natively blocked by open #1 while its text names closed #6; 12 closed, Done, still labelled
issues = [(1, "OPEN", lab("status: in progress", "bug"), "In progress"), (2, "OPEN", [], "In progress"), (3, "OPEN", [], None),
          (4, "CLOSED", [], "In review"), (5, "OPEN", lab("status: blocked"), "Blocked"), (6, "CLOSED", [], "Done"),
          (7, "OPEN", lab("status: blocked"), "Blocked"), (8, "OPEN", lab("status: needs triage", "status: in review"), "In review"),
          (9, "OPEN", lab("status: blocked"), "Blocked"), (10, "OPEN", lab("status: blocked"), "Blocked"),
          (11, "OPEN", lab("status: blocked"), "Blocked"), (12, "CLOSED", lab("status: in review"), "Done")]
w("issues.json", [{"number": n, "state": s, "labels": l, "url": u(n)} for n, s, l, _ in issues])
body = {5: "Blocked by #6.", 9: "Blocked by #1.", 10: "Blocked by other/repo#1.\nNot blocked by #1 any more.\nblocked by #99999", 11: "Blocked by #6."}
native = {9: [(6, "CLOSED")], 11: [(1, "OPEN")]}
for n, s, l, _ in issues:
    nodes = [{"number": b, "state": bs, "url": u(b)} for b, bs in native.get(n, [])]
    w("issue-%d.json" % n, {"number": n, "state": s, "labels": l, "url": u(n), "body": body.get(n, "Waits."),
                            "comments": [{"body": "Blocked by #1 and #6"}] if n == 7 else [],
                            "blockedBy": {"nodes": nodes, "totalCount": len(nodes)}})
w("labels.json", lab("bug", "status: in progress", "status: in review", "status: waiting on maintainer", "status: blocked"))
items = [{"id": "PVTI_%d" % n, "status": c, "content": {"number": n, "type": "Issue", "url": u(n)}} for n, _, _, c in issues if c]
items.append({"id": "PVTI_x", "status": "In progress", "content": {"number": 3, "type": "Issue", "url": u(3, "o/other")}})
w("items.json", {"items": items, "totalCount": len(items)})
PY
tk() { rc=0; : > "$GH_LOG"; out=$(python3 -I "$TK" --owner o --project 6 "$@" 2>&1) || rc=$?; }
writes() { grep -E '^(issue edit|project item-(edit|add))' "$GH_LOG" || :; }
# status | column option | label edit on issue 1 (labels "status: in progress" and "bug"), empty for none
while IFS='|' read -r st opt edit; do
  tk 1 "$st"; [ "$rc" = 0 ] || fail "32: track 1 $st (rc=$rc): $out"
  grep -qxF "project item-edit --id PVTI_1 --project-id PVT_p --field-id F_s --single-select-option-id $opt" "$GH_LOG" || fail "32: $st sets column $opt: $(cat "$GH_LOG")"
  if [ -n "$edit" ]; then [ "$(grep '^issue edit' "$GH_LOG")" = "issue edit 1 $edit" ] || fail "32: $st label edit, want '$edit': $(cat "$GH_LOG")"
  else ! grep -q '^issue edit' "$GH_LOG" || fail "32: $st needs no label edit: $(cat "$GH_LOG")"; fi
done <<'EOF'
backlog|o_back|--remove-label status: in progress
progress|o_prog|
review|o_rev|--add-label status: in review --remove-label status: in progress
waiting|o_wait|--add-label status: waiting on maintainer --remove-label status: in progress
blocked|o_block|--add-label status: blocked --remove-label status: in progress
done|o_done|--remove-label status: in progress
EOF
tk 3 progress; [ "$rc" = 0 ] && grep -qxF 'project item-add 6 --owner o --url https://github.com/o/r/issues/3 --format json' "$GH_LOG" \
  && grep -qxF 'project item-edit --id PVTI_new --project-id PVT_p --field-id F_s --single-select-option-id o_prog' "$GH_LOG" \
  || fail "32: an issue off the board is added, then moved (not the other repo's #3) (rc=$rc): $(cat "$GH_LOG")"
tk --dry-run 2 review; [ "$rc" = 0 ] && [ -z "$(writes)" ] && printf '%s\n' "$out" | grep -qF 'gh project item-edit --id PVTI_2 --project-id PVT_p --field-id F_s --single-select-option-id o_rev' \
  && printf '%s\n' "$out" | grep -qF "gh issue edit 2 --add-label 'status: in review'" || fail "32: --dry-run prints the writes and runs none (rc=$rc): $out / $(writes)"
printf '{"queue": {"owner": "o", "project": 6}}' > "$G/cfg.json"; : > "$GH_LOG"
python3 -I "$TK" --config "$G/cfg.json" 2 waiting >/dev/null 2>&1 && grep -qF 'item-edit --id PVTI_2 --project-id PVT_p --field-id F_s --single-select-option-id o_wait' "$GH_LOG" \
  || fail "32: owner and project from the config's queue key: $(cat "$GH_LOG")"
tk 8 progress; [ "$rc" = 0 ] && [ "$(grep '^issue edit' "$GH_LOG")" = "issue edit 8 --add-label status: in progress --remove-label status: in review" ] \
  || fail "32: a move keeps a project's own status: label (rc=$rc): $(cat "$GH_LOG")"
cp "$G/d/labels.json" "$G/labels.keep"; python3 -c 'import json; print(json.dumps([{"name": "bug"}, {"name": "status: in review"}]))' > "$G/d/labels.json"
tk 1 review; [ "$rc" = 2 ] && [ -z "$(writes)" ] && printf '%s\n' "$out" | grep -qF "gh label create 'status: blocked'" \
  || fail "32: a repo without the status labels wants exit 2, no write and the gh label create lines (rc=$rc): $out / $(writes)"
mv "$G/labels.keep" "$G/d/labels.json"
for bad in "1 shipped" "0 done" "x done" "1"; do tk $bad; [ "$rc" = 2 ] && [ -z "$(writes)" ] || fail "32: '$bad' wants exit 2 and no write (rc=$rc): $out"; done
: > "$GH_LOG"; rc=0; python3 -I "$TK" --config "$G/none.json" 1 done >/dev/null 2>&1 || rc=$?; [ "$rc" = 2 ] && [ ! -s "$GH_LOG" ] || fail "32: no owner or project wants exit 2 before any gh call (rc=$rc)"
rc=0; python3 -I "$TK" --owner -x --project 6 1 done >/dev/null 2>&1 || rc=$?; [ "$rc" = 2 ] || fail "32: an owner that is an option wants exit 2 (rc=$rc)"
tk --audit; [ "$rc" = 1 ] && [ -z "$(writes)" ] || fail "32: an audit with mismatches wants exit 1 and no write (rc=$rc): $out"
[ "$(printf '%s\n' "$out" | grep -c '^#')" = 7 ] && printf '%s\n' "$out" | grep -q '^#2 .*In progress' && printf '%s\n' "$out" | grep -q '^#3 .*not on the board' \
  && printf '%s\n' "$out" | grep -q '^#4 .*closed' && printf '%s\n' "$out" | grep -q '^#5 .*#6' && printf '%s\n' "$out" | grep -q '^#9 .*closed: #6$' \
  && printf '%s\n' "$out" | grep -q '^#10 .*closed: #99999 (unknown)$' && printf '%s\n' "$out" | grep -q '^#12 closed, but labelled status: in review' \
  || fail "32: audit names #2, #3, #4, #5, #9, #10 and #12 only: $out"
python3 -c 'import json, sys; p = sys.argv[1]; json.dump([i for i in json.load(open(p)) if i["number"] in (1, 6, 7, 8, 11)], open(p, "w"))' "$G/d/issues.json"
tk --audit; [ "$rc" = 0 ] || fail "32: a clean audit wants exit 0 (rc=$rc): $out"
PATH=$_p; unset GH_DIR GH_LOG
fi; if sect 33 "provenance.py: the PR body's Gates and Review blocks agree with git at the head, or only clean merges of the base follow (fake gh)"; then
PV="$KIT/kit/scripts/provenance.py"; S="$TMP/prov"; _p=$PATH; export PATH="$G/bin:$PATH" GH_DIR="$G/d" GH_LOG="$G/log"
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
fi
