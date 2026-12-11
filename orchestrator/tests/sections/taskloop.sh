if sect o32 "task loop (v210 task 3): one child per task at the integration tip, exit 4 for the bar, holds, decision, budget, the driver"; then
S="$TMP/o32"; mkdir -p "$S"; cp "$F/gh" "$FB/gh"; GL="$HOME/gh.log"; printf '%s\n' tok-secret-o32 > "$HOME/tok.out"; rm -f "$HOME/tok.rc" "$HOME/gh.labels"
# fx32 <dir> <tasks.md body>: fx's sandbox with these tasks and its own remote; sets RMT and PLAT
fx32() { fx "$1" 'true'; printf '# F-1 — Tasks\n\n%b' "$2" > "$1/.specs/features/f/tasks.md"
  git -C "$1" -c user.name=t -c user.email=t@t commit -qam tasks; mkremote "$1"; }
fx32 "$S/t" '- [ ] 1 do it — [REQ-F-01]\n- [ ] 2 two · after: 1 — [REQ-F-01]\n- [ ] 3 three · after: 1 — [REQ-F-01]\n'; RT=$RMT; PT=$PLAT
fx32 "$S/d" '- [ ] 1 DECISION: pick the store — [REQ-F-01]\n- [ ] 2 two · after: 1 — [REQ-F-01]\n'; RD=$RMT; PD=$PLAT
fx32 "$S/c" '- [x] 1 do it — [REQ-F-01]\n- [ ] 2 open the story PR · after: 1 — [REQ-F-01]\n'; RC=$RMT; PC=$PLAT
# clean32 <remote>: an empty fake platform on that remote, its orch/ refs gone, issue #100 picked by the maintainer with feature f in its marker
clean32() { for f in prs issues comments events labels; do rm -f "$HOME/gh.$f"; done; rm -f "$GL"; rm -rf "$W/journal" "$W/STOP" "$W/runs" "$W/work"
  printf '%s\n' specter:pick specter:escalated specter:follow-up specter:stop > "$HOME/gh.nolabels"; echo "$1" > "$HOME/gh.remote"
  git --git-dir="$1" for-each-ref --format='%(refname)' refs/heads/orch | while read -r r; do git --git-dir="$1" update-ref -d "$r"; done
  python3 "$F/seed.py" issue '{"labels":["specter:pick"]}'
  python3 "$F/seed.py" events 100 \
    '[[{"event":"labeled","label":{"name":"specter:pick"},"created_at":"2026-01-02T00:00:00Z","actor":{"login":"nik","type":"User"}}]]'
  python3 "$F/seed.py" comments '{"issue":100,"body":"m\n\n- feature: f\n\n<!-- specter:bot obj=story key=100 -->\n"}'; }
# org32 <sandbox> <platform>: one organize run, a fresh journal unless keepj=1; sets rc, out (stdout), err, last (the last stdout line), kids
org32() { [ -n "${keepj:-}" ] || rm -rf "$W/journal" "$W/runs" "$W/work"
  PLAT=$2; cfg6 "/usr/bin/env python3 $F/taskgen.py" edit.sh "/bin/sh $F/rv.sh clean"; plat13
  _p=$PATH; export PATH="$FB:$PATH" CLAUDE_CODE_OAUTH_TOKEN=tok-box-secret FAKE_DOCKER_LOG="$LOG"
  rc=0; out=$(runpy "$O/organize.py" --config "$C.4" --sandbox "$1" 2> "$S/err") || rc=$?; PATH=$_p; unset CLAUDE_CODE_OAUTH_TOKEN FAKE_DOCKER_LOG
  err=$(cat "$S/err"); last=$(printf '%s\n' "$out" | tail -n 1); kids=$(cat "$W"/journal/*.jsonl 2>/dev/null | grep -c '"event": "organize_task"' || true); }
body32() { jq15 comments '"".join(c["body"] for c in d if "obj='"$1"' key='"$2"' -->" in c["body"])' 2>/dev/null || true; }
pr32() { jq15 prs "[p['headRefName'] for p in d if p['number'] == $1][0]"; }
# merge32 <n>: the bar's merge, faked: orch/f/integration moves to PR n's head and the PR reads merged
merge32() { git --git-dir="$RT" update-ref refs/heads/orch/f/integration "refs/heads/$(pr32 "$1")"
  python3 -c 'import json,os,sys; f=os.environ["HOME"]+"/gh.prs"; d=json.load(open(f)); d[int(sys.argv[1])-1]["state"]="MERGED"
json.dump(d,open(f,"w"))' "$1"; }
# held32 <n>: PR n made a draft labelled specter:escalated (v200's draft path for a held task, or a refusal the driver labelled)
held32() { python3 -c 'import json,os,sys; f=os.environ["HOME"]+"/gh.prs"; d=json.load(open(f)); p=d[int(sys.argv[1])-1]
p["isDraft"]=True; p["labels"]=[{"name":"specter:escalated"}]; json.dump(d,open(f,"w"))' "$1"; }

# a: task 1 runs as one child at the integration tip and the run ends with exit 4 naming its PR, the last stdout line
clean32 "$RT"; org32 "$S/t" "$PT"
[ "$rc" = 4 ] && [ "$last" = "bar-merge: #1 feature=f" ] && [ "$kids" = 1 ] && [ "$(pr32 1)" = orch/f/task-1 ] \
  || fail "o32a: wanted task 1 run once and exit 4 naming PR #1 (rc=$rc kids=$kids): $out $err"
# b: that PR still open: exit 4 again, no child
org32 "$S/t" "$PT"
[ "$rc" = 4 ] && [ "$last" = "bar-merge: #1 feature=f" ] && [ "$kids" = 0 ] || fail "o32b: an open task PR wanted exit 4 and no child (rc=$rc kids=$kids): $out"
# a: after the merge the next invocation runs task 2, in a sandbox moved to the new integration tip
merge32 1; org32 "$S/t" "$PT"
[ "$rc" = 4 ] && [ "$last" = "bar-merge: #2 feature=f" ] && [ "$kids" = 1 ] && [ "$(pr32 2)" = orch/f/task-2 ] \
  && [ "$(git -C "$S/t" rev-parse HEAD)" = "$(git --git-dir="$RT" rev-parse orch/f/integration)" ] \
  || fail "o32a: after the merge wanted task 2 at the integration tip (rc=$rc kids=$kids): $out $err"
# c: PR #2 a labelled draft: task 2 is held and task 3 (after: 1) runs
held32 2; org32 "$S/t" "$PT"
[ "$rc" = 4 ] && [ "$last" = "bar-merge: #3 feature=f" ] && [ "$kids" = 1 ] && [ "$(pr32 3)" = orch/f/task-3 ] \
  || fail "o32c: a held task 2 wanted task 3 run (rc=$rc kids=$kids): $out $err"
# d: tasks 2 and 3 held: no child, one holds comment with each task's item and rung, exit 1 waiting: holds; a rerun edits it in place
held32 3; python3 "$F/seed.py" comments '{"issue":2,"body":"held\n\n- rung: inspection manager\n\n<!-- specter:bot obj=escalation task=f/2 run=r1 -->\n"}'
org32 "$S/t" "$PT"; org32 "$S/t" "$PT"; hc=$(body32 organize 100-holds)
[ "$rc" = 1 ] && [ "$last" = "waiting: holds" ] && [ "$kids" = 0 ] && [ "$(jq15 comments 'sum("key=100-holds -->" in c["body"] for c in d)')" = 1 ] \
  && printf '%s\n' "$hc" | grep -q 'task 2: .*/pull/2 (rung inspection manager)' && printf '%s\n' "$hc" | grep -q 'task 3: .*/pull/3 (rung unknown)' \
  || fail "o32d: two holds wanted one comment, exit 1 and no child (rc=$rc kids=$kids): $out / $hc"
# e: an unticked DECISION task waits: exit 0, one comment at rung board (a rerun edits it), no child
clean32 "$RD"; org32 "$S/d" "$PD"; org32 "$S/d" "$PD"
[ "$rc" = 0 ] && printf '%s\n' "$out" | grep -q 'waiting: decision task 1$' && [ "$kids" = 0 ] && body32 organize 100-decision | grep -q -- '^- rung: board' \
  && [ "$(jq15 comments 'sum("key=100-decision -->" in c["body"] for c in d)')" = 1 ] \
  || fail "o32e: a DECISION wanted one wait comment and no child (rc=$rc): $out"
# f: only the story-PR task open: no child, the close stage
clean32 "$RC"; org32 "$S/c" "$PC"
[ "$rc" = 0 ] && printf '%s\n' "$out" | grep -q '^story #100: stage close; ' && [ "$kids" = 0 ] || fail "o32f: wanted close and no child (rc=$rc): $out"
# g: journals of this feature at the budget (15.0 of the default 15 USD) hold the story at board and start no child
clean32 "$RT"; mkdir -p "$W/journal"; python3 "$F/seed.py" journal 20260101T000000-1 '[{"event":"task_start"},{"event":"usage","total_cost_usd":10.5}]'
python3 "$F/seed.py" journal 20260101T000000-2 '[{"event":"organize_stage","issue":100},{"event":"usage","total_cost_usd":4.5}]'
python3 "$F/seed.py" journal 20260101T000000-3 '[{"event":"task_start","feature":"other"},{"event":"usage","total_cost_usd":99}]'
keepj=1; org32 "$S/t" "$PT"; keepj=
[ "$rc" = 1 ] && [ "$kids" = 0 ] && body32 organize 100 | grep -q 'over budget: 15.00 of 15 USD' && body32 organize 100 | grep -q -- '^- rung: board' \
  || fail "o32g: a spent budget wanted a hold at board and no child (rc=$rc kids=$kids): $out $(body32 organize 100)"
# h: the loop's exits, children stubbed: a released halt reruns once and its second halt is held; exit 2 holds the story at board
# with the child's last stderr line; exit 3 stops; a STOP between children stops before the next
python3 - "$O" <<'PY' || fail "o32h: the loop's exit codes (above)"
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import organize
from platform_gh import Stop
root = Path(tempfile.mkdtemp())
(root / "journal").mkdir()
TASKS = "- [x] 1 a — [REQ-F-01]\n- [ ] 2 b · after: 1 — [REQ-F-01]\n- [ ] 3 c · after: 1 — [REQ-F-01]\n"
class Plat:
    issue = None
    def __init__(self, stops):
        self.posted, self.checks, self.stops = [], 0, stops
    def check(self):
        self.checks += 1
        if self.checks > self.stops:
            raise Stop("STOP file")
    def find_comment(self, *a): return None
    def post_comment(self, n, obj, key, text, found=None): self.posted.append((key, text))
    def _list(self, path): return []
    def find_issue(self, *a): return None
class Journal:
    def __init__(self): self.root = root
    def write(self, *a, **k): pass
class Story:
    n, m = 100, {"feature": "f"}
class Line(organize.Organizer):
    def tip(self, s, f): return "HEAD", "0" * 40, TASKS
    def task_prs(self, f): return {}
    def move(self, s, ref, sha): pass
    def child(self, s, f, n):
        self.ran.append(n)
        rc, rel, err = self.plan.pop(0)
        run = root / "journal" / f"run-{len(self.ran)}.jsonl"
        run.write_text('{"event": "released"}\n' if rel else '{"event": "escalated"}\n')
        return rc, run, err
def go(plan, stops=99):
    plat = Plat(stops)
    o = Line(plat, Journal(), False, {})
    o.ran, o.plan = [], plan
    try:
        rc = o.run_tasks(Story(), "f")
    except organize.Held as h:
        rc = ("held", h.rung, h.reason)
    except Stop:
        rc = "stop"
    return rc, o.ran, plat.posted
rc, ran, posted = go([(1, True, ""), (1, True, ""), (1, False, "")])
assert (rc, ran) == (1, [2, 2, 3]), (rc, ran)
assert [k for k, _ in posted] == ["key=100-holds"] and "task 2" in posted[0][1] and "task 3" in posted[0][1], posted
rc, ran, _ = go([(2, False, "bad input: no such task")])
assert rc[:2] == ("held", "board") and "bad input: no such task" in rc[2] and ran == [2], (rc, ran)
assert go([(3, False, "")])[:2] == ("stop", [2])
assert go([(1, False, ""), (0, False, "")], stops=1)[:2] == ("stop", [2])
PY
# i: drive, its commands stubbed: exit 4 then 0 merges once from the clone; a merge exit 1 labels and comments; an exit 3 audits; a
# clone off the default tip, a dirty clone, a sandbox worktree of the clone and a PR of another feature each refuse before any merge;
# organize gets the box token, the DOCKER_* names and env_pass, no platform token, and an empty GH_CONFIG_DIR
git clone -q "$RT" "$S/clone"
DOCKER_HOST=unix:///x DOCKER_CONTEXT=c DOCKER_CONFIG=/y CLAUDE_CODE_OAUTH_TOKEN=box GH_TOKEN=no GITHUB_TOKEN=no FAKE_X=1 \
  python3 - "$O/../tests/live/dogfood" "$S" "$RT" <<'PY' || fail "o32i: drive (above)"
import json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import line
S, rt = Path(sys.argv[2]), sys.argv[3]
clone, py = S / "clone", sys.executable
RAW = {"platform": {"repo": "o/r", "remote": rt}, "runners": {"builder": {"env_pass": ["FAKE_X", "GH_TOKEN"]}}}
STUB = """import json, os, sys
q, log = sys.argv[1], sys.argv[2]
open(log, "a").write(os.getcwd() + " " + " ".join(sys.argv[3:]) + "\\n")
d = json.load(open(q)); rc, lines = d.pop(0) if d else (9, []); json.dump(d, open(q, "w"))
if sys.argv[3:4] == ["env"]: json.dump(dict(os.environ), open(log + ".env", "w"))
print(*lines, sep="\\n"); sys.exit(rc)"""
def stub(name, q):
    (S / f"{name}.q").write_text(json.dumps(q))
    (S / f"{name}.log").write_text("")
    return [py, "-c", STUB, str(S / f"{name}.q"), str(S / f"{name}.log")]
def log(name): return (S / f"{name}.log").read_text()
FOUR = [4, ["story #100: stage tasks; next: x", "bar-merge: #5 feature=f"]]
VIEW = [0, ['{"state": "OPEN", "headRefName": "orch/f/task-1", "baseRefName": "orch/f/integration"}']]
def go(org, merge, gh, sandbox=S / "t"):
    return line.drive(stub("org", org), stub("merge", merge), stub("gh", gh), clone, RAW, sandbox, sleep=lambda s: None)
assert go([FOUR, [0, ["waiting"]]], [[0, []]], [VIEW]) == 0
assert log("merge") == f"{os.path.realpath(clone)} 5 --repo o/r --skip-track\n", log("merge")
assert go([FOUR], [[1, []]], [VIEW, [0, []], [0, []], [0, []]]) == 1
g = log("gh")
assert "pr comment 5 --repo o/r" in g and "pr edit 5 --repo o/r --add-label specter:escalated" in g and "issue comment 100 --repo o/r" in g, g
assert go([FOUR, [0, []]], [[3, []], [1, []], [0, []]], [VIEW]) == 0 and log("merge").count("--audit") == 2, log("merge")
assert go([FOUR], [[3, []]] + [[1, []]] * 5, [VIEW, [0, []], [0, []], [0, []]]) == 1 and log("merge").count("--audit") == 5
assert "--add-label specter:escalated" in log("gh")
assert go([FOUR], [[0, []]], [[0, ['{"state": "OPEN", "headRefName": "orch/g/task-1", "baseRefName": "orch/f/integration"}']]]) == 2
assert log("merge") == "", log("merge")
assert go([[1, ["held"]]], [], []) == 1 and log("merge") == ""
run = lambda *a: subprocess.run(["git", "-C", str(clone), *a], check=True, capture_output=True)
run("worktree", "add", "-q", "--detach", str(S / "wt"))
assert go([FOUR], [[0, []]], [VIEW], sandbox=S / "wt") == 2 and log("org") == ""
run("worktree", "remove", "--force", str(S / "wt"))
(clone / "dirt.txt").write_text("x")
assert go([FOUR], [[0, []]], [VIEW]) == 2 and log("org") == "" and log("merge") == ""
(clone / "dirt.txt").unlink()
run("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "ahead")
assert go([FOUR], [[0, []]], [VIEW]) == 2 and log("org") == "" and log("merge") == ""
run("reset", "-q", "--hard", "HEAD~1")
assert line.drive(stub("org", [[0, []]]) + ["env"], stub("merge", []), stub("gh", []), clone, RAW, S / "t") == 0
env = json.load(open(S / "org.log.env"))
assert env["CLAUDE_CODE_OAUTH_TOKEN"] == "box" and env["FAKE_X"] == "1", env
assert all(env.get(k) for k in ("DOCKER_HOST", "DOCKER_CONTEXT", "DOCKER_CONFIG")), env
assert "GH_TOKEN" not in env and "GITHUB_TOKEN" not in env, env
assert os.path.isdir(env["GH_CONFIG_DIR"]) and not os.listdir(env["GH_CONFIG_DIR"]), env
PY
clean32 "$RT"; rm -f "$HOME/gh.nolabels" "$HOME/gh.remote"
fi
