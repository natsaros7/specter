#!/bin/sh
# Builds a disposable clone of specter that the factory can run on: sh tests/live/dogfood/sandbox.sh <new dir>
# Specter is not installed in itself (no .specs/kit), so specter_run.py plan and the gate container fail before dispatch.
# The clone is the current committed HEAD (uncommitted work is not in it), with the kit installed by the real installer
# in adopt mode, the Gates rows native (inside the gate container the gates run directly, there is no docker), and the
# hygiene pins taught about the installed copy. Only the clone is edited. No network. A non-empty <dir> is refused.
# Then: cd <dir> && python3 orchestrator/specter_run.py plan <feature> (a feature whose Status is In progress).
set -eu
dir=${1-}; [ -n "$dir" ] || { echo "usage: sandbox.sh <new or empty dir>" >&2; exit 2; }
root=$(cd "$(dirname "$0")/../../.." && pwd)
[ -z "$(ls -A "$dir" 2>/dev/null)" ] || { echo "sandbox: $dir already exists and is not empty; remove it to rebuild" >&2; exit 2; }
git clone -q "$root" "$dir"
d=$(cd "$dir" && pwd -P)
git -C "$d" remote remove origin  # a bare push in the sandbox must never reach the real repo
sh "$root/install.sh" "$d" --agents=claude >/dev/null
# The installer writes its absolute source path into the agent files; a public mirror would publish the user's home path.
grep -rlF --exclude-dir=.git "$root" "$d" | while IFS= read -r f; do python3 -I -c 'import sys; p, s = sys.argv[1:]
t = open(p, encoding="utf-8").read(); open(p, "w", encoding="utf-8").write(t.replace(s + "/", "").replace(s, "."))' "$f" "$root"; done
! grep -rqF --exclude-dir=.git "$root" "$d" || { echo "sandbox: the clone still names $root" >&2; exit 1; }
rules=$d/.specs/steering/spec-rules.md
# Gates rows only: the prose around the table also mentions --docker.
sed -i.bak '/^ *| G[0-9b]* |/s| --docker||' "$rules" && rm "$rules.bak"
! grep '^ *| G[0-9b]* |' "$rules" | grep -q -- '--docker' || { echo "sandbox: a Gates row still has --docker" >&2; exit 1; }
# The installed .specs/kit scripts are the same files as kit/scripts: they carry the same long lines, so pin the same counts.
python3 -I - "$d" <<'PY'
import json, os, sys
root = sys.argv[1]; p = os.path.join(root, ".specs/spec-kit.json"); cfg = json.load(open(p))
ll = cfg.setdefault("hygiene", {}).setdefault("long_lines", {})
for top, _, files in os.walk(os.path.join(root, ".specs/kit")):
    for f in files:
        if f.endswith((".py", ".sh")):
            path = os.path.join(top, f)
            n = sum(len(l.rstrip("\n")) > 160 for l in open(path, encoding="utf-8"))
            if n: ll[os.path.relpath(path, root)] = n
json.dump(cfg, open(p, "w"), indent=2); open(p, "a").write("\n")
PY
out=$(python3 -I "$d/.specs/kit/scripts/hygiene.py" --specs "$d/.specs" 2>&1) || { echo "$out" >&2; echo "sandbox: G1 hygiene fails in the clone" >&2; exit 1; }
git -C "$d" add -A
git -C "$d" -c user.name=specter-dogfood -c user.email=dogfood@example.invalid \
    commit -qm "chore: dogfood sandbox from specter $(git -C "$root" rev-parse --short HEAD)"
echo "sandbox ready: $d (kit installed, Gates rows native)"
