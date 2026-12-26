# tiers.py and ready.py trusting only the base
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
fi
