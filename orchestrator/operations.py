"""operations (v260 tasks 1 and 3): the operations manager's story start and story end, mixed into Organizer like StoryPR and
TaskLoop. Story start: one floor preflight per invocation (Docker answers, the box image exists or is built, the gate image exists)
and the card guard: a card that names only guarded paths is refused at the pick, for 0 USD. The spec guard's task check, `by_hand`,
lives here too. Story end, once per integration tip: the tip gated at its exact head (before the fill), this story's ended runs leave nothing on
the floor, then one digest comment."""
import sys
sys.dont_write_bytecode = True
import os
import re
import shutil
import signal
import subprocess
import time
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import core
import depcache
import escalation
import gatebox
import toolchain
from gaterun import REFILL, cache_miss, env_fault, one_block
from halt import Halt
from kitload import kit
from platform_gh import PlatformError
from scan import pr_text, tilde
from task_loop import RELEASE, Held, story_task
from workspace import Workspace, lock, repo_key

DEFAULT_BOX = "specter-box:0.2"  # specter_run.load_config's default box_image; operations_test.py pins the two equal
CONTAINER = Path(__file__).resolve().parent / "container"
TRACK = Path(__file__).resolve().parent.parent / "kit" / "scripts" / "track.py"  # the orchestrator's own copy, never the project's
RUN_ID = re.compile(r"\d{8}T\d{6}-(\d+)")  # core.Journal's run id as organize.py and specter_run.py name it: <UTC time>-<pid>
LEFT = re.compile(r"specter-(\d{8}T\d{6}-(\d{1,7}))-")  # a run's container, network or volume; 7 digits: any host pid, and os.kill never overflows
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


def buildable(tasks_md):
    """The numbers of the buildable tasks in tasks_md: neither the story-PR task nor a decision task."""
    items = core.task_items(tasks_md)
    last = story_task(items)
    return [n for n, _, item in items if n != last and "DECISION" not in item]


def by_hand(tasks_md, design_md, guarded):
    """([one line per buildable task that touches a guarded path], buildable task count). A task's paths are the backticked tokens
    of its design Touches and of its own line in tasks.md (#754: a task that only says so in its text); guarded(paths) is Workspace.guarded."""
    text = {n: item for n, _, item in core.task_items(tasks_md)}
    want = {n: re.findall(r"`([^`]+)`", (core.touches(design_md, n) or "") + " " + text[n])  # every token: a symbol is never a guard hit
            for n in buildable(tasks_md)}
    hits = set(guarded(sorted({p for ps in want.values() for p in ps}))) if any(want.values()) else set()
    return ([f"Task {n} touches {', '.join(dict.fromkeys(h))}: a by-hand task (the factory halts it on those paths)"
             for n, ps in sorted(want.items()) for h in [[p for p in ps if p in hits]] if h], len(want))


def alive(pid):
    """False only when no process has this pid: a reused pid keeps more, never less."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:  # EPERM: a process runs under that pid
        return True
    return True


class Operations:
    """Needs the organizer's plat, journal, cfg and dry."""
    def docker(self, *args, timeout=15):
        """The CompletedProcess of `docker <args>` in the environment the runs get (line.py's DOCKER_*), None when it cannot run."""
        env = core.child_env(*core.GATES_ENV_EXTRA)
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
            raise Refuse("no Docker answers", "colima start factory, detached as docs/run-the-factory.md (Before the first run, step 1) "
                         "shows, outside the agent's process tree (or set DOCKER_HOST to the profile's socket)")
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
    def main_tree(self, at=None):
        """(worktree, sha): a detached worktree of the default branch's tip in the owned clone (at `at`), removed on exit."""
        sha, owned, wt = self.plat.fetch("HEAD"), self.plat.owned(), at or self.plat.dir / "main"
        if not sha:
            raise PlatformError("the platform remote has no default branch")
        r = core._git(owned, "worktree", "add", "-q", "--detach", str(wt), sha)
        if r.returncode:
            raise PlatformError(f"git worktree add failed: {r.stderr.strip()}")
        try:
            yield wt, sha
        finally:
            core._git(owned, "worktree", "remove", "--force", str(wt))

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
                # `route.py` beside `x/route.py` names it, unless a root `route.py` exists (then the root file may be the target)
                paths -= {p for p in paths if "/" not in p and any(q.endswith("/" + p) for q in paths) and not os.path.exists(wt / p)}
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
            self.plat.issue = n  # a write reads the stop label on plat.issue, which organize sets only after choose()
            found = self.plat.find_comment(n, "organize", key)
            if not (found and found["body"].startswith(text + "\n\n<!--")):  # guard: ORCH_SELFTEST_ONLY=o30
                self.plat.post_comment(n, "organize", key, text, found)
        return True

    def tip_gates(self, s, f, pr, tip):
        """[REQ-V260-07] The story's tip gated at its exact head, before the fill: git merge-tree against the default tip first (a
        conflict runs nothing), then the default branch's Gates on a fresh export of tip in the gate container, the block posted on
        story PR pr as one bot comment keyed by tip and the exit code. Returns on green, else Held; a result posted at tip is reused,
        so the same tip never runs twice. Red is read first: a red tip is never taken for green. A conflict posts one line on pr.
        Red and a conflict hold with seat=False: a rerun meets the same result, so a seat's release would buy nothing ([REQ-V280-03])."""
        key, red = f"tip={tip}", f"read the gate output on the story PR; fix in a task, {RELEASE}"
        # a result is the marker our own comment ends with (Platform._body), never a marker line quoted inside a body
        end = re.compile(rf"\n<!-- specter:bot obj=gates {key} rc=([01]) -->\n?\Z")
        seen = {m[1] for c in self.plat._list(f"issues/{pr}/comments?per_page=100") if self.plat.is_our_bot(c.get("user"))
                for m in [end.search(c.get("body") or "")] if m}
        if "1" in seen:  # guard: ORCH_SELFTEST_ONLY=o30
            raise Held(s.n, f"the story's tip {tip[:12]} is red (its Gates block is on the story PR)", "gates", red, seat=False)
        if "0" in seen:  # guard: ORCH_SELFTEST_ONLY=o30
            return
        with self.main_tree(self.journal.root / "work" / self.journal.path.stem / "base") as (base, main):
            # v250's gates.py --head order, in core._git (gates.git inherits the environment): both commits, then merge-tree, whose
            # exit 1 is a conflict only once both resolved (a missing object exits 1 too)
            owned = self.plat.owned()
            bad = [x for x in (main, tip) if core._git(owned, "rev-parse", "--verify", "--quiet", "--end-of-options", x + "^{commit}").returncode]
            m = None if bad else core._git(owned, "merge-tree", "--write-tree", main, tip)
            if m and m.returncode == 1:  # guard: ORCH_SELFTEST_ONLY=o30
                if not self.plat.find_comment(pr, "gates-conflict", key):  # guard: ORCH_SELFTEST_ONLY=o30
                    self.plat.post_comment(pr, "gates-conflict", key, f"The story's tip {tip} conflicts with the default branch ({main[:12]}): "
                                           f"rebase orch/{f}/integration onto the default branch first; no gate ran.")
                raise Held(s.n, f"the story's tip {tip[:12]} conflicts with the default branch ({main[:12]}): no gate ran", "gates",
                           f"rebase orch/{f}/integration onto the default branch, {RELEASE}", seat=False)
            if bad or m.returncode:  # guard: ORCH_SELFTEST_ONLY=o30
                why = f"{', '.join(x[:12] for x in bad)} not a commit in the owned clone" if bad else m.stderr.strip()[-200:]
                raise Held(s.n, f"git merge-tree could not check the tip: {why}", "infra", f"fix the cause named in the reason, {RELEASE}")
            rc, text = self.tip_run(s, tip, base)
        lines = text.rstrip().splitlines()
        at = max(i for i, l in enumerate(lines) if l == "### Gates") if "### Gates" in lines else len(lines)
        shown = lines[at:at + 40] if rc == 0 else escalation.evidence(text) + [""] + lines[at:at + 40]
        word = "green" if rc == 0 else "red: the story holds at the build manager until a task fixes it"
        body = (f"Gates at the story tip {tip}: {word} (gates.py exit {rc}, in the gate container on a fresh export of the tip, with the "
                f"default branch's ({main[:12]}) gates.py and Gates table).\n\n" + escalation._fence("\n".join(shown)))
        self.plat.post_comment(pr, "gates", f"{key} rc={rc}", tilde(self.screen(s, body), os.environ.get("HOME", "")))
        if rc:  # guard: ORCH_SELFTEST_ONLY=o30
            raise Held(s.n, f"the story's tip {tip[:12]} is red (its Gates block is on the story PR)", "gates", red, seat=False)

    def tip_run(self, s, tip, base):
        """(0 or 1, the output) of one gate container on a fresh export of tip, base (the default tip) holding the trusted gates.py and
        table, under the refusal, export and output checks a task run's Gates.gates makes; Held on anything else, nothing posted."""
        rules = base / ".specs/steering/spec-rules.md"
        table = rules.read_text(errors="replace") if rules.is_file() else ""
        cmds, why = gatebox.gates(table, True, None, self.cfg.get("gate_docker"))  # runtime container: guarded is never read
        if why or not cmds:  # guard: ORCH_SELFTEST_ONLY=o30
            raise Held(s.n, why or "gates: no Gate/Command table with a command on the default branch", "decision",
                       f"fix the Gates table on the default branch, {RELEASE}", cause=escalation.IMPOSSIBLE)
        c, run = self.cfg, self.journal.path.stem
        dest, out, name = base.parent / "gates" / tip[:12], base.parent / f"gates-{tip[:12]}.out", f"specter-{run}-gates-tip"
        dest.parent.mkdir(parents=True, exist_ok=True)
        # the kinds gaterun.Gates.gates gives the same fault in a task run (v280 D2): one map, one rung
        hold = lambda why, kind: Held(s.n, f"gates at the story tip {tip[:12]}: {why} ({out})", kind, f"read the output named, {RELEASE}", out=out)
        env = {**core.child_env(*core.GATES_ENV_EXTRA), "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            jdk, node = toolchain.prep(base, f"{name}-toolchain", env, self.journal), toolchain.prep_node(base, f"{name}-node", env, self.journal)
            depcache.check(c, base, env, self.journal)  # v420: the project's gate cache, there and stamped
            gatebox.export(self.plat.owned(), tip, dest)
            cmd = gatebox.argv(name, c["gate_image"] or c["box_image"], c["box_memory"], c["gate_cpus"], base, dest, c["timeout_s"],
                               cache=c.get("gate_cache"), jdk=jdk, node=node, docker=bool(c.get("gate_docker")))  # v420: the project's cache
            with gatebox.sidecar(name, c, env):
                rc = gatebox.run(cmd, name, out, dest, c["timeout_s"], env)
            used = gatebox.disk_use(dest)
        except ValueError as e:
            raise Held(s.n, f"gates at the story tip: {e}", "decision", f"fix it on the default branch, {RELEASE}", cause=escalation.IMPOSSIBLE)
        except (OSError, RuntimeError) as e:
            raise hold(f"gate container: {e}", "infra")
        finally:
            shutil.rmtree(dest, ignore_errors=True)
        self.journal.write("tip_gates", tip=tip, rc=rc, output=str(out))
        text = out.read_text(errors="replace")
        if used > gatebox.EXPORT_MAX or rc is None:  # guard: ORCH_SELFTEST_ONLY=o30
            raise hold(f"the export grew to {used} bytes" if used > gatebox.EXPORT_MAX else f"timed out after {c['timeout_s']}s", "gate-limit")
        fault, miss = rc and env_fault(text), rc and cache_miss(text)
        if fault or miss:  # guard: ORCH_SELFTEST_ONLY=o30
            raise hold(f"environment: {escalation.clean(fault, 200)!r}", "docker") if fault else hold(f"gate cache miss: {miss!r}; {REFILL}", "infra")
        if rc == -signal.SIGXFSZ or rc and out.stat().st_size >= gatebox.OUT_MAX:  # guard: ORCH_SELFTEST_ONLY=o30
            raise hold(f"output over {gatebox.OUT_MAX} bytes", "gate-limit")
        if rc not in (0, 1):  # guard: ORCH_SELFTEST_ONLY=o30
            raise hold(f"gates exited {rc} (neither green nor red)", "unexpected")
        if rc == 0 and not one_block(text):  # guard: ORCH_SELFTEST_ONLY=o30
            raise hold("green output must end in exactly one Gates block", "tripwire")
        labels = [label for label, _ in kit("gates").gate_rows(table)]
        bad = rc == 0 and kit("ready").check_gates(text, labels, tip, True)["problems"]  # the block must name tip, clean, every row passed
        if bad:  # guard: ORCH_SELFTEST_ONLY=o30
            raise hold(f"the green block is not ready at the tip: {'; '.join(bad)[:300]}", "tripwire")
        return rc, text

    def story_runs(self, s, f):
        """(ended run ids, live run ids, task numbers of the live runs) of this story. A run id is the stem of a journal story_journals(s, f)
        picks, so another story's runs are out of reach; a stem not shaped like core.Journal's names nothing and is skipped."""
        ended, live, busy = [], [], set()
        for path, ev in self.story_journals(s, f):
            m = RUN_ID.fullmatch(path.stem)
            if not m:
                continue
            if alive(int(m[1])):  # guard: ORCH_SELFTEST_ONLY=o32
                live.append(path.stem)
                busy.update(e.get("n") for e in ev if e.get("event") == "task_start" and e.get("feature") == f)
            else:
                ended.append(path.stem)
        return ended, live, busy

    def orphan(self, name):
        """#820: True for a container, network or volume named after a run with no journal left (resume row 12 asks the maintainer to
        delete it) whose process is gone: no story's runs name it any more."""
        m = LEFT.match(name)
        if not m:
            return False
        if (self.journal.root / "journal" / f"{m[1]}.jsonl").exists():  # guard: ORCH_SELFTEST_ONLY=o30
            return False  # a run some story's cleanup reaches, once that story ends
        if alive(int(m[2])):  # guard: ORCH_SELFTEST_ONLY=o30
            return False  # a live run's, or a reused pid's: kept
        return True

    def cleanup(self, s, f):
        """[REQ-V260-08] (removed counts, kept lines, failed lines). Removes an ended run of this story's containers, networks, volumes and work
        dir (and the sandbox worktrees in it), and the containers, networks and volumes of any story's or repo's dead run with no journal left
        (orphan()); then the sandbox's orch/<f>/* branches but integration and a live run's, and its stale worktree registrations, under the
        sandbox lock. The journals stay. A failure is a line."""
        ended, live, busy = self.story_runs(s, f)
        done, kept, failed = Counter(), [], []

        def gone(what, name, r):
            if r is not None and r.returncode == 0:
                done[what] += 1
                self.journal.write("cleanup", what=what, name=name)
            else:
                failed.append(f"{what} {name}: {(r.stderr.strip()[-200:] or 'exit %d' % r.returncode) if r else 'docker did not answer'}")
                self.journal.write("cleanup_failed", what=what, name=name)

        ours = tuple(f"specter-{run}-" for run in ended)  # the dash: run 1-12 never reaches run 1-123
        orphan = self.orphan
        for what, ls, rm in (("container", ("ps", "-a", "--format", "{{.Names}}"), ("rm", "-fv")),  # -v: a gate sidecar's storage
                             ("network", ("network", "ls", "--format", "{{.Name}}"), ("network", "rm")),
                             ("volume", ("volume", "ls", "--format", "{{.Name}}"), ("volume", "rm"))):  # its tree volume
            r = self.docker(*ls)
            if r is None or r.returncode:
                failed.append(f"{what}s: docker did not list them")
                continue
            for name in r.stdout.split():
                if name.startswith(ours) or orphan(name):  # guard: ORCH_SELFTEST_ONLY=o32
                    gone(what, name, self.docker(*rm, name, timeout=60))
        listed = [Path(x[len("worktree "):]).resolve() for x in core._git(self.sandbox, "worktree", "list", "--porcelain").stdout.splitlines()
                  if x.startswith("worktree ")]
        for run in ended:
            d = self.journal.root / "work" / run
            if not os.path.lexists(d):
                continue
            if d.is_symlink() or not d.is_dir():  # resolved, a link could reach another run's worktrees
                failed.append(f"work dir {run}: not a directory, left")
                continue
            for wt in (w for w in listed if d.resolve() in w.parents):
                r = core._git(self.sandbox, "worktree", "remove", "--force", str(wt))
                if r.returncode:
                    failed.append(f"worktree {wt}: {r.stderr.strip()[-200:]}")
            try:
                shutil.rmtree(d)
                done["work dir"] += 1
                self.journal.write("cleanup", what="work dir", name=run)
            except OSError as e:
                failed.append(f"work dir {run}: {e.strerror or e}")
        fd, why = lock(f"sandbox-{repo_key(self.sandbox)}", f"the sandbox {self.sandbox}")
        if why:  # guard: ORCH_SELFTEST_ONLY=o32
            kept.append(f"local branches and worktree registrations, {why}")
        else:
            try:
                keep = {f"orch/{f}/integration", *(f"orch/{f}/task-{n}" for n in busy)}
                for b in core._git(self.sandbox, "branch", "--list", f"orch/{f}/*", "--format=%(refname:short)").stdout.split():
                    if b not in keep:  # guard: ORCH_SELFTEST_ONLY=o32
                        gone("branch", b, core._git(self.sandbox, "branch", "-D", b))
                core._git(self.sandbox, "worktree", "prune")
            finally:
                os.close(fd)
        if live:
            kept.append(f"everything of the live runs {', '.join(live)}")
        try:
            heads = [h[len("refs/heads/"):] for h in self.plat.heads(f"refs/heads/orch/{f}/")]
            kept.append(f"remote branches (listed, not deleted): {', '.join(heads) or 'none'}")
        except PlatformError as e:
            failed.append(f"remote branches: {e}")
        return done, kept + ["the journals"], failed

    def track(self, *args):
        """The stdout of the orchestrator's own track.py with the platform's token, or None when it fails."""
        try:
            r = subprocess.run([sys.executable, "-I", "-B", str(TRACK), *args, "--repo", self.plat.repo], cwd=self.plat.dir, env=self.plat._env(),
                               capture_output=True, text=True, timeout=300)
        except (OSError, subprocess.TimeoutExpired, PlatformError):
            return None
        return r.stdout.strip() if r.returncode == 0 else None

    def story_end(self, s, f):
        """[REQ-V260-08] [REQ-V260-09] Once per integration tip, after the fill: cleanup, then one comment with the digest, the counts
        and the final-review ask, on organize.status_issue when set, else on the card. The marker's `cleaned` then names the tip,
        so a rerun removes and posts nothing; a failed post leaves it unset, so the next run tries again."""
        tip = self.tip(s, f)[1]
        if s.m.get("cleaned") == tip:  # guard: ORCH_SELFTEST_ONLY=o32
            return
        done, kept, failed = self.cleanup(s, f)
        since = ("--since", s.at) if s.at else ()
        status, stale = self.track("--status", *since), self.track("--stale", "45m")
        pr, repo = s.m.get("story_pr"), self.plat.repo
        lines = [f"Story end at {tip[:12]}: this story's ended runs are cleaned up, and where things stand.", "",
                 f"- removed: {done['container']} containers, {done['network']} networks, {done['volume']} volumes, {done['work dir']} work dirs, "
                 f"{done['branch']} local branches", *[f"- kept: {k}" for k in kept], *[f"- failed: {x}" for x in failed], ""]
        if status is None or stale is None:  # guard: ORCH_SELFTEST_ONLY=o32
            hand = " ".join(["python3", ".specs/kit/scripts/track.py", "--status", *since, "--repo", repo])
            lines.append(f"- the digest failed: track.py exited non-zero; by hand: {hand}")
        else:
            lines += [f"Digest (`track.py --status {' '.join(since)}`):", escalation._fence(status), "",
                      "Quiet past 45 minutes (`track.py --stale 45m`):", escalation._fence(stale or "none")]
        lines += ["", f"- next: final review of #{pr}; command: python3 .specs/kit/scripts/pr_body.py fill --pr {pr} --repo {repo} "
                      "--gates <the posted block, saved> --review <file>; default: it waits, nothing merges without you"]
        text = tilde(self.screen(s, "\n".join(lines)), os.environ.get("HOME", ""))
        where, key = self.cfg.get("status_issue") or s.n, f"key={s.n}-digest"
        self.plat.post_comment(where, "organize", key, text, self.plat.find_comment(where, "organize", key))
        self.journal.write("story_end", issue=s.n, tip=tip, removed=dict(done), kept=len(kept), failed=len(failed), posted_on=where)
        s.m["cleaned"] = tip
        self.save(s)
