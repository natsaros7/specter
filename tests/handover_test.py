"""handover.py's cases (v250 design.md "The handover"), run by G3 section 33c: a temporary clone with a bare origin and a
fake gh holding the PR body in a file. One `ok <name>` or `FAIL <name>: <why>` line per case; exit 1 if any fails."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "kit/scripts/handover.py"
TMP = tempfile.TemporaryDirectory()
T = Path(TMP.name)
failed = []
OPEN, CLOSE = "<!-- pr_body:fill -->", "<!-- /pr_body:fill -->"
BODY = """**In one line:** a task is handed over in one command.

- **For you:** the body passes the check the first time.

| Area | Before | After |
|---|---|---|
| handover | by hand | one command |

**See it in action:** run `handover.py` and read its last line.

**Not in this PR:** the gates.

### Evidence
- the run log
%s
%s
%s
"""
TASKS = "# Tasks\n\n- [ ] 1 **First.** do it\n- [ ] 2 **Second.** do it too\n"
FAKE_GH = """#!%s
import json, os, sys
a = sys.argv[1:]
data = sys.stdin.read() if "--input" in a else ""
open(os.environ["GH_LOG"], "a").write(json.dumps([a, data]) + "\\n")
f = os.environ["GH_BODY"]
if "PATCH" in a:
    open(f, "w").write(json.loads(data)["body"])
sha = os.environ.get("GH_SHA") or __import__("subprocess").check_output(["git", "rev-parse", "HEAD"], text=True).strip()
repo = None if os.environ.get("GH_REPO") == "null" else {"full_name": os.environ.get("GH_REPO", "o/r")}
print(json.dumps({"state": "open", "merged": False, "draft": False, "base": {"ref": "main"}, "body": open(f).read(),
                  "head": {"sha": sha, "ref": os.environ.get("GH_REF", "task"), "repo": repo}, "number": 7}))
""" % sys.executable


def sh(*cmd, cwd=None, env=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=dict(os.environ, **(env or {})), timeout=60)
    return r.returncode, r.stdout + r.stderr


class Fix:
    """One clone `work` on branch `task` with upstream, a bare `origin.git`, a gh on PATH; body in `body.md`."""
    def __init__(self, name, body=None, tasks=TASKS, upstream=True):
        self.d = T / name
        self.d.mkdir()
        self.origin, self.work = self.d / "origin.git", self.d / "work"
        sh("git", "init", "-q", "--bare", "-b", "main", str(self.origin))
        sh("git", "clone", "-q", str(self.origin), str(self.work))
        # the remote reads as a GitHub URL, as it does in a real clone; insteadOf sends the traffic to the bare repo
        sh("git", "config", "remote.origin.url", "git@github.com:o/r.git", cwd=self.work)
        sh("git", "config", "url.%s.insteadOf" % self.origin, "git@github.com:o/r.git", cwd=self.work)
        for k, v in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false")):
            sh("git", "config", k, v, cwd=self.work)
        feat = self.work / ".specs/features/f"
        feat.mkdir(parents=True)
        (feat / "tasks.md").write_text(tasks)
        (self.work / "a.py").write_text("x = 1\n")
        sh("git", "add", "-A", cwd=self.work)
        sh("git", "commit", "-qm", "init", cwd=self.work)
        sh("git", "push", "-q", "origin", "main", cwd=self.work)
        sh("git", "checkout", "-qb", "task", cwd=self.work)
        if upstream:
            sh("git", "push", "-qu", "origin", "task", cwd=self.work)
        bd = self.d / "bin"
        bd.mkdir()
        (bd / "gh").write_text(FAKE_GH)
        (bd / "gh").chmod(0o755)
        (self.d / "body.md").write_text(BODY % ("", OPEN, CLOSE) if body is None else body)
        self.log = self.d / "gh.log"
        self.log.write_text("")
        shots = self.d / "shots"
        shots.mkdir()
        self.shots = shots

    def run(self, task="f/1", shots=True, extra=None, shots_dir=None):
        env = {**(extra or {}), "PATH": "%s:%s" % (self.d / "bin", os.environ["PATH"]), "GH_LOG": str(self.log), "GH_BODY": str(self.d / "body.md"),
               "PYTHONDONTWRITEBYTECODE": "1"}
        cmd = [sys.executable, "-I", str(SCRIPT), "--pr", "7", "--repo", "o/r", "--task", task]
        return sh(*cmd, *(["--shots", str(shots_dir or self.shots)] if shots else []), cwd=self.work, env=env)

    def body(self):
        return (self.d / "body.md").read_text()

    def patches(self):
        return sum('"PATCH"' in l for l in self.log.read_text().splitlines())

    def remote(self, *a):
        return sh("git", "--git-dir", str(self.origin), *a)[1].strip()


def case(name, fn):
    try:
        why = fn()
    except Exception as e:
        why = "%s: %s" % (type(e).__name__, e)
    if why:
        failed.append(name)
    print(("FAIL %s: %s" % (name, why)) if why else ("ok " + name), flush=True)


def tick_once():
    f = Fix("tick")
    rc, out = f.run()
    n = f.remote("rev-list", "--count", "task")
    if rc != 0 or "handover: ready at " not in out or n != "2":
        return "rc %s, %s commits on the remote: %s" % (rc, n, out)
    if "- [x] 1 " not in f.remote("show", "task:.specs/features/f/tasks.md") or "[x] 2" in f.remote("show", "task:.specs/features/f/tasks.md"):
        return "the remote tasks.md is not ticked on task 1 only"
    if f.remote("log", "-1", "--format=%s", "task") != "docs(specs): tick f task 1":
        return "commit subject: " + f.remote("log", "-1", "--format=%s", "task")
    rc, out = f.run()
    if rc != 0 or f.remote("rev-list", "--count", "task") != "2":
        return "a second run: rc %s, %s commits: %s" % (rc, f.remote("rev-list", "--count", "task"), out)


def evidence_fork():
    f = Fix("evfork")
    bare = f.d / "fork.git"
    sh("git", "init", "-q", "--bare", "-b", "main", str(bare))
    sh("git", "remote", "add", "fork", "git@github.com:f/r.git", cwd=f.work)
    sh("git", "config", "url.%s.insteadOf" % bare, "git@github.com:f/r.git", cwd=f.work)
    sh("git", "push", "-qu", "fork", "task", cwd=f.work)
    (f.shots / "run.png").write_bytes(b"PNG fork")
    rc, out = f.run(extra={"GH_REPO": "f/r"})
    head = lambda *a: sh("git", "--git-dir", str(bare), *a)[1].strip()
    if rc != 0 or head("show", "evidence:7/run.png") != "PNG fork" or "evidence" in f.remote("branch"):
        return "rc %s, fork has %r, origin branches %r: %s" % (rc, head("branch"), f.remote("branch"), out)
    if "github.com/f/r/blob/evidence/7/run.png?raw=true" not in f.body() or "/o/r/blob/evidence" in f.body():
        return "the link does not name the head repo: " + f.body()


def evidence():
    f = Fix("ev")
    (f.shots / "run.png").write_bytes(b"PNG one")
    (f.shots / "notes.txt").write_text("not an image")
    rc, out = f.run()
    link = "![run.png](https://github.com/o/r/blob/evidence/7/run.png?raw=true)"
    if rc != 0 or f.remote("show", "evidence:7/run.png") != "PNG one" or f.remote("ls-tree", "-r", "--name-only", "evidence") != "7/run.png":
        return "rc %s, evidence tree %r: %s" % (rc, f.remote("ls-tree", "-r", "--name-only", "evidence"), out)
    rc, out = f.run()
    c2 = f.remote("rev-list", "--count", "evidence")
    if rc != 0 or f.body().count(link) != 1 or f.patches() != 1 or c2 != "1":
        return "second run: rc %s, link x%d, %d PATCH, %s evidence commits: %s" % (rc, f.body().count(link), f.patches(), c2, out)


def no_heading():
    f = Fix("nohead", body=BODY.split("### Evidence")[0] + OPEN + "\n" + CLOSE + "\n")
    (f.shots / "a.gif").write_bytes(b"GIF89a")
    rc, out = f.run()
    b = f.body()
    if rc != 0 or b.index("### Evidence") > b.index(OPEN) or b.count("](https://github.com/o/r/blob/evidence/7/a.gif?raw=true)") != 1:
        return "rc %s, body %r: %s" % (rc, b, out)


def missing_part():
    f = Fix("part", body=(BODY % ("", OPEN, CLOSE)).replace("**In one line:**", "**Oops:**"))
    rc, out = f.run()
    if rc != 1 or "In one line" not in out or "ready at" in out:
        return "rc %s: %s" % (rc, out)


def dirty():
    f = Fix("dirty")
    (f.work / "a.py").write_text("x = 2\n")
    before = f.remote("rev-parse", "task")
    rc, out = f.run()
    if rc != 2 or f.remote("rev-parse", "task") != before or sh("git", "rev-list", "--count", "HEAD", cwd=f.work)[1].strip() != "1" \
            or f.patches() or "evidence" in f.remote("branch"):
        return "rc %s, push, commit, PATCH or evidence branch happened: %s" % (rc, out)


def already_ticked():
    f = Fix("done", tasks=TASKS.replace("[ ] 1", "[x] 1"))
    rc, out = f.run()
    if rc != 0 or sh("git", "rev-list", "--count", "HEAD", cwd=f.work)[1].strip() != "1":
        return "rc %s: %s" % (rc, out)


def bad_task_line():
    f = Fix("noline", tasks=TASKS)
    rc, out = f.run(task="f/9")
    if rc != 2:
        return "an absent task 9: rc %s: %s" % (rc, out)
    f = Fix("noup", upstream=False)
    rc, out = f.run()
    if rc != 2 or "git push -u origin task" not in out or "[x]" in (f.work / ".specs/features/f/tasks.md").read_text():
        return "no upstream: rc %s: %s" % (rc, out)


def rejected_push():
    f = Fix("race")
    (f.shots / "run.png").write_bytes(b"PNG race")
    hook, count = f.origin / "hooks/pre-receive", f.d / "tries"
    # the remote refuses the first N pushes to evidence (N in the file `limit`), as a rival push would, and counts them
    hook.write_text('#!/bin/sh\nwhile read o n r; do [ "$r" = refs/heads/evidence ] || continue; echo x >> %s\n'
                    '[ "$(wc -l < %s)" -le "$(cat %s)" ] && exit 1; done\nexit 0\n' % (count, count, f.d / "limit"))
    hook.chmod(0o755)
    (f.d / "limit").write_text("1")
    rc, out = f.run()
    if rc != 0 or len(count.read_text().split()) != 2 or f.remote("ls-tree", "-r", "--name-only", "evidence") != "7/run.png":
        return "one rejection: rc %s, %s pushes: %s" % (rc, count.read_text().split(), out)
    f = Fix("race2")
    (f.shots / "run.png").write_bytes(b"PNG race")
    (f.d / "limit").write_text("9")
    hook, count = f.origin / "hooks/pre-receive", f.d / "tries"
    hook.write_text('#!/bin/sh\nwhile read o n r; do [ "$r" = refs/heads/evidence ] && { echo x >> %s; exit 1; }; done\nexit 0\n' % count)
    hook.chmod(0o755)
    rc, out = f.run()
    if rc != 2 or len(count.read_text().split()) != 2 or f.patches():
        return "two rejections: rc %s, %s pushes, %d PATCH: %s" % (rc, count.read_text().split(), f.patches(), out)


def other_branch_pushed():
    f = Fix("matching")
    sh("git", "config", "push.default", "matching", cwd=f.work)
    sh("git", "checkout", "-q", "main", cwd=f.work)
    (f.work / "w.txt").write_text("wip")
    sh("git", "add", "-A", cwd=f.work)
    sh("git", "commit", "-qm", "local wip on main", cwd=f.work)
    sh("git", "checkout", "-q", "task", cwd=f.work)
    before = f.remote("rev-parse", "main")
    rc, out = f.run()
    if rc != 0 or f.remote("rev-parse", "main") != before:
        return "rc %s, origin/main moved: %s" % (rc, out)


def wrong_pr():
    f = Fix("wrongpr")
    rc, out = f.run(extra={"GH_REF": "other-branch"})
    if rc != 2 or f.remote("rev-list", "--count", "task") != "1" or f.patches():
        return "a branch that is not the PR's: rc %s: %s" % (rc, out)
    f = Fix("stale")
    rc, out = f.run(extra={"GH_SHA": "b" * 40})
    if rc != 2 or "ready" in out:
        return "a PR head that is not local HEAD: rc %s: %s" % (rc, out)


def wrong_repo():
    for name, extra, setup in (("fork", {"GH_REPO": "someone/r"}, None), ("deleted", {"GH_REPO": "null"}, None),
                               ("dot", {}, ("git", "config", "branch.task.remote", "."))):
        f = Fix("repo-" + name)
        if setup:
            sh(*setup, cwd=f.work)
        rc, out = f.run(extra=extra)
        local = sh("git", "rev-list", "--count", "HEAD", cwd=f.work)[1].strip()
        if rc != 2 or f.remote("rev-list", "--count", "task") != "1" or local != "1" or f.patches() or "evidence" in f.remote("branch"):
            return "%s: rc %s, something was written: %s" % (name, rc, out)
    f = Fix("detached")
    sh("git", "checkout", "-q", "--detach", cwd=f.work)
    rc, out = f.run()
    if rc != 2 or "check out" not in out or "push -u origin HEAD" in out:
        return "detached HEAD hint: rc %s: %s" % (rc, out)


def symlink_shot():
    f = Fix("link")
    secret = f.d / "secret.txt"
    secret.write_text("private")
    (f.shots / "x.png").symlink_to(secret)
    rc, out = f.run()
    if rc != 2 or "evidence" in f.remote("branch") or f.remote("rev-list", "--count", "task") != "1":
        return "rc %s, a symlink was not refused before any push: %s" % (rc, out)


def hook_refuses():
    f = Fix("hook")
    (f.shots / "run.png").write_bytes(b"PNG hook")
    hook = f.work / ".git/hooks/pre-push"
    hook.write_text('#!/bin/sh\nwhile read lr ls rr rs; do [ "$rr" = refs/heads/evidence ] && exit 1; done\nexit 0\n')
    hook.chmod(0o755)
    rc, out = f.run()
    if rc != 0 or f.remote("ls-tree", "-r", "--name-only", "evidence") != "7/run.png":
        return "evidence push under a refusing pre-push hook: rc %s: %s" % (rc, out)


def bad_args_write_nothing():
    f = Fix("noshots")
    rc, out = f.run(shots_dir=f.d / "absent")
    if rc != 2 or f.remote("rev-list", "--count", "task") != "1" or sh("git", "rev-list", "--count", "HEAD", cwd=f.work)[1].strip() != "1":
        return "a missing --shots dir: rc %s: %s" % (rc, out)
    f = Fix("indent", tasks="# Tasks\n\n    - [ ] 1 **Nested.** do it\n")
    rc, out = f.run()
    if rc != 0 or "[x] 1" not in f.remote("show", "task:.specs/features/f/tasks.md"):
        return "an indented task line: rc %s: %s" % (rc, out)


def red_hygiene():
    f = Fix("hyg")
    (f.work / "long.py").write_text("x = '%s'\n" % ("y" * 200))
    sh("git", "add", "-A", cwd=f.work)
    sh("git", "commit", "-qm", "long", cwd=f.work)
    rc, out = f.run()
    if rc != 1 or "hygiene" not in out or "ready" in out:
        return "a red hygiene run: rc %s: %s" % (rc, out)


case("the tick lands as one commit on the remote; a second run makes none", tick_once)
case("evidence goes to the upstream remote and links the head repo (REQ-V255-04)", evidence_fork)
case("a shot lands on evidence at <pr>/<name>; its link is written exactly once over two runs", evidence)
case("a missing Evidence heading is added above the opening fill marker", no_heading)
case("a body without In one line exits 1 naming it", missing_part)
case("a dirty tree exits 2 with no commit, push, PATCH or evidence", dirty)
case("a task line already ticked makes no commit", already_ticked)
case("an absent task line or no upstream exits 2", bad_task_line)
case("a rejected evidence push retries once, then exits 2", rejected_push)
case("a push never carries another branch, whatever push.default says", other_branch_pushed)
case("a branch that is not the PR's, or a PR head that is not HEAD, exits 2", wrong_pr)
case("a fork, a deleted fork or an upstream of . exits 2 with nothing written; a detached HEAD says to check out", wrong_repo)
case("a symlinked shot exits 2 before anything is pushed", symlink_shot)
case("the evidence push skips the pre-push hook", hook_refuses)
case("a missing --shots dir exits 2 with nothing written; an indented task line is ticked", bad_args_write_nothing)
case("a red hygiene run exits 1 before the body is judged", red_hygiene)
sys.exit(1 if failed else 0)
