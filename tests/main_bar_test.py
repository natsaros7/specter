"""main_bar.py's cases (v430 REQ-V430-11 to -13), run by G3 section 33d. One `ok <name>` or `FAIL <name>: <why>` line per
case; exit 1 if any fails. Stdlib only. Each case builds a bare origin, a seed clone that plays the other people pushing
to main, and a clone of the base that runs the bar; a fake gh on PATH answers from a state file and the origin's refs.
The Gates table has one row, `sh gate.sh`: it counts its runs, fails when FAIL_GATE is set, and with MOVE set it pushes
a commit to main during its first MOVES runs, so main moves between a gate run and the merge line."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
BAR = ROOT / "kit/scripts/main_bar.py"
failed = []

BODY = """**In one line:** the bar into main runs in one command.

- **For you:** one command gates the merge and prints the merge line.

| Area | Before | After |
|---|---|---|
| The bar | five hand steps | one command |

**See it in action:**

![the bar run](https://example.com/run.png)

**Not in this PR:** nothing else.
"""
GATE = """unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
echo run >> "$RUNS"
[ -z "${FAIL_GATE:-}" ] || exit 1
[ -n "${MOVE:-}" ] || exit 0
n=$(wc -l < "$RUNS")
[ "$n" -le "${MOVES:-1}" ] || exit 0
git -C "$SEED" checkout -q main && echo "move $n" >> "$SEED/m.txt" && git -C "$SEED" commit -qam "move $n" && git -C "$SEED" push -q origin main
"""
FAKE_GH = """#!%s
import json, os, subprocess, sys
st = os.environ["GH_STATE"]
s = json.load(open(st))
a = sys.argv[1:]
open(os.environ["GH_LOG"], "a").write(json.dumps(a) + "\\n")
def sha(ref):
    return subprocess.run(["git", "-C", os.environ["GH_ORIGIN"], "rev-parse", "refs/heads/" + ref],
                          capture_output=True, text=True).stdout.strip()
if a[:1] == ["api"] and "PATCH" in a:
    s["body"] = json.loads(sys.stdin.read())["body"]
    json.dump(s, open(st, "w"))
    if os.environ.get("MOVE_ON_PATCH") and not os.path.exists(st + ".moved"):  # main moves while the body is written
        open(st + ".moved", "w").close()
        seed = os.environ["SEED"]
        for c in (["checkout", "-q", "main"], ["commit", "-q", "--allow-empty", "-m", "moves on patch"], ["push", "-q", "origin", "main"]):
            subprocess.run(["git", "-C", seed] + c, check=True, capture_output=True)
    print(json.dumps({"body": s["body"]}))
elif a[:1] == ["api"]:
    print(json.dumps({"state": s["state"], "merged": False, "draft": False, "base": {"ref": "main"},
                      "head": {"ref": "feat", "sha": sha("feat"), "repo": {"full_name": s["repo"]}}, "body": s["body"]}))
elif a[:2] == ["pr", "view"]:
    print(json.dumps({"body": s["body"], "headRefOid": sha("feat"), "baseRefName": "main", "baseRefOid": sha("main")}))
else:
    sys.exit("fake gh: no reply for " + " ".join(a))
"""


def sh(*cmd, cwd=None, env=None, ok=True):
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    if ok and r.returncode:
        raise RuntimeError("%s: rc %d: %s" % (" ".join(cmd), r.returncode, r.stderr.strip()))
    return r.stdout.strip()


class Fixture:
    """origin.git; seed (pushes main and feat); clone (the base clone the bar runs in); a fake gh; the PR's state file."""

    def __init__(self, conflict=False, state="open", repo="o/r"):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.t, self.origin, self.seed, self.clone = t, t / "origin.git", t / "seed", t / "clone"
        self.env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                        GIT_COMMITTER_EMAIL="t@t", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null",
                        PATH="%s:%s" % (t / "bin", os.environ["PATH"]), GH_STATE=str(t / "pr.json"),
                        GH_LOG=str(t / "gh.log"), GH_ORIGIN=str(t / "origin.git"), RUNS=str(t / "runs"),
                        SEED=str(t / "seed"), PYTHONDONTWRITEBYTECODE="1")
        for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "MOVE", "MOVES", "FAIL_GATE"):
            self.env.pop(k, None)
        g = lambda *a, cwd=None: sh("git", *a, cwd=cwd, env=self.env)
        g("init", "-q", "--bare", "-b", "main", str(self.origin))
        g("clone", "-q", str(self.origin), str(self.seed))
        (self.seed / ".specs/steering").mkdir(parents=True)
        (self.seed / ".specs/steering/spec-rules.md").write_text("| # | Gate | Command |\n|---|---|---|\n| G1 | Test | `sh gate.sh` |\n")
        (self.seed / "gate.sh").write_text(GATE)
        (self.seed / "a.txt").write_text("a\n")
        (self.seed / "m.txt").write_text("m\n")
        g("add", "-A", cwd=self.seed)
        g("commit", "-qm", "base", cwd=self.seed)
        g("push", "-q", "origin", "main", cwd=self.seed)
        g("checkout", "-qb", "feat", cwd=self.seed)
        (self.seed / "a.txt").write_text("a2\n")
        g("commit", "-qam", "feat", cwd=self.seed)
        g("push", "-q", "origin", "feat", cwd=self.seed)
        self.reviewed = g("rev-parse", "HEAD", cwd=self.seed)
        g("checkout", "-q", "main", cwd=self.seed)
        g("clone", "-q", str(self.origin), str(self.clone))
        (t / "bin").mkdir()
        (t / "bin/gh").write_text(FAKE_GH % sys.executable)
        (t / "bin/gh").chmod(0o755)
        (t / "pr.json").write_text(json.dumps({"state": state, "repo": repo, "body": BODY}))
        self.review(self.reviewed)
        if conflict:
            self.move("a.txt", "a3\n")

    def reject(self):
        """The origin refuses any push to the PR's branch from now on."""
        hook = self.origin / "hooks/pre-receive"
        hook.write_text('#!/bin/sh\nwhile read o n r; do [ "$r" != refs/heads/feat ] || exit 1; done\n')
        hook.chmod(0o755)

    def git(self, *a):
        return sh("git", *a, cwd=self.seed, env=self.env)

    def move(self, path="m.txt", text="m2\n"):
        """Someone else lands a commit on main."""
        (self.seed / path).write_text(text)
        self.git("commit", "-qam", "main moves")
        self.git("push", "-q", "origin", "main")

    def review(self, sha, gates=True, rc=0):
        lines = ["### Review", "VERDICT: CLEAN", "- reviewed at: " + sha]
        lines += ["- gates at %s: rc %d (run by the controller)" % (sha[:8], rc)] if gates else []
        lines += ["- history: round 1", "### Blockers", "- none", "### Notes", "- none"]
        (self.t / "review.md").write_text("\n".join(lines) + "\n")

    def run(self, *extra, **env):
        e = dict(self.env, **env)
        r = subprocess.run([sys.executable, "-I", str(BAR), "7", "--repo", "o/r", "--review", str(self.t / "review.md"),
                            "--specs", str(self.clone / ".specs"), "--out", str(self.t / "out"), *extra],
                           cwd=self.clone, env=e, capture_output=True, text=True, timeout=300)
        return r.returncode, r.stdout + r.stderr

    def head(self):
        return sh("git", "--git-dir", str(self.origin), "rev-parse", "refs/heads/feat", env=self.env)

    def main(self):
        return sh("git", "--git-dir", str(self.origin), "rev-parse", "refs/heads/main", env=self.env)

    def parents(self, sha):
        return sh("git", "--git-dir", str(self.origin), "rev-list", "--parents", "-n", "1", sha, env=self.env).split()[1:]

    def patches(self):
        log = self.t / "gh.log"
        return sum("PATCH" in json.loads(l) for l in log.read_text().splitlines()) if log.exists() else 0

    def runs(self):
        p = self.t / "runs"
        return len(p.read_text().splitlines()) if p.exists() else 0


def case(name, fn):
    try:
        why = fn()
    except Exception as e:  # a crash is a failed case, never a stopped run
        why = "crashed: %r" % e
    print("ok " + name if not why else "FAIL %s: %s" % (name, why))
    if why:
        failed.append(name)


def on_tip():
    f = Fixture()
    rc, out = f.run()
    if rc or "PASS" not in out or "--match-head-commit " + f.reviewed not in out:
        return "rc %s: %s" % (rc, out[-600:])
    if f.head() != f.reviewed or f.runs() != 1 or f.patches() != 1:
        return "pushed, gated %d times or patched %d times" % (f.runs(), f.patches())
    return None


def merged():
    f = Fixture()
    f.move()
    rc, out = f.run()
    m = f.head()
    if rc or "1 clean merge" not in out or "--match-head-commit " + m not in out:
        return "rc %s: %s" % (rc, out[-600:])
    if f.parents(m) != [f.reviewed, f.main()]:
        return "the branch head %s has parents %s, not the reviewed head then main" % (m[:8], f.parents(m))
    gates = (f.t / "out/7-gates.md").read_text()
    review = (f.t / "out/7-review.md").read_text()
    if "- commit: " + m[:7] not in gates or "- gates at %s: rc 0 (run by main_bar.py)" % m[:12] not in review \
            or "reviewed at: " + f.reviewed not in review:
        return "the gate or review file is not at the merge: %s / %s" % (gates, review)
    return None


def conflict():
    f = Fixture(conflict=True)
    rc, out = f.run()
    if rc != 1 or "conflict" not in out.lower():
        return "rc %s: %s" % (rc, out[-600:])
    return None if f.head() == f.reviewed and f.patches() == 0 and f.runs() == 0 else "pushed, gated or patched"


def closed():
    f = Fixture(state="closed")
    f.move()
    rc, out = f.run()
    if rc != 1 or "closed" not in out:
        return "rc %s: %s" % (rc, out[-600:])
    return None if f.head() == f.reviewed and f.patches() == 0 else "pushed or patched"


def fork():
    f = Fixture(repo="someone/r")
    f.move()
    rc, out = f.run()
    if rc != 1 or "someone/r" not in out:
        return "rc %s: %s" % (rc, out[-600:])
    return None if f.head() == f.reviewed and f.patches() == 0 else "pushed or patched"


def rejected():
    f = Fixture()
    f.move()
    f.reject()
    rc, out = f.run()
    if rc != 1 or "rejected" not in out:
        return "rc %s: %s" % (rc, out[-600:])
    return None if f.head() == f.reviewed and f.patches() == 0 and f.runs() == 0 else "gated or patched after the refusal"


def red_gate():
    f = Fixture()
    rc, out = f.run(FAIL_GATE="1")
    if rc != 1 or f.patches():
        return "rc %s, %d PATCH: %s" % (rc, f.patches(), out[-600:])
    return None if "merge it with" not in out else "printed a merge line"


def no_gates_line():
    f = Fixture()
    f.review(f.reviewed, gates=False)
    rc, out = f.run()
    if rc != 1 or f.patches():
        return "rc %s, %d PATCH: %s" % (rc, f.patches(), out[-600:])
    return None if "gates at" in out else "does not name the missing line: " + out[-300:]


def red_review():
    f = Fixture()
    f.move()
    f.review(f.reviewed, rc=1)
    rc, out = f.run()
    if rc != 1 or "rc 1" not in out:
        return "rc %s: %s" % (rc, out[-600:])
    return None if f.head() == f.reviewed and f.patches() == 0 and f.runs() == 0 else "pushed, gated or patched"


def tool_fails():
    f = Fixture()
    rc, out = f.run("--specs", str(f.t / "no-specs"))
    if rc != 2 or f.patches():
        return "rc %s, %d PATCH: %s" % (rc, f.patches(), out[-600:])
    return None if "gates.py exited 2" in out else "does not name the tool: " + out[-300:]


def moves_once():
    f = Fixture()
    rc, out = f.run(MOVE="1", MOVES="1")
    m = f.head()
    if rc or f.runs() != 2 or "--match-head-commit " + m not in out:
        return "rc %s, %d gate runs: %s" % (rc, f.runs(), out[-600:])
    if f.parents(m) != [f.reviewed, f.main()]:  # round 1 gated the head as it was; round 2 merged the moved main
        return "the head %s is not a merge of the moved main into the reviewed head: %s" % (m[:8], f.parents(m))
    return None


def moves_on_fill():
    f = Fixture()
    rc, out = f.run(MOVE_ON_PATCH="1")
    m = f.head()
    if rc or f.runs() != 2 or "--match-head-commit " + m not in out:
        return "rc %s, %d gate runs: %s" % (rc, f.runs(), out[-600:])
    return None if f.parents(m) == [f.reviewed, f.main()] else "the head %s is not a merge of the moved main" % m[:8]


def moves_rounds():
    f = Fixture()
    rc, out = f.run("--rounds", "1", MOVE="1", MOVES="1")
    if rc != 1 or "merge it with" in out or "moved" not in out:
        return "rc %s: %s" % (rc, out[-600:])
    return None


case("REQ-V430-11/12/13: a head on main's tip is gated as it is, filled and passed, with no push", on_tip)
case("REQ-V430-11/12: after main moved, a two-parent merge is pushed, gated, filled, and provenance carries the review", merged)
case("REQ-V430-11: a conflict with main exits 1; nothing pushed, gated or filled", conflict)
case("REQ-V430-11: a closed PR exits 1; nothing pushed or filled", closed)
case("REQ-V430-11: a head in another repository is not pushed to; exit 1", fork)
case("REQ-V430-11: a push the origin rejects exits 1; nothing gated or filled", rejected)
case("REQ-V430-12: a red gate exits 1 with no PATCH and no merge line", red_gate)
case("REQ-V430-12: a review file with no gates at line exits 1 before any PATCH", no_gates_line)
case("REQ-V430-12: a review whose gates line reads rc 1 exits 1 before any push", red_review)
case("REQ-V430-12: a tool that exits 2 (gates.py on a missing table) makes the run exit 2, nothing filled", tool_fails)
case("REQ-V430-13: main moves during the gate run: merged and gated again, then the merge line", moves_once)
case("REQ-V430-13: main moves while the body is filled: the last re-check starts a second round", moves_on_fill)
case("REQ-V430-13: main moves and --rounds 1 is spent: exit 1, no merge line", moves_rounds)
sys.exit(1 if failed else 0)
