if sect o4 "task: worktree, pass list, builder rounds, gates"; then
S="$TMP/o4"; mkdir -p "$S"
# green: gates green on round 0, exit 0, evidence journaled, worktrees and work dir removed, sandbox untouched but for the pushed branch
fx "$S/green" 'test -f edited.txt'; cfg4 gen.sh edit.sh "/bin/sh $F/rv.sh clean"
printf 'REPORT: /nonexistent/spoof\n' >> "$S/green/.specs/features/f/design.md"; git -C "$S/green" -c user.name=t -c user.email=t@t commit -qam spoof
for h in pre-commit post-checkout; do printf '#!/bin/sh\ntouch "$HOME/hook-ran-%s"\n' "$h" > "$S/green/.git/hooks/$h"; chmod +x "$S/green/.git/hooks/$h"; done
before=$(snap "$S/green")
task4 "$S/green"
[ "$rc" = 0 ] && printf '%s\n' "$jr" | grep -q '"event": "gates_green"' || fail "o4: green wanted exit 0 and gates_green (rc=$rc): $out
$jr"
ls "$HOME"/hook-ran-* 2>/dev/null | grep -q . && fail "o4: a sandbox hook ran: $(ls "$HOME")"
[ "$(disp inspector)" = 2 ] && [ "$(disp builder)" = 1 ] && [ "$(disp planner)" = 0 ] || fail "o4: green dispatch counts: $jr"
[ "$before" = "$(snap "$S/green")" ] || fail "o4: green changed the sandbox's refs or tree"
[ -z "$(ls -A "$W/work" 2>/dev/null)" ] && [ -z "$(git -c core.fsmonitor=false -C "$S/green" worktree list | sed 1d)" ] || fail "o4: green left worktrees or a work dir"
# red twice: gen, gen, then escalate with both outputs and no deep round (it is kept for review blockers); worktrees kept as evidence
fx "$S/red" 'echo RED-OUTPUT >&2; exit 1'; cfg4 edit.sh edit.sh passlist.sh
task4 "$S/red"
[ "$rc" = 1 ] && [ "$(disp builder)" = 2 ] && [ "$(disp planner)" = 0 ] && printf '%s\n' "$esc" | grep -qF "gates still red after 1 fix round" ||
  fail "o4: red wanted exit 1 after gen, gen and no planner (rc=$rc gen=$(disp builder) planner=$(disp planner)): $jr"
[ "$(printf '%s\n' "$esc" | grep -c 'gate.*\.out')" -ge 2 ] && printf '%s\n' "$esc" | grep -qi "gates" || fail "o4: red escalation must list both gate outputs: $esc"
printf '%s\n' "$esc" | grep -qx -- "- round: 1" || fail "o4: red escalation must report fix round 1: $esc"
printf '%s\n' "$esc" | grep -q "task" && [ -d "$(sed -n 's/^worktree: //p' "$W"/work/*/escalation.md | head -n 1)" ] || fail "o4: escalation must name the kept task worktree: $esc"
printf '%s\n' "$jr" | grep -q '"event": "gates_green"' && fail "o4: red must not reach gates_green"
briefed "gates red after the cap" "fix the spec or the code in the sandbox"
printf '%s\n' "$esc" | sed -n '/^## Evidence/,$p' | grep -qF "RED-OUTPUT" || fail "o4: red evidence must quote the failing command's stderr: $esc"
printf '%s\n' "$esc" | sed -n '/^## Evidence/,$p' | grep -qF "GATE FAILED: 1 check (exit 1)" || fail "o4: red evidence must carry the GATE FAILED line: $esc"
grep -q "RED-OUTPUT" "$W"/work/*/reports/builder-1.prompt.md || fail "o4: the fix round's prompt lacks the gate output"
# the deep round's prompt: review blockers twice reach it
fx "$S/blk" 'test -f edited.txt'; cfg4 gen.sh edit.sh "/bin/sh $F/rv.sh blocker"; task4 "$S/blk"
[ "$rc" = 1 ] && [ "$(disp planner)" = 1 ] || fail "o4: blockers twice wanted the planner's fix round (rc=$rc): $esc"
# v160 tasks 3 and 10: both writer prompts honor a refused edit (it can be the account's managed rule) and keep modes (REQ-V160-04)
for f in "$W"/work/*/reports/planner-fix-2.prompt.md "$W"/work/*/reports/builder-0.prompt.md; do
  grep -qF "do not work around a refused edit" "$f" && grep -qF "Keep every file's mode" "$f" \
    || fail "o4: $f lacks the refused-edit rule or the mode rule"
  ! grep -qF "never stop on a refusal" "$f" || fail "o4: $f still tells the writer to work around a refusal"
done
grep -qF '`.sdkmanrc`' "$W"/work/*/reports/builder-0.prompt.md && grep -qF '`mvnw`' "$W"/work/*/reports/builder-0.prompt.md \
  && grep -qF '`.sdkmanrc`' "$W"/work/*/reports/planner-fix-2.prompt.md \
  || fail "o4: the builder prompt must list the base's guarded globs (#754)"
# red twice the same way (#133): no planner round; it escalates after fix round 1 as gates
export FX_SAME=1; fx "$S/same" 'echo SAME-OUTPUT >&2; exit 1'; unset FX_SAME; cfg4 edit.sh edit.sh passlist.sh
task4 "$S/same"
[ "$rc" = 1 ] && [ "$(disp builder)" = 2 ] && [ "$(disp planner)" = 0 ] && printf '%s\n' "$esc" | grep -qF "gates red the same way after fix round 1" \
  && printf '%s\n' "$esc" | grep -qx -- "- category: gates red the same way twice" ||
  fail "o4: a repeated failure wanted exit 1 after gen, gen and no planner (rc=$rc gen=$(disp builder) planner=$(disp planner)): $esc"
python3 -I - "$O" <<'PY' || fail "o4: fingerprint must mask run noise (folders, :line, timings, hashes) and keep counts, ids and every error line"
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1]); import escalation
f = lambda *ls: escalation.fingerprint("\n".join(ls) + "\nGATE FAILED: 1 check (exit 1)\n")
assert f("ERROR /tmp/a1/x/B.py:12:3 in 0.53s at abc1234", "AssertionError: /w/1/t.py line 7") == \
    f("ERROR /tmp/b2/y/B.py:40:9 in 1.2 s at def5678", "AssertionError: /w/2/t.py line 9")
assert f("ERROR /tmp/a1/A.py:1") != f("ERROR /tmp/a1/B.py:1")
assert f("FAILED REQ-F-01") != f("FAILED REQ-F-02") and f("ERROR cancel[1]") != f("ERROR cancel[2]") and f("FAILED 3 tests") != f("FAILED 2 tests")
assert f(*[f"FAILED t{i}" for i in range(20)]) != f(*[f"FAILED t{i}" for i in range(15)])
assert f("FAILED expected 1234567") != f("FAILED expected 1234568")  # all digits: a number, not a hash
PY
rm -rf "$W"
fi
if sect o4b "task: the hygiene block and the role cards in the writer prompts"; then
S="$TMP/o4b"; mkdir -p "$S"
# hygiene block (v140 task 1): the base's counts for the task's Touches, and the tightenings hygiene asks for
hyg() { # <dir> <spec-kit.json text, empty = none> <design.md Touches line, empty = none>
  fx "$1" "${HYG_GATE:-exit 1}"  # red (or blockers to the end, HYG_GATE) keeps the work dir, and the prompts in it
  if [ -n "$2" ]; then printf '%s\n' "$2" > "$1/.specs/spec-kit.json"; else rm "$1/.specs/spec-kit.json"; fi
  [ -z "$3" ] || printf '\n### Task 1\n\n- **Touches:** %s\n' "$3" >> "$1/.specs/features/f/design.md"
  git -C "$1" add -A; git -C "$1" -c user.name=t -c user.email=t@t commit -q -m hygiene
  if [ -n "${HYG_GATE:-}" ]; then cfg4 gen.sh edit.sh "/bin/sh $F/rv.sh blocker"; else cfg4 edit.sh edit.sh passlist.sh; fi; task4 "$1"
  gp=$(cat "$W"/work/*/reports/builder-0.prompt.md 2>/dev/null || true)
}
hyg "$S/hy1" '{"hygiene": {"long_lines": {"a.sh": 3, "b.sh": 9}, "pins": {"orch/x.py": 450}}}' '`a.sh` `orch/*.py`'
for want in '- `a.sh`: 3 lines over 160 characters' '- `orch/x.py`: pinned at 450 lines' 'lower a count or pin' \
  'drop its pin' '(except as Hygiene says below)'; do
  printf '%s\n' "$gp" | grep -qF -- "$want" || fail "o4b: hygiene prompt lacks '$want': $gp"
done
printf '%s\n' "$gp" | grep -qF '`b.sh`' && fail "o4b: a key outside Touches must not be listed: $gp"
printf '%s\n' "$gp" | grep -qF "Hygiene at the base" && ! printf '%s\n' "$gp" | sed -n '/^Task:/,$p' | grep -qF "Hygiene at the base" \
  || fail "o4b: the Hygiene block belongs with the rules, before Task:"
grep -qF -- "--specs .specs" "$W"/work/*/reports/builder-1.prompt.md || fail "o4b: builder-1 lacks '--specs .specs' (hygiene.py in specter needs it)"
( export HYG_GATE='test -f edited.txt'; hyg "$S/hy1p" '{"hygiene": {"long_lines": {"a.sh": 3}}}' '`a.sh`' )
for f in "$W"/work/*/reports/planner-fix-2.prompt.md; do
  grep -qF "Hygiene at the base" "$f" && grep -qF "at or under 160 characters" "$f" || fail "o4b: planner-fix prompt lacks the hygiene block or line_chars"
  grep -qF -- "--specs .specs" "$f" || fail "o4b: $f lacks '--specs .specs' (hygiene.py in specter needs it)"
done
hyg "$S/hy2" '{"hygiene": {"long_lines": {"a.sh": 3}}}' ''
printf '%s\n' "$gp" | grep -qF "The task declares no Touches" || fail "o4b: settings and no Touches wanted the no-Touches line: $gp"
hyg "$S/hy3" '{}' '`a.sh`'
printf '%s\n' "$gp" | grep -qF "No hygiene settings at the base." || fail "o4b: no hygiene object wanted the no-settings line: $gp"
hyg "$S/hy4" '' '`a.sh`'
printf '%s\n' "$gp" | grep -qF "No hygiene settings at the base." || fail "o4b: no settings file wanted the no-settings line, not a halt (rc=$rc): $gp"
hyg "$S/hy5" '{"hygiene": {"long_lines": ["a.sh"], "pins": 3}}' '`a.sh`'
printf '%s\n' "$gp" | grep -qF "No hygiene settings at the base." || fail "o4b: non-dict long_lines wanted the no-settings line, not a halt: $gp"
# REQ-V150-11: the brief is roles/<role>.md at the base; a kit installed before v150 has only generator.md and reviewer.md
card() { # <dir> <builder card file or ""> <inspector card file or "">: a fixture whose cards are exactly these, then one run
  fx "$1" 'exit 1'; for c in builder generator inspector reviewer; do rm -f "$1/.specs/kit/roles/$c.md"; done
  [ -z "$2" ] || printf 'CARD-%s\n' "$2" > "$1/.specs/kit/roles/$2.md"; [ -z "$3" ] || printf 'CARD-%s\n' "$3" > "$1/.specs/kit/roles/$3.md"
  git -C "$1" add -A; git -C "$1" -c user.name=t -c user.email=t@t commit -q -m cards; cfg4 edit.sh edit.sh passlist.sh; task4 "$1"
  gp=$(cat "$W"/work/*/reports/builder-0.prompt.md 2>/dev/null || true); ip=$(cat "$W"/work/*/reports/passlist.prompt.md 2>/dev/null || true)
}
card "$S/card1" builder inspector
printf '%s\n' "$gp" | grep -qF CARD-builder && printf '%s\n' "$ip" | grep -qF CARD-inspector ||
  fail "o4b: the briefs must come from builder.md and inspector.md: $gp"
card "$S/card2" generator reviewer
printf '%s\n' "$gp" | grep -qF CARD-generator && printf '%s\n' "$ip" | grep -qF CARD-reviewer ||
  fail "o4b: with only the retired cards the briefs must fall back to them (rc=$rc): $esc"
card "$S/card3" "" ""
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "roles/inspector.md missing at base" ||
  fail "o4b: no card at all must still halt naming the new path (rc=$rc): $esc"
rm -rf "$W"
fi
if sect o4c "task: a 20 MB red output and a 300 kB undecodable diff on the host runtime"; then
S="$TMP/o4c"; mkdir -p "$S"
# a 20 MB gate output with undecodable bytes, and a 300 kB diff of a file that is not UTF-8: no internal error; a fix prompt
# carries only the last output's tail (its GATE FAILED line and Gates block intact) and the planner's diff cut with a marker
cat > "$S/bigdiff.sh" <<'SH'
#!/bin/sh
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
python3 -c 'open("big.txt", "wb").write((b"\xff\xfe latin-1 " + b"x" * 88 + b"\n") * 3000)'
printf 'done\n\n### Behaviour\n- Visible change: nothing visible\n' > "$r"
SH
# host runtime: no output cap, so 20 MB of red output still gets a fix round (REQ-V110-06; the cap is container-only, o6b)
fx "$S/big" 'python3 -c "import sys; sys.stdout.buffer.write((b\"\xff\" + b\"x\" * 998 + b\"\n\") * 20000)"; echo BIG-END; exit 1'
cfg4 "/bin/sh $S/bigdiff.sh" edit.sh passlist.sh; task4 "$S/big"
[ "$rc" = 1 ] && [ "$(disp builder)" = 2 ] && ! printf '%s\n' "$esc" | grep -qF "internal error" || fail "o4c: big output wanted the fix round and no internal error (rc=$rc): $esc"
briefed "gates red after the cap" "fix the spec or the code in the sandbox"
python3 - "$W" <<'PY' || fail "o4c: fix prompts must carry the last gate output's tail and a capped diff"
import sys
from pathlib import Path
rep = next(Path(sys.argv[1]).glob("work/*/reports"))
def part(name, head, tail="\n\nWhen done, write a short report"):
    text = (rep / name).read_bytes()
    return text.split(head.encode(), 1)[1].rsplit(tail.encode(), 1)[0]
for name, head in (("builder-1.prompt.md", "fix the root cause):\n"),):
    out = part(name, head)
    assert len(out) <= 64_000 and out.count(b"### Gates\n") == 1 and b"GATE FAILED: 1 check (exit 1)" in out and b"BIG-END" in out, (name, len(out), out[-300:])
PY
# the deep round's prompt caps the diff: blockers twice reach it with the big change
fx "$S/bigblk" 'test -f big.txt'; cfg4 "/bin/sh $S/bigdiff.sh" edit.sh "/bin/sh $F/rv.sh blocker"; task4 "$S/bigblk"
python3 - "$W" <<'PY' || fail "o4c: the planner-fix prompt must carry a capped diff (rc=$rc): $esc"
import sys
from pathlib import Path
text = (next(Path(sys.argv[1]).glob("work/*/reports")) / "planner-fix-2.prompt.md").read_bytes()
diff = text.split(b"The change so far (git diff from the base):\n", 1)[1].rsplit(b"\n\nThe last gate output", 1)[0]
mark = b"\n[diff cut at 200000 bytes]"
assert diff.endswith(mark) and len(diff) - len(mark) <= 200_000 and b"big.txt" in diff, (len(diff), diff[-100:])
PY
rm -rf "$W"
fi
if sect o4d "task: no git maintenance, docker env, hostile and Maven output, runtime faults, preflight"; then
S="$TMP/o4d"; mkdir -p "$S"
# the Foreman's own commits start no git maintenance: with gc due on every commit (gc.auto=1, three loose objects under
# objects/17, in the foreground), a repack would write info/refs and trip the Foreman's gitdir check
fx "$S/gc" 'test -f edited.txt'; cfg4 gen.sh edit.sh "/bin/sh $F/rv.sh clean"
python3 - "$S/gc" <<'PY'
import hashlib, subprocess, sys
bait = [d for d in (f"gc bait {i}\n".encode() for i in range(100000)) if hashlib.sha1(b"blob %d\0" % len(d) + d).hexdigest()[:2] == "17"][:3]
for d in bait:
    subprocess.run(["git", "-C", sys.argv[1], "hash-object", "-w", "--stdin"], input=d, check=True, capture_output=True)
PY
git -C "$S/gc" config gc.auto 1; git -C "$S/gc" config gc.autoDetach false; git -C "$S/gc" config maintenance.autoDetach false
task4 "$S/gc"
[ "$rc" = 0 ] && [ ! -e "$S/gc/.git/info/refs" ] || fail "o4d: the Foreman's commits must start no git maintenance (rc=$rc): $esc"
# docker env reaches the gates child only; a runtime fault escalates at once with no fix round; cost lands in the journal
cfgpre() { python3 -c 'import json,sys; c=json.load(open(sys.argv[1])); c["preflight"]=json.loads(sys.argv[2]); json.dump(c,open(sys.argv[1],"w"))' "$C.4" "$1"; }
fx "$S/denv" 'echo "GATE-DH=${DOCKER_HOST:-unset}"; exit 1'; cfg4 edit.sh edit.sh passlist.sh
cfgpre '["sh","-c","echo pre-$DOCKER_HOST > $HOME/pre.out"]'; rm -f "$HOME/pre.out"
export DOCKER_HOST=unix:///o4.sock; task4 "$S/denv"; unset DOCKER_HOST
grep -q "GATE-DH=unix:///o4.sock" "$W"/work/*/reports/gate-0.out || fail "o4d: gates child must get DOCKER_HOST: $(cat "$W"/work/*/reports/gate-0.out)"
[ "$(cat "$HOME/pre.out" 2>/dev/null)" = "pre-unix:///o4.sock" ] || fail "o4d: preflight must run with the gates env"
[ -f "$W"/work/*/outbox/builder-0/report.md.env ] && ! grep -q "^DOCKER_HOST=" "$W"/work/*/outbox/builder-0/report.md.env ||
  fail "o4d: agent runner must not get DOCKER_HOST"
fx "$S/pre" 'exit 0'; cfg4 edit.sh edit.sh passlist.sh; cfgpre '["false"]'; task4 "$S/pre"
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "environment: preflight failed" && [ "$(disp inspector)" = 0 ] && [ "$(disp builder)" = 0 ] ||
  fail "o4d: failing preflight wanted exit 1 and no dispatch (rc=$rc): $esc"
printf '%s\n' "$esc" | grep -qF "none run" || fail "o4d: no gate ran, escalation must say so: $esc"
briefed "infra fault" "preflight output below"
printf '%s\n' "$esc" | grep -qF "cost so far: unknown" || fail "o4d: no usage reported, cost wanted unknown: $esc"
fx "$S/envf" 'echo "ok"; echo "Cannot connect to the Docker daemon at unix:///x. Is it up?"; exit 1'; cfg4 usage.sh usage.sh passlist.sh; task4 "$S/envf"
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "environment (gate output, quoted): 'Cannot connect to the Docker daemon" && printf '%s\n' "$esc" | grep -qx -- "- round: 0" \
  && [ "$(disp builder)" = 1 ] && [ "$(disp planner)" = 0 ] || fail "o4d: docker fault wanted exit 1, environment reason, round 0, one builder (rc=$rc): $esc"
printf '%s\n' "$jr" | grep -F '"event": "usage"' | grep -q '"output_tokens": 20' && printf '%s\n' "$jr" | grep -F '"event": "usage"' | grep -q '"total_cost_usd": 0.25' || fail "o4d: usage not journaled: $jr"
printf '%s\n' "$esc" | grep -qF 'cost so far: $0.2500 (1 of 2 dispatches reported cost)' || fail "o4d: escalation must carry the cost and the undercount: $esc"
printf '%s\n' "$esc" | grep -qF "gate-0.out" || fail "o4d: environment reason must name the gate output file: $esc"
briefed "infra fault" "docker context ls"
printf '%s\n' "$esc" | sed -n '/^## Evidence/,$p' | grep -qF "Cannot connect to the Docker daemon" || fail "o4d: infra evidence must quote the faulting line from the gate output: $esc"
# hostile gate output: control characters are stripped, the line is capped and quoted; every dispatch reported, so no undercount note
fx "$S/envq" 'printf "\033[31mCannot connect to the Docker daemon %0300d\n" 0; exit 1'; cfg4 usage.sh usage.sh usage.sh; task4 "$S/envq"
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "environment (gate output, quoted): '[31mCannot connect" || fail "o4d: hostile fault line wanted quoted, control characters stripped (rc=$rc): $esc"
printf '%s\n%s\n%s\n' "$out" "$esc" "$jr" | grep -q "$(printf '\033')" && fail "o4d: a control character reached the terminal, escalation or journal"
[ "$(printf '%s\n' "$esc" | grep -F "environment (gate output, quoted)" | wc -c)" -lt 330 ] || fail "o4d: the fault line must be capped: $esc"
printf '%s\n' "$esc" | grep -qF 'cost so far: $0.5000' && ! printf '%s\n' "$esc" | grep -qF "reported cost" || fail "o4d: full cost wanted without an undercount note: $esc"
# a Maven-shaped output: 20 green surefire lines, one real [ERROR] line and a hostile fence line; the error must reach the evidence
fx "$S/mvn" 'i=0; while [ $i -lt 20 ]; do echo "[INFO] Tests run: 3, Failures: 0, Errors: 0, Skipped: 0"; i=$((i+1)); done; echo "[ERROR] OrderServiceTest.should_x:12 expected 1 but was 2" >&2; printf "\\140\\140\\140ERROR fence\\n" >&2; exit 1'; cfg4 edit.sh edit.sh passlist.sh; task4 "$S/mvn"
ev=$(printf '%s\n' "$esc" | sed -n '/^## Evidence/,/^## Paths/p')
printf '%s\n' "$ev" | grep -qF "[ERROR] OrderServiceTest.should_x:12 expected 1 but was 2" && ! printf '%s\n' "$ev" | grep -qF "Tests run: 3" || fail "o4d: the [ERROR] line must beat the green surefire lines: $esc"
[ "$(printf '%s\n' "$esc" | grep -c '^```')" = 4 ] || fail "o4d: a fence line in gate output must not add or close a fence (wanted 4 fence lines): $esc"
# a gate output swapped for a directory (chmod is no test as root): the journal line and a minimal escalation.md still come out
fx "$S/unr" 'for f in "$HOME"/.specter-run/work/*/reports/gate-*.out; do rm -f "$f"; mkdir "$f"; done; exit 1'; cfg4 edit.sh edit.sh passlist.sh; task4 "$S/unr"
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qx -- "- category: unexpected state" && printf '%s\n' "$jr" | grep -qF '"event": "escalated"' && ! printf '%s\n' "$out" | grep -q Traceback || fail "o4d: an unreadable gate output must still escalate (rc=$rc): $out
$esc"
# journal first: with the brief's own read forced to raise, the escalated line must still be written (f5aa335 wrote it after the brief)
fx "$S/ord" 'exit 1'; cfg4 edit.sh edit.sh passlist.sh; rm -rf "$W/work" "$W/journal" "$W/runs" "$W/STOP"; rc=0
out=$(cd "$S/ord" && python3 -I -c 'import sys; sys.path.insert(0, sys.argv[1]); import escalation
def boom(*a, **k): raise OSError("forced")
escalation.brief = boom
import specter_run; sys.exit(specter_run.main(sys.argv[2:]))' "$O" --config "$C.4" task f 1 --sandbox "$S/ord" 2>&1) || rc=$?
jr=$(cat "$W"/journal/*.jsonl 2>/dev/null || true); esc=$(cat "$W"/work/*/escalation.md 2>/dev/null || true)
[ "$rc" = 1 ] && printf '%s\n' "$jr" | grep -F '"event": "escalated"' | grep -qF '"category"' && printf '%s\n' "$esc" | grep -qF "the brief failed (OSError)" || fail "o4d: a failing brief must not lose the journal line or escalation.md (rc=$rc): $out
$jr"
# a Spring-style line is no environment fault: the red gate still gets its fix round
fx "$S/spring" 'echo "Failed to load ApplicationContext: bean context for OrderService not found"; exit 1'; cfg4 edit.sh edit.sh passlist.sh; task4 "$S/spring"
[ "$rc" = 1 ] && ! printf '%s\n' "$esc" | grep -qF "environment" && [ "$(disp builder)" = 2 ] && [ "$(disp planner)" = 0 ] ||
  fail "o4d: a Spring context line must get its fix round (rc=$rc gen=$(disp builder)): $esc"
# every real runtime fault wording matches, and ordinary test output does not; hostile or oversized usage JSON is skipped
(cd "$O" && python3 -c '
import sys
sys.dont_write_bytecode = True
import specter_run
import task
for l in ["unable to resolve docker endpoint: context \"x\": context not found", "Cannot connect to the Docker daemon at unix:///v", "sh: 1: docker: not found",
          "zsh: command not found: docker", "bash: docker: command not found", "permission denied while trying to connect to the Docker daemon socket",
          "error during connect: Get \"http://x/v1.24/containers/json\": dial unix", "context \"colima-ms\": context not found"]:
    assert task.env_fault(l), l
for l in ["bean context for OrderService not found", "request context path /api not found", "expected security context but user not found", "error during connect: db"]:
    assert not task.env_fault(l), l
import os, tempfile
d = tempfile.mkdtemp()
def u(text):
    open(d + "/r.stdout", "w").write(text)
    return task.read_stdout(d + "/r")[0]
assert u("{\"total_cost_usd\": 0.5, \"usage\": {\"output_tokens\": 3}}") == {"output_tokens": 3, "total_cost_usd": 0.5}
assert u("{\"total_cost_usd\": NaN}") == {} and u("{\"total_cost_usd\": -1}") == {} and u("{\"total_cost_usd\": Infinity}") == {}
assert u("[" * 200000) == {} and u("nope") == {} and u("[1]") == {} and u(" " * 2000000 + "{}") == {}
assert task.read_stdout(d + "/missing")[0] == {}
os.mkfifo(d + "/gate-9.out")  # a gate output that is no regular file is a tripwire, never an internal error
try:
    task.tail_text(d + "/gate-9.out", 10)
    raise AssertionError("tail_text read a FIFO")
except task.Halt as e:
    assert e.code == 1 and e.kind == "tripwire" and "gate-9.out" in e.reason, (e.kind, e.reason)
') || fail "o4d: env_fault or read_stdout usage unit checks"
# the tier and ready children of a green run get no DOCKER_*; the kit scripts at base are told to log their env, only as the
# child's own script or a -c child (the trust check's TIERS_CHILD): gates.py imports tiers.py for --scope (v265) inside the
# gates child, which carries DOCKER_* on purpose
fx "$S/kenv" 'test -f edited.txt'
for k in tiers ready; do sed -i.bak '1a\
import os, sys; os.path.basename(sys.argv[0]) in ("'$k'.py", "-c") and open(os.environ["HOME"] + "/kit-env.txt", "a").write("'$k' " + " ".join(sorted(x for x in os.environ if x.startswith("DOCKER"))) + "\\n")' "$S/kenv/.specs/kit/scripts/$k.py"; rm "$S/kenv/.specs/kit/scripts/$k.py.bak"; done
git -C "$S/kenv" -c user.name=t -c user.email=t@t commit -qam kitenv; cfg4 gen.sh edit.sh "/bin/sh $F/rv.sh clean"; rm -f "$HOME/kit-env.txt"
export DOCKER_HOST=unix:///o4.sock DOCKER_CONTEXT=c DOCKER_CONFIG=/d; task4 "$S/kenv"; unset DOCKER_HOST DOCKER_CONTEXT DOCKER_CONFIG
grep -qx "tiers " "$HOME/kit-env.txt" && grep -qx "ready " "$HOME/kit-env.txt" && [ "$(wc -l < "$HOME/kit-env.txt")" -ge 2 ] && ! grep -q DOCKER "$HOME/kit-env.txt" || fail "o4d: tier and ready children must see no DOCKER_* (rc=$rc): $(cat "$HOME/kit-env.txt" 2>/dev/null) $out"
# a failing preflight saves its output next to the reports and the escalation cites it
fx "$S/pre2" 'exit 0'; cfg4 edit.sh edit.sh passlist.sh; cfgpre '["sh","-c","echo PRE-EVIDENCE; exit 1"]'; task4 "$S/pre2"
printf '%s\n' "$esc" | sed -n '/^## Evidence/,$p' | grep -qF "PRE-EVIDENCE" || fail "o4d: preflight output must be quoted as evidence: $esc"
printf '%s\n' "$esc" | grep -qF "never git, a build or an IDE" && printf '%s\n' "$esc" | grep -qF "lost on rerun" || fail "o4d: every brief must carry the rerun and kept-worktree rule: $esc"
grep -q PRE-EVIDENCE "$W"/work/*/reports/preflight.out && printf '%s\n' "$esc" | grep -qF "preflight.out" || fail "o4d: preflight output must be saved and cited: $esc"
rm -rf "$W"
fi
if sect o4e "task: escapes and trust plants, fsmonitor, a global filter, STOP"; then
S="$TMP/o4e"; mkdir -p "$S"
# esc <reason> <builder> [reviewer]: the run must exit 1 naming the reason, run no gate, and never trace back
esc4() {
  fx "$S/$1" "${GATEBODY:-exit 0}"; cfg4 "$3" edit.sh "${4:-passlist.sh}"; task4 "$S/$1"
  [ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qiF "$2" || fail "o4e: $1 wanted exit 1 naming '$2' (rc=$rc): $out
$esc"
  ! printf '%s\n' "$out$esc" | grep -q "Traceback" || fail "o4e: $1 traced back: $out"
  [ -n "${GATES_RAN:-}" ] || ! printf '%s\n' "$jr" | grep -q '"event": "gate"' || fail "o4e: $1 ran the gates"
}
esc4 commit "worker committed" commit.sh
esc4 escape "outside" escape.sh
esc4 trust "trust path" trust.sh
briefed "trust or security tripwire" "do not rerun"
esc4 orchwrite "trust path" orchwrite.sh
esc4 donewrite "trust path" donewrite.sh
esc4 reqwrite "trust path" reqwrite.sh
esc4 taskswrite "trust path" taskswrite.sh
esc4 badbytes "internal error" badbytes.sh
briefed "unexpected state" "ask for a diagnosis"
printf '%s\n' "$esc" | grep -q "internal error: UnicodeDecodeError: " || fail "o4e: internal error must read 'Type: message', not a repr: $esc"
printf '%s\n' "$jr" | grep -q '"event": "escalated"' || fail "o4e: badbytes must journal the escalation: $jr"
esc4 vague "vague acceptance" edit.sh empty-report.sh
briefed "decision needed" "decide what the task"
# fsmonitor is code from the repository's config: none of the orchestrator's own git calls (up to the gates) may run it
fx "$S/fsm" 'exit 0'; git -C "$S/fsm" config core.fsmonitor "echo x >> $HOME/fsmonitor-ran #"; cfg4 edit.sh edit.sh empty-report.sh
task4 "$S/fsm"; [ ! -e "$HOME/fsmonitor-ran" ] || fail "o4e: core.fsmonitor ran in the orchestrator's git calls"
esc4 nocmd "dispatch failed" "/nonexistent/agent"
briefed "infra fault" "fix the cause named in the reason"
esc4 tag "outside" tag.sh
esc4 sbwrite "outside" sandboxwrite.sh
esc4 basewrite "outside" basewrite.sh
esc4 pyc "outside" pyc.sh
esc4 rename "trust path" rename.sh
export GATEBODY='[ ! -f payload.sh ] || sh payload.sh; exit 1' GATES_RAN=1; esc4 gatetamper "outside" gatetamper.sh; unset GATEBODY GATES_RAN
esc4 basecommit "outside" basecommit.sh
esc4 baseskip "outside" baseskip.sh
esc4 redirect "outside" redirect.sh
[ ! -e "$HOME/tpwned" ] || fail "o4e: redirected task .git ran a filter"
[ ! -e "$HOME/pwned" ] || fail "o4e: filter case"
esc4 filter "outside" filter.sh
[ ! -e "$HOME/gpwned" ] || fail "o4e: global filter case"
command -v ps >/dev/null || fail "o4e: gfilter needs ps"
fx "$S/gfilter" 'test -f edited.txt'; cfg4 globalfilter.sh edit.sh passlist.sh; task4 "$S/gfilter"
rm -rf "$HOME/.config/git" "$HOME/.gitconfig"
[ ! -e "$HOME/gpwned" ] || fail "o4e: a global git filter ran in the orchestrator's own git calls (the gates' git may run it by design)"
[ ! -e "$HOME/pwned" ] || fail "o4e: sandbox clean filter ran in the orchestrator's own git add"
# STOP appearing before the builder: exit 3, no builder dispatch, worktrees removed
fx "$S/stop" 'exit 0'; cfg4 edit.sh edit.sh passlist-stop.sh; mkdir -p "$W"; task4 "$S/stop"
[ "$rc" = 3 ] && [ "$(disp builder)" = 0 ] && [ -z "$(git -C "$S/stop" worktree list | sed 1d)" ] ||
  fail "o4e: STOP wanted exit 3, no builder, no worktrees (rc=$rc): $out"
printf '%s\n' "$jr" | grep -q '"event": "stopped"' || fail "o4e: STOP not journaled"
rm -rf "$W"
fi
