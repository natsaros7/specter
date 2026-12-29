if sect o13 "platform adapter: token, gh and git children, refusals, write guard, grep"; then
ut=$(python3 -B "$O/tests/platform_test.py" 2>&1) || fail "o13: platform_test.py failed: $ut"
ut=$(python3 -B "$O/tests/onboard_test.py" 2>&1) || fail "o13: onboard_test.py failed: $ut"
ut=$(python3 -B "$O/tests/control_test.py" 2>&1) || fail "o13: control_test.py failed (v500 the factory's switch): $ut"
S="$TMP/o13"; mkdir -p "$S"; cp "$F/gh" "$FB/gh"; GL="$HOME/gh.log"; TK=tok-secret-o13
cfg13() { cfg6 gen.sh edit.sh "/bin/sh $F/rv.sh clean"; plat13; }
rm -f "$HOME/tok.rc" "$HOME/gh.labels"
# green: the token reaches gh's environment alone; gh runs from an empty directory with an empty config dir and --repo
printf '%s\n' "$TK" > "$HOME/tok.out"; fx "$S/green" 'test -f edited.txt'; mkremote "$S/green"; cfg13; task13 "$S/green"
[ "$rc" = 0 ] && [ -f "$GL" ] || fail "o13: green --plan wanted exit 0 and a gh call (rc=$rc): $out"
python3 - "$GL" "$TK" <<'PY' || fail "o13: gh records"
import sys
log, tok = sys.argv[1:]
recs = open(log).read().split("--- ")[1:]
assert recs
for r in recs:
    argv, *rest = r.split("\n")
    assert argv.endswith(" --repo o/r") or argv.startswith("api -X ") and " repos/o/r/" in argv, argv  # gh api carries the repo in its path
    assert tok not in argv
    assert "cwd: 0" in rest and "cfg: 0" in rest and f"token: {tok}" in rest, rest
    names = set(next(l for l in rest if l.startswith("env: "))[5:].split()) - {"PWD", "OLDPWD", "SHLVL", "_"}
    assert names <= {"PATH", "HOME", "LANG", "TERM", "GH_TOKEN", "GH_CONFIG_DIR", "GIT_TERMINAL_PROMPT"}, names
PY
grep -rqF "$TK" "$W" "$LOG" && fail "o13: the token is under ~/.specter-run or in the docker log"
printf '%s\n' "$out" | grep -qF "$TK" && fail "o13: the token is in the output: $out"
# a token command that fails (printing the token), prints nothing or prints two lines: exit 2 before any dispatch, no token out
for mode in "3 $TK" "0 -" "0 $TK|$TK"; do
  rcn=${mode%% *}; txt=${mode#* }; [ "$txt" != - ] || txt=; printf '%s' "$txt" | tr '|' '\n' > "$HOME/tok.out"; echo "$rcn" > "$HOME/tok.rc"
  task13 "$S/green"
  [ "$rc" = 2 ] && printf '%s\n' "$out" | grep -q "^platform: token_cmd" && ! printf '%s\n' "$out$jr" | grep -qF "$TK" \
    && ! printf '%s\n' "$jr" | grep -q '"event": "dispatch"' && [ ! -e "$GL" ] || fail "o13: token_cmd '$mode' wanted exit 2 before dispatch, no token (rc=$rc): $out"
done
printf '%s\n' "$TK" > "$HOME/tok.out"; rm -f "$HOME/tok.rc"
# the label on the plan issue stops the run before dispatch; refusals: host runtime, a token variable in env_pass
printf 'specter:stop\n' > "$HOME/gh.labels"; task13 "$S/green"
[ "$rc" = 3 ] && ! printf '%s\n' "$jr" | grep -q '"event": "dispatch"' || fail "o13: specter:stop wanted exit 3 and no dispatch (rc=$rc): $out"
rm -f "$HOME/gh.labels" "$GL"; cp "$C" "$C.4"; plat13
rc=0; out=$(run --config "$C.4" task f 1 --sandbox "$S/green" --plan 7 2>&1) || rc=$?
[ "$rc" = 2 ] && printf '%s\n' "$out" | grep -q "^platform: .*container" && [ ! -e "$GL" ] || fail "o13: host runtime with --plan wanted exit 2 (rc=$rc): $out"
rc=0; out=$(run --config "$C.4" task f 1 --sandbox "$S/green" --plan 0 2>&1) || rc=$?
[ "$rc" = 2 ] && printf '%s\n' "$out" | grep -q "^platform: .*container" || fail "o13: --plan 0 must still turn platform mode on (rc=$rc): $out"
for v in GH_TOKEN GITHUB_TOKEN GH_ENTERPRISE_TOKEN GITHUB_ENTERPRISE_TOKEN; do
  cp "$C" "$C.4"; plat13 $v
  rc=0; out=$(run --config "$C.4" plan f 2>&1) || rc=$?
  [ "$rc" = 2 ] && printf '%s\n' "$out" | grep -qF "config: runners.planner.env_pass" || fail "o13: env_pass [$v] wanted exit 2 (rc=$rc): $out"
done
# write guard and git: STOP file and label mean no write call; a planted credential helper never runs
git init -q "$S/gitrepo"; git -C "$S/gitrepo" config credential.helper '!touch "$HOME/helper-ran"; true'
printf 'protocol=https\nhost=github.com\n\n' > "$S/credin"
(cd "$S/gitrepo" && GIT_CONFIG_GLOBAL=/dev/null git credential fill < "$S/credin" > /dev/null 2>&1 || true)
[ -e "$HOME/helper-ran" ] || fail "o13: the planted helper must run under plain git, or the check proves nothing"
rm -f "$HOME/helper-ran" "$GL"
(cd "$O" && PATH="$FB:$PATH" python3 - "$S/gitrepo" "$S/credin" "$F" "$TK" <<'PY') || fail "o13: write guard or git helper"
import json, os, sys
sys.dont_write_bytecode = True
import core, platform_gh
repo, credin, fakes, tok = sys.argv[1:]
cfg = {"runtime": "container", "platform": {"repo": "o/r", "token_cmd": ["sh", fakes + "/token.sh"], "bot": "b", "maintainers": []}}
j = core.Journal("o13")
p = platform_gh.Platform(cfg, 7, j)
cwd = open(os.path.expanduser("~/tok.cwd")).read().strip()
assert cwd.endswith("/cwd") and "specter-gh-" in cwd, f"token_cmd must run from the empty dir, ran in {cwd}"
stop, log = core.STATE / "STOP", os.path.expanduser("~/gh.log")
labels = os.path.expanduser("~/gh.labels")
def writes():
    return open(log).read().count("--- pr create") if os.path.exists(log) else 0
def refused():
    try:
        p.gh("pr", "create")
    except platform_gh.Stop:
        return True
    return False
stop.parent.mkdir(parents=True, exist_ok=True); stop.touch()
assert refused() and writes() == 0, "STOP file"
stop.unlink(); open(labels, "w").write("specter:stop\n")
assert refused() and writes() == 0, "label"
os.unlink(labels)
assert not refused() and writes() == 1
ev = [json.loads(l) for l in open(j.path) if '"platform"' in l]
assert [(e["phase"], e["call"]) for e in ev] == [("before", "pr create"), ("after", "pr create")], ev
assert tok not in open(j.path).read()
r = p.git(repo, "credential", "fill", input=open(credin).read(), write=False)
assert "host=github.com" in open(credin).read()
assert "username=x-access-token" in r.stdout and f"password={tok}" in r.stdout, r.stdout
assert not os.path.exists(os.path.expanduser("~/helper-ran")), "planted helper ran under the platform git"
r = p.git(repo, "credential", "fill", input="protocol=https\nhost=example.com\n\n", write=False)
assert tok not in r.stdout and "x-access-token" not in r.stdout, "the helper answered a host other than github.com"
new = tok + "-new"
open(os.path.expanduser("~/tok.out"), "w").write(new + "\n")
p._at -= 3001
p.gh("issue", "view", "7", write=False)
assert f"token: {new}" in open(log).read().split("--- ")[-1], "the token was not minted again after 50 minutes"
p.close()
PY
# source grep: no approve, merge, close, branch delete or escalation-label removal anywhere in the orchestrator's code, in string
# or list form; PATCH and the kit's merge_bar.py name (kitload.KIT_SURFACE) stay allowed. RE is proved on a scratch copy first.
# ALLOW: the two review reads (v350) as whole calls, and Platform.api's route list that opens them for GET alone, each cut from its
# line before RE judges what is left.
RE='pr["'"'"', ]+(merge|review|close)|--approve|--auto|/merge([^_]|$)|pulls/[^ "]*/reviews|--delete|git/refs|state=closed|--remove-label|(-X|--method)["'"'"', =]+(PUT|DELETE)|(^|[[:space:]"'"'"'])[:]refs/heads/'
ALLOW='_list\(f?"pulls/[^"/]+/reviews(/[^"/]+/comments)?\?per_page=100"\)|labels\|pulls/\\d\+/reviews\(/\\d\+/comments\)\?"$'
# Per file on raw lines, so RE's ^ still means a line's start; the path stays out of every program, and a name that does not
# read back (a newline in it) counts as a hit. Prints line:text then the path; fails when nothing is left.
hits() { grep -rlE "$RE" "$@" | while IFS= read -r f; do [ -f "$f" ] || { printf 'unreadable: %s\n' "$f"; continue; }
  sed -E "s#$ALLOW##g" "$f" | grep -nE "$RE" && printf '^ in %s\n' "$f"; done | grep .; }
mkdir -p "$S/scratch"
for c in 'p.gh("api", "repos/o/r/pulls/5/merge")' '"pulls/5/merge' '"repos/o/r/merges"' '"scripts/merge_bar.py"' \
  'p.gh("pr", "merge", "5")' 'p.gh("pr","review","5")' 'p.gh("pr","close","5")' 'p.gh("api","-X","PUT","x")' 'p.gh("api","--method","DELETE","x")' '["gh","pr","merge"]' 'p.gh("api","-X","PATCH","x")'\
  '"pulls/5/reviews"' 'p._list("pulls/5/reviews?per_page=100")' 'p._list("pulls/5/reviews/7/comments?per_page=100")' \
  'p.gh("api","repos/o/r/pulls/5/reviews/7/events","-f","event=APPROVE")' 'p.gh("api",f"repos/{r}/pulls/{n}/reviews?x=1","-f","event=APPROVE")' \
  'p.gh("pr","merge","5"); p._list("pulls/5/reviews?per_page=100")' ':refs/heads/main'; do
  printf '%s\n' "$c" > "$S/scratch/x.py"; hit=0; hits "$S/scratch/x.py" >/dev/null || hit=1
  case $c in *PATCH*|*merge_bar*|p._list*) [ $hit = 1 ] || fail "o13: the grep must allow: $c";; *) [ $hit = 0 ] || fail "o13: the grep misses: $c";; esac
done
printf '%s\n' 'p.gh("pr", "merge", "5")' > "$S/scratch/a|b.py"; hits "$S/scratch/a|b.py" >/dev/null || fail "o13: the grep misses a file whose name holds |"
# grep -rl prints a name with a newline as two names: such a path fails o13 outright (proved on the scratch copy first)
nl=$(printf '\nx'); nl=${nl%x}; nlpaths() { find "$1" -name "*$nl*" -print; }
: > "$S/scratch/n${nl}l.py"; [ -n "$(nlpaths "$S/scratch")" ] || fail "o13: the newline-name check misses a scratch file"
[ -z "$(nlpaths "$O")" ] || fail "o13: a path in orchestrator/ holds a newline"
if hits "$O" --include='*.py' --include='*.sh' --exclude-dir=tests; then fail "o13: a forbidden platform call is in orchestrator/"; fi
grep -qF 'find-generic-password' "$O/app-token.sh" && grep -qF 'base64 -d -A' "$O/app-token.sh" && grep -qF -- '-H @-' "$O/app-token.sh" && ! grep -q 'Bearer.*curl\|curl.*Bearer' "$O/app-token.sh" || fail "o13: app-token.sh must read the keychain and pass the header on stdin"
ut=$(python3 -B "$O/tests/app_token_test.py" 2>&1) || fail "o13: app_token_test.py failed (v460 key sources): $ut"
rm -f "$HOME/tok.out" "$HOME/gh.log"
fi
