# the evidence count
if sect 13c3 "evidence: tiers.py --evidence counts first-parent merges per tier by the parent's profile; hold, breach, eligible; bad rows exit 2; profile never edited"; then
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
