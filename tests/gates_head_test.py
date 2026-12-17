"""gates.py --head SHA --base REF and the `- started at:` line (v250 REQ-V250-01, REQ-V250-02), run by G3 section 11.
Each case builds a temporary repo with a one- or two-row Gates table (never specter's own gates) and runs gates.py on it.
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
    """Why the copy is still around, or None: only the source in `git worktree list`, nothing left in its TMPDIR."""
    trees = [l for l in git(src, "worktree", "list", "--porcelain").splitlines() if l.startswith("worktree ")]
    left = list(Path(tmpdir).iterdir())
    if len(trees) != 1 or left:
        return "worktrees %s, left in TMPDIR %s" % (trees, left)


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

print("gates_head_test: %d failed" % len(failed) if failed else "gates_head_test: all passed", flush=True)
TMP.cleanup()
sys.exit(1 if failed else 0)
