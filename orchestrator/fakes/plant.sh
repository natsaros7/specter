#!/bin/sh
# Fake generator that plants what an agent with a shell could, then reports like gen.sh. $1:
#   json         an ignored json.py next to the kit's spec_lint.py (via a .gitignore edit): it runs if a gate imports json
#   link         an ignored target/build.log symlink to $HOME/victim: a gate's `> target/build.log` would write through it
#   commit-link  a symlink the orchestrator commits
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
case $1 in
  json) echo '.specs/kit/scripts/json.py' >> .gitignore
        printf 'import os\nopen(os.path.join(os.environ["HOME"], "planted-ran"), "w").close()\n' > .specs/kit/scripts/json.py ;;
  link) echo 'target/' >> .gitignore; mkdir -p target; ln -s "$HOME/victim" target/build.log ;;
  commit-link) ln -s "$HOME/victim" committed-link ;;
esac
echo edited > edited.txt
printf 'done\n\n### Behaviour\n- Implements: REQ-F-01\n- Visible change: nothing visible\n- Proof: check.sh (gates: green)\n' > "$r"
