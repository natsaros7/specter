#!/usr/bin/env python3
"""Move an issue's status label and its GitHub Project board column in one call, or audit the two. Python 3.8+, stdlib
and the gh CLI.

Usage: python3 .specs/kit/scripts/track.py [BOARD] [--repo OWNER/NAME] [--dry-run] ISSUE STATUS
       python3 .specs/kit/scripts/track.py [BOARD] [--repo OWNER/NAME] --audit
       BOARD = --owner LOGIN --project N, else the "queue" key of --config FILE (default ~/.specter-run/config.json):
       {"queue": {"owner": "<login>", "project": <number>}}
       STATUS = backlog, progress, review, waiting, blocked or done; --repo defaults to gh's current repo

A move sets the board's Status column to the one option whose name contains STATUS (case-insensitive), adding the issue
to the board first when it is missing, and sets the label in LABELS (done and backlog have none), removing every other
`status: ` label. Field and option ids come from `gh project field-list` on every run. --dry-run runs the reads and
prints the writes instead of running them.

--audit is read-only. It prints one line per mismatch among the repo's issues: open and not on the board; a column that
disagrees with the status label (no label means Backlog); closed but not in Done; Blocked while every blocker is closed.
Blockers are the #n on any line that says "blocked by", in the body or a comment (best effort). Other repos' items are
ignored, and so is a closed issue that is not on the board.
Exit 0: moved, or no mismatch. Exit 1: mismatches. Exit 2: bad argument or config, or a gh failure, message on stderr.
"""
import argparse
import json
import os
import re
import shlex
import subprocess
import sys

STATUSES = ("backlog", "progress", "review", "waiting", "blocked", "done")
LABELS = {"progress": "status: in progress", "review": "status: in review", "waiting": "status: waiting on maintainer",
          "blocked": "status: blocked"}
OWNER = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}")  # a GitHub login: also never an option to gh
REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9._-]{1,100}")
BLOCKED = re.compile(r"^.*\bblocked by\b.*$", re.I | re.M)
LIMIT = 1000  # shortcut: one page of issues and items; past it the script refuses rather than miss some, paginate then


class Fail(Exception):
    pass


def gh(*args, dry=False):
    """Run gh; its JSON output parsed, or None when it prints nothing. dry: print the command instead (writes only)."""
    cmd = ["gh", *map(str, args)]
    if dry:
        print(shlex.join(cmd))
        return None
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Fail("gh failed: %s" % e)
    if r.returncode:
        raise Fail("%s exited %d: %s" % (shlex.join(cmd), r.returncode, r.stderr.strip()[-300:]))
    try:
        return json.loads(r.stdout) if r.stdout.strip() else None
    except ValueError:
        raise Fail("%s printed no JSON" % shlex.join(cmd))


def target(a):
    """(owner, project) from the flags, else from the config's queue key."""
    owner, project = a.owner, a.project
    if owner is None or project is None:
        try:
            with open(os.path.expanduser(a.config)) as f:
                q = json.load(f).get("queue")
        except (OSError, ValueError, AttributeError):
            q = None
        q = q if isinstance(q, dict) else {}
        owner = q.get("owner") if owner is None else owner
        project = q.get("project") if project is None else project
    if not (isinstance(owner, str) and OWNER.fullmatch(owner) and type(project) is int and project > 0):
        raise Fail('no board: pass --owner and --project, or add "queue": {"owner": "<login>", "project": <number>} to ' + a.config)
    return owner, project


def board(owner, project):
    """(project id, Status field id, {option name: id}, {issue url: (item id, column)})."""
    fields = gh("project", "field-list", project, "--owner", owner, "--format", "json")["fields"]
    status = next((f for f in fields if f.get("name") == "Status" and f.get("options")), None)
    if status is None:
        raise Fail("project %d has no Status field with options" % project)
    pid = gh("project", "view", project, "--owner", owner, "--format", "json")["id"]
    raw = gh("project", "item-list", project, "--owner", owner, "--format", "json", "--limit", LIMIT)
    if raw.get("totalCount", 0) > len(raw["items"]):
        raise Fail("the board has %d items, gh returned %d" % (raw["totalCount"], len(raw["items"])))
    items = {i["content"]["url"]: (i["id"], i.get("status") or "No status") for i in raw["items"] if (i.get("content") or {}).get("url")}
    return pid, status["id"], {o["name"]: o["id"] for o in status["options"]}, items


def column(options, status):
    hits = [n for n in options if status in n.lower()]
    if len(hits) != 1:
        raise Fail("want one Status option containing %r, found %d: %s" % (status, len(hits), ", ".join(options)))
    return hits[0]


def move(a, owner, project, repo):
    issue = gh("issue", "view", a.issue, "--json", "number,url,labels", *repo)
    pid, fid, options, items = board(owner, project)
    col = column(options, a.status)
    item = items.get(issue["url"], (None,))[0]
    if item is None:
        added = gh("project", "item-add", project, "--owner", owner, "--url", issue["url"], "--format", "json", dry=a.dry_run)
        item = added["id"] if added else "<new item id>"
    gh("project", "item-edit", "--id", item, "--project-id", pid, "--field-id", fid, "--single-select-option-id", options[col], dry=a.dry_run)
    have = [l["name"] for l in issue["labels"]]
    want = LABELS.get(a.status)
    edit = [x for l in ([want] if want and want not in have else []) for x in ("--add-label", l)]
    edit += [x for l in have if l.startswith("status: ") and l != want for x in ("--remove-label", l)]
    if edit:
        gh("issue", "edit", a.issue, *edit, *repo, dry=a.dry_run)
    print("#%d: column %s, label %s%s" % (a.issue, col, want or "none", " (dry run)" if a.dry_run else ""))
    return 0


def blockers(n, repo):
    v = gh("issue", "view", n, "--json", "body,comments", *repo)
    texts = [v.get("body") or ""] + [c.get("body") or "" for c in v.get("comments") or []]
    return sorted({int(m) for t in texts for line in BLOCKED.findall(t) for m in re.findall(r"#(\d+)", line)})


def audit(owner, project, repo):
    _, _, options, items = board(owner, project)
    issues = gh("issue", "list", "--state", "all", "--limit", LIMIT, "--json", "number,state,labels,url", *repo)
    if len(issues) >= LIMIT:
        raise Fail("the repo has %d or more issues" % LIMIT)
    state = {i["number"]: i["state"] for i in issues}
    by_label = {LABELS[s]: column(options, s) for s in LABELS}
    backlog, blocked, done = column(options, "backlog"), column(options, "blocked"), column(options, "done")
    bad = []
    for i in sorted(issues, key=lambda i: i["number"]):
        n, col = i["number"], items.get(i["url"], (None, None))[1]
        labels = [l["name"] for l in i["labels"] if l["name"].startswith("status: ")]
        if i["state"] != "OPEN":
            if col is not None and col != done:
                bad.append("#%d closed, but in column %s" % (n, col))
            continue
        if col is None:
            bad.append("#%d open, but not on the board" % n)
            continue
        if len(labels) > 1 or any(l not in by_label for l in labels):
            bad.append("#%d status labels %s: want one of %s" % (n, ", ".join(labels), ", ".join(by_label)))
        elif col != (by_label[labels[0]] if labels else backlog):
            bad.append("#%d in column %s, but %s" % (n, col, "labelled " + labels[0] if labels else "has no status label"))
        if col == blocked or LABELS["blocked"] in labels:
            b = blockers(n, repo)
            if b and all(state.get(x, "OPEN") != "OPEN" for x in b):
                bad.append("#%d blocked, but every blocker is closed: %s" % (n, ", ".join("#%d" % x for x in b)))
    print("\n".join(bad + ["track: %d mismatch(es) among %d issues" % (len(bad), len(issues))]))
    return 1 if bad else 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="track.py", description="Set an issue's status label and board column, or audit them.")
    p.add_argument("issue", nargs="?", type=int)
    p.add_argument("status", nargs="?", choices=STATUSES)
    p.add_argument("--audit", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--owner")
    p.add_argument("--project", type=int)
    p.add_argument("--config", default="~/.specter-run/config.json")
    p.add_argument("--repo")
    a = p.parse_args(argv)
    if a.audit == (a.issue is not None) or (a.issue is not None and (a.status is None or a.issue <= 0)):
        p.error("give ISSUE STATUS, or --audit alone")
    if a.repo is not None and not REPO.fullmatch(a.repo):
        p.error("--repo wants OWNER/NAME")
    try:
        owner, project = target(a)
        repo = ["-R", a.repo] if a.repo else []
        return audit(owner, project, repo) if a.audit else move(a, owner, project, repo)
    except Fail as e:
        print("track: %s" % e, file=sys.stderr)
    except (KeyError, TypeError, AttributeError, IndexError) as e:
        print("track: unexpected gh output (%s: %s)" % (type(e).__name__, e), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
