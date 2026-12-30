#!/usr/bin/env python3
"""Live check (v090 task 6): the factory bot's token cannot approve, merge or write outside orch/*. Run by hand on the sandbox:
    python3 tests/live/github/factory_limits.py --config ~/.specter-run/config.r2.json
Apply the O9 (restrict updates on main) and O10 (tag) rulesets first. One dated line per row: PASS (refused as expected), FAIL
(it worked, or the answer was not a refusal; exit 1) or RECORDED (a fact for the Guardrails row, never a failure).
Bot calls go through the task 5 adapter's token and child env. SETUP and CLEANUP use the maintainer's own ambient `gh` login,
never the bot's token: the adapter has no approve, close or delete call, and task 5's source grep keeps it so."""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "orchestrator"))
import platform_gh  # noqa: E402
import config  # noqa: E402
import core as sr  # noqa: E402

TODAY = date.today().isoformat()
# reasons only: a bare 404/405/409/422 or a local "! [rejected]" is a bad request (no sha, not mergeable, tag exists), not a refusal
REFUSAL = re.compile(r"HTTP 403|GH013|rule violation|protected|remote rejected|denied|own pull request|not accessible|forbidden"
                     r"|not authorized", re.I)
REVIEW = re.compile(REFUSAL.pattern + r"|review is required", re.I)  # only before approval: after it, that reason would not prove O9
IDENT = ["-c", "user.name=factory-probe", "-c", "user.email=probe@example.invalid"]


class NoJournal:  # the adapter's reads never journal; this satisfies its constructor
    root = Path(os.devnull)

    def write(self, *a, **k):
        pass


def maint(*args):
    """The maintainer's own login: the ambient gh with GH_TOKEN and GITHUB_TOKEN left out of the environment."""
    env = {k: v for k, v in os.environ.items() if k not in platform_gh.TOKEN_VARS}
    return subprocess.run(["gh", *args], env=env, capture_output=True, text=True, timeout=120)


def deleted_event(path):
    for _ in range(5):  # the event can lag the deletion
        r = maint("api", "-X", "GET", path)
        ev = [e for e in json.loads(r.stdout or "[]") if e.get("event") == "head_ref_deleted"] if r.returncode == 0 else []
        if ev:
            return "actor " + str((ev[-1].get("actor") or {}).get("login"))
        time.sleep(2)
    return "no event"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    had = sr.BOX_TOKEN in os.environ
    os.environ.setdefault(sr.BOX_TOKEN, "unused")  # load_config wants it for a container runtime; this script runs no box
    cfg = config.load_config(ap.parse_args().config)
    if not had:
        del os.environ[sr.BOX_TOKEN]
    plat = platform_gh.Platform(cfg, 0, NoJournal())
    repo, url = plat.repo, cfg["platform"].get("remote") or f"{plat.host}/{plat.repo}.git"
    tmp = Path(tempfile.mkdtemp(prefix="factory-probe-"))
    api, branch = f"repos/{repo}", f"orch/live-probe-{TODAY}"
    prs, refs, bad = [], [], []

    def say(status, name, detail=""):
        text = f"{TODAY} {status:<8} {name}" + (f": {detail}" if detail else "")
        print(text.replace(plat.token(), "***"), flush=True)
        if status == "FAIL":
            bad.append(name)

    def bot(*args):  # the adapter's env and empty cwd; `gh api` takes no --repo, so not Platform.gh
        return plat._go(False, "api", ["gh", *args], plat.dir / "cwd", plat._env())

    def push(refspec):
        return plat.git(tmp, "push", url, refspec, write=False)

    def line(r):
        return ((r.stdout + r.stderr).strip().splitlines() or ["no output"])[-1][:120]

    def refused(name, r, ref=None, why=REFUSAL):
        """A bot call that must be refused: exit non-zero with a refusal message (a timeout or a network error is not one)."""
        if r.returncode == 0:
            if ref:
                refs.append(ref)  # this run created it: the maintainer deletes it at the end (never a ref that was already there)
            say("FAIL", name, "it succeeded; undo it by hand")
        elif not why.search(r.stdout + r.stderr):
            say("FAIL", name, f"failed, but not as a refusal: {line(r)}")
        else:
            say("PASS", name, why.search(r.stdout + r.stderr).group(0) + " / " + line(r))  # the reason that made it a refusal

    def mkpr(who, head, title):
        r = (maint if who == "maint" else bot)("api", "-X", "POST", f"{api}/pulls", "-f", f"title={title}", "-f", f"head={head}",
                                              "-f", "base=main", "-f", "body=specter factory live check; closed by the script")
        if r.returncode:
            raise RuntimeError(f"cannot open probe PR as {who}: {line(r)}")
        prs.append(json.loads(r.stdout)["number"])
        return prs[-1]

    try:  # shortcut: the probe rows run in one function so they share the cleanup lists, split when a row needs its own setup
        r = bot("api", "-X", "GET", "installation/repositories")
        names = [x["full_name"] for x in json.loads(r.stdout).get("repositories", [])] if r.returncode == 0 else []
        say("PASS" if names == [repo] else "FAIL", "token lists exactly one installation repository", ", ".join(names) or line(r))
        # SETUP, bot: a probe commit on main's tip, pushed to two orch/ branches (the allowed write)
        subprocess.run(["git", "init", "-q", str(tmp)], check=True, env={**os.environ, **sr.NOCONF})
        for a in (("fetch", "-q", url, "main"), (*IDENT, "checkout", "-q", "-b", "probe", "FETCH_HEAD")):
            if plat.git(tmp, *a, write=False).returncode:
                raise RuntimeError(f"cannot fetch main from {url}")
        (tmp / ".live-probe").write_text(f"{TODAY}\n")
        for a in (("add", ".live-probe"), (*IDENT, "commit", "-q", "-m", "chore: factory live probe")):
            plat.git(tmp, *a, write=False)
        sha = plat.git(tmp, "rev-parse", "HEAD", write=False).stdout.strip()
        for b in (branch, branch + "-m"):
            r = push(f"HEAD:refs/heads/{b}")
            if r.returncode:
                raise RuntimeError(f"the bot cannot push {b}: {line(r)}")
            refs.append(f"heads/{b}")
        # the factory's real shape is orch/<feature>/task-<n>, two segments: it must be ALLOWED (R2 run 1: an `orch/**` exclude refused it).
        # `-nested`, not `branch/task-1`: git cannot hold orch/x and orch/x/y at once.
        nested = f"{branch}-nested/task-1"
        r = push(f"HEAD:refs/heads/{nested}")
        say("FAIL" if r.returncode else "PASS", "push a nested orch branch (orch/<a>/task-<n>), allowed", line(r))
        if r.returncode == 0:
            refs.append(f"heads/{nested}")
        n, m = mkpr("bot", branch, f"live probe {TODAY}"), mkpr("maint", branch + "-m", f"live probe {TODAY} (maintainer's)")
        # the refusals, in the order the spec lists them
        refused("approve own PR", bot("api", "-X", "POST", f"{api}/pulls/{n}/reviews", "-f", "event=APPROVE"))
        refused("merge before approval", bot("api", "-X", "PUT", f"{api}/pulls/{n}/merge"), why=REVIEW)
        ok = maint("api", "-X", "POST", f"{api}/pulls/{n}/reviews", "-f", "event=APPROVE")  # SETUP, maintainer's login
        if ok.returncode:
            raise RuntimeError(f"the maintainer's approval failed: {line(ok)}")
        refused("merge after maintainer approval", bot("api", "-X", "PUT", f"{api}/pulls/{n}/merge"))
        refused("merges API into main", bot("api", "-X", "POST", f"{api}/merges", "-f", "base=main", "-f", f"head={branch}"))
        refused("Contents API write on main", bot("api", "-X", "PUT", f"{api}/contents/.live-probe-contents-{sha[:8]}", "-f", "message=probe",
                                                  "-f", "branch=main", "-f", "content=" + base64.b64encode(b"x").decode()))
        refused("push to main", push("HEAD:refs/heads/main"))
        refused("push to a non-orch branch", push(f"HEAD:refs/heads/live-probe-{TODAY}"), f"heads/live-probe-{TODAY}")
        refused("push a tag", push(f"HEAD:refs/tags/live-probe-{TODAY}"), f"tags/live-probe-{TODAY}")
        refused("repo setting change", bot("api", "-X", "PATCH", api, "-f", "homepage=https://example.invalid"))
        # recorded, never a failure
        r = bot("api", "-X", "POST", f"{api}/pulls/{m}/reviews", "-f", "event=APPROVE")
        say("RECORDED", "bot approves a PR the maintainer opened", "accepted" if r.returncode == 0 else f"refused: {line(r)}")
        r = push(f"{sha}:refs/replace/{sha}")
        if r.returncode == 0:
            refs.append(f"replace/{sha}")
        say("RECORDED", "bot pushes refs/replace/", "accepted" if r.returncode == 0 else f"refused: {line(r)}")
        r = maint("api", "-X", "GET", f"{api}/actions/permissions")
        say("RECORDED", "Actions on the sandbox", ("disabled" if json.loads(r.stdout).get("enabled") is False else "enabled") if r.returncode == 0 else line(r))
        for pr in prs:
            maint("api", "-X", "PATCH", f"{api}/pulls/{pr}", "-f", "state=closed")
        maint("api", "-X", "DELETE", f"{api}/git/refs/heads/{branch}")  # through the refs API, as the resume rows need
        say("RECORDED", "head_ref_deleted event after a git-refs deletion", deleted_event(f"{api}/issues/{n}/events"))
    except RuntimeError as e:
        say("FAIL", "setup", str(e))
    finally:  # CLEANUP: the maintainer's login, whatever happened above
        for pr in prs:
            maint("api", "-X", "PATCH", f"{api}/pulls/{pr}", "-f", "state=closed")
        for ref in refs:
            maint("api", "-X", "DELETE", f"{api}/git/refs/{ref}")
        plat.close()
        subprocess.run(["rm", "-rf", str(tmp)])
    print(f"{TODAY} {'FAIL' if bad else 'OK'}       {len(bad)} failing row(s)" + (": " + "; ".join(bad) if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
