if sect o30 "organizer pick and stage (v210 task 1): maintainer picks only, oldest first, stage from the platform, Spec: lines, holds, dry run"; then
S="$TMP/o30"; mkdir -p "$S"; cp "$F/gh" "$FB/gh"; GL="$HOME/gh.log"; printf '%s\n' tok-secret-o30 > "$HOME/tok.out"; rm -f "$HOME/tok.rc" "$HOME/gh.labels"
# sandbox a: feature f In progress; sandbox p: feature f Proposed; each with its own remote and config
fx "$S/a" 'true'; mkremote "$S/a"; RMTA=$RMT; cfg6 gen.sh edit.sh "/bin/sh $F/rv.sh clean"; plat13; cp "$C.4" "$S/a.json"
repo "$S/p" "Proposed" "- [ ] 1 do it — [REQ-F-01]"; mkremote "$S/p"; plat13; cp "$C.4" "$S/p.json"; echo "$RMTA" > "$HOME/gh.remote"
clean30() { for f in prs issues comments events labels; do rm -f "$HOME/gh.$f"; done; rm -f "$GL"; rm -rf "$W/journal" "$W/STOP"
  printf '%s\n' specter:pick specter:escalated specter:follow-up specter:stop > "$HOME/gh.nolabels"; }
sd30() { python3 "$F/seed.py" "$@"; }
# org30 [args]: one organize run through the fake gh ($cfg30 picks the config, default a's); sets rc, out (stdout and stderr), jr
org30() { _p=$PATH; export PATH="$FB:$PATH" CLAUDE_CODE_OAUTH_TOKEN=tok-box-secret
  rc=0; out=$(runpy "$O/organize.py" --config "${cfg30:-$S/a.json}" --sandbox "$S/a" "$@" 2>&1) || rc=$?; PATH=$_p; unset CLAUDE_CODE_OAUTH_TOKEN
  jr=$(cat "$W"/journal/*.jsonl 2>/dev/null || true); }
wrote30() { grep -qE -- '^--- (api -X (POST|PATCH)|issue create|issue edit|pr create)' "$GL" 2>/dev/null; }
said30() { printf '%s\n' "$out" | grep -q "$1"; }
# body30 <obj> <key>: the bot comment carrying that marker, "" when none
body30() { jq15 comments '"".join(c["body"] for c in d if "obj='"$1"' key='"$2"' -->" in c["body"])' 2>/dev/null || true; }
setbody30() { python3 -c 'import json,os,sys; f=os.environ["HOME"]+"/gh.issues"; d=json.load(open(f));
d[0]["body"]=sys.argv[1]; json.dump(d,open(f,"w"))' "$1"; }
NIK='{"login":"nik","type":"User"}'; MAL='{"login":"mallory","type":"User"}'; BOTA='{"login":"factory[bot]","type":"Bot"}'
pk30() { printf '{"event":"labeled","label":{"name":"specter:pick"},"created_at":"%s","actor":%s}' "${2:-2026-01-02T00:00:00Z}" "$1"; }
esc30() { printf '{"event":"%s","label":{"name":"specter:escalated"},"created_at":"2026-01-0%sT00:00:00Z","actor":%s}' "$1" "$2" "$3"; }
picked30() { sd30 issue "{\"labels\":[\"specter:pick\"],\"user\":${2:-$MAL},\"body\":\"${3:-}\"}"; sd30 events "$1" "[[$(pk30 "$NIK")]]"; }
MARK_F='{"issue":100,"body":"m\n\n- feature: f\n\n<!-- specter:bot obj=story key=100 -->\n"}'

# a: a maintainer's pick is chosen and the marker written on first read; the same state read twice gives the same stage and step
clean30; picked30 100; org30; first=$out
[ "$rc" = 0 ] && said30 '^story #100: stage spec; next: ' && [ -n "$(body30 story 100)" ] \
  || fail "o30a: a maintainer pick wanted stage spec and a marker (rc=$rc): $out"
org30; [ "$rc" = 0 ] && [ "$out" = "$first" ] && [ "$(jq15 comments 'len(d)')" = 1 ] \
  || fail "o30a: a second read wanted the same line and no new comment: $first / $out"
# b: a pick by the bot, by a non-maintainer and with no actor each journal pick_ignored; nothing starts, nothing is written
clean30; for a in "$BOTA" "$MAL" null; do sd30 issue '{"labels":["specter:pick"]}'; done
sd30 events 100 "[[$(pk30 "$BOTA")]]"; sd30 events 101 "[[$(pk30 "$MAL")]]"; sd30 events 102 "[[$(pk30 null)]]"; org30
[ "$rc" = 0 ] && [ "$(printf '%s\n' "$jr" | grep -c '"event": "pick_ignored"')" = 3 ] && ! said30 '^story #' && ! wrote30 \
  || fail "o30b: wanted three pick_ignored, no story and no write (rc=$rc): $out"
# c: of two maintainer picks the older is chosen
clean30; sd30 issue '{"labels":["specter:pick"]}'; sd30 issue '{"labels":["specter:pick"]}'
sd30 events 100 "[[$(pk30 "$NIK" 2026-01-03T00:00:00Z)]]"; sd30 events 101 "[[$(pk30 "$NIK" 2026-01-02T00:00:00Z)]]"; org30
said30 '^story #101: stage spec; ' || fail "o30c: the older pick (#101) wanted (rc=$rc): $out"
# d: a deleted marker while an open bot spec PR names the issue holds the story at maintainer; a dry run of it writes nothing
clean30; picked30 100; sd30 pr '{"headRefName":"orch/g/spec","headRefOid":"x","body":"s\n\n<!-- specter:bot obj=spec key=g issue=100 head=x -->\n"}'
org30 --dry-run; [ "$rc" = 1 ] && said30 'stage held' && ! wrote30 || fail "o30d: a dry run of a hold wanted exit 1 and no write (rc=$rc): $out"
org30; [ "$rc" = 1 ] && grep -q -- '^--- issue edit 100 --add-label specter:escalated' "$GL" && body30 organize 100 | grep -qx -- '- rung: maintainer' \
  && [ -z "$(body30 story 100)" ] || fail "o30d: wanted the label, a hold comment at rung maintainer and no marker (rc=$rc): $out $(cat "$GL")"
# e: a dry run on a fresh pick prints the stage and writes nothing: no marker, no comment, the remote unchanged
clean30; picked30 100; before=$(git --git-dir="$RMTA" for-each-ref); org30 --dry-run
[ "$rc" = 0 ] && said30 '^story #100: stage spec; next: ' && ! wrote30 && [ ! -e "$HOME/gh.comments" ] \
  && [ "$(git --git-dir="$RMTA" for-each-ref)" = "$before" ] \
  || fail "o30e: a dry run wanted the stage line and no write (rc=$rc): $out"
# f: a maintainer's issue with a valid Spec: line reaches tasks and freezes the feature; a body edited afterwards changes nothing
clean30; picked30 100 "$NIK" 'Build it.\r\nSpec: f\r\n'; org30
[ "$rc" = 0 ] && said30 '^story #100: stage tasks; next: ' && body30 story 100 | grep -qx -- '- feature: f' \
  || fail "o30f: a Spec: line wanted stage tasks and the frozen feature (rc=$rc): $out"
setbody30 'Spec: gone'; org30
[ "$rc" = 0 ] && said30 '^story #100: stage tasks; ' && body30 story 100 | grep -qx -- '- feature: f' \
  || fail "o30f: a body edited after the freeze must change nothing (rc=$rc): $out"
# g: a Spec: line naming a missing feature, or a Proposed one, holds the story with the reason
clean30; picked30 100 "$NIK" 'Spec: nope'; org30
[ "$rc" = 1 ] && said30 'stage held' && body30 organize 100 | grep -q 'Spec: nope: .*not found' \
  || fail "o30g: a missing feature wanted a hold with the reason (rc=$rc): $out"
clean30; picked30 100 "$NIK" 'Spec: f'; cfg30=$S/p.json; org30; cfg30=
[ "$rc" = 1 ] && body30 organize 100 | grep -q 'Status: must be In progress' || fail "o30g: a Proposed feature wanted a hold with the reason (rc=$rc): $out"
# h: a Spec: line in a non-maintainer's or the bot's issue is ignored (spec_line_ignored) and the stage is spec
for a in "$MAL" "$BOTA"; do
  clean30; picked30 100 "$a" 'Spec: f'; org30
  [ "$rc" = 0 ] && said30 '^story #100: stage spec; ' && printf '%s\n' "$jr" | grep -q '"event": "spec_line_ignored"' \
    || fail "o30h: a Spec: line by $a wanted stage spec (rc=$rc): $out"
done
# i: a held story is skipped and the next pick is tried; a removal by the bot keeps it skipped; a maintainer's removal resumes its stage
held30() { clean30; sd30 issue "{\"labels\":[\"specter:pick\"$1]}"; sd30 events 100 "[[$(pk30 "$NIK"),$(esc30 labeled 3 "$BOTA")$2]]"; sd30 comments "$MARK_F"
  sd30 issue '{"labels":["specter:pick"]}'; sd30 events 101 "[[$(pk30 "$NIK" 2026-01-05T00:00:00Z)]]"; org30; }
held30 ',"specter:escalated"' ''; said30 '^story #101: ' || fail "o30i: a labelled story wanted skipped for #101 (rc=$rc): $out"
held30 '' ",$(esc30 unlabeled 4 "$BOTA")"; said30 '^story #101: ' || fail "o30i: a removal by the bot wanted it kept skipped (rc=$rc): $out"
held30 '' ",$(esc30 unlabeled 4 "$MAL")"; said30 '^story #101: ' || fail "o30i: a removal by a non-maintainer wanted it kept skipped (rc=$rc): $out"
held30 '' ",$(esc30 unlabeled 4 "$NIK")"; said30 '^story #100: stage tasks; ' || fail "o30i: a maintainer's removal wanted #100 at its stage (rc=$rc): $out"
# j: the spec PR the marker names: open waits for approval; merged by the bot stays at spec-review; merged by a maintainer reaches tasks
spec30() { clean30; picked30 100; sd30 comments '{"issue":100,"body":"m\n\n- feature: f\n- spec_pr: 1\n\n<!-- specter:bot obj=story key=100 -->\n"}'
  sd30 pr "{\"headRefName\":\"orch/f/spec\",\"headRefOid\":\"x\",\"state\":\"$1\",\"mergedBy\":$2,\"body\":\"s\"}"; org30; }
spec30 OPEN null; said30 '^story #100: stage spec-review; next: waiting: spec approval' || fail "o30j: an open spec PR wanted spec-review (rc=$rc): $out"
spec30 MERGED '{"login":"factory[bot]"}'; said30 '^story #100: stage spec-review; ' || fail "o30j: a bot's merge wanted spec-review (rc=$rc): $out"
spec30 MERGED '{"login":"nik"}'; said30 '^story #100: stage tasks; ' || fail "o30j: a maintainer's merge wanted stage tasks (rc=$rc): $out"
# m: a bot marker with story_pr but no feature holds the story; it does not crash
clean30; picked30 100; sd30 comments '{"issue":100,"body":"m\n\n- story_pr: 2\n\n<!-- specter:bot obj=story key=100 -->\n"}'; org30
[ "$rc" = 1 ] && said30 'stage held' || fail "o30m: a marker with story_pr and no feature wanted a hold (rc=$rc): $out"
# k: a missing label exits 2 with the create line; a STOP file and the stop label each exit 3 with nothing written
clean30; printf 'specter:escalated\n' > "$HOME/gh.nolabels"; picked30 100; org30
[ "$rc" = 2 ] && said30 'gh label create specter:pick' && ! wrote30 || fail "o30k: a missing label wanted exit 2 (rc=$rc): $out"
clean30; picked30 100; mkdir -p "$W"; : > "$W/STOP"; org30; rm -f "$W/STOP"
[ "$rc" = 3 ] && ! wrote30 || fail "o30k: a STOP file wanted exit 3 and no write (rc=$rc): $out"
clean30; picked30 100; echo specter:stop > "$HOME/gh.labels"; org30
[ "$rc" = 3 ] && ! wrote30 || fail "o30k: the stop label wanted exit 3 and no write (rc=$rc): $out"
# l: the organizer never writes the pick label
if grep -nE 'add_label\([^)]*PICK|add-label[^)]*pick' "$O"/*.py; then fail "o30l: orchestrator code adds specter:pick (above)"; fi
clean30; rm -f "$HOME/gh.nolabels" "$HOME/gh.remote"
fi
