# specter installed in itself: .specs/kit links to ../kit, so the factory runs on a plain clone of specter (v310, #727)
if sect 36 "self-hosted kit: .specs/kit links to ../kit, plan passes, hygiene count unchanged, G1 inside a container"; then
# the gates may run on an exported tree with no .git (gates.sh --docker): a fresh repo of the same files
SRC="$TMP/selfhost"; mkdir -p "$SRC" && (cd "$KIT" && tar cf - --exclude=./.git --exclude=./.claude --exclude=target .) | (cd "$SRC" && tar xf -)
gitq -C "$SRC" init && gitq -C "$SRC" add -A && gitq -C "$SRC" commit -qm src
[ -L "$SRC/.specs/kit" ] && [ "$(readlink "$SRC/.specs/kit")" = ../kit ] || fail "36: .specs/kit must be a link to ../kit"
git -C "$SRC" ls-files -s .specs/kit | grep -q '^120000 ' || fail "36: .specs/kit must be committed as a link (mode 120000)"
rc=0; out=$(cd "$SRC" && python3 orchestrator/specter_run.py --config "$KIT/orchestrator/config.example.json" plan v090-orchestrator 2>&1) || rc=$?
[ "$rc" = 0 ] && printf '%s\n' "$out" | grep -q '^preconditions: ok' || fail "36: plan must pass its preconditions (rc=$rc): $out"
hy() { python3 -I "$SRC/kit/scripts/hygiene.py" --specs "$SRC/.specs" 2>&1 | grep -o 'hygiene: [0-9]* file'; }
with=$(hy); mv "$SRC/.specs/kit" "$TMP/selfhost-link"; without=$(hy); mv "$TMP/selfhost-link" "$SRC/.specs/kit"
[ -n "$with" ] && [ "$with" = "$without" ] || fail "36: hygiene must count the same files with and without the link: '$with' vs '$without'"
if [ -f /.dockerenv ]; then  # inside the gate container or the --docker copy: --docker runs bare, as the gate box needs
  rc=0; out=$(cd "$SRC" && sh tests/gates.sh --docker --only G1 2>&1) || rc=$?
  [ "$rc" = 0 ] || fail "36: gates.sh --docker inside a container must run bare (rc=$rc): $out"
fi
fi
