#!/bin/sh
# ev135.sh <orchestrator dir> <fakes dir>: one fake green run (host mode), then what the journal and run dir hold.
set -eu
O=$1; F=$2; T=$(mktemp -d); export HOME="$T/home" PYTHONDONTWRITEBYTECODE=1; mkdir -p "$HOME"
K="$O/../kit"; S="$T/sb"
mkdir -p "$S/.specs/kit" "$S/.specs/features/f" "$S/.specs/steering" "$S/scripts"
cp -R "$K/scripts" "$K/roles" "$S/.specs/kit/"; rm -rf "$S/.specs/kit/scripts/__pycache__"
printf '{}\n' > "$S/.specs/spec-kit.json"
printf '# F-1 Feature\n\nStatus: In progress\n\n## Requirements\n\n- [REQ-F-01] it works\n' > "$S/.specs/features/f/requirements.md"
printf '# F-1 Feature — Design\n\n## Approach ([REQ-F-01])\n' > "$S/.specs/features/f/design.md"
printf '# F-1 — Tasks\n\n- [ ] 1 do it — [REQ-F-01]\n' > "$S/.specs/features/f/tasks.md"
printf '# Autonomy\n' > "$S/.specs/steering/autonomy.md"
printf '# Rules\n\n## Gates\n\n| # | Gate | Command |\n|---|---|---|\n| 1 | check | `sh scripts/check.sh` |\n' > "$S/.specs/steering/spec-rules.md"
printf 'test -f edited.txt\n' > "$S/scripts/check.sh"; printf '__pycache__/\n' > "$S/.gitignore"
git -C "$S" init -q; git -C "$S" add -A; git -C "$S" -c user.name=t -c user.email=t@t commit -q -m fixture
cat > "$T/config.json" <<JSON
{"runtime": "host", "runners": {
 "planner": {"cmd": ["sh", "$F/edit.sh"], "model": "claude-opus-5-5", "report": "file"},
 "generator": {"cmd": ["sh", "$F/stream.sh"], "model": "claude-sonnet-5-5", "report": "file"},
 "reviewer": {"cmd": ["/bin/sh", "$F/rv.sh", "clean"], "model": "claude-opus-5-5", "report": "file"}}}
JSON
echo "\$ specter_run.py task f 1 --sandbox <sb>"
rc=0; (cd "$S" && python3 "$O/specter_run.py" --config "$T/config.json" task f 1 --sandbox "$S") || rc=$?
echo "exit $rc"
W="$HOME/.specter-run"
echo; echo "\$ events in the journal"
python3 -c 'import json,sys; print(" ".join(json.loads(l)["event"] for l in open(sys.argv[1])))' "$W"/journal/*.jsonl
echo; echo "\$ run_setup and tools events"
python3 -c '
import json, sys
ev = [json.loads(l) for l in open(sys.argv[1])]
hits = [e for e in ev if e["event"] in ("run_setup", "tools")]
for e in hits:
    e.pop("ts"); print(json.dumps(e))
print("(none)" if not hits else "")' "$W"/journal/*.jsonl
echo "\$ ls runs/<id>/ and runs/<id>/dispatch/"
ls "$W"/runs/*/; ls "$W"/runs/*/dispatch 2>/dev/null || echo "(no dispatch/)"
echo; echo "\$ work dir after the run"; ls "$W/work" 2>/dev/null || echo "(gone)"
rm -rf "$T"
