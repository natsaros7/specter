if sect o6 "container runtime: docker prefix, token, config, egress"; then
S="$TMP/o6"; mkdir -p "$S"
mk() { python3 -c 'import json,sys; c=json.load(open(sys.argv[1])); exec(sys.argv[2]); json.dump(c,open(sys.argv[1],"w"))' "$C" "$1"; }
# config: container needs the token in the Foreman's env, and validates the box keys
cp "$C" "$C.good"; mk 'c["runtime"]="container"; c["container_allowed"]="2026-11-29 test"'
rc=0; out=$(env -u CLAUDE_CODE_OAUTH_TOKEN python3 "$O/specter_run.py" --config "$C" plan f 2>&1) || rc=$?
[ "$rc" = 2 ] && printf '%s\n' "$out" | grep -qF "config: runtime" && printf '%s\n' "$out" | grep -q "CLAUDE_CODE_OAUTH_TOKEN" || fail "o6: container without the token wanted exit 2 naming it (rc=$rc): $out"
for kv in 'box_image=""' 'box_image=3' 'box_image="--privileged"' 'gate_image="--privileged"' 'box_memory="lots"' 'box_memory=4' 'box_memory="0g"' 'box_cpus=0' 'box_cpus="2"' 'box_cpus=True' 'box_cpus=65'; do
  k=${kv%%=*}; cp "$C.good" "$C"; mk "c['runtime']='container'; c['container_allowed']='2026-11-29 test'; c['$k']=${kv#*=}"
  rc=0; out=$(CLAUDE_CODE_OAUTH_TOKEN=$TOK run --config "$C" plan f 2>&1) || rc=$?
  [ "$rc" = 2 ] && printf '%s\n' "$out" | grep -qF "config: $k" || fail "o6: '$kv' wanted exit 2 naming $k (rc=$rc): $out"
done
# host mode refuses a runner that grants Bash or skips permissions (the container example pasted into a host config)
for a in Bash bypassPermissions --dangerously-skip-permissions 'Bash(git:*)' --allowedTools=Bash Read,Bash --permission-mode=bypassPermissions; do
  cp "$C.good" "$C"; mk "c['runners']['builder']['cmd']=['claude','-p','$a']"
  rc=0; out=$(run --config "$C" plan f 2>&1) || rc=$?
  [ "$rc" = 2 ] && printf '%s\n' "$out" | grep -qF "config: runners.builder.cmd" || fail "o6: host runner with '$a' wanted exit 2 naming runners.builder.cmd (rc=$rc): $out"
done
mv "$C.good" "$C"
# the example asks for acceptEdits: the box's account policy refuses bypass, so the config must not claim it (#307)
! grep -q bypassPermissions "$O/config.container.example.json" || fail "o6: the container example must not ask for bypassPermissions"
# a green run through the fake docker: every dispatch gets exactly this prefix, split mounts included
fx "$S/green" 'test -f edited.txt'; cfg6 gen.sh edit.sh "/bin/sh $F/rv.sh clean"; rm -f "$LOG"
python3 -c 'import json,sys; p=sys.argv[1]; c=json.load(open(p)); c.update(gate_cpus=3, gate_cache="specter-o6-cache"); json.dump(c,open(p,"w"))' "$C.4"
mkdir -p "$W/caches"; printf '{"volume": "specter-o6-cache", "commit": "c", "files": {}, "root": ["%s"]}\n' \
  "$(git -C "$S/green" rev-list --max-parents=0 HEAD)" > "$W/caches/specter-o6-cache.json"  # v420: a proven fill of this repository
task6 "$S/green"
[ "$rc" = 0 ] || fail "o6: container green wanted exit 0 (rc=$rc): $out
$esc"
python3 - "$LOG" "$TOK" "$(id -u):$(id -g)" "$F" "$O" "$(git -C "$S/green" rev-parse HEAD)" <<'PY' || fail "o6: docker prefix"
import re, sys
log, tok, user, fakes, orch, run_base = sys.argv[1:]
text = open(log).read()
recs = [r.split("\n")[:-1] for r in text.split("--- ")[1:]]
runs = [r[1:] for r in recs if r[0] == "run"]
relays = [a for a in runs if a[1] == "-d"]  # the egress relay's `run -d`, and the `network` records, are not boxes
runs = [a for a in runs if a[1] != "-d"]
gates = [a for a in runs if re.fullmatch(r"specter-[\w.-]+-gates-\d+", a[a.index("--name") + 1])]
runs = [a for a in runs if a not in gates]
assert len(runs) == 3, f"want 3 dispatches (passlist, builder, inspector), got {len(runs)}"
assert len(gates) == 1, f"want 1 gate container, got {len(gates)}"
assert tok not in text and "docker.sock" not in text
assert not any("specter-o6-cache" in x for a in runs for x in a), "an agent box must never get the gates' cache (v420: the configured one)"
rv, gen = ["/bin/sh", f"{fakes}/rv.sh", "clean"], ["sh", f"{fakes}/gen.sh"]
seen = {}
for a in runs:
    name = a[a.index("--name") + 1]
    m = re.fullmatch(r"specter-([\w.-]+)-(inspector|builder|planner)-(\d+)", name)
    assert m, name
    mounts = [a[j + 1] for j in range(len(a) - 1) if a[j] == "-v"]
    work = mounts[0].split(":")[0].rsplit("/", 1)[0]  # the first mount is base
    assert re.fullmatch(r".*/\.specter-run/work/" + re.escape(m.group(1)), work), work
    leaf = next(x for x in mounts if "/outbox/" in x).split(":")[0].rsplit("/", 1)[1]
    base, task, review, inputs, outbox = f"{work}/base", f"{work}/task", f"{work}/review", f"{work}/inputs", f"{work}/outbox/{leaf}"
    ro = lambda p: f"{p}:{p}:ro"
    rw = lambda p: f"{p}:{p}"
    want_mounts, cwd, cmd = {
        "passlist": ([ro(base), rw(outbox)], outbox, rv),
        "builder-0": ([ro(base), rw(task), rw(outbox)], task, gen),
        "review-0": ([ro(base), ro(review), ro(inputs), rw(outbox)], review, rv),
    }[leaf]
    rid, relay = m.group(1), f"specter-{m.group(1)}-egress"
    proxy = f"http://{relay}:3128"
    expected = ["run", "--rm", "-i", "--init", "--name", name, "--user", user, "--memory", "4g", "--cpus", "2", "--pids-limit", "1024",
                "--network", f"specter-{rid}-net", "--sysctl", "net.ipv6.conf.all.disable_ipv6=1", "--sysctl", "net.ipv6.conf.default.disable_ipv6=1",
                "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "-e", "CLAUDE_CODE_OAUTH_TOKEN",
                "-e", "PYTHONDONTWRITEBYTECODE=1", "-e", f"HTTPS_PROXY={proxy}", "-e", f"HTTP_PROXY={proxy}",
                "-e", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1", "-e", "CLAUDE_CODE_PROMPT_CACHE_TTL=5m"]
    for mnt in want_mounts: expected += ["-v", mnt]
    expected += ["-w", cwd, "-v", "specter-box-m2:/home/agent/.m2", "specter-box:0.2", "timeout", "-k", "10", "2730", *cmd]
    assert a == expected, f"prefix differs for {leaf}:\n got {a}\nwant {expected}"
    assert "bridge" not in a, "a box is never on the default bridge"
    seen[leaf] = name
assert len(set(seen.values())) == 3 and len(seen) == 3, seen
# the relay and its network: an offline run (no --plan) is fenced like a platform run. Order: network create, relay, connect bridge, the boxes
net, eg = f"specter-{rid}-net", f"{work}/reports/egress"  # #752: the relay runs the run's own copy, no checkout mounted
assert len(relays) == 1, relays
want = ["run", "-d", "--rm", "--init", "--name", relay, "--label", f"specter-run={rid}", "--network", net, "--user", user, "--read-only",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--memory", "128m", "--cpus", "0.5", "--pids-limit", "128",
        "--sysctl", "net.ipv4.ip_forward=0", "-v", f"{eg}:{eg}", "specter-box:0.2",
        "python3", "-I", f"{eg}/egress_relay.py", "--log", f"{eg}/egress.jsonl", "--allow", "api.anthropic.com"]
assert relays[0] == want, f"relay argv differs:\n got {relays[0]}\nwant {want}"
seq = [[r[0]] + r[2:] for r in recs]
def at(rec):
    assert rec in seq, (rec, seq)
    return seq.index(rec)
create = ["network", "create", "--internal", "-o", "com.docker.network.bridge.inhibit_ipv4=true", "--label", f"specter-run={rid}", net]
first_box = next(i for i, r in enumerate(recs) if r[0] == "run" and r[2] == "--rm")
assert at(create) < next(i for i, r in enumerate(recs) if r[2:3] == ["-d"]) < at(["network", "connect", "bridge", relay]) < first_box, seq
kills = [r[1:] for r in recs if r[0] == "kill"]
assert ["kill", relay] in kills and at(["network", "rm", net]) > max(i for i, r in enumerate(recs) if r[0] == "run"), (kills, seq)
assert sum(r[0] == "network" for r in recs) == 3, "one network create, connect and rm"
# the gate container: no network, the export of the head its only writable mount, gates.py and the table from base read-only
g = gates[0]
name = g[g.index("--name") + 1]
assert name == f"specter-{re.search(r'/work/([^/]+)$', work).group(1)}-gates-0", name
base, exp = f"{work}/base", f"{work}/gates/0"
prep = ('exec 2>&1 && '  # #773: one stream, so docker can't put the kept output after the Gates block
        'mkdir -p "$HOME/.m2" "$HOME/.npm" && lim=$(ulimit -f) && ulimit -f unlimited '
        '&& for d in m2 npm; do [ ! -d /home/agent/.m2/$d ] || cp -R /home/agent/.m2/$d/. "$HOME/.$d/" '
        '|| { echo "specter: the gate cache copy failed (a refill swapping it?): rerun once no specter_run.py cache runs"; exit 4; }; done '
        '&& rm -rf "$HOME/gates-tree" && cp -R . "$HOME/gates-tree" && ulimit -f "$lim" && cd "$HOME/gates-tree" '
        '&& printf "[safe]\\n\\tdirectory = %s\\n" "$PWD" > "$HOME/.gitconfig" && exec "$@"')
# v262 (#656): the export is read-only and the rows run on PREP's copy in the container, so --specs is relative to it
# v263 (#664): gate_cpus (3 here, the boxes keep 2); v420: the configured gate_cache read-only, and npm and Maven told to stay offline
expected = ["run", "--rm", "--init", "--name", name, "--user", user, "--memory", "4g", "--cpus", "3", "--pids-limit", "1024",
            "--network", "none", "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "-e", "HOME=/tmp",
            "-e", "MAVEN_OPTS=-Duser.home=/tmp", "-e", "JAVA_TOOL_OPTIONS=-Duser.home=/tmp", "-e", "GATES_PASS_OUTPUT=1",
            "-e", "npm_config_offline=true", "-e", "MAVEN_ARGS=--offline",
            "-v", f"{base}:{base}:ro", "-v", f"{exp}:{exp}:ro", "-v", "specter-o6-cache:/home/agent/.m2:ro", "-w", exp, "specter-box:0.2",
            "timeout", "-k", "10", "2730", "sh", "-c", prep, "sh", "python3", "-I", "-B", f"{base}/.specs/kit/scripts/gates.py",
            "--specs", ".specs", "--file", f"{base}/.specs/steering/spec-rules.md"]
expected += ["--scope", run_base]  # v265 (#653): a task round runs the rows its diff since the run base can affect
assert g == expected, f"gate container argv differs:\n got {g}\nwant {expected}"
kills = [r[1:] for r in recs if r[0] == "kill"]
assert ["kill", name] in kills, f"the gate container must be killed by name and confirmed gone: {kills}"
PY
! printf '%s\n' "$jr" | grep -qF "$TOK" || fail "o6: token value in the journal"
# box_cmd has no default for the run network or the proxy: a box dict built without the relay is a KeyError, never an open network
(cd "$O" && python3 - <<'PY') || fail "o6: box_cmd must raise KeyError without network or proxy"
import sys
sys.dont_write_bytecode = True
import core as s
b = {"image": "i", "memory": "1g", "cpus": 1, "mounts": [], "name": "n", "network": "net", "proxy": "px"}
cmd = s.box_cmd(b, ["x"], "/w", 1)
assert cmd[cmd.index("--network") + 1] == "net" and "HTTPS_PROXY=http://px:3128" in cmd and "bridge" not in cmd, cmd
for k in ("network", "proxy"):
    try:
        s.box_cmd({a: v for a, v in b.items() if a != k}, ["x"], "/w", 1)
    except KeyError:
        continue
    raise AssertionError(f"a box dict without {k} must raise KeyError")
PY
# the relay fails closed: it never starts, is never ready, or is gone before the first dispatch. Each halts infra with no dispatch, the
# relay killed and its network removed
relaygone() { python3 - "$LOG" <<'PY'
import sys
recs = [r.split("\n")[:-1] for r in open(sys.argv[1]).read().split("--- ")[1:]]
assert not [r for r in recs if r[0] == "run" and r[2:4] == ["--rm", "-i"]], "a box ran"
assert any(r[0] == "kill" and r[2].endswith("-egress") for r in recs), "the relay was not killed"
assert any(r[0] == "network" and r[2] == "rm" for r in recs), "the network was not removed"
PY
}
export SPECTER_EGRESS_WAIT_S=0.5
for sw in fail noready down; do
  fx "$S/eg-$sw" 'exit 0'; cfg6 gen.sh edit.sh "/bin/sh $F/rv.sh clean"; rm -f "$LOG" "$LOG.relay"; : > "$LOG.egress-$sw"
  task6 "$S/eg-$sw"; rm -f "$LOG.egress-$sw"
  want="egress proxy did not start"; [ "$sw" != down ] || want="egress proxy down"
  [ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "$want" && ! printf '%s\n' "$jr" | grep -q '"event": "dispatch"' \
    || fail "o6: egress-$sw wanted an infra halt '$want' and no dispatch (rc=$rc): $esc"
  relaygone || fail "o6: egress-$sw: relay killed and network removed"
done
unset SPECTER_EGRESS_WAIT_S
# SIGTERM mid-dispatch: the unwinding kills the box and then the relay
fx "$S/term" 'exit 0'; cfg6 gen.sh edit.sh "/bin/sh $F/rv.sh clean"; rm -f "$LOG" "$LOG.relay"
(cd "$S/term" && PATH="$FB:$PATH" FAKE_DOCKER_LOG="$LOG" FAKE_DOCKER_HANG=1 CLAUDE_CODE_OAUTH_TOKEN=$TOK \
  exec python3 "$O/specter_run.py" --config "$C.4" task f 1 --sandbox "$S/term" >/dev/null 2>&1) &
tp=$!; i=0; while ! grep -qx -- '-i' "$LOG" 2>/dev/null && [ "$i" -lt 200 ]; do sleep 0.1; i=$((i + 1)); done
grep -qx -- '-i' "$LOG" || fail "o6: the hanging box never started"
kill -TERM "$tp"; i=0; while kill -0 "$tp" 2>/dev/null && [ "$i" -lt 200 ]; do sleep 0.1; i=$((i + 1)); done; wait "$tp" 2>/dev/null || true
python3 - "$LOG" <<'PY' || fail "o6: SIGTERM mid-dispatch must kill the relay and remove the network after the box"
import sys
recs = [r.split("\n")[:-1] for r in open(sys.argv[1]).read().split("--- ")[1:]]
box = next(i for i, r in enumerate(recs) if r[0] == "run" and r[2:4] == ["--rm", "-i"])
relay = [i for i, r in enumerate(recs) if r[0] == "kill" and r[2].endswith("-egress")]
assert relay and relay[0] > box and any(i > relay[0] and r[0] == "network" and r[2] == "rm" for i, r in enumerate(recs)), recs
PY
# SIGTERM while start waits for the ready line: start never returned, yet the relay is killed and the network removed
fx "$S/termst" 'exit 0'; cfg6 gen.sh edit.sh "/bin/sh $F/rv.sh clean"; rm -f "$LOG" "$LOG.relay"; : > "$LOG.egress-noready"
(cd "$S/termst" && PATH="$FB:$PATH" FAKE_DOCKER_LOG="$LOG" SPECTER_EGRESS_WAIT_S=30 CLAUDE_CODE_OAUTH_TOKEN=$TOK \
  exec python3 "$O/specter_run.py" --config "$C.4" task f 1 --sandbox "$S/termst" >/dev/null 2>&1) &
tp=$!; i=0; while ! grep -qx connect "$LOG" 2>/dev/null && [ "$i" -lt 200 ]; do sleep 0.1; i=$((i + 1)); done
kill -TERM "$tp"; i=0; while kill -0 "$tp" 2>/dev/null && [ "$i" -lt 200 ]; do sleep 0.1; i=$((i + 1)); done; wait "$tp" 2>/dev/null || true
rm -f "$LOG.egress-noready"; relaygone || fail "o6: SIGTERM during egress.start must kill the relay and remove the network"
# a failed dispatch is drained too; a refused host gives the egress event, a hostile one reads (invalid)
fx "$S/drain" 'exit 0'; cfg6 fail.sh edit.sh passlist.sh; rm -f "$LOG" "$LOG.relay"; : > "$LOG.egress-refused"
task6 "$S/drain"; rm -f "$LOG.egress-refused"
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qF "builder exited 1" || fail "o6: the failing builder wanted an infra halt (rc=$rc): $esc"
printf '%s\n' "$jr" | python3 -c '
import json, sys
ev = [json.loads(l) for l in sys.stdin]
eg = [e for e in ev if e["event"] == "egress" and e["dispatch"] == "builder-0"]
assert len(eg) == 1, ev
want = [{"host": "evil.test", "reason": "not allowed"}, {"host": "(invalid)", "reason": "invalid host"},
        {"host": "api.anthropic.com", "reason": "connect failed"}]
assert eg[0]["allowed"] == 1 and eg[0]["refused"] == want, eg[0]
' || fail "o6: a failed dispatch must journal the egress event with the clean host or (invalid)"
! printf '%s\n' "$jr" | grep -qF 'b.test' || fail "o6: a host with a control character reached the journal"
# a log that is a symlink is not followed: a warning instead
fx "$S/link2" 'exit 0'; cfg6 fail.sh edit.sh passlist.sh; rm -f "$LOG" "$LOG.relay"; : > "$LOG.egress-link"
task6 "$S/link2"; rm -f "$LOG.egress-link"
printf '%s\n' "$jr" | grep '"event": "warning"' | grep -qF "egress log" || fail "o6: a symlinked egress log wanted a warning: $jr"
rm -rf "$W"
fi
if sect o6b "container runtime: prompts, report hygiene, a lingering box, the kill"; then
S="$TMP/o6b"; mkdir -p "$S"
# prompts: container mode lets the agent run the tests, host mode keeps "no shell"
fx "$S/red" 'echo RED; exit 1'; cfg6 edit.sh edit.sh passlist.sh
task6 "$S/red"
grep -q "MAY use Bash" "$W"/work/*/reports/builder-0.prompt.md && grep -q "MAY use Bash" "$W"/work/*/reports/planner-fix-2.prompt.md || fail "o6b: container prompts must allow Bash"
! grep -q "You have no shell" "$W"/work/*/reports/builder-0.prompt.md || fail "o6b: container prompt still says no shell"
grep -q "Never run git commit" "$W"/work/*/reports/builder-0.prompt.md || fail "o6b: container prompt dropped the git rule"
for want in "Don't run the project's Gates" "Never put a command in the background" "no Docker" "let the Gates judge"; do  # v262 (#660); #759
  grep -qF "$want" "$W"/work/*/reports/builder-0.prompt.md || fail "o6b: container prompt lacks '$want'"
done
! grep -qF "offline Maven cache" "$W"/work/*/reports/builder-0.prompt.md || fail "o6b: the box promises a Maven cache it may not have (#759)"
fx "$S/host" 'echo RED; exit 1'; cfg4 edit.sh edit.sh passlist.sh; task4 "$S/host"
grep -q "You have no shell" "$W"/work/*/reports/builder-0.prompt.md && ! grep -q "MAY use Bash" "$W"/work/*/reports/builder-0.prompt.md || fail "o6b: host prompt must keep 'no shell'"
! grep -qF "Don't run the project's Gates" "$W"/work/*/reports/builder-0.prompt.md || fail "o6b: host prompt must not carry the box's rules"
grep -q "not a finding" "$O/prompts/inspector.md" || fail "o6b: the inspector prompt must say a red gate in the author's box run is not a finding (#396)"
# report hygiene (both modes): a forged report left in a later dispatch's outbox, a symlinked report, an oversize report
fx "$S/forge" 'test -f edited.txt'; cfg4 forge.sh edit.sh "/bin/sh $F/rv.sh clean"; task4 "$S/forge"
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qiF "outbox" && [ "$(disp inspector)" = 1 ] || fail "o6b: a pre-existing report dir must halt the dispatch naming the outbox (rc=$rc): $esc"
fx "$S/link" 'exit 0'; cfg4 link.sh edit.sh passlist.sh; task4 "$S/link"
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qiF "regular file" || fail "o6b: a symlinked report must halt, 'regular file' (rc=$rc): $esc"
fx "$S/big" 'exit 0'; cfg4 big.sh edit.sh passlist.sh; task4 "$S/big"
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qiF "too large" || fail "o6b: an oversize report must halt, 'too large' (rc=$rc): $esc"
# the box must be gone before the Foreman goes on: kill, then inspect; still there (or kill failing) halts before verify
fx "$S/live" 'exit 0'; cfg6 gen.sh edit.sh "/bin/sh $F/rv.sh clean"
export FAKE_DOCKER_LIVE=1 SPECTER_BOX_GONE_S=0.5; task6 "$S/live"  # the fake box never stops: a short wait halts the same (#656)
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qiF "still running" && [ "$(disp builder)" = 0 ] || fail "o6b: a lingering box must halt 'still running' (rc=$rc): $esc"
export FAKE_DOCKER_KILLFAIL=1; task6 "$S/live"; unset FAKE_DOCKER_LIVE FAKE_DOCKER_KILLFAIL SPECTER_BOX_GONE_S
[ "$rc" = 1 ] && printf '%s\n' "$esc" | grep -qiF "still running" || fail "o6b: a failing kill with the box alive must halt (rc=$rc): $esc"
# timeout and SIGTERM mid-dispatch: the Foreman docker-kills the box by the name it ran with
drivebox() { # <timeout_s> <log>: one boxed hanging dispatch; the driver's pid goes to $S/driver.pid
  (cd "$O" && PATH="$FB:$PATH" FAKE_DOCKER_LOG="$2" FAKE_DOCKER_HANG=1 CLAUDE_CODE_OAUTH_TOKEN=$TOK python3 -c '
import os, sys
sys.dont_write_bytecode = True
from pathlib import Path
import core as s
s._term_to_exit()
d = Path(sys.argv[1])
(d / "driver.pid").write_text(str(os.getpid()))
box = {"image": "specter-box:0.2", "memory": "4g", "cpus": "2", "mounts": [[str(d / "cwd"), "rw"]], "name": "specter-o6-builder-1",
       "network": "specter-o6-net", "proxy": "specter-o6-egress"}
r = s.run_role("builder", {"cmd": ["claude", "-p"], "model": "claude-sonnet-5-5", "env_pass": ["FAKE_DOCKER_LOG", "FAKE_DOCKER_HANG"]}, d / "prompt", d / "cwd", d / "report.md", int(sys.argv[2]), s.Journal("o6", d / "state"), grace_s=0.5, box=box)
assert r["timed_out"], r
' "$S" "$1")
}
rm -f "$LOG"; mkdir -p "$S/cwd"; echo "REPORT: $S/report.md" > "$S/prompt"
drivebox 1 "$LOG" || fail "o6b: boxed hang run"
python3 - "$LOG" <<'PY' || fail "o6b: kill by name"
import sys
recs = [r.split("\n")[:-1] for r in open(sys.argv[1]).read().split("--- ")[1:]]
kills = [r for r in recs if r[0] == "kill"]
assert kills and kills[0][1:] == ["kill", "specter-o6-builder-1"], kills
PY
rm -f "$LOG"; drivebox 60 "$LOG" >/dev/null 2>&1 &
i=0; while [ ! -s "$S/driver.pid" ] && [ "$i" -lt 100 ]; do sleep 0.1; i=$((i + 1)); done
i=0; while ! grep -q "^--- run" "$LOG" 2>/dev/null && [ "$i" -lt 100 ]; do sleep 0.1; i=$((i + 1)); done
kill -TERM "$(cat "$S/driver.pid")"; i=0; while kill -0 "$(cat "$S/driver.pid")" 2>/dev/null && [ "$i" -lt 100 ]; do sleep 0.1; i=$((i + 1)); done
grep -qx "specter-o6-builder-1" "$LOG" && grep -q "^--- kill" "$LOG" || fail "o6b: SIGTERM mid-dispatch must docker kill the box: $(cat "$LOG")"
# PREP copies the gate cache (357 MB in the v420 spike) and must survive run()'s 10 MB file-size limit, which only the
# fake docker's children inherit; run()'s output cap (stdout past 10 MB) must still hold. CACHE_AT is swapped for a temp dir with 12 MB in m2/:
# the closest proof without Docker.
PREPT="$S/prep"; mkdir -p "$PREPT/m2/repo" "$PREPT/home" "$PREPT/src"; head -c 12000000 /dev/zero > "$PREPT/m2/repo/big.jar"
head -c 12000000 /dev/zero > "$PREPT/src/big.bin"  # v262: the export is copied in the same lifted window, then the rows run in the copy
(cd "$O" && PATH="$FB:$PATH" python3 - "$PREPT" <<'PY') || fail "o6b: PREP must survive a >10 MB m2 cache and the gate command must still be capped"
import sys
sys.dont_write_bytecode = True
import os
from pathlib import Path
import gatebox
t = Path(sys.argv[1])
env = {**os.environ, "HOME": str(t / "home")}
def go(name, gate):
    cmd = ["sh", "-c", gatebox.PREP.replace(gatebox.CACHE_AT, str(t)), "sh", "sh", "-c", gate]
    return gatebox.run(cmd, name, t / (name + ".out"), t / "src", 60, env)
assert go("ok", "pwd; echo fine") == 0, (t / "ok.out").read_text()
assert (t / "home/.m2/repo/big.jar").stat().st_size == 12_000_000
assert (t / "home/gates-tree/big.bin").stat().st_size == 12_000_000, "the export copy must be made in the lifted window"
assert (t / "ok.out").read_text().splitlines()[0].endswith("/home/gates-tree"), "the gate must run in the copy, not the export"
rc = go("capped", "head -c 12000000 /dev/zero")  # stdout: the output cap real runs have
assert rc != 0 and (t / "capped.out").stat().st_size <= gatebox.OUT_MAX, f"the output must stay capped: rc={rc}"
# a Go client (real docker, gh) ignores SIGXFSZ: its capped write fails with EFBIG and it exits 1; gates() must still say gate-limit (#451)
import types, gaterun
from halt import Halt
goclient = ["python3", "-c", "import signal, sys; signal.signal(signal.SIGXFSZ, signal.SIG_IGN)\n"
            "try: sys.stdout.write('x' * 30_000_000); sys.stdout.flush()\nexcept OSError: sys.exit(1)"]
class T(gaterun.Gates):
    cfg = {"runtime": "container"}; reports = t; outputs = []; round = 0
    journal = types.SimpleNamespace(write=lambda *a, **k: None)
    def gates_env(self): return dict(os.environ)
    def verify(self, _): pass
    def gate_container(self, out, env): return gatebox.run(goclient, "goflood", out, t, 60, env)
try:
    T().gates(); raise AssertionError("a flooded gate that exits 1 must halt")
except Halt as h:
    assert h.kind == "gate-limit", f"a flooded Go-client gate must read gate-limit, not {h.kind}: {h.reason}"
PY
rm -rf "$W"
fi
