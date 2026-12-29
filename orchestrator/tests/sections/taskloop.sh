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
  [ -z "${si32:-}" ] || python3 -c 'import json,sys; c=json.load(open(sys.argv[1])); c.setdefault("organize", {})["status_issue"]=int(sys.argv[2])
json.dump(c,open(sys.argv[1],"w"))' "$C.4" "$si32"
  [ -z "${ctl:-}" ] || python3 -c 'import json,sys; c=json.load(open(sys.argv[1])); c.setdefault("organize", {})["control_issue"]=int(sys.argv[2])
json.dump(c,open(sys.argv[1],"w"))' "$C.4" "$ctl"
  [ -z "${cap32:-}${day32:-}" ] || python3 -c 'import json,sys; c=json.load(open(sys.argv[1]))
for r in c["runners"].values(): r["cmd"] += ["--max-budget-usd", sys.argv[2] or "1"]
for k, v in (("day_usd", sys.argv[3]), ("more_usd", sys.argv[4])):
    if v: c.setdefault("organize", {})[k]=int(v)
json.dump(c,open(sys.argv[1],"w"))' "$C.4" "${cap32:-}" "${day32:-}" "${more_usd:-}"
  _p=$PATH; export PATH="$FB:$PATH" CLAUDE_CODE_OAUTH_TOKEN=tok-box-secret FAKE_DOCKER_LOG="$LOG"
  rc=0; out=$(runpy "$O/organize.py" --config "$C.4" --sandbox "$1" 2> "$S/err") || rc=$?; PATH=$_p; unset CLAUDE_CODE_OAUTH_TOKEN FAKE_DOCKER_LOG
  err=$(cat "$S/err"); last=$(printf '%s\n' "$out" | tail -n 1); kids=$(cat "$W"/journal/*.jsonl 2>/dev/null | grep -c '"event": "organize_task"' || true); }
body32() { jq15 comments '"".join(c["body"] for c in d if "obj='"$1"' key='"$2"' -->" in c["body"])' 2>/dev/null || true; }
pr32() { jq15 prs "[p['headRefName'] for p in d if p['number'] == $1][0]"; }
# merge32 <n>: the bar's merge, faked: orch/f/integration moves to PR n's head and the PR reads merged
merge32() { git --git-dir="$RT" update-ref refs/heads/orch/f/integration "refs/heads/$(pr32 "$1")"
  python3 -c 'import json,os,sys; f=os.environ["HOME"]+"/gh.prs"; d=json.load(open(f)); d[int(sys.argv[1])-1]["state"]="MERGED"
json.dump(d,open(f,"w"))' "$1"; }
# held32 <n> [label]: PR n made a draft labelled specter:escalated (v200's draft path for a held task); with "label", labelled only
#   and left ready (line.py's refuse(): the driver adds the label and never makes the PR a draft)
held32() { python3 -c 'import json,os,sys; f=os.environ["HOME"]+"/gh.prs"; d=json.load(open(f)); p=d[int(sys.argv[1])-1]
p["isDraft"]=sys.argv[2]!="label"; p["labels"]=[{"name":"specter:escalated"}]; json.dump(d,open(f,"w"))' "$1" "${2:-draft}"; }

# a: task 1 runs as one child at the integration tip and the run ends with exit 4 naming its PR, the last stdout line
clean32 "$RT"; org32 "$S/t" "$PT"
[ "$rc" = 4 ] && [ "$last" = "bar-merge: #1 feature=f" ] && [ "$kids" = 1 ] && [ "$(pr32 1)" = orch/f/task-1 ] \
  || fail "o32a: wanted task 1 run once and exit 4 naming PR #1 (rc=$rc kids=$kids): $out $err"
# b: that PR still open: exit 4 again, no child
org32 "$S/t" "$PT"
[ "$rc" = 4 ] && [ "$last" = "bar-merge: #1 feature=f" ] && [ "$kids" = 0 ] || fail "o32b: an open task PR wanted exit 4 and no child (rc=$rc kids=$kids): $out"
# a: after the merge the next invocation runs task 2, in a sandbox moved to the new integration tip (the merge put the integration
#    branch ahead of main, so the draft story PR (o33) opened first as #2 and task 2's PR is #3)
merge32 1; org32 "$S/t" "$PT"
[ "$rc" = 4 ] && [ "$last" = "bar-merge: #3 feature=f" ] && [ "$kids" = 1 ] && [ "$(pr32 3)" = orch/f/task-2 ] && [ "$(pr32 2)" = orch/f/integration ] \
  && [ "$(git -C "$S/t" rev-parse HEAD)" = "$(git --git-dir="$RT" rev-parse orch/f/integration)" ] \
  || fail "o32a: after the merge wanted task 2 at the integration tip (rc=$rc kids=$kids): $out $err"
# c: PR #3 (task 2's) labelled but not a draft, as the driver's refusal leaves it: task 2 is held, the bar never names #3, task 3 runs
held32 3 label; org32 "$S/t" "$PT"
[ "$rc" = 4 ] && [ "$last" = "bar-merge: #4 feature=f" ] && [ "$kids" = 1 ] && [ "$(pr32 4)" = orch/f/task-3 ] \
  || fail "o32c: a held task 2 wanted task 3 run (rc=$rc kids=$kids): $out $err"
# d: tasks 2 and 3 held: no child, one holds comment with each task's item and rung, exit 1 waiting: holds; a rerun edits it in place
held32 4; python3 "$F/seed.py" comments '{"issue":3,"body":"held\n\n- rung: inspection manager\n\n<!-- specter:bot obj=escalation task=f/2 run=r1 -->\n"}'
org32 "$S/t" "$PT"; org32 "$S/t" "$PT"; hc=$(body32 organize 100-holds)
[ "$rc" = 1 ] && [ "$last" = "waiting: holds" ] && [ "$kids" = 0 ] && [ "$(jq15 comments 'sum("key=100-holds -->" in c["body"] for c in d)')" = 1 ] \
  && printf '%s\n' "$hc" | grep -q 'task 2: .*/pull/3 (rung inspection manager)' && printf '%s\n' "$hc" | grep -q 'task 3: .*/pull/4 (rung unknown)' \
  || fail "o32d: two holds wanted one comment, exit 1 and no child (rc=$rc kids=$kids): $out / $hc"
# e: an unticked DECISION task waits: exit 0, one comment at rung board (a rerun edits it), no child
clean32 "$RD"; org32 "$S/d" "$PD"; org32 "$S/d" "$PD"
[ "$rc" = 0 ] && printf '%s\n' "$out" | grep -q 'waiting: decision task 1$' && [ "$kids" = 0 ] && body32 organize 100-decision | grep -q -- '^- rung: board' \
  && [ "$(jq15 comments 'sum("key=100-decision -->" in c["body"] for c in d)')" = 1 ] \
  || fail "o32e: a DECISION wanted one wait comment and no child (rc=$rc): $out"
# f: only the story-PR task open: no child, the close stage; with task 1 ticked on main itself there is no story PR to fill (o33), so
#    the story is held at the maintainer
clean32 "$RC"; org32 "$S/c" "$PC"
[ "$rc" = 1 ] && printf '%s\n' "$out" | grep -q '^story #100: stage close; ' && [ "$kids" = 0 ] && printf '%s\n' "$out" | grep -q 'no story PR' \
  || fail "o32f: wanted close and no child (rc=$rc): $out"
# g: [REQ-V500-04] journals of this feature at the budget (15.0 of the default 15 USD) make the story wait: exit 3, no child, no label, no
#    seat, one comment after three passes; a maintainer's specter:more-budget lets the next pass go on by itself
clean32 "$RT"; mkdir -p "$W/journal"; python3 "$F/seed.py" journal 20260101T000000-1 \
  '[{"event":"task_start"},{"event":"usage","total_cost_usd":10.5},{"event":"stopped","round":1}]'
python3 "$F/seed.py" journal 20260101T000000-2 '[{"event":"organize_stage","issue":100},{"event":"usage","total_cost_usd":4.5}]'
python3 "$F/seed.py" journal 20260101T000000-3 '[{"event":"task_start","feature":"other"},{"event":"usage","total_cost_usd":99}]'
keepj=1; org32 "$S/t" "$PT"; keepj=
[ "$rc" = 3 ] && [ "$kids" = 0 ] && body32 organize 100-budget | grep -q 'story budget: 15.00 of 15 USD spent' && [ -z "$(body32 organize 100)" ] \
  || fail "o32g: a spent budget wanted a wait, no hold and no child (rc=$rc kids=$kids): $out $(body32 organize 100)"
keepj=1; org32 "$S/t" "$PT"; org32 "$S/t" "$PT"; keepj=
[ "$rc" = 3 ] && [ "$(grep -c -- '^--- api -X POST repos/o/r/issues/100/comments' "$GL")" = 1 ] && ! grep -q 'issues/comments/.*PATCH\|-X PATCH' "$GL" \
  && ! grep -q -- '--add-label' "$GL" && [ "$(jq15 comments 'sum("key=100-budget -->" in c["body"] for c in d)')" = 1 ] \
  || fail "o32g: three waiting passes wanted one comment and no label (rc=$rc): $out $(grep '^---' "$GL")"
more32() { python3 "$F/seed.py" events 100 '[[{"event":"labeled","label":{"name":"specter:pick"},
  "created_at":"2026-01-02T00:00:00Z","actor":{"login":"nik","type":"User"}},
  {"event":"labeled","label":{"name":"specter:more-budget"},"created_at":"2026-01-03T00:00:00Z","actor":'"$1"'}]]'; }
more32 '{"login":"mallory","type":"User"}'; keepj=1; org32 "$S/t" "$PT"; keepj=
[ "$rc" = 3 ] && [ "$kids" = 0 ] || fail "o32g: another login's specter:more-budget wanted no budget (rc=$rc kids=$kids): $out"
more32 '{"login":"nik","type":"User"}'; keepj=1; org32 "$S/t" "$PT"; keepj=
[ "$rc" = 4 ] && [ "$kids" = 1 ] || fail "o32g: a maintainer's specter:more-budget wanted task 1 run (rc=$rc kids=$kids): $out $err"
# g: [REQ-V500-01] the budget is crossed inside the task: its second agent run never starts, the story waits with the comment. taskgen.py
#    reports no cost, so the planner's --max-budget-usd counts for it ([REQ-V500-02])
clean32 "$RT"; cap32=20; org32 "$S/t" "$PT"; cap32=
[ "$rc" = 3 ] && [ "$kids" = 1 ] && [ "$(cat "$W"/journal/*.jsonl | grep -c '"event": "dispatch"')" = 1 ] \
  && body32 organize 100-budget | grep -q 'story budget: 20.00 of 15 USD spent' && ! grep -q -- '--add-label' "$GL" \
  || fail "o32g: a budget crossed in the task wanted one agent run and the comment (rc=$rc kids=$kids): $out $err $(body32 organize 100-budget)"
more32 '{"login":"nik","type":"User"}'; keepj=1; cap32=1; more_usd=30; org32 "$S/t" "$PT"; keepj=; cap32=; more_usd=
[ "$rc" = 4 ] && [ "$kids" = 2 ] || fail "o32g: the stopped task wanted a fresh start once there is budget (rc=$rc kids=$kids): $out $err"
# g: [REQ-V500-03] the day's limit over another repository's journal waits too, and its comment asks for nothing
clean32 "$RT"; day32=2; org32 "$S/t" "$PT"; python3 "$F/seed.py" journal 20260101T000000-4 \
  '[{"event":"task_start","repo":"o/x","feature":"z"},{"event":"usage","total_cost_usd":2,"ts":"'"$(date -u +%Y-%m-%d)"'T00:00:00Z"}]'
rm -f "$HOME/gh.prs"; keepj=1; org32 "$S/t" "$PT"; keepj=; day32=
[ "$rc" = 3 ] && body32 organize 100-budget | grep -q 'day limit: .* of 2 USD spent on this host' && body32 organize 100-budget | grep -q 'goes on by itself' \
  || fail "o32g: a day limit wanted a wait with its comment (rc=$rc): $out $(body32 organize 100-budget)"
# g: [REQ-V500-08] specter:stop on the control issue: control.py ends the running organizer, its task and the hanging agent's box, exit 3;
#    the next pass starts nothing until a maintainer lifts it, and a STOP file made by hand stays
ctl32() { _p=$PATH; export PATH="$FB:$PATH"; crc=0; cout=$(runpy "$O/control.py" --config "$C.4" 2>&1) || crc=$?; PATH=$_p; }
stop32() { python3 "$F/seed.py" events 109 "$(python3 -c 'import json,sys
e = lambda k, at, who: {"event": k, "label": {"name": "specter:stop"}, "created_at": at, "actor": who}
off = [e("unlabeled", "2026-01-03T00:00:00Z", {"login": w, "type": "User"}) for w in sys.argv[1:]]
print(json.dumps([[e("labeled", "2026-01-02T00:00:00Z", None)] + off]))' "$@")"; }
clean32 "$RT"; ctl=109; rm -f "$LOG"; export FAKE_DOCKER_HANG=1; org32 "$S/t" "$PT" & bg=$!
i=0; while ! cat "$W"/journal/*.jsonl 2>/dev/null | grep -q '"event": "dispatch"' && [ "$i" -lt 600 ]; do sleep 0.1; i=$((i + 1)); done
ctl=; unset FAKE_DOCKER_HANG; ctl32
[ "$crc" = 0 ] && body32 control status | grep -qx -- '- state: running' || fail "o32g: control.py wanted a running line (rc=$crc): $cout"
stop32; ctl32; wait "$bg" || true
[ "$crc" = 3 ] && body32 control status | grep -q -- '^- state: stopped (the label specter:stop' && grep -qx -- '--- kill' "$LOG" \
  || fail "o32g: specter:stop wanted exit 3, the status and the box killed (rc=$crc): $cout $(body32 control status)"
i=0; while ps -A -o args | grep -v grep | grep -q "organize.py --config $C.4" && [ "$i" -lt 100 ]; do sleep 0.1; i=$((i + 1)); done
[ "$i" -lt 100 ] || fail "o32g: the organizer outlived specter:stop"
ctl=109; keepj=1; org32 "$S/t" "$PT"; [ "$rc" = 3 ] && [ "$kids" = 0 ] || fail "o32g: a stopped line wanted no child (rc=$rc kids=$kids): $out"
stop32 mallory; org32 "$S/t" "$PT"; [ "$rc" = 3 ] && [ "$kids" = 0 ] || fail "o32g: another login lifted the stop (rc=$rc): $out"
stop32 nik; touch "$W/STOP"; ctl32; [ "$crc" = 3 ] && [ -e "$W/STOP" ] || fail "o32g: the STOP file must stay and stop (rc=$crc): $cout"
rm -f "$W/STOP"; org32 "$S/t" "$PT"; ctl=; keepj=  # the ended run's journal is still there: its task starts afresh
[ "$rc" = 4 ] && [ "$kids" = 1 ] || fail "o32g: a maintainer's removal wanted task 1 run (rc=$rc kids=$kids): $out $err"
# j: [REQ-V255-12] a spec that fails spec_lint at the tip the child runs at: the child exits 2 naming the failed precondition, and
#    the story is held at board with that line
fx32 "$S/j" '- [ ] 1 do it — [REQ-F-99]\n'; clean32 "$RMT"; org32 "$S/j" "$PLAT"
[ "$rc" = 1 ] && [ "$kids" = 1 ] && body32 organize 100 | grep -q 'task 1 exited 2: task: preconditions failed: spec_lint exit 1: ' \
  && body32 organize 100 | grep -q -- '^- rung: board' \
  || fail "o32j: a spec_lint failure wanted a hold at board naming it (rc=$rc): $out $(body32 organize 100)"
# k: [REQ-V255-09] another run holds the sandbox lock: held at operations, no child, the sandbox not moved; a live organizer of the
#    sandbox (its organize lock) makes a second one exit 2 with nothing written
hold32() { python3 - "$O" "$1" "${2:-$S/t}" "$S/k.m" <<'PY' &
import os, sys, time
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from workspace import lock, repo_key
fd, why = lock(f"{sys.argv[2]}-{repo_key(Path(sys.argv[3]))}", "x")
assert fd is not None, why
open(sys.argv[4] + ".started", "w").close()
for _ in range(600):
    if os.path.exists(sys.argv[4] + ".go"):
        break
    time.sleep(0.1)
PY
  kp=$!; i=0; while [ ! -e "$S/k.m.started" ] && [ "$i" -lt 300 ]; do sleep 0.1; i=$((i + 1)); done; [ -e "$S/k.m.started" ] || fail "o32k: no lock holder"; }
free32() { touch "$S/k.m.go"; wait "$kp" || true; rm -f "$S/k.m.started" "$S/k.m.go"; }
clean32 "$RT"; at=$(git -C "$S/t" rev-parse HEAD); hold32 sandbox; org32 "$S/t" "$PT"; free32
[ "$rc" = 1 ] && [ "$kids" = 0 ] && body32 organize 100 | grep -q "another run holds the sandbox .*/o32/t (" \
  && body32 organize 100 | grep -q -- '^- rung: operations manager' && [ "$(git -C "$S/t" rev-parse HEAD)" = "$at" ] \
  || fail "o32k: a held sandbox lock wanted a hold at operations, no child (rc=$rc kids=$kids): $out $(body32 organize 100)"
clean32 "$RT"; hold32 organize; org32 "$S/t" "$PT"; free32
[ "$rc" = 2 ] && [ "$kids" = 0 ] && printf '%s\n' "$err" | grep -q "^organize: another run holds the organizer of .*/o32/t (" \
  && ! grep -qE -- '^--- (api -X (POST|PATCH)|issue (create|edit)|pr create)' "$GL" \
  || fail "o32k: a held organize lock wanted exit 2 and no write (rc=$rc): $err"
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
    issue, repo = None, "o/r"  # story_journals reads the platform repo (v260 task 3 fix)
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
    def prs(self, *a): return []  # v490: no task PR merged into the integration branch
class Journal:
    def __init__(self): self.root = root
    def write(self, *a, **k): pass
class Story:
    n, m = 100, {"feature": "f"}
class Line(organize.Organizer):
    def tip(self, s, f): return "HEAD", "0" * 40, TASKS
    def task_prs(self, f): return {}
    def move(self, s, ref, sha): pass
    def child(self, s, f, n, batch=None):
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
  python3 - "$O/../tests/live/factory" "$S" "$RT" <<'PY' || fail "o32i: drive (above)"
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
cfg = S / "cfg.json"  # a queue in the config: merge_bar gets it as --config, not --skip-track
RQ = {**RAW, "queue": {"owner": "o", "project": 1}}
line.drive(stub("org", [FOUR, [0, []]]), stub("merge", [[0, []]]), stub("gh", [VIEW]), clone, RQ, S / "t", config=cfg)
assert log("merge") == f"{os.path.realpath(clone)} 5 --repo o/r --config {cfg}\n", log("merge")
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
# l: (v260 REQ-V260-08, -09) story end at stage review in sandbox c: two ended runs of this story (A32: task 1, its worktree in its
#    work dir; B32: an organizer run), a live one (L32: this shell's pid) and another feature's ended run (X32). A32's and B32's
#    containers, A32's network and both work dirs go, L32's and X32's stay, every journal stays, local orch/f/* but integration
#    goes; one digest comment on the card (four sections, counts, the ask), the marker's cleaned names the tip; a second run
#    removes and posts nothing. status_issue set: the comment goes there. A held sandbox lock keeps the branches. A failing
#    track.py: the cleanup part and one failed line. Wrappers in front of the fakes list the containers and networks and answer
#    track.py's REST reads (`gh api repos/...`, never -X: the platform's own calls all pass -X).
end32() { clean32 "$RC"; dead=$(sh -c 'echo $$'); A32=20260101T000001-$dead; B32=20260101T000002-$dead; L32=20260101T000003-$$
  X32=20260101T000004-$dead; python3 "$F/seed.py" pr '{"headRefName":"orch/f/integration","headRefOid":"x","body":"s\n\n<!-- specter:story-filled -->\n"}'
  python3 -c 'import json,os; f=os.environ["HOME"]+"/gh.comments"; d=json.load(open(f))
for c in d: c["body"]=c["body"].replace("- feature: f\n","- feature: f\n- story_pr: 1\n")
json.dump(d,open(f,"w"))'
  python3 "$F/seed.py" journal "$A32" '[{"event":"task_start","n":1}]'; python3 "$F/seed.py" journal "$B32" '[{"event":"organize_stage","issue":100}]'
  python3 "$F/seed.py" journal "$L32" '[{"event":"task_start","n":3}]'; python3 "$F/seed.py" journal "$X32" '[{"event":"task_start","feature":"other"}]'
  git -C "$S/c" worktree prune; git -C "$S/c" for-each-ref --format='%(refname)' refs/heads/orch | while read -r r; do git -C "$S/c" update-ref -d "$r"; done
  for r in "$A32" "$B32" "$L32" "$X32"; do mkdir -p "$W/work/$r"; done; git -C "$S/c" worktree add -q -b orch/f/task-1 "$W/work/$A32/task"
  git -C "$S/c" branch orch/f/task-2; git -C "$S/c" branch orch/f/integration; rm -f "$LOG"
  printf 'specter-%s-builder-1\nspecter-%s-planner-1\nspecter-%s-builder-1\nspecter-%s-builder-1\nunrelated\n' "$A32" "$B32" "$L32" "$X32" > "$S/ps"
  printf 'specter-%s-net\nspecter-%s-net\nbridge\n' "$A32" "$L32" > "$S/nets"; }
wrap32() { mv "$FB/docker" "$FB/docker.ok"; mv "$FB/gh" "$FB/gh.ok"
  printf '#!/bin/sh\ncase "$1 $2" in "ps -a") cat "%s/ps";; "network ls") cat "%s/nets";; *) exec "%s/docker.ok" "$@";; esac\n' "$S" "$S" "$FB" > "$FB/docker"
  printf '#!/bin/sh\ncase "$1 $2" in "api repos/o/r/"*) [ ! -e "%s/trackfail" ] || exit 1; echo "[]";; *) exec "%s/gh.ok" "$@";; esac\n' "$S" "$FB" > "$FB/gh"
  chmod +x "$FB/docker" "$FB/gh"; }
on100() { jq15 comments 'sum(c["issue"] == '"$1"' and "key=100-digest -->" in c["body"] for c in d)'; }
wrap32; end32; keepj=1; org32 "$S/c" "$PC"; keepj=; d32=$(body32 organize 100-digest); tip=$(git --git-dir="$RC" rev-parse main)
[ "$rc" = 0 ] && printf '%s\n' "$out" | grep -q '^story #100: stage review; ' \
  && [ "$(grep -x 'specter-20260101T.*' "$LOG" | LC_ALL=C sort | tr '\n' ' ')" = "specter-$A32-builder-1 specter-$A32-net specter-$B32-planner-1 " ] \
  && [ ! -e "$W/work/$A32" ] && [ ! -e "$W/work/$B32" ] && [ -d "$W/work/$L32" ] && [ -d "$W/work/$X32" ] \
  && [ "$(ls "$W/journal" | grep -c '^20260101T00000[1-4]-')" = 4 ] \
  && [ "$(git -C "$S/c" branch --list 'orch/f/*' --format='%(refname:short)')" = orch/f/integration ] \
  || fail "o32l: story end wanted the ended runs' things gone, the live run's and X32's kept (rc=$rc): $out $err $(cat "$LOG")"
for w32 in 'Merged since' 'In flight' 'Waiting on you' 'Milestones' '- removed: 2 containers, 1 networks, 0 volumes, 2 work dirs, 2 local branches'; do
  printf '%s\n' "$d32" | grep -qF -- "$w32" || fail "o32l: the digest wanted '$w32': $d32"; done
printf '%s\n' "$d32" | grep -q '^- next: final review of #1; command: ' && body32 story 100 | grep -qx -- "- cleaned: $tip" && [ "$(on100 100)" = 1 ] \
  || fail "o32l: wanted one digest on the card with the ask, and the marker's cleaned: $d32 / $(body32 story 100)"
rm -f "$LOG" "$GL"; keepj=1; org32 "$S/c" "$PC"; keepj=
[ "$rc" = 0 ] && ! grep -qxE -- '--- (rm|network)' "$LOG" && ! grep -qE -- '^--- api -X (POST|PATCH)' "$GL" \
  || fail "o32l: a second run wanted no removal and no post (rc=$rc): $out $(cat "$LOG")"
end32; si32=101; keepj=1; org32 "$S/c" "$PC"; keepj=; si32=
[ "$rc" = 0 ] && [ "$(on100 101)" = 1 ] && [ "$(on100 100)" = 0 ] || fail "o32l: status_issue 101 wanted the digest there, not on the card (rc=$rc): $out $err"
end32; hold32 sandbox "$S/c"; keepj=1; org32 "$S/c" "$PC"; keepj=; free32
[ "$rc" = 0 ] && [ -n "$(git -C "$S/c" branch --list orch/f/task-2)" ] \
  && body32 organize 100-digest | grep -q -- '^- kept: local branches and worktree registrations, another run holds the sandbox ' \
  || fail "o32l: a held sandbox lock wanted the branches kept and named (rc=$rc): $out $(body32 organize 100-digest)"
end32; touch "$S/trackfail"; keepj=1; org32 "$S/c" "$PC"; keepj=; rm -f "$S/trackfail"; d32=$(body32 organize 100-digest)
[ "$rc" = 0 ] && printf '%s\n' "$d32" | grep -q '^- removed: 2 containers' && printf '%s\n' "$d32" | grep -q '^- the digest failed' \
  && ! printf '%s\n' "$d32" | grep -q 'Merged since' || fail "o32l: a failing track.py wanted the cleanup part and one failed line (rc=$rc): $d32"
mv -f "$FB/docker.ok" "$FB/docker"; mv -f "$FB/gh.ok" "$FB/gh"
# m: (v260 REQ-V260-07) the tip gated at its exact head at close, in sandbox c, the fake docker running the default tip's gates.py on
#    the export: a green tip posts one gates comment on the story PR keyed by the tip, its block naming it, then the fill; the same
#    tip again runs no gate container and posts nothing; a red tip posts its block and holds at the build manager, nothing filled;
#    a tip that conflicts with main posts one rebase line on the story PR (no gates comment) and holds at the build manager, no gate run.
tip32() { clean32 "$RC"; python3 "$F/seed.py" pr '{"headRefName":"orch/f/integration","headRefOid":"x","body":"s\n"}'
  python3 -c 'import json,os; f=os.environ["HOME"]+"/gh.comments"; d=json.load(open(f))
for c in d: c["body"]=c["body"].replace("- feature: f\n","- feature: f\n- story_pr: 1\n")
json.dump(d,open(f,"w"))'
  m32=$(git --git-dir="$RC" rev-parse main); git -C "$S/c" checkout -q --detach "$m32"; printf '%s\n' "$1" > "$S/c/scripts/check.sh"
  git -C "$S/c" -c user.name=t -c user.email=t@t commit -qam "tip: $1"; git -C "$S/c" push -qf "$RC" HEAD:refs/heads/orch/f/integration
  tip=$(git -C "$S/c" rev-parse HEAD); git -C "$S/c" checkout -q --detach "$m32"; rm -f "$LOG"; }
gates32() { jq15 comments 'sum(c["issue"] == 1 and "obj=gates tip='"$1"' rc='"$2"' -->" in c["body"] for c in d)'; }
runs32() { grep -c -- '^--- run$' "$LOG" 2>/dev/null || true; }
filled32() { jq15 prs 'd[0]["body"]' | grep -qF 'specter:story-filled'; }
tip32 'exit 0'; org32 "$S/c" "$PC"; t32=$tip; g32=$(jq15 comments '"".join(c["body"] for c in d if "obj=gates tip='"$t32"' rc=0" in c["body"])')
[ "$rc" = 0 ] && [ "$last" = "waiting: final review" ] && [ "$(gates32 "$t32" 0)" = 1 ] && [ "$(runs32)" = 1 ] && filled32 \
  && printf '%s\n' "$g32" | grep -qF "Gates at the story tip $t32: green" && printf '%s\n' "$g32" | grep -qxF -- "- commit: $(printf %.7s "$t32")" \
  || fail "o32m: a green tip wanted one gates comment whose block names it, then the fill (rc=$rc runs=$(runs32)): $out $err"
python3 -c 'import json,os; f=os.environ["HOME"]+"/gh.prs"; d=json.load(open(f)); d[0]["body"]="s\n"; json.dump(d,open(f,"w"))'
rm -f "$LOG"; org32 "$S/c" "$PC"
[ "$rc" = 0 ] && [ "$(runs32)" = 0 ] && [ "$(gates32 "$t32" 0)" = 1 ] && filled32 \
  || fail "o32m: the same tip again wanted no gate run and no second comment (rc=$rc runs=$(runs32)): $out $err"
tip32 'exit 1'; org32 "$S/c" "$PC"
[ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF '(rung build manager)' && [ "$(gates32 "$tip" 1)" = 1 ] && [ "$(gates32 "$tip" 0)" = 0 ] \
  && [ "$(runs32)" = 1 ] && ! filled32 && ! grep -q -- '^--- pr edit' "$GL" \
  || fail "o32m: a red tip wanted its block posted, a hold at the build manager and no fill (rc=$rc runs=$(runs32)): $out $err"
tip32 'echo tip'; printf 'echo main\n' > "$S/c/scripts/check.sh"; git -C "$S/c" -c user.name=t -c user.email=t@t commit -qam "main moved"
git -C "$S/c" push -q "$RC" HEAD:refs/heads/main; git -C "$S/c" checkout -q --detach "$m32"; org32 "$S/c" "$PC"
[ "$rc" = 1 ] && printf '%s\n' "$out" | grep -qF 'next: rebase orch/f/integration onto the default branch' \
  && printf '%s\n' "$out" | grep -qF '(rung build manager)' && [ "$(runs32)" = 0 ] && [ "$(jq15 comments 'sum("obj=gates " in c["body"] for c in d)')" = 0 ] \
  && [ "$(jq15 comments 'sum(c["issue"] == 1 and "obj=gates-conflict tip='"$tip"' -->" in c["body"] for c in d)')" = 1 ] \
  || fail "o32m: a conflicting tip wanted one rebase line on the story PR, a hold and no gate run (rc=$rc runs=$(runs32)): $out $err"
git --git-dir="$RC" update-ref refs/heads/main "$m32"
clean32 "$RT"; rm -f "$HOME/gh.nolabels" "$HOME/gh.remote"
fi
