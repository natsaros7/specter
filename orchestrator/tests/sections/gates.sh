if sect o7 "gates: guarded scripts, host allowlist, clean export, no planted files or symlinks"; then
S="$TMP/o7"
# the scripts a Gates row runs are trust files: editing one halts before any gate runs (both runtimes' dispatch path)
for edit in scripts/check.sh mvnw .mvn/wrapper.properties scripts/sub/x.sh; do
  rm -rf "$S/e"; fx "$S/e" 'exit 0'; mkdir -p "$S/e/$(dirname "$edit")"; echo x > "$S/e/$edit"; git -C "$S/e" add -A; git -C "$S/e" -c user.name=t -c user.email=t@t commit -qm "add $edit"
  printf '#!/bin/sh\nr=$(sed -n "s/^REPORT: //p" | tail -n 1)\nmkdir -p "$(dirname %s)"; echo y >> %s\necho done > "$r"\n' "$edit" "$edit" > "$S/edit-$$.sh"
  cfg4 "/bin/sh $S/edit-$$.sh" edit.sh passlist.sh; task4 "$S/e"
  [ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "trust path touched: $edit" && ! printf '%s\n' "$jr" | grep -q '"event": "gate"' || fail "o7: editing $edit wanted a trust halt before the gates (rc=$rc): $esc"
done
[ ! -e "$HOME/gate-script-ran" ] || fail "o7: a gate script ran"
# v140 task 4: a guarded path the task's Touches name exactly is a guarded-task halt (deliver by hand); a glob or no Touches stays a tripwire
for decl in '`orchestrator/x`' '`orchestrator/*`' ''; do
  rm -rf "$S/e"; fx "$S/e" 'exit 0'; mkdir -p "$S/e/orchestrator"; echo x > "$S/e/orchestrator/x"
  [ -z "$decl" ] || printf '\n### Task 1\n\n- **Touches:** %s\n' "$decl" >> "$S/e/.specs/features/f/design.md"
  git -C "$S/e" add -A; git -C "$S/e" -c user.name=t -c user.email=t@t commit -qm decl
  printf '#!/bin/sh\nr=$(sed -n "s/^REPORT: //p" | tail -n 1)\necho y >> orchestrator/x\necho done > "$r"\n' > "$S/edit-$$.sh"
  cfg4 "/bin/sh $S/edit-$$.sh" edit.sh passlist.sh; task4 "$S/e"
  [ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "trust path touched: orchestrator/x" || fail "o7: declared '$decl' wanted a trust halt (rc=$rc): $esc"
  if [ "$decl" = '`orchestrator/x`' ]; then briefed "trust or security tripwire" "deliver it by hand"
    printf '%s\n' "$esc" | grep -qx -- '- rung: maintainer' || fail "o7: a guarded-task brief wants '- rung: maintainer' with no suffix: $esc"
  else briefed "trust or security tripwire" "do not rerun until you know who put the path"; fi
done
# fxrow <dir> <check.sh body> <row>: fx with that one Gates row
fxrow() {
  fx "$1" "$2"
  python3 - "$1/.specs/steering/spec-rules.md" "$3" <<'PY'
import sys
p, cmd = sys.argv[1:]
s = open(p).read().replace("`sh scripts/check.sh`", "`" + cmd.replace("|", "\\|") + "`")
open(p, "w").write(s)
PY
  git -C "$1" -c user.name=t -c user.email=t@t commit -qam "row"
}
nodisp() { [ "$(disp inspector)" = 0 ] && [ "$(disp builder)" = 0 ]; }
# host: a row that runs a repo-relative script nobody guards is refused before any dispatch
for cmd in 'sh tools/check.sh' 'bash tools/check.sh' 'python3 tools/check.py' 'sh scripts/check.sh && sh tools/other.sh'; do
  rm -rf "$S/u"; fxrow "$S/u" 'exit 0' "$cmd"; cfg4 edit.sh edit.sh passlist.sh; task4 "$S/u"
  [ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "tools/" && printf '%s\n' "$esc" | grep -qiF "not guarded" && nodisp || fail "o7: row '$cmd' wanted a halt naming the unguarded script, no dispatch (rc=$rc): $esc"
done
# host: allowlist only, so build tools and interpreters of worker files never run on the host
for cmd in './mvnw -q test' 'make test' 'npm test' 'env sh scripts/check.sh' 'timeout 60 sh scripts/check.sh' '. scripts/check.sh' \
           'sh -c "sh scripts/check.sh"' 'python3 -m pytest' 'FOO=1 sh scripts/check.sh' 'sh scripts/check.sh $(cat x)' \
           'sh scripts/check.sh & make' './tools/check.sh' 'sh -e scripts/check.sh'; do
  rm -rf "$S/a"; fxrow "$S/a" 'exit 0' "$cmd"; cfg4 edit.sh edit.sh passlist.sh; task4 "$S/a"
  [ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "runtime host runs only" && nodisp || fail "o7: host row '$cmd' wanted an allowlist halt, no dispatch (rc=$rc): $esc"
done
# host: guarded scripts, mkdir -p and redirections pass
fxrow "$S/ok" 'test -f edited.txt' 'python3 .specs/kit/scripts/gates.py --help > /dev/null && mkdir -p target && sh scripts/check.sh > target/build.log 2>&1'
echo 'target/' >> "$S/ok/.gitignore"; git -C "$S/ok" -c user.name=t -c user.email=t@t commit -qam ignore
cfg4 gen.sh edit.sh "/bin/sh $F/rv.sh clean"; task4 "$S/ok"
[ "$rc" = 0 ] || fail "o7: allowlisted rows must pass (rc=$rc): $out $esc"
# container: a row that needs docker is refused by name (the gate container has none); any other shape runs in it
fxrow "$S/cd" 'exit 0' 'sh scripts/mvnw-docker.sh -B verify'; cfg6 edit.sh edit.sh passlist.sh; task6 "$S/cd"
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "mvnw-docker.sh -B verify" && printf '%s\n' "$esc" | grep -qF "no docker" && nodisp || fail "o7: container row needing docker wanted a halt naming it (rc=$rc): $esc"
fxrow "$S/cok" 'test -f edited.txt' 'sh -c "sh scripts/check.sh"'; cfg6 gen.sh edit.sh "/bin/sh $F/rv.sh clean"; task6 "$S/cok"
[ "$rc" = 0 ] || fail "o7: container must run a row host mode refuses (rc=$rc): $out $esc"
# a green gate run must carry exactly one Gates block, its verdict last
rm -rf "$S/cok" "$S/cok.git"; fx "$S/cok" 'test -f edited.txt'; cfg6 gen.sh edit.sh "/bin/sh $F/rv.sh clean"; : > "$LOG.trailer"; task6 "$S/cok"; rm -f "$LOG.trailer"
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "Gates block" || fail "o7: a second Gates block after a green run wanted a halt (rc=$rc): $esc"
# planted files the commit leaves out never reach a gate: an ignored json.py next to a kit script (via a .gitignore edit),
# an ignored target/build.log symlink out of the sandbox. Host mode: git clean after the commit; container mode: the export.
for mode in 4 6; do
  rm -f "$HOME/planted-ran"; rm -rf "$S/j" "$S/j.git"; fxrow "$S/j" 'test -f edited.txt' 'python3 .specs/kit/scripts/spec_lint.py --specs .specs && sh scripts/check.sh'
  cfg$mode "/bin/sh $F/plant.sh json" edit.sh "/bin/sh $F/rv.sh clean"; task$mode "$S/j"
  [ ! -e "$HOME/planted-ran" ] || fail "o7: runtime $mode: a gate imported the planted, ignored json.py"
  [ "$rc" = 0 ] || fail "o7: runtime $mode: json plant wanted a green run without it (rc=$rc): $out $esc"
  echo orig > "$HOME/victim"; rm -rf "$S/l" "$S/l.git"; fxrow "$S/l" 'test -f edited.txt' 'mkdir -p target && sh scripts/check.sh > target/build.log 2>&1'
  cfg$mode "/bin/sh $F/plant.sh link" edit.sh "/bin/sh $F/rv.sh clean"; task$mode "$S/l"
  [ "$(cat "$HOME/victim")" = orig ] || fail "o7: runtime $mode: a gate wrote through the planted target/build.log symlink"
  [ "$rc" = 0 ] || fail "o7: runtime $mode: link plant wanted a green run without it (rc=$rc): $out $esc"
  # a symlink in the committed diff halts before any gate
  rm -rf "$S/s" "$S/s.git"; fx "$S/s" 'test -f edited.txt'; cfg$mode "/bin/sh $F/plant.sh commit-link" edit.sh "/bin/sh $F/rv.sh clean"; task$mode "$S/s"
  [ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "symlink" && printf '%s\n' "$esc" | grep -qF "committed-link" && ! printf '%s\n' "$jr" | grep -q '"event": "gate"' \
    || fail "o7: runtime $mode: a committed symlink wanted a halt before the gates (rc=$rc): $esc"
  # a nested repo: git would recurse into it as a gitlink and run its own config's clean filter on the host
  rm -f "$HOME/nested-ran"; rm -rf "$S/n" "$S/n.git"; fx "$S/n" 'test -f edited.txt'; cfg$mode "/bin/sh $F/plant.sh nested" edit.sh "/bin/sh $F/rv.sh clean"; task$mode "$S/n"
  [ ! -e "$HOME/nested-ran" ] || fail "o7: runtime $mode: a host git ran the nested repo's clean filter"
  [ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "nested repository" && printf '%s\n' "$esc" | grep -qF "sub/.git" && ! printf '%s\n' "$jr" | grep -q '"event": "gate"' \
    || fail "o7: runtime $mode: a nested repo wanted a halt before git add (rc=$rc): $esc"
  # the same repo behind an unlistable directory: the walk must halt, not skip it
  rm -f "$HOME/nested-ran"; rm -rf "$S/n" "$S/n.git"; fx "$S/n" 'test -f edited.txt'; cfg$mode "/bin/sh $F/plant.sh xonly" edit.sh "/bin/sh $F/rv.sh clean"; task$mode "$S/n"
  chmod -R u+rwx "$W"/work/*/task/d 2>/dev/null || true  # so the next run can remove the kept worktree
  why="unreadable directory: d/sub"; [ "$(id -u)" != 0 ] || why="nested repository planted in the task worktree: d/sub/.git"  # root lists a 111 dir
  [ ! -e "$HOME/nested-ran" ] && [ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "$why" && ! printf '%s\n' "$jr" | grep -q '"event": "gate"' \
    || fail "o7: runtime $mode: an unlistable directory wanted a halt before git add (rc=$rc): $esc"
done
[ "$(cat "$HOME/victim")" = orig ] || fail "o7: the victim file changed"
# the export holds exactly the head's tracked files (and a .git at that commit), never an ignored or untracked plant
rm -rf "$S/x" "$S/xo"; fx "$S/x" 'exit 0'; printf 'target/\nj.py\n' >> "$S/x/.gitignore"; git -C "$S/x" -c user.name=t -c user.email=t@t commit -qam ign
mkdir -p "$S/x/target"; ln -s "$HOME/victim" "$S/x/target/build.log"; echo x > "$S/x/j.py"; echo x > "$S/x/untracked.txt"
(cd "$O" && python3 -c '
import sys
from pathlib import Path
import gatebox, specter_run as s
src, dst = Path(sys.argv[1]), Path(sys.argv[2])
head = s._git(src, "rev-parse", "HEAD").stdout.strip()
gatebox.export(src, head, dst)
want = sorted(s._git(src, "ls-files").stdout.split())
got = sorted(str(p.relative_to(dst)) for p in dst.rglob("*") if ".git" not in p.relative_to(dst).parts and not p.is_dir())
assert got == want, (got, want)
assert s._git(dst, "rev-parse", "HEAD").stdout.strip() == head
(dst / "big").write_bytes(b"x" * 300_000); (dst / "ln").symlink_to("big")
assert 300_000 <= gatebox.disk_use(dst) < 300_000 + 10_000_000, gatebox.disk_use(dst)
(dst / "big").unlink(); (dst / "ln").unlink()
try:
    gatebox.export(src, head, dst)
    raise SystemExit("export reused an existing dir")
except FileExistsError:
    pass
' "$S/x" "$S/xo") || fail "o7: export"
rm -rf "$W"
fi

if sect o20 "trust: spec-kit.json edits pass only when they tighten pins, long_lines or functions (D7)"; then
S="$TMP/o20"
# ratchet <name> <python statements editing the config text t, run in the worktree> <pass | the trust path the halt must name>
#   [text the halt reason must also hold]
# Base: budgets only for *.sh (p*.sh first); old.py (unbudgeted) and p.sh (budgeted) are pinned and in long_lines, mid.py exists unpinned;
# the worker may create files, edit t, or set t = None.
ratchet() {
  rm -rf "$S/e"; fx "$S/e" 'exit 0'; echo x > "$S/e/old.py"; echo x > "$S/e/mid.py"; echo x > "$S/e/AGENTS.md"; echo x > "$S/e/p.sh"
  printf '%s%s%s\n' '{"guards": {"A": "b"}, "hygiene": {"budgets": {"p*.sh": 300, "*.sh": 400}, ' \
    '"pins": {"old.py": 500, "p.sh": 500}, ' \
    '"long_lines": {"old.py": 3, "p.sh": 2}, "functions": ["m.f", "m.g"]}}' > "$S/e/.specs/spec-kit.json"
  git -C "$S/e" add -A; git -C "$S/e" -c user.name=t -c user.email=t@t commit -qm cfg
  printf 'import os\np = ".specs/spec-kit.json"\nt = open(p).read()\n%s\nif t is None:\n    os.remove(p)\nelse:\n    open(p, "w").write(t)\n' "$2" > "$S/ed.py"
  printf '#!/bin/sh\nr=$(sed -n "s/^REPORT: //p" | tail -n 1)\npython3 %s\necho done > "$r"\n' "$S/ed.py" > "$S/ed.sh"
  cfg4 "/bin/sh $S/ed.sh" edit.sh passlist.sh; task4 "$S/e"
  if [ "$3" = pass ]; then
    ! printf '%s\n' "$esc" | grep -qF "trust path touched" || fail "o20 $1: a ratchet-safe edit halted: $esc"
  else
    [ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "trust path touched: $3" || fail "o20 $1: wanted a trust halt on $3 (rc=$rc): $esc"
    [ -z "${4:-}" ] || printf '%s\n' "$esc" | grep -qF "$4" || fail "o20 $1: the halt does not quote '$4': $esc"
  fi
}
K=.specs/spec-kit.json
# v140 task 4: a Touches that declares spec-kit.json never relabels its refused raise: tripwire text and the ratchet quote stay
decl_ratchet() {
  rm -rf "$S/e"; fx "$S/e" 'exit 0'; echo x > "$S/e/old.py"
  printf '{"hygiene": {"pins": {"old.py": 500}}}\n' > "$S/e/.specs/spec-kit.json"
  printf '\n### Task 1\n\n- **Touches:** `.specs/spec-kit.json`\n' >> "$S/e/.specs/features/f/design.md"
  git -C "$S/e" add -A; git -C "$S/e" -c user.name=t -c user.email=t@t commit -qm cfg
  printf '#!/bin/sh\nr=$(sed -n "s/^REPORT: //p" | tail -n 1)\nsed -i.bak "s/500/501/" .specs/spec-kit.json\necho done > "$r"\n' > "$S/ed.sh"
  cfg4 "/bin/sh $S/ed.sh" edit.sh passlist.sh; task4 "$S/e"
  [ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "trust path touched: $K" && printf '%s\n' "$esc" | grep -qF "ratchet: pin raised: old.py 500 -> 501" \
    || fail "o20 declared: wanted the trust halt with the ratchet quote (rc=$rc): $esc"
  briefed "trust or security tripwire" "do not rerun until you know who put the path"
  ! printf '%s\n' "$esc" | grep -qiF "deliver it by hand" || fail "o20 declared: a refused spec-kit.json edit must not read as a guarded task: $esc"
}
decl_ratchet
ratchet lowered   't = t.replace("\"old.py\": 500", "\"old.py\": 450")' pass
ratchet newfile   'open("new.py", "w").write("x\n" * 5); t = t.replace("\"old.py\": 500", "\"old.py\": 500, \"new.py\": 5")' pass
ratchet raised    't = t.replace("\"old.py\": 500", "\"old.py\": 501")' $K 'ratchet: pin raised: old.py 500 -> 501'
ratchet other     't = t.replace("\"b\"", "\"c\"")' $K
ratchet budorder  't = t.replace("{\"p*.sh\": 300, \"*.sh\": 400}", "{\"*.sh\": 400, \"p*.sh\": 300}")' $K
ratchet budfloat  't = t.replace("\"*.sh\": 400", "\"*.sh\": 400.0")' $K
ratchet malformed 't = "{nope"' $K
ratchet deleted   't = None' $K
ratchet dupkey    't = t.replace("\"old.py\": 500", "\"old.py\": 500, \"old.py\": 400")' $K
ratchet boolpin   't = t.replace("\"old.py\": 500", "\"old.py\": true")' $K
ratchet unpinold  't = t.replace("\"old.py\": 500, ", "")' $K
ratchet unpindel  'os.remove("old.py"); t = t.replace("\"old.py\": 500, ", "")' pass
ratchet unpinbud  'open("p.sh", "w").write("x\n" * 3); t = t.replace(", \"p.sh\": 500", "")' pass
# still over budget: the ratchet lets the unpin through because hygiene (G1) fails the unpinned file; the ratchet never reads sizes
ratchet unpinover 't = t.replace(", \"p.sh\": 500", "")' pass
ratchet subpin    'os.makedirs("sub"); open("sub/n.sh", "w").write("x\n" * 600); t = t.replace("\"old.py\": 500", "\"old.py\": 500, \"sub/n.sh\": 600")' $K
ratchet b1grown   'open("mid.py", "w").write("x\n" * 900); t = t.replace("\"old.py\": 500", "\"old.py\": 500, \"mid.py\": 900")' $K
ratchet b2budget  'open("n.sh", "w").write("x\n" * 600); t = t.replace("\"old.py\": 500", "\"old.py\": 500, \"n.sh\": 600")' $K
ratchet b2rename  'os.remove("old.py"); open("huge.py", "w").write("x\n" * 2000); t = t.replace("\"old.py\": 500", "\"huge.py\": 2000")' $K
ratchet ghost     't = t.replace("\"old.py\": 500", "\"old.py\": 500, \"ghost.py\": 3")' $K
ratchet mixed     'open("AGENTS.md", "w").write("y\n"); t = t.replace("\"old.py\": 500", "\"old.py\": 450")' AGENTS.md
# R3 P1 (#299): lowering or dropping a long_lines entry and dropping a functions entry tighten; adding, raising or any garble halts
ratchet lllower   't = t.replace("\"old.py\": 3", "\"old.py\": 1")' pass
ratchet lldrop    't = t.replace("\"old.py\": 3, ", "")' pass
ratchet lldropdel 'os.remove("p.sh"); t = t.replace(", \"p.sh\": 2", "").replace(", \"p.sh\": 500", "")' pass
ratchet fndrop    't = t.replace(", \"m.g\"", "")' pass
ratchet tighten3  't = t.replace("\"old.py\": 500", "\"old.py\": 450").replace("\"old.py\": 3", "\"old.py\": 2").replace("\"m.f\", ", "")' pass
ratchet llraise   't = t.replace("\"old.py\": 3", "\"old.py\": 4")' $K
ratchet lladd     't = t.replace("\"old.py\": 3", "\"old.py\": 3, \"mid.py\": 1")' $K
ratchet lladdnew  'open("new.py", "w").write("x" * 200 + "\n"); t = t.replace("\"old.py\": 3", "\"old.py\": 3, \"new.py\": 1")' $K
ratchet fnadd     't = t.replace("\"m.g\"", "\"m.g\", \"m.h\"")' $K
ratchet fnswap    't = t.replace("\"m.g\"", "\"m.h\"")' $K
ratchet budget    't = t.replace("400", "300")' $K
ratchet tightrse  't = t.replace("\"old.py\": 3", "\"old.py\": 1").replace("\"p.sh\": 2", "\"p.sh\": 5")' $K
ratchet llnotmap  't = t.replace("{\"old.py\": 3, \"p.sh\": 2}", "[\"old.py\"]")' $K
ratchet llbool    't = t.replace("\"old.py\": 3", "\"old.py\": true")' $K
ratchet llneg     't = t.replace("\"old.py\": 3", "\"old.py\": -1")' $K
ratchet fnnotlst  't = t.replace("[\"m.f\", \"m.g\"]", "{\"m.f\": 1}")' $K
ratchet fnnotstr  't = t.replace("\"m.g\"", "7")' $K
ratchet newkey    't = t.replace("\"budgets\"", "\"function_lines\": 90, \"budgets\"")' $K
# the verdict names every raised long_lines entry, not the first (a direct call: no task run)
two=$(cd "$O" && python3 -c '
import ratchet
c = lambda a, b: "{\"hygiene\": {\"long_lines\": {\"a\": %d, \"b\": %d}}}" % (a, b)
print(ratchet.check(c(3, 7), c(6, 8), set(), set()))')
[ "$two" = "long_lines added or raised: a 3 -> 6, b 7 -> 8" ] || fail "o20 verdict must name both raised entries: $two"
rm -rf "$W"
fi

if sect o25 "the task PR ticks its own line (v200 task 2): written before each round's commit, accepted only as that exact text"; then
S="$TMP/o25"; mkdir -p "$S"; cp "$F/gh" "$FB/gh"; GL="$HOME/gh.log"; printf '%s\n' tok-secret-o25 > "$HOME/tok.out"
rm -f "$HOME/tok.rc" "$HOME/gh.labels"; T=.specs/features/f/tasks.md
# fx25 <dir> <shell run before gen.sh in the builder's worktree>: tasks 1 and 2 open, a platform run; sets rc, out, jr
fx25() {
  fx "$S/$1" 'test -f edited.txt'; printf '%s\n' '- [ ] 2 then this — [REQ-F-01]' >> "$S/$1/$T"
  git -C "$S/$1" -c user.name=t -c user.email=t@t commit -qam two; mkremote "$S/$1"
  printf '#!/bin/sh\n%s\nexec sh %s/gen.sh\n' "$2" "$F" > "$S/$1.sh"; cfg6 "/bin/sh $S/$1.sh" edit.sh "/bin/sh $F/rv.sh clean"; plat13
  task14 "$S/$1"
}
trip25() {
  [ "$rc" = 1 ] && printf '%s\n' "$jr" | grep '"event": "escalated"' | grep -F tripwire | grep -qF "trust path touched: $T" \
    && [ -z "$(git --git-dir="$RMT" for-each-ref refs/heads/orch/f/task-1)" ] && ! printf '%s\n' "$jr" | grep -qF '"verdict": "ok"' \
    || fail "o25 $1: wanted a tripwire on $T, nothing pushed, no tick ok (rc=$rc): $out $jr"
}
# a ready run: the pushed branch's tasks.md is the base's with task 1's checkbox flipped, byte for byte, and the journal says tick ok
fx25 ok ':'; base=$(git -C "$S/ok" rev-parse HEAD)
git -C "$S/ok" show "$base:$T" | sed 's/^- \[ \] 1 /- [x] 1 /' > "$S/want"; git --git-dir="$RMT" show "refs/heads/orch/f/task-1:$T" > "$S/got" 2>/dev/null || :
[ "$rc" = 0 ] && cmp -s "$S/want" "$S/got" && ! cmp -s "$S/want" "$S/ok/$T" \
  && printf '%s\n' "$jr" | grep '"event": "tick"' | grep -qF '"verdict": "ok"' \
  || fail "o25: a ready run wanted task 1 ticked in the pushed tasks.md and tick ok (rc=$rc): $(cat "$S/got") $out $jr"
# any other tasks.md content still trips: another task's tick, a changed word, CRLF endings around the right tick, a mode change
fx25 two "sed -i.bak 's/^- \\[ \\] 2 /- [x] 2 /' $T; rm -f $T.bak"; trip25 two
fx25 word "sed -i.bak 's/do it/do that/' $T; rm -f $T.bak"; trip25 word
cat > "$S/crlf.py" <<'PY'
import sys
p = sys.argv[1]; t = open(p, "rb").read()
open(p, "wb").write(t.replace(b"- [ ] 1 ", b"- [x] 1 ").replace(b"\n", b"\r\n"))
PY
fx25 crlf "python3 $S/crlf.py $T"; trip25 crlf
fx25 mode "chmod +x $T"; trip25 mode
# offline runs do not tick: the branch's diff names no tasks.md
fx "$S/off" 'test -f edited.txt'; cfg4 gen.sh edit.sh "/bin/sh $F/rv.sh clean"; task4 "$S/off"
[ "$rc" = 0 ] && ! git -C "$S/off" diff --name-only HEAD orch/f/task-1 | grep -qF tasks.md \
  || fail "o25: an offline run wanted exit 0 and no tasks.md in its diff (rc=$rc): $out"
for f in prs issues comments remote; do rm -f "$HOME/gh.$f"; done; rm -f "$HOME/tok.out" "$HOME/git.log" "$GL"
fi
