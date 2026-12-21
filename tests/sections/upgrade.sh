# upgrades and their docs, and the README check
if sect 15 "upgrade keeps edited files: MANIFEST, tag fallback, .specs/kit.bak-<old>"; then
# fake specter checkout: this repo's install.sh, VERSION and kit/, committed and tagged per version
KH="$TMP/t15/specter"; mkdir -p "$KH"; gitq -C "$KH" init
NEWV=$(cat "$KIT/VERSION")
# kh <version> [kit paths to drop...]: commit $KIT's install.sh, VERSION and kit/ into $KH with the paths removed, tag v<version>
kh() {
  v=$1; shift
  rm -rf "$KH/kit"; cp -R "$KIT/kit" "$KH/kit"; cp "$KIT/install.sh" "$KIT/README.md" "$KH/"; echo "$v" > "$KH/VERSION"
  for p; do rm -rf "$KH/kit/$p"; done
  [ "$v" != 0.4.1 ] || echo "old line" >> "$KH/kit/playbooks/sync.md"
  gitq -C "$KH" add -A; gitq -C "$KH" commit -qm "v$v"; gitq -C "$KH" tag -f "v$v"
}
kh 0.4.1 scripts/tiers.py scripts/ready.py scripts/gates.py scripts/readme_check.py templates/steering/autonomy.md templates/steering/decisions.md templates/steering/lessons.md templates/SECURITY.md templates/ONBOARDING.md templates/github docs/chores.md docs/pipeline.md docs/upgrading.md playbooks/parallel.md
B15="$TMP/t15/base"; mkdir -p "$B15/.claude"; gitq -C "$B15" init
"$KH/install.sh" "$B15" --agents=claude >/dev/null
[ -f "$B15/.specs/kit/MANIFEST" ] || fail "15: install wrote no MANIFEST"
rm -f "$B15/.specs/kit/MANIFEST"; echo 0.4.1 > "$B15/.specs/kit/VERSION"  # a 0.4.1 install has no MANIFEST and no +<commit>
kh "$NEWV"
up15() { "$KH/install.sh" "$1" --agents=claude 2>&1; }
kv() { echo "$(cat "$KH/VERSION")+$(git -C "$KH" rev-parse --short=12 HEAD)"; }  # the label a git source installs
baks() { find "$1/.specs" -maxdepth 1 -name 'kit.bak-*' | sort; }
edit15() { echo "# mine" >> "$1/.specs/kit/playbooks/setup.md"; echo "x = 1" > "$1/.specs/kit/scripts/mine.py"; echo "# mine" >> "$1/.claude/agents/inspector.md"; }

A15="$TMP/t15/a"; cp -R "$B15" "$A15"; up15 "$A15" >/dev/null
[ -z "$(baks "$A15")" ] || fail "15a: a pristine 0.4.1 install made a backup: $(baks "$A15")"
[ -f "$A15/.specs/kit/MANIFEST" ] && grep -q " .specs/kit/playbooks/setup.md$" "$A15/.specs/kit/MANIFEST" && grep -q " .claude/agents/inspector.md$" "$A15/.specs/kit/MANIFEST" || fail "15a: upgrade wrote no usable MANIFEST"

A15="$TMP/t15/b"; cp -R "$B15" "$A15"; edit15 "$A15"
cp "$A15/.specs/kit/playbooks/setup.md" "$TMP/t15/x-setup"; cp "$A15/.specs/kit/scripts/mine.py" "$TMP/t15/x-mine"; cp "$A15/.claude/agents/inspector.md" "$TMP/t15/x-rev"
out=$(up15 "$A15"); BK="$A15/.specs/kit.bak-0.4.1"
cmp -s "$TMP/t15/x-setup" "$BK/playbooks/setup.md" && cmp -s "$TMP/t15/x-mine" "$BK/scripts/mine.py" && cmp -s "$TMP/t15/x-rev" "$BK/project/.claude/agents/inspector.md" || fail "15b: backup does not hold the three edited files byte for byte: $out"
[ "$(cd "$BK" && find . -type f | sort | tr '\n' ' ')" = "./playbooks/setup.md ./project/.claude/agents/inspector.md ./scripts/mine.py " ] || fail "15b: backup holds more or less than the three files: $(cd "$BK" && find . -type f)"
for n in playbooks/setup.md scripts/mine.py .claude/agents/inspector.md; do
  echo "$out" | grep -qF "$n" || fail "15b: output does not name $n: $out"; done
B15B="$A15"

A15="$TMP/t15/c"; cp -R "$B15" "$A15"; edit15 "$A15"
NG="$TMP/t15/nogit"; mkdir -p "$NG"; cp -R "$KH/kit" "$KH/install.sh" "$KH/VERSION" "$KH/README.md" "$NG/"  # a tarball: no .git, so no tag
out=$("$NG/install.sh" "$A15" --agents=claude 2>&1); BK="$A15/.specs/kit.bak-0.4.1"
echo "$out" | grep -q "could not verify" || fail "15c: output does not say could not verify: $out"
grep -qx "$(cat "$NG/VERSION")" "$A15/.specs/kit/VERSION" || fail "15c: a tarball source must write the label alone: $(cat "$A15/.specs/kit/VERSION")"
for f in playbooks/setup.md scripts/mine.py playbooks/sync.md project/.claude/agents/inspector.md; do [ -f "$BK/$f" ] || fail "15c: unverified backup lacks $f"; done
[ ! -e "$BK/AGENT_RULES.md" ] || fail "15c: backed up a file equal to the new kit"

A15="$TMP/t15/d"; cp -R "$B15" "$A15"; up15 "$A15" >/dev/null; IV=$(kv)
echo "e1" >> "$A15/.specs/kit/playbooks/setup.md"; cp "$A15/.specs/kit/playbooks/setup.md" "$TMP/t15/x-e1"; up15 "$A15" >/dev/null
cmp -s "$TMP/t15/x-e1" "$A15/.specs/kit.bak-$IV/playbooks/setup.md" || fail "15d: same-version re-run did not back up the edit"
echo "e2" >> "$A15/.specs/kit/playbooks/setup.md"; cp "$A15/.specs/kit/playbooks/setup.md" "$TMP/t15/x-e2"; up15 "$A15" >/dev/null
cmp -s "$TMP/t15/x-e2" "$A15/.specs/kit.bak-$IV-2/playbooks/setup.md" && cmp -s "$TMP/t15/x-e1" "$A15/.specs/kit.bak-$IV/playbooks/setup.md" || fail "15d: second edit did not get its own -2 folder"

out=$("$KH/install.sh" "$B15B" --uninstall 2>&1)
[ -f "$B15B/.specs/kit.bak-0.4.1/playbooks/setup.md" ] || fail "15f: uninstall removed the backup"
echo "$out" | grep -q "^Kept.*kit.bak-0.4.1" || fail "15f: uninstall does not name the backup under Kept: $out"
P="$TMP/t15e"; mkdir -p "$P/.specs/kit.bak-0.1.0" "$P/.specs/steering"; printf '{}' > "$P/.specs/spec-kit.json"; printf 'status: active\n' > "$P/.specs/steering/project-profile.md"
L15="$KIT/kit/scripts/spec_lint.py"; before=$(python3 "$L15" --specs "$P/.specs" 2>&1; python3 "$L15" --specs "$P/.specs" --cites 2>&1)
printf '[x](nope.md) REQ-FOO-01 `nope.txt:3`\n' > "$P/.specs/kit.bak-0.1.0/a.md"
[ "$before" = "$(python3 "$L15" --specs "$P/.specs" 2>&1; python3 "$L15" --specs "$P/.specs" --cites 2>&1)" ] || fail "15e: a kit.bak-* .md changed the lint result"
# REQ-V255-06: an old kit that cannot be removed: the new kit lands whole, one warning names the leftover, commits pass
RO="$TMP/t15/ro"; cp -R "$B15" "$RO"; mkdir "$RO/.specs/kit/scripts/ro"; : > "$RO/.specs/kit/scripts/ro/f"; chmod 555 "$RO/.specs/kit/scripts/ro"
# as15 <cmd...>: under root (the gate container), whom a read-only folder does not stop, run as nobody
as15() { if [ "$(id -u)" = 0 ]; then chmod 711 "$TMP"; chown -R 65534 "$RO"
  setpriv --reuid=65534 --regid=65534 --clear-groups env GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0='*' "$@"
  else "$@"; fi; }
rc=0; out=$(as15 "$KH/install.sh" "$RO" --agents=claude 2>&1) || rc=$?
(cd "$KH/kit/scripts" && find . -type f ! -name install.py ! -path '*__pycache__*' | sort) > "$TMP/t15/ro.want"
(cd "$RO/.specs/kit/scripts" && find . -type f | sort) | cmp -s - "$TMP/t15/ro.want" && grep -qx "$(kv)" "$RO/.specs/kit/VERSION" &&
  grep -q " .specs/kit/scripts/spec_lint.py$" "$RO/.specs/kit/MANIFEST" && [ "$rc" = 0 ] || fail "15j: a read-only folder left a broken kit: rc=$rc $out"
[ "$(echo "$out" | grep -c 'kit\.bak-old-')" = 1 ] || fail "15j: not one warning naming the leftover: $out"
as15 git -C "$RO" add -A; as15 git -c user.name=t -c user.email=t@t -C "$RO" commit -qm up >/dev/null 2>&1 || fail "15j: git commit through the hook failed"
chmod -R u+w "$RO/.specs"; out=$(as15 "$KH/install.sh" "$RO" --agents=claude 2>&1) || fail "15j: the second upgrade failed: $out"
[ -z "$(find "$RO/.specs" -maxdepth 1 -name 'kit.bak-old-*')" ] || fail "15j: the second upgrade left the leftover: $out"
mkdir -p "$RO/.specs/kit.bak-new/x"; as15 "$KH/install.sh" "$RO" --agents=claude >/dev/null 2>&1
[ ! -e "$RO/.specs/kit.bak-new" ] || fail "15j: a planted kit.bak-new/ survived a run"
# leftovers the sweep cannot remove, named as this run's pid would name them (a fresh container reuses pids): it still lands
for n in 4242 4242-0; do mkdir -p "$RO/.specs/kit.bak-old-$n/ro"; : > "$RO/.specs/kit.bak-old-$n/ro/f"; chmod 555 "$RO/.specs/kit.bak-old-$n/ro"; done
rc=0; out=$(as15 python3 -c 'import os, runpy, sys; os.getpid = lambda: 4242; sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name="__main__")' \
  "$KH/kit/scripts/install.py" "$KH" "$RO" --agents=claude 2>&1) || rc=$?
[ "$rc" = 0 ] && grep -qx "$(kv)" "$RO/.specs/kit/VERSION" && echo "$out" | grep -qF "kit.bak-old-4242/" || fail "15j: a pid clash: rc=$rc $out"
chmod -R u+w "$RO/.specs"
fi; if sect 15b "upgrading.md: a block per CHANGELOG release above 0.4.1, and each key default equals the script's"; then
UG="$KIT/kit/docs/upgrading.md"
for v in $(awk '/^## \[0\.4\.1\]/{exit} /^## \[[0-9]/{gsub(/[][]/,"",$2); print $2}' "$KIT/CHANGELOG.md"); do
  grep -qx "## $v" "$UG" || fail "15b: upgrading.md has no block for $v"
done
python3 -I - "$KIT" <<'PY' || fail "15b: a key default in upgrading.md differs from the script's"
import json, re, sys
kit = sys.argv[1]
sys.dont_write_bytecode = True  # -I ignores PYTHONDONTWRITEBYTECODE, and parallel G3 shards share $KIT
sys.path.insert(0, kit + "/kit/scripts")
import readme_check, spec_lint
defaults = dict(spec_lint.DEFAULTS, readme=readme_check.DEFAULTS)
keys = re.findall(r"^\s*- key: `(\w+)` = `([^`]*)`", open(kit + "/kit/docs/upgrading.md").read(), re.M)
assert keys, "no key lines"
for k, v in keys:
    assert k in defaults and json.loads(v) == defaults[k], k
PY
# REQ-V330-02: no action line from 0.15.0 on, and the stub list is whole and real; each check proved by a planted red on a copy
python3 -I - "$KIT/kit" "$TMP/t15b" <<'PY' || fail "15b: the no-action rule or the stub list (above)"
import re, shutil, sys
from pathlib import Path
def bad(kit):
    ug, out = (kit / "docs/upgrading.md").read_text(), []
    for m in re.finditer(r"^## (\d+)\.(\d+)\.(\d+)\n(.*?)(?=^## |\Z)", ug, re.M | re.S):
        if tuple(map(int, m.groups()[:3])) >= (0, 15, 0) and re.search(r"^- action:", m[4], re.M):
            out.append("action line in the %s.%s.%s block" % m.groups()[:3])
    stubs = re.findall(r"^- stub: (\S+) -> ([^#\n]+?)(?:#(.+))?$", ug, re.M)
    head2 = lambda f: "".join(f.read_text(errors="replace").splitlines(True)[:2])
    for path, target, heading in stubs:
        line = "- stub: %s -> %s" % (path, target)
        if not (kit / path).is_file() or "specter-stub" not in head2(kit / path):
            out.append("listed stub missing or unmarked: " + line)
        if not (kit / target).is_file():
            out.append("stub target missing: " + line)
        elif heading and heading not in re.findall(r"^#{2,3} (.+?)\s*$", (kit / target).read_text(), re.M):
            out.append("stub target has no heading '%s': %s" % (heading, line))
    listed = {p for p, _, _ in stubs}
    out += ["marked but not listed under Stubs: " + f.relative_to(kit).as_posix() for f in sorted(kit.rglob("*"))
            if f.is_file() and "__pycache__" not in f.parts and "specter-stub" in head2(f) and f.relative_to(kit).as_posix() not in listed]
    return out
kit, tmp = Path(sys.argv[1]), Path(sys.argv[2])
assert not bad(kit), bad(kit)
def plant(name, fn, want):
    c = tmp / name; shutil.copytree(str(kit), str(c), ignore=shutil.ignore_patterns("__pycache__")); fn(c)
    got = bad(c); assert any(want in g for g in got), (name, got)
    print("ok 15b planted red:", name, "->", got[0])
ugsub = lambda a, b: lambda c: (c / "docs/upgrading.md").write_text((c / "docs/upgrading.md").read_text().replace(a, b, 1))
plant("action", ugsub("## 0.15.0\n", "## 0.15.0\n\n- action: x\n"), "action line in the 0.15.0 block")
plant("missing", lambda c: (c / "docs/pipeline.md").unlink(), "missing or unmarked: - stub: docs/pipeline.md")
plant("unmarked", lambda c: (c / "docs/pipeline.md").write_text("# Pipeline\n"), "missing or unmarked: - stub: docs/pipeline.md")
plant("unlisted", lambda c: (c / "docs/old.md").write_text("<!-- specter-stub -->\n"), "not listed under Stubs: docs/old.md")
plant("target", ugsub("-> docs/review-loop.md#", "-> docs/nope.md#"), "stub target missing: - stub: docs/pipeline.md -> docs/nope.md")
plant("heading", ugsub("#The stages of a change", "#No such heading"), "no heading 'No such heading'")
PY

# c to h: the upgrade report, on the 0.4.1 fixture of section 15 (a project that ran setup has spec-rules.md)
R15="$TMP/t15/r"; cp -R "$B15" "$R15"; : > "$R15/.specs/steering/spec-rules.md"
python3 -I -c 'import json,sys; p=sys.argv[1]; c=json.load(open(p)); c["unresolved_req"]="off"; json.dump(c,open(p,"w"))' "$R15/.specs/spec-kit.json"
cp "$R15/.specs/spec-kit.json" "$TMP/t15/x-cfg"
dry=$("$KH/install.sh" "$R15" --agents=claude --dry-run 2>&1); [ ! -e "$R15/.specs/kit.bak-0.4.1" ] || fail "15g: dry run wrote a backup"
out=$("$KH/install.sh" "$R15" --agents=claude 2>&1)
echo "$out" | grep -q "kit files: [0-9]* added, [0-9]* changed, [0-9]* removed" || fail "15c: no kit files count line: $out"
echo "$out" | grep -qE "^ +\+ scripts/tiers.py$" || fail "15c: no + scripts/tiers.py: $out"
echo "$out" | grep -qE "^ +~ playbooks/sync.md$" || fail "15c: no ~ playbooks/sync.md: $out"
for v in 0.5.0 0.7.0 0.8.0 0.9.0 0.10.0; do echo "$out" | grep -qE "^ +$v: " || fail "15d: no action line for $v: $out"; done
for v in 0.4.1 0.6.0 0.6.5 0.11.0; do ! echo "$out" | grep -qE "^ +$v: " || fail "15d: action line for $v: $out"; done
for k in decisions denylist_sha256 readme; do echo "$out" | grep -qE "^ +$k = " || fail "15e: key $k not listed: $out"; done
echo "$out" | grep -qE "^ +decisions = \{\} \(0.5.0\)" || fail "15e: decisions default not shown: $out"
! echo "$out" | grep -qE "^ +unresolved_req = " || fail "15e: listed a key the config already has: $out"
cmp -s "$TMP/t15/x-cfg" "$R15/.specs/spec-kit.json" || fail "15e: spec-kit.json changed"
echo "$out" | grep -q "steering templates not in .specs/steering/: autonomy.md, code-standards.md, decisions.md, lessons.md" || fail "15f: wrong missing templates: $out"
for l in "kit files:" "+ scripts/tiers.py" "~ playbooks/sync.md" "decisions = {}" "steering templates not in" "0.5.0: " "backed up"; do
  echo "$dry" | grep -qF "$l" || fail "15g: dry run lacks '$l': $dry"
done
for old in 0.0.x 99.0.0; do
  R15="$TMP/t15/r$old"; cp -R "$B15" "$R15"; echo "$old" > "$R15/.specs/kit/VERSION"
  out=$("$KH/install.sh" "$R15" --agents=claude 2>&1)
  if [ "$old" = 0.0.x ]; then
    for v in 0.5.0 0.10.0; do echo "$out" | grep -qE "^ +$v: " || fail "15h: 0.0.x did not print $v: $out"; done
    echo "$out" | grep -q "not a release number" || fail "15h: no unparsed-version note: $out"
  else ! echo "$out" | grep -q "action needed" || fail "15h: a future VERSION printed actions: $out"; fi
done
# 15h (REQ-V330-01): dev labels. A git source adds +<12-char commit>, a tarball writes the label alone; old dev = just below
# its release, new dev = its release, a + part ignored, and two commits of one label still print the upgrade and report
DV="$TMP/t15/dev"; mkdir -p "$DV"; cp -R "$KH/kit" "$KH/install.sh" "$KH/README.md" "$DV/"; echo 0.15.0-dev > "$DV/VERSION"
gitq -C "$DV" init; gitq -C "$DV" add -A; gitq -C "$DV" commit -qm dev
R15="$TMP/t15/rdev"; cp -R "$B15" "$R15"; echo 0.14.0 > "$R15/.specs/kit/VERSION"
python3 -I -c 'import json,sys; p=sys.argv[1]; c=json.load(open(p)); c.pop("cite_docs",None); json.dump(c,open(p,"w"))' "$R15/.specs/spec-kit.json"
up15h() { "$1/install.sh" "$R15" --agents=claude 2>&1; }
blk15h() { echo "$out" | grep -qE "^ +cite_docs = \[\] \(0\.15\.0\)" && ! echo "$out" | grep -qE "not a release number|^ +0\.14\.0: "; }
out=$(up15h "$DV"); blk15h || fail "15h: 0.14.0 -> 0.15.0-dev must show the 0.15.0 block only: $out"
grep -qx "0.15.0-dev+$(git -C "$DV" rev-parse --short=12 HEAD)" "$R15/.specs/kit/VERSION" || fail "15h: a git source must write <label>+<commit>"
echo 0.15.0-dev+aaa > "$R15/.specs/kit/VERSION"; out=$(up15h "$DV")
echo "$out" | grep -q "upgrade 0.15.0-dev+aaa -> 0.15.0-dev+" && echo "$out" | grep -q "kit files: " && ! echo "$out" | grep -q "not a release" ||
  fail "15h: dev+aaa -> dev+<commit> must print the upgrade line and report: $out"
[ "$(echo "$out" | tail -n 1)" = "Done. Check any .specs/kit.bak-*/ backup." ] || fail "15h: no action line, so no 'Walk the action lines': $out"
TB="$TMP/t15/rel"; mkdir -p "$TB"; cp -R "$KH/kit" "$KH/install.sh" "$KH/README.md" "$TB/"; echo 0.15.0 > "$TB/VERSION"
echo 0.15.0-dev+aaa > "$R15/.specs/kit/VERSION"; out=$(up15h "$TB"); blk15h || fail "15h: 0.15.0-dev+aaa -> 0.15.0 must show the 0.15.0 block only: $out"
grep -qx 0.15.0 "$R15/.specs/kit/VERSION" || fail "15h: a tarball source must write the label alone: $(cat "$R15/.specs/kit/VERSION")"
R15="$TMP/t15/rp"; cp -R "$B15" "$R15"; rm "$R15/.specs/steering/project-profile.md"
out=$("$KH/install.sh" "$R15" --agents=claude 2>&1)
[ ! -e "$R15/.specs/steering/project-profile.md" ] && echo "$out" | grep -q "project-profile.md is missing" || fail "15i: upgrade reseeded or did not report the missing profile: $out"
fi; if sect 15c "upgrade repeats: one step equals stepping, a re-run is a no-op, a dry run writes nothing, protected paths keep their bytes"; then
# a 0.7.0 kit is the 0.4.1 shape with the three scripts back; stepping through it must land where one step does
kh 0.7.0 scripts/readme_check.py templates/steering/autonomy.md templates/steering/decisions.md templates/steering/lessons.md templates/SECURITY.md templates/ONBOARDING.md templates/github docs/chores.md docs/pipeline.md docs/upgrading.md playbooks/parallel.md
S15="$TMP/t15c"; mkdir -p "$S15"
h15() { (cd "$1" && find . -path ./.git -prune -o -type f -print | sort | xargs shasum; shasum .git/hooks/pre-commit) | shasum; }
act15() { grep -i "action" | grep -v "^Done\." | sort; }
SB="$S15/b"; cp -R "$B15" "$SB"; outb1=$("$KH/install.sh" "$SB" --agents=claude 2>&1)
kh "$NEWV"
outb2=$(up15 "$SB")
SA="$S15/a"; cp -R "$B15" "$SA"; outa=$(up15 "$SA")
diff -r "$SA/.specs" "$SB/.specs" >/dev/null && cmp -s "$SA/AGENTS.md" "$SB/AGENTS.md" || fail "15c a: stepping 0.4.1 -> 0.7.0 -> $NEWV differs from one step: $(diff -r "$SA/.specs" "$SB/.specs" | head -5)"
[ "$(printf '%s\n%s\n' "$outb1" "$outb2" | act15)" = "$(echo "$outa" | act15)" ] || fail "15c a: action lines of the two steps differ from the one step"
before=$(h15 "$SA"); out=$(up15 "$SA"); [ "$before" = "$(h15 "$SA")" ] || fail "15c b: a re-run changed a byte"
[ -z "$(baks "$SA")" ] || fail "15c b: a re-run made a backup: $(baks "$SA")"
echo "$out" | grep -q "is current: nothing to change" || fail "15c b: re-run does not say is current: $out"
SC="$S15/c"; cp -R "$B15" "$SC"; edit15 "$SC"; before=$(h15 "$SC")
"$KH/install.sh" "$SC" --agents=claude --dry-run >/dev/null || fail "15c c: dry run failed"
[ "$before" = "$(h15 "$SC")" ] || fail "15c c: dry run wrote a file"
[ -z "$(baks "$SC")" ] && [ ! -e "$SC/.specs/kit/MANIFEST" ] || fail "15c c: dry run made a backup or a MANIFEST"

SD="$S15/d"; cp -R "$B15" "$SD"; edit15 "$SD"
mkdir -p "$SD/.specs/features/f-1" "$SD/.specs/domains/d" "$SD/.specs/system"
echo "[REQ-F-01] mine" > "$SD/.specs/features/f-1/requirements.md"; echo "[REQ-D-01] mine" > "$SD/.specs/domains/d/requirements.md"
echo "# Steer mine" > "$SD/.specs/steering/extra.md"; echo "# Sys mine" > "$SD/.specs/system/s.md"
python3 -I - "$SD" <<'PY'
import json, re, sys
d = sys.argv[1]
c = json.load(open(d + "/.specs/spec-kit.json")); c["tracker_pattern"] = "MINE-\\d+"; json.dump(c, open(d + "/.specs/spec-kit.json", "w"), indent=2)
for n in ("AGENTS.md", "CLAUDE.md"):
    t = open(d + "/" + n).read()
    t = re.sub(r"(<!-- specter:begin -->).*?(<!-- specter:end -->)", r"\1\nOLD RULES\n\2", t, flags=re.S)
    open(d + "/" + n, "w").write("TOP of mine\n" + t + "\nBOTTOM of mine\n")
PY
outside() { python3 -I -c 'import re,sys; print(re.sub(r"<!-- specter:begin -->.*?<!-- specter:end -->", "", open(sys.argv[1]).read(), flags=re.S))' "$1"; }
pfp() { (cd "$SD" && find .specs/features .specs/domains .specs/steering .specs/system .specs/spec-kit.json -type f | sort | xargs shasum; outside "$SD/AGENTS.md"; outside "$SD/CLAUDE.md") | shasum; }
before=$(pfp); up15 "$SD" >/dev/null
[ "$before" = "$(pfp)" ] || fail "15c d: a protected path or text outside the marker block changed"
for n in AGENTS.md CLAUDE.md; do ! grep -q "OLD RULES" "$SD/$n" || fail "15c d: $n block keeps the old rules"; grep -q "^TOP of mine" "$SD/$n" || fail "15c d: $n lost its top"; done
grep -qF "$(sed -n 1p "$KIT/kit/AGENT_RULES.md")" "$SD/AGENTS.md" || fail "15c d: AGENTS.md block lacks the new rules"
[ -f "$SD/.specs/kit.bak-0.4.1/scripts/mine.py" ] || fail "15c d: the edited kit file was not backed up"

SE="$S15/e"; cp -R "$B15" "$SE"; rm "$SE/.specs/steering/project-profile.md"
out=$(up15 "$SE")
[ ! -e "$SE/.specs/steering/project-profile.md" ] || fail "15c e: the upgrade seeded a profile"
echo "$out" | grep "project-profile.md" | grep -q "missing" || fail "15c e: output does not say the profile is missing: $out"
rm "$SE/.specs/spec-kit.json"; up15 "$SE" >/dev/null
[ ! -e "$SE/.specs/spec-kit.json" ] || fail "15c e: the upgrade seeded spec-kit.json"
# an edited owned agent is backed up on an adopt/fresh install too, and a symlinked kit part upgrades cleanly
SG="$S15/g"; cp -R "$B15" "$SG"; rm -rf "$SG/.specs"; echo "# mine" >> "$SG/.claude/agents/inspector.md"; cp "$SG/.claude/agents/inspector.md" "$S15/g-rev"
up15 "$SG" >/dev/null
cmp -s "$S15/g-rev" "$SG/.specs/kit.bak-fresh/project/.claude/agents/inspector.md" || fail "15c g: fresh install lost an edited agent: $(find "$SG/.specs" -maxdepth 1)"
SH="$S15/h"; cp -R "$B15" "$SH"; mkdir "$S15/h-tgt"; echo keep > "$S15/h-tgt/f"; rm -rf "$SH/.specs/kit/docs"; ln -s "$S15/h-tgt" "$SH/.specs/kit/docs"
out=$(up15 "$SH") || fail "15c h: symlinked kit part crashed the upgrade: $out"
[ "$(cat "$S15/h-tgt/f")" = keep ] && [ ! -L "$SH/.specs/kit/docs" ] || fail "15c h: link target touched or link kept"
# REQ-V255-05 (#208): broken markers are left byte for byte and named, on two upgrades in a row and on uninstall
SM="$S15/m"; cp -R "$SA" "$SM"; { grep -v "specter:end" "$SA/AGENTS.md"; printf '## Our own notes\nkeep me\n'; } > "$S15/m-a"; cp "$S15/m-a" "$SM/AGENTS.md"
out=$(up15 "$SM"; up15 "$SM"); cmp -s "$S15/m-a" "$SM/AGENTS.md" || fail "15c m: two upgrades changed an AGENTS.md with no end marker: $out"
[ "$(echo "$out" | grep -cF "AGENTS.md: specter markers are broken (1 begin, 0 end): fix them by hand; left as is")" = 2 ] || fail "15c m: not named: $out"
SN="$S15/n"; cp -R "$SA" "$SN"; cat "$SA/AGENTS.md" "$SA/AGENTS.md" > "$S15/n-a"; cp "$S15/n-a" "$SN/AGENTS.md"
out=$(up15 "$SN"; "$KH/install.sh" "$SN" --uninstall 2>&1); cmp -s "$S15/n-a" "$SN/AGENTS.md" || fail "15c n: two blocks merged or removed: $out"
[ "$(echo "$out" | grep -cxF "  AGENTS.md: specter markers are broken (2 begin, 2 end): fix them by hand; left as is")" = 2 ] || fail "15c n: $out"
# REQ-V255-06: an upgrade killed between its two renames: the next run puts the old kit back, then upgrades it
SK="$S15/k"; cp -R "$B15" "$SK"; mv "$SK/.specs/kit" "$SK/.specs/kit.bak-old-1"
# a newer, partly deleted leftover beside it (a removal that failed earlier) is never the one put back
mkdir -p "$SK/.specs/kit.bak-old-0/scripts"; : > "$SK/.specs/kit.bak-old-0/scripts/x"; touch -t 203001010000 "$SK/.specs/kit.bak-old-0"
rc=0; out=$(up15 "$SK") || rc=$?; [ "$rc" = 0 ] || fail "15c k: rc=$rc: $out"
grep -qx "$(kv)" "$SK/.specs/kit/VERSION" && [ -z "$(baks "$SK")" ] && echo "$out" | grep -q "upgrade 0.4.1 -> $NEWV" || fail "15c k: not restored: $out"
# REQ-V255-08: a teammate's clone at another path writes the same bytes, and SKILL.md links the public repository
K2="$S15/clone2"; cp -R "$KH" "$K2"; SQ="$S15/q"; cp -R "$SA" "$SQ"; Q=.claude/skills/spec-first/SKILL.md
cp "$SQ/$Q" "$S15/q-skill"; cp "$SQ/.specs/kit/MANIFEST" "$S15/q-man"; "$K2/install.sh" "$SQ" --agents=claude >/dev/null
cmp -s "$S15/q-skill" "$SQ/$Q" && cmp -s "$S15/q-man" "$SQ/.specs/kit/MANIFEST" || fail "15c q: a second clone path changed SKILL.md or MANIFEST"
! grep -qF "$(basename "$TMP")" "$SQ/$Q" && grep -qF "/blob/main/GO.md" "$SQ/$Q" || fail "15c q: SKILL.md: $(grep -n 'Kit source\|GO.md' "$SQ/$Q")"
[ "$(echo "$outa" | tail -n 1)" = "Done. Walk the action lines above and any .specs/kit.bak-*/ backup." ] || fail "15c r: upgrade's last line: $outa"
grep -qxF 'kit.bak-*/' "$SA/.specs/.gitignore" || fail "15c r: .specs/.gitignore lacks kit.bak-*/"

out=$("$KH/install.sh" "$SA" --uninstall 2>&1)
[ ! -e "$SA/.specs/kit" ] && [ ! -e "$SA/AGENTS.md" ] && [ ! -e "$SA/.claude/agents/inspector.md" ] && [ ! -e "$SA/.git/hooks/pre-commit" ] || fail "15c f: uninstall left kit files: $out"
[ ! -e "$SA/.specs/.gitignore" ] || fail "15c f: uninstall left .specs/.gitignore: $(cat "$SA/.specs/.gitignore")"
"$KH/install.sh" "$SD" --uninstall >/dev/null
[ -f "$SD/.specs/kit.bak-0.4.1/scripts/mine.py" ] && [ -f "$SD/.specs/features/f-1/requirements.md" ] && [ -f "$SD/.specs/steering/extra.md" ] || fail "15c f: uninstall removed a backup or a project file"
! grep -q "specter" "$SD/AGENTS.md" || fail "15c f: uninstall left the block"; grep -q "^TOP of mine" "$SD/AGENTS.md" || fail "15c f: uninstall lost user text"

fi; if sect 15r "the last release upgrades to HEAD: a user's edits kept, no manual step, gates green, no kit file lost (REQ-V330-03)"; then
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
