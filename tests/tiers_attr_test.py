"""tiers.attrs: the `filter` attribute as of a base, by `check-attr --source` (git 2.40+) or, when git rejects that, through a
temporary index (v255 REQ-V255-17; git 2.39 is Debian 12's). One `ok <name>` or `FAIL <name>: <why>` line per case. Stdlib only."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit/scripts"))
import tiers  # noqa: E402

TMP = Path(tempfile.mkdtemp())
GENV = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@e.x",
            GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@e.x")
failed = []


def git(*a):
    return subprocess.run(["git", "-C", str(TMP / "r")] + list(a), capture_output=True, text=True, check=True, env=GENV).stdout.strip()


def shim(name, reject):
    """A PATH dir whose git exits 129 for any call whose argv has one of `reject`, as git 2.39 does for --source."""
    d = TMP / name
    d.mkdir()
    real = subprocess.run(["sh", "-c", "command -v git"], capture_output=True, text=True).stdout.strip()
    pats = "|".join("*%s*" % r for r in reject)
    (d / "git").write_text('#!/bin/sh\ncase "$*" in %s) echo "error: unknown option" >&2; exit 129;; esac\nexec %s "$@"\n' % (pats, real))
    (d / "git").chmod(0o755)
    return str(d)


def case(name, fn):
    try:
        why = fn()
    except Exception as e:  # a crash is a failed case
        why = "%s: %s" % (type(e).__name__, e)
    if why:
        failed.append(name)
    print(("FAIL %s: %s" % (name, why)) if why else ("ok " + name), flush=True)


(TMP / "r").mkdir()
git("init", "-q", "-b", "main")
(TMP / "r/.gitattributes").write_text("*.bin filter=lfs\n")
(TMP / "r/a.bin").write_text("x\n")
(TMP / "r/b.txt").write_text("y\n")
git("add", "-A")
git("commit", "-qm", "base")
BASE = git("rev-parse", "HEAD")
(TMP / "r/.gitattributes").write_text("")  # the work tree no longer sets it: attributes are read as of the base
PATHS = [b"a.bin", b"b.txt"]
WANT = [b"a.bin", b"filter", b"lfs", b"b.txt", b"filter", b"unspecified"]


def run(path_dir=None):
    old = os.environ["PATH"]
    if path_dir:
        os.environ["PATH"] = path_dir + os.pathsep + old
    try:
        out = tiers.attrs(TMP / "r", BASE, PATHS)
    finally:
        os.environ["PATH"] = old
    return out.split(b"\0")[:-1] if out is not None else None


def direct():
    got = run()
    return None if got == WANT else "direct: %s" % got


def fallback():
    got = run(shim("old", ["--source"]))
    return None if got == WANT else "with --source rejected: %s" % got


def both_fail():
    got = run(shim("none", ["--source", "read-tree"]))
    return None if got is None else "want None (fail closed), got %s" % got


case("attrs: check-attr --source reads the filter attribute as of the base", direct)
case("attrs: git that rejects --source gets the same answer through a temporary index", fallback)
case("attrs: when both ways fail it returns None, so the caller fails closed", both_fail)
sys.exit(1 if failed else 0)
