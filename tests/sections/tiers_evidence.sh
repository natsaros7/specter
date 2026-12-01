# tiers.py trusting only the base, and the evidence count
if sect 13e "label and ready.py trust only the base: thresholds read at the base, no merged_ref fails closed, --auto-merge is the one exit code for none, a profile outside .specs/steering is guarded, rounds line variants, refs are branches or remotes only (no tag, no ambiguous name, no history holding the change), every warning bars auto-merge"; then
X="$TMP/t13e"; mkdir -p "$X"
xprof() { mkdir -p "$(dirname "$1")"; printf '# Autonomy\n\n## Tiers\n| Tier | Paths | Reviewer | Human |\n|---|---|---|---|\n| routine | `docs/*` | standard | none |\n| domain | `src/*` | standard | spot |\n| critical | `*/security/*` | deep | required |\n\n## Guardrails\n| Guardrail | Enforced by | Verified |\n|---|---|---|\n| Protected branch | branch rule main | 2026-01-02 |\n\n## Evidence\n| Tier | Window (days) | Min merged | Max reverted %% | Max escaped %% | Max human-caught %% |\n|---|---|---|---|---|---|\n| routine | 30 | %s | - | - | - |\n' "$2" > "$1"; }
# xmk <name> <spec-kit.json> <min merged> <profile path from the repo root> <merges on main>: the profile commit, then that many docs merges, trunk at the tip
xmk() { R="$X/$1"; rm -rf "$R"; mkdir -p "$R/.specs/steering" "$R/.specs/kit" "$R/docs" "$R/src"; gitq -C "$R" init; cp -R "$KIT/kit/scripts" "$R/.specs/kit/scripts"
  printf '%s' "$2" > "$R/.specs/spec-kit.json"; xprof "$R/$4" "$3"; echo s > "$R/src/s.txt"
  printf '# Rules\n\n| # | Gate | Command |\n|---|---|---|\n| G1 | Lint | `echo a` |\n' > "$R/.specs/steering/spec-rules.md"
  gitq -C "$R" add -A; gitq -C "$R" commit -m profile
  for i in $(seq 1 "${5:-0}"); do echo "$((UQ=UQ+1))" > "$R/docs/m$i"; gitq -C "$R" add -A; gitq -C "$R" commit -m "m$i"; done; gitq -C "$R" branch -f trunk; }
xdoc() { mkdir -p "$R/docs"; echo "$((UQ=UQ+1))" > "$R/docs/new$1"; gitq -C "$R" add -A; gitq -C "$R" commit -m "new$1"; }
xl() { python3 "$R/.specs/kit/scripts/tiers.py" --specs "$R/.specs" "$@" 2>&1; }
# xrd <reviewer> <extra Review lines> [ready.py flags]: the PR text for trunk...HEAD, checked with ready.py
xrd() { rv=$1; ex=$2; shift 2; printf '### Gates\n- G1 Lint: pass (a)\n- commit: %s\n- verdict: ready (1 passed)\n\n### Review\n- implementer: claude-sonnet-5-5\n- reviewer: %s (deep)\n- rules: %s\n- complexity: trivial\n'"$VT"'%s' "$(git -C "$R" rev-parse --short HEAD)" "$rv" "$(git -C "$R" merge-base trunk HEAD | cut -c1-7)" "$ex" | python3 "$R/.specs/kit/scripts/ready.py" --specs "$R/.specs" --range trunk...HEAD "$@" 2>&1; }
TJ='{"merged_ref": "trunk"}'; AP=.specs/steering/autonomy.md

# B2: Min merged lowered in the working tree only (never committed, never reviewed) must not earn none
xmk b2 "$TJ" 20 $AP 2; sed -i.bak 's/| 30 | 20 |/| 30 | 1 |/' "$R/$AP"; rm -f "$R/$AP.bak"
gitq -C "$R" checkout -q -b pr; echo n > "$R/docs/new"; gitq -C "$R" add docs/new
out=$(xl); echo "$out" | grep -q "human: spot" && echo "$out" | grep -q "evidence: hold (merged 2 < min 20)" || fail "13e B2: staged label took the working-tree threshold: $out"
gitq -C "$R" commit -m docs
out=$(xl --range trunk...HEAD); echo "$out" | grep -q "human: spot" && echo "$out" | grep -q "evidence: hold (merged 2 < min 20)" || fail "13e B2: range label took the working-tree threshold: $out"
rc=0; out=$(xrd gpt-5-1 '' --json) || rc=$?; printf '%s' "$out" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["tier"]["human"]=="spot" and d["tier"]["human_why"].startswith("evidence: hold (merged 2 < min 20)"), d' || fail "13e B2: ready.py took the working-tree threshold: $out"
gitq -C "$R" add -A; gitq -C "$R" commit -m "lower the bar"
out=$(xl --range trunk...HEAD); echo "$out" | grep -q "human: required" || fail "13e B2: a committed threshold edit is not guarded: $out"
# v061 task 1: --evidence reads thresholds at the merged_ref tip, never the working tree, and prints that commit
out=$(xl --evidence); echo "$out" | grep -q "routine: hold (merged 2 < min 20)" && echo "$out" | grep -qF -- "- profile: $AP at $(git -C "$R" rev-parse --short trunk), unchanged;" || fail "13e v061-1: --evidence took the working-tree threshold or omitted the tip commit: $out"

# B3: merged_ref null and no origin/HEAD resolves to HEAD, the PR head: its own commits must not count
xmk b3 '{"merged_ref": null}' 3 $AP 0; gitq -C "$R" checkout -q -b pr; xdoc 1; xdoc 2; xdoc 3
out=$(xl --range main...HEAD); echo "$out" | grep -q "human: spot" && echo "$out" | grep -q "evidence: no merged_ref" || fail "13e B3: the change earned its own evidence: $out"
out=$(printf '### Gates\n- G1 Lint: pass (a)\n- commit: %s\n- verdict: ready (1 passed)\n\n### Review\n- implementer: claude-sonnet-5-5\n- reviewer: gpt-5-1 (deep)\n- rules: %s\n'"$VT" "$(git -C "$R" rev-parse --short HEAD)" "$(git -C "$R" rev-parse --short main)" | python3 "$R/.specs/kit/scripts/ready.py" --specs "$R/.specs" --range main...HEAD 2>&1)
echo "$out" | grep -q "human: spot" && echo "$out" | grep -q "evidence: no merged_ref" || fail "13e B3: ready.py let the change earn its own evidence: $out"

# B1: --auto-merge exits 0 only for ready and none
xmk b1 "$TJ" 2 $AP 2; gitq -C "$R" checkout -q -b pr; xdoc 1
rc=0; out=$(xrd gpt-5-1 '- rounds: 1
' --auto-merge) || rc=$?; [ "$rc" = 0 ] && echo "$out" | grep -q "human: none" && echo "$out" | grep -q "verdict: ready" || fail "13e B1: ready and none was refused (exit $rc): $out"
rc=0; out=$(printf '### Review\n- rounds: 1\n' | python3 "$R/.specs/kit/scripts/ready.py" --specs "$R/.specs" --auto-merge 2>&1) || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "^auto-merge: no (.*needs --range" || fail "13e B1: --auto-merge without --range was not refused (exit $rc): $out"
rc=0; out=$(xrd gpt-5-1 '- rounds: 1
' --json) || rc=$?; [ "$rc" = 0 ] && printf '%s' "$out" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["auto_merge"] is True, d' || fail "13e B1: --json auto_merge true (exit $rc): $out"
rc=0; out=$(xrd claude-opus-5-5 '- rounds: 1
' --auto-merge) || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "^auto-merge: no (human spot: same family)" || fail "13e B1: spot (same family) was not refused (exit $rc): $out"
rc=0; out=$(xrd claude-opus-5-5 '- rounds: 1
') || rc=$?; [ "$rc" = 0 ] || fail "13e B1: without the flag the exit changed (exit $rc): $out"
rc=0; out=$(xrd claude-opus-5-5 '- rounds: 1
' --json --auto-merge) || rc=$?; [ "$rc" = 1 ] && printf '%s' "$out" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["auto_merge"] is False, d' || fail "13e B1: --json auto_merge false (exit $rc): $out"
rc=0; out=$(xrd gpt-5-1 '- rounds: 3
' --auto-merge) || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "human: none" && echo "$out" | grep -q "^auto-merge: no (verdict not ready)" || fail "13e B1: none but not ready was not refused (exit $rc): $out"
# v070 task 14: the human writes Human-Findings at the merge, so a trailer in the PR text (read raw: a comment still lands in the squash body) or in a range commit bars auto-merge
for hf in 'Human-Findings: 0' '<!--
Human-Findings: 0
-->' '  human-findings : 0'; do rc=0; out=$(xrd gpt-5-1 "- rounds: 1
$hf
" --auto-merge) || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "human: none" && echo "$out" | grep -q "^auto-merge: no (.*Human-Findings" || fail "13e t14: PR text '$hf' gave auto-merge (exit $rc): $out"; done
echo hf > "$R/docs/hf"; gitq -C "$R" add -A; gitq -C "$R" commit -m hf -m "Human-Findings: 0"
rc=0; out=$(xrd gpt-5-1 '- rounds: 1
' --auto-merge) || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "^auto-merge: no (.*Human-Findings" || fail "13e t14: a range commit with Human-Findings gave auto-merge (exit $rc): $out"
xmk b1h "$TJ" 20 $AP 2; gitq -C "$R" checkout -q -b pr; xdoc 1
rc=0; out=$(xrd gpt-5-1 '- rounds: 1
' --auto-merge) || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "^auto-merge: no (human spot: evidence: hold" || fail "13e B1: spot (evidence hold) was not refused (exit $rc): $out"

# A4: a profile kept outside .specs/steering through --file is guarded too
xmk a4 "$TJ" 2 docs/autonomy.md 2; gitq -C "$R" checkout -q -b pr; echo "# edit" >> "$R/docs/autonomy.md"; gitq -C "$R" add -A; gitq -C "$R" commit -m "edit the profile"
out=$(xl --file "$R/docs/autonomy.md" --range trunk...HEAD); echo "$out" | grep -q "human: required" && echo "$out" | grep -q "set by: docs/autonomy.md" || fail "13e A4: --file profile edit is not guarded: $out"

# A6: every list-item spelling of rounds is read; one that looks like a rounds line and does not parse fails closed
xmk a6 "$TJ" 2 $AP 2; gitq -C "$R" checkout -q -b pr; xdoc 1
for v in '  - rounds: 3' '- Rounds: 3' '- rounds : 3' '* rounds: 3' '+ ROUNDS:3'; do
  rc=0; out=$(xrd gpt-5-1 "$v
") || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "not ready: fix-round cap" || fail "13e A6: '$v' was not read as rounds 3 (exit $rc): $out"
done
for v in '* rounds: two' '- rounds 3' '- rounds; 1'; do
  rc=0; out=$(xrd gpt-5-1 "$v
") || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "not ready: review rounds" || fail "13e A6: '$v' did not fail closed (exit $rc): $out"
done
rc=0; out=$(xrd gpt-5-1 '  * Rounds : 2
') || rc=$?; [ "$rc" = 0 ] && ! echo "$out" | grep -q "rounds" || fail "13e A6: a valid variant was refused (exit $rc): $out"
# N1: refs resolve to branches and remote-tracking refs only; a tag or an ambiguous name is never the evidence or a range end.
# xci <pr ref>: a CI-style checkout of R (heads to refs/remotes/origin/*, tags fetched, no origin/HEAD), detached at the PR head
xci() { C="$R-ci"; rm -rf "$C"; gitq init "$C"; gitq -C "$C" fetch -q "$R" '+refs/heads/*:refs/remotes/origin/*' '+refs/tags/*:refs/tags/*'; gitq -C "$C" checkout -q --detach "$(git -C "$R" rev-parse "$1")"; }
cl() { python3 "$C/.specs/kit/scripts/tiers.py" --specs "$C/.specs" "$@" 2>&1; }
# crd <range> [flags]: ready.py on the CI checkout, PR text for its HEAD, base main
crd() { rng=$1; shift; printf '### Gates\n- G1 Lint: pass (a)\n- commit: %s\n- verdict: ready (1 passed)\n\n### Review\n- implementer: claude-sonnet-5-5\n- reviewer: gpt-5-1 (deep)\n- rules: %s\n- rounds: 0\n'"$VT" "$(git -C "$C" rev-parse --short HEAD)" "$(git -C "$C" merge-base refs/remotes/origin/main HEAD | cut -c1-7)" | python3 "$C/.specs/kit/scripts/ready.py" --specs "$C/.specs" --range "$rng" "$@" 2>&1; }
# a pushed tag origin/HEAD at the PR head, merged_ref null: the change is not its own history
xmk n1a '{"merged_ref": null}' 3 $AP 0; gitq -C "$R" checkout -q -b pr; xdoc 1; xdoc 2; xdoc 3; gitq -C "$R" tag origin/HEAD; xci pr
MB=$(git -C "$C" rev-parse refs/remotes/origin/main)
out=$(cl --range origin/main...HEAD); echo "$out" | grep -q "human: spot" && echo "$out" | grep -q "evidence: no merged_ref" || fail "13e N1: tag origin/HEAD at the PR head earned none: $out"
rc=0; out=$(crd "$MB...HEAD" --auto-merge) || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "^auto-merge: no (human spot: evidence: no merged_ref" || fail "13e N1: tag origin/HEAD gave auto-merge (exit $rc): $out"
# a tag origin/main on a side chain the agent made, merged_ref "origin/main": ambiguous, refused
xmk n1b '{"merged_ref": "origin/main"}' 3 $AP 0; gitq -C "$R" checkout -q -b side; xdoc 1; xdoc 2; xdoc 3; gitq -C "$R" tag origin/main
gitq -C "$R" checkout -q main; gitq -C "$R" branch -D side; gitq -C "$R" checkout -q -b pr; xdoc 4; xci pr; MB=$(git -C "$C" rev-parse refs/remotes/origin/main)
out=$(cl --range "$MB...HEAD"); echo "$out" | grep -q "human: spot" && echo "$out" | grep -q "evidence: merged_ref origin/main is ambiguous" || fail "13e N1: tag origin/main on a side chain earned none: $out"
rc=0; out=$(crd "$MB...HEAD" --auto-merge) || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "^auto-merge: no (human spot: evidence: merged_ref origin/main is ambiguous" || fail "13e N1: tag origin/main gave auto-merge (exit $rc): $out"
rc=0; out=$(cl --evidence) || rc=$?; [ "$rc" = 2 ] && echo "$out" | grep -q "merged_ref origin/main is ambiguous" || fail "13e N1: --evidence read a tag origin/main (exit $rc): $out"
# a tag origin/main on a src/ commit inside the PR, the range given by name: the end is refused, not moved
xmk n1c '{"merged_ref": "origin/main"}' 3 $AP 0; gitq -C "$R" checkout -q -b pr; xdoc 1; xdoc 2; xdoc 3
echo t > "$R/src/t.txt"; gitq -C "$R" add -A; gitq -C "$R" commit -m src; gitq -C "$R" tag origin/main; xdoc 5; xci pr
rc=0; out=$(cl --range origin/main...HEAD) || rc=$?; [ "$rc" = 2 ] && echo "$out" | grep -q "origin/main is ambiguous" || fail "13e N1: a tag moved the range base (exit $rc): $out"
rc=0; out=$(crd origin/main...HEAD --auto-merge) || rc=$?; [ "$rc" = 2 ] && echo "$out" | grep -q "origin/main is ambiguous" || fail "13e N1: ready.py took a tag as the range base (exit $rc): $out"
gitq -C "$C" tag v9 HEAD
rc=0; out=$(cl --range "$(git -C "$C" rev-parse refs/remotes/origin/main)...v9") || rc=$?; [ "$rc" = 2 ] && echo "$out" | grep -q "v9 is a tag" || fail "13e N1: a tag range end was read (exit $rc): $out"
# origin/HEAD pointing at the PR branch: evidence that contains the change is refused
xmk n1d '{"merged_ref": null}' 3 $AP 0; gitq -C "$R" checkout -q -b pr; xdoc 1; xdoc 2; xdoc 3; xci pr
gitq -C "$C" symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/pr
out=$(cl --range origin/main...HEAD); echo "$out" | grep -q "human: spot" && echo "$out" | grep -q "evidence: refs/remotes/origin/HEAD contains the change" || fail "13e N1: origin/HEAD at the PR branch earned none: $out"
rc=0; out=$(crd origin/main...HEAD --auto-merge) || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "^auto-merge: no (human spot: evidence: refs/remotes/origin/HEAD contains the change" || fail "13e N1: origin/HEAD at the PR branch gave auto-merge (exit $rc): $out"
# control: the real remote-tracking origin/HEAD, at main, still earns none
gitq -C "$C" symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/main
out=$(cl --range origin/main...HEAD); echo "$out" | grep -q "evidence: hold (merged [0-9]* < min 3)" || fail "13e N1: control origin/HEAD at main: $out"
# C1: a pushed branch named HEAD lands as a plain refs/remotes/origin/HEAD in CI: only a symref is the remote's HEAD
xmk c1 '{"merged_ref": null}' 3 $AP 0; gitq -C "$R" checkout -q -b side; xdoc 1; xdoc 2; xdoc 3
gitq -C "$R" checkout -q main; gitq -C "$R" checkout -q -b pr; xdoc 4; gitq -C "$R" update-ref refs/heads/HEAD side; gitq -C "$R" branch -D side
xci pr; MB=$(git -C "$C" rev-parse refs/remotes/origin/main)
out=$(cl --range "$MB...HEAD"); echo "$out" | grep -q "human: spot" && echo "$out" | grep -q "evidence: refs/remotes/origin/HEAD is not a symbolic ref" || fail "13e C1: a branch named HEAD earned none: $out"
rc=0; out=$(crd "$MB...HEAD" --auto-merge) || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "^auto-merge: no (human spot: evidence: refs/remotes/origin/HEAD is not a symbolic ref" || fail "13e C1: a branch named HEAD gave auto-merge (exit $rc): $out"
# C2: a short sha as a range end goes through git's ref lookup (a loose tag can shadow it on a case-insensitive disk): full ids only
rc=0; out=$(cl --range "$(git -C "$C" rev-parse --short "$MB")...HEAD") || rc=$?; [ "$rc" = 2 ] && echo "$out" | grep -q "full commit id" || fail "13e C2: a short sha range end was read (exit $rc): $out"
# D1: a symref to another .../HEAD ref (itself a plain pushed branch) is not a remote's default branch
SIDE=$(git -C "$C" rev-parse refs/remotes/origin/HEAD); gitq -C "$C" update-ref refs/remotes/up2/HEAD "$SIDE"; gitq -C "$C" symbolic-ref refs/remotes/origin/HEAD refs/remotes/up2/HEAD
rc=0; out=$(crd "$MB...HEAD" --auto-merge) || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "^auto-merge: no (human spot: evidence: .* points at" || fail "13e D1: origin/HEAD symref to another HEAD ref gave auto-merge (exit $rc): $out"
# D2: a 64-hex end in a SHA-1 repo reads as a ref, not as a full id
A64=$(printf 'a%.0s' $(seq 1 64)); gitq -C "$C" update-ref "refs/heads/$A64" "$SIDE"
rc=0; out=$(cl --range "$A64...HEAD") || rc=$?; [ "$rc" = 2 ] && echo "$out" | grep -q "full commit id" || fail "13e D2: a 64-hex end resolved in a SHA-1 repo (exit $rc): $out"
# E1: a listed twin that differs only by case (a pushed MAIN next to the real main: loose beside the packed one on every disk)
xmk xci '{"merged_ref": "origin/main"}' 3 $AP 0; gitq -C "$R" checkout -q -b pr; xdoc 1; xdoc 2; xdoc 3; xci pr; MB=$(git -C "$C" rev-parse refs/remotes/origin/main); gitq -C "$C" pack-refs --all
gitq -C "$C" update-ref refs/remotes/origin/MAIN HEAD
out=$(cl --range "$MB...HEAD"); echo "$out" | grep -qF "evidence: merged_ref origin/main differs only by case from refs/remotes/origin/MAIN" || fail "13e E1: a case twin of origin/main was accepted: $out"
rc=0; out=$(crd "$MB...HEAD" --auto-merge) || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -qF "evidence: merged_ref origin/main differs only by case from refs/remotes/origin/MAIN" || fail "13e E1: a case twin gave auto-merge (exit $rc): $out"
# E1b: the NTFS fold: a dotless i upcases to I, so ref maın is main's twin
G="$TMP/t13e-ntfs"; mkdir -p "$G"; gitq -C "$G" init; gitq -C "$G" commit --allow-empty -m x; gitq -C "$G" branch "$(printf 'ma\304\261n')"
python3 -B -I -c 'import sys; sys.path.insert(0, sys.argv[1]); import spec_lint; r, why = spec_lint.branch_ref(sys.argv[2], "main"); assert r is None and "differs only by case" in why, (r, why)' "$KIT/kit/scripts" "$G" || fail "13e E1b: maın was not main's twin"
# E2: the CI shape, only on a disk that folds case: only MAIN is listed, origin/HEAD names main, which rev-parse opens as MAIN
touch "$TMP/ci-a"
if [ -e "$TMP/CI-A" ]; then
  xmk xci2 '{"merged_ref": null}' 3 $AP 0; gitq -C "$R" checkout -q -b pr; xdoc 1; xdoc 2; xdoc 3; xci pr; MB=$(git -C "$C" rev-parse refs/remotes/origin/main)
  gitq -C "$C" update-ref -d refs/remotes/origin/main; gitq -C "$C" update-ref refs/remotes/origin/MAIN HEAD; gitq -C "$C" symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/main
  out=$(cl --range "$MB...HEAD"); echo "$out" | grep -q "human: spot" && echo "$out" | grep -q "evidence: no merged_ref" || fail "13e E2: a symref target shadowed by MAIN earned none: $out"
else echo "13e E2: skipped, this disk keeps case"; fi

# N2: under --auto-merge every warning is a no: no human is there to read it
xmk n2 "$TJ" 2 $AP 2; gitq -C "$R" checkout -q -b pr; xdoc 1
for ex in '' '- **rounds**: 1' '1. rounds: 1'; do
  rc=0; out=$(xrd gpt-5-1 "$ex
" --auto-merge) || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "verdict: ready" && echo "$out" | grep -q "^auto-merge: no (" || fail "13e N2: a warning under --auto-merge merged ('$ex', exit $rc): $out"
done
rc=0; out=$(xrd gpt-5-1 '
' --json --auto-merge) || rc=$?; [ "$rc" = 1 ] && printf '%s' "$out" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["auto_merge"] is False and d["warnings"], d' || fail "13e N2: --json auto_merge with a warning (exit $rc): $out"
rc=0; out=$(printf '### Gates\n- G1 Lint: pass (a)\n- G9 Extra: pass (x)\n- commit: %s\n- verdict: ready (1 passed)\n\n### Review\n- implementer: claude-sonnet-5-5\n- reviewer: gpt-5-1 (deep)\n- rules: %s\n- rounds: 1\n- complexity: trivial\n'"$VT" "$(git -C "$R" rev-parse --short HEAD)" "$(git -C "$R" merge-base trunk HEAD | cut -c1-7)" | python3 "$R/.specs/kit/scripts/ready.py" --specs "$R/.specs" --range trunk...HEAD --auto-merge 2>&1) || rc=$?
[ "$rc" = 1 ] && echo "$out" | grep -q "^auto-merge: no (row 'G9 Extra' is not in the base" || fail "13e N2: an unknown Gates row under --auto-merge merged (exit $rc): $out"

# t13e22: the trunk gets a revert, then a profile commit that makes routine spot; a PR branched before it must not keep none
xmk t13e22 "$TJ" 1 $AP 2; OLD=$(git -C "$R" rev-parse HEAD); xdoc a1; gitq -C "$R" revert --no-edit HEAD
sed -i.bak 's/| standard | none |/| standard | spot |/' "$R/$AP"; rm -f "$R/$AP.bak"; gitq -C "$R" commit -qam "routine is spot"; gitq -C "$R" branch -f trunk
gitq -C "$R" checkout -q -b stale "$OLD"; xdoc 1; W="base $(echo "$OLD" | cut -c1-7) is behind refs/heads/trunk: update the branch"
out=$(xl --range trunk...HEAD); echo "$out" | grep -q "human: spot" && echo "$out" | grep -qF -- "- human: none → spot ($W)" || fail "13e t13e22: a PR behind the merged_ref tip kept none: $out"
out=$(xl --range trunk...HEAD --json); printf '%s' "$out" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["human"]=="spot" and d["reasons"]==[sys.argv[1]], d' "$W" || fail "13e t13e22: --json kept none behind the tip: $out"
rc=0; out=$(xrd gpt-5-1 '- rounds: 1
' --auto-merge) || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -qF "auto-merge: no (human spot: $W)" || fail "13e t13e22: a PR behind the merged_ref tip gave auto-merge (exit $rc): $out"
gitq -C "$R" checkout -q -b fresh trunk; xdoc 2
out=$(xl --range trunk...HEAD); echo "$out" | grep -q "human: spot" && ! echo "$out" | grep -q "spot (base" || fail "13e t13e22: a PR from the tip changed: $out"
rc=0; out=$(xrd gpt-5-1 '- rounds: 1
' --auto-merge) || rc=$?; [ "$rc" = 1 ] && echo "$out" | grep -q "^auto-merge: no (human spot)$" || fail "13e t13e22: a PR from the tip changed (exit $rc): $out"
fi; if sect 13c3 "evidence: tiers.py --evidence counts first-parent merges per tier by the parent's profile; hold, breach, eligible; bad rows exit 2; profile never edited"; then
D="$TMP/t13d"; mkdir -p "$D/docs" "$D/src"; gitq -C "$D" init; "$KIT/install.sh" "$D" >/dev/null
el() { python3 "$D/.specs/kit/scripts/tiers.py" --specs "$D/.specs" --evidence "$@" 2>&1; }
AP="$D/.specs/steering/autonomy.md"; n=0
TD='| routine | `docs/*` | standard | none |\n| domain | `src/*` | standard | spot |\n| critical | `*/security/*` | deep | required |'
EVH='\n## Evidence\n| Tier | Window (days) | Min merged | Max reverted % | Max escaped % | Max human-caught % |\n|---|---|---|---|---|---|\n'
ev() { printf '# Autonomy\n\n## Tiers\n| Tier | Paths | Reviewer | Human |\n|---|---|---|---|\n%b\n%b' "$TD" "$1" > "$AP"
  # --evidence reads the profile at the tip, so a changed, already tracked profile is committed (it is a guarded path: critical)
  gitq -C "$D" diff --quiet -- "$AP" || { gitq -C "$D" add "$AP"; gitq -C "$D" commit -q -m "profile edit"; }; }
mk() { d=$1; shift; n=$((n+1)); echo $n > "$D/$d/f$n"; gitq -C "$D" add "$d"; gitq -C "$D" commit -q "$@"; }
sha() { git -C "$D" rev-parse HEAD; }
printf '{"merged_ref": "HEAD"}' > "$D/.specs/spec-kit.json"
# c1 is dated before every window but sits above case 13's `base` root commit, dated now, so it counts by position: base, c1 and the profile commit have no profile above them: 3 unprofiled
export GIT_COMMITTER_DATE=2020-01-01T00:00:00; mk docs -m c1-before-the-profile; unset GIT_COMMITTER_DATE
ev ""; gitq -C "$D" add .specs/steering/autonomy.md .specs/spec-kit.json; gitq -C "$D" commit -q -m profile
mk docs -m d1; D1=$(sha); mk docs -m d2; mk docs -m d3; mk docs -m d4
gitq -C "$D" revert --no-edit "$D1"
mk src -m s1; S1=$(sha | cut -c1-7); mk src -m s2; mk src -m s3 -m "Fixes: $S1"; mk src -m s4 -m "Fixes: #12" -m "Human-Findings: 0"
# no Evidence section: every tier holds, exit 0
rc=0; out=$(el) || rc=$?
[ "$rc" = 0 ] && echo "$out" | grep -q "^### Evidence" && [ "$(echo "$out" | grep -c 'hold (no Evidence row)')" = 3 ] || fail "13c evidence: no section (exit $rc): $out"
echo "$out" | grep -q "unprofiled: 3 commit(s) left out" && echo "$out" | grep -q "history: HEAD at $(sha | cut -c1-7), first-parent" || fail "13c evidence: unprofiled or history line: $out"
EV1='| routine | 90 | 3 | 10 | 20 | - |\n| domain | 90 | 2 | 10 | 50 | 10 |\n| critical | <days> | <n> | <%> | <%> | <%> |\n'
ev "${EVH}${EV1}"; SUM=$(cksum < "$AP"); rc=0; out=$(el) || rc=$?
[ "$rc" = 0 ] && echo "$out" | grep -q "routine: breach (reverted 20.0% > 10%)" && echo "$out" | grep -q "domain: hold (Human-Findings on 1 of 4 merges)" && echo "$out" | grep -q "critical: hold (thresholds not set)" || fail "13c evidence: revert breach, no trailers, placeholder (exit $rc): $out"
[ "$SUM" = "$(cksum < "$AP")" ] || fail "13c evidence: the profile changed"
mk src -m s5 -m "Human-Findings: 0"
out=$(el) && echo "$out" | grep -q "domain: eligible" || fail "13c evidence: domain not eligible: $out"
js=$(el --json); printf '%s' "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); t=d["tiers"]
assert d["ref"]=="HEAD" and d["unprofiled"]==3, d
assert t["routine"]=={"verdict":"breach","why":"reverted 20.0% > 10%","window_days":90,"merged":5,"reverted":1,"escaped":0,"human_caught":0,"with_trailer":0,"demote":{"file":".specs/steering/autonomy.md","line":6,"from":"none","to":"spot"}}, t["routine"]
assert t["domain"]=={"verdict":"eligible","why":None,"window_days":90,"merged":5,"reverted":0,"escaped":1,"human_caught":0,"with_trailer":2,"demote":None}, t["domain"]
assert t["critical"]["verdict"]=="hold" and t["critical"]["why"]=="thresholds not set", t["critical"]' || fail "13c evidence: --json: $js"
mk src -m s6 -m "Human-Findings: 2"
out=$(el) && echo "$out" | grep -q "domain: breach (human-caught 33.3% > 10%)" || fail "13c evidence: human-caught breach: $out"
ev "${EVH}| routine | 90 | 3 | 10 | 20 | - |\n| domain | 90 | 100 | 10 | 50 | 10 |\n"
out=$(el) && echo "$out" | grep -q "domain: hold (merged 6 < min 100)" || fail "13c evidence: min merged: $out"
# demote: a breached tier names its profile row and one step stricter; eligible and hold print nothing; the profile is untouched
mkdir -p "$D/src/security"; mk src/security -m k1; K1=$(sha | cut -c1-7); mk src/security -m k2 -m "Fixes: $K1"
ev "${EVH}| routine | 90 | 3 | 10 | 20 | - |\n| domain | 90 | 2 | 10 | 50 | 10 |\n| critical | 90 | 1 | - | 10 | - |\n"; cp "$AP" "$TMP/ap.copy"
AR=.specs/steering/autonomy.md; out=$(el); echo "$out" | grep -q "critical: breach (escaped 20.0% > 10%)" || fail "13c demote: critical fixture is not in breach: $out"
echo "$out" | grep -qxF "  demote: $AR:6 Human none → spot (a human edit; tiers.py changes nothing)" || fail "13c demote: none → spot: $out"
echo "$out" | grep -qxF "  demote: $AR:7 Human spot → required (a human edit; tiers.py changes nothing)" || fail "13c demote: spot → required: $out"
echo "$out" | grep -qxF "  demote: $AR:8 Human required: already required" || fail "13c demote: required: $out"
cmp -s "$AP" "$TMP/ap.copy" || fail "13c demote: the profile changed"
js=$(el --json); printf '%s' "$js" | python3 -c 'import json,sys; t=json.load(sys.stdin)["tiers"]
assert t["routine"]["demote"]=={"file":".specs/steering/autonomy.md","line":6,"from":"none","to":"spot"}, t["routine"]
assert t["domain"]["demote"]=={"file":".specs/steering/autonomy.md","line":7,"from":"spot","to":"required"}, t["domain"]
assert t["critical"]["demote"]=={"file":".specs/steering/autonomy.md","line":8,"from":"required","to":None}, t["critical"]' || fail "13c demote: --json: $js"
ev "${EVH}| routine | 90 | 3 | 10 | 20 | - |\n| domain | 90 | 100 | 10 | 50 | 10 |\n| critical | 90 | 1 | - | 100 | - |\n"
out=$(el); echo "$out" | grep -q "domain: hold" && echo "$out" | grep -q "critical: eligible" && [ "$(echo "$out" | grep -c '^  demote:')" = 1 ] || fail "13c demote: eligible or hold got a demote line: $out"
js=$(el --json); printf '%s' "$js" | python3 -c 'import json,sys; t=json.load(sys.stdin)["tiers"]
assert t["domain"]["demote"] is None and t["critical"]["demote"] is None and t["routine"]["demote"] is not None, t' || fail "13c demote: --json null off breach: $js"
# the parent's table labels, not the working tree: docs no longer match routine, the counts do not move
TD='| routine | `nothing/*` | standard | none |\n| domain | `src/*` | standard | spot |\n| critical | `*/security/*` | deep | required |'
ev "${EVH}${EV1}"; js=$(el --json)
printf '%s' "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); t=d["tiers"]; assert t["routine"]["merged"]==0 and t["domain"]["merged"]==6 and d["relabelled"]==5, d' || fail "13c evidence: a changed row kept its history (want routine 0, relabelled 5): $js"
el | grep -q "^- relabelled: 5 commit(s) whose tier, a stricter row or a guarded path changed in the window" || fail "13c evidence: no relabelled line: $(el)"
# a rename with the same globs is a changed row too: the old commits count under no tier, docs included
TD='| docs | `nothing/*` | standard | none |\n| domain | `src/*` | standard | spot |\n| critical | `*/security/*` | deep | required |'
ev "${EVH}| docs | 90 | 1 | - | - | - |\n"; js=$(el --json); printf '%s' "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["tiers"]["docs"]["merged"]==0 and d["relabelled"]==5, d' || fail "13c evidence: a renamed tier inherited its old commits: $js"
TD='| routine | `docs/*` | standard | none |\n| domain | `src/*` | standard | spot |\n| critical | `*/security/*` | deep | required |'
bad() { ev "$2"; rc=0; out=$(el) || rc=$?; [ "$rc" = 2 ] && echo "$out" | grep -q "autonomy.md at [0-9a-f]*:[0-9]*: $3" || fail "13c evidence: $1 (exit $rc, want 2 and '$3'): $out"; }
bad "bad header" '\n## Evidence\n| Tier | Days |\n|---|---|\n| routine | 90 |\n' "header must be"
bad "bad window" "${EVH}| routine | abc | 3 | 10 | 20 | - |\n" "Window"
bad "zero window" "${EVH}| routine | 0 | 3 | 10 | 20 | - |\n" "Window"
bad "bad min" "${EVH}| routine | 90 | -1 | 10 | 20 | - |\n" "Min merged"
bad "percent over 100" "${EVH}| routine | 90 | 3 | 150 | 20 | - |\n" "Max reverted"
bad "wrong cell count" "${EVH}| routine | 90 | 3 |\n" "row needs 6 cells"
bad "unknown tier" "${EVH}| nosuch | 90 | 3 | 10 | 20 | - |\n" "unknown tier"
bad "duplicate tier" "${EVH}| routine | 90 | 3 | 10 | 20 | - |\n| routine | 90 | 3 | 10 | 20 | - |\n" "duplicate tier"
bad "non-ASCII window" "${EVH}| routine | ９０ | 3 | 10 | 20 | - |\n" "Window"
bad "non-ASCII percent" "${EVH}| routine | 90 | 3 | ４ | 20 | - |\n" "Max reverted"
# review fixes: merge commits, trailer denominators, trailer parsing, backdated commits, sha-256 (each repo is a bare-bones copy of the kit)
nr() { R="$TMP/$1"; shift; mkdir -p "$R/.specs/steering" "$R/.specs/kit" "$R/docs" "$R/src"; gitq -C "$R" init "$@"; cp -R "$KIT/kit/scripts" "$R/.specs/kit/scripts"
  printf '{"merged_ref": "main"}' > "$R/.specs/spec-kit.json"; N=0
  printf '# Autonomy\n\n## Tiers\n| Tier | Paths | Reviewer | Human |\n|---|---|---|---|\n%b\n%b' "$TD" "${EVH}${ER}" > "$R/.specs/steering/autonomy.md"
  gitq -C "$R" add -A; gitq -C "$R" commit -qm profile; }
mr() { d=$1; shift; N=$((N+1)); echo $N > "$R/$d/f$N"; gitq -C "$R" add "$d"; gitq -C "$R" commit -q "$@"; }
er() { python3 "$R/.specs/kit/scripts/tiers.py" --specs "$R/.specs" --evidence "$@" 2>&1; }
want() { out=$(er) && echo "$out" | grep -qF "$2" || fail "13c evidence: $1 (want '$2'): $out"; }
# a PR branch merged --no-ff: pr <name> <commit args...> (returns to main)
pr() { b=$1; shift; gitq -C "$R" checkout -q -b "$b"; mr docs "$@"; gitq -C "$R" checkout -q main; gitq -C "$R" merge -q --no-ff "$b" -m "merge $b"; }
ER='| routine | 90 | 1 | 10 | - | -  |\n| domain | 90 | 1 | - | - | - |\n'
nr t13e1 -b main; mr docs -m d0; pr p1 -m p1; P1=$(git -C "$R" rev-parse HEAD); pr p2 -m p2; pr p3 -m p3; pr p4 -m p4
gitq -C "$R" checkout -q -b rv; gitq -C "$R" revert --no-edit -m 1 "$P1"; gitq -C "$R" checkout -q main; gitq -C "$R" merge -q --no-ff rv -m "merge rv"
want "revert on a merged branch counts" "routine: breach (reverted 16.7% > 10%)"
ER='| routine | 90 | 1 | - | 10 | -  |\n| domain | 90 | 1 | - | - | - |\n'
nr t13e2 -b main; mr docs -m d0; pr p1 -m p1; B1=$(git -C "$R" rev-parse HEAD^2); pr p2 -m p2; pr p3 -m p3; pr p4 -m p4; pr fx -m fx -m "Fixes: $B1"
want "Fixes naming a branch commit counts" "routine: breach (escaped 16.7% > 10%)"
ER='| routine | 90 | 1 | - | - | - |\n| domain | 90 | 5 | - | - | 10 |\n'
nr t13e3 -b main; for i in 1 2 3 4 5 6 7 8; do mr src -m "s$i"; done; mr src -m s9 -m "Human-Findings: 1"; mr src -m s10 -m "Human-Findings: 1"
want "human-caught denominator is the commits with a trailer" "domain: hold (Human-Findings on 2 of 10 merges)"
printf '%s' "$out" > /dev/null; js=$(er --json); printf '%s' "$js" | python3 -c 'import json,sys; t=json.load(sys.stdin)["tiers"]["domain"]; assert t["with_trailer"]==2 and t["merged"]==10, t' || fail "13c evidence: with_trailer count: $js"
ER='| routine | 90 | 1 | - | - | - |\n| domain | 90 | 1 | - | - | 10 |\n'
nr t13e4 -b main; mr src -m s1 -m "Human-Findings: 2 (missing null check)"; mr src -m s2 -m "Human-Findings: 0" -m "Human-Findings: 3"
printf 's3\n\nHuman-Findings: 4\r\n' > "$TMP/crlf"; mr src -F "$TMP/crlf"; mr src -m s4 -m "Human-Findings: ٣"; mr src -m s5 -m "Human-Findings: 0"
printf 's6\n\nnote\rHuman-Findings: 3\n' > "$TMP/cr"; mr src -F "$TMP/cr"
want "malformed, repeated, CRLF and bare-CR trailers count as caught" "domain: breach (human-caught 83.3% > 10%)"
echo "$out" | grep -qF "human-caught 5 of 6 (83.3%)" || fail "13c evidence: human-caught names its denominator: $out"
ER='| routine | 90 | 1 | 10 | - | - |\n| domain | 90 | 1 | - | - | - |\n'
nr t13e5 -b main; mr docs -m a1; A1=$(git -C "$R" rev-parse HEAD); mr docs -m a2; gitq -C "$R" revert --no-edit "$A1"
export GIT_COMMITTER_DATE=2020-01-01T00:00:00; mr docs -m backdated; unset GIT_COMMITTER_DATE; mr docs -m c1; mr docs -m c2; mr docs -m c3
want "a backdated commit does not hide older history, and counts by position" "routine: breach (reverted 14.3% > 10%)"
nr t13e7 -b main; mr docs -m a1; A1=$(git -C "$R" rev-parse HEAD); mr docs -m a2; mr docs -m a3
export GIT_COMMITTER_DATE=2020-01-01T00:00:00; gitq -C "$R" revert --no-edit "$A1"; unset GIT_COMMITTER_DATE; mr docs -m c1
want "a backdated revert above a counted commit still counts, and is counted itself" "routine: breach (reverted 20.0% > 10%)"
if git init -q --object-format=sha256 "$TMP/t13e6x" 2>/dev/null; then
  nr t13e6 -q --object-format=sha256; mr docs -m a1; mr docs -m a2; gitq -C "$R" revert --no-edit HEAD~1
  want "a sha-256 revert counts" "routine: breach (reverted 33.3% > 10%)"
fi
ER='| routine | 90 | 1 | 10 | - | - |\n| domain | 90 | 1 | - | - | - |\n'
nr t13e8 -b main; mr docs -m a1; mr docs -m a2; mr docs -m a3
export GIT_COMMITTER_DATE=2020-01-01T00:00:00; mr docs -m backdated; unset GIT_COMMITTER_DATE; gitq -C "$R" revert --no-edit HEAD
want "a backdated commit above a dated one counts by position, and so does its revert" "routine: breach (reverted 20.0% > 10%)"
R="$TMP/t13e11"; gitq clone -q --depth 2 "file://$TMP/t13e8" "$R"
want "a shallow clone holds every tier with a row" "routine: hold (shallow clone: fetch the full history)"
echo "$out" | grep -qF "domain: hold (shallow clone: fetch the full history)" && echo "$out" | grep -qF "first-parent, shallow clone, not read" && echo "$out" | grep -qF "critical: hold (no Evidence row)" || fail "13c evidence: shallow clone: $out"
export GIT_COMMITTER_DATE=2020-01-01T00:00:00; nr t13e9 -b main; mr docs -m old1; export GIT_COMMITTER_DATE=2099-01-01T00:00:00; mr docs -m future
export GIT_COMMITTER_DATE=2020-01-01T00:00:00; mr docs -m old2; unset GIT_COMMITTER_DATE; mr docs -m recent
want "a future-dated commit below the window neither counts nor sets the cut" "routine: eligible — merged 1, reverted 0"
nr t13e10 -b main; mr docs -m bad; X=$(git -C "$R" rev-parse HEAD); mr docs -m c1; T=$(git -C "$R" rev-parse HEAD^{tree})
printf 'tree %s\nparent %s\nauthor a <a@a> 1700000000 +0000\ncommitter a <a@a> 1700000000 +0000\n\nThis reverts commit %s.\n' "$T" 1111111111111111111111111111111111111111 "$X" > "$TMP/orphan"
B=$(git -C "$R" hash-object --literally -t commit -w "$TMP/orphan"); M=$(git -C "$R" -c user.name=t -c user.email=t@t commit-tree "$T" -p main -p "$B" -m "merge rv")
gitq -C "$R" update-ref refs/heads/main "$M"; rc=0; out=$(er) || rc=$?
[ "$rc" = 2 ] && echo "$out" | grep -qF "cannot read the change set of $(echo "$M" | cut -c1-7)" || fail "13c evidence: an unreadable change set exits $rc, want 2: $out"
for a in "--range a..b" "--check"; do rc=0; el $a >/dev/null || rc=$?; [ "$rc" = 2 ] || fail "13c evidence: '--evidence $a' exits $rc, want 2"; done
nr t13e13 -b main; mr docs -m c1; T=$(git -C "$R" rev-parse HEAD^{tree}); P=$(git -C "$R" rev-parse HEAD)
printf 'tree %s\nparent %s\nauthor a <a@a> 1700000000 +0000\ncommitter a <a@a> notadate +0000\n\nbad date\n' "$T" "$P" > "$TMP/baddate"
B=$(git -C "$R" hash-object --literally -t commit -w "$TMP/baddate"); gitq -C "$R" update-ref refs/heads/main "$B"; mr docs -m top
rc=0; out=$(er) || rc=$?
[ "$rc" = 2 ] && echo "$out" | grep -qF "tiers: commit $(echo "$B" | cut -c1-7) has an unreadable committer date" || fail "13e evidence: an unparseable commit date exits $rc, want 2 naming $B: $out"

# refs/replace can swap a commit body: the revert below is replaced by a clean twin, and the breach must still show
ER='| routine | 90 | 1 | 10 | - | -  |\n| domain | 90 | 1 | - | - | - |\n'
nr "t13e14"; mr docs -m a1; A1=$(git -C "$R" rev-parse HEAD); mr docs -m a2; gitq -C "$R" revert --no-edit "$A1"; RV=$(git -C "$R" rev-parse HEAD); mr docs -m a3
CL=$(git -C "$R" -c user.name=t -c user.email=t@t commit-tree "$RV^{tree}" -p "$RV^" -m clean); gitq -C "$R" replace "$RV" "$CL"
want "13e14 a replace ref hid a revert" "routine: breach (reverted 25.0% > 10%)"
# .git/info/grafts can cut the revert out of the chain the same way: a3 is re-parented onto a2
nr "t13e23"; mr docs -m a1; A1=$(git -C "$R" rev-parse HEAD); mr docs -m a2; A2=$(git -C "$R" rev-parse HEAD); gitq -C "$R" revert --no-edit "$A1"; mr docs -m a3
printf '%s %s\n' "$(git -C "$R" rev-parse HEAD)" "$A2" > "$R/.git/info/grafts"
want "13e23 a grafts file hid a revert" "routine: breach (reverted 25.0% > 10%)"
# a forged .git/objects/info/commit-graph (a3's first parent rewritten to a2) drops the revert from --first-parent unless core.commitGraph is off
nr "t13e26"; mr docs -m a1; A1=$(git -C "$R" rev-parse HEAD); mr docs -m a2; A2=$(git -C "$R" rev-parse HEAD); gitq -C "$R" revert --no-edit "$A1"; mr docs -m a3
gitq -C "$R" commit-graph write --reachable
python3 - "$R/.git/objects/info/commit-graph" "$(git -C "$R" rev-parse HEAD)" "$A2" <<'PY' || fail "13e26: could not forge the commit-graph"
import os, struct, sys
p, a3, a2 = sys.argv[1:]
b = bytearray(open(p, "rb").read())
ch = {bytes(b[8 + 12 * i:12 + 12 * i]): struct.unpack(">Q", b[12 + 12 * i:20 + 12 * i])[0] for i in range(b[6] + 1)}
n = struct.unpack(">I", b[ch[b"OIDF"] + 1020:ch[b"OIDF"] + 1024])[0]
oids = [bytes(b[ch[b"OIDL"] + 20 * i:ch[b"OIDL"] + 20 * i + 20]).hex() for i in range(n)]
o = ch[b"CDAT"] + 36 * oids.index(a3) + 20
b[o:o + 4] = struct.pack(">I", oids.index(a2))
os.unlink(p); open(p, "wb").write(b)  # git writes the graph 0444
PY
want "13e26 a forged commit-graph hid a revert" "routine: breach (reverted 25.0% > 10%)"
out=$(cd "$R" && python3 -c 'import sys; sys.path.insert(0, ".specs/kit/scripts"); import tiers, subprocess; print(subprocess.check_output(["git", "config", "core.commitGraph"], text=True), end="")') && [ "$out" = false ] || fail "13e26: core.commitGraph not false in a tiers child: $out"

# an idle gap before backdated agent commits: the window cut sits above the agent commit, and its revert (dated now) must pull it in
ER='| routine | 90 | 1 | 10 | - | - |\n| domain | 90 | 1 | - | - | - |\n'
export GIT_COMMITTER_DATE=2025-06-01T00:00:00; nr t13e12 -b main; mr docs -m d0
export GIT_COMMITTER_DATE=2025-06-01T00:05:00; mr docs -m agent; AG=$(git -C "$R" rev-parse HEAD); unset GIT_COMMITTER_DATE
gitq -C "$R" revert --no-edit "$AG"; for i in 1 2 3 4 5; do mr docs -m "c$i"; done
want "13e12 a revert above the cut pulls the commit it names into the window" "routine: breach (reverted 14.3% > 10%)"

# the commits between the cut and the named one stay out: twenty old clean commits must not dilute the revert below the threshold
export GIT_COMMITTER_DATE=2025-06-01T00:00:00; nr t13e15 -b main; mr docs -m agent; AG=$(git -C "$R" rev-parse HEAD)
for i in $(seq 20); do mr docs -m "old$i"; done; unset GIT_COMMITTER_DATE
gitq -C "$R" revert --no-edit "$AG"; for i in 1 2 3 4; do mr docs -m "c$i"; done
want "13e15 the window adds the named commit, not the commits between" "routine: breach (reverted 16.7% > 10%)"
# Human-Findings on a none tier: no human check, so no trailer is no hold; ready.py keeps the trailer off auto-merges, so every value counts
GR='\n## Guardrails\n| Guardrail | Enforced by | Verified |\n|---|---|---|\n| Protected branch | branch rule on main | 2026-01-02 |\n'
ER='| routine | 90 | 3 | - | - | 10 |\n| domain | 90 | 1 | - | - | - |\n'"$GR"
nr t13e18 -b main; mr docs -m h1; mr docs -m h2; mr docs -m h3
want "13e18 a none tier does not hold on a missing Human-Findings" "routine: eligible"
mr docs -m h4 -m "Human-Findings: 2"
want "13e18 a caught Human-Findings on a none tier still counts" "routine: breach (human-caught 100.0% > 10%)"
nr t13e19 -b main; mr docs -m h1 -m "Human-Findings: 0"; mr docs -m h2 -m "Human-Findings: 0"; mr docs -m h3 -m "Human-Findings: 0"
sed -i.bak 's/| standard | none |/| standard | spot |/' "$R/.specs/steering/autonomy.md"; rm -f "$R/.specs/steering/autonomy.md.bak"
gitq -C "$R" add -A; gitq -C "$R" commit -qm "routine is spot"
# the zeros count now: ready.py refuses an auto-merge that carries one, so a 0 on a none merge is a human's
want "13e19 zeros on a none tier count once it is spot" "routine: eligible"
# finding 4: dropping the zeros made the one human finding in 20 merges read as 100%
nr t13e24 -b main; for i in $(seq 19); do mr docs -m "z$i" -m "Human-Findings: 0"; done; mr docs -m z20 -m "Human-Findings: 1"
want "13e24 human zeros on a none tier are the denominator" "routine: eligible"
echo "$out" | grep -qF "human-caught 1 of 20 (5.0%)" || fail "13c evidence: 13e24 human-caught is over every trailered merge: $out"
# finding 5: the key is the rows from the tier down plus the guarded globs, since a file takes the strictest row it matches
TD='| routine | `docs/*` `*.md` | standard | none |\n| domain | `src/*` | standard | spot |\n| critical | `*/security/*` | deep | required |'
ER='| routine | 90 | 2 | - | - | - |\n| domain | 90 | 1 | - | - | - |\n| critical | 90 | 1 | - | - | - |\n'"$GR"'\n## Knowledge\n| Knowledge | Where | Read |\n|---|---|---|\n| Notes | [kb](../../kb/notes.md) | start |\n'
pe() { sed -i.bak "$1" "$R/.specs/steering/autonomy.md"; rm -f "$R/.specs/steering/autonomy.md.bak"; gitq -C "$R" add -A; gitq -C "$R" commit -qm "$2"; }
nr t13e25 -b main; for i in 1 2; do echo "$i" >> "$R/src/README.md"; gitq -C "$R" add -A; gitq -C "$R" commit -qm "readme $i"; done; mr docs -m d1; mr docs -m d2
want "13e25 routine did not earn its two docs merges" "routine: eligible"
# narrowing domain drops src/README.md into routine, so routine's two merges no longer speak for it
pe 's#`src/\*` |#`src/*.py` |#' "domain narrowed"
want "13e25 a narrowed stricter row kept routine's evidence" "routine: hold (merged 0 < min 2)"
js=$(er --json); printf '%s' "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["relabelled"]==4 and d["tiers"]["critical"]["merged"]==1, d' || fail "13e25 relabelled after the narrowing (want 4): $js"
gitq -C "$R" checkout -q -b readme; echo 3 >> "$R/src/README.md"; gitq -C "$R" commit -qam readme3
out=$(python3 "$R/.specs/kit/scripts/tiers.py" --specs "$R/.specs" --range main...HEAD 2>&1); echo "$out" | grep -q "tier: routine (reviewer: standard, human: spot)" && echo "$out" | grep -qF "none → spot (evidence: hold (merged 0 < min 2))" || fail "13e25 a src/README.md PR kept none after the narrowing: $out"
gitq -C "$R" checkout -q main; mr docs -m d3; mr docs -m d4; echo x > "$R/src/a.py"; gitq -C "$R" add -A; gitq -C "$R" commit -qm py
pe 's/| standard | spot |/| standard | required |/' "domain is required"
js=$(er --json); printf '%s' "$js" | python3 -c 'import json,sys; t=json.load(sys.stdin)["tiers"]; assert t["routine"]["verdict"]=="eligible" and [t[k]["merged"] for k in ("routine","domain","critical")]==[2,1,2], t' || fail "13e25 a Human-only edit reset a tier: $js"
pe '/\[kb\]/d' "knowledge link removed"
js=$(er --json); printf '%s' "$js" | python3 -c 'import json,sys; d=json.load(sys.stdin); t=d["tiers"]; assert [t[k]["merged"] for k in ("routine","domain","critical")]==[0,0,0] and d["relabelled"]==10, d' || fail "13e25 a removed Knowledge link kept evidence (want 0 0 0, relabelled 10): $js"
# a profile that is not UTF-8 gets a readable reason, from the label's reader and from --check, never a traceback
nr t13e17 -b main; mr docs -m d0; printf '\377\376' >> "$R/.specs/steering/autonomy.md"; gitq -C "$R" add -A; gitq -C "$R" commit -qm bin
rc=0; out=$(er) || rc=$?; [ "$rc" = 2 ] && echo "$out" | grep -qF "not UTF-8" || fail "13e17 evidence: not-UTF-8 profile exits $rc, want 2 and 'not UTF-8': $out"
rc=0; out=$(python3 "$R/.specs/kit/scripts/tiers.py" --specs "$R/.specs" --check 2>&1) || rc=$?; [ "$rc" = 2 ] && echo "$out" | grep -q "autonomy.md: not UTF-8" || fail "13e17 --check: not-UTF-8 profile exits $rc, want 2 and 'autonomy.md: not UTF-8': $out"

fi
