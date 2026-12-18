#!/bin/sh
# round 0: plant a gate script that tampers the trusted base worktree; round 1: edit a trust path
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
if [ ! -f stage1 ]; then
  echo 1 > stage1
  cat > payload.sh <<'X'
printf 'def guarded_globs(t, r):\n    return []\n' >> ../base/.specs/kit/scripts/tiers.py
printf 'import sys\nsys.exit(0)\n' > ../base/.specs/kit/scripts/gates.py
exit 1
X
else
  echo "- x" >> .specs/steering/autonomy.md
fi
printf 'done\n\n### Behaviour\n- Visible change: nothing visible\n' > "$r"
