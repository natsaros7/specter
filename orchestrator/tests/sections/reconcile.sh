if sect o17 "resume: the journal and the platform decide the start (design.md Slice 2 rows, #157)"; then
S="$TMP/o17"; mkdir -p "$S"; cp "$F/gh" "$FB/gh"; GL="$HOME/gh.log"; TK=tok-secret-o17; printf '%s\n' "$TK" > "$HOME/tok.out";
  rm -f "$HOME/tok.rc" "$HOME/gh.labels"
c17() { [ -z "${O17_CASE:-}" ] || [ "$O17_CASE" = "$1" ]; }  # O17_CASE=<letter> runs one case
# a git that logs its argv and, with $HOME/git.killpush, kills the orchestrator once the push is made
printf '#!/bin/sh\nprintf "%%s\\n" "$*" >> "$HOME/git.log"\ncase " $* " in *" branch orch/f/task-1 "*) [ ! -f "$HOME/git.mkrem" ] || %s --git-dir="$(cat "$HOME/gh.remote")" update-ref refs/heads/orch/f/task-1 "$(cat "$HOME/git.mkrem")";; esac\n%s "$@"; rc=$?\ncase " $* " in *" push "*/task-1:*) [ ! -f "$HOME/git.killpush" ] || kill -9 $PPID;; esac\nexit $rc\n' "$(command -v git)" "$(command -v git)" > "$FB/git"; chmod +x "$FB/git"
clean17() {
  for f in prs issues comments nolabels failcreate failpatch failedit failissue events killafter killbefore; do rm -f "$HOME/gh.$f"; done
  rm -f "$HOME/git.killpush" "$HOME/git.mkrem" "$GL" "$HOME/git.log"; rm -rf "$W/journal" "$W/work" "$W/runs" "$W/STOP"
  [ -z "${RMT:-}" ] || git --git-dir="$RMT" update-ref -d refs/heads/orch/f/task-1 2>/dev/null || true
}
sd17() { python3 "$F/seed.py" "$@"; }
nodisp17() { ! printf '%s\n' "$jr" | grep -q '"event": "dispatch"'; }
nowrite17() { ! cat "$GL" "$HOME/git.log" 2>/dev/null | grep -qE -- '-X (POST|PATCH)|issue create|issue edit|pr create| push '; }
esc17() { printf '%s\n' "$jr" | grep '"event": "escalated"' | grep -qF "$1"; }
# gone17 <kind> <case>: exit 1 with that escalation kind, nothing dispatched, nothing written
gone17() { [ "$rc" = 1 ] && nodisp17 && nowrite17 && esc17 "$1" || fail "o17$2: wanted exit 1 ($1), no dispatch, no write (rc=$rc): $out"; }
# reset17 <case>: the task starts again from scratch: a reset line, then its first dispatch (the reviewer fake fails, so it ends there)
reset17() { printf '%s\n' "$jr" | grep -q '"event": "reset"' && printf '%s\n' "$jr" | grep -q '"event": "dispatch"' \
  || fail "o17$1: wanted a reset line and a fresh run (rc=$rc): $out $jr"; }
ok17() { cfg6 gen.sh edit.sh "/bin/sh $F/rv.sh clean"; plat13; }
# the hand-made states share one sandbox HM, its remote HMR and one commit H the branch can point at
fx "$S/hm" 'test -f edited.txt'; mkremote "$S/hm"; HM="$S/hm"; HMR=$RMT; HMP=$PLAT
H=$(git -C "$HM" -c user.name=t -c user.email=t@t commit-tree 'HEAD^{tree}' -p HEAD -m seed)
hm17() { clean17; RMT=$HMR; PLAT=${PLATX:-$HMP}; cfg6 gen.sh edit.sh "/bin/sh $F/fail.sh"; plat13; clean17; }
hbranch17() { git -C "$HM" push -q "$HMR" "$H:refs/heads/orch/f/task-1"; }
PUSHED='{"event":"pushed","branch":"orch/f/task-1","repo":"o/r","head":"'$H'"}'
JPR='[{"event":"task_start","pid":1,"lstart":"x"},'$PUSHED',{"event":"pr_opened","branch":"orch/f/task-1"}]'
JESC='[{"event":"task_start","pid":1,"lstart":"x"},{"event":"escalated","reason":"r","round":0,"category":"decision needed","action":"a"}]'
HMPR='{"headRefOid":"'$H'"}'
ev17() { sd17 events "$1" "$2"; rerun17 "$HM"; }
# kept17 <run id>: the kept escalation.md of that run
kept17() { mkdir -p "$W/work/$1";
  printf '# Escalation: f task 1\n\n## What happened\n\n- reason: leak %s/x\n\n## Do this\n\nfix it\n\n## Evidence\n\nnone\n\n## Paths\n\n- run: %s\nworktree: /secret/wt\n' "$HOME" "$1" > "$W/work/$1/escalation.md"; }
EV='"created_at":"2026-01-02T00:00:0'
CN='{"event":"closed",'$EV'0Z","actor":{"login":"nik"}}'; DN='{"event":"head_ref_deleted",'$EV'1Z","actor":{"login":"nik"}}'
CB='{"event":"closed",'$EV'5Z","actor":{"login":"factory[bot]"}}'; DB='{"event":"head_ref_deleted",'$EV'6Z","actor":{"login":"factory[bot]"}}'
CM='{"event":"closed",'$EV'0Z","actor":{"login":"mallory"}}'; CNL='{"event":"closed",'$EV'8Z","actor":{"login":"nik"}}'
LAB='{"event":"labeled","label":{"name":"specter:escalated"},'$EV'0Z","actor":{"login":"factory[bot]"}}'
unl() { printf '{"event":"unlabeled","label":{"name":"specter:escalated"},"created_at":"2026-01-02T00:00:09Z","actor":%s}' "$1"; }

if c17 a; then clean17  # row 3: killed after the journaled push, before the PR create: the rerun creates the PR from the kept pr.md
fx "$S/a" 'test -f edited.txt'; mkremote "$S/a"; ok17; echo "pr create" > "$HOME/gh.killbefore"; task14 "$S/a"
[ "$rc" != 0 ] && [ "$rc" != 1 ] && printf '%s\n' "$jr" | grep -q '"event": "pushed"' && ! printf '%s\n' "$jr" | grep -q '"event": "pr_opened"' && [ "$(prs14)" = 0 ] \
  || fail "o17a: the killed run wanted a journaled push and no PR (rc=$rc prs=$(prs14)): $out $(ls "$W/journal"; tail -n 3 "$W"/journal/*.jsonl | cut -c1-200)"
rm -f "$HOME/gh.killbefore"; rerun17 "$S/a"
head=$(git -C "$S/a" rev-parse orch/f/task-1)
[ "$rc" = 0 ] && nodisp17 && [ "$(prs14)" = 1 ] && printf '%s\n' "$jr" | grep -q '"row": 3' && jq15 prs 'd[0]["body"]' | grep -qxF "<!-- specter:bot obj=pr task=f/1 head=$head -->" \
  && [ "$(jq15 comments 'len([c for c in d if c["issue"]==7])')" = 1 ] && jq15 comments '[c for c in d if c["issue"]==7][0]["body"]' | grep -q '^- task 1: in review' \
  || fail "o17a: the rerun wanted exit 0, no dispatch, one PR with its marker, one plan comment saying in review (rc=$rc): $out $jr"
! grep -- '^--- ' "$GL" | grep -qF "$TK" && ! grep -qF "$TK" "$HOME/git.log" || fail "o17a: the token is on an argv"
rerun17 "$S/a"; [ "$rc" = 0 ] && nodisp17 && nowrite17 && [ "$(prs14)" = 1 ] && printf '%s\n' "$jr" | grep -q '"row": 6' \
  || fail "o17a: a third run wanted row 6, no write (rc=$rc): $out"
fi
if c17 a2; then clean17  # killed between the push and its journal line: the branch is unexplained, so the rerun escalates and writes nothing
fx "$S/a2" 'test -f edited.txt'; mkremote "$S/a2"; ok17; touch "$HOME/git.killpush"; task14 "$S/a2"; rm -f "$HOME/git.killpush"
[ "$rc" != 0 ] && [ "$rc" != 1 ] && [ -n "$(git --git-dir="$RMT" rev-parse -q --verify refs/heads/orch/f/task-1)" ] \
  || fail "o17a2: the killed run wanted a pushed branch (rc=$rc): $out"
rerun17 "$S/a2"; gone17 unexpected a2
fi
if c17 b; then clean17  # row 4: killed after the PR create: the rerun adopts the PR and finishes its follow-up
fx "$S/b" 'test -f edited.txt'; mkremote "$S/b"; cfg6 "/bin/sh $F/leak.sh bullet" edit.sh "/bin/sh $F/rv.sh clean"; plat13;
  echo "pr create" > "$HOME/gh.killafter"; task14 "$S/b"
[ "$rc" != 0 ] && [ "$rc" != 1 ] && [ "$(prs14)" = 1 ] && ! printf '%s\n' "$jr" | grep -q '"event": "pr_opened"' \
  || fail "o17b: the killed run wanted a PR and no pr_opened line (rc=$rc): $out"
rm -f "$HOME/gh.killafter"; rerun17 "$S/b"
[ "$rc" = 0 ] && nodisp17 && [ "$(prs14)" = 1 ] && printf '%s\n' "$jr" | grep -q '"event": "pr_adopted"' && [ "$(jq15 issues 'len(d)')" = 1 ] \
  && [ "$(jq15 comments 'len([c for c in d if c["issue"]==1])')" = 1 ] && [ "$(jq15 comments 'len([c for c in d if c["issue"]==7])')" = 1 ] \
  || fail "o17b: the rerun wanted PR adopted, one follow-up and its link, one plan comment, no dispatch (rc=$rc): $out $jr"
fi
if c17 c; then clean17  # killed after the escalation label: the rerun posts the missing comment once and exits 1
fx "$S/c" 'test -f edited.txt';
  printf 'import sys\nprint("### Readiness")\nprint("- verdict: not ready (1 failed)")\nsys.exit(1)\n' > "$S/c/.specs/kit/scripts/ready.py"
git -C "$S/c" -c user.name=t -c user.email=t@t commit -qam rd; mkremote "$S/c"; ok17; echo "issue edit" > "$HOME/gh.killafter"; task14 "$S/c"
[ "$rc" != 0 ] && [ "$rc" != 1 ] && [ "$(jq15 prs 'len(d[0]["labels"])')" = 1 ] && [ "$(jq15 comments 'len([c for c in d if "obj=escalation" in c["body"]])')" = 0 ] \
  || fail "o17c: the killed run wanted the label and no comment (rc=$rc): $out $(tail -c 600 "$HOME/gh.comments")"
rm -f "$HOME/gh.killafter"; rerun17 "$S/c"
[ "$rc" = 1 ] && nodisp17 && [ "$(prs14)" = 1 ] && [ "$(jq15 prs 'len(d[0]["labels"])')" = 1 ] && [ "$(jq15 comments 'len([c for c in d if "obj=escalation" in c["body"]])')" = 1 ] \
  && ! jq15 comments '[c for c in d if "obj=escalation" in c["body"]][0]["body"]' | grep -q '^## Paths' \
  || fail "o17c: the rerun wanted one label and one escalation comment, exit 1 (rc=$rc): $out"
rerun17 "$S/c"; [ "$rc" = 1 ] && nodisp17 && nowrite17 || fail "o17c: a third run wanted exit 1 and no write (rc=$rc): $out"
fi
if c17 d; then  # rows 9, 10 and 12: a closed PR whose branch remains, a branch nothing explains, a dead PID: each escalates and writes nothing
hm17; sd17 journal 20260101T000000-1 "$JPR"; sd17 pr "$HMPR";
  python3 -c 'import json,os; f=os.environ["HOME"]+"/gh.prs"; d=json.load(open(f)); d[0]["state"]="CLOSED"; json.dump(d,open(f,"w"))'
hbranch17; rerun17 "$HM"; gone17 decision d-closed
hm17; hbranch17; rerun17 "$HM"; gone17 unexpected d-branch
hm17; sd17 journal 20260101T000000-1 "[{\"event\":\"task_start\",\"pid\":$(sh -c 'echo $$'),\"lstart\":\"Mon Jan  1 00:00:00 2026\"}]"; rerun17 "$HM";
  gone17 interrupted d-dead
printf '%s\n' "$jr" | grep '"event": "escalated"' | grep -qF 'delete' \
  || fail "o17d-dead: the message must name the clear step (delete that run's journal file): $jr"
hm17; sd17 journal 20260101T000000-1 "[{\"event\":\"task_start\",\"pid\":$$,\"lstart\":\"Mon Jan  1 00:00:00 2000\"}]"; rerun17 "$HM";
  gone17 interrupted d-reused
hm17; sd17 journal 20260101T000000-1 "[{\"event\":\"task_start\",\"pid\":$$,\"lstart\":\"$(ps -o lstart= -p $$ | sed 's/^ *//;s/ *$//')\"}]"; rerun17 "$HM"
[ "$rc" = 0 ] && nodisp17 && nowrite17 && printf '%s\n' "$out" | grep -q 'running' \
  || fail "o17d-alive: a live PID with its start time wanted exit 0, running, no write (rc=$rc): $out"
fi
if c17 e; then  # rows 8 and 8a: a closed PR with its branch gone starts afresh only when a listed maintainer, never the bot, did both and cleared any label
HE='{"login":"nik"}'; HB='{"login":"factory[bot]"}'
e17() { hm17; sd17 journal 20260101T000000-1 "$JPR"; sd17 pr "$HMPR";
  python3 -c 'import json,os; f=os.environ["HOME"]+"/gh.prs"; d=json.load(open(f)); d[0]["state"]="CLOSED"; json.dump(d,open(f,"w"))'; ev17 1 "$1"; }
e17 "[[$CN,$DN]]"; reset17 e-maintainer
e17 "[[$CB,$DN]]"; gone17 unexpected e-bot-closed
e17 "[[$CN,$DB]]"; gone17 unexpected e-bot-deleted
PLATX=$(printf '%s' "$HMP" | sed 's/"nik"\]/"nik", "factory[bot]"]/')  # the bot listed among the maintainers still never counts as one
e17 "[[$CB,$DN]]"; gone17 unexpected e-bot-listed-closed
e17 "[[$CN,$DB]]"; gone17 unexpected e-bot-listed-deleted
PLATX=
e17 "[[$CM,$DN]]"; gone17 unexpected e-unlisted
e17 "[[$CN]]"; gone17 unexpected e-no-delete-event
e17 "[[{\"event\":\"closed\",\"created_at\":\"2026-01-02T00:00:00Z\",\"actor\":null},$DN]]"; gone17 unexpected e-no-actor
e17 "[[$CN,$DN],[$CB]]"; gone17 unexpected e-two-pages-newest-bot
e17 "[[$CB,$DN],[$CNL]]"; reset17 e-two-pages-newest-maintainer
e17 "[[$CNL],[$CB,$DN]]"; reset17 e-out-of-order-by-time
e17 "[[$LAB,$CN,$DN]]"; gone17 unexpected e-labelled-never-cleared
e17 "[[$LAB,$CN,$DN,$(unl "$HE")]]"; reset17 e-label-cleared-by-maintainer
e17 "[[$LAB,$CN,$DN,$(unl "$HB")]]"; gone17 unexpected e-label-cleared-by-bot
# after the reset the old closed PR no longer counts: a later run starts fresh (row 15) instead of reading it as a closure again
hm17; sd17 journal 20260101T000000-1 "$JPR"; sd17 pr "$HMPR";
  python3 -c 'import json,os; f=os.environ["HOME"]+"/gh.prs"; d=json.load(open(f)); d[0]["state"]="CLOSED"; json.dump(d,open(f,"w"))'
sd17 journal 20260102T000000-2 '[{"event":"reset","feature":"f","n":1,"repo":"o/r","ts":"2026-01-02T00:00:00Z"},{"event":"task_start","pid":1,"lstart":"x"},{"event":"stopped","reason":"x"}]'
sd17 events 1 "[[$CB,$DN]]"; rerun17 "$HM"
printf '%s\n' "$jr" | grep -q '"row": 15' && printf '%s\n' "$jr" | grep -q '"event": "dispatch"' \
  || fail "o17e: a PR from before the reset must not count (rc=$rc): $out"
fi
if c17 f; then  # row 13: the escalation never reached the platform: posted from the kept escalation.md (no Paths), exit 1, no dispatch, once
hm17; sd17 journal 20260101T000000-7 "$JESC"; kept17 20260101T000000-7; rerun17 "$HM"
[ "$rc" = 1 ] && nodisp17 && [ "$(jq15 issues 'len(d)')" = 1 ] && [ "$(jq15 issues 'd[0]["labels"][0]["name"]')" = specter:escalated ] \
  && jq15 issues 'd[0]["body"]' | grep -qxF '<!-- specter:bot obj=escalation task=f/1 run=20260101T000000-7 -->' && jq15 issues 'd[0]["body"]' | grep -q '^## What happened' \
  && ! jq15 issues 'd[0]["body"]' | grep -qE '^## Paths|worktree:' && ! jq15 issues 'd[0]["body"]' | grep -qF "$HOME" \
  || fail "o17f: row 13 wanted one labelled, marked issue without Paths, exit 1 (rc=$rc): $out"
rerun17 "$HM"; [ "$rc" = 1 ] && nodisp17 && nowrite17 && [ "$(jq15 issues 'len(d)')" = 1 ] \
  || fail "o17f: a rerun wanted exit 1, no dispatch, no write (rc=$rc): $out"
fi
if c17 g; then  # row 14 and 14a: the label gone from the run's item: a listed maintainer resets, anyone else escalates; an earlier run's cleared item clears nothing
ITEM='{"body":"x\n\n<!-- specter:bot obj=escalation task=f/1 run=20260101T000000-7 -->\n"}'
g17() { hm17; sd17 journal 20260101T000000-7 "$JESC"; sd17 issue "$ITEM"; [ -z "${1:-}" ] || sd17 events 100 "$1"; rerun17 "$HM"; }
g17 "[[$(unl '{"login":"nik"}')]]"; reset17 g-maintainer
g17 "[[$(unl '{"login":"factory[bot]"}')]]"; gone17 unexpected g-bot
g17 "[[$(unl '{"login":"mallory"}')]]"; gone17 unexpected g-unlisted
g17; gone17 unexpected g-no-event
hm17; sd17 journal 20260101T000000-7 "$JESC"; sd17 journal 20260102T000000-8 "$JESC"; sd17 issue "$ITEM";
  sd17 events 100 "[[$(unl '{"login":"nik"}')]]"; kept17 20260102T000000-8; rerun17 "$HM"
[ "$rc" = 1 ] && nodisp17 && [ "$(jq15 issues 'len(d)')" = 2 ] && jq15 issues 'd[1]["body"]' | grep -qF 'run=20260102T000000-8' \
  || fail "o17g: an earlier run's cleared item must not clear a later run (rc=$rc): $out"
fi
if c17 h; then  # row 2 and STOP: an escalated item, open or closed, issue or PR, holds the task; STOP wins over it
IT='{"labels":["specter:escalated"],"body":"x\n\n<!-- specter:bot obj=escalation task=f/1 run=zz -->\n"}'
hm17; sd17 issue "$IT"; rerun17 "$HM"; gone17 decision h-open
hm17; sd17 issue "$IT";
  python3 -c 'import json,os; f=os.environ["HOME"]+"/gh.issues"; d=json.load(open(f)); d[0]["state"]="closed"; json.dump(d,open(f,"w"))';
  rerun17 "$HM"; gone17 decision h-closed
hm17; sd17 journal 20260101T000000-1 "$JPR"; sd17 pr '{"headRefOid":"'$H'","state":"CLOSED","labels":[{"name":"specter:escalated"}]}'; rerun17 "$HM";
  gone17 decision h-pr
hm17; sd17 issue "$IT"; sd17 journal 20260101T000000-1 "$JPR"; sd17 pr "$HMPR"; hbranch17; mkdir -p "$W"; : > "$W/STOP"; keepstop=1; rerun17 "$HM"; keepstop=
[ "$rc" = 3 ] && nowrite17 && nodisp17 || fail "o17h: STOP must win over an escalated item and a PR (rc=$rc): $out"
fi
if c17 i; then  # rows 5, 6, 7, 10 and the last: a bot PR with no journal; merged; a journaled push whose branch is gone; a state nothing explains
hm17; sd17 pr "$HMPR"; hbranch17; rerun17 "$HM"; gone17 unexpected i-no-journal
hm17; sd17 journal 20260101T000000-1 "$JPR"; sd17 pr '{"headRefOid":"'$H'","state":"MERGED"}'; rerun17 "$HM"
[ "$rc" = 0 ] && nodisp17 && nowrite17 || fail "o17i: a merged PR wanted exit 0, no write (rc=$rc): $out"
hm17; sd17 journal 20260101T000000-1 "$JPR"; rerun17 "$HM"; gone17 unexpected i-push-gone
hm17; sd17 journal 20260101T000000-1 '[{"event":"task_start","pid":1,"lstart":"x"},{"event":"pr_opened"}]'; rerun17 "$HM";
  gone17 unexpected i-interrupted-after-pr-opened
hm17; sd17 journal 20260101T000000-1 "$JPR"; sd17 pr "$HMPR"; sd17 pr "$HMPR"; hbranch17; rerun17 "$HM"; gone17 unexpected i-two-prs
fi
if c17 l; then clean17  # a run that escalates after the claim but before its setup is still the reconciler's: a non-maintainer clearing its label never restarts it
fx "$S/l" 'test -f edited.txt'; mkremote "$S/l"; ok17; mkdir "$S/l.git"; task14 "$S/l"
[ "$rc" = 1 ] && [ "$(jq15 issues 'len(d)')" = 1 ] && [ "$(jq15 issues 'd[0]["labels"][0]["name"]')" = specter:escalated ] && nodisp17 \
  && printf '%s\n' "$jr" | grep '"event": "task_start"' | grep -q '"base": "[0-9a-f]\{40\}"' \
  || fail "o17l: the first run wanted one labelled issue, no dispatch, a task_start with its base (rc=$rc): $out"
rmdir "$S/l.git"; python3 -c 'import json,os; f=os.environ["HOME"]+"/gh.issues"; d=json.load(open(f)); d[0]["labels"]=[]; json.dump(d,open(f,"w"))'
sd17 events 100 "[[$(unl '{"login":"mallory"}')]]"; rerun17 "$S/l"; gone17 unexpected l
fi
if c17 m; then clean17  # a draft whose escalation post failed after the PR was recreated: the rerun posts it (row 13), it never reads as in review
fx "$S/m" 'test -f edited.txt';
  printf 'import sys\nprint("### Readiness")\nprint("- verdict: not ready (1 failed)")\nsys.exit(1)\n' > "$S/m/.specs/kit/scripts/ready.py"
git -C "$S/m" -c user.name=t -c user.email=t@t commit -qam rd; mkremote "$S/m"; ok17; echo "pr create" > "$HOME/gh.killbefore"; task14 "$S/m";
  rm -f "$HOME/gh.killbefore"
touch "$HOME/gh.failedit"; rerun17 "$S/m"; rm -f "$HOME/gh.failedit"
[ "$rc" = 1 ] && nodisp17 && [ "$(prs14)" = 1 ] && [ "$(jq15 prs 'len(d[0]["labels"])')" = 0 ] \
  && printf '%s\n' "$jr" | grep -q '"event": "escalation_post_failed"' || fail "o17m: the recreate wanted a draft, a failed post, exit 1 (rc=$rc): $out"
rerun17 "$S/m"
[ "$rc" = 1 ] && nodisp17 && [ "$(jq15 prs 'len(d[0]["labels"])')" = 1 ] && [ "$(jq15 comments 'len([c for c in d if "obj=escalation" in c["body"]])')" = 1 ] && printf '%s\n' "$jr" | grep -q '"row": 13' \
  || fail "o17m: the next run wanted row 13 to post the label and one comment (rc=$rc): $out $jr"
fi
if c17 n; then clean17  # a claim that fails posts no escalation: it is no run the reconciler holds, so the rerun is a fresh start (row 15), never row 13
fx "$S/n" 'test -f edited.txt'; mkremote "$S/n"; ok17
sd17 comments '{"issue":7,"body":"### Plan: f\n\n- task 1: claimed (run old)\n\n<!-- specter:bot obj=plan task=f -->\n"}'
touch "$HOME/gh.failpatch"; task14 "$S/n" keep; rm -f "$HOME/gh.failpatch"
[ "$rc" = 1 ] && nodisp17 && [ ! -e "$HOME/gh.issues" ] && ! printf '%s\n' "$jr" | grep -q '"event": "task_start"' && [ "$(jq15 comments 'len([c for c in d if "obj=escalation" in c["body"]])')" = 0 ] \
  || fail "o17n: a failed claim wanted exit 1, no escalation posted, no task_start (rc=$rc): $out"
rerun17 "$S/n"; printf '%s\n' "$jr" | grep -q '"row": 15' && printf '%s\n' "$jr" | grep -q '"event": "task_start"' \
  || fail "o17n: the rerun wanted row 15, a fresh start (rc=$rc): $out $jr"
fi
if c17 j; then clean17  # #157, #407: a ticked prerequisite blocks only while an orch/ PR of it is open and none is merged
fx "$S/j" 'test -f edited.txt';
  printf '# F-1 — Tasks\n\n- [x] 1 first — [REQ-F-01]\n- [ ] 2 second · after: 1 — [REQ-F-01]\n' > "$S/j/.specs/features/f/tasks.md"
git -C "$S/j" -c user.name=t -c user.email=t@t commit -qam tick; mkremote "$S/j"; cfg6 gen.sh edit.sh "/bin/sh $F/fail.sh"; plat13; tn=2
pr17() { sd17 pr '{"headRefOid":"'$(printf '0%.0s' $(seq 40))'","state":"'$1'"}'; }
# open: exit 2 naming the task and its open PR; an open one beside a closed one too
for sts in OPEN "CLOSED OPEN"; do
  clean17; for st in $sts; do pr17 "$st"; done; task14 "$S/j" keep; o=$(jq15 prs '[p["number"] for p in d if p["state"] == "OPEN"][0]')
  [ "$rc" = 2 ] && nodisp17 && nowrite17 && printf '%s\n' "$out" | grep -qF "task 1 (open PR #$o)" \
  || fail "o17j: prerequisite PRs '$sts' wanted exit 2 naming task 1 and open PR #$o (rc=$rc): $out"
done
# #407: closed unmerged (a ported mirror PR) no longer blocks: the tick at the base is the record
clean17; pr17 CLOSED; task14 "$S/j" keep
printf '%s\n' "$jr" | grep -q '"event": "dispatch"' || fail "o17j: a CLOSED prerequisite PR wanted the run to go on (rc=$rc): $out"
clean17; sd17 pr '{"headRefOid":"'$(printf '0%.0s' $(seq 40))'","state":"MERGED"}'; task14 "$S/j" keep
printf '%s\n' "$jr" | grep -q '"event": "dispatch"' || fail "o17j: a merged prerequisite wanted the run to go on (rc=$rc): $out"
# a prerequisite's PR is looked up by its own head, one call each, never as a page of everything
grep -qF -- 'pr list --state all --json state,number --head orch/f/task-1' "$GL" && ! grep -qF -- '--limit' "$GL" \
  || fail "o17j: wanted one lookup by head per prerequisite: $(grep -- '^--- pr list' "$GL")"
# a ticked prerequisite with no PR at all is a maintainer's tick (a DECISION task has no orch/ PR): it counts
fx "$S/j2" 'test -f edited.txt';
  printf '# F-1 — Tasks\n\n- [x] 1 DECISION pick the library — [REQ-F-01]\n- [ ] 2 second · after: 1 — [REQ-F-01]\n' > "$S/j2/.specs/features/f/tasks.md"
git -C "$S/j2" -c user.name=t -c user.email=t@t commit -qam tick; mkremote "$S/j2"; cfg6 gen.sh edit.sh "/bin/sh $F/fail.sh"; plat13; clean17;
  task14 "$S/j2" keep
printf '%s\n' "$jr" | grep -q '"event": "dispatch"' || fail "o17j: a DECISION prerequisite ticked with no PR wanted the run to go on (rc=$rc): $out"
tn=
fi
if c17 p; then clean17  # a refused push leaves the local orch/ branch: the reset rerun reuses it (stale, off the remote)
fx "$S/p" 'test -f edited.txt'; mkremote "$S/p"; ok17
printf '#!/bin/sh\nexit 1\n' > "$RMT/hooks/pre-receive"; chmod +x "$RMT/hooks/pre-receive"; task14 "$S/p"
git -C "$S/p" rev-parse -q --verify refs/heads/orch/f/task-1 >/dev/null && ! git --git-dir="$RMT" rev-parse -q --verify refs/heads/orch/f/task-1 >/dev/null && esc17 'git push of' \
  || fail "o17p: the refused push wanted a local branch, none on the remote, an infra escalation (rc=$rc): $out"
rm -f "$RMT/hooks/pre-receive"
python3 -c 'import json,os; f=os.environ["HOME"]+"/gh.issues"; d=json.load(open(f)); d[0]["labels"]=[]; json.dump(d,open(f,"w"))'  # the maintainer removes the label
sd17 events "$(jq15 issues 'd[0]["number"]')" "[[$(unl '{"login":"nik"}')]]"; rerun17 "$S/p"
[ "$rc" = 0 ] && printf '%s\n' "$jr" | grep -q '"event": "reset"' && [ -n "$(git --git-dir="$RMT" rev-parse -q --verify refs/heads/orch/f/task-1)" ] \
  || fail "o17p: the reset rerun wanted exit 0 and its branch on the remote, not a collision (rc=$rc): $out"
fi
if c17 q; then clean17  # the same local branch, but the remote holds one too: nothing is forced, the run escalates
fx "$S/q" 'test -f edited.txt'; mkremote "$S/q"; ok17
OLD=$(git -C "$S/q" -c user.name=t -c user.email=t@t commit-tree 'HEAD^{tree}' -p HEAD -m other); git -C "$S/q" branch orch/f/task-1 "$OLD"
git -C "$S/q" push -q "$RMT" "$OLD:refs/heads/seed"; echo "$OLD" > "$HOME/git.mkrem"  # the remote gets the branch after the resume check, before the run's own git branch
task14 "$S/q"
[ "$rc" = 1 ] && esc17 'already exists' && [ "$(git -C "$S/q" rev-parse orch/f/task-1)" = "$OLD" ] && [ "$(git --git-dir="$RMT" rev-parse refs/heads/orch/f/task-1)" = "$OLD" ] \
  || fail "o17q: a branch on the remote wanted an escalation and both tips untouched (rc=$rc): $out"
fi
if c17 r; then clean17  # #240: a long refused-push reason keeps its head and tail, and "Do this" names the ruleset and the branch
fx "$S/r" 'test -f edited.txt'; mkremote "$S/r"; ok17
printf '#!/bin/sh\necho "remote: START-MARK $(printf "x%%.0s" $(seq 900))" >&2\necho "remote: push declined due to repository rule violations" >&2\nexit 1\n' > "$RMT/hooks/pre-receive"; chmod +x "$RMT/hooks/pre-receive"; task14 "$S/r"
esc=$(cat "$W"/work/*/escalation.md); bd=$(jq15 issues 'd[0]["body"]')
for t in "$esc" "$bd"; do
  printf '%s\n' "$t" | grep -q 'START-MARK' && printf '%s\n' "$t" | grep -q 'failed to push some refs' && printf '%s\n' "$t" | grep -qF '…' \
    && printf '%s\n' "$t" | grep -iq 'ruleset.*orch/f/integration' || fail "o17r: the reason wanted both ends around a marker and a ruleset action naming the branch (rc=$rc): $t"
done
(cd "$O" && python3 -c '
import escalation
a = lambda r: escalation.action("infra", "", r)[1].lower()
P = "git push of orch/f/task-9 failed: "
assert "network: rerun when online" in a(P + "fatal: unable to access x: Could not resolve host: github.com"), a(P + "Could not resolve host")
assert "network: rerun when online" in a("gh api GET issues failed (exit 1) Could not resolve host")
assert "orch/f/task-9" in a("git branch orch/f/task-9 failed: fatal: x")
r = a(P + "remote: error: GH013: Repository rule violations found (push protection: secret)")
assert "ref_name" not in r and "orch/f/task-9" in r and "read the remote" in r, r
# text an agent or the remote controls, outside the orchestrator\x27s own prefix, gets the generic action
for x in ("git push failed: rule violation orch/evil-x/y", "trust check failed to run: Could not resolve host", "reviewer exited 1 Could not resolve host",
          "dispatch failed (x): rule violation orch/evil-x/y"):
    assert a(x) == "fix the cause named in the reason.", (x, a(x))
import subprocess, task
from pathlib import Path
from platform_gh import PlatformError
class S: pass
st = S(); st.feature, st.n, st.round, st.dispatches, st.sandbox, st.outputs, st.last_report = "f", 1, 0, 0, "/x", [], ""
st.body = lambda t: t; st.journal = S(); st.journal.path = Path("run-1"); st.journal.rows = []; st.journal.write = lambda e, **k: st.journal.rows.append(e)
def boom(*x): raise PlatformError("gh api GET issues failed (exit 1)")
def hang(*x): raise subprocess.TimeoutExpired("gh", 600)
st.publish, st.soft_row = boom, hang
task.TaskRun.post_escalation(st, task.Halt(1, "r", kind="infra"), "$0", None, "infra fault")
assert st.journal.rows == ["escalation_post_failed", "plan_row_failed"], st.journal.rows
assert escalation.action("infra")[1] == "Fix the cause named in the reason."
s = escalation.ends("A" * 500 + "B" * 500, 100); assert s.startswith("A") and s.endswith("B") and "…" in s and len(s) <= 100, s
assert escalation.ends("short", 100) == "short"
') || fail "o17r: escalation.action/ends unit checks failed"
fi
if c17 s; then clean17  # #240: the post fails (issue create), so the plan row says so instead of "claimed"
fx "$S/s" 'test -f edited.txt'; mkremote "$S/s"; ok17
printf '#!/bin/sh\nexit 1\n' > "$RMT/hooks/pre-receive"; chmod +x "$RMT/hooks/pre-receive"; touch "$HOME/gh.failissue"; task14 "$S/s" keep
[ "$rc" = 1 ] && [ -f "$W"/work/*/escalation.md ] && printf '%s\n' "$jr" | grep -q '"event": "escalation_post_failed"' && [ ! -e "$HOME/gh.issues" ] \
  && jq15 comments 'd[0]["body"]' | grep -q 'task 1: escalated (post failed: .*), rerun posts it' && ! jq15 comments 'd[0]["body"]' | grep -q 'claimed' \
  || fail "o17s: a failed post wanted exit 1, escalation.md kept and the plan row saying post failed (rc=$rc): $out $(jq15 comments 'd' 2>&1)"
fi
if c17 t; then clean17  # #240: the post and the plan row both fail: still exit 1, escalation.md and the journal stand
fx "$S/t" 'test -f edited.txt'; mkremote "$S/t"; ok17
printf '#!/bin/sh\nexit 1\n' > "$RMT/hooks/pre-receive"; chmod +x "$RMT/hooks/pre-receive"; touch "$HOME/gh.failissue" "$HOME/gh.failpatch"; task14 "$S/t" keep
[ "$rc" = 1 ] && [ -f "$W"/work/*/escalation.md ] && printf '%s\n' "$jr" | grep -q '"event": "escalation_post_failed"' && printf '%s\n' "$jr" | grep -q '"event": "plan_row_failed"' \
  && ! printf '%s\n' "$out" | grep -q Traceback || fail "o17t: both writes failing wanted exit 1, escalation.md, both journal lines (rc=$rc): $out"
fi
if c17 u; then clean17  # [REQ-V255-09] one run per sandbox (every worktree of its clone) and one per task; a killed run's lock is free
# wait17.sh <marker> <fake>: says it started (<marker>.started), waits for <marker>.go, then runs <fake>
printf '#!/bin/sh\ntouch "$1.started"; i=0; while [ ! -e "$1.go" ] && [ "$i" -lt 600 ]; do sleep 0.1; i=$((i + 1)); done\nshift; exec /bin/sh "$@"\n' \
  > "$TMP/wait17.sh"
up17() { i=0; while [ ! -e "$1.started" ] && [ "$i" -lt 300 ]; do sleep 0.1; i=$((i + 1)); done; [ -e "$1.started" ] || fail "o17u: no builder started ($1)"; }
held17() { [ "$rc" = 2 ] && printf '%s\n' "$out" | grep -q "^task: another run holds $1 (.*/locks/$2" || fail "o17u: wanted exit 2 naming $1 (rc=$rc): $out"; }
fx "$S/u" 'test -f edited.txt'; git -C "$S/u" worktree add -q --detach "$S/u2" HEAD; M="$S/u.m"
cfg4 "/bin/sh $TMP/wait17.sh $M $F/gen.sh" edit.sh "/bin/sh $F/rv.sh clean"; cp "$C.4" "$S/u.hold.json"
cfg4 fail.sh edit.sh "/bin/sh $F/rv.sh clean"; cp "$C.4" "$S/u.fail.json"
(cd "$S/u" && exec python3 "$O/specter_run.py" --config "$S/u.hold.json" task f 1 --sandbox "$S/u" > "$S/u.a" 2>&1) & ap=$!; up17 "$M"
for sb in "$S/u" "$S/u2"; do
  rc=0; out=$(cd "$sb" && run --config "$S/u.fail.json" task f 1 --sandbox "$sb" 2>&1) || rc=$?; held17 "the sandbox .*/$(basename "$sb")" sandbox-
done
touch "$M.go"; arc=0; wait "$ap" || arc=$?
[ "$arc" = 0 ] && ! grep -q '"kind": "tripwire"' "$W"/journal/*-"$ap".jsonl || fail "o17u: the held run wanted exit 0, no tripwire (rc=$arc): $(cat "$S/u.a")"
mkdir -p "$W"; rm -rf "$W/locks"; : > "$W/locks"  # a locks folder that cannot be made: refused, never a run without the lock
rc=0; out=$(cd "$S/u" && run --config "$S/u.fail.json" task f 1 --sandbox "$S/u" 2>&1) || rc=$?; rm -f "$W/locks"
[ "$rc" = 2 ] && printf '%s\n' "$out" | grep -q "^task: cannot lock the sandbox .*/u (.*/locks/sandbox-" \
  || fail "o17u: an unwritable locks folder wanted exit 2 (rc=$rc): $out"
# two --plan runs of one task on two clones of one remote: the second exits 2 naming the task lock and writes nothing
fx "$S/up" 'test -f edited.txt'; mkremote "$S/up"; git clone -q "$RMT" "$S/uq"; M="$S/up.m"
cfg6 "/bin/sh $TMP/wait17.sh $M $F/gen.sh" edit.sh "/bin/sh $F/rv.sh clean"; plat13; cp "$C.4" "$S/up.hold.json"
cfg6 fail.sh edit.sh "/bin/sh $F/rv.sh clean"; plat13
(cd "$S/up" && PATH="$FB:$PATH" FAKE_DOCKER_LOG="$LOG" CLAUDE_CODE_OAUTH_TOKEN=tok-box-secret \
  exec python3 "$O/specter_run.py" --config "$S/up.hold.json" task f 1 --sandbox "$S/up" --plan 7 > "$S/up.a" 2>&1) & ap=$!; up17 "$M"
nd17() { grep -l '"event": "dispatch"' "$W"/journal/*.jsonl | wc -l; }; n0=$(nd17)  # journals with a dispatch: B adds none
rerun17 "$S/uq"; held17 "task f/1" "task-o_r-f-1"
[ "$(nd17)" = "$n0" ] && nowrite17 || fail "o17u: the refused run wanted no dispatch, no write ($n0 $(nd17)): $(cat "$GL" "$HOME/git.log")"
touch "$M.go"; wait "$ap" || true
# kill -9 frees the lock: the next run on the sandbox starts
rm -f "$S/u.m.started" "$S/u.m.go"; M="$S/u.m"
(cd "$S/u" && exec python3 "$O/specter_run.py" --config "$S/u.hold.json" task f 1 --sandbox "$S/u" > /dev/null 2>&1) & ap=$!; up17 "$M"
kill -9 "$ap"; wait "$ap" 2>/dev/null || true; touch "$M.go"
rc=0; out=$(cd "$S/u" && run --config "$S/u.fail.json" task f 1 --sandbox "$S/u" 2>&1) || rc=$?
[ "$rc" = 1 ] && ! printf '%s\n' "$out" | grep -q "another run holds" || fail "o17u: after kill -9 a run on the sandbox wanted to start (rc=$rc): $out"
fi
if c17 k; then clean17  # the api allow-list: issue events are read-only, and only for a numbered item
PRE17='import json, os, sys
sys.dont_write_bytecode = True
import specter_run, platform_gh
cfg = {"runtime": "container", "platform": {"repo": "o/r", "token_cmd": ["sh", sys.argv[1] + "/token.sh"], "bot": "factory", "maintainers": []}}
p = platform_gh.Platform(cfg, 7, specter_run.Journal("o17"))'
(cd "$O" && PATH="$FB:$PATH" python3 -c "$PRE17
for m, path in (('POST', 'issues/5/events'), ('PATCH', 'issues/5/events'), ('GET', 'issues/x/events'), ('GET', 'issues/5/events/6')):
    try:
        p.api(m, path, write=False)
    except platform_gh.PlatformError:
        continue
    raise AssertionError((m, path))
assert p.events(5) == [], p.events(5)
p.close()" "$F") || fail "o17k: api wanted GET issues/<n>/events only"
fi
clean17; rm -f "$HOME/gh.remote" "$HOME/tok.out" "$FB/git" "$GL"
fi
