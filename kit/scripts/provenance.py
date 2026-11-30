#!/usr/bin/env python3
"""Check a PR's provenance: the head it merges is the head that was reviewed and gated. Python 3.8+, stdlib, git 2.38+
and the gh CLI.

Usage: python3 .specs/kit/scripts/provenance.py PR [--repo OWNER/NAME] [--base-ref REF]
       run it in a clone that has the PR's commits (git fetch origin pull/<PR>/head) and a fresh REF
       REF defaults to origin/<the PR's base branch>

It reads headRefOid and the PR body's last "Reviewed at <sha>" and last "re-run by the controller at <sha>" (or
"Gates re-run ... at <sha>") with `gh pr view`. It passes when the gated SHA is the head, and the reviewed SHA is the
head too or every commit after it is a clean merge of the base: the walk along first parents from the head reaches the
reviewed commit through merge commits only, each with a second parent in REF and a tree that is exactly what
`git merge-tree` makes of its two parents (no conflict, no extra edit). The reviewed commits are then unchanged byte for
byte, which is what `git range-diff` would show for this shape, so none is run. Gates must still run at the head: a merge
can break what both sides passed alone.
The PR body is untrusted: it is only searched for hex SHAs, which git resolves. git merge-tree writes tree objects into
the clone's object store; nothing else is written.
Exit 0: provenance holds. Exit 1: it does not, reason on stdout. Exit 2: bad argument, a gh or git failure, or a SHA
this clone does not have.
"""
import argparse
import json
import re
import subprocess
import sys

REVIEWED = re.compile(r"\breviewed at\s+`?([0-9a-f]{7,40})\b", re.I)
GATED = re.compile(r"(?:\bre-run by the controller at|\bgates re-run\b[^\n]*?\bat)\s+`?([0-9a-f]{7,40})\b", re.I)
REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9._-]{1,100}")


class Fail(Exception):
    pass


def run(cmd, ok=(0,)):
    """(returncode, stdout) of cmd; Fail on a return code outside ok."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Fail("%s failed: %s" % (cmd[0], e))
    if r.returncode not in ok:
        raise Fail("%s exited %d: %s" % (" ".join(cmd[:3]), r.returncode, r.stderr.strip()[-300:]))
    return r.returncode, r.stdout.strip()


def git(*args, ok=(0,)):
    return run(["git", *args], ok)


def commit(rev, what):
    rc, out = git("rev-parse", "--verify", "--quiet", "--end-of-options", rev + "^{commit}", ok=(0, 1))
    if rc:
        raise Fail("%s %s is not a commit in this clone (fetch it: git fetch origin pull/<PR>/head)" % (what, rev))
    return out


def check(pr, repo, base_ref):
    """(True, why) or (False, why)."""
    _, out = run(["gh", "pr", "view", str(pr), "--json", "body,headRefOid,baseRefName", *repo])
    try:
        v = json.loads(out)
        body, head, base = v["body"] or "", v["headRefOid"], v["baseRefName"]
    except (ValueError, KeyError, TypeError) as e:
        raise Fail("unexpected gh output: %s" % e)
    rv, gt = REVIEWED.findall(body), GATED.findall(body)
    if not rv:
        return False, 'no "Reviewed at <sha>" line in the PR body'
    if not gt:
        return False, 'no "re-run by the controller at <sha>" (or "Gates re-run ... at <sha>") line in the PR body'
    head = commit(head, "the head")
    reviewed, gated = commit(rv[-1], "the reviewed SHA"), commit(gt[-1], "the gated SHA")
    ref = commit(base_ref or "origin/" + base, "the base ref")
    s = lambda x: x[:10]
    if gated != head:
        return False, "gates ran at %s, the head is %s: re-run them at the head" % (s(gated), s(head))
    if reviewed == head:
        return True, "reviewed and gated at the head %s" % s(head)
    if git("merge-base", "--is-ancestor", reviewed, head, ok=(0, 1))[0]:
        return False, "the head %s does not contain the reviewed commit %s: review it again" % (s(head), s(reviewed))
    chain = git("rev-list", "--first-parent", "%s..%s" % (reviewed, head))[1].split()
    for c in chain:
        parents = git("rev-list", "--parents", "-n", "1", c)[1].split()[1:]
        if len(parents) != 2:
            return False, "%s after the review is not a merge: it was never reviewed" % s(c)
        if git("merge-base", "--is-ancestor", parents[1], ref, ok=(0, 1))[0]:
            return False, "%s merges %s, which is not in %s" % (s(c), s(parents[1]), base_ref or "origin/" + base)
        rc, tree = git("merge-tree", "--write-tree", parents[0], parents[1], ok=(0, 1))
        if rc:
            return False, "%s resolves a conflict: review the resolution" % s(c)
        if tree.splitlines()[0] != git("rev-parse", c + "^{tree}")[1]:
            return False, "%s changes more than a clean merge would: review it" % s(c)
    if git("rev-parse", chain[-1] + "^1")[1] != reviewed:
        return False, "the head reaches the reviewed commit %s only through a merged branch" % s(reviewed)
    return True, "reviewed at %s, then only %d clean merge(s) of %s up to the head %s" % (s(reviewed), len(chain), base, s(head))


def main(argv=None):
    p = argparse.ArgumentParser(prog="provenance.py", description="Check that a PR's head is the reviewed and gated head.")
    p.add_argument("pr", type=int)
    p.add_argument("--repo")
    p.add_argument("--base-ref")
    a = p.parse_args(argv)
    if a.pr <= 0 or (a.repo is not None and not REPO.fullmatch(a.repo)):
        p.error("PR wants a positive number, --repo OWNER/NAME")
    try:
        good, why = check(a.pr, ["-R", a.repo] if a.repo else [], a.base_ref)
    except Fail as e:
        print("provenance: %s" % e, file=sys.stderr)
        return 2
    print("provenance: %s #%d: %s" % ("PASS" if good else "FAIL", a.pr, why))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
