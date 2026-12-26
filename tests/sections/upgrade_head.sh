# the last release upgraded to HEAD, retired agents, and the README check
if sect 15r "the last release upgrades to HEAD: a user's edits kept, no manual step, gates green, no kit file lost (REQ-V330-03)"; then
# the release tree: tests/gates.sh --docker streams it beside HEAD; a bare run reads the tag; a tagless checkout skips
RT=${SPECTER_RELEASE_TREE:-}; R=$TMP/t15r; mkdir -p "$R"
if [ -z "$RT" ] && [ -e "$KIT/.git" ] && rel=$(git -C "$KIT" describe --tags --abbrev=0 --match 'v[0-9]*' HEAD^ 2>/dev/null); then
  RT=$R/release; mkdir -p "$RT"; git -C "$KIT" archive "$rel" | tar -xf - -C "$RT"
fi
if [ -z "$RT" ]; then echo "SKIP 15r: no release tag in this checkout"; else
RV=$(cat "$RT/VERSION"); F=$R/p; mkdir -p "$F/.claude"; gitq -C "$F" init
py() { env -u PYTHONDONTWRITEBYTECODE python3 "$@"; }  # bytecode on: a stray __pycache__ must show in git status
"$RT/install.sh" "$F" --agents=claude >/dev/null || fail "15r: the $RV installer failed"
# a user's edits: three Gates rows (a file, the lint, the cites), a feature that links the release's pipeline.md, one key, one playbook
py -I - "$F/.specs" <<'PY' || fail "15r: could not write the fixture's spec-rules.md"
import re, sys
from pathlib import Path
s = Path(sys.argv[1]); t = (s / "kit/templates/steering/spec-rules.md").read_text()
rows = "".join("   | G%d | %s | `%s` |\n" % r for r in ((1, "File", "test -f hello.txt"), (2, "Lint", "python3 .specs/kit/scripts/spec_lint.py"),
                                                    (3, "Cites", "python3 .specs/kit/scripts/spec_lint.py --cites")))
new = re.sub(r"(?:   \| G\d+ \|.*\n)+", rows, t, count=1); assert new != t; (s / "steering/spec-rules.md").write_text(new)
PY
mkdir -p "$F/.specs/features/f1"; echo hi > "$F/hello.txt"
cat > "$F/.specs/features/f1/requirements.md" <<'MD'
# F1 Hello — Requirements

Status: Proposed

How a change moves: [the pipeline](../../kit/docs/pipeline.md).

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-F1-01] | **Hello.** The project SHALL hold `hello.txt`. | `test -f hello.txt` |
MD
printf '# F1 Hello — Design\n\n[REQ-F1-01]: one file.\n\n## Trade-offs\n\nNone.\n' > "$F/.specs/features/f1/design.md"
printf '# F1 Hello — Tasks\n\n- [ ] 1 **Hello.** Write the file — [REQ-F1-01]\n' > "$F/.specs/features/f1/tasks.md"
py -I -c 'import json,sys; p=sys.argv[1]; c=json.load(open(p)); c["unresolved_req"]="off"; json.dump(c,open(p,"w"),indent=2)' "$F/.specs/spec-kit.json"
echo "# mine" >> "$F/.specs/kit/playbooks/setup.md"; cp "$F/.specs/kit/playbooks/setup.md" "$R/x-setup"
gitq -C "$F" add -A; gitq -C "$F" commit -qm user || fail "15r: the $RV hook refused the user's commit"
out=$(cd "$F" && py .specs/kit/scripts/gates.py --specs .specs 2>&1) || fail "15r: the fixture is red on $RV itself: $out"
mine=".specs/steering/spec-rules.md .specs/features/f1/requirements.md .specs/features/f1/design.md .specs/features/f1/tasks.md .specs/spec-kit.json hello.txt"
sums() { (cd "$F" && for f in $mine; do shasum "$f"; done); }; before=$(sums)
(cd "$F/.specs/kit" && find . -type f ! -path '*__pycache__*' | sort) > "$R/had"
rc=0; out=$("$KIT/install.sh" "$F" --agents=claude 2>&1) || rc=$?
[ "$rc" = 0 ] && echo "$out" | grep -q "upgrade $RV -> " || fail "15r: upgrade $RV -> HEAD: rc=$rc, no upgrade line: $out"
! echo "$out" | grep -q "action needed" || fail "15r: the upgrade from $RV asks for a manual step: $out"
[ "$before" = "$(sums)" ] || fail "15r: the upgrade changed a file the user wrote: $(sums)"
cmp -s "$R/x-setup" "$F/.specs/kit.bak-$RV/playbooks/setup.md" || fail "15r: the edited playbook is not in .specs/kit.bak-$RV/"
cmp -s "$KIT/kit/CONTRACT" "$F/.specs/kit/CONTRACT" || fail "15r: the upgraded kit lacks HEAD's CONTRACT (REQ-V330-04)"
gitq -C "$F" add -A; gitq -C "$F" commit -qm up || fail "15r: the hook refused the upgrade's commit"
out=$(cd "$F" && py .specs/kit/scripts/gates.py --specs .specs 2>&1) || fail "15r: the upgraded fixture's gates are red: $out"
[ -z "$(git -C "$F" status --porcelain)" ] || fail "15r: the gate run left the tree dirty: $(git -C "$F" status --porcelain)"
# Q4: no file of the release's kit is gone, and each listed doc stub keeps the release file's ## headings; two planted reds
q4() { py -I - "$1" "$R/had" "$RT/kit" <<'PY'
import re, sys
from pathlib import Path
kit, rel = Path(sys.argv[1]), Path(sys.argv[3])
out = ["gone from the kit: " + p[2:] for p in open(sys.argv[2]).read().split() if not (kit / p).is_file()]
hs = lambda f: re.findall(r"^## (.+?)\s*$", f.read_text(), re.M) if f.is_file() else []
for p in re.findall(r"^- stub: (\S+\.md) -> ", (kit / "docs/upgrading.md").read_text(), re.M):
    out += ["stub %s lost the heading: %s" % (p, h) for h in hs(rel / p) if h not in hs(kit / p)]
print("\n".join(out))
PY
}
[ -z "$(q4 "$F/.specs/kit")" ] || fail "15r: $(q4 "$F/.specs/kit")"
cp -R "$F/.specs/kit" "$R/k1"; rm "$R/k1/scripts/org_check.py"
q4 "$R/k1" | grep -qx "gone from the kit: scripts/org_check.py" || fail "15r planted: a deleted kit file not named: $(q4 "$R/k1")"
cp -R "$F/.specs/kit" "$R/k2"; sed -i.b '/^## The PR blocks$/d' "$R/k2/docs/pipeline.md"
q4 "$R/k2" | grep -qx "stub docs/pipeline.md lost the heading: The PR blocks" || fail "15r planted: a dropped heading not named: $(q4 "$R/k2")"
fi
fi; if sect 15g "upgrade retires generator and reviewer: unedited ones go, an edited one stays in place with a warning"; then
R="$TMP/t15g"; mkdir -p "$R/.claude"; gitq -C "$R" init
"$KIT/install.sh" "$R" --agents=claude >/dev/null
for n in generator reviewer; do
  echo "old $n" > "$R/.claude/agents/$n.md"; echo "old $n" > "$R/.specs/kit/roles/$n.md"
  for f in .claude/agents/$n.md .specs/kit/roles/$n.md; do echo "$(git hash-object "$R/$f") $f" >> "$R/.specs/kit/MANIFEST"; done
done
E="$TMP/t15g-e"; cp -R "$R" "$E"; echo "# mine" >> "$E/.claude/agents/generator.md"; cp "$E/.claude/agents/generator.md" "$TMP/t15g-gen"
"$KIT/install.sh" "$R" --agents=claude >/dev/null
for f in .claude/agents/generator.md .claude/agents/reviewer.md .specs/kit/roles/generator.md .specs/kit/roles/reviewer.md; do
  [ ! -e "$R/$f" ] || fail "15g: unedited $f not removed"; done
for f in .claude/agents/builder.md .claude/agents/inspector.md .specs/kit/CHARTER.md; do [ -e "$R/$f" ] || fail "15g: missing $f"; done
out=$("$KIT/install.sh" "$E" --agents=claude 2>&1)
cmp -s "$TMP/t15g-gen" "$E/.claude/agents/generator.md" || fail "15g: edited agent not kept in place: $out"
echo "$out" | grep -qF "install: kept .claude/agents/generator.md: edited since install; the role is now builder" || fail "15g: no warning: $out"
[ ! -e "$E/.claude/agents/reviewer.md" ] && [ ! -e "$E/.specs/kit/roles/generator.md" ] || fail "15g: unedited retired file kept: $out"
echo "$out" | grep -q "kept .claude/agents/reviewer.md" && fail "15g: warned about an unedited file" || true
# an edited card stays kept on every later run (no MANIFEST row for it), and a symlinked agent is never written through
K="$TMP/t15g-k"; cp -R "$R" "$K"; C=.specs/kit/roles/generator.md; echo "old generator" > "$K/$C"
echo "$(git hash-object "$K/$C") $C" >> "$K/.specs/kit/MANIFEST"
echo "# mine" >> "$K/$C"; cp "$K/$C" "$TMP/t15g-card"
echo "outside" > "$TMP/t15g-out"; cp "$TMP/t15g-out" "$TMP/t15g-out0"; ln -s "$TMP/t15g-out" "$K/.claude/agents/generator.md"
for run in 1 2; do
  out=$("$KIT/install.sh" "$K" --agents=claude 2>&1)
  cmp -s "$TMP/t15g-card" "$K/$C" || fail "15g: edited card lost on run $run: $out"
  echo "$out" | grep -qF "install: kept $C: edited since install; the role is now builder" || fail "15g: no card warning on run $run: $out"
  cmp -s "$TMP/t15g-out0" "$TMP/t15g-out" || fail "15g: wrote through the agent symlink on run $run"
done
fi; if sect 26 "readme_check.py: broken link and missing alt fail, a clean README passes, a bad setting exits 2"; then
R="$TMP/t26"; mkdir -p "$R/.specs" "$R/img"; touch "$R/img/a.png"
rcheck() { python3 "$KIT/kit/scripts/readme_check.py" --specs "$R/.specs" 2>&1; }
printf '# T\n![a](img/a.png)\n[doc](img/a.png)\n## Use\n## License\n' > "$R/README.md"
out=$(rcheck) && echo "$out" | grep -q "^PASS C1 " && echo "$out" | grep -q "^PASS C2 " && echo "$out" | grep -q "^PASS C13 " || fail "26: clean README: $out"
printf '# T\n[x](nope.md)\n' > "$R/README.md"
out=$(rcheck) && fail "26: broken link passed"; echo "$out" | grep -q "^FAIL C1 *broken: nope.md" || fail "26: broken link line: $out"
printf '# T\n![](img/a.png)\n' > "$R/README.md"
out=$(rcheck) && fail "26: missing alt passed"; echo "$out" | grep -q "^FAIL C2 *1 image(s) without alt" || fail "26: alt line: $out"
printf '# T\n## License\n## Use\nThis is seamless.\n' > "$R/README.md"
printf '{"readme": {"sections": ["Use", "License"], "deny": ["seamless"]}}' > "$R/.specs/spec-kit.json"
out=$(rcheck) && fail "26: order and deny passed"; echo "$out" | grep -q "^FAIL C7 *missing: License (out of order)" && echo "$out" | grep -q "^FAIL C17 " || fail "26: C7/C17 lines: $out"
for cfg in '{"readme": {"max_lines": "9"}}' '{"readme": {"sections": "Use"}}' '{"readme": []}' '{"readme": {"path": "../x.md"}}'; do
  printf '%s' "$cfg" > "$R/.specs/spec-kit.json"; rc=0; rcheck >/dev/null || rc=$?; [ "$rc" = 2 ] || fail "26: bad setting $cfg exits $rc, want 2"
done
printf '{}' > "$R/.specs/spec-kit.json"; rm "$R/README.md"; rc=0; rcheck >/dev/null || rc=$?; [ "$rc" = 2 ] || fail "26: missing README exits $rc, want 2"

fi
