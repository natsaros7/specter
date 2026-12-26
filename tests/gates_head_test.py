"""gates.py --head SHA --base REF and the `- started at:` line (v250 REQ-V250-01, REQ-V250-02), run by G3 section 11.
Each case builds a temporary repo with a one- or two-row Gates table (never specter's own gates) and runs gates.py on it;
the v265 own-table cases only read specter's table and scope it.
One `ok <name>` or `FAIL <name>: <why>` line per case; exit 1 if any fails. Stdlib only."""
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
GATES = ROOT / "kit/scripts/gates.py"
sys.path.insert(0, str(GATES.parent))
import ready  # noqa: E402

TMP = tempfile.TemporaryDirectory()
GENV = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
AMBIENT = {"SELFTEST_ONLY", "ORCH_SELFTEST_ONLY", "GUARDS", "BASE_VERSION", "PROP_SEED", "GATES_PAR"}
failed = []
n = [0]


def case(name, fn):
    try:
        why = fn()
    except Exception as e:  # a crash is a failed case, never a stopped run
        why = "%s: %s" % (type(e).__name__, e)
    if why:
        failed.append(name)
    print(("FAIL %s: %s" % (name, why)) if why else ("ok " + name), flush=True)


def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd)] + list(args), capture_output=True, text=True, check=True,
                          env=dict(os.environ, **GENV)).stdout.strip()


def repo(rows, par=None, partial=None):
    """A fresh repo whose .specs/steering/spec-rules.md holds `rows` ([(label, command)]), committed; and its own
    TMPDIR for gates.py's copy. Returns (src, tmpdir, out); out is a folder outside both for marker files, and OUT and SRC
    in a command stand for out and src."""
    n[0] += 1
    base = Path(TMP.name).resolve() / str(n[0])
    src, tmpdir, out = base / "src", base / "tmp", base / "out"
    for d in (src / ".specs/steering", tmpdir, out):
        d.mkdir(parents=True)
    git(src, "init", "-q", "-b", "main")
    (src / "x").write_text("one\n")
    table(src, [(label, cmd.replace("OUT", str(out)).replace("SRC", str(src))) for label, cmd in rows])
    if par or partial:
        (src / ".specs/spec-kit.json").write_text(json.dumps({"gates_parallel": par or [], "gates_partial_env": partial or []}) + "\n")
    git(src, "add", "-A")
    git(src, "commit", "-qm", "init")
    return src, tmpdir, out


def table(src, rows):
    (src / ".specs/steering/spec-rules.md").write_text("## Gates\n\n| # | Gate | Command |\n|---|---|---|\n" + "".join(
        "| %s | %s | `%s` |\n" % (tuple(label.split(" ", 1)) + (cmd.replace("|", "\\|"),)) for label, cmd in rows))


def env(tmpdir, **extra):
    ambient = {k: v for k, v in os.environ.items() if k not in AMBIENT}  # a gate container exports these into G3
    return dict(ambient, PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(tmpdir), **dict(GENV, **extra))


def gates(src, tmpdir, *args, **extra):
    r = subprocess.run([sys.executable, str(GATES), "--specs", str(src / ".specs")] + list(args), capture_output=True,
                       text=True, env=env(tmpdir, **extra), timeout=60, stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout, r.stderr


def cleaned(src, tmpdir):
    """Why the copy is still around, or None: only the source in `git worktree list`, nothing left in its TMPDIR or heads dir."""
    trees = [l for l in git(src, "worktree", "list", "--porcelain").splitlines() if l.startswith("worktree ")]
    heads = src / ".git" / "specter" / "heads"
    left = list(Path(tmpdir).iterdir()) + (list(heads.iterdir()) if heads.is_dir() else [])
    if len(trees) != 1 or left:
        return "worktrees %s, left in TMPDIR or heads %s" % (trees, left)


def line(out, prefix):
    got = [l for l in out.splitlines() if l.startswith(prefix)]
    return got[0][len(prefix):] if len(got) == 1 else "(%d lines)" % len(got)


def source_edit():
    """A row writes into the source worktree mid-run; the next row reads the copy, which still holds the head."""
    src, tmpdir, out = repo([("G1 edit", "echo two > SRC/x && echo edited"), ("G2 read", "cat x")])
    sha = git(src, "rev-parse", "HEAD")
    rc, so, se = gates(src, tmpdir, "--head", "HEAD", "--base", "main")
    if rc or "- G2 read: pass (one)" not in so or "- verdict: ready (2 passed)" not in so or "tree changed" in so:
        return "rc %s: %s %s" % (rc, so, se[-300:])
    if (src / "x").read_text() != "two\n":
        return "the row did not write into the source"
    if line(so, "- commit: ") != sha[:7] or line(so, "- started at: ") != sha[:7]:
        return "want both lines %s: %s" % (sha[:7], so)
    return cleaned(src, tmpdir)


def conflict():
    src, tmpdir, out = repo([("G1 mark", "touch OUT/ran")])
    git(src, "checkout", "-qb", "topic")
    (src / "x").write_text("topic\n")
    git(src, "commit", "-qam", "topic")
    git(src, "checkout", "-q", "main")
    (src / "x").write_text("main\n")
    git(src, "commit", "-qam", "main")
    sha = git(src, "rev-parse", "topic")
    rc, so, se = gates(src, tmpdir, "--head", "topic", "--base", "main")
    want = "gates: %s conflicts with main: rebase first. Nothing run" % sha
    if rc != 2 or want not in se or so or (out / "ran").exists():
        return "rc %s, marker %s: %s %s" % (rc, (out / "ran").exists(), so, se)
    return cleaned(src, tmpdir)


def beside_clone():
    """The copy sits under the git common dir, beside the clone, never under TMPDIR: a Docker VM such as Colima shares $HOME,
    so a row's bind mount from a copy in macOS's /var/folders saw nothing (#765)."""
    src, tmpdir, out = repo([("G1 where", "pwd")])
    rc, so, se = gates(src, tmpdir, "--head", "HEAD", "--base", "main")
    where = line(so, "- G1 where: pass (").rstrip(")")
    if rc or not where.startswith(str(src / ".git" / "specter" / "heads" / "gates-")):
        return "rc %s, copy at %s: %s" % (rc, where, se[-300:])
    return cleaned(src, tmpdir)


def pass_output():
    """GATES_PASS_OUTPUT set: a green run prints each passing row's output (its last PASS_MAX bytes) before the block; unset, or
    on a red run, it prints none (#770)."""
    big = "head -c 250000 /dev/zero | tr '\\0' x; echo; echo last-line"
    src, tmpdir, out = repo([("G1 say", "echo tests-ran-$((4+5)); echo '### Gates'"), ("G2 big", big)])
    rc, so, se = gates(src, tmpdir, "--head", "HEAD", "--base", "main", GATES_PASS_OUTPUT="1")
    if rc or "tests-ran-9" not in se or "last-line" not in se or "x" * 200001 in se or "last 200000 characters" not in se:
        return "on: rc %s, %d bytes: %s" % (rc, len(se), se[:300])
    if so.splitlines()[0] != "### Gates" or "\n### Gates" in "\n" + se or "  ### Gates" not in se:
        return "the block must stay on stdout, alone, a row's look-alike indented: %s %s" % (so[:200], se[-300:])
    rc, so, se = gates(src, tmpdir, "--head", "HEAD", "--base", "main")
    if rc or "tests-ran-9" in se:
        return "off: rc %s: %s" % (rc, se[:300])
    src, tmpdir, out = repo([("G1 say", "echo tests-ran-$((4+5))"), ("G2 bad", "exit 3")])
    rc, so, se = gates(src, tmpdir, "--head", "HEAD", "--base", "main", GATES_PASS_OUTPUT="1")
    if rc != 1 or "tests-ran-9" in se:
        return "red: rc %s: %s" % (rc, se[:300])
    return cleaned(src, tmpdir)


def red():
    src, tmpdir, out = repo([("G1 bad", "echo broke; exit 3"), ("G2 never", "touch OUT/ran")])
    rc, so, se = gates(src, tmpdir, "--head", "HEAD", "--base", "HEAD")
    if rc != 1 or "- G1 bad: FAIL (exit 3)" not in so or "- G2 never: not run" not in so or (out / "ran").exists():
        return "rc %s: %s %s" % (rc, so, se[-300:])
    return cleaned(src, tmpdir)


def slow(name, trap="touch OUT/trapped-NAME; exit 143"):
    """A row that sleeps 30 s in a child (its pid in OUT/pid-NAME) and runs `trap` on TERM."""
    return ("trap '%s' TERM; sleep 30 & echo $! > OUT/pid-NAME; touch OUT/started-NAME; wait" % trap).replace("NAME", name)


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


def as_terminal():
    """A child as a terminal starts it: a non-interactive sh starts background jobs (G3's lanes) with INT ignored, and
    gates.py rightly keeps an ignored signal ignored, so the stop cases reset all three to the default first."""
    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(s, signal.SIG_DFL)


def stopped(sigs, rows, names, par=None, head=True, trapped=True):
    """Start gates.py, wait until every row in `names` started, send `sigs` one second apart; gates.py must exit
    within 5 s of the last one, not 0, with each row's trap run (when `trapped`), each row's sleep gone, no later row
    run, and the copy gone."""
    def run():
        src, tmpdir, out = repo(rows, par)
        mode = ["--head", "HEAD", "--base", "HEAD"] if head else []
        p = subprocess.Popen([sys.executable, str(GATES), "--specs", str(src / ".specs")] + mode, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, env=env(tmpdir), stdin=subprocess.DEVNULL, preexec_fn=as_terminal)
        end = time.time() + 15
        while not all((out / ("pid-" + n)).exists() and (out / ("started-" + n)).exists() for n in names) \
                and time.time() < end and p.poll() is None:
            time.sleep(0.05)
        if p.poll() is not None or time.time() >= end:
            p.kill()
            return "the rows never started: %s" % (p.communicate()[1],)
        pids = [int((out / ("pid-" + n)).read_text()) for n in names]
        for k, sig in enumerate(sigs):
            if k:
                time.sleep(1)
                if p.poll() is not None:
                    return "gates.py exited on the first signal although its row ignores it"
            p.send_signal(sig)
            t0 = time.time()
        try:
            p.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            p.kill()
            return "gates.py did not stop within 10 s of the signal"
        took = time.time() - t0
        end = time.time() + 3
        while any(alive(x) for x in pids) and time.time() < end:
            time.sleep(0.05)
        left = [x for x in pids if alive(x)]
        for x in left:
            os.kill(x, signal.SIGKILL)
        traps = [n for n in names if not (out / ("trapped-" + n)).exists()] if trapped else []
        if p.returncode == 0 or (out / "ran").exists() or took > 5 or left or traps:
            return "rc %s, later row ran %s, took %.1f s, rows alive %s, traps not run %s" % (
                p.returncode, (out / "ran").exists(), took, left, traps)
        return cleaned(src, tmpdir) if head else None
    return run


def group_killed():
    """As orchestrator/gaterun.py gates_host does on a timeout: gates.py in its own session, then SIGKILL to its whole
    group. The row's child is in that group, so it dies with it."""
    src, tmpdir, out = repo([("G1 slow", slow("a"))])
    p = subprocess.Popen([sys.executable, str(GATES), "--specs", str(src / ".specs")], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, env=env(tmpdir), stdin=subprocess.DEVNULL, start_new_session=True)
    end = time.time() + 15
    while not (out / "started-a").exists() and time.time() < end:
        time.sleep(0.05)
    os.killpg(p.pid, signal.SIGKILL)
    p.wait()
    if not (out / "pid-a").exists():
        return "the row never started"
    pid, end = int((out / "pid-a").read_text()), time.time() + 3
    while alive(pid) and time.time() < end:
        time.sleep(0.05)
    if alive(pid):
        os.kill(pid, signal.SIGKILL)
        return "the row's child %d outlived a SIGKILL of gates.py's process group" % pid



def heads_of(src):
    d = src / ".git" / "specter" / "heads"
    return sorted(d.iterdir()) if d.is_dir() else []


def started(src, tmpdir, out):
    """gates.py --head in its own session, back once its row touched OUT/started-a: (the process, the heads dir's entries)."""
    p = subprocess.Popen([sys.executable, str(GATES), "--specs", str(src / ".specs"), "--head", "HEAD", "--base", "HEAD"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env(tmpdir), stdin=subprocess.DEVNULL,
                         start_new_session=True)
    end = time.time() + 15
    while not (out / "started-a").exists() and time.time() < end and p.poll() is None:
        time.sleep(0.05)
    return p, heads_of(src)


def aged(paths):
    old = time.time() - 3600
    for x in paths:
        os.utime(str(x), (old, old))


FAST = "if [ -e OUT/fast ]; then echo fast; else %s; fi"  # a second run of the same head finishes at once


def reaped():
    """SIGKILL skips gates.py's cleanup, so the copy stays in .git and registered. The next --head run keeps it while it is
    under a minute old (its owner may not hold its lock yet) and removes it, registration too, once it is older (#774)."""
    src, tmpdir, out = repo([("G1 slow", FAST % slow("a"))])
    p, left = started(src, tmpdir, out)
    os.killpg(p.pid, signal.SIGKILL)
    p.wait()
    (out / "fast").touch()
    if len(left) != 1:
        return "want one copy while the row ran: %s" % left
    rc, so, se = gates(src, tmpdir, "--head", "HEAD", "--base", "HEAD")
    if rc or heads_of(src) != left:
        return "a copy under a minute old was not kept: rc %s, heads %s, %s" % (rc, heads_of(src), se[-300:])
    aged(left)
    rc, so, se = gates(src, tmpdir, "--head", "HEAD", "--base", "HEAD")
    if rc or "gates: removed the copy of a --head run that is gone: " + left[0].name not in se:
        return "rc %s, no removal line: %s" % (rc, se[-300:])
    return cleaned(src, tmpdir)


def live_kept():
    """A running --head run's copy is kept by a second --head run however old it looks; the first then ends green and
    removes it itself (#774)."""
    src, tmpdir, out = repo([("G1 wait", FAST % "touch OUT/started-a; while [ ! -e OUT/go ]; do sleep 0.1; done")])
    p, left = started(src, tmpdir, out)
    aged(left)
    (out / "fast").touch()
    try:
        rc, so, se = gates(src, tmpdir, "--head", "HEAD", "--base", "HEAD")
        kept = heads_of(src) == left and len(left) == 1
    finally:  # the first run's row waits on this file: never leave it looping
        (out / "go").touch()
    try:
        p.wait(timeout=30)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        return "the first run did not end once released"
    if rc or not kept or p.returncode:
        return "rc %s, first run rc %s, live copy kept %s (%s, now %s): %s" % (rc, p.returncode, kept, left, heads_of(src), se[-300:])
    return cleaned(src, tmpdir)


def no_flock():
    """A filesystem that refuses flock on a folder (NFS gives EBADF): --head still runs green, and an old copy it cannot
    lock is kept, not removed (#774)."""
    src, tmpdir, out = repo([("G1 ok", "true")])
    old = src / ".git" / "specter" / "heads" / "gates-0000000-old"
    old.mkdir(parents=True)
    aged([old])
    boot = ("import fcntl, runpy, sys\ndef refuse(*a):\n    raise OSError(9, 'Bad file descriptor')\nfcntl.flock = refuse\n"
            "sys.argv = sys.argv[1:]\nrunpy.run_path(sys.argv[0], run_name='__main__')\n")
    r = subprocess.run([sys.executable, "-c", boot, str(GATES), "--specs", str(src / ".specs"), "--head", "HEAD", "--base", "HEAD"],
                       capture_output=True, text=True, env=env(tmpdir), timeout=60, stdin=subprocess.DEVNULL)
    if r.returncode or "- verdict: ready (1 passed)" not in r.stdout or not old.is_dir():
        return "rc %s, old copy kept %s: %s %s" % (r.returncode, old.is_dir(), r.stdout[-200:], r.stderr[-300:])


def link_kept():
    """A gates-* symlink in the heads folder is never followed, even to a real worktree of the clone (#774)."""
    src, tmpdir, out = repo([("G1 ok", "true")])
    wt, heads = out / "wt", src / ".git" / "specter" / "heads"
    git(src, "worktree", "add", "-q", "--detach", str(wt))
    (wt / "mine").write_text("x\n")
    heads.mkdir(parents=True)
    (heads / "gates-link").symlink_to(wt)
    aged([wt])
    rc, so, se = gates(src, tmpdir, "--head", "HEAD", "--base", "HEAD")
    if rc or not (wt / "mine").exists() or not (heads / "gates-link").is_symlink():
        return "rc %s, worktree file kept %s, link kept %s: %s" % (rc, (wt / "mine").exists(), (heads / "gates-link").is_symlink(), se[-300:])

def stopped_in_checkout():
    """TERM while `git worktree add` checks out (a smudge filter that sleeps): no registration is left behind."""
    src, tmpdir, out = repo([("G1 mark", "touch OUT/ran")])
    (src / ".gitattributes").write_text("x filter=slow\n")
    git(src, "add", ".gitattributes")
    git(src, "commit", "-qm", "attrs")
    git(src, "config", "filter.slow.smudge", "touch %s/smudging; sleep 3; cat" % out)
    p = subprocess.Popen([sys.executable, str(GATES), "--specs", str(src / ".specs"), "--head", "HEAD", "--base", "HEAD"],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env(tmpdir), stdin=subprocess.DEVNULL,
                         preexec_fn=as_terminal)
    for _ in range(200):  # the checkout has begun once the filter has run; never reached = a failed case, not a pass
        if (out / "smudging").exists():
            break
        time.sleep(0.05)
    else:
        p.kill()
        return "the checkout never started (the smudge filter never ran)"
    p.send_signal(signal.SIGTERM)
    try:
        p.communicate(timeout=10)
    except subprocess.TimeoutExpired:
        p.kill()
        return "gates.py did not stop within 10 s of the signal"
    if p.returncode == 0 or (out / "ran").exists():
        return "rc %s, row ran %s" % (p.returncode, (out / "ran").exists())
    return cleaned(src, tmpdir)


def marker_dir(src):
    return Path(git(src, "rev-parse", "--path-format=absolute", "--git-common-dir")) / "specter" / "green"


def marker_name(src, head="HEAD", base="main"):
    tree, mb = git(src, "rev-parse", head + "^{tree}"), git(src, "merge-base", head, base)
    return "%s-%s-%s" % (tree, mb, git(src, "rev-parse", head + ":.specs/steering/spec-rules.md"))


def marked(rows, want, partial=None, args=("--head", "HEAD", "--base", "main"), cwd=None, file=None, **extra):
    """A full green run writes the marker named by tree, merge base and table blob; every narrower one writes none."""
    def run():
        src, tmpdir, out = repo(rows, partial=partial)
        if file:
            (src / "other.md").write_text((src / ".specs/steering/spec-rules.md").read_text())
        a = list(args) + (["--file", str(src / "other.md")] if file else [])
        if cwd:
            r = subprocess.run([sys.executable, str(GATES), "--specs", ".specs"] + a, capture_output=True, text=True,
                               env=env(tmpdir, **extra), cwd=str(src), stdin=subprocess.DEVNULL)
            rc, so, se = r.returncode, r.stdout, r.stderr
        else:
            rc, so, se = gates(src, tmpdir, *a, **extra)
        got = sorted(p.name for p in marker_dir(src).glob("*")) if marker_dir(src).is_dir() else []
        if got != ([marker_name(src)] if want else []):
            return "rc %s, markers %s, want %s: %s %s" % (rc, got, want, so, se[-300:])
    return run


def refused(*args):
    def run():
        src, tmpdir, out = repo([("G1 mark", "touch OUT/ran")])
        rc, so, se = gates(src, tmpdir, *args)
        if rc != 2 or "Nothing run" not in se or so or (out / "ran").exists():
            return "rc %s: %s %s" % (rc, so, se)
        return cleaned(src, tmpdir)
    return run


def plain_started():
    """Plain mode: a row that commits makes started at and commit differ, and the tree change shows."""
    src, tmpdir, out = repo([("G1 commit", "git commit -q --allow-empty -m moved && echo moved")])
    before = git(src, "rev-parse", "--short", "HEAD")
    rc, so, se = gates(src, tmpdir)
    after = git(src, "rev-parse", "--short", "HEAD")
    lines = so.splitlines()
    i = next((k for k, l in enumerate(lines) if l.startswith("- commit: ")), 0)
    if rc or before == after or lines[i - 1] != "- started at: " + before or lines[i] != "- commit: " + after:
        return "rc %s, %s -> %s: %s %s" % (rc, before, after, so, se[-300:])
    if "- tree changed during gates" not in lines:
        return "no tree change line: " + so


def plain_green():
    """Plain mode on a clean tree: started at is on the line above commit, and both name the head."""
    src, tmpdir, out = repo([("G1 ok", "echo fine")])
    sha = git(src, "rev-parse", "--short", "HEAD")
    rc, so, se = gates(src, tmpdir)
    want = ["- started at: " + sha, "- commit: " + sha, "- verdict: ready (1 passed)"]
    if rc or so.splitlines()[-3:] != want:
        return "rc %s, want %s: %s %s" % (rc, want, so, se[-300:])


def check_gates_same():
    """ready.check_gates reads a block with the new line exactly as the same block without it."""
    src, tmpdir, out = repo([("G1 ok", "echo fine"), ("G2 ok", "echo fine")])
    head = git(src, "rev-parse", "HEAD")
    rc, so, se = gates(src, tmpdir, "--head", head, "--base", "main")
    if rc or "- started at: " not in so:
        return "rc %s: %s %s" % (rc, so, se[-300:])
    without = "\n".join(l for l in so.splitlines() if not l.startswith("- started at: "))
    labels = ["G1 ok", "G2 ok"]
    a, b = ready.check_gates(so, labels, head, True), ready.check_gates(without, labels, head, True)
    if a != b or not a["ok"] or a["warnings"]:
        return "with %s, without %s" % (a, b)


case("--head: a row writing into the source leaves the copy at the head; commit and started at name the sha", source_edit)
case("--head: a head that conflicts with the base exits 2 with rebase first, no row run", conflict)
case("--head: a red run exits 1 and removes the copy", red)
case("GATES_PASS_OUTPUT: a green run prints each passing row's output, capped; unset or red, none (#770)", pass_output)
case("--head: the copy sits under the git common dir, not TMPDIR (#765)", beside_clone)
NEVER = ("G9 never", "touch OUT/ran")
T, I = signal.SIGTERM, signal.SIGINT
case("--head: SIGTERM mid-run reaches the row (its trap runs, its child dies), stops it and removes the copy",
     stopped([T], [("G1 slow", slow("a")), NEVER], ["a"]))
case("--head: Ctrl-C (SIGINT) mid-run reaches the row as TERM, stops it and removes the copy",
     stopped([I], [("G1 slow", slow("a")), NEVER], ["a"]))
# no plain row here: since v262 (#658) the rows outside the lanes run before them, so none is left to stop
case("--head: SIGTERM during parallel lanes reaches both rows at once and removes the copy",
     stopped([T], [("G1 slow", slow("a")), ("G2 slow", slow("b"))], ["a", "b"], par=["G1", "G2"]))
case("--head: a row that ignores TERM survives one, and a second SIGTERM kills it; the copy is removed",
     stopped([T, T], [("G1 deaf", slow("a", "")), NEVER], ["a"], trapped=False))
case("--head: SIGHUP (terminal closed) mid-run reaches the row as TERM, stops it and removes the copy",
     stopped([signal.SIGHUP], [("G1 slow", slow("a")), NEVER], ["a"]))
case("plain: SIGKILL of gates.py's process group (gaterun's timeout) kills the row's child too", group_killed)
case("--head: SIGTERM during the copy's checkout leaves no worktree registration", stopped_in_checkout)
case("--head: the next --head run removes a SIGKILLed run's copy once it is a minute old (#774)", reaped)
case("--head: a live --head run's copy is kept by another --head run however old (#774)", live_kept)
case("--head: no flock on folders (NFS): the run stays green and an old copy is kept (#774)", no_flock)
case("--head: a gates-* symlink to a real worktree is not followed (#774)", link_kept)
case("plain: SIGTERM mid-run reaches the row and stops gates.py", stopped([T], [("G1 slow", slow("a")), NEVER], ["a"], head=False))
case("--head without --base exits 2, nothing run", refused("--head", "HEAD"))
case("--base without --head exits 2, nothing run", refused("--base", "HEAD"))
case("--head with a sha git cannot resolve exits 2, nothing run", refused("--head", "deadbeef" * 5, "--base", "HEAD"))
case("--head with a base git cannot resolve exits 2, nothing run", refused("--head", "HEAD", "--base", "no-such-ref"))
case("--head with an option as the sha exits 2, nothing run", refused("--head", "--all", "--base", "HEAD"))
case("plain: a row that commits makes started at and commit differ, tree changed shows", plain_started)
case("plain: started at sits on the line above commit", plain_green)
case("ready.check_gates reads a block with started at as one without it", check_gates_same)


def nohup_kept():
    """A caller's ignored HUP (nohup) stays ignored: a hangup mid-run changes nothing and the run finishes green."""
    src, tmpdir, out = repo([("G1 slow", "sleep 1; echo fine")])
    p = subprocess.Popen([sys.executable, str(GATES), "--specs", str(src / ".specs")], stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True, env=env(tmpdir), stdin=subprocess.DEVNULL,
                         preexec_fn=lambda: signal.signal(signal.SIGHUP, signal.SIG_IGN))
    time.sleep(0.4)
    p.send_signal(signal.SIGHUP)
    so, se = p.communicate(timeout=30)
    if p.returncode or "- verdict: ready (1 passed)" not in so:
        return "rc %s: %s %s" % (p.returncode, so, se[-300:])


def label_exit(table_text):
    def run():
        src, tmpdir, out = repo([("G1 ok", "echo fine")])
        (src / ".specs/steering/spec-rules.md").write_text(table_text)
        rc, so, se = gates(src, tmpdir)
        if rc != 2 or "Nothing run" not in se or "steering/spec-rules.md" not in se or "Traceback" in se or so:
            return "rc %s: %s %s" % (rc, so, se[-300:])
    return run


OK = [("G1 ok", "echo fine")]
HEADED = "## Gates\n\n| # | Gate | Command |\n|---|---|---|\n"
case("--head: a full green run writes the marker named by tree, merge base and table blob", marked(OK, True))
case("--head: a full green run under --specs .specs (specter's own call) writes it", marked(OK, True, cwd=True))
case("--head: a red run writes no marker", marked([("G1 bad", "exit 3")], False))
case("--head: a green run with a gates_partial_env variable set writes no marker", marked(OK, False, partial=["GUARDS"], GUARDS=""))
case("--head: a green run with gates_partial_env listed and none set writes it", marked(OK, True, partial=["GUARDS"]))
case("--head: a green run on another --file table writes no marker", marked(OK, False, file=True))
case("plain: a green run writes no marker", marked(OK, False, args=()))
case("--head: unlisted variables set (BASE_VERSION, FOO) beside a gates_partial_env of PROP_SEED still write the marker",
     marked(OK, True, partial=["PROP_SEED"], BASE_VERSION="0.14.0", FOO="1"))


def own_list():
    """The head's own spec-kit.json lists nothing, the invoking checkout's lists GUARDS: a head cannot narrow its own list."""
    src, tmpdir, out = repo(OK)
    (src / ".specs/spec-kit.json").write_text('{"gates_partial_env": ["GUARDS"]}\n')  # uncommitted: the invoking specs only
    rc, so, se = gates(src, tmpdir, "--head", "HEAD", "--base", "main", GUARDS="")
    got = list(marker_dir(src).glob("*")) if marker_dir(src).is_dir() else []
    if rc != 0 or got:
        return "rc %s, markers %s: %s %s" % (rc, got, so, se[-300:])


case("--head: gates_partial_env is the union of the invoking specs and the head's, so a head cannot narrow it", own_list)
case("--head: a green run whose row changed the tree writes no marker", marked([("G1 edit", "echo more >> x")], False))
case("a table row with an empty label exits 2 naming the table", label_exit(HEADED + "| | | `echo a` |\n"))
case("a table with two rows of one label exits 2 naming the table", label_exit(HEADED + "| G1 | Lint | `echo a` |\n| G1 | Lint | `echo b` |\n"))
case("plain: under nohup (HUP ignored) a hangup mid-run leaves the run to finish green", nohup_kept)

# v265 task 1: the Runs on column, --scope REF, no marker for a scoped run (REQ-V265-01 to -03)
from gates import gate_rows  # noqa: E402 (the name gates is this file's runner)

COL = "## Gates\n\n| # | Gate | Command | Runs on |\n|---|---|---|---|\n"
R3 = [("G1 all", "touch OUT/g1; echo one", ""), ("G2 src", "touch OUT/g2; echo two", "src/*"),
      ("G3 docs", "touch OUT/g3; echo three", "docs/*")]
CLAIM = R3[:2] + [("G3 docs", "touch OUT/g3; echo three", "docs/* kit/* .specs/* sub/*")]


def column(src, out, rows):
    """The table with a Runs on column; rows = [(label, command, space-separated globs)], OUT read as out."""
    (src / ".specs/steering/spec-rules.md").write_text(COL + "".join("| %s | %s | `%s` | %s |\n" % (
        tuple(l.split(" ", 1)) + (c.replace("OUT", str(out)), " ".join("`%s`" % g for g in globs.split()))) for l, c, globs in rows))


def topic(rows, change, par=None, col=True, kit=None):
    """main holds `rows` (with the column unless col is False) and, with kit, that spec-kit.json; branch topic, checked
    out, adds one commit made by `change` ({path: text} or a callable on src). Returns (src, tmpdir, out, main's sha7)."""
    src, tmpdir, out = repo([(l, c) for l, c, _ in rows], par)
    if col:
        column(src, out, rows)
        git(src, "commit", "-qam", "column")
    if kit:
        (src / ".specs/spec-kit.json").write_text(json.dumps(kit) + "\n")
        git(src, "add", "-A")
        git(src, "commit", "-qm", "kit")
    git(src, "checkout", "-qb", "topic")
    if callable(change):
        change(src)
    else:
        for p, text in change.items():
            (src / p).parent.mkdir(parents=True, exist_ok=True)
            (src / p).write_text(text)
    git(src, "add", "-A")
    git(src, "commit", "-q", "--allow-empty", "-m", "change")
    return src, tmpdir, out, git(src, "rev-parse", "--short=7", "main")


def ran(out):
    return sorted(p.name for p in out.iterdir() if p.name.startswith("g"))


def scoped(rows, change, want, runs, ref="main", par=None, col=True, args=(), kit=None):
    """gates.py --scope REF on topic: exit 0, every line of `want` in the block, exactly the rows `runs` ran."""
    def run():
        src, tmpdir, out, b7 = topic(rows, change, par, col, kit)
        rc, so, se = gates(src, tmpdir, *(list(args) + ["--scope", ref]))
        lines = so.splitlines()
        miss = [w for w in want if w.replace("B7", b7) not in lines]
        at = [k for k, l in enumerate(lines) if l.startswith("- scope: ")]
        if len(at) != 1 or not lines[at[0] + 1].startswith("- started at: "):
            miss.append("one scope line right above started at")
        if rc or miss or ran(out) != runs:
            return "rc %s, missing %s, ran %s: %s %s" % (rc, miss, ran(out), so, se[-300:])
    return run


def every(why):
    return ["- scope: every row (%s)" % why, "- verdict: ready (3 passed)"]


def column_read():
    """gate_rows(globs=True) gives the code spans of Runs on; the default return is today's pairs, column or not."""
    text = COL + "| G1 | A | `echo a` | |\n| G2 | B | `echo b` | `src/*` always |\n| G3 | C | `echo c` | `docs/*` `x/*` |\n"
    bare = HEADED + "| G1 | A | `echo a` |\n| G2 | B | `echo b` |\n| G3 | C | `echo c` |\n"
    pairs = [("G1 A", "echo a"), ("G2 B", "echo b"), ("G3 C", "echo c")]
    want = [("G1 A", "echo a", ()), ("G2 B", "echo b", ("src/*",)), ("G3 C", "echo c", ("docs/*", "x/*"))]
    got = (gate_rows(text, globs=True), gate_rows(text), gate_rows(bare), gate_rows(bare, globs=True))
    if got != (want, pairs, pairs, [p + ((),) for p in pairs]):
        return "got %s" % (got,)


def gitlink(src):
    """A gitlink bump under `ignore = all`, which a plain git diff hides."""
    git(src, "update-index", "--cacheinfo", "160000,%s,lib" % git(src, "rev-parse", "HEAD"))


def with_gitlink(rows):
    """topic() whose main also holds .gitmodules (lib, ignore = all) and a gitlink at its first commit."""
    def run():
        src, tmpdir, out = repo([(l, c) for l, c, _ in rows])
        column(src, out, rows)
        (src / ".gitmodules").write_text('[submodule "lib"]\n\tpath = lib\n\turl = ./lib\n\tignore = all\n')
        git(src, "add", "-A")
        git(src, "update-index", "--add", "--cacheinfo", "160000,%s,lib" % git(src, "rev-parse", "HEAD"))
        git(src, "commit", "-qm", "column and lib")
        git(src, "checkout", "-qb", "topic")
        gitlink(src)
        git(src, "commit", "-qm", "bump")
        rc, so, se = gates(src, tmpdir, "--scope", "main")
        b7 = git(src, "rev-parse", "--short=7", "main")
        want = ["- G3 docs: skipped (out of scope)", "- scope: 1 changed paths since %s; 2 of 3 rows" % b7]
        if rc or any(w not in so.splitlines() for w in want) or ran(out) != ["g1", "g2"]:
            return "rc %s, ran %s: %s %s" % (rc, ran(out), so, se[-300:])
    return run


def from_subfolder():
    """The project in sub/, diff.relative=true, run from sub/: the changed paths and the table file are from the top."""
    src, tmpdir, out = repo([(l, c) for l, c, _ in CLAIM])
    (src / "sub").mkdir()
    git(src, "mv", ".specs", "sub/.specs")
    rows = [(l, c, g.replace("docs/* kit/* .specs/* sub/*", "sub/docs/*")) for l, c, g in CLAIM]
    (src / "sub/.specs/steering/spec-rules.md").write_text("")
    column(src / "sub", out, rows)
    git(src, "commit", "-qam", "into sub")
    git(src, "config", "diff.relative", "true")
    git(src, "checkout", "-qb", "topic")
    (src / "sub/docs").mkdir()
    (src / "sub/docs/x.md").write_text("doc\n")
    git(src, "add", "-A")
    git(src, "commit", "-qm", "doc")
    r = subprocess.run([sys.executable, str(GATES), "--specs", ".specs", "--scope", "main"], capture_output=True, text=True,
                       env=env(tmpdir), cwd=str(src / "sub"), stdin=subprocess.DEVNULL, timeout=60)
    b7 = git(src, "rev-parse", "--short=7", "main")
    if r.returncode or "- scope: 1 changed paths since %s; 2 of 3 rows" % b7 not in r.stdout.splitlines() or ran(out) != ["g1", "g3"]:
        return "rc %s, ran %s: %s %s" % (r.returncode, ran(out), r.stdout, r.stderr[-300:])


def fixed_first():
    """The first row moves HEAD back to main and adds src/new.c; the scope taken before it still runs G3 and skips G2."""
    rows = [("G1 all", "git checkout -q main && mkdir -p src && touch src/new.c OUT/g1", "")] + R3[1:]
    return scoped(rows, DOC, ["- G2 src: skipped (out of scope)", "- verdict: ready (2 passed, 1 out of scope)"], ["g1", "g3"])


def no_tiers():
    """gates.py without tiers.py beside it: the scope cannot be computed, so every row runs."""
    src, tmpdir, out, b7 = topic(R3, {"docs/x.md": "doc\n"})
    kit = src.parent / "kit"
    kit.mkdir()
    (kit / "gates.py").write_text(GATES.read_text())
    r = subprocess.run([sys.executable, str(kit / "gates.py"), "--specs", str(src / ".specs"), "--scope", "main"], capture_output=True,
                       text=True, env=env(tmpdir), stdin=subprocess.DEVNULL, timeout=60)
    lines = r.stdout.splitlines()
    if r.returncode or not any(l.startswith("- scope: every row (tiers.py did not load") for l in lines) or ran(out) != ["g1", "g2", "g3"]:
        return "rc %s, ran %s: %s %s" % (r.returncode, ran(out), r.stdout, r.stderr[-300:])


def unscoped_block():
    """No --scope on a table with the column: today's block, byte for byte, no scope line."""
    src, tmpdir, out, b7 = topic(R3, {"docs/x.md": "doc\n"})
    sha = git(src, "rev-parse", "--short", "HEAD")
    rc, so, se = gates(src, tmpdir)
    want = "### Gates\n- G1 all: pass (one)\n- G2 src: pass (two)\n- G3 docs: pass (three)\n- started at: %s\n- commit: %s\n" \
           "- verdict: ready (3 passed)\n" % (sha, sha)
    if rc or so != want:
        return "rc %s, want %r, got %r" % (rc, want, so)


def head_scoped(ref, want):
    """--head topic --base main --scope REF from a checkout of main: green, `want` in the block, no green marker."""
    def run():
        src, tmpdir, out, b7 = topic(R3, {"docs/x.md": "doc\n"})
        git(src, "checkout", "-q", "main")
        rc, so, se = gates(src, tmpdir, "--head", "topic", "--base", "main", "--scope", ref)
        got = list(marker_dir(src).glob("*")) if marker_dir(src).is_dir() else []
        if rc or want.replace("B7", b7) not in so.splitlines() or got:
            return "rc %s, markers %s: %s %s" % (rc, got, so, se[-300:])
        return cleaned(src, tmpdir)
    return run


DOC = {"docs/x.md": "doc\n"}
case("the Runs on column: gate_rows(globs=True) gives its code spans; the default return is unchanged", column_read)
case("--scope: a docs change runs the always row and the docs row, prints the src row skipped and the scoped verdict",
     scoped(R3, DOC, ["- G2 src: skipped (out of scope)", "- scope: 1 changed paths since B7; 2 of 3 rows",
                      "- verdict: ready (2 passed, 1 out of scope)"], ["g1", "g3"]))
case("--scope: an unclaimed path (.gitignore) runs every row", scoped(R3, {".gitignore": "x\n"}, every("unclaimed path .gitignore"),
                                                                     ["g1", "g2", "g3"]))
for rel in (".specs/steering/spec-rules.md", "kit/scripts/gates.py", "kit/scripts/gates_head.py", "kit/scripts/tiers.py",
            ".specs/kit/scripts/spec_lint.py"):
    change = {rel: "changed\n"} if "kit/" in rel else (
        lambda src: (src / rel).write_text((src / rel).read_text() + "\nnote\n"))
    case("--scope: a change to %s runs every row although a glob claims it" % rel,
         scoped(CLAIM, change, every("rules change " + rel), ["g1", "g2", "g3"]))
case("--scope: a case-folded spelling of a kit script (KIT/Scripts/Gates.py) is a rules change too",
     scoped([R3[0], R3[1], ("G3 docs", "touch OUT/g3; echo three", "docs/* KIT/*")], {"KIT/Scripts/Gates.py": "x\n"},
            every("rules change KIT/Scripts/Gates.py"), ["g1", "g2", "g3"]))
case("--scope: a REF that does not resolve runs every row",
     scoped(R3, DOC, ["- scope: every row (no-such-ref is not a commit here)"], ["g1", "g2", "g3"], ref="no-such-ref"))
case("--scope: a REF spelt as an option (--output=x) is refused by rev-parse and runs every row",
     scoped(R3, DOC, ["- scope: every row (--output=x is not a commit here)"], ["g1", "g2", "g3"], ref="--output=x"))
case("--scope: a gitlink bump under ignore = all is a changed path", with_gitlink(
    [R3[0], ("G2 lib", "touch OUT/g2; echo two", "lib"), R3[2]]))
case("--scope: diff.relative=true and a run from a subfolder still give paths from the repo top", from_subfolder)
case("--scope: a row that moves HEAD and adds files after the first row does not change the scope", fixed_first())
case("--scope: no changed path runs every row", scoped(R3, {}, every("no changed path"), ["g1", "g2", "g3"]))
case("--scope: a table without the column runs every row",
     scoped(R3, DOC, every("unclaimed path docs/x.md"), ["g1", "g2", "g3"], col=False))
case("--scope: a scoped G2 in gates_parallel with G3 runs only G3 in the lane",
     scoped(R3, DOC, ["- G2 src: skipped (out of scope)", "- verdict: ready (2 passed, 1 out of scope)"], ["g1", "g3"],
            par=["G2", "G3"]))
case("--scope: tiers.py missing beside gates.py runs every row", no_tiers)
case("no --scope on a table with the column prints today's block byte for byte", unscoped_block)
case("--head --scope: a green scoped run writes no green marker",
     head_scoped("main", "- scope: 1 changed paths since B7; 2 of 3 rows"))
case("--head --scope HEAD names the invoking checkout's HEAD, not the copy's",
     head_scoped("HEAD", "- scope: 1 changed paths since B7; 2 of 3 rows"))


def head_every():
    """--head HEAD --base main --scope main with nothing changed: every row ran green, so the marker is written as for a
    full run (REQ-V430-07 supersedes REQ-V265-03 here)."""
    src, tmpdir, out = repo(OK)
    rc, so, se = gates(src, tmpdir, "--head", "HEAD", "--base", "main", "--scope", "main")
    got = sorted(p.name for p in marker_dir(src).glob("*")) if marker_dir(src).is_dir() else []
    if rc or "- scope: every row (no changed path)" not in so.splitlines() or got != [marker_name(src)]:
        return "rc %s, markers %s: %s %s" % (rc, got, so, se[-300:])


case("--head --scope: a green run whose scope was every row writes the green marker", head_every)

# v430 lever 3: with gates_docs_rows, --scope runs those rows for a docs-only change and every row otherwise; a --head run
# scoped at its base that ran every row or the docs rows writes the marker (REQ-V430-06, REQ-V430-07)
R4 = R3 + [("G4 tests", "touch OUT/g4; echo four", "tests/*")]
DOCS = {"gates_docs_rows": ["G1", "G3"]}
MIX = {"docs/x.md": "doc\n", "tests/x": "t\n"}
G4_OUT = "- scope: every row (G4 tests is not in gates_docs_rows)"
case("gates_docs_rows: a docs-only change runs the docs rows and says so",
     scoped(R4, DOC, ["- G2 src: skipped (out of scope)", "- G4 tests: skipped (out of scope)",
                      "- scope: 1 changed paths since B7; docs only: 2 of 4 rows", "- verdict: ready (2 passed, 2 out of scope)"],
            ["g1", "g3"], kit=DOCS))
case("gates_docs_rows: a docs change mixed with a path another row claims runs every row",
     scoped(R4, MIX, [G4_OUT, "- verdict: ready (4 passed)"], ["g1", "g2", "g3", "g4"], kit=DOCS))
case("without gates_docs_rows the same mixed change keeps the per-row scope",
     scoped(R4, MIX, ["- G2 src: skipped (out of scope)", "- scope: 2 changed paths since B7; 3 of 4 rows"], ["g1", "g3", "g4"]))


def head_docs(change, want, runs, marker, ref="main", rows=R4):
    """--head topic --base main --scope REF from a checkout of main, whose spec-kit.json lists DOCS: green, `want` in the
    block, exactly `runs` ran, and the green marker for topic only when `marker`."""
    def run():
        src, tmpdir, out, b7 = topic(rows, change, kit=DOCS)
        git(src, "checkout", "-q", "main")
        rc, so, se = gates(src, tmpdir, "--head", "topic", "--base", "main", "--scope", ref)
        got = sorted(p.name for p in marker_dir(src).glob("*")) if marker_dir(src).is_dir() else []
        if rc or want.replace("B7", b7) not in so.splitlines() or ran(out) != runs or got != ([marker_name(src, "topic")] if marker else []):
            return "rc %s, ran %s, markers %s, want marker %s: %s %s" % (rc, ran(out), got, marker, so, se[-300:])
        return cleaned(src, tmpdir)
    return run


WIDE = dict(MIX, **{".specs/spec-kit.json": json.dumps({"gates_docs_rows": ["G1", "G3", "G4"]}) + "\n"})
R4W = R3[:2] + [("G3 docs", "touch OUT/g3; echo three", "docs/* .specs/*"), R4[3]]
case("--head --scope: a green docs-only run writes the green marker",
     head_docs(DOC, "- scope: 1 changed paths since B7; docs only: 2 of 4 rows", ["g1", "g3"], True))
case("--head --scope: a green mixed run runs every row and writes the green marker",
     head_docs(MIX, G4_OUT, ["g1", "g2", "g3", "g4"], True))
case("--head --scope: a head that widens its own gates_docs_rows still runs every row (the lists' intersection counts)",
     head_docs(WIDE, G4_OUT, ["g1", "g2", "g3", "g4"], True, rows=R4W))
case("--head --scope: a scope ref other than the base writes no marker, every row run or not",
     head_docs(DOC, "- scope: every row (unclaimed path .specs/spec-kit.json)", ["g1", "g2", "g3", "g4"], False, ref="main~1"))

# v265 task 3: specter's own table says what each row checks (REQ-V265-07); its rows are read, never run
from gates import scope  # noqa: E402

OWN_RULES = ".specs/steering/spec-rules.md"
OWN = gate_rows((ROOT / OWN_RULES).read_text(encoding="utf-8"), globs=True)
ALL = ["G1", "G2", "G3", "G4", "G6"]
FALLBACK = {".gitignore": "spec_view_test (G3) and the --docker copy (every row) read it: unclaimed runs every row"}
# .claude/ is never specter's: install.sh --agents=claude writes it in an installed copy (#669), and a checkout's untracked
# .claude/settings.json reaches the dirty-tree --docker copy; specter tracks none
FALLBACK_DIRS = (".claude/",)


def own(path):
    labels, why = scope(OWN, [path], OWN_RULES)
    return [l.split()[0] for l in labels], why


OWN_DOCS = set(json.loads((ROOT / ".specs/spec-kit.json").read_text(encoding="utf-8"))["gates_docs_rows"])


def own_docs(paths, want):
    """specter's table and its gates_docs_rows: the rows a change of `paths` runs (REQ-V430-06)."""
    def run():
        labels, why = scope(OWN, paths, OWN_RULES, OWN_DOCS)
        if [l.split()[0] for l in labels] != want:
            return "%s gives %s (%s), want %s" % (paths, labels, why, want)
    return run


def own_rows(path, want, at_least=False):
    def run():
        got, why = own(path)
        if (not set(want) <= set(got)) if at_least else got != want:
            return "%s gives %s (%s), want %s%s" % (path, got, why, "at least " if at_least else "", want)
    return run


def tracked():
    """Every path git ls-files lists; the --docker copy has no .git and holds those files only, so walk it there."""
    r = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True)
    if r.returncode == 0:
        return [p for p in r.stdout.decode("utf-8").split("\0") if p]
    return [p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file() and "__pycache__" not in p.parts]


def all_claimed(extra=()):
    """Each tracked path (plus `extra`) is claimed by a glob or is an intended fallback, and each fallback really is unclaimed."""
    paths = tracked() + list(extra)
    loose = [p for p in paths if p not in FALLBACK and not p.startswith(FALLBACK_DIRS) and (own(p)[1] or "").startswith("unclaimed path")]
    claimed = [p for p in FALLBACK if not (own(p)[1] or "").startswith("unclaimed path")]
    if len(paths) < 100 or loose or claimed:
        return "%d paths; unclaimed %s; fallbacks a glob claims %s" % (len(paths), loose[:10], claimed)


def floor(rows, paths):
    """Each path runs every row of `rows`: the reach of G3 and G6 that tasks.md names, pinned so a narrowed glob fails."""
    def run():
        bad = ["%s gives %s" % (p, own(p)[0]) for p in paths if not set(rows) <= set(own(p)[0])]
        return "; ".join(bad) or None
    return run


case("own table: docs/x.md runs G1 and G4", own_rows("docs/x.md", ["G1", "G4"]))
case("own table: .specs/features/x/tasks.md runs G1, G3 and G4 (G3 renders and lints every feature)",
     own_rows(".specs/features/x/tasks.md", ["G1", "G3", "G4"]))
case("own table: orchestrator/x.py runs G1 and G6 at least", own_rows("orchestrator/x.py", ["G1", "G6"], at_least=True))
case("own table: kit/scripts/x.py runs every row", own_rows("kit/scripts/x.py", ALL))
case("own table: .gitignore runs every row", own_rows(".gitignore", ALL))
case("own table: every tracked path is claimed by a glob or is an intended fallback", all_claimed)
case("own table, gates_docs_rows: docs/x.md runs G1 and G4 only", own_docs(["docs/x.md"], ["G1", "G4"]))
case("own table, gates_docs_rows: GO.md runs G1 and G4 only", own_docs(["GO.md"], ["G1", "G4"]))
case("own table, gates_docs_rows: a spec folder's tasks.md runs every row", own_docs([".specs/features/x/tasks.md"], ALL))
case("own table, gates_docs_rows: the self-hosted kit link .specs/kit runs every row", own_docs([".specs/kit"], ALL))
case("own table, gates_docs_rows: a kit rules .md runs every row", own_docs(["kit/rules/x.md"], ALL))
case("own table, gates_docs_rows: docs/reference.md (G3 reads it) runs every row", own_docs(["docs/reference.md"], ALL))
case("own table, gates_docs_rows: docs/x.md with tests/x.py runs every row", own_docs(["docs/x.md", "tests/x.py"], ALL))
case("own table: .claude/ files (an installed copy's, or a checkout's in the --docker copy) run every row", own_rows(".claude/agents/builder.md", ALL))
case("own table: the sweep accepts an installed copy's tracked .claude/ files",
     lambda: all_claimed([".claude/agents/builder.md", ".claude/skills/spec-first/SKILL.md"]))
case("own table: the sweep still fails on an unclaimed path outside .claude/",
     lambda: None if all_claimed(["zz/new.txt"]) else "zz/new.txt passed the sweep")
case("own table: docs/design/x.py runs G3 (hygiene parses every .py on G3's Python 3.8)",
     own_rows("docs/design/x.py", ["G1", "G3"], at_least=True))
case("own table: a new zz/new.py runs G3 and G4 (G4's citations resolve bare names against every file)",
     own_rows("zz/new.py", ["G1", "G3", "G4"], at_least=True))
case("own table: what G3 reads runs G3", floor(["G3"], [
    "tests/gates.sh", "tests/sections/selfhost.sh", "tests/x.py", "install.sh", "AGENTS.md", "CLAUDE.md", "README.md",
    "CHANGELOG.md", "VERSION", ".githooks/pre-push", ".specs/steering/x.md", ".specs/spec-kit.json", "kit/x.md",
    "examples/acme-shop/x", "examples/cite-demo/x", ".specs/features/v090-orchestrator/design.md", ".specs/features/x/tasks.md",
    ".specs/kit", "orchestrator/x.py",
    "docs/reference.md"]))
case("own table: what G6 reads runs G6", floor(["G6"], [
    "tests/gates.sh", "tests/prop.py", "tests/live_limits.sh", "tests/live/factory/line.py", "tests/sections/quality.sh",
    ".specs/spec-kit.json", "kit/roles/x.md", "examples/acme-shop/scripts/x.sh", "docs/x.py", "docs/x.sh"]))

print("gates_head_test: %d failed" % len(failed) if failed else "gates_head_test: all passed", flush=True)
TMP.cleanup()
sys.exit(1 if failed else 0)
