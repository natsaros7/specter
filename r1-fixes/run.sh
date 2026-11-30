#!/bin/sh
# Evidence runs with fake agents in a throwaway HOME: (1) the reviewer receives the generator report, (2) a red citation gate.
set -eu
O=${SPECTER_DIR:?a specter checkout at 4287aab}/orchestrator; F=$O/fakes; EV=$(cd "$(dirname "$0")" && pwd); OUT=$EV/out
rm -rf "$OUT"; mkdir -p "$OUT"; TMP=$(mktemp -d); export HOME="$TMP/home" PYTHONDONTWRITEBYTECODE=1; mkdir -p "$HOME"
W="$HOME/.specter-run"
fx() {  # <dir> <check.sh body> <gate row>: the selftest's fixture
  d=$1; mkdir -p "$d/.specs/kit" "$d/.specs/features/f" "$d/.specs/steering" "$d/scripts"
  cp -R "$O/../kit/scripts" "$d/.specs/kit/scripts"; cp -R "$O/../kit/roles" "$d/.specs/kit/roles"; rm -rf "$d/.specs/kit/scripts/__pycache__"
  printf '{}\n' > "$d/.specs/spec-kit.json"
  printf '# F-1 Feature\n\nStatus: In progress\n\n## Requirements\n\n- [REQ-F-01] it works\n' > "$d/.specs/features/f/requirements.md"
  printf '# F-1 Feature — Design\n\n## Approach ([REQ-F-01])\n\n' > "$d/.specs/features/f/design.md"
  printf '# F-1 — Tasks\n\n- [ ] 1 do it — [REQ-F-01]\n' > "$d/.specs/features/f/tasks.md"
  printf '# Autonomy\n' > "$d/.specs/steering/autonomy.md"
  printf '# Rules\n\n## Gates\n\n| # | Gate | Command |\n|---|---|---|\n| %s | `sh scripts/check.sh` |\n' "$3" > "$d/.specs/steering/spec-rules.md"
  printf '%s\n' "$2" > "$d/scripts/check.sh"; printf '__pycache__/\n' > "$d/.gitignore"
  git -C "$d" init -q; git -C "$d" add -A; git -C "$d" -c user.name=t -c user.email=t@t commit -q -m fixture
}
cfg() {  # <generator> <planner> <reviewer>
  python3 - "$TMP/c.json" "$@" <<'PY'
import json, sys
p, g, pl, r = sys.argv[1:]
mk = lambda f, m: {"cmd": f.split(), "model": m, "report": "file"}
json.dump({"runtime": "host", "timeout_s": 120, "runners": {"generator": mk(g, "claude-sonnet-5-5"), "planner": mk(pl, "claude-opus-5-5"), "reviewer": mk(r, "claude-opus-5-5")}}, open(p, "w"))
PY
}
echo "## 1. reviewer receives the generator report"; fx "$TMP/rep" 'test -f edited.txt' '1 | check'
cfg "sh $F/gen.sh" "sh $F/edit.sh" "/bin/sh $EV/rv-show.sh"
(cd "$TMP/rep" && python3 "$O/specter_run.py" --config "$TMP/c.json" task f 1 --sandbox "$TMP/rep") && echo "rc=0"
d=$(ls -d "$W"/runs/*/dispatch); cp "$d/review-0.prompt.md" "$OUT/review-0.prompt.md"; cp "$d/review-0.report.md" "$OUT/review-0.report.md"
echo "--- prompt lines naming the report and the shell rule:"; grep -n -A1 "generator's report\|no Bash tool" "$d/review-0.prompt.md"
echo "--- the reviewer's report (what it read):"; sed -n '4,$p' "$d/review-0.report.md"
rm -rf "$W"
echo; echo "## 2. citation red after the cap"; fx "$TMP/cite" "echo 'FAIL cite features/f/requirements.md: \`src/Gone.java:1-2\` no such file'; echo 'spec-lint --cites: 1 FAIL of 1 citation(s)'; exit 1" 'G5 | Citations'
cfg "sh $F/edit.sh" "/bin/sh $F/propose.sh" "sh $F/passlist.sh"
rc=0; (cd "$TMP/cite" && python3 "$O/specter_run.py" --config "$TMP/c.json" task f 1 --sandbox "$TMP/cite") || rc=$?; echo "rc=$rc"
sed "s#$TMP#<tmp>#g" "$W"/work/*/escalation.md > "$OUT/escalation-fake-after.md"
grep '"event": "escalated"' "$W"/journal/*.jsonl | sed "s#$TMP#<tmp>#g"
rm -rf "$TMP"
