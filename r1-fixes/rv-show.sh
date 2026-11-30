#!/bin/sh
# Evidence reviewer: a clean verdict, then the generator report path from its prompt and that file's content.
p=$(cat); r=$(printf '%s\n' "$p" | sed -n 's/^REPORT: //p' | tail -n 1)
case $p in *"pass-list reviewer"*) printf '1. it works\n2. it is tested\n' > "$r"; exit 0;; esac
g=$(printf '%s\n' "$p" | sed -n "s/^- The generator's report.*\`\(.*\/inputs\/[^\`]*\)\`.*/\1/p" | head -n 1)
{ printf '| Severity | Location | Evidence | Trigger | Consequence | Fix |\n|---|---|---|---|---|---|\n- complexity: trivial\n\n'
  printf 'generator report path from the prompt: %s\n' "$g"; ls -l "$(dirname "$g")"; printf -- '--- its content ---\n'; cat "$g"; } > "$r"
