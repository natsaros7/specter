# spec_lint citations, drift, the report and status checks
if sect 5e "citations: a range is valid if any cited line has content; a blank single line fails"; then
R="$TMP/cite"; mkdir -p "$R/.specs/domains/x"; gitq -C "$R" init
printf 'a\n\nb\n' > "$R/f.txt"; gitq -C "$R" add f.txt
printf '`f.txt:2-3`\n' > "$R/.specs/domains/x/design.md"
python3 "$KIT/kit/scripts/spec_lint.py" --specs "$R/.specs" --cites >/dev/null || fail "range with content rejected"
printf '`f.txt:2`\n' > "$R/.specs/domains/x/design.md"
! python3 "$KIT/kit/scripts/spec_lint.py" --specs "$R/.specs" --cites >/dev/null || fail "blank single line accepted"

fi; if sect 5f "citations: prefix, alias, multi-range, #L, nested repo, ignore globs"; then
L() { python3 "$KIT/kit/scripts/spec_lint.py" "$@"; }
V="$TMP/v020"; mkdir -p "$V/.specs/domains/x" "$V/tools/svc/core" "$V/tools/sim" "$V/mirror/core"; gitq -C "$V" init
gitq -C "$V/tools/svc" init; gitq -C "$V/tools/sim" init
seq 1 30 > "$V/tools/svc/core/a.txt"; seq 1 30 > "$V/tools/sim/a.txt"; seq 1 30 > "$V/tools/sim/only.txt"
printf '1\n\n\n4\n' > "$V/tools/svc/core/gaps.txt"; seq 1 5 > "$V/mirror/core/m.txt"; seq 1 5 > "$V/tools/svc/m.txt"
gitq -C "$V" add mirror; gitq -C "$V/tools/svc" add .; gitq -C "$V/tools/sim" add .
D="$V/.specs/domains/x/design.md"; cites() { printf '%s\n' "$1" > "$D"; L --specs "$V/.specs" --cites; }
cites '`svc:core/a.txt:5` `sim:a.txt:30` `core/a.txt:1-3,10,20-25` `core/a.txt#L4` `core/a.txt#L4-L9` `core/a.txt#L4-9`' >/dev/null || fail "(a,c,d) good citations rejected"
cites '`core/a.txt:1-3,31,40-44`' | grep -q "range 31: past end of file" || fail "(b) bad range not named"
cites '`core/gaps.txt:1,2-3`' | grep -q "range 2-3: cited lines are blank" || fail "(b) blank range not named"
cites '`nope:a.txt:1`' | grep -q "unknown repo prefix 'nope'" || fail "(a) unknown prefix passed"
cites '`a.txt:1`' | grep -q "ambiguous" || fail "(e) ambiguity not reported"
printf '{"cite_aliases": {"NS": "tools/sim"}, "cite_ignore_globs": ["tools/sim/*"]}\n' > "$V/.specs/spec-kit.json"
cites '`NS:only.txt:2` `a.txt:1`' >/dev/null || fail "(a,e) alias or ignore-glob tie-break"
cites '`m.txt:2`' | grep -q "ambiguous" || fail "(e) unrelated glob resolved an ambiguity"
printf '{"cite_ignore_globs": ["mirror/*"]}\n' > "$V/.specs/spec-kit.json"
cites '`m.txt:1`' >/dev/null || fail "(e) tie-break"
printf '{"cite_ignore_globs": ["*m.txt"]}\n' > "$V/.specs/spec-kit.json"
cites '`m.txt:1`' | grep -q "ambiguous" || fail "(e) tie-break dropped every candidate"
rm "$V/.specs/spec-kit.json"

fi; if sect 5f2 "elided paths keep their head"; then
E="$TMP/elide"; mkdir -p "$E/.specs/domains/x" "$E/svc-a/x" "$E/svc-b/x"; gitq -C "$E" init
echo c > "$E/svc-a/x/conf.yml"; echo c > "$E/svc-b/x/conf.yml"; gitq -C "$E" add .
printf '`svc-a/.../conf.yml:1`\n' > "$E/.specs/domains/x/design.md"
L --specs "$E/.specs" --cites >/dev/null || fail "head-elided path did not resolve"
printf '`.../conf.yml:1`\n' > "$E/.specs/domains/x/design.md"
L --specs "$E/.specs" --cites | grep -q ambiguous || fail "headless elision not ambiguous"

fi; if sect 5f3 "a bare name never resolves to an installed kit file when another file has it (R2 run 1, E3)"; then
L() { python3 "$KIT/kit/scripts/spec_lint.py" "$@"; }
K="$TMP/kitshadow"; mkdir -p "$K/.specs/domains/x" "$K/.specs/steering" "$K/.specs/kit/templates/steering" "$K/a" "$K/b"; gitq -C "$K" init
echo l > "$K/.specs/steering/lessons.md"; echo l > "$K/.specs/kit/templates/steering/lessons.md"
echo c > "$K/a/c.txt"; echo c > "$K/b/c.txt"; gitq -C "$K" add .
printf '`lessons.md:1`\n' > "$K/.specs/domains/x/design.md"
L --specs "$K/.specs" --cites >/dev/null || fail "bare lessons.md still ambiguous next to the kit template"
printf '`c.txt:1`\n' > "$K/.specs/domains/x/design.md"
L --specs "$K/.specs" --cites | grep -q "ambiguous (use the repo-relative path)" || fail "two non-kit files must stay ambiguous"
printf '`.specs/kit/templates/steering/lessons.md:1`\n' > "$K/.specs/domains/x/design.md"
L --specs "$K/.specs" --cites >/dev/null || fail "an explicit kit path must still resolve"

fi; if sect 5g "drift aging: old open row warns, resolved and null do not; exit code unchanged"; then
G="$TMP/drift"; mkdir -p "$G/.specs"; gitq -C "$G" init
printf '| # | Sev | Drift | Logged |\n|---|---|---|---|\n| D1 | x | old | 2020-01-01 |\n| D2 | x | gone **RESOLVED** | 2020-01-01 |\n| D3 | x | undated | |\n| D4 | x | fresh | %s |\n' "$(date +%Y-%m-%d)" > "$G/.specs/drift.md"
out=$(L --specs "$G/.specs") || fail "drift aging changed the exit code"
echo "$out" | grep -q "WARN drift drift.md D1: open [0-9]* days" || fail "old row did not warn"
echo "$out" | grep -q "WARN drift drift.md: 1 open row(s) without a Logged date" || fail "undated row did not warn"
echo "$out" | grep -q "D2\|D4" && fail "resolved or fresh row warned" || true
printf '{"drift_max_age_days": null}\n' > "$G/.specs/spec-kit.json"
L --specs "$G/.specs" | grep -q "WARN drift" && fail "null did not switch drift aging off" || true

printf '| # | Sev | Drift |\n|---|---|---|\n| U1 | x | a |\n| U2 | x | b |\n| U3 | x | c **RESOLVED** |\n' > "$G/.specs/nolog.md"
rm "$G/.specs/spec-kit.json"
out=$(L --specs "$G/.specs"); [ "$(echo "$out" | grep -c 'nolog.md')" = 1 ] && echo "$out" | grep -q "nolog.md: 2 open row(s) without a Logged date" || fail "undated rows: want one per-file WARN"
python3 -I "$KIT/kit/scripts/spec_report.py" --specs "$G/.specs" --out "$G/r0.html" >/dev/null
grep -q ">U1<" "$G/r0.html" && grep -q ">U2<" "$G/r0.html" && ! grep -q ">U3<" "$G/r0.html" || fail "report undated rows"
rm "$G/.specs/nolog.md"
printf '{"drift_max_age_days": null}\n' > "$G/.specs/spec-kit.json"

fi; if sect 5h "--json parses in both modes, exit codes match"; then
L --specs "$G/.specs" --json | python3 -c 'import json,sys; json.load(sys.stdin)' || fail "json default"
cites '`core/a.txt:99`' > /dev/null && fail "cites should fail" || true
L --specs "$V/.specs" --cites --json | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["problems"]' || fail "json cites"
rc=0; L --specs "$V/.specs" --cites --json >/dev/null || rc=$?; [ "$rc" = 1 ] || fail "json cites exit code"

fi; if sect 5i "report: written, no script, escapes spec text"; then
mkdir -p "$G/.specs/features/f-one"
printf '# F\n[REQ-F-01] <b>bold</b>\n' > "$G/.specs/features/f-one/requirements.md"
printf 'REQ-F-01\n' > "$G/.specs/features/f-one/design.md"
printf -- '- [x] 1 a [REQ-F-01]\n- [ ] 2 b <b>x</b> [REQ-F-01]\n' > "$G/.specs/features/f-one/tasks.md"
printf '| # | Drift | Logged |\n|---|---|---|\n| D<b>9</b> | x | 2020-01-01 |\n' > "$G/.specs/drift2.md"
python3 -I "$KIT/kit/scripts/spec_report.py" --specs "$G/.specs" --out "$G/r.html" >/dev/null || fail "report not written"
grep -q "f-one" "$G/r.html" && grep -q "1/2" "$G/r.html" || fail "report lacks feature progress"
grep -q "<script" "$G/r.html" && fail "report has a script" || true
grep -q "<b>9</b>" "$G/r.html" && fail "report did not escape spec text" || true
grep -q "D&lt;b&gt;9" "$G/r.html" || fail "escaped drift id missing"

fi; if sect 5j "prefix scope via suffix pool, hidden folder in a nested repo, elision fallback"; then
mkdir -p "$V/tools/svc/sub" "$V/tools/svc/.github"; seq 1 5 > "$V/tools/svc/sub/b.txt"; seq 1 5 > "$V/tools/svc/.github/ci.yml"; gitq -C "$V/tools/svc" add .
cites '`svc:b.txt:2` `.github/ci.yml:1` `my-repo/.../b.txt:1`' >/dev/null || fail "suffix pool, .github or elision fallback"
cites '`sim:b.txt:2`' | grep -q "no such file" || fail "prefix scope leaked into another repo"
mkdir -p "$V/.venv/pkg"; gitq -C "$V/.venv/pkg" init; seq 1 3 > "$V/.venv/pkg/v.txt"; gitq -C "$V/.venv/pkg" add .
cites '`v.txt:1`' | grep -q "no such file" || fail "hidden folder was indexed"

fi; if sect 5k "ragged drift rows, prose does not set status, hostile names, missing specs dir"; then
K="$TMP/ragged"; mkdir -p "$K/.specs/features/f-two"
printf '| # | Sev | Drift |\n|---|---|---|\n| D1 | hi |\n| D2 |\n' > "$K/.specs/drift.md"
out=$(L --specs "$K/.specs" 2>&1 || true); echo "$out" | grep -q "^spec-lint:" && ! echo "$out" | grep -q Traceback || fail "ragged table crashed lint"
# one row reader for every table (gates.split_row): an escaped pipe is a pipe in any cell, not only in the Drift text
printf '| # | Sev | Drift |\n|---|---|---|\n| D\\|1 | a\\|b | c\\|d |\n' > "$K/.specs/drift.md"
got=$(PYTHONDONTWRITEBYTECODE=1 python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import spec_lint, pathlib
r = spec_lint.drift_rows(pathlib.Path(sys.argv[2]), None)[0]; print(r["id"], r["sev"], r["text"])' "$KIT/kit/scripts" "$K/.specs")
[ "$got" = "D|1 a|b c|d" ] || fail "5k: escaped pipes in a drift row read as '$got'"
printf '# F\n\nTracker: none.\n\n## Notes\nThe old status: Done flag is gone; unblocked on Monday.\n[REQ-F-02] x\n' > "$K/.specs/features/f-two/requirements.md"
printf 'REQ-F-02\n' > "$K/.specs/features/f-two/design.md"
printf -- '- [x] 1 a [REQ-F-02]\n- [ ] 2 b [REQ-F-02]\n' > "$K/.specs/features/f-two/tasks.md"
mkdir -p "$K/.specs/features/h\"><i>x"
python3 -I "$KIT/kit/scripts/spec_report.py" --specs "$K/.specs" --out "$K/r.html" >/dev/null || fail "report crashed on ragged table"
grep -q 'chip c-in-progress' "$K/r.html" || fail "prose changed the feature status"
grep -qF '<i>x' "$K/r.html" && fail "hostile folder name not escaped" || true
grep -q 'h%22%3E%3Ci%3Ex' "$K/r.html" && grep -q 'h&quot;&gt;&lt;i&gt;x' "$K/r.html" || fail "hostile name href or text"
rc=0; python3 -I "$KIT/kit/scripts/spec_report.py" --specs "$K/nope" >/dev/null 2>&1 || rc=$?
[ "$rc" = 2 ] && [ ! -e "$K/nope" ] || fail "missing specs dir: want exit 2 and nothing created"
for m in "" --cites --json "--cites --json"; do
  rc=0; err=$(L --specs "$K/nope" $m 2>&1 >/dev/null) || rc=$?
  [ "$rc" = 2 ] && [ "$err" = "spec-lint: $K/nope: not a directory" ] || fail "lint missing specs dir ($m): rc=$rc err=$err"
done

fi; if sect 5l "status checks, merged-work detection, linked worktrees and submodules, report badge"; then
M="$TMP/merged"; mkdir -p "$M/.specs/features/abc-7-x" "$M/.specs/features/abc-70-y" "$M/pkg"; gitq -C "$M" init
F="$M/.specs/features/abc-7-x"; F2="$M/.specs/features/abc-70-y"
cfg() { printf '{"tracker_pattern": "ABC-[0-9]+"%s}\n' "$1" > "$M/.specs/spec-kit.json"; }
req() { printf '# X\n\n%s\n\n[REQ-X-01] a\n' "$1" > "$F/requirements.md"; }
tasks() { printf -- '%s\n' "$1" > "$F/tasks.md"; }
warns() { L --specs "$M/.specs" --json | python3 -c 'import json,sys; d=json.load(sys.stdin); print("\n".join(d["warnings"] + [f["name"] + ": " + w for f in d["features"] for w in f["warns"]]))'; }
cfg ""; req "Status: In progress"; tasks '- [ ] 1 a [REQ-X-01]'; printf 'REQ-X-01\n```\n## Trade-offs\n```\n' > "$F/design.md"; cp "$F/tasks.md" "$F2/"
printf '# Y\n\nStatus: In progress\n\n[REQ-X-01] a\n' > "$F2/requirements.md"; printf 'REQ-X-01\n### trade-offs (D5)\n' > "$F2/design.md"
warns | grep -q "abc-7-x: design.md has no '## Trade-offs' section" && ! warns | grep -q "abc-70-y: design.md has no" || fail "fenced, ###: $(warns)"
echo a > "$M/a.txt"; gitq -C "$M" add a.txt; gitq -C "$M" commit -m "feat: thing (ABC-7)"
warns | grep -q "abc-7-x: merged work found (1 commit(s) in .) but the spec says In progress, 0/1 tasks" || fail "merged work not reported: $(warns)"
echo b > "$M/b.txt"; gitq -C "$M" add b.txt; gitq -C "$M" commit -m "feat: other (ABC-70)"
echo c > "$M/c.txt"; gitq -C "$M" add c.txt; gitq -C "$M" commit -m "chore: XABC-7 and ABC-7x are not it"
warns | grep -q "abc-7-x: merged work found (1 commit(s) in .)" || fail "ABC-70 or XABC-7 counted for ABC-7: $(warns)"
warns | grep -q "abc-70-y: merged work found (1 commit(s) in .)" || fail "ABC-70 feature got no warning: $(warns)"
mkdir -p "$M/kid"; gitq -C "$M/kid" init; echo k > "$M/kid/k.txt"; gitq -C "$M/kid" add k.txt; gitq -C "$M/kid" commit -m "kid (ABC-7)"; gitq -C "$M/kid" branch -m trunk
echo s >> "$M/.specs/note.md"; gitq -C "$M" add .specs/note.md; gitq -C "$M" commit -m "docs(specs): ABC-7 spec only"
cfg ', "merged_ref": "main"'
warns | grep -q "abc-7-x: merged work found (1 commit(s) in .)" || fail "spec-only commit counted or repo without merged_ref not skipped: $(warns)"
req "Status: Dropped 2026-01-02 (no)"
warns | grep -qE "abc-7-x: (merged work|design.md has no)" && fail "Dropped feature got a merged-work or Trade-offs WARN" || true
req "Status: In progress"; tasks '- [x] 1 a [REQ-X-01]'
warns | grep -q "abc-7-x: all tasks ticked: close out" || fail "no close-out warning"
warns | grep -q "abc-7-x: merged work" && fail "merged warning with a ticked task" || true
req "Status: Done"; warns | grep -q "Done needs a date and a (branch, commit or PR) reference" || fail "Done without a date accepted"
req "Status: Done 2026-01-02"; warns | grep -q "Done needs a date and a" || fail "Done without a reference accepted"
tasks '- [x] 1 a [REQ-X-01]
- [ ] 2 b [REQ-X-01]'
req "Status: Done 2026-01-02 (feat/x)"; warns | grep -q "Status is Done but 1 task(s) are unticked" || fail "unticked tasks under Done"
req "> **Status:** Done 2026-01-02 (PR 3)"; tasks '- [x] 1 a [REQ-X-01]'
warns | grep -q "^abc-7-x: " && fail "clean Done feature warns: $(warns)" || true
req "**Status**: Maybe"; warns | grep -q "unknown status 'Maybe'" || fail "unknown status accepted"
req "Status quo is bad."; warns | grep -q "abc-7-x: no Status line" || fail "'Status quo' read as a status"
req '```
Status: Done 2026-01-02 (x)
```'; warns | grep -q "abc-7-x: no Status line" || fail "fenced Status read"
req "Status:

**Status:** Blocked on y"; warns | grep -Eq "abc-7-x: (no Status|unknown status)" && fail "empty Status field hid the real one: $(warns)" || true
cfg ', "merged_ref": "main"'; req "Status: Proposed"; tasks '- [ ] 1 a [REQ-X-01]'
python3 -I "$KIT/kit/scripts/spec_report.py" --specs "$M/.specs" --out "$M/r.html" >/dev/null || fail "report"
grep -q "merged, not closed" "$M/r.html" && grep -q "Merged, not closed" "$M/r.html" || fail "report lacks the merged badge"
rc=0; L --specs "$M/.specs" >/dev/null || rc=$?; [ "$rc" = 0 ] || fail "merged warning changed the exit code"
rc=0; out=$(PATH=/nonexistent "$(command -v python3)" "$KIT/kit/scripts/spec_lint.py" --specs "$M/.specs") || rc=$?
[ "$rc" = 0 ] && echo "$out" | grep -q "WARN merged-work check skipped: git not available or timed out" || fail "missing git: $out"
gitq -C "$M" tag v1; cfg ', "merged_ref": "v1"'; rc=0; out=$(L --specs "$M/.specs") || rc=$?
[ "$rc" = 0 ] && echo "$out" | grep -q "WARN merged-work check skipped in .: merged_ref v1 is a tag" || fail "a refused merged_ref was skipped silently: $out"
cfg ""; gitq -C "$M" update-ref refs/remotes/origin/HEAD HEAD
[ "$(L --specs "$M/.specs" | grep -c "merged-work check skipped in .: refs/remotes/origin/HEAD is not a symbolic ref")" = 1 ] || fail "14: a plain origin/HEAD fallback was refused silently: $(L --specs "$M/.specs")"
gitq -C "$M" update-ref -d refs/remotes/origin/HEAD
printf '{"tracker_pattern": "ABC-["}\n' > "$M/.specs/spec-kit.json"
rc=0; out=$(L --specs "$M/.specs") || rc=$?
[ "$rc" = 0 ] && [ "$(echo "$out" | grep -c 'invalid tracker_pattern')" = 1 ] || fail "invalid tracker_pattern: $out"
mkdir -p "$M/pkg"; seq 1 3 > "$M/pkg/w.txt"; gitq -C "$M" add pkg/w.txt; gitq -C "$M" commit -m "add w"
gitq -C "$M" worktree add "$M/wt" -b side; [ -e "$M/wt/.git" ] && [ -e "$M/wt/pkg/w.txt" ] || fail "worktree not created"
printf '`w.txt:2`\n' > "$M/.specs/domains.md"
L --specs "$M/.specs" --cites >/dev/null || fail "linked worktree made a citation ambiguous"
mkdir -p "$M/libx" "$M/.git/modules"; git -c init.defaultBranch=main init -q --separate-git-dir "$M/.git/modules/libx" "$M/libx"
grep -q "/.git/modules/libx" "$M/libx/.git" || fail "fake submodule not created"
echo l > "$M/libx/l.txt"; gitq -C "$M/libx" add l.txt
printf '`libx:l.txt:1`\n' > "$M/.specs/domains.md"
L --specs "$M/.specs" --cites >/dev/null || fail "submodule-style repo not indexed"

fi; if sect 5m "citations: path#symbol, the pinned plain-text form, WARNs on line citations into touched code or another feature (#159)"; then
L() { python3 "$KIT/kit/scripts/spec_lint.py" "$@"; }
S="$TMP/sym"; FA="$S/.specs/features/f-a"; mkdir -p "$FA" "$S/.specs/features/f-b" "$S/.specs/domains" "$S/src"; gitq -C "$S" init
printf 'import os\n\ndef run(x):\n    run2()\n\nclass Box:\n    def twice(self):\n        pass\n\ndef twice():\n    pass\n"""Notes.\nclass Box is described here.\n"""\n' > "$S/src/m.py"
printf '#!/bin/sh\nhelp() {\n  echo hi\n}\nhelp\nfunction bye {\n  :\n}\n' > "$S/src/t.sh"
printf 'package x;\n\npublic final class Order {\n}\nrecord Line(int n) {}\n' > "$S/src/Order.java"
printf 'class Call {\n  void go() {\n    run();\n  }\n}\n' > "$S/src/Call.java"; printf 'function init() {}\ninit();\n' > "$S/src/app.js"
seq 1 3 > "$S/src/touched.txt"; seq 1 3 > "$S/src/other.txt"; gitq -C "$S" add .
printf '# B\n\nStatus: In progress\n' > "$S/.specs/features/f-b/requirements.md"
printf '# A\n\n- **Touches:** `src/other.py`, `t.sh` (`help`),\n  `src/touched.txt` (all of it)\n' > "$FA/design.md"
st() { printf '# A\n\nStatus: %s\n' "$1" > "$FA/requirements.md"; }
sc() { printf '%s\n' "$1" > "$FA/tasks.md"; rc=0; out=$(L --specs "$S/.specs" --cites) || rc=$?; }
st "In progress"
sc '`src/m.py#run` `src/m.py#Box` `src/t.sh#help` `src/Order.java#Order` `src/Order.java#Line` `src/m.py#L3` `src/t.sh#bye` `src/app.js#init`'
[ "$rc" = 0 ] && echo "$out" | grep -q "0 FAIL of 8 citation(s)" && ! echo "$out" | grep -q WARN || fail "5m(a) symbols found: rc=$rc $out"
sc 'anchors and URLs stay text: `docs/x.md#intro` `site/a.html#top` `README.MD#intro` `page.htm#top` `https://example.com/guide.txt#setup`'
[ "$rc" = 0 ] && echo "$out" | grep -q "0 FAIL of 0 citation(s)" || fail "5m(a) an anchor or URL was read as a citation: rc=$rc $out"
sc '`src/m.py#nope` `src/t.sh#echo` `src/m.py#run2` `src/Call.java#run`'
[ "$rc" = 1 ] && [ "$(echo "$out" | grep -c 'symbol not found')" = 4 ] || fail "5m(b) missing symbols: rc=$rc $out"
sc '`src/m.py#twice`'
[ "$rc" = 1 ] && echo "$out" | grep -q "src/m.py#twice.* ambiguous" || fail "5m(c) ambiguous symbol: rc=$rc $out"
sc 'gone: `src/gone.py` (lines 3-9 at `abc1234`) and `src/m.py` (line 99 at `abc1234`, moved by this feature)'
[ "$rc" = 0 ] && ! echo "$out" | grep -qE "FAIL cite|WARN" && echo "$out" | grep -q "2 pinned" || fail "5m(d) pinned form: rc=$rc $out"
sc '`src/touched.txt:2`'
[ "$rc" = 0 ] && echo "$out" | grep -q 'WARN cite features/f-a/tasks.md: `src/touched.txt:2` .*Touches' || fail "5m(e) touched WARN: rc=$rc $out"
sc '`src/touched.txt#L2`'
[ "$rc" = 0 ] && echo "$out" | grep -q 'WARN cite .*src/touched.txt#L2' || fail "5m(e) touched #L WARN: rc=$rc $out"
sc '`src/t.sh:2`'
[ "$rc" = 0 ] && echo "$out" | grep -q 'WARN cite .*src/t.sh:2' || fail "5m(e) a bare Touches name did not match: rc=$rc $out"
sc '`.specs/features/f-b/requirements.md:3`'
[ "$rc" = 0 ] && echo "$out" | grep -q "WARN cite .*another feature" || fail "5m(f) other-feature WARN: rc=$rc $out"
sc '`src/touched.txt:2` `src/m.py#nope`'
[ "$rc" = 1 ] && echo "$out" | grep -q "WARN cite" || fail "5m(e) WARN beside a FAIL: rc=$rc $out"
L --specs "$S/.specs" --cites --json | python3 -c 'import json,sys; d=json.load(sys.stdin); assert len(d["warnings"]) == 1, d' || fail "5m json warnings"
sc '`src/other.txt:2` `.specs/features/f-a/design.md:3`'
[ "$rc" = 0 ] && ! echo "$out" | grep -q WARN || fail "5m(g) WARN on untouched code or the own feature: $out"
st "Done 2026-01-02 (x)"; sc '`src/touched.txt:2` `.specs/features/f-b/requirements.md:3`'
[ "$rc" = 0 ] && ! echo "$out" | grep -q WARN || fail "5m(h) Done feature warned: $out"
st "In progress"; rm "$FA/tasks.md"; printf '`src/touched.txt:2` `.specs/features/f-b/requirements.md:3`\n' > "$S/.specs/domains/d.md"
rc=0; out=$(L --specs "$S/.specs" --cites) || rc=$?
[ "$rc" = 0 ] && ! echo "$out" | grep -q WARN || fail "5m(i) WARN outside a feature: $out"
rc=0; out=$(L --specs "$KIT/examples/acme-shop/.specs" --cites) || rc=$?
[ "$rc" = 0 ] && [ "$out" = "spec-lint --cites: 0 FAIL of 7 citation(s)" ] || fail "5m(j) acme count changed: rc=$rc $out"
# checked docs (REQ-V290-01): cite_docs globs, symbols and column-0 constants resolve, a line citation FAILs
before=$(L --specs "$S/.specs" --cites); mkdir -p "$S/docs"
printf 'RUNGS = {}\nROUNDS: tuple = ("build",)\nclass K:\n    LOCAL = 1\n' > "$S/src/k.py"; printf '`src/m.py#nope`\n' > "$S/docs/other.md"
printf 'def wrapped(x):\n    return x\nwrapped = deco(wrapped)\n' >> "$S/src/k.py"  # a def rebound at column 0 stays one symbol
dc() { printf '%s\n' "$1" > "$S/docs/checked.md"; rc=0; out=$(L --specs "$S/.specs" --cites) || rc=$?; }
dc '`src/m.py#run` `src/k.py#RUNGS` `src/k.py#ROUNDS` `src/m.py:3`'
[ "$rc" = 0 ] && [ "$out" = "$before" ] || fail "5m(k) without cite_docs a doc was read: rc=$rc $out"
printf '{"cite_docs": ["docs/c*.md", "docs/missing/*.md"]}\n' > "$S/.specs/spec-kit.json"
dc '`src/m.py#run` `src/k.py#RUNGS` `src/k.py#ROUNDS` `src/k.py#wrapped`'
[ "$rc" = 0 ] && echo "$out" | grep -q "0 FAIL of 6 citation(s)" && ! echo "$out" | grep -q other.md || fail "5m(l) checked doc: rc=$rc $out"
dc '`src/m.py#runner` `src/k.py#LOCAL`'
[ "$rc" = 1 ] && [ "$(echo "$out" | grep -c 'checked.md: .* symbol not found')" = 2 ] || fail "5m(m) renamed or indented symbol: rc=$rc $out"
dc '`src/m.py:3` `src/m.py#L3`'
[ "$rc" = 1 ] && [ "$(echo "$out" | grep -c 'line citation in a checked doc: cite a symbol')" = 2 ] || fail "5m(n) line citation: rc=$rc $out"
dc 'moved: `src/m.py` (line 3 at `abc1234`)'
[ "$rc" = 0 ] && echo "$out" | grep -q "1 pinned" || fail "5m(o) pinned form in a checked doc: rc=$rc $out"
# each doc once: two globs on one doc, and a glob on a spec doc that --cites reads anyway (#711)
printf '{"cite_docs": ["docs/c*.md", "docs/checked.md", ".specs/*.md", ".specs/features/*/*.md"]}\n' > "$S/.specs/spec-kit.json"
dc '`src/m.py#run` `src/k.py#RUNGS` `src/k.py#ROUNDS` `src/k.py#wrapped`'
[ "$rc" = 0 ] && echo "$out" | grep -q "0 FAIL of 6 citation(s)" || fail "5m(p) a doc two globs match, or a spec doc, read twice: rc=$rc $out"
printf 'EQ == 1\n' >> "$S/src/k.py"; dc '`src/k.py#EQ`'  # a comparison at column 0 defines nothing
[ "$rc" = 1 ] && echo "$out" | grep -q 'k.py#EQ.* symbol not found' || fail "5m(q) X == 1 read as a definition: rc=$rc $out"
for k in cite_docs cite_ignore_globs; do  # a string would be read a character at a time, its '*' matching every file
  printf '{"%s": "docs/c*.md"}\n' "$k" > "$S/.specs/spec-kit.json"; rc=0; out=$(L --specs "$S/.specs" --cites 2>&1) || rc=$?
  [ "$rc" = 1 ] && echo "$out" | grep -qF "$k must be a list of globs" || fail "5m(r) $k as a string: rc=$rc $out"
done

fi
