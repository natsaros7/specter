#!/bin/sh
# Self-test: decisions, ids and denylist; gates.py; install is idempotent; hook warns; multi-repo skips the hook; uninstall is clean.
set -eu
. "$(dirname "$0")/lib.sh"  # KIT, TMP, the trap, fail, gitq, sect: shared setup and helpers
python3 --version  # the first line names the Python the lane runs on (G3 runs 3.8, the floor)

# Run order is load-bearing (13c3 needs 13, and DEPS below names such pairs): keep this
# list in run order. tests/sections.order holds the section ids in that order and the checks below fail on any drift.
FILES="install citations uninstall lint tiers_label tiers_guardrails tiers_base tiers_evidence ready upgrade upgrade_head"
FILES="$FILES platform scanners eval track quality selfhost org"
ids=$(for f in $FILES; do grep -o 'sect [0-9a-z]* "' "$KIT/tests/sections/$f.sh" | cut -d' ' -f2; done)
[ "$ids" = "$(cat "$KIT/tests/sections.order")" ] || fail "section ids differ from tests/sections.order (added, moved or reordered a section: change both)"
on_disk=$(cd "$KIT/tests/sections" && ls *.sh | sed 's/\.sh$//' | sort)
[ "$(printf '%s\n' $FILES | sort)" = "$on_disk" ] || fail "FILES differs from tests/sections/*.sh (list every section file)"
# A section that reads what an earlier one built lists it in DEPS (needer:needed), and the needed one runs as well.
DEPS="3:2 4:2 6:2 5f2:5f 5g:5f 5h:5g 5i:5g 5j:5f 5k:5f 5l:5f 8:7 10:5f 11:5f 12:5f 13b2:13b 13b3:13b2 13c2:13c 13c3:13 13d:13c2 11c:11b 11d:11b 11e:11b 14b:14 15b:15 15c:15 27b:27 27c:27 27d:27"
# GATES_PAR=1 and no SELFTEST_ONLY: GATES_SHARDS_G3 children (tests/gates.sh sets it from the CPUs; unset runs in line), split
# by section seconds (tests/shard.sh); a section and its DEPS go to one child, so none runs twice (#656).
# shortcut: seconds measured 2026-12-25 at e5e4017, an unlisted section weighs 1; re-measure when one shard runs 1.5x another.
G3_WEIGHT="33b:21 11:16 13c2:8 13e:6 13c3:6 33c:5 34f:5 32:3"
# No section may write bytecode into the kit: sections copy $KIT/kit/scripts, and the children share it. `python3 -I`
# ignores PYTHONDONTWRITEBYTECODE, so an -I snippet that imports kit modules sets sys.dont_write_bytecode itself.
pyc() { find "$KIT/kit" -name __pycache__ | sort; }; pyc0=$(pyc)
PYC="a section wrote bytecode into the kit (a python3 -I import without sys.dont_write_bytecode)"
if [ "${GATES_PAR:-0}" = 1 ] && [ -z "${SELFTEST_ONLY:-}" ] && [ "${GATES_SHARDS_G3:-1}" -gt 1 ]; then
  rc=0; sh "$KIT/tests/shard.sh" G3 "$GATES_SHARDS_G3" SELFTEST_ONLY "$G3_WEIGHT" 1 "$KIT/tests/sections.order" "$0" "$DEPS" || rc=$?
  [ "$(pyc)" = "$pyc0" ] || { echo "FAIL: $PYC: $(pyc)"; [ "$rc" != 0 ] || rc=1; }
  exit "$rc"
fi

# SELFTEST_ONLY="13e 13c": run only the named sections (ids as in the echoed headers) and their DEPS, after the setup above.
ONLY=" ${SELFTEST_ONLY:-} "
case "${SELFTEST_ONLY:-x}" in *[![:space:]]*) ;; *) echo "selftest: SELFTEST_ONLY is blank" >&2; exit 2;; esac
for n in ${SELFTEST_ONLY:-}; do  # a typo must not turn into a green run of nothing
  printf '%s\n' "$ids" | grep -qxF -- "$n" || { echo "selftest: unknown SELFTEST_ONLY section: $n" >&2; bad=1; }
done; [ -z "${bad:-}" ] || exit 2
for _ in 1 2 3 4 5 6; do for d in $DEPS; do
  case "$ONLY" in *" ${d%%:*} "*) case "$ONLY" in *" ${d#*:} "*) ;; *) ONLY="$ONLY${d#*:} ";; esac;; esac
done; done
for f in $FILES; do . "$KIT/tests/sections/$f.sh"; done
sect_end
[ "$(pyc)" = "$pyc0" ] || fail "$PYC: $(pyc)"
echo "selftest: OK"
