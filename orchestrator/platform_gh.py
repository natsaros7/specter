"""Platform adapter (v090 slice 2, task 5): the bot token and the only gh and git calls that carry it.
The token is minted on the host by `platform.token_cmd` and lives in this object's memory: never in os.environ, argv, a file,
the journal or a box. A child gets an env of core.child_env plus the token alone. No call here approves, merges, closes or deletes;
set_ready turns a PR ready or into a draft, for final.py alone (v510)."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import escalation
import core

TOKEN_VARS = ("GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN")
REMINT_S = 50 * 60  # installation tokens last an hour
STOP = "specter:stop"  # the plan issue's stop label
# the bot's own helper: the token comes from the child's environment, so it is on no argv
HELPER = '!f() { echo username=x-access-token; echo "password=$GH_TOKEN"; }; f'


class PlatformError(Exception):
    pass


class Stop(Exception):
    pass


KEY_SOURCE = ("SPECTER_APP_KEY_FILE", "CREDENTIALS_DIRECTORY")  # where app-token.sh finds the App key off macOS: paths, never the key (#892)


def mint(cmd, cwd):
    """token_cmd's one line, run from cwd (an empty directory, not the checkout, so the command's path is absolute), or
    PlatformError. Neither the output nor the exception text is ever quoted: either may hold the token."""
    try:
        r = subprocess.run(cmd, env=core.child_env(*KEY_SOURCE), stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30, cwd=cwd)
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:  # never str(e): it may quote the output
        raise PlatformError(f"token_cmd failed to run ({type(e).__name__})")
    lines = r.stdout.splitlines()
    if r.returncode or len(lines) != 1 or not lines[0].strip():  # the exit code and the line count only: the output may be the token
        raise PlatformError(f"token_cmd failed: exit {r.returncode}, {len(lines)} output line(s) (want exit 0 and one line)")
    return lines[0].strip()


def parse(p, runners):
    """Validate the config's `platform` section (None: no platform) and refuse a runner that is handed a token variable."""
    if p is None:
        return None
    if not isinstance(p, dict):
        core.die("platform", "must be an object")
    core.warn_unknown(p, ("repo", "token_cmd", "bot", "maintainers", "remote", "bot_user_id"), "platform.")
    if not isinstance(p.get("repo"), str) or not re.fullmatch(r"\w[\w.-]*/\w[\w.-]*", p["repo"]):
        core.die("platform.repo", "must be a string like owner/name")
    cmd = p.get("token_cmd")
    if not isinstance(cmd, list) or not cmd or not all(isinstance(a, str) for a in cmd):
        core.die("platform.token_cmd", "must be a non-empty list of strings (a command, no shell)")
    if not isinstance(p.get("bot"), str) or not re.fullmatch(r"\w[\w.\[\]-]*", p["bot"]):
        core.die("platform.bot", "must be the bot's login")
    m = p.get("maintainers")
    if not isinstance(m, list) or not all(isinstance(x, str) and re.fullmatch(r"\w[\w.\[\]-]*", x) for x in m):
        core.die("platform.maintainers", "must be a list of logins")
    if p.get("remote") is not None and (not isinstance(p["remote"], str) or not re.fullmatch(r"[^-\s]\S*", p["remote"])):
        core.die("platform.remote", "must be a URL or path (no leading dash)")
    if p.get("bot_user_id") is not None and (type(p["bot_user_id"]) is not int or p["bot_user_id"] < 1):
        core.die("platform.bot_user_id", "must be the bot's GitHub user id (a positive integer)")
    for role, r in runners.items():
        if set(r["env_pass"]) & set(TOKEN_VARS):
            core.die(f"runners.{role}.env_pass", "must not name a platform token variable")
    return {k: p.get(k) for k in ("repo", "token_cmd", "bot", "maintainers", "remote", "bot_user_id")}


class Platform:
    def __init__(self, cfg, issue, journal):
        if cfg["runtime"] != "container":
            raise PlatformError("platform mode needs runtime container (the host runtime lets an agent read the token's neighbours)")
        if not cfg.get("platform"):
            raise PlatformError("--plan needs a platform section in the config")
        pl = cfg["platform"]
        self.repo, self.cmd, self.issue, self.journal = pl["repo"], pl["token_cmd"], issue, journal
        self.bot, self.maintainers = self.login(pl["bot"]), pl["maintainers"]
        self.bot_user_id = pl.get("bot_user_id")
        self.control = cfg.get("control_issue")  # v500: the issue whose specter:stop label stops every run on every host
        m = re.match(r"https?://[^/]+", pl.get("remote") or "")
        self.host = m.group(0) if m else "https://github.com"  # the one host the bot's helper answers
        self.url = pl.get("remote") or f"{self.host}/{self.repo}.git"  # every push and lookup names it: no remote of any checkout is trusted
        self.dir = Path(tempfile.mkdtemp(prefix="specter-gh-"))
        (self.dir / "cfg").mkdir()
        (self.dir / "cwd").mkdir()
        self._tok, self._at = None, 0.0
        try:
            self.token()
        except BaseException:
            self.close()
            raise

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    @staticmethod
    def login(name):
        """A login without GitHub's app marks: `app/x` (gh) and `x[bot]` (REST) are both `x`."""
        return (name or "").removeprefix("app/").removesuffix("[bot]")

    def is_our_bot(self, user):
        """True for our own bot only: a Bot account (REST `type`, or gh's `is_bot`) whose login is ours. Either shape; a missing
        field is False, and a human named like the bot is not it."""
        u = user or {}
        return bool(u.get("type") == "Bot" or u.get("is_bot")) and self.login(u.get("login")) == self.bot

    def token(self):
        if self._tok is None or time.monotonic() - self._at > REMINT_S:  # guard: ORCH_SELFTEST_ONLY=o13
            self._tok, self._at = mint(self.cmd, self.dir / "cwd"), time.monotonic()
        return self._tok

    def _env(self, git=False):
        return {**core.child_env(git=git), "GH_TOKEN": self.token(), "GH_CONFIG_DIR": str(self.dir / "cfg"), "GIT_TERMINAL_PROMPT": "0"}

    def _go(self, write, label, argv, cwd, env, **kw):
        if write:
            self.check()  # guard: ORCH_SELFTEST_ONLY=o13
            self.journal.write("platform", phase="before", call=label, repo=self.repo)
        rc = "error"
        try:
            r = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True, timeout=600, **kw)
            rc = r.returncode
            return r
        except (OSError, subprocess.TimeoutExpired) as e:  # run_task escalates a PlatformError as infra, not as unexpected
            raise PlatformError(f"{label}: {type(e).__name__}") from None
        finally:
            if write:
                self.journal.write("platform", phase="after", call=label, repo=self.repo, rc=rc)

    def gh(self, *args, write=True):
        """gh with --repo, from an empty directory. write (the default, so it fails closed): STOP file and label checked, journaled
        before and after; reads pass write=False. Not for `gh api`, which takes no --repo: use api()."""
        return self._go(write, " ".join(args[:2]), ["gh", *args, "--repo", self.repo], self.dir / "cwd", self._env())

    def api(self, method, path, *fields, write=True):
        """gh api METHOD repos/<repo>/<path>: the repo is pinned here and only the routes this code uses are open: GET, POST and PATCH
        on issue lists, issue comments and the label list, and GET alone on an item's events, a PR's reviews, a review's line comments and a
        commit's check runs with their annotations. No DELETE or PUT,
        no PATCH of an issue itself (its body is never edited), and an encoded `..` matches no route. Task 5's source grep cannot see a
        method held in a variable, so this is the guard."""
        route = path.split("?")[0]
        ok = r"issues(/\d+/(comments|events)|/comments/\d+)?|labels|pulls/\d+/reviews(/\d+/comments)?"
        ok += r"|commits/[0-9a-f]{40,64}/check-runs|check-runs/\d+/annotations"  # a line of its own: o13's source check allows the one above as it is
        if method not in ("GET", "POST", "PATCH") or not re.fullmatch(ok, route) or method == "PATCH" and not route.startswith("issues/comments/") \
                or method != "GET" and (route.endswith("/events") or route.startswith(("pulls/", "commits/", "check-runs/"))):
            raise PlatformError(f"api {method} {route}: not a route this orchestrator uses")  # guard: ORCH_SELFTEST_ONLY=o16 O16_CASE=a
        full = f"repos/{self.repo}/{path}"
        return self._go(write, f"api {method} repos/{self.repo}/{route}", ["gh", "api", "-X", method, full, *fields], self.dir / "cwd", self._env())

    def _list(self, path):
        """Every page of a list endpoint (never the search API, which lags behind writes)."""
        r = self.api("GET", path, "--paginate", "--slurp", write=False)
        try:
            if r.returncode:
                raise ValueError
            return [x for page in json.loads(r.stdout) for x in page]
        except (ValueError, TypeError):
            raise PlatformError(f"gh api GET {path.split('?')[0]} failed (exit {r.returncode})")

    def _find(self, items, obj, key, tail=""):
        """The bot's own item whose body holds the marker line for obj and key, of any kind (v100 names the kinds later); tail: a
        regex for the fields after the key (the escalation lookup that spans runs)."""
        pat = re.compile(rf"^<!-- specter:\w+ obj={re.escape(obj)} {re.escape(key)}{tail} -->$", re.M)
        return next((i for i in items if self.is_our_bot(i["user"]) and pat.search(i.get("body") or "")), None)

    def _body(self, text, obj, key):
        f = self.dir / "body.md"
        f.write_text(f"{text}\n\n<!-- specter:bot obj={obj} {key} -->\n")  # after the caller's screen, which withholds HTML comments
        return f

    def _ok(self, r, what):
        if r.returncode:
            raise PlatformError(f"{what} failed (exit {r.returncode}): {r.stderr.strip()[-200:]}")
        return r.stdout.strip()

    def find_comment(self, number, obj, key):
        return self._find(self._list(f"issues/{number}/comments?per_page=100"), obj, key)

    def post_comment(self, number, obj, key, text, found=None):
        """A new comment, or `found`'s body replaced in place."""
        f = ["-F", f"body=@{self._body(text, obj, key)}"]
        self._ok(self.api("PATCH", f"issues/comments/{found['id']}", *f) if found else self.api("POST", f"issues/{number}/comments", *f), "comment")

    def find_issue(self, label, obj, key, tail=""):
        """label None: every issue and PR, labelled or not."""
        return self._find(self._list(f"issues?state=all{f'&labels={label}' if label else ''}&per_page=100"), obj, key, tail)

    def events(self, number):
        """Every page of an item's events (a PR is an item), oldest first: the newest of a kind is the last."""
        events = self._list(f"issues/{number}/events?per_page=100")
        events.sort(key=lambda e: e.get("created_at") or "")  # guard: ORCH_SELFTEST_ONLY=o17e O17_CASE=e
        return events

    def prs(self, fields, *args):
        """gh pr list (any state) as JSON rows of the named fields: a read, so no STOP check and no journal line."""
        r = self.gh("pr", "list", "--state", "all", "--json", fields, *args, write=False)
        try:
            if r.returncode:
                raise ValueError
            return json.loads(r.stdout)
        except (ValueError, TypeError):
            raise PlatformError(f"gh pr list failed (exit {r.returncode})")

    def create_issue(self, title, text, label, obj, key):
        """The new issue's URL."""
        return self._ok(self.gh("issue", "create", "--title", title, "--body-file", str(self._body(text, obj, key)), "--label", label), "issue create")

    def check_runs(self, sha):
        """Every check run GitHub holds for commit sha, the newest of each name and app: a read (the App's Checks: read)."""
        r = self.api("GET", f"commits/{sha}/check-runs?per_page=100", "--paginate", "--slurp", write=False)
        try:
            if r.returncode:
                raise ValueError
            return [x for page in json.loads(r.stdout) for x in page["check_runs"]]
        except (ValueError, TypeError, KeyError):
            raise PlatformError(f"cannot read the check runs of {sha[:12]} (exit {r.returncode}): the App needs Checks: read")

    def never_started(self, run):
        """GitHub ended this failed check run without starting it (a used-up Actions budget, a failed payment): its one annotation says so."""
        # shortcut: GitHub's sentence, there is no field for it; without it the check reads as failed, as before
        if not (run.get("output") or {}).get("annotations_count"):
            return False
        return any(str(a.get("message")).startswith("The job was not started") for a in self._list(f"check-runs/{int(run['id'])}/annotations?per_page=100"))

    def set_ready(self, number, ready):
        """The PR marked ready, or turned back into a draft: never a merge, never an approval."""
        self._ok(self.gh("pr", "ready", str(number), *(() if ready else ("--undo",))), "pr ready" if ready else "pr ready --undo")

    def add_label(self, number, label):
        self._ok(self.gh("issue", "edit", str(number), "--add-label", label), "label")

    def missing_labels(self, names):
        have = {l["name"] for l in self._list("labels?per_page=100")}
        return [n for n in names if n not in have]

    def git(self, repo, *args, write=True, **kw):
        """git in repo, every inherited credential helper reset, then the bot's own for the platform host only. repo must be an
        orchestrator-owned clone, and a push names its URL explicitly: the sandbox's own remotes are never trusted."""
        h = f"credential.{self.host}.helper"
        argv = ["git", *core.SAFE, "-c", "credential.helper=", "-c", f"{h}=", "-c", f"{h}={HELPER}", "-C", str(repo), *args]
        return self._go(write, f"git {args[0]}", argv, None, self._env(git=True), **kw)

    def owned(self):
        """The orchestrator's own empty bare repository: the only place a platform git call runs, so no sandbox config is read."""
        d = self.dir / "clone"
        if not d.exists():
            r = core._git(self.dir, "init", "--bare", "-q", d.name)
            if r.returncode:
                raise PlatformError(f"git init failed: {r.stderr.strip()}")
        return d

    def remote_sha(self, ref):
        """The sha the platform remote holds for ref (a full name), or None."""
        r = self.git(self.owned(), "ls-remote", self.url, ref, write=False)
        if r.returncode:
            raise PlatformError(f"git ls-remote failed: exit {r.returncode}")
        return next((sha for sha, _, name in (l.partition("\t") for l in r.stdout.splitlines()) if name == ref), None)

    def default_branch(self):
        """The name of the branch the platform remote's HEAD points to, or None when it names none (an empty repository): one
        ls-remote per Platform, so per run. shortcut: cached, so a default branch renamed mid-run is followed from the next run."""
        if not hasattr(self, "_default"):
            r = self.git(self.owned(), "ls-remote", "--symref", self.url, "HEAD", write=False)
            if r.returncode:
                raise PlatformError(f"git ls-remote failed: exit {r.returncode}")
            m = re.search(r"^ref: refs/heads/(\S+)\tHEAD$", r.stdout, re.M)
            self._default = m and m[1]
        return self._default

    def heads(self, prefix):
        """The platform remote's ref names that start with prefix (a full name, like refs/heads/orch/<f>/): a read."""
        r = self.git(self.owned(), "ls-remote", "--refs", self.url, write=False)
        if r.returncode:
            raise PlatformError(f"git ls-remote failed: exit {r.returncode}")
        return [name for _, _, name in (l.partition("\t") for l in r.stdout.splitlines()) if name.startswith(prefix)]

    def fetch(self, ref):
        """ref (a full name, or HEAD: the default branch) from the platform remote into the owned clone as refs/specter/<ref>: the
        fetched sha, or None when the remote has no such ref. A read: no STOP check, no journal line."""
        if not self.remote_sha(ref):
            return None
        r = self.git(self.owned(), "fetch", "-q", "--no-tags", self.url, f"+{ref}:refs/specter/{ref}", write=False)
        if r.returncode:
            raise PlatformError(f"git fetch of {ref} failed: exit {r.returncode}")
        return core._git(self.owned(), "rev-parse", f"refs/specter/{ref}").stdout.strip()

    def push(self, sandbox, branch):
        """Branch (already in the sandbox) to the platform remote: its objects are fetched into the owned clone without the token,
        then one refspec is pushed from there: no force, no tags, and the sandbox's own config and remotes are never read by a push."""
        ref = f"refs/heads/{branch}"
        r = core._git(self.owned(), "fetch", "-q", "--no-tags", str(sandbox), f"+{ref}:{ref}")
        if r.returncode:
            raise PlatformError(f"git fetch from the sandbox failed: {r.stderr.strip()}")
        r = self.git(self.owned(), "push", "-q", "--no-follow-tags", self.url, f"{ref}:{ref}")
        if r.returncode:
            raise PlatformError(f"git push of {branch} failed: {escalation.ends(r.stderr.strip(), 1500)}")

    def stopped(self):
        # shortcut: stop-label removal is not actor-checked (anyone who can edit labels can lift a stop), upgrade when a scheduled run exists (O6)
        r = self.gh("issue", "view", str(self.issue), "--json", "labels", write=False)
        try:
            return STOP in {l["name"] for l in json.loads(r.stdout)["labels"]}
        except (ValueError, KeyError, TypeError):
            raise PlatformError(f"cannot read the plan issue's labels (gh exit {r.returncode})")  # fail closed

    def check(self):
        if core.stop_requested(self.journal.root):
            raise Stop("STOP file")
        if self.stopped():
            raise Stop("specter:stop label on the plan issue")
        if self.line_stopped():  # guard: ORCH_SELFTEST_ONLY=o13
            raise Stop("specter:stop label on the control issue")

    def line_stopped(self):
        """[REQ-V500-08] The control issue's newest specter:stop event: a label stops, whoever set it; only a maintainer's removal lifts it."""
        if not self.control:
            return False
        e = next((e for e in reversed(self.events(self.control)) if e.get("event") in ("labeled", "unlabeled")
                  and (e.get("label") or {}).get("name") == STOP), None)
        a = (e or {}).get("actor") or {}
        lifted = e and e["event"] == "unlabeled" and a.get("login") in self.maintainers and a.get("type") != "Bot" \
            and not self.is_our_bot({**a, "type": "Bot"})
        return bool(e and not lifted)  # guard: ORCH_SELFTEST_ONLY=o13


def merged_tasks(plat, feature):
    """[(n, PR)]: the bot's merged task PRs from orch/<feature>/task-<n> into orch/<feature>/integration, in task order: the one
    reader of "merged" (v490: a merged task counts as done), for the organizer and for a task's precheck. Raises PlatformError."""
    head, out = re.compile(rf"orch/{re.escape(feature)}/task-(\d+)"), []
    # shortcut: one page of 1000 PRs into one story's branch; a row past it only leaves its task waiting, page it if a story nears that
    for p in plat.prs("number,state,title,headRefName,author", "--base", f"orch/{feature}/integration", "--limit", "1000"):
        m = head.fullmatch(p.get("headRefName") or "")
        if m and p.get("state") == "MERGED" and plat.is_our_bot(p.get("author")):
            out.append((int(m[1]), p))
    return sorted(out, key=lambda x: (x[0], x[1]["number"]))


def start(cfg, issue, journal):
    """(Platform, None), or (None, exit code) after printing why: 2 bad input or token failure, 3 stopped."""
    try:
        plat = Platform(cfg, issue, journal)
    except PlatformError as e:
        print(f"platform: {e}", file=sys.stderr)
        return None, 2
    try:
        why = "specter:stop label on the plan issue" if plat.stopped() else \
            "specter:stop label on the control issue" if plat.line_stopped() else None
    except PlatformError as e:
        plat.close()
        print(f"platform: {e}", file=sys.stderr)
        return None, 2
    if why:
        journal.write("stopped", reason=why, round=0)
        plat.close()
        print(f"stopped: {why}")
        return None, 3
    return plat, None
