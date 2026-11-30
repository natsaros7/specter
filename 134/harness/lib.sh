# R1 pre-flight harness (#134). Source it, then call goal functions. Fake agents, real gate container.
set -u
R=$SPECTER
REALHOME=$REALHOME_PATH
REAL_DOCKER=/opt/homebrew/bin/docker
F=$R/orchestrator/fakes
# Colima mounts only $HOME into its VM, so the gate container's bind mounts need paths under the real home, not $TMPDIR.
BASE=${BASE:-$(mktemp -d "$REALHOME/.r1pf.XXXXXX")}
mkdir -p "$BASE/home" "$BASE/fakebin" "$BASE/out"
export HOME="$BASE/home" PYTHONDONTWRITEBYTECODE=1 CLAUDE_CODE_OAUTH_TOKEN=fake-r1pf-not-a-token
export DOCKER_LOG="$BASE/docker.log"
# docker: a box run (an agent dispatch) runs the fake runner locally, as the selftest's fake does; a gate container
# (name *-gates-*) and every other subcommand go to the real docker, so the Gates rows really run in the gate image.
cat > "$BASE/fakebin/docker" <<SH
#!/bin/sh
{ echo "--- \$1"; printf '%s\n' "\$@"; } >> "$DOCKER_LOG"
[ "\$1" = run ] || exec $REAL_DOCKER "\$@"
name=; prev=; for a; do [ "\$prev" = --name ] && name=\$a; prev=\$a; done
case \$name in *-gates-*) exec $REAL_DOCKER "\$@";; esac
while [ \$# -gt 0 ] && [ "\$1" != "specter-box:0.1" ]; do shift; done
shift
[ "\$1" != timeout ] || shift 4
exec "\$@"
SH
chmod +x "$BASE/fakebin/docker"
export PATH="$BASE/fakebin:$PATH"
C=$BASE/config.json
python3 - "$R/orchestrator/config.container.example.json" "$C" "$F" <<'PY'
import json, sys
src, dst, f = sys.argv[1:]
c = json.load(open(src))
c["container_allowed"] = "2026-11-29 r1-preflight (fakes)"
c["timeout_s"] = 1800
c["runners"]["generator"]["cmd"] = ["sh", f + "/gen.sh"]
c["runners"]["planner"]["cmd"] = ["sh", f + "/edit.sh"]
c["runners"]["reviewer"]["cmd"] = ["sh", f + "/rv.sh", "clean"]
json.dump(c, open(dst, "w"), indent=1)
PY
ORCH="python3 $R/orchestrator/specter_run.py --config $C"
# step <cmd...>: print the command, its output and its rc; sets rc
step() { printf '\n$ %s\n' "$*" | sed "s|$BASE|\$R1PF|g; s|$R|\$SPECTER|g"; rc=0; "$@" > "$BASE/step.out" 2>&1 || rc=$?
  sed "s|$BASE|\$R1PF|g; s|$R|\$SPECTER|g; s|$REALHOME|~|g" "$BASE/step.out"; echo "rc=$rc"; }
# insb <sandbox> <cmd...>: step run from inside the sandbox
insb() { _o=$PWD; cd "$1"; shift; step "$@"; cd "$_o"; }

# seed <dir> <feature>: a fresh container sandbox with the goal's approved spec
seed() { step sh "$R/examples/acme-shop/eval/sandbox.sh" "$HOME/$1" --container; step sh "$R/examples/acme-shop/eval/seed-spec.sh" "$HOME/$1" "$2"; }
# runs: what the orchestrator kept (run ids, escalation reasons, pr.md heads)
kept() { echo; echo "# kept state"; ls "$HOME/.specter-run/runs" "$HOME/.specter-run/work" 2>/dev/null | sed "s|$BASE|\$R1PF|g"
  for e in "$HOME"/.specter-run/work/*/escalation.md; do [ -f "$e" ] && { echo "## $e" | sed "s|$BASE|\$R1PF|g"; sed "s|$BASE|\$R1PF|g" "$e"; }; done; }
# gen <file...>: the generator becomes touch.sh on those sandbox-relative files
gen() { python3 - "$C" "$(dirname "$C")" "$@" <<'PY'
import json, sys
c, _, *files = sys.argv[1:]
cfg = json.load(open(c)); cfg["runners"]["generator"]["cmd"] = ["sh", "$HARNESS/touch.sh", *files]
json.dump(cfg, open(c, "w"), indent=1)
PY
echo "(generator: touch.sh $*)"; }
# base_of <n>: the base sha the newest journal recorded for task n
base_of() { python3 -c 'import json,sys,glob
for p in sorted(glob.glob(sys.argv[1] + "/*/journal.jsonl")):
    for l in open(p):
        e = json.loads(l)
        if e["event"] == "task_start" and e["n"] == int(sys.argv[2]): b = e["base"]
print(b)' "$HOME/.specter-run/runs" "$1"; }
tier() { grep -h -A3 '^### Risk tier' "$HOME"/.specter-run/runs/*/pr.md 2>/dev/null; }
