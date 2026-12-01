# Setup and helpers every section shares; sourced by tests/selftest.sh, never run alone.
KIT=$(cd "$(dirname "$0")/.." && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/home"; export HOME="$TMP/home" GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null  # the developer's real ~/.claude/agents must not change outcomes
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_PREFIX GIT_COMMON_DIR  # a hook's repo variables must not point fixtures at the caller's repo
export TZ=UTC LC_ALL=C  # same result on any locale or time zone (sort order of the file lists below is C order)
# shortcut: evidence windows read the real clock (tiers.py has no test clock, by design); a run that straddles midnight UTC could move a day-granular window, add a clock override only if it ever flakes
# shortcut: ~8800 process launches per run (7243 git), mostly inside tiers.py/ready.py; slow on hosts that scan every exec — run --docker; copy prebuilt fixtures if a host run is ever required
fail() { echo "FAIL: $*"; exit 1; }
VT='| Severity | Location | Evidence | Trigger | Consequence | Fix |\n|---|---|---|---|---|---|\n'  # the Review block's verdict table header (REQ-V060-13)
gitq() { git -c user.name=t -c user.email=t@t -c init.defaultBranch=main "$@" >/dev/null; }
UQ=0  # fixture content counter: unique per call, no clock; tiers_guardrails.sh and tiers_evidence.sh share it
t_id=; t_at=$(date +%s)
sect() { # id title: 0 if the section runs; prints the previous section's seconds
  [ "$ONLY" = "  " ] || case "$ONLY" in *" $1 "*) ;; *) return 1;; esac
  now=$(date +%s); [ -z "$t_id" ] || echo "   [$t_id: $((now - t_at))s]"; t_id=$1; t_at=$now; echo "$1. $2"
}
sect_end() { [ -z "$t_id" ] || echo "   [$t_id: $(( $(date +%s) - t_at ))s]"; }
