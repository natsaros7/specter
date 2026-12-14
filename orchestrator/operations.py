"""operations (v260 task 1): the operations manager's story start, mixed into Organizer like StoryPR and TaskLoop. One floor
preflight per invocation (Docker answers, the box image exists or is built, the gate image exists) and the card guard: a card
that names only guarded paths is refused at the pick, for 0 USD. The spec guard's task check, `by_hand`, lives here too."""
import sys
sys.dont_write_bytecode = True
import os
import re
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import specter_run as sr
from halt import Halt
from platform_gh import PlatformError
from scan import pr_text, tilde
from task_loop import story_task
from workspace import Workspace

DEFAULT_BOX = "specter-box:0.2"  # specter_run.load_config's default box_image; operations_test.py pins the two equal
CONTAINER = Path(__file__).resolve().parent / "container"
EXT = re.compile(r"[A-Za-z0-9_-]\.[A-Za-z][A-Za-z0-9]+$")  # a file extension of 2+ characters: not `e.g`, `v2.5` or `3.5`


class Refuse(Exception):
    """A floor fault named before anything is spent: the run prints `preflight: <what>; fix: <fix>` and exits 2."""
    def __init__(self, what, fix):
        super().__init__(what)
        self.what, self.fix = what, fix


def path_of(token):
    """The repo-relative path a token names, or "" when it names none: a `/` or a file extension, no URL, no #n, no @name."""
    t = token.strip("([<\"'*").rstrip(".,;:!?)]>\"'*")
    t = re.sub(r"^(\./)+", "", t)
    if not t or "://" in t or t[0] in "#@" or not ("/" in t or EXT.search(t)):
        return ""
    return t


def paths_named(text):
    """The sorted paths a card's text names: backticked or bare tokens that look like a path (see path_of)."""
    return sorted({p for p in map(path_of, re.split(r"[\s`]+", text)) if p})


def backticked(text):
    """Every backticked token of text, as written: a symbol or a name with no extension (`CODEOWNERS`, `mvnw`) is one too."""
    return {t for t in re.findall(r"`([^`\s]+)`", text) if "://" not in t}


def screened(text):
    """text after the post screen, home read as ~; an agent's or an author's words are never posted raw."""
    out = pr_text(text)
    return tilde(out[0], os.environ.get("HOME", "")) if out else "(withheld: the injection scanner did not load)"


def by_hand(tasks_md, design_md, guarded):
    """([one line per buildable task that touches a guarded path], buildable task count). The story-PR task and decision tasks
    are not buildable. A task's paths are the backticked tokens of its design Touches; guarded(paths) is Workspace.guarded."""
    items = sr.task_items(tasks_md)
    last = story_task(items)
    want = {n: re.findall(r"`([^`]+)`", sr.touches(design_md, n) or "")  # every token: a symbol is never a guard hit
            for n, _, item in items if n != last and "DECISION" not in item}
    hits = set(guarded(sorted({p for ps in want.values() for p in ps}))) if any(want.values()) else set()
    return ([f"Task {n} touches {', '.join(h)}: a by-hand task (the factory halts it as guarded-task)"
             for n, ps in sorted(want.items()) for h in [[p for p in ps if p in hits]] if h], len(want))


class Operations:
    """Needs the organizer's plat, journal, cfg and dry."""
    def docker(self, *args, timeout=15):
        """The CompletedProcess of `docker <args>` in the environment the runs get (line.py's DOCKER_*), None when it cannot run."""
        env = {k: os.environ[k] for k in sr.ENV_ALLOW + sr.GATES_ENV_EXTRA if k in os.environ}
        try:
            return subprocess.run(["docker", *args], capture_output=True, text=True, env=env, timeout=timeout)
        except (OSError, subprocess.TimeoutExpired):
            return None

    def has_image(self, name):
        r = self.docker("image", "inspect", name)
        return r is not None and r.returncode == 0

    def preflight(self):
        """[REQ-V260-01] [REQ-V260-02] Raises Refuse; writes nothing to the platform. The default box image is built once, any other
        missing image is named, never built (design.md Q1 b). Colima is never started here (v250 Q3 a)."""
        r = self.docker("info")
        if r is None or r.returncode:  # guard: ORCH_SELFTEST_ONLY=o30
            raise Refuse("no Docker answers", "colima start factory (or set DOCKER_HOST to the profile's socket)")
        box, gate = self.cfg["box_image"], self.cfg.get("gate_image")
        if not self.has_image(box):  # guard: ORCH_SELFTEST_ONLY=o30
            if box != DEFAULT_BOX:  # guard: ORCH_SELFTEST_ONLY=o30
                raise Refuse(f"image {box} missing", f"docker build -t {box} <your Dockerfile dir>")
            t = time.time()
            b = self.docker("build", "-t", box, str(CONTAINER), timeout=900)
            if b is None or b.returncode or not self.has_image(box):  # guard: ORCH_SELFTEST_ONLY=o30
                raise Refuse(f"image {box} could not be built", f"docker build -t {box} {tilde(str(CONTAINER), os.environ.get('HOME', ''))}")
            self.journal.write("preflight_built", image=box, secs=round(time.time() - t, 1))
        if gate and not self.has_image(gate):  # guard: ORCH_SELFTEST_ONLY=o30
            raise Refuse(f"image {gate} missing", f"docker pull {gate} (or build it); the seat never builds the gate image")

    @contextmanager
    def main_tree(self):
        """(worktree, sha): a detached worktree of the default branch's tip in the owned clone, removed on exit."""
        sha, owned, wt = self.plat.fetch("HEAD"), self.plat.owned(), self.plat.dir / "main"
        if not sha:
            raise PlatformError("the platform remote has no default branch")
        r = sr._git(owned, "worktree", "add", "-q", "--detach", str(wt), sha)
        if r.returncode:
            raise PlatformError(f"git worktree add failed: {r.stderr.strip()}")
        try:
            yield wt, sha
        finally:
            sr._git(owned, "worktree", "remove", "--force", str(wt))

    def card_guarded(self, issue):
        """[REQ-V260-03] True when the card names at least one path and every named path is guarded: one bot comment, edited in
        place, and the journal's organize_skip why=guarded; the caller moves on to the next pick. Trust check not runnable: False
        (the spec station's own guard catches the rest)."""
        n = issue["number"]
        text = f"{issue.get('title') or ''}\n{issue.get('body') or ''}"
        paths, ticked = set(paths_named(text)), backticked(text)  # a backticked name with no `/` or extension counts only when guarded
        if not paths | ticked:
            return False
        try:
            with self.main_tree() as (wt, sha):
                hits = Workspace.guarded(SimpleNamespace(base_wt=wt, sandbox=self.plat.owned(), base=sha, journal=self.journal), sorted(paths | ticked))
        except (Halt, PlatformError) as e:
            self.journal.write("card_guard_error", issue=n, error=str(getattr(e, "reason", e)))
            return False
        named = paths | (ticked & set(hits))
        if not named or not named <= set(hits):  # guard: ORCH_SELFTEST_ONLY=o30
            return False
        self.journal.write("organize_skip", issue=n, why="guarded", paths=sorted(named))
        if not self.dry:  # guard: ORCH_SELFTEST_ONLY=o30
            text = (f"This card names only guarded paths ({screened(', '.join(sorted(named)))}): the factory cannot build it. Deliver it by "
                    "hand, or edit the card so the change is outside them; the next run re-reads it.")
            key = f"key={n}-guarded"
            found = self.plat.find_comment(n, "organize", key)
            if not (found and found["body"].startswith(text + "\n\n<!--")):  # guard: ORCH_SELFTEST_ONLY=o30
                self.plat.post_comment(n, "organize", key, text, found)
        return True
