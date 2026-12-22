#!/bin/sh
# specter installer. Copies the kit into <target>/.specs/kit/ and wires the agents it finds.
#
#   ./install.sh <target>                 install or upgrade (safe to re-run; an upgrade backs up edited files to .specs/kit.bak-<old>/)
#   ... --dry-run                         list every path it would create, modify or replace, and the mode, plus the upgrade report; writes nothing
#   ... --fresh                           treat an existing .specs/ as new (default: keep it, "adopt mode")
#   ... --hook                            adopt mode installs no git hook by default; this adds it
#   ./install.sh --user                   add the spec-first skill at user level for every agent detected
#   ... --agents=codex,claude             override agent detection (claude, codex, cursor, gemini, copilot, antigravity)
#   ./install.sh <target> --detect        show which agents would be wired, and why; changes nothing
#   ... --from-go                         used by GO.md: shorter closing message
#   ./install.sh <target> --uninstall     remove the kit and marker blocks; your specs stay
#
# <target> = where .specs/ should live: the repo root, or the workspace folder that holds several repos.
set -eu
KIT_HOME=$(cd "$(dirname "$0")" && pwd)
command -v python3 >/dev/null || { echo "python3 is required"; exit 1; }
exec python3 -I "$KIT_HOME/kit/scripts/install.py" "$KIT_HOME" "$@"
