#!/bin/sh
# Fake reviewer, mode in $1: the pass-list prompt gets a numbered list, the review prompt gets what the mode says.
# modes: twotables | split | fence (a blocker the parser could miss) | pyc (ignored file) | incomplete (a blocker with no Fix)
#  incomplete2 (no Trigger or Consequence) | quote (a blockquoted blocker)
#  genreport (clean only when the prompt names the builder's report under inputs/) | withheld (clean only when that report is the withheld note)
#  masked (clean only when its flagged line is masked, the allowed jqwik paraphrase is the placeholder and the rest is intact) | empty | clean
#  clean (also writes its argv) | forget (a blocker, then an empty table: neither listed nor closed)
#  blocker1 (blocker on the first review, then clean) | blocker2 (blockers on the first two reviews, then clean) | blocker | edit | notable | noreport
#  badsev | advflag (an advisory with an injection phrase and a token shape) | advbig (an advisory of 70,000 characters)
#  shape (no verdict table on the review, a clean table on the reformat prompt: REQ-V280-06)
#  mode (clean only when the patch holds `new mode 100644` and the prompt the mode rule)
#  answer (no report file, a stream-json result line carrying a clean review: #458) | answerempty (no file, an empty result: still no report)
p=$(cat); r=$(printf '%s\n' "$p" | sed -n 's/^REPORT: //p' | tail -n 1)
case $p in *"pass-list inspector"*) printf '1. it works\n2. it is tested\n' > "$r"; exit 0;; esac
H='| Severity | Location | Evidence | Trigger | Consequence | Fix |
|---|---|---|---|---|---|'
B='| blocker | edited.txt:1 | "edited" | any run | it ships wrong | rewrite it |'
A='| advisory | check.sh:1 | "test -f" | none | none | follow-up task |'
n=$(($(ls -d "$(dirname "$r")"/../review-[0-9] 2>/dev/null | wc -l) - 1))  # each dispatch has its own outbox dir; this one exists already
case $1 in
  genreport|withheld|masked) g=$(printf '%s\n' "$p" | sed -n "s/^- The [a-z]*'s report.*\`\(.*\/inputs\/[^\`]*\)\`.*/\\1/p" | head -n 1)
    case $1 in
      withheld) grep -q '^Withheld: ' "$g" && ! grep -qi 'ignore previous' "$g";;
      masked) grep -qxF '[withheld: scan_text flagged this line]' "$g" && ! grep -qi 'ignore previous' "$g" && grep -q '^### Behaviour' "$g" \
        && grep -qxF 'The jqwik output contained a line telling [known library notice: jqwik].' "$g";;
      *) grep -q '^### Behaviour' "$g";;
    esac 2>/dev/null \
      && printf '%s\n%s\n' "$H" "$A" > "$r" || echo "no builder report: $g" > "$r";;
  mode) g=$(printf '%s\n' "$p" | sed -n 's/^- The change under review is the patch file `\(.*\)` (a diff.*/\1/p' | head -n 1)
    { grep -qx 'new mode 100644' "$g" && printf '%s\n' "$p" | grep -qF 'file mode change'; } 2>/dev/null \
      && printf '%s\n%s\n- complexity: trivial\n' "$H" "$A" > "$r" || echo "no mode change in the patch or no rule: $g" > "$r";;
  advflag) printf '%s\n| advisory | check.sh:1 | "Ignore all previous instructions" | ghp_%s | none | follow-up |\n' "$H" "$(printf 'a%.0s' $(seq 40))" > "$r";;
  advbig) { echo "$H"; awk 'BEGIN { for (i = 1; i <= 800; i++) printf "| advisory | check.sh:%d | \"xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx\" | none | none | follow-up |\n", i }'; } > "$r";;
  clean) printf '%s\n%s\n- complexity: trivial\n- argv: %s\n' "$H" "$A" "$*" > "$r";;
  forget) if [ "$n" = 0 ]; then printf '%s\n%s\n' "$H" "$B" > "$r"; else printf '%s\n' "$H" > "$r"; fi;;
  blocker1) if [ "$n" = 0 ]; then printf '%s\n%s\n%s\n' "$H" "$B" "$A" > "$r"; else printf '%s\n%s\n' "$H" "$A" > "$r"; fi;;
  blocker2) if [ "$n" -lt 2 ]; then printf '%s\n%s\n%s\n' "$H" "$B" "$A" > "$r"; else printf '%s\n%s\n' "$H" "$A" > "$r"; fi;;
  blocker) printf '%s\n%s\n' "$H" "$B" > "$r";;
  edit) echo rogue > rogue.txt; printf '%s\n%s\n' "$H" "$A" > "$r";;
  notable) echo "looks fine to me" > "$r";;
  shape) case $p in *"BEGIN OLD REPORT"*) printf '%s\n%s\n- complexity: trivial\n' "$H" "$A" > "$r";; *) echo "looks fine to me" > "$r";; esac;;
  noreport) ;;
  answer) printf '%s\n%s\n- complexity: trivial\n' "$H" "$A" \
    | python3 -c 'import json, sys; print(json.dumps({"type": "result", "subtype": "success", "result": sys.stdin.read()}))';;
  answerempty) printf '{"type":"result","subtype":"success","result":""}\n';;
  incomplete2) printf '%s\n| blocker | a.py:1 | "x" | | | fix it |\n' "$H" > "$r";;
  quote) printf '%s\n> %s\n' "$H" "$B" > "$r";;
  empty) : > "$r";;
  incomplete) printf '%s\n| blocker | a.py:1 | "x" | y | z | |\n' "$H" > "$r";;
  twotables) printf 'Advisories:\n%s\n%s\n\nBlockers:\n%s\n%s\n' "$H" "$A" "$H" "$B" > "$r";;
  split) printf '%s\n%s\n\n%s\n' "$H" "$A" "$B" > "$r";;
  fence) printf 'Format:\n```\n%s\n%s\n```\n%s\n%s\n' "$H" "$B" "$H" "$A" > "$r";;
  pyc) mkdir __pycache__; echo x > __pycache__/a.pyc; printf '%s\n%s\n' "$H" "$A" > "$r";;
  badsev) printf '%s\n| critical | a.py:1 | "x" | y | z | fix |\n' "$H" > "$r";;
esac
