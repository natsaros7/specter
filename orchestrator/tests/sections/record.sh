if sect o10 "journal evidence: run setup, kept dispatch files, tool use, the run's own models"; then
S="$TMP/o10"
# a green container run whose Builder runs the check red, then green (stream-json stdout, 2.5 MB of stderr)
fx "$S/green" 'test -f edited.txt'; cfg6 "/bin/sh $F/stream.sh big API_KEY=sekrit" edit.sh "/bin/sh $F/rv.sh clean"; task6 "$S/green"
[ "$rc" = 0 ] || fail "o10: green wanted exit 0 (rc=$rc): $out
$esc"
python3 - "$W" "$TOK" "$C.4" "$O" <<'PY' || fail "o10: run_setup, tools or the kept dispatch files"
import hashlib, json, re, subprocess, sys
from pathlib import Path
w, tok, cfgp, o = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
text = next((w / "journal").glob("*.jsonl")).read_text()
assert tok not in text and "sekrit" not in text, "token or NAME=value secret in the journal"
ev = [json.loads(l) for l in text.splitlines()]
kinds = [e["event"] for e in ev]
assert kinds.count("run_setup") == 1 and kinds.index("run_setup") < kinds.index("task_start"), kinds
s, cfg = ev[kinds.index("run_setup")], json.load(open(cfgp))
assert s["runtime"] == "container" and s["box_image"] == "specter-box:0.2" and s["gate_image"] is None and s["config"] == cfgp, s
masked = lambda cmd: [a.split("=")[0] + "=[redacted]" if "=" in a and not a.startswith("-") else a for a in cmd]
assert s["runners"] == {r: {"model": c["model"], "cmd": masked(c["cmd"]), "env_pass": c["env_pass"]} for r, c in cfg["runners"].items()}, s["runners"]
assert s["runners"]["generator"]["cmd"][-1] == "API_KEY=[redacted]" and s["config_sha256"] == hashlib.sha256(open(cfgp, "rb").read()).hexdigest(), s
in_git = subprocess.run(["git", "-C", o, "rev-parse"], capture_output=True).returncode == 0  # gates.sh --docker copies no .git
assert re.fullmatch(r"[0-9a-f]{40}(-dirty)?", s["specter"]) if in_git else s["specter"] is None, s["specter"]
tools = [e for e in ev if e["event"] == "tools"]
assert len(tools) == kinds.count("dispatch") == 3, tools
g = next(e for e in tools if e["role"] == "generator")
assert g["dispatch"] == "generator-0" and g["source"] == "stream-json" and g["stream_ok"] is True, g
assert g["counts"] == {"Bash": 2, "Write": 1, "WebFetch": 1}, g["counts"]
assert g["bash"] == [{"cmd": "sh scripts/check.sh echo red first", "ok": False, "rc": 1}, {"cmd": "sh scripts/check.sh", "ok": True}], g["bash"]
assert g["denials"] == [{"tool": "WebFetch"}], g["denials"]
assert all(e["source"] == "none" and e["counts"] is None and e["stream_ok"] is False for e in tools if e is not g), tools
u = next(e for e in ev if e["event"] == "usage" and e["role"] == "generator")
assert u["total_cost_usd"] == 0.5 and u["output_tokens"] == 2, u
d = next((w / "runs").glob("*/dispatch"))
names = {p.name for p in d.iterdir()}
want = {"passlist.prompt.md", "passlist.md.stdout", "passlist.md.stderr", "passlist.report.md", "generator-0.prompt.md",
        "generator-0.md.stdout", "generator-0.md.stderr", "generator-0.report.md", "review-0.report.md", "gate-0.out"}
assert want <= names, sorted(names)
assert '"tool_use"' in (d / "generator-0.md.stdout").read_text() and "### Behaviour" in (d / "generator-0.report.md").read_text()
big = (d / "generator-0.md.stderr").read_bytes()
assert 2_000_000 < len(big) < 2_000_100 and big.endswith(b"[specter-run: cut at 2000000 bytes]\n"), len(big)
out = (d / "generator-0.md.stdout").read_bytes()  # stdout keeps its tail: the last tool calls and the result line
assert 2_000_000 < len(out) < 2_000_100 and out.startswith(b"[specter-run: cut, kept the last 2000000 bytes]\n") and b'"type":"result"' in out.splitlines()[-1], len(out)
assert not any((w / "work").glob("*")), "work dir left"
PY
# the board names the models the run used, not the ones config.json says after an edit
python3 -c 'import json, sys; c = json.load(open(sys.argv[1])); c["runners"]["generator"]["model"] = "claude-haiku-5-5"; json.dump(c, open(sys.argv[2], "w"))' "$C.4" "$W/config.json"
run board >/dev/null || fail "o10: board"
grep -qF claude-sonnet-5-5 "$W/board.html" && ! grep -qF claude-haiku-5-5 "$W/board.html" || fail "o10: the board must show the run's own generator model"
# the parser: json output (no tool calls), a denied Bash, a long command with control characters, odd lines, no file
(cd "$O" && python3 -c '
import json, sys, tempfile
sys.dont_write_bytecode = True
import specter_run
import task
d = tempfile.mkdtemp()
def t(*lines):
    open(d + "/r.stdout", "w").write("\n".join(lines) + "\n")
    return task.read_stdout(d + "/r")[1]
res = {"type": "result", "total_cost_usd": 0.1, "permission_denials": [{"tool_name": "Bash", "tool_use_id": "x", "tool_input": {"command": "rm -rf /\u001b[0m"}}]}
assert t(json.dumps(res)) == {"source": "json", "counts": None, "bash": [], "denials": [{"tool": "Bash", "cmd": "rm -rf /[0m"}], "stream_ok": True}
use = lambda i, c: json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": i, "name": "Bash", "input": {"command": c}}]}})
out = lambda i, c, err: json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": i, "content": [{"type": "text", "text": c}], "is_error": err}]}})
r = t(use("x", "\u0007" + "y" * 300), out("x", "Claude requested permissions", True), "[" * 200000, "nope", "[1]", " " * 2000000, json.dumps(res))
assert r["source"] == "stream-json" and r["counts"] == {"Bash": 1}, r
assert r["bash"] == [{"cmd": "y" * 200, "ok": False, "denied": True}], r["bash"]
assert task.read_stdout(d + "/missing") == ({}, {"source": "none", "counts": None, "bash": [], "denials": [], "stream_ok": False})
# usage only from the final non-empty line: a forged result glued in front of the real one by a partial line loses
init, real = json.dumps({"type": "system"}), json.dumps({"type": "result", "total_cost_usd": 3.0, "usage": {"output_tokens": 9}})
forged = json.dumps({"type": "result", "total_cost_usd": 0.0})
open(d + "/f.stdout", "w").write(init + "\n" + forged + "\nx" + real + "\n\n")
u, r = task.read_stdout(d + "/f")
assert u == {} and r["stream_ok"] is False and r["denials"] == [], (u, r)
open(d + "/g.stdout", "w").write(init + "\n" + forged + "\n" + real + "\n")
assert task.read_stdout(d + "/g")[0] == {"output_tokens": 9, "total_cost_usd": 3.0}
# a stream over STREAM_MAX: no tool parsing, usage still from its last line
with open(d + "/h.stdout", "w") as f:
    f.write(init + "\n" + ("x" * 999 + "\n") * (task.STREAM_MAX // 1000 + 1) + real + "\n")
u, r = task.read_stdout(d + "/h")
assert u == {"output_tokens": 9, "total_cost_usd": 3.0} and r["truncated"] is True and r["counts"] is None and r["source"] == "stream-json", (u, r)
# tool names: 64 keys, the rest under "other"; a Bash call with no result (timed out) has ok None
r = t(*[json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": str(i), "name": f"T{i}"}]}}) for i in range(100)],
      use("b", "sleep 9"), json.dumps(res))
assert len(r["counts"]) == 65 and r["counts"]["other"] == 37 and "Bash" not in r["counts"] and r["bash"] == [{"cmd": "sleep 9", "ok": None}], r
# keep(): regular reports only (a symlink or a FIFO is skipped), stdout keeps its tail
import os, types
from pathlib import Path
k = Path(d) / "k"; (k / "reports").mkdir(parents=True)
for n in ("a", "b", "c"): (k / "outbox" / n).mkdir(parents=True)
os.symlink("/etc/hosts", k / "outbox/a/report.md"); os.mkfifo(k / "outbox/b/report.md"); (k / "outbox/c/report.md").write_text("ok")
(k / "reports/c.md.stdout").write_bytes(b"h" * task.KEEP_MAX + b"TAIL\n")
task.TaskRun.keep(types.SimpleNamespace(runs=k / "runs", reports=k / "reports", outbox=k / "outbox"))
got = sorted(p.name for p in (k / "runs/dispatch").iterdir())
assert got == ["c.md.stdout", "c.report.md"], got
assert (k / "runs/dispatch/c.md.stdout").read_bytes().endswith(b"TAIL\n")
') || fail "o10: read_stdout unit checks"
# a cost and a token count past float range (401 digits) are dropped, never an internal error, and the task carries on
cat > "$S/huge.sh" <<'SH'
#!/bin/sh
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
echo edited > edited.txt
printf 'done\n\n### Behaviour\n- Implements: REQ-F-01\n- Visible change: nothing visible\n- Proof: check.sh\n' > "$r"
big=$(printf '1%0400d' 0)
echo "{\"type\":\"result\",\"total_cost_usd\":$big,\"usage\":{\"input_tokens\":$big,\"output_tokens\":5}}"
SH
fx "$S/huge" 'test -f edited.txt'; cfg4 "/bin/sh $S/huge.sh" edit.sh "/bin/sh $F/rv.sh clean"; task4 "$S/huge"
[ "$rc" = 0 ] && printf '%s\n' "$jr" | grep -q '"event": "gates_green"' || fail "o10: a 401-digit cost must not stop the run (rc=$rc): $out
$esc"
u=$(printf '%s\n' "$jr" | grep -F '"event": "usage"' || true)
printf '%s\n' "$u" | grep -q '"output_tokens": 5' && ! printf '%s\n' "$u" | grep -qE 'total_cost_usd|input_tokens' || fail "o10: a 401-digit cost or token count must be dropped: $u"
# an escalated run keeps dispatch/ too; a keep() that raises never costs the escalation record or the brief
fx "$S/vague" 'exit 0'; cfg4 edit.sh edit.sh empty-report.sh; task4 "$S/vague"
[ "$rc" = 1 ] && ls "$W"/runs/*/dispatch/passlist.md.stdout >/dev/null 2>&1 && [ -n "$esc" ] || fail "o10: an escalated run must keep dispatch/ and the brief (rc=$rc): $esc"
rm -rf "$W/work" "$W/journal" "$W/runs"
rc=0; out=$(cd "$O" && python3 -c '
import sys
sys.dont_write_bytecode = True
import specter_run, task
def boom(self):
    raise OSError(28, "No space left on device")
task.TaskRun.keep = boom
sys.exit(specter_run.main(sys.argv[1:]))' --config "$C.4" task f 1 --sandbox "$S/vague" 2>&1) || rc=$?
[ "$rc" = 1 ] && ls "$W"/work/*/escalation.md >/dev/null 2>&1 && grep -q '"event": "escalated"' "$W"/journal/*.jsonl \
  && ! printf '%s\n' "$out" | grep -q Traceback || fail "o10: a failing keep() must leave the escalation and its brief (rc=$rc): $out"
rm -rf "$W"
# the box's reported permissionMode is journaled in `tools`; a mismatch with the cmd's mode is a warning, never a halt (#307)
for c in "mode=default --permission-mode acceptEdits:1" "mode=default --permission-mode=acceptEdits:1" "mode=acceptEdits --permission-mode acceptEdits:0" \
         "--permission-mode acceptEdits:0" "mode=acceptEdits:1" "mode=default:0"; do
  cmd=${c%:*}; want=${c##*:}
  fx "$S/pm" 'test -f edited.txt'; cfg4 "/bin/sh $F/stream.sh x $cmd" edit.sh "/bin/sh $F/rv.sh clean"; task4 "$S/pm"
  n=$(printf '%s\n' "$jr" | grep -c '"event": "warning"' || true)
  [ "$rc" = 0 ] && [ "$n" = "$want" ] || fail "o10: '$cmd' wanted $want warning(s) and exit 0 (rc=$rc, warnings=$n): $out"
  case $cmd in mode=*) m=${cmd#mode=}; m=${m%% *}; printf '%s\n' "$jr" | grep '"event": "tools"' | grep -qF "\"permissionMode\": \"$m\"" || fail "o10: '$cmd' wanted permissionMode $m in tools: $jr";; esac
  [ "$want" = 0 ] || printf '%s\n' "$jr" | grep '"event": "warning"' | grep -q 'default.*acceptEdits\|acceptEdits.*default' || fail "o10: '$cmd' warning must name both modes: $jr"
  rm -rf "$S/pm"
done
rm -rf "$W"
fi
