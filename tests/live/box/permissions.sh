#!/bin/sh
# Live probe of the box's permission mode (v140 task 3, #307): sh tests/live/box/permissions.sh [box_image]
# Run by hand on the factory host, never by a gate; needs docker, the box image and the box token (tests/live/box/README.md).
# Runs the generator's flags in four cases (--permission-mode default and acceptEdits, each asked to Edit an ASCII and a
# non-ASCII path) and prints one line per case. Never asks for bypass; never prints the token.
# Exit 0: all four cases ran. Exit 1: a case could not run. Exit 2: a precondition.
set -eu
root=$(cd "$(dirname "$0")/../../.." && pwd)
image=${1:-specter-box:0.2}
[ -n "${CLAUDE_CODE_OAUTH_TOKEN:-}" ] || { echo "permissions: CLAUDE_CODE_OAUTH_TOKEN is not set (see the README)" >&2; exit 2; }
command -v docker >/dev/null || { echo "permissions: no docker CLI" >&2; exit 2; }
docker image inspect "$image" >/dev/null 2>&1 || { echo "permissions: image $image not found (orchestrator/README.md, step 1)" >&2; exit 2; }
mkdir -p "$HOME/.specter-run"
work=$(mktemp -d "$HOME/.specter-run/permprobe.XXXXXX")  # under $HOME: Colima shares only $HOME with the VM
exec python3 -I - "$root/orchestrator" "$work" "$image" <<'PY'
import json, os, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
import egress, specter_run as s
from halt import Halt
work, image = Path(sys.argv[2]), sys.argv[3]
run = f"permprobe-{time.strftime('%Y%m%dT%H%M%S', time.gmtime())}-{os.getpid()}"
journal, fails, live = s.Journal(run, work), [], [None]
s._term_to_exit()
TOOLS = ["Read", "Edit", "Write", "Glob", "Grep", "Bash"]  # the generator's --allowedTools in config.container.example.json
PATHS = {"ascii": "docs/abc-e.png", "non-ascii": "docs/αβγ-é.png"}
def case(eg, mode, kind, path, n):
    d = work / f"{mode}-{kind}"; (d / "docs").mkdir(parents=True)
    f = d / path; f.write_text(f"see {path} here\n")
    before = f.read_text()
    prompt = f"Use the Edit tool (not Bash) to change the text 'here' to 'there' in the file {path}. Then stop."
    b = {"image": image, "memory": "1g", "cpus": "1", "mounts": [(str(d), "rw")], "name": f"specter-{run}-{n}",
         "network": eg.net, "proxy": eg.relay}
    live[0] = b["name"]
    argv = ["claude", "-p", "--model", "claude-sonnet-5-5", "--permission-mode", mode, "--output-format", "stream-json",
            "--verbose", "--allowedTools", *TOOLS]
    try:
        r = subprocess.run(s.box_cmd(b, argv, d, 240), input=prompt, capture_output=True, text=True, timeout=300)
        rows = []
        for l in r.stdout.splitlines():
            try: rows.append(json.loads(l))
            except ValueError: pass
    except subprocess.TimeoutExpired:
        rows = []
    finally:
        s._box_kill(b["name"], os.environ, confirm=False)
        live[0] = None
    init = next((e for e in rows if e.get("type") == "system" and e.get("subtype") == "init"), {})
    res = next((e for e in reversed(rows) if e.get("type") == "result"), {})
    den = [x.get("tool_name") for x in res.get("permission_denials") or [] if isinstance(x, dict)]
    ran = bool(res)
    if not ran: fails.append(f"{mode}/{kind}")
    print(f"{mode:11} {kind:9} init.permissionMode={init.get('permissionMode')!r} file_changed={f.read_text() != before} "
          f"permission_denials={den}{'' if ran else ' (no result event: the case did not run)'}", flush=True)
eg = None
try:
    eg = egress.start({"box_image": image, "egress_allow": egress.DEFAULT}, run, work / "reports")
    n = 0
    for mode in ("default", "acceptEdits"):
        for kind, path in PATHS.items():
            n += 1; case(eg, mode, kind, path, n)
except Halt as h:
    print("permissions: egress.start:", h.reason); fails.append("egress.start")
finally:
    try:
        live[0] and s._box_kill(live[0], os.environ)
    except RuntimeError as e:
        print(f"permissions: box {live[0]} not confirmed gone: {e}")
    if eg: eg.stop(journal)
sys.exit(1 if fails else 0)
PY
