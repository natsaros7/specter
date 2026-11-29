#!/bin/sh
# Fake reviewer, mode in $1: the pass-list prompt gets a numbered list, the review prompt gets what the mode says.
# incomplete (a blocker with no Fix) | clean | blocker1 (blocker on the first review, then clean) | blocker | edit | notable | noreport | badsev
p=$(cat); r=$(printf '%s\n' "$p" | sed -n 's/^REPORT: //p' | tail -n 1)
case $p in *"pass-list reviewer"*) printf '1. it works\n2. it is tested\n' > "$r"; exit 0;; esac
H='| Severity | Location | Evidence | Trigger | Consequence | Fix |
|---|---|---|---|---|---|'
B='| blocker | edited.txt:1 | "edited" | any run | it ships wrong | rewrite it |'
A='| advisory | check.sh:1 | "test -f" | none | none | follow-up task |'
n=$(ls "$(dirname "$r")"/review-[0-9].md 2>/dev/null | wc -l | tr -d ' ')
case $1 in
  clean) printf '%s\n%s\n- complexity: trivial\n' "$H" "$A" > "$r";;
  blocker1) if [ "$n" = 0 ]; then printf '%s\n%s\n%s\n' "$H" "$B" "$A" > "$r"; else printf '%s\n%s\n' "$H" "$A" > "$r"; fi;;
  blocker) printf '%s\n%s\n' "$H" "$B" > "$r";;
  edit) echo rogue > rogue.txt; printf '%s\n%s\n' "$H" "$A" > "$r";;
  notable) echo "looks fine to me" > "$r";;
  noreport) ;;
  incomplete) printf '%s\n| blocker | a.py:1 | "x" | y | z | |\n' "$H" > "$r";;
  badsev) printf '%s\n| critical | a.py:1 | "x" | y | z | fix |\n' "$H" > "$r";;
esac
