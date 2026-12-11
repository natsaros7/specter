"""The gh plumbing track.py's commands share: one `gh api` runner, GraphQL with typed variables, the GraphQL budget check,
the label check and writes, and the REST reads and writes for milestones and sub-issues. Python 3.8+, stdlib and the gh CLI;
no CLI of its own (track.py is the command). Every value goes to gh as an argv item, never through a shell.
"""
import json
import shlex
import subprocess
from urllib.parse import quote

GQL_MIN = 100  # GraphQL points a run needs left; an audit of 262 issues costs about 10


class Fail(Exception):
    pass


def gh(*args, dry=False):
    """Run `gh api ...`; its JSON output parsed (None when empty). dry: print the command instead (writes only)."""
    cmd = ["gh", *map(str, args)]
    if dry:
        print(shlex.join(cmd))
        return None
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Fail("gh failed: %s" % e)
    if r.returncode:
        raise Fail("%s exited %d: %s" % (shlex.join(cmd[:4]), r.returncode, r.stderr.strip()[-300:]))
    try:
        return json.loads(r.stdout) if r.stdout.strip() else None
    except ValueError:
        raise Fail("%s printed no JSON" % shlex.join(cmd[:4]))


def gql(query, dry=False, **v):
    """The `data` of one GraphQL call (None when dry); str variables go as strings, ints as ints."""
    vars_ = [x for k, val in v.items() for x in ("-F" if isinstance(val, int) else "-f", "%s=%s" % (k, val))]
    d = gh("api", "graphql", "-f", "query=" + query, *vars_, dry=dry)
    return None if dry else d["data"]


def preflight():
    try:
        left = gh("api", "rate_limit")["resources"]["graphql"]["remaining"]
    except (Fail, KeyError, TypeError):
        return  # shortcut: a failed read of the limit does not stop the run, the GraphQL call fails loudly itself
    if left < GQL_MIN:
        raise Fail("only %d GraphQL points left (want %d): wait for the reset (gh api rate_limit)" % (left, GQL_MIN))


def check_labels(repo, want, what):
    """Once per run: the repo has every label in want, else nothing is written and the create lines are printed."""
    names, page = set(), 1
    while True:
        got = gh("api", "repos/%s/labels?per_page=100&page=%d" % (repo, page)) or []
        names |= {l["name"] for l in got}
        if len(got) < 100:
            break
        page += 1
    missing = [l for l in want if l not in names]
    if missing:  # the column write would land and the label write fail: check first, change nothing
        creates = (shlex.join(["gh", "label", "create", l, "-R", repo]) for l in missing)
        raise Fail("the repo lacks %s; nothing changed. Create them:\n" % what + "\n".join(creates))


def edit_labels(repo, n, add, remove, dry):
    base = "repos/%s/issues/%d/labels" % (repo, n)
    if add:
        gh("api", "-X", "POST", base, *[x for l in add for x in ("-f", "labels[]=" + l)], dry=dry)
    for l in remove:
        gh("api", "-X", "DELETE", base + "/" + quote(l, safe=""), dry=dry)


def chunks(xs, n):
    return [xs[i:i + n] for i in range(0, len(xs), n)]


def read(path, flag):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, ValueError) as e:
        raise Fail("%s: %s" % (flag, e))


def milestones(repo, titles):
    """{title: number} of the open milestones for titles; Fail on one that is not open. shortcut: 100 milestones read."""
    have = {m["title"]: m["number"] for m in gh("api", "repos/%s/milestones?state=open&per_page=100" % repo) or []} if titles else {}
    unknown = sorted(set(titles) - set(have))
    if unknown:
        raise Fail("no open milestone %s in %s; nothing written" % (", ".join(unknown), repo))
    return have


def parent_milestone(repo, p):
    return (gh("api", "repos/%s/issues/%d" % (repo, p))["milestone"] or {}).get("number")


def sub_issues(repo, p):
    return gh("api", "repos/%s/issues/%d/sub_issues?per_page=100" % (repo, p)) or []


def link(repo, p, rid, move, dry):
    gh("api", "-X", "POST", "repos/%s/issues/%d/sub_issues" % (repo, p), "-F", "sub_issue_id=%s" % rid,
       *(["-F", "replace_parent=true"] if move else []), dry=dry)
