# the dogfood sandbox: specter installed in a clone of itself, so the factory can run on it (#225)
if sect 36 "dogfood sandbox.sh: kit installed, native gate rows, G1 clean, plan gets past preconditions"; then
# the gates may run on an exported tree with no .git (gates.sh --docker): clone from a fresh repo of the same files
SRC="$TMP/dogfood-src"; mkdir -p "$SRC" && (cd "$KIT" && tar cf - --exclude=./.git --exclude=./.claude --exclude=target .) | (cd "$SRC" && tar xf -)
gitq -C "$SRC" init && gitq -C "$SRC" add -A && gitq -C "$SRC" commit -qm src
DS="$SRC/tests/live/dogfood/sandbox.sh"; D="$TMP/dogfood"; ds() { rc=0; out=$(sh "$DS" "$@" 2>&1) || rc=$?; }
ds "$D"; [ "$rc" = 0 ] || fail "36: sandbox.sh exit (rc=$rc): $out"
[ -f "$D/.specs/kit/scripts/hygiene.py" ] || fail "36: .specs/kit missing in the clone"
! grep -rqF --exclude-dir=.git "$SRC" "$D" || fail "36: the clone names the kit source path; a public mirror would publish it"
[ -z "$(git -C "$D" remote)" ] || fail "36: the clone must have no remote (a bare push would reach the real repo)"
rows=$(grep '^ *| G[0-9b]* |' "$D/.specs/steering/spec-rules.md")
[ -n "$rows" ] && ! printf '%s\n' "$rows" | grep -q -- '--docker' || fail "36: Gates rows must exist and carry no --docker: $rows"
cmp -s "$KIT/.specs/steering/spec-rules.md" "$SRC/.specs/steering/spec-rules.md" || fail "36: sandbox.sh edited its source tree"
[ -z "$(git -C "$D" status --porcelain)" ] && [ "$(git -C "$D" log --format=%s | grep -c .)" -gt 1 ] \
  || fail "36: want a clean tree with the sandbox commit on top"
rc=0; out=$(cd "$D" && python3 -I .specs/kit/scripts/hygiene.py --specs .specs 2>&1) || rc=$?
[ "$rc" = 0 ] || fail "36: G1 hygiene in the clone (rc=$rc): $out"
rc=0; out=$(cd "$D" && python3 orchestrator/specter_run.py --config "$KIT/orchestrator/config.example.json" plan v090-orchestrator 2>&1) || rc=$?
[ "$rc" = 0 ] && printf '%s\n' "$out" | grep -q '^preconditions: ok' || fail "36: plan must pass its preconditions (rc=$rc): $out"
ds "$D"; [ "$rc" = 2 ] && printf '%s\n' "$out" | grep -q 'already' || fail "36: a second run must refuse (rc=$rc): $out"
ds; [ "$rc" = 2 ] || fail "36: no argument wants exit 2 (rc=$rc): $out"
fi
