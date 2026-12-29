"""The proof of a story on the running app (v510): one check, written by an agent that built nothing, run by the host's command at the
default branch's tip and at the story's. The command is the operator's; the check is agent text, so the command must run it in a container
without the host's home folder: specter clears the environment, but cannot see inside the command."""
import sys
sys.dont_write_bytecode = True
import hashlib
import os
import re
import shutil
import signal
import subprocess

import core
from stream import _open_regular
from workspace import OFFLINE_IDENT, bot_ident, tail_text

SHOTS, SHOT_MAX = 6, 2_000_000
PNG = b"\x89PNG\r\n\x1a\n"
RESULT = {0: "proven", 1: "failed", 3: "before"}  # the command's exit: anything else, or a timeout, is a broken runner
CHECK = re.compile(r"^(`{3,})[^\n`]*\n(.*?)^\1[ \t]*$", re.M | re.S)
CHECK_MAX = 60_000


class Broken(Exception):
    """The command itself did not work: no finding about the story. out: its output file, when there is one."""
    def __init__(self, why, out=None):
        super().__init__(why)
        self.out = out


def folder(root, repo, issue, tip):
    """This tip's own folder on the host: the check, the clone, the output. The folders of the story's older tips go."""
    home = root / "final" / f"{hashlib.sha256(repo.encode()).hexdigest()[:12]}-{issue}"
    for old in home.glob("*") if home.is_dir() else ():
        if old.name != tip:
            shutil.rmtree(old, ignore_errors=True)
    (home / tip).mkdir(parents=True, exist_ok=True)
    return home / tip


def answer(report):
    """("check", text) or ("invisible", why) from the author's report; ValueError when it is neither, or both."""
    part = lambda name: re.search(rf"^### {name}[ \t]*\n(.*?)(?=^### |\Z)", report, re.M | re.S)
    check, none = part("Check"), part("Nothing visible")
    code = check and CHECK.search(check[1])
    if bool(code) == bool(none and none[1].strip()):
        raise ValueError("the report needs either `### Check` with one fenced block, or `### Nothing visible` with the reason")
    if code and len(code[2]) > CHECK_MAX:
        raise ValueError(f"the check is longer than {CHECK_MAX} characters")
    return ("check", code[2]) if code else ("invisible", " ".join(none[1].split())[:600])


def prove(cfg, plat, home, main, tip, feature, ask):
    """(result, text, output file): proven, failed, unclear or invisible. ask(i, last): the author's answer. A check that proves nothing gets
    one more try, last being its (result, output, check): "before" when it already passed on the default branch, "failed" when it failed at the
    tip, where the check may be wrong and not the story. A proven story's text is what such a failed first check said, for the reviewer.
    A check on disk is not asked for again."""
    last = out = None
    for i in (1, 2):
        file = home / f"check-{i}"
        if not file.is_file():
            kind, text = ask(i, last)
            if kind == "invisible" and last and last[0] == "failed":  # guard: ORCH_SELFTEST_ONLY=o34
                return "failed", last[1], out  # no answer to a check that failed
            if kind == "invisible":
                return "invisible", text, None
            tmp = home / "check.tmp"
            tmp.write_text(text)
            tmp.replace(file)
        clone(plat, home / "repo", main, tip, feature)
        shutil.rmtree(home / "out", ignore_errors=True)
        (home / "out").mkdir()
        out = home / f"run-{i}.txt"
        rc = run([*cfg["final"]["proof"], str(home / "repo"), main, tip, str(file), str(home / "out")], out, home, cfg["timeout_s"])
        if rc not in RESULT:  # guard: ORCH_SELFTEST_ONLY=o34
            raise Broken("it timed out" if rc is None else f"it exited {rc}", out)
        if RESULT[rc] == "proven":
            return "proven", last[1] if last and last[0] == "failed" else "", out
        last = RESULT[rc], tail_text(out, 3000), file.read_text()
    return "failed" if last[0] == "failed" else "unclear", last[1], out


def clone(plat, dest, main, tip, feature):
    """A fresh clone with both commits, the story's checked out: no remote, no credentials."""
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir()
    refs = ("+refs/specter/HEAD:refs/heads/base", f"+refs/specter/refs/heads/orch/{feature}/integration:refs/heads/story")
    for args in (("init", "-q"), ("fetch", "-q", "--no-tags", str(plat.owned()), *refs), ("checkout", "-q", "--detach", tip), ("cat-file", "-e", main)):
        r = core._git(dest, *args)
        if r.returncode:
            raise Broken(f"git {args[0]} of its clone failed: {r.stderr.strip()[-200:]}")
    (dest / ".git/FETCH_HEAD").unlink(missing_ok=True)


def run(cmd, out, cwd, timeout_s):
    """The exit code, None on a timeout; the whole process group is ended on every way out. [REQ-V510-03] The environment is the
    allowlist alone: no GitHub and no Claude token."""
    with open(out, "w") as f:
        try:
            p = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, env=core.child_env(*core.GATES_ENV_EXTRA),
                                 start_new_session=True)
        except OSError as e:
            raise Broken(f"it did not start ({e.strerror})")
        try:
            return p.wait(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            return None
        finally:
            core._killpg(p.pid, signal.SIGKILL)  # guard: ORCH_SELFTEST_ONLY=o34
            p.wait()


def pictures(out):
    """[(name, bytes)]: at most SHOTS regular PNG files of the out folder, SHOT_MAX bytes each, in name order."""
    shots = []
    for path in sorted(out.glob("*.png")):
        try:
            with _open_regular(path) as f:
                data = f.read(SHOT_MAX + 1)
        except OSError:
            continue
        if data.startswith(PNG) and len(data) <= SHOT_MAX:  # guard: ORCH_SELFTEST_ONLY=o34
            shots.append((re.sub(r"[^\w-]", "-", path.stem, flags=re.A)[:60] + ".png", data))
    return shots[:SHOTS]


def publish(plat, out, feature, tip):
    """Markdown images of the pictures, pushed in one commit to orch/<feature>/evidence: a branch the bot may write, never the story's.
    The links name the commit, and work for a signed-in reader of a private repository."""
    shots = pictures(out)
    if not shots:
        return []
    git, branch, index = plat.owned(), f"orch/{feature}/evidence", {"GIT_INDEX_FILE": str(out.parent / "index")}
    (out.parent / "index").unlink(missing_ok=True)
    was = plat.fetch(f"refs/heads/{branch}")

    def do(*args):
        r = core._git(git, *args, env=index)
        if r.returncode:
            raise Broken(f"git {args[0]} of its pictures failed: {r.stderr.strip()[-200:]}")
        return r.stdout.strip()
    if was:
        do("read-tree", was)
    for name, data in shots:
        (out.parent / "shot").write_bytes(data)  # the checked bytes, not the file the command left
        blob = do("hash-object", "-w", "--no-filters", str(out.parent / "shot"))
        do("update-index", "--add", "--cacheinfo", f"100644,{blob},{tip[:12]}/{name}")
    who = bot_ident(plat) or OFFLINE_IDENT
    r = core._git(git, *who, "commit-tree", do("write-tree"), *(("-p", was) if was else ()), "-m", f"proof of {feature} at {tip[:12]}")
    sha = r.stdout.strip()
    if r.returncode:
        raise Broken(f"git commit-tree of its pictures failed: {r.stderr.strip()[-200:]}")
    do("branch", "-f", branch, sha)
    plat.push(git, branch)
    return [f"![{name[:-4]}]({plat.host}/{plat.repo}/blob/{sha}/{tip[:12]}/{name}?raw=true)" for name, _ in shots]
