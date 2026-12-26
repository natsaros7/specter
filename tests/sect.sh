# Section helpers both selftests share; sourced by orchestrator/tests/lib.sh (G6) and tests/lib.sh (G3), never run alone.
# The caller defines fail and, before the first sect, sets ONLY to " <ids> ", or to "  " for every section.
t_id=; t_at=$(date +%s); ran=0
sect() { # <id> <title>: 0 if the section runs; prints the previous section's seconds
  [ "$ONLY" = "  " ] || case "$ONLY" in *" $1 "*) ;; *) return 1;; esac
  ran=$((ran + 1)); now=$(date +%s); [ -z "$t_id" ] || echo "   [$t_id: $((now - t_at))s]"; t_id=$1; t_at=$now; echo "$1. $2"
}
sect_end() { [ -z "$t_id" ] || echo "   [$t_id: $(( $(date +%s) - t_at ))s]"; }
# sect_ids <dir> <order file> <name> <asked ids> <file...>: sets ids to the section ids of <dir>/<file>.sh in run order, read from their
# "if sect <id>" and "fi; if sect <id>" lines. A drift from the order file or from <dir>/*.sh fails; an asked id that no file
# holds exits 2, naming <name>, since a typo must not turn into a green run of fewer sections.
sect_ids() {
  _d=$1 _o=$2 _v=$3 _n=$4; shift 4
  ids=$(for _f in "$@"; do sed -n 's/^\(fi; \)\{0,1\}if sect \([0-9a-z]*\) ".*/\2/p' "$_d/$_f.sh"; done)
  [ "$ids" = "$(cat "$_o")" ] || fail "section ids differ from $_o (added, moved or reordered a section: change both)"
  [ "$(printf '%s\n' "$@" | sort)" = "$(cd "$_d" && ls *.sh | sed 's/\.sh$//' | sort)" ] || fail "FILES differs from $_d/*.sh (list every section file)"
  for _i in $_n; do printf '%s\n' "$ids" | grep -qxF -- "$_i" || { echo "selftest: unknown $_v section: $_i" >&2; exit 2; }; done
}
