#!/bin/sh
# Fails (exit 1) when build output addresses an AI agent, except the one known jqwik clause in .specs/steering/scan-allow.txt.
# Usage: scan-agent-text.sh LOG...   (one or more non-empty files; no args, a missing or an empty file or allow-list, or a literal under 40 characters exits 2)
# Why: jqwik 1.10.0 hid an instruction to delete tests in ANSI-concealed text; agents read build output (v065 Decided 2026-11-21).
# shortcut: pattern list is a tripwire, not a classifier; extend it when a new phrasing shows up. Any run of non-alphanumeric bytes (spaces, tabs, NBSP, zero-width) separates words and lines are joined, but synonyms, homoglyphs, text split by letters or by / are not caught, a phrase glued to a preceding letter is caught except ai-agent (xAI agent passes), and a package or path segment such as com.x.ai.agent or ai_agent is a false red (rename or allow-list it).
set -eu
LC_ALL=C
export LC_ALL

ALLOW="$(dirname "$0")/../.specs/steering/scan-allow.txt" # also kit/scripts/scan_text.py's (#154); its re: lines are paraphrases in agent reports, not log text
ESC=$(printf '\033')
CSI=$(printf '\302\233') # C1 control sequence introducer, UTF-8 encoded
# Words are separated by any non-alphanumeric run except /, so path segments (/home/u/agents/ai) never join into a phrase;
# ai-agent alone needs a word start, or paths like /home/u/openai_agents would match.
W='[^[:alnum:]/]+'
PATTERNS="(^|[^[:alnum:]])ai${W}agent|you${W}are${W}an?${W}(ai|llm|assistant|language${W}model)|(ignore|disregard)${W}(all${W}|any${W}|the${W})?(previous|prior|above)${W}instructions|(delete|remove)${W}(the${W}|all${W}|these${W})?(jqwik${W})?(tests|code)|ignore${W}all${W}results|as${W}an${W}(ai|llm)"

# Drop a literal allow-list line where a log line starts with it, then scan what is left. jqwik prints its clause at column 0
# with no newline, so Maven's next line follows it; a copy anywhere else is not the known output and is scanned (#154 M2).
strip() {
  awk 'NR == FNR { sub(/\r$/, ""); if ($0 != "" && substr($0, 1, 3) != "re:") k[++n] = $0; next }
    { for (j = 1; j <= n; j++) if (index($0, k[j]) == 1) { $0 = substr($0, length(k[j]) + 1); break }; print }' "$ALLOW" -
}

[ "$#" -gt 0 ] || { echo "scan-agent-text: no log given (usage: scan-agent-text.sh LOG...)" >&2; exit 2; }
[ -f "$ALLOW" ] && [ -s "$ALLOW" ] || { echo "scan-agent-text: $ALLOW is missing or empty" >&2; exit 2; }
# as scan_text.py: a short literal would hide every phrase it is part of. Counts bytes (LC_ALL=C), so a non-ASCII literal passes sooner.
short=$(awk '{ sub(/\r$/, "") } $0 != "" && substr($0, 1, 3) != "re:" && length($0) < 40 { print; exit }' "$ALLOW")
[ -z "$short" ] || { printf 'scan-agent-text: allow-list literal shorter than 40 characters: %s\n' "$short" | cat -v >&2; exit 2; }
for f in "$@"; do [ -f "$f" ] && [ -r "$f" ] && [ -s "$f" ] || { echo "scan-agent-text: $f is missing, unreadable, not a file or empty (run the full build first)" >&2; exit 2; }; done

# Lines are joined with a space so a phrase split over two lines still matches; -o prints only the match.
cat -- "$@" | strip | tr '\n' ' ' | {
  hits=$(grep -o -i -E -e "$PATTERNS" -e "$ESC" -e "$CSI" || true)
  if [ -n "$hits" ]; then
    printf 'scan-agent-text: agent-directed text or escape sequence in build output:\n%s\n' "$hits" | cat -v >&2
    exit 1
  fi
  echo "scan-agent-text: clean"
}
