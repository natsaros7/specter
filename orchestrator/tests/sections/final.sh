# setup34 <id>: the sandbox, the platform and the host's proof command of one section, and the helpers both sections use
setup34() {
S="$TMP/$1"; mkdir -p "$S"; cp "$F/gh" "$FB/gh"; GL="$HOME/gh.log"; printf '%s\n' "tok-secret-$1" > "$HOME/tok.out"; rm -f "$HOME/tok.rc" "$HOME/gh.labels"
fx "$S/t" 'true'
printf '# F-1 — Tasks\n\n- [ ] 1 do it — [REQ-F-01]\n- [ ] 2 open the story PR · after: 1 — [REQ-F-01]\n' \
  > "$S/t/.specs/features/f/tasks.md"
git -C "$S/t" -c user.name=t -c user.email=t@t commit -qam story; mkremote "$S/t"; RT=$RMT; PT=$PLAT; M34=$(git -C "$S/t" rev-parse HEAD)
# the host's proof command: logs its arguments and environment, writes a picture, exits with the next word of $S/rc (0 when empty)
cat > "$S/prove.sh" <<'SH'
#!/bin/sh
d=$(dirname "$0"); echo "$2 $3" >> "$d/proved"; env > "$d/env"; [ -f "$4" ] || exit 9
[ "$(git -C "$1" rev-parse HEAD)" = "$3" ] && git -C "$1" cat-file -e "$2" && [ -z "$(git -C "$1" remote)" ] || exit 8
r=$(head -n 1 "$d/rc" 2>/dev/null); sed -i.bak 1d "$d/rc" 2>/dev/null
printf '\211PNG\r\n\032\nshot' > "$5/after.png"; echo "the check said $r"; exit "${r:-0}"
SH
chmod +x "$S/prove.sh"
# clean34: an empty fake platform, issue #100 picked with feature f, task 1 merged by the bar, orch/f/integration one commit ahead with it ticked
clean34() { for f in prs issues comments events labels checks; do rm -f "$HOME/gh.$f"; done; rm -f "$GL" "$S/calls" "$S/proof" "$S/review" "$S/rc" "$S/proved"
  rm -rf "$W/journal" "$W/STOP" "$W/runs" "$W/work" "$W/final"; : > "$HOME/gh.live"
  printf '%s\n' specter:pick specter:escalated specter:follow-up specter:stop > "$HOME/gh.nolabels"; echo "$RT" > "$HOME/gh.remote"
  git --git-dir="$RT" for-each-ref --format='%(refname)' refs/heads/orch | while read -r r; do git --git-dir="$RT" update-ref -d "$r"; done
  python3 "$F/seed.py" issue '{"labels":["specter:pick"]}'
  python3 "$F/seed.py" events 100 \
    '[[{"event":"labeled","label":{"name":"specter:pick"},"created_at":"2026-01-02T00:00:00Z","actor":{"login":"nik","type":"User"}}]]'
  python3 "$F/seed.py" comments '{"issue":100,"body":"m\n\n- feature: f\n\n<!-- specter:bot obj=story key=100 -->\n"}'
  python3 "$F/seed.py" pr '{"headRefName":"orch/f/task-1","headRefOid":"x","state":"MERGED","title":"do it"}'
  git -C "$S/t" checkout -q --detach "$M34"; printf 'echo one story\n' > "$S/t/scripts/limit.sh"
  sed -i.bak 's/- \[ \] 1 /- [x] 1 /' "$S/t/.specs/features/f/tasks.md"; rm -f "$S/t/.specs/features/f/tasks.md.bak"
  push34 "task 1"; }
push34() { git -C "$S/t" add -A; git -C "$S/t" -c user.name=t -c user.email=t@t commit -qm "$1"
  git -C "$S/t" push -qf "$RT" HEAD:refs/heads/orch/f/integration; git -C "$S/t" checkout -q --detach "$M34"; }
# org34 [final json]: one pass, the journals kept; sets rc, out, err, last
org34() { PLAT=$PT; cfg6 "/usr/bin/env python3 $F/taskgen.py" edit.sh "/usr/bin/env python3 $F/finalist.py $S"; plat13
  python3 -c 'import json,sys; c=json.load(open(sys.argv[1]))
c["organize"]={"story_usd": int(sys.argv[4] or 15), "final": {"proof": [sys.argv[2]], **json.loads(sys.argv[3] or "{}")}}
json.dump(c,open(sys.argv[1],"w"))' "$C.4" "$S/prove.sh" "${1:-}" "${usd34:-}"
  _p=$PATH; export PATH="$FB:$PATH" CLAUDE_CODE_OAUTH_TOKEN=tok-box-secret FAKE_DOCKER_LOG="$LOG"
  rc=0; out=$(runpy "$O/organize.py" --config "$C.4" --sandbox "$S/t" 2> "$S/err") || rc=$?; PATH=$_p; unset CLAUDE_CODE_OAUTH_TOKEN FAKE_DOCKER_LOG
  err=$(cat "$S/err"); last=$(printf '%s\n' "$out" | tail -n 1); }
tip34() { git --git-dir="$RT" rev-parse refs/heads/orch/f/integration; }
calls34() { cat "$S/calls" 2>/dev/null | tr '\n' ' '; }
draft34() { jq15 prs "[p['isDraft'] for p in d if p['headRefName'] == 'orch/f/integration'][0]"; }
part34() { jq15 comments 'sum("obj=final part='"$1"' tip='"$(tip34)"' result='"$2"' -->" in c["body"] for c in d)'; }
told34() { jq15 comments '"".join(c["body"] for c in d if "obj=final-outcome key=100 tip=" in c["body"])'; }
tolds34() { jq15 comments 'sum("obj=final-outcome key=100 tip=" in c["body"] for c in d)'; }
fixes34() { git --git-dir="$RT" show orch/f/integration:.specs/features/f/tasks.md | grep -c 'Final fix' || true; }
why34() { printf '%s\n' "$out / $err / calls: $(calls34) / draft $(draft34)"; }
nomerge34() { ! grep -qE -- '^--- pr merge|pulls/[0-9]+/merge' "$GL" && [ "$(git --git-dir="$RT" rev-parse main)" = "$M34" ]; }
# bar34: the bar's merge, faked: orch/f/integration moves to the open task PR's head and that PR reads merged
bar34() { python3 -c 'import json,os,subprocess,sys; f=os.environ["HOME"]+"/gh.prs"; d=json.load(open(f))
p=[p for p in d if p["state"]=="OPEN" and "task-" in p["headRefName"]][0]
subprocess.run(["git","--git-dir="+sys.argv[1],"update-ref","refs/heads/orch/f/integration","refs/heads/"+p["headRefName"]],check=True)
p["state"]="MERGED"; json.dump(d,open(f,"w"))' "$RT"; }
}
if sect o34 "the final step (v510): checks, proof, review, ready and one message, one part per pass; a commit after ready; a red check fixed"; then
[ -n "${SKIP_FINAL_UNIT:-}" ] || ut=$(python3 -B "$O/tests/final_test.py" 2>&1) || fail "o34: final_test.py failed (v510): $ut"
setup34 o34
# a: the filled story takes one part per pass, then is ready with one message on the card; a rerun does nothing more
clean34; org34; [ "$rc" = 0 ] && [ "$(draft34)" = True ] && [ -z "$(calls34)" ] || fail "o34a: the close wanted a filled draft (rc=$rc): $(why34)"
org34; [ "$rc" = 0 ] && [ "$(calls34)" = "proof " ] && [ "$(part34 proof proven)" = 1 ] \
  || fail "o34a: the next pass wanted the proof alone (rc=$rc): $(why34)"
org34; [ "$rc" = 0 ] && [ "$(calls34)" = "proof review " ] && [ "$(part34 review clean)" = 1 ] && [ "$(draft34)" = True ] \
  || fail "o34a: the next pass wanted the review alone (rc=$rc): $(why34)"
org34; m=$(told34); [ "$rc" = 0 ] && [ "$(draft34)" = False ] && [ "$(tolds34)" = 1 ] && printf '%s\n' "$m" | head -n 1 | grep -q '^\*\*Ready' \
  && printf '%s\n' "$m" | grep -qx '@nik' && printf '%s\n' "$m" | grep -q '/orch/\|blob/.*after.png?raw=true' \
  || fail "o34a: wanted ready and one message (rc=$rc): $(why34) $m"
n34=$(calls34); org34; [ "$rc" = 0 ] && printf '%s\n' "$out" | grep -q 'stage review; next: waiting: the maintainer reads' && [ "$(tolds34)" = 1 ] \
  && [ "$(calls34)" = "$n34" ] && [ "$(draft34)" = False ] || fail "o34a: a rerun wanted nothing new (rc=$rc): $(why34)"
nomerge34 || fail "o34a: wanted no merge and main unchanged: $(cat "$GL")"
b=$(jq15 prs 'd[-1]["body"]'); printf '%s\n' "$b" | grep -q '^\*\*In one line:\*\* the thing works' \
  && printf '%s\n' "$b" | grep -q '^- reviewed at: '"$(tip34)" \
  && [ "$(printf '%s\n' "$b" | grep -c 'specter:story-filled')" = 1 ] || fail "o34a: the PR text wanted its sections and the review at the tip: $b"
! grep -qE 'tok-|GH_TOKEN|GITHUB_TOKEN|CLAUDE|SPECTER' "$S/env" && ! printf '%s\n' "$m$b" | grep -qF "$HOME" \
  || fail "o34a: a token or the host path is where it must not be: $(cat "$S/env") $m"
git --git-dir="$RT" ls-tree -r --name-only orch/f/evidence | grep -qx "$(printf %.12s "$(tip34)")/after.png" \
  || fail "o34a: the picture wanted on orch/f/evidence"
# b: a commit after ready makes a draft at once, and every part runs again at the new tip; the second outcome is a message of its own
git -C "$S/t" checkout -q --detach "$(tip34)" 2>/dev/null || { git -C "$S/t" fetch -q "$RT" orch/f/integration
git -C "$S/t" checkout -q --detach FETCH_HEAD; }
echo more > "$S/t/scripts/more.sh"; push34 "a hand commit"; org34; [ "$(draft34)" = True ] \
  || fail "o34b: a commit after ready wanted a draft (rc=$rc): $(why34)"
org34; org34; [ "$(calls34)" = "proof review proof review " ] && [ "$(draft34)" = True ] \
  || fail "o34b: the new tip wanted its own proof and review (rc=$rc): $(why34)"
org34; [ "$(draft34)" = False ] && [ "$(tolds34)" = 2 ] || fail "o34b: the new tip wanted ready and its own message (rc=$rc): $(why34)"
# c: GitHub's checks: a missing one waits, another commit's does not count, a green one goes on; past the wait it ends as a draft
ck34() { printf '[{"name":"e2e","head_sha":"%s","status":"%s","conclusion":%s}]' "$1" "$2" "$3" > "$HOME/gh.checks"; }
clean34; J='{"checks":["e2e"]}'; org34 "$J"; org34 "$J"; [ "$rc" = 0 ] && [ "$last" = "waiting: GitHub checks e2e" ] && [ -z "$(calls34)" ] \
  || fail "o34c: a missing check wanted a wait (rc=$rc): $(why34)"
ck34 "$M34" completed '"failure"'; org34 "$J"; [ "$last" = "waiting: GitHub checks e2e" ] \
  || fail "o34c: another commit's check must not count (rc=$rc): $(why34)"
ck34 "$(tip34)" in_progress null; org34 "$J"; [ "$last" = "waiting: GitHub checks e2e" ] || fail "o34c: a running check wanted a wait (rc=$rc): $(why34)"
ck34 "$(tip34)" completed '"success"'; org34 "$J"; [ "$(part34 checks green)" = 1 ] && [ -z "$(calls34)" ] \
  || fail "o34c: a green check wanted its result alone (rc=$rc): $(why34)"
# j: a check GitHub never ran is no finding: it waits, and past the wait a person is told, with no fix task and no agent
clean34; org34 "$J"
for e in skipped cancelled; do ck34 "$(tip34)" completed "\"$e\""; org34 "$J"; [ "$last" = "waiting: GitHub checks e2e ($e)" ] && [ -z "$(calls34)" ] \
  || fail "o34j: a $e check wanted a wait (rc=$rc): $(why34)"; done
printf '[{"id":7,"name":"e2e","head_sha":"%s","status":"completed","conclusion":"failure","output":{"annotations_count":1}}]' \
  "$(tip34)" > "$HOME/gh.checks"
echo '{"7":[{"message":"The job was not started because recent account payments have failed"}]}' > "$HOME/gh.annotations"
org34 "$J"; [ "$last" = "waiting: GitHub checks e2e (not started)" ] || fail "o34j: a check that never started wanted a wait (rc=$rc): $(why34)"
python3 -c 'import json,os; f=os.environ["HOME"]+"/gh.comments"; d=json.load(open(f))
for c in d: c["created_at"]="2026-01-02T00:00:00Z"
json.dump(d,open(f,"w"))'
org34 "$J"; org34 "$J"; m=$(told34); [ "$(part34 checks missing)" = 1 ] && [ "$(fixes34)" = 0 ] && [ -z "$(calls34)" ] && [ "$(draft34)" = True ] \
  && printf '%s\n' "$m" | grep -q '^- `e2e (not started)`$' || fail "o34j: past the wait it wanted a person and no fix task (rc=$rc): $(why34) $m"
rm -f "$HOME/gh.annotations"
# d: a failed check becomes one fix task on the integration branch, which the normal line runs; then every part runs again and it ends ready
clean34; org34 "$J"; ck34 "$(tip34)" completed '"failure"'; org34 "$J"; [ "$(part34 checks failed)" = 1 ] \
  || fail "o34d: a failed check wanted its result (rc=$rc): $(why34)"
org34 "$J"; t=$(git --git-dir="$RT" show orch/f/integration:.specs/features/f/tasks.md)
e=$(git --git-dir="$RT" show orch/f/integration:.specs/features/f/design.md)
[ "$rc" = 0 ] && [ "$(fixes34)" = 1 ] && printf '%s\n' "$t" | grep -q '^- \[ \] 3 \*\*Final fix 1: .*after: none — \[REQ-F-01\]' \
  && printf '%s\n' "$e" | grep -q '^- \*\*Touches:\*\* `scripts/limit.sh`$' && printf '%s\n' "$e" | grep -q '^> - `e2e`: failure' \
  || fail "o34d: wanted one fix task with its Touches and the finding (rc=$rc): $(why34) $t $e"
org34 "$J"; [ "$rc" = 4 ] || fail "o34d: the line wanted to build the fix task up to the bar (rc=$rc): $(why34)"
bar34; org34 "$J"; ck34 "$(tip34)" completed '"success"'; for _ in 1 2 3 4; do org34 "$J"; done; m=$(told34)
[ "$(draft34)" = False ] && [ "$(calls34)" = "proof review " ] && [ "$(tolds34)" = 1 ] && printf '%s\n' "$m" | grep -q '^- fixes made along the way: 1$' \
  || fail "o34d: the fixed story wanted ready with one fix and one message (rc=$rc): $(why34) $m"
nomerge34 || fail "o34: wanted no merge and main unchanged: $(cat "$GL")"
for f in prs issues comments events labels checks live nolabels remote; do rm -f "$HOME/gh.$f"; done
fi
if sect o35 "the final step (v510): two fixes at most, guarded files, nothing visible, the proof command, the budget, an incomplete PR text"; then
setup34 o35
# e: three findings in a row: two fix tasks, then a draft with one message that carries the finding
clean34; printf 'blocker\nblocker\nblocker\n' > "$S/review"; org34
for k in 1 2; do org34; org34; org34; [ "$(fixes34)" = "$k" ] || fail "o35e: blocker $k wanted fix task $k (rc=$rc): $(why34)"
  org34; [ "$rc" = 4 ] || fail "o35e: fix task $k wanted built (rc=$rc): $(why34)"; bar34; org34; done
org34; org34; org34; m=$(told34)
[ "$(fixes34)" = 2 ] && [ "$(draft34)" = True ] && [ "$(tolds34)" = 1 ] && printf '%s\n' "$m" | head -n 1 | grep -q '^\*\*Not ready' \
  && printf '%s\n' "$m" | grep -q 'the second fails' \
  || fail "o35e: a third finding wanted a draft and one message (rc=$rc): $(why34) $m"
n34=$(calls34); org34; [ "$rc" = 0 ] && [ "$(calls34)" = "$n34" ] && [ "$(tolds34)" = 1 ] || fail "o35e: the ended step wanted nothing new (rc=$rc): $(why34)"
# f: a finding in guarded files alone goes to no agent; a story with nothing visible is ready and says so first, with no command run
clean34; echo nothing > "$S/proof"; printf 'guarded\n' > "$S/review"; for _ in 1 2 3 4; do org34; done
[ "$(fixes34)" = 0 ] && [ "$(draft34)" = True ] && [ "$(tolds34)" = 1 ] || fail "o35f: a guarded finding wanted a draft and no fix task (rc=$rc): $(why34)"
clean34; echo nothing > "$S/proof"; for _ in 1 2 3 4; do org34; done
[ "$(draft34)" = False ] && [ ! -e "$S/proved" ] && told34 | sed -n 2p | grep -q '^Not proven on the app' \
  || fail "o35f: nothing visible wanted ready, said so (rc=$rc): $(why34) $(told34)"
# g: the command: failing after goes back to the check's author once, then it is a finding; passing before twice is no proof, with one more check asked for; any
#    other exit is a broken command: a hold at the operations manager and no fix task
clean34; printf '1\n1\n' > "$S/rc"; org34; org34; [ "$(part34 proof failed)" = 1 ] && [ "$(calls34)" = "proof proof " ] \
  || fail "o35g: exit 1 wanted a finding (rc=$rc): $(why34)"
org34; [ "$(fixes34)" = 1 ] || fail "o35g: a failed proof wanted a fix task (rc=$rc): $(why34)"
clean34; printf '1\n0\n' > "$S/rc"; org34; org34; [ "$(part34 proof proven)" = 1 ] && [ "$(calls34)" = "proof proof " ] \
  && jq15 comments '"".join(c["body"] for c in d)' | grep -q 'its author replaced it' \
  || fail "o35g: a wrong check, then a right one, wanted a proof that says so (rc=$rc): $(why34)"
org34; [ "$(fixes34)" = 0 ] && [ "$(part34 review clean)" = 1 ] || fail "o35g: a replaced check wanted no fix task (rc=$rc): $(why34)"
clean34; printf '3\n3\n' > "$S/rc"; org34; org34; [ "$(part34 proof unclear)" = 1 ] && [ "$(calls34)" = "proof proof " ] \
  || fail "o35g: exit 3 twice wanted no proof (rc=$rc): $(why34)"
org34; [ "$(draft34)" = True ] && [ "$(tolds34)" = 1 ] && [ "$(fixes34)" = 0 ] || fail "o35g: no proof wanted a person, not a fix task (rc=$rc): $(why34)"
clean34; echo 7 > "$S/rc"; org34; org34; [ "$rc" = 1 ] && printf '%s\n' "$out" | grep -q 'the proof command did not work: it exited 7' && [ "$(fixes34)" = 0 ] \
  && [ "$(calls34)" = "proof " ] || fail "o35g: a broken command wanted a hold and no fix task (rc=$rc): $(why34)"
# h: the budget: spent between proof and review it waits with one comment; with more, the next pass runs the review alone
clean34; org34; org34; python3 "$F/seed.py" journal 20260101T000000-11 '[{"event":"organize_stage","issue":100},{"event":"usage","total_cost_usd":3}]'
usd34=3; org34; usd34=; [ "$rc" = 3 ] && [ "$(calls34)" = "proof " ] \
  && jq15 comments '"".join(c["body"] for c in d)' | grep -q 'story budget: 3.00 of 3 USD spent' \
  || fail "o35h: a spent budget wanted a wait before the review (rc=$rc): $(why34)"
org34; [ "$(calls34)" = "proof review " ] || fail "o35h: with budget again the review alone (rc=$rc): $(why34)"
# i: a PR text that lacks a part, or a provenance.py that refuses, is never ready
clean34; printf 'noparts\n' > "$S/review"; org34; org34; org34; [ "$(calls34)" = "proof review reformat " ] \
  || fail "o35i: a review without the PR text wanted one reformat (rc=$rc): $(why34)"
python3 -c 'import json,os; f=os.environ["HOME"]+"/gh.prs"; d=json.load(open(f))
d[-1]["body"]=d[-1]["body"].replace("**Not in this PR:** None.",""); json.dump(d,open(f,"w"))'
org34; [ "$(draft34)" = True ] && told34 | grep -q 'the PR text is not complete' || fail "o35i: a missing part wanted a draft (rc=$rc): $(why34)"
nomerge34 || fail "o35: wanted no merge and main unchanged: $(cat "$GL")"
! { grep -v '^token: ' "$GL"; cat "$HOME/gh.prs" "$HOME/gh.comments" "$W"/journal/*; } | grep -qF -e tok-secret-o35 -e tok-box-secret \
  || fail "o35: a token reached the gh log, a PR, a comment or the journal"
for f in prs issues comments events labels checks live nolabels remote; do rm -f "$HOME/gh.$f"; done
fi
