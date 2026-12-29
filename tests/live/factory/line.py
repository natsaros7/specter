#!/usr/bin/env python3
"""line.py (v210 task 3, decision Q3): the hand driver of the organizer. Runs orchestrator/organize.py until it exits with anything but
4; on 4 it merges the task PR named on organize's last line with the unchanged merge bar, as the caller's gh login, from --clone.
An exit 0 whose last line is `next-pick: --past <issues>` (a story only the maintainer moves) starts organize again past those.
Usage: python3 tests/live/factory/line.py --config FILE --sandbox DIR --clone DIR
--clone: a clone of platform.repo (its origin is platform.remote when set) at origin/<default branch> with a clean tree, neither
the sandbox nor a worktree of it; checked before organize runs and again before each merge. organize gets the run's env names
(ENV_ALLOW, the box token, GATES_ENV_EXTRA, every runner's env_pass), never a platform token, and an empty GH_CONFIG_DIR.
Exit: organize's own exit code; 1 a refused merge, or an exit 3 whose --audit still fails after five tries (the task PR is
commented and labelled specter:escalated, one line goes on the picked issue); 2 a bad clone, config or PR.
shortcut: the driver lives under tests/live/ while the factory has no schedule; move it beside the tick when the schedule story lands"""
import sys
sys.dont_write_bytecode = True
import argparse
import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

ORCH = Path(__file__).resolve().parents[3] / "orchestrator"
sys.path.insert(0, str(ORCH))
from core import BOX_TOKEN, ENV_ALLOW, GATES_ENV_EXTRA  # noqa: E402
from platform_gh import TOKEN_VARS  # noqa: E402

LAST = re.compile(r"bar-merge: #(\d+) feature=([a-z0-9][a-z0-9-]*)")
STORY = re.compile(r"story #(\d+): ")
PAST = re.compile(r"next-pick: --past (\d+(?:,\d+)*)")  # organize's last line on exit 0: only the maintainer moves that story
RUNG = "- rung: inspection manager (until the seat exists: the session acting in it)"


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def organize_env(raw):
    """The names run_role passes (ENV_ALLOW, the box token, the docker endpoint, every runner's env_pass), never a platform token."""
    passed = {n for r in (raw.get("runners") or {}).values() if isinstance(r, dict) for n in r.get("env_pass") or [] if isinstance(n, str)}
    names = (set(ENV_ALLOW) | {BOX_TOKEN} | set(GATES_ENV_EXTRA) | passed) - set(TOKEN_VARS)
    env = {k: os.environ[k] for k in names if k in os.environ}
    env["GH_CONFIG_DIR"] = tempfile.mkdtemp(prefix="line-gh-")  # empty: organize's gh never finds the caller's stored login
    return env


def check_clone(clone, plat, sandbox):
    """None when clone may run the bar, else why not."""
    top = git(clone, "rev-parse", "--show-toplevel").stdout.strip()
    if not top or Path(top).resolve() != Path(clone).resolve():
        return f"{clone} is not the top of a git clone"
    common = lambda d: (Path(d) / git(d, "rev-parse", "--git-common-dir").stdout.strip()).resolve()
    if git(sandbox, "rev-parse", "--git-common-dir").returncode == 0 and common(clone) == common(sandbox):  # guard: ORCH_SELFTEST_ONLY=o32
        return "the clone is the sandbox or a worktree of it"
    repo = plat["repo"]
    urls = [plat["remote"]] if plat.get("remote") else [f"{h}{repo}{g}" for h in ("https://github.com/", "git@github.com:") for g in ("", ".git")]
    if git(clone, "remote", "get-url", "origin").stdout.strip() not in urls:
        return f"its origin is not {urls[0]}"
    if git(clone, "fetch", "-q", "origin").returncode:
        return "git fetch origin failed"
    m = re.match(r"ref: refs/heads/(\S+)\tHEAD", git(clone, "ls-remote", "--symref", "origin", "HEAD").stdout)
    tip = m and git(clone, "rev-parse", f"refs/remotes/origin/{m[1]}").stdout.strip()
    if not tip or git(clone, "rev-parse", "HEAD").stdout.strip() != tip:  # guard: ORCH_SELFTEST_ONLY=o32
        return f"its HEAD is not origin/{m[1] if m else '<default branch>'}"
    if git(clone, "status", "--porcelain").stdout.strip():  # guard: ORCH_SELFTEST_ONLY=o32
        return "its tree is not clean"
    return None


def refuse(gh, repo, pr, story, why):
    """The refusal on the task PR (a comment and specter:escalated, so the organizer holds that task) and one line on the picked issue."""
    text = f"The merge bar did not land this PR: {why}. Read its output in the driver's log.\n\n{RUNG}"
    for args in (("pr", "comment", pr, "--repo", repo, "--body", text), ("pr", "edit", pr, "--repo", repo, "--add-label", "specter:escalated"),
                 ("issue", "comment", story or "", "--repo", repo, "--body", f"Task PR #{pr} held by the driver: {why}. {RUNG[2:]}")):
        if args[2] and subprocess.run([*gh, *args]).returncode:
            print(f"line: gh {args[0]} {args[1]} failed: do it by hand", file=sys.stderr)
    print(f"line: PR #{pr}: {why}; labelled specter:escalated", file=sys.stderr)
    return 1


def drive(organize, merge, gh, clone, raw, sandbox, sleep=time.sleep, config=None):
    """organize, then on its exit 4 the merge bar, until organize exits with anything else (its code) or a merge is refused (1)."""
    plat, env = raw["platform"], organize_env(raw)
    repo = plat["repo"]
    # track.py reads the board from its --config's "queue" key; without it, its default config names another board
    track = ["--config", str(config)] if "queue" in raw and config else ["--skip-track"]
    past = ""  # the stories this start saw waiting on the maintainer: organize passes them by and carries the next pick
    while True:
        why = check_clone(clone, plat, sandbox)
        if why:
            print(f"line: --clone: {why}", file=sys.stderr)
            return 2
        with tempfile.TemporaryFile("w+") as out:
            rc = subprocess.run([*organize, *(("--past", past) if past else ())], env=env, stdout=out).returncode
            out.seek(0)
            text = out.read()
        sys.stdout.write(text)
        lines = text.strip().splitlines()
        more = PAST.fullmatch(lines[-1]) if rc == 0 and lines else None
        if more and len(more[1]) > len(past):  # one more story named: the list only grows, so this ends
            past = more[1]
            continue
        if rc != 4:
            return rc
        past = ""  # after a merge the waiting stories are read again: the maintainer may have moved one
        m, story = LAST.fullmatch(lines[-1] if lines else ""), next((x[1] for x in map(STORY.match, reversed(lines)) if x), None)
        v = subprocess.run([*gh, "pr", "view", m[1], "--repo", repo, "--json", "state,headRefName,baseRefName"], capture_output=True, text=True) if m else None
        try:
            pr = json.loads(v.stdout) if v and not v.returncode else {}
        except ValueError:
            pr = {}
        f = m and m[2]
        if not (pr.get("state") == "OPEN" and re.fullmatch(rf"orch/{f}/task-\d+", pr.get("headRefName") or "")  # guard: ORCH_SELFTEST_ONLY=o32
                and pr.get("baseRefName") == f"orch/{f}/integration"):
            print(f"line: refusing {lines[-1] if lines else 'an empty organize output'!r}: not an open task PR into its integration branch", file=sys.stderr)
            return 2
        why = check_clone(clone, plat, sandbox)
        if why:
            print(f"line: --clone: {why}", file=sys.stderr)
            return 2
        rc = subprocess.run([*merge, m[1], "--repo", repo, *track], cwd=clone).returncode
        if rc == 3:
            for i in range(5):
                if subprocess.run([*merge, "--audit", "--repo", repo, *track], cwd=clone).returncode == 0:
                    rc = 0
                    break
                if i < 4:
                    sleep(30)
        if rc:
            return refuse(gh, repo, m[1], story, f"merge_bar.py exit {rc}" + (" and its --audit still fails after five tries" if rc == 3 else ""))


def main(argv=None):
    p = argparse.ArgumentParser(prog="line.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--sandbox", type=Path, required=True)
    p.add_argument("--clone", type=Path, required=True)
    a = p.parse_args(argv)
    try:
        raw = json.loads(a.config.read_text())
        if not isinstance(raw.get("platform"), dict) or not isinstance(raw["platform"].get("repo"), str):
            raise ValueError("no platform.repo")
    except (OSError, ValueError, AttributeError) as e:
        print(f"line: --config: {e}", file=sys.stderr)
        return 2
    organize = [sys.executable, str(ORCH / "organize.py"), "--config", str(a.config.resolve()), "--sandbox", str(a.sandbox.resolve())]
    return drive(organize, merge_cmd(a.clone), ["gh"], a.clone.resolve(), raw, a.sandbox.resolve(), config=a.config.resolve())


def merge_cmd(clone):
    """The project's own installed merge bar: every target repo has `.specs/kit/` (specter through its link), only specter has `kit/`."""
    return [sys.executable, str(clone.resolve() / ".specs/kit/scripts/merge_bar.py")]


if __name__ == "__main__":
    sys.exit(main())
