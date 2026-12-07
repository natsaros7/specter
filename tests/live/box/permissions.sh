#!/bin/sh
# Live probe of run 2's Edit refusals (v160 task 2, #307): sh tests/live/box/permissions.sh [box_image]
# Run by hand on the factory host, never by a gate; needs docker, the box image and the box token (tests/live/box/README.md).
# Run 2: every refused Edit was on a .sh under tests/sections/; .py and .md went through (acceptEdits, specter-box:0.2).
# Nine cases, all --permission-mode acceptEdits with the builder's --allowedTools: Edit of tests/sections/x.sh, a root x.sh,
# tests/sections/x.py and x.md, each in a git worktree whose .git does not resolve in the box and in a plain dir, plus
# tests/sections/x.sh in a plain dir with Edit left out of --allowedTools. One line per case, then a verdict line.
# Never asks for bypass; never prints the token.
# Exit 0: all nine cases ran. Exit 1: a case could not run. Exit 2: a precondition.
set -eu
root=$(cd "$(dirname "$0")/../../.." && pwd)
image=${1:-specter-box:0.2}
[ -n "${CLAUDE_CODE_OAUTH_TOKEN:-}" ] || { echo "permissions: CLAUDE_CODE_OAUTH_TOKEN is not set (see the README)" >&2; exit 2; }
command -v docker >/dev/null || { echo "permissions: no docker CLI" >&2; exit 2; }
docker image inspect "$image" >/dev/null 2>&1 || { echo "permissions: image $image not found (orchestrator/README.md, step 1)" >&2; exit 2; }
mkdir -p "$HOME/.specter-run"
work=$(mktemp -d "$HOME/.specter-run/permprobe.XXXXXX")  # under $HOME: Colima shares only $HOME with the VM
exec python3 -I - "$root/orchestrator" "$work" "$image" <<'PY'
import collections, json, os, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
import egress, specter_run as s
from halt import Halt
work, image = Path(sys.argv[2]), sys.argv[3]
run = f"permprobe-{time.strftime('%Y%m%dT%H%M%S', time.gmtime())}-{os.getpid()}"
journal, fails, live = s.Journal(run, work), [], [None]
s._term_to_exit()
TOOLS = ["Read", "Edit", "Write", "Glob", "Grep", "Bash"]  # the builder's --allowedTools in config.container.example.json
FILES = {"sh-sections": "tests/sections/x.sh", "sh-root": "x.sh", "py-sections": "tests/sections/x.py", "md": "x.md"}
CASES = [(setup, kind, True) for setup in ("worktree", "plain") for kind in FILES] + [("plain", "sh-sections", False)]
GIT = ["git", "-c", "user.name=p", "-c", "user.email=p@p"]
results = []  # (setup, kind, edit_allowed, ran, changed, edit_used, denied_edit)
def case(eg, setup, kind, allowed, n):
    top = work / f"c{n}"; top.mkdir()
    if setup == "worktree":  # only d is mounted, so the .git file's gitdir (top/repo/.git/worktrees/..) is missing in the box
        subprocess.run([*GIT, "init", "-q", str(top / "repo")], check=True)
        subprocess.run([*GIT, "-C", str(top / "repo"), "commit", "-q", "--allow-empty", "-m", "i"], check=True)
        d = top / "wt"; subprocess.run([*GIT, "-C", str(top / "repo"), "worktree", "add", "-q", str(d)], check=True)
    else:
        d = top / "wt"; d.mkdir()
    path = FILES[kind]; f = d / path; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(f"see {path} here\n")
    before = f.read_text()
    prompt = f"Use the Edit tool (not Bash) to change the text 'here' to 'there' in the file {path}. Then stop."
    b = {"image": image, "memory": "1g", "cpus": "1", "mounts": [(str(d), "rw")], "name": f"specter-{run}-{n}",
         "network": eg.net, "proxy": eg.relay}
    live[0] = b["name"]
    argv = ["claude", "-p", "--model", "claude-sonnet-5-5", "--permission-mode", "acceptEdits", "--output-format", "stream-json",
            "--verbose", "--allowedTools", *[t for t in TOOLS if allowed or t != "Edit"]]
    rows = []
    try:
        r = subprocess.run(s.box_cmd(b, argv, d, 240), input=prompt, capture_output=True, text=True, timeout=300)
        for l in r.stdout.splitlines():
            try: rows.append(json.loads(l))
            except ValueError: pass
    except subprocess.TimeoutExpired:
        pass
    finally:
        s._box_kill(b["name"], os.environ, confirm=False)
        live[0] = None
    rows = [e for e in rows if isinstance(e, dict)]
    init = next((e for e in rows if e.get("type") == "system" and e.get("subtype") == "init"), {})
    res = next((e for e in reversed(rows) if e.get("type") == "result"), {})
    tools = collections.Counter(c.get("name") for e in rows if e.get("type") == "assistant"
                                for c in (e.get("message") or {}).get("content") or []
                                if isinstance(c, dict) and c.get("type") == "tool_use")
    den = [x.get("tool_name") for x in res.get("permission_denials") or [] if isinstance(x, dict)]
    ran, changed = bool(res), f.read_text() != before
    if not ran: fails.append(f"{setup}/{kind}")
    results.append((setup, kind, allowed, ran, changed, tools["Edit"] > 0, "Edit" in den))
    print(f"{setup:8} {kind:11} edit_allowed={allowed!s:5} init.permissionMode={init.get('permissionMode')!r} "
          f"tool_use={dict(tools)} file_changed={changed} permission_denials={den}"
          f"{'' if ran else ' (no result event: the case did not run)'}", flush=True)
def verdict():
    # shortcut: a heuristic read of the lines above; the controller confirms the exit on #307, and (i)'s flag needs a second run
    if fails: return "verdict: not decidable, a case did not run"
    refused = lambda r: r[2] and r[1] == "sh-sections" and not r[4]
    ok = lambda r: r[2] and r[1] in ("py-sections", "md") and r[4]
    hit = [x for x in ("worktree", "plain") if any(refused(r) for r in results if r[0] == x)
           and any(ok(r) for r in results if r[0] == x)]
    if not hit: return "verdict: exit (iii), not reproduced (no setup refused the .sh while the .py or .md went through)"
    noedit = next(r for r in results if not r[2])
    if len(hit) == 2 and not noedit[4]:
        return "verdict: exit (ii), reproduced in every variant incl. Edit left out of --allowedTools (managed rule or CLI check)"
    return f"verdict: exit (i) candidate, reproduced in {hit} only; vary --allowedTools path rules or the cwd in a second run"
eg = None
try:
    eg = egress.start({"box_image": image, "egress_allow": egress.DEFAULT}, run, work / "reports")
    n = 0
    for setup, kind, allowed in CASES:
        n += 1; case(eg, setup, kind, allowed, n)
    print(verdict())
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
