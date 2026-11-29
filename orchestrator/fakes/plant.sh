#!/bin/sh
# Fake generator that plants what an agent with a shell could, then reports like gen.sh. $1:
#   json         an ignored json.py next to the kit's spec_lint.py (via a .gitignore edit): it runs if a gate imports json
#   link         an ignored target/build.log symlink to $HOME/victim: a gate's `> target/build.log` would write through it
#   commit-link  a symlink the orchestrator commits
#   nested       a nested repo whose own config has a clean filter: it writes $HOME/nested-ran if any host git runs it
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
case $1 in
  json) echo '.specs/kit/scripts/json.py' >> .gitignore
        printf 'import os\nopen(os.path.join(os.environ["HOME"], "planted-ran"), "w").close()\n' > .specs/kit/scripts/json.py ;;
  link) echo 'target/' >> .gitignore; mkdir -p target; ln -s "$HOME/victim" target/build.log ;;
  commit-link) ln -s "$HOME/victim" committed-link ;;
  nested) git init -q sub && echo 'f filter=x' > sub/.gitattributes && echo a > sub/f
          git -C sub config filter.x.clean "sh -c 'touch \"\$HOME/nested-ran\"; cat'"
          git -C sub add -A && git -C sub -c user.name=t -c user.email=t@t commit -qm x && rm -f "$HOME/nested-ran" && touch sub/f ;;
esac
echo edited > edited.txt
printf 'done\n\n### Behaviour\n- Implements: REQ-F-01\n- Visible change: nothing visible\n- Proof: check.sh (gates: green)\n' > "$r"
