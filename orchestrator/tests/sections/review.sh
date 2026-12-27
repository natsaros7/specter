# o5's helpers, shared by its parts
cfg5() { cfg4 "$1" edit.sh "$2"; }  # <builder fake> <reviewer fake and mode>: the planner is never the point here
task5() { task4 "$1"; pr=$(cat "$W"/runs/*/pr.md 2>/dev/null || true); }
rem() { git --git-dir="$1.git" for-each-ref --format='%(refname)' 2>/dev/null || true; }
esc5() {
  fx "$S/$1" 'test -f edited.txt'; cfg5 "${4:-gen.sh}" "/bin/sh $F/rv.sh $2"; task5 "$S/$1"
  [ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qiF "$3" || fail "$t_id: $1 wanted exit 1 naming '$3' (rc=$rc): $out
$esc"
  [ -z "$(rem "$S/$1")" ] || fail "$t_id: $1 pushed: $(rem "$S/$1")"
  ! printf '%s\n' "$out$esc" | grep -q Traceback || fail "$t_id: $1 traced back: $out"
}
if sect o5 "task: tier, review, readiness, PR text, push"; then
ut=$(python3 -B "$O/tests/review_test.py" 2>&1) || fail "o5: review_test.py failed: $ut"
ut=$(python3 -B "$O/tests/review_depth_test.py" 2>&1) || fail "o5: review_depth_test.py failed: $ut"
ut=$(python3 -B "$O/tests/review_bump_test.py" 2>&1) || fail "o5: review_bump_test.py failed (#656 P1): $ut"
S="$TMP/o5"; mkdir -p "$S"
fx "$S/clean" 'test -f edited.txt'; cfg5 gen.sh "/bin/sh $F/rv.sh clean"; task5 "$S/clean"
[ "$rc" = 0 ] || fail "o5: clean wanted exit 0 (rc=$rc): $out
$esc"
heads=$(printf '%s\n' "$pr" | grep '^### ' | tr '\n' '|')
want="### What and why|### Behaviour|### Where to look|### Evidence|### Risk tier|### Gates|### Review|### Readiness|"
[ "$heads" = "$want" ] || fail "o5: pr.md blocks: $heads"
printf '%s\n' "$pr" | grep -qF -- "- Visible change: nothing visible" || fail "o5: Behaviour not from the builder report: $pr"
printf '%s\n' "$pr" | grep -qx -- "- rounds: 0" && printf '%s\n' "$pr" | grep -qx -- "- reviewer: claude-opus-5-5 (deep)" && printf '%s\n' "$pr" | grep -q -- "- implementer: claude-sonnet-5-5" \
  && printf '%s\n' "$pr" | grep -q -- "- rules: $(git -C "$S/clean" rev-parse HEAD)" \
  && printf '%s\n' "$pr" | grep -qx -- "- reviewed at: $(git -C "$S/clean" rev-parse orch/f/task-1)" || fail "o5: Review block: $pr"
printf '%s\n' "$pr" | grep -qF -- "| Severity | Location | Evidence | Trigger | Consequence | Fix |" || fail "o5: verdict table header: $pr"
printf '%s\n' "$pr" | grep -q -- "- verdict: ready" || fail "o5: readiness verdict: $pr"
[ "$(rem "$S/clean")" = "refs/heads/orch/f/task-1" ] || fail "o5: bare remote must hold exactly orch/f/task-1: $(rem "$S/clean")"
[ "$(git --git-dir="$S/clean.git" rev-parse refs/heads/orch/f/task-1)" = "$(git -C "$S/clean" rev-parse orch/f/task-1)" ] || fail "o5: pushed head differs from the branch"
grep -q "check.sh:1" "$W"/runs/*/advisories.md && [ -s "$W"/runs/*/journal.jsonl ] || fail "o5: advisories.md or journal not kept under runs/"
[ -z "$(ls -A "$W/work" 2>/dev/null)" ] && [ -z "$(git -C "$S/clean" worktree list | sed 1d)" ] || fail "o5: clean left worktrees or a work dir"
printf '%s\n' "$jr" | grep -q '"script": "tiers.py"' || fail "o5: tier not journaled"
# #142: the Review line carries the tier of the reviewer model (opus: deep) even where the label (routine: standard) asks for less
fx "$S/routine" 'test -f edited.txt'
printf '# Autonomy\n\n## Tiers\n\n| Tier | Paths | Reviewer | Human |\n|---|---|---|---|\n| routine | `edited.txt` `.specs/*` | standard | none |\n| critical | `secret/*` | deep | required |\n' > "$S/routine/.specs/steering/autonomy.md"
git -C "$S/routine" add -A
git -C "$S/routine" -c user.name=t -c user.email=t@t commit -q -m tiers
cfg5 gen.sh "/bin/sh $F/rv.sh clean"; task5 "$S/routine"
printf '%s\n' "$pr" | grep -q -- "- tier: routine (reviewer: standard" && printf '%s\n' "$pr" | grep -qx -- "- reviewer: claude-opus-5-5 (deep; tier asks standard)" || fail "o5: Review line wants the model's tier (deep) and what the label asks (standard) (#142, #315): $pr"
# REQ-V360-01: no `.specs/` row in the profile; the factory's own pass list leaves the tier to the file the worker changed (#781)
fx "$S/own" 'test -f edited.txt'
printf '# Autonomy\n\n## Tiers\n\n| Tier | Paths | Reviewer | Human |\n|---|---|---|---|\n%s\n%s\n' \
  '| routine | `edited.txt` | standard | none |' '| critical | `secret/*` | deep | required |' > "$S/own/.specs/steering/autonomy.md"
git -C "$S/own" add -A
git -C "$S/own" -c user.name=t -c user.email=t@t commit -q -m tiers
cfg5 gen.sh "/bin/sh $F/rv.sh clean"; task5 "$S/own"
printf '%s\n' "$pr" | grep -q -- "- tier: routine (reviewer: standard" && printf '%s\n' "$pr" | grep -qx -- "- set by: edited.txt (\`edited.txt\`)" \
  || fail "o5: the pass list must not set the tier, the worker's edited.txt must (#781): $pr"
printf '%s\n' "$pr" | grep -qx -- "- left out: .specs/features/f/done-1.md (the factory's own, checked by the build)" \
  && printf '%s\n' "$pr" | grep -qF -- "...$(printf '%s\n' "$pr" | sed -n 's/^- reviewed at: //p'))" \
  || fail "o5: the tier block must name the pushed head and what it left out, never the local view (#781): $pr"
# REQ-V270-06: a reviewer model below the label's tier reviews on the planner's model with the inspector's command; a halt
# (decision, before any reviewer call) only when the planner's model is below the label too. At or above the label: as configured
sonnet_rv() { python3 - "$C.4" "${1:-claude-opus-5-5}" <<'PY'
import json, sys
c = json.load(open(sys.argv[1])); c["runners"]["builder"]["model"] = "claude-haiku-5-5"; c["runners"]["inspector"]["model"] = "claude-sonnet-5-5"
c["runners"]["inspector"]["cmd"] += ["--model", "claude-sonnet-5-5"]  # a token for the deep review to swap (no token: a halt)
c["runners"]["planner"]["model"] = sys.argv[2]; json.dump(c, open(sys.argv[1], "w"))
PY
}
fx "$S/under" 'test -f edited.txt'
printf '# Autonomy\n\n## Tiers\n\n| Tier | Paths | Reviewer | Human |\n|---|---|---|---|\n| routine | `.specs/*` | standard | none |\n| critical | `edited.txt` | deep | required |\n' > "$S/under/.specs/steering/autonomy.md"
git -C "$S/under" add -A; git -C "$S/under" -c user.name=t -c user.email=t@t commit -q -m tiers
cp -R "$S/under" "$S/under2"
cfg5 gen.sh "/bin/sh $F/rv.sh clean"; sonnet_rv; task5 "$S/under"
[ "$rc" = 0 ] && printf '%s\n' "$pr" | grep -qx -- "- reviewer: claude-opus-5-5 (deep)" \
  && printf '%s\n' "$jr" | grep -F '"event": "review_depth"' | grep -qF '"tier": "deep", "model": "claude-opus-5-5", "via": "planner model"' \
  && grep -qF "Depth: deep, adversarial." "$W"/runs/*/dispatch/review-0.prompt.md \
  && grep -qF -- "- argv: clean --model claude-opus-5-5" "$W"/runs/*/dispatch/review-0.report.md \
  || fail "o5: a sonnet reviewer under a critical label must review on the planner's opus, deep and adversarial (rc=$rc): $out
$esc"
cfg5 gen.sh "/bin/sh $F/rv.sh clean"; sonnet_rv claude-sonnet-5-5; task5 "$S/under2"
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "reviewer model is standard" && printf '%s\n' "$esc" | grep -qF "label asks for deep" && [ "$(disp inspector)" = 1 ] && [ -z "$(find "$W" -name review-0.prompt.md)" ] && [ ! -e "$S/under2.git/refs/heads/orch/f/task-1" ] \
  || fail "o5: with the planner on sonnet too, a critical label must halt as a decision before the review (the one reviewer dispatch is the pass list) (rc=$rc reviewer=$(disp inspector)): $out
$esc"
fx "$S/atpar" 'test -f edited.txt'
printf '# Autonomy\n\n## Tiers\n\n| Tier | Paths | Reviewer | Human |\n|---|---|---|---|\n| routine | `edited.txt` `.specs/*` | standard | none |\n| critical | `secret/*` | deep | required |\n' > "$S/atpar/.specs/steering/autonomy.md"
git -C "$S/atpar" add -A; git -C "$S/atpar" -c user.name=t -c user.email=t@t commit -q -m tiers
cfg5 gen.sh "/bin/sh $F/rv.sh clean"; sonnet_rv; task5 "$S/atpar"
[ "$rc" = 0 ] && printf '%s\n' "$pr" | grep -qx -- "- reviewer: claude-sonnet-5-5 (standard)" || fail "o5: a sonnet reviewer under a routine label must proceed (rc=$rc): $out
$esc"
rm -rf "$W"
fi
if sect o5b "task: a mode change in the patch, blocker fix rounds, the re-review, every round's model"; then
S="$TMP/o5b"; mkdir -p "$S"
# v160 task 3 (REQ-V160-04): a builder's chmod -x reaches the inspector as `new mode 100644` in the patch, next to the mode rule
fx "$S/mode" 'test -f edited.txt'; printf 'echo hi\n' > "$S/mode/run.sh"; chmod +x "$S/mode/run.sh"
git -C "$S/mode" add -A; git -C "$S/mode" -c user.name=t -c user.email=t@t commit -q -m exec
cfg5 chmod.sh "/bin/sh $F/rv.sh mode"; task5 "$S/mode"
[ "$rc" = 0 ] || fail "o5b: a mode change must show in the patch, with the rule in the inspector prompt (rc=$rc): $out
$esc"
# one complete blocker, then a clean table: one fix round, and the builder got the blocker
fx "$S/fix" 'test -f edited.txt'; cfg5 gen.sh "/bin/sh $F/rv.sh blocker1"; task5 "$S/fix"
[ "$rc" = 0 ] && printf '%s\n' "$pr" | grep -qx -- "- rounds: 1" && [ "$(disp builder)" = 2 ] && [ "$(disp inspector)" = 3 ] || fail "o5b: blocker1 wanted exit 0, rounds 1, 2 builder and 3 reviewer runs (rc=$rc): $out
$jr"
[ "$(printf '%s\n' "$jr" | grep -c '"event": "gate"')" = 2 ] || fail "o5b: gates must run again after the fix round"
# REQ-V270-07: the re-review reads the fix since the first review, with its blocker quoted; the first review reads it all
grep -qF "review-1.fix.patch" "$W"/runs/*/dispatch/review-1.prompt.md && grep -qF '| blocker | edited.txt:1 |' "$W"/runs/*/dispatch/review-1.prompt.md \
  && grep -qF "first review of this change" "$W"/runs/*/dispatch/review-0.prompt.md && [ "$(grep -c '| check.sh:1 |' "$W"/runs/*/advisories.md)" = 1 ] \
  || fail "o5b: the re-review must name the fix patch and quote the first review's blocker, and a repeated advisory be kept once: $(cat "$W"/runs/*/dispatch/review-1.prompt.md)"
# a re-review that neither lists nor closes the quoted blocker: no stop, the blocker reaches the PR as an unconfirmed advisory
fx "$S/forget" 'test -f edited.txt'; cfg5 gen.sh "/bin/sh $F/rv.sh forget"; task5 "$S/forget"
[ "$rc" = 0 ] && printf '%s\n' "$pr" | grep -qF "| advisory | edited.txt:1 |" && printf '%s\n' "$pr" | grep -qF "unconfirmed: the re-review" \
  && printf '%s\n' "$jr" | grep -qF "edited.txt:1 is unconfirmed" \
  || fail "o5b: a re-review that drops a quoted blocker must record it unconfirmed (rc=$rc): $out
$esc"
[ ! -e "$S/fix.git/refs/heads/orch/f/task-1" ] && fail "o5b: no push after blocker1"
# every round's model: blockers twice send the work to the planner's fix round, and the Review block names both writers
fx "$S/r2" 'test -f edited.txt'; cfg4 gen.sh gen.sh "/bin/sh $F/rv.sh blocker2"; task5 "$S/r2"
[ "$rc" = 0 ] && printf '%s\n' "$pr" | grep -qx -- "- rounds: 2" \
  && printf '%s\n' "$pr" | grep -qx -- "- implementer: claude-opus-5-5 (round 2), claude-sonnet-5-5 (rounds 0-1)" \
  || fail "o5b: round 2 wanted both writers' models in the implementer line (rc=$rc): $out
$pr"
# esc5 <name> <reviewer mode> <reason> [builder]: exit 1 naming the reason, nothing pushed
esc5 redit edit "reviewer edited code"
esc5 notable notable "verdict table"
[ -n "$(find "$W" -name review-0-reformat.prompt.md)" ] || fail "o5b: notable wanted one reformat dispatch before the halt"
rm -rf "$W"
fi
if sect o5c "task: a review's one reformat, a report taken from the final result, halts on the verdict"; then
S="$TMP/o5c"; mkdir -p "$S"
# REQ-V280-06: a malformed review gets one reformat dispatch (a retry, in its outbox) and the run goes on with its table
fx "$S/shape" 'test -f edited.txt'; cfg5 gen.sh "/bin/sh $F/rv.sh shape"; task5 "$S/shape"
[ "$rc" = 0 ] && [ "$(disp inspector)" = 3 ] && [ -n "$(find "$W" -name review-0-reformat.prompt.md)" ] \
  && printf '%s\n' "$pr" | grep -q -- "- verdict: ready" || fail "o5c: shape wanted one reformat and a ready PR (rc=$rc): $out
$esc"
esc5 noreport noreport "without a report"
esc5 answerempty answerempty "without a report"
# #458: a runner that answers in its final result but writes no file goes on, its answer taken as the report and journaled
fx "$S/answer" 'test -f edited.txt'; cfg5 gen.sh "/bin/sh $F/rv.sh answer"; task5 "$S/answer"
[ "$rc" = 0 ] && printf '%s\n' "$jr" | grep -q '"event": "report_from_result"' \
  || fail "o5c: an answer with no report file must go on, journaled report_from_result (rc=$rc): $out
$esc"
esc5 badsev badsev "severity"
esc5 always blocker "review blockers remain after 2 fix rounds"
briefed "review blockers" "blocker rows"
esc5 incomplete incomplete "review blockers remain after 2 fix rounds"  # an empty Fix keeps a blocker a blocker (REQ-V280-06)
rm -rf "$W"
fi
if sect o5d "task: a blocker that lacks a cell is an advisory; malformed reviews halt"; then
S="$TMP/o5d"; mkdir -p "$S"
# a blocker with no Trigger or Consequence is an advisory, with a journal warning naming its location (REQ-V280-06, D8)
fx "$S/incomplete2" 'test -f edited.txt'; cfg5 gen.sh "/bin/sh $F/rv.sh incomplete2"; task5 "$S/incomplete2"
[ "$rc" = 0 ] && printf '%s\n' "$jr" | grep '"event": "warning"' | grep -qF "a.py:1" && grep -qF "| blocker | a.py:1 |" "$W"/runs/*/advisories.md \
  || fail "o5d: incomplete2 wanted exit 0, a warning and the row in advisories.md (rc=$rc): $out
$esc"
esc5 quote quote "malformed review"
esc5 empty empty "verdict table"
esc5 twotables twotables "malformed review"
esc5 split split "malformed review"
esc5 fence fence "malformed review"
esc5 pyc pyc "reviewer edited code"
rm -rf "$W"
fi
if sect o5e "task: decorated verdict rows, the PR text, the local remote, not ready on a dirty tree"; then
S="$TMP/o5e"; mkdir -p "$S"
# #209: a decorated blocker row after the table never passes; emphasis in the severity cell is normalised; a malformed one halts
(cd "$O" && python3 -c '
import sys
sys.dont_write_bytecode = True
import specter_run
import task
T = task.HEADER + "\n|---|---|---|---|---|---|\n| advisory | a.py:1 | \"x\" | y | z | fix |\n"
def verdict(text):
    try:
        return [c[0] for _, c in task.parse_review(text)[1]]
    except task.Halt as e:
        assert e.kind == "review-shape", e.kind
        return "halt"
assert verdict(T) == ["advisory"], verdict(T)
assert verdict(T.replace("| advisory", "| _Advisory_")) == ["advisory"], "emphasis on an advisory is normalised"
assert task.parse_review(T.replace("| advisory", "| _Advisory_"))[1][0][0] == "| advisory | a.py:1 | \"x\" | y | z | fix |", "the row line carries the clean severity"
for b in ["1. | blocker | a | b | c | d | e |", "| _blocker_ | a | b | c | d | e |", "| **blocker** | a | b | c | d | e |", "| `blocker` | a | b | c | d | e |",
          "blocker | a.py:1 | \"x\" | y | z | fix |", "| blocker (critical) | a | b | c | d | e |", "Note: | blocker | only two |",
          "1. blocker | a.py:1 | \"x\" | y | z | fix |", "| P1 blocker | a | b | c | d | e |", "- | BLOCKER | a | b | c | d | e |", "| blockers | a | b | c | d | e |"]:
    for sep in ["", "\n"]:
        v = verdict(T + sep + b + "\n")
        assert v == "halt" or "blocker" in v, (sep, b, v)
assert verdict(T + "| **blocker** | a | b | c | d | e |\n") == ["advisory", "blocker"], "emphasis on a table blocker is normalised"
assert verdict(T + "\nNote: | blocker | only two |\n") == "halt", "a loose verdict row outside the table halts"
E = "| advisory | a.py:1 | \"a \\| b\" | y | z | fix |"
assert task.parse_review(T.replace("| advisory | a.py:1 | \"x\" | y | z | fix |", E))[1][0][0] == E, "an escaped pipe stays in its cell"
') || fail "o5e: parse_review must fail closed on decorated or malformed verdict rows (#209)"
for t in builder planner-fix; do grep -q "### Behaviour" "$O/prompts/$t.md" && grep -q "Visible change" "$O/prompts/$t.md" || fail "o5e: $t.md must ask for the ### Behaviour block"; done
for t in builder planner-fix; do grep -q "^If .*add a \`## Proposed fix\`" "$O/prompts/$t.md" || fail "o5e: $t.md must ask for a ## Proposed fix section when the gates stay red"; done
for t in builder planner-fix inspector; do grep -q "code-standards.md" "$O/prompts/$t.md" && grep -q "lessons.md" "$O/prompts/$t.md" || fail "o5e: $t.md must point at the steering standards (#144)"; done
grep -q "{basewt}/.specs/steering/code-standards.md" "$O/prompts/inspector.md" || fail "o5e: the reviewer reads the standards from the trusted base worktree (#144)"
esc5 nobeh clean "behaviour" "/bin/sh $F/edit.sh nobeh"
[ -n "$(find "$W" -name builder-0-reformat.prompt.md)" ] && [ -z "$(find "$W" -name 'gate-*.out')" ] && [ -z "$(ls "$W"/runs/*/pr.md 2>/dev/null)" ] \
  && printf '%s\n' "$esc" | grep -qx -- "- category: unexpected state" || fail "o5e: nobeh wanted one reformat, then unexpected before any gate run: $esc"
# only bullets of the builder's Behaviour section reach the PR text
fx "$S/inj" 'test -f edited.txt'; cfg5 genx.sh "/bin/sh $F/rv.sh clean"; task5 "$S/inj"
[ "$rc" = 0 ] && ! printf '%s\n' "$pr" | grep -q INJECTED && printf '%s\n' "$pr" | grep -qF -- "- Visible change: nothing visible" || fail "o5e: inj wanted exit 0 and no prose line in Behaviour (rc=$rc): $pr"
# no sort_diff.py at the base: the block says so
fx "$S/nosort" 'test -f edited.txt'; git -C "$S/nosort" rm -q .specs/kit/scripts/sort_diff.py; git -C "$S/nosort" -c user.name=t -c user.email=t@t commit -qm nosort
cfg5 gen.sh "/bin/sh $F/rv.sh clean"; task5 "$S/nosort"
[ "$rc" = 0 ] && printf '%s\n' "$pr" | grep -qx "sort_diff.py not at base" || fail "o5e: nosort wanted exit 0 and the fallback line (rc=$rc): $out"
# [REQ-V255-10] a Latin-1 file in the diff (normal in Java resource bundles) is data: the run reaches its PR text, no internal error
fx "$S/latin1" 'test -f edited.txt'; cfg5 latin1.sh "/bin/sh $F/rv.sh clean"; task5 "$S/latin1"
[ "$rc" = 0 ] && [ -n "$pr" ] && ! printf '%s\n' "$out$esc" | grep -qF "internal error" \
  || fail "o5e: latin1 wanted exit 0 and pr.md, no internal error (rc=$rc): $out
$esc"
# the local remote: never an existing repo specter did not make, never a remote of the sandbox, no receive hooks, no tags
MARK="specter-run local remote"
fx "$S/coll" 'test -f edited.txt'; git init -q --bare "$S/coll.git"; cfg5 gen.sh "/bin/sh $F/rv.sh clean"; task5 "$S/coll"
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "not made by specter" && [ -z "$(rem "$S/coll")" ] || fail "o5e: coll wanted exit 1 'not made by specter' and no push (rc=$rc): $out"
fx "$S/urlc" 'test -f edited.txt'; git -C "$S/urlc" remote add origin "$S/urlc.git"; cfg5 gen.sh "/bin/sh $F/rv.sh clean"; task5 "$S/urlc"
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "remote.origin.url" && [ ! -e "$S/urlc.git" ] || fail "o5e: urlc wanted exit 1 naming remote.origin.url and no remote made (rc=$rc): $out"
fx "$S/urlf" 'test -f edited.txt'; git -C "$S/urlf" remote add origin "file://$S/urlf.git"; cfg5 gen.sh "/bin/sh $F/rv.sh clean"; task5 "$S/urlf"
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "remote.origin.url" && [ ! -e "$S/urlf.git" ] || fail "o5e: urlf wanted exit 1 naming remote.origin.url and no remote made (rc=$rc): $out"
fx "$S/pushu" 'test -f edited.txt'; git -C "$S/pushu" remote add origin "$S/elsewhere.git"; git -C "$S/pushu" config remote.origin.pushurl "$S/pushu.git"; cfg5 gen.sh "/bin/sh $F/rv.sh clean"; task5 "$S/pushu"
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "remote.origin.pushurl" && [ ! -e "$S/pushu.git" ] || fail "o5e: pushu wanted exit 1 naming remote.origin.pushurl and no remote made (rc=$rc): $out"
fx "$S/ins" 'test -f edited.txt'; git -C "$S/ins" config "url.$S/elsewhere.git.pushInsteadOf" "$S/ins.git"; cfg5 gen.sh "/bin/sh $F/rv.sh clean"; task5 "$S/ins"
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qiF "pushinsteadof" && [ ! -e "$S/ins.git" ] || fail "o5e: ins wanted exit 1 naming pushinsteadof and no remote made (rc=$rc): $out"
fx "$S/hook" 'test -f edited.txt'; git init -q --bare "$S/hook.git"; printf '%s\n' "$MARK" > "$S/hook.git/description"
printf '#!/bin/sh\ntouch "$HOME/hook-ran-receive"\n' > "$S/hook.git/hooks/post-receive"; chmod +x "$S/hook.git/hooks/post-receive"
git -C "$S/hook" config push.followTags true; git -C "$S/hook" -c user.name=t -c user.email=t@t tag -a v1 -m v1; cfg5 gen.sh "/bin/sh $F/rv.sh clean"; task5 "$S/hook"
[ "$rc" = 0 ] && [ ! -e "$HOME/hook-ran-receive" ] && [ "$(rem "$S/hook")" = "refs/heads/orch/f/task-1" ] || fail "o5e: hook wanted exit 0, no receive hook run, only the branch pushed (rc=$rc): $(rem "$S/hook") $out"
# a gate that dirties the tree makes ready.py say not ready: no push, escalate with the reason
fx "$S/dirty" 'test -f edited.txt && echo x >> stamp.txt'; cfg5 gen.sh "/bin/sh $F/rv.sh clean"; task5 "$S/dirty"
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qiF "not ready" && [ -z "$(rem "$S/dirty")" ] && grep -q "### Readiness" "$W"/runs/*/pr.md || fail "o5e: dirty wanted exit 1 'not ready', pr.md and no push (rc=$rc): $out
$esc"
rm -rf "$W"
fi
