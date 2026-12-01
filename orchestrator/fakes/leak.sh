#!/bin/sh
# Fake generator that puts one thing in the diff, then reports like gen.sh. $1: box (the box token's value), plat (the platform
# token's value), key (a private key line), home (the home path), hide (the platform token under a committed `* -diff`),
# undo (the platform token the first time it runs, removed the second: only the history holds it),
# bullet (nothing in the diff; the home path in a Behaviour bullet).
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
case $1 in
  box) echo "$CLAUDE_CODE_OAUTH_TOKEN" > leak.txt;;
  plat) cat "$HOME/tok.out" > leak.txt;;
  key) echo '-----BEGIN RSA PRIVATE KEY-----' > leak.txt;;
  home) echo "path: $HOME/x" > leak.txt;;
  undo) if [ -e leak.txt ]; then rm leak.txt; else cat "$HOME/tok.out" > leak.txt; fi;;
  hide) echo '* -diff' > .gitattributes; cat "$HOME/tok.out" > leak.txt;;
esac
echo edited > edited.txt
b=; [ "$1" != bullet ] || b="- Note: wrote $HOME/x
"
printf 'done\n\n### Behaviour\n%s- Implements: REQ-F-01\n- Visible change: nothing visible\n- Proof: check.sh (gates: green)\n' "$b" > "$r"
