#!/usr/bin/env python3
"""Move an issue's status label and its GitHub Project board column in one call, file an issue onto the board, or audit the
two. Python 3.8+, stdlib and the gh CLI. Every gh call is `gh api`: REST where REST can do it, a few batched GraphQL calls
for the board (the GraphQL budget is shared with every agent).

Usage: python3 .specs/kit/scripts/track.py [BOARD] [--repo OWNER/NAME] [--dry-run] ISSUE STATUS
       python3 .specs/kit/scripts/track.py [BOARD] [--repo OWNER/NAME] [--specs DIR] [--goal N] [--no-board] --audit
       python3 .specs/kit/scripts/track.py [--repo OWNER/NAME] [--specs DIR] [--goal N] --next-up
       python3 .specs/kit/scripts/track.py file [BOARD] [--repo OWNER/NAME] [--specs DIR] [--no-board] [--dry-run]
              (--title T --body-file F [--kind K] [--milestone M] [--label L ...] | --batch FILE.json) [STATUS]
       python3 .specs/kit/scripts/track.py edit [--repo OWNER/NAME] [--specs DIR] [--dry-run] N --kind K --body-file F
              [--milestone M] [--label L]
       python3 .specs/kit/scripts/track.py order [--repo OWNER/NAME] [--dry-run] P N1 [N2 ...]
       BOARD = --owner LOGIN --project N, else the "queue" key of --config FILE (default ~/.specter-run/config.json):
       {"queue": {"owner": "<login>", "project": <number>}}
       STATUS = backlog, progress, review, waiting, blocked or done; --repo defaults to gh's current repo

A move takes an issue or a pull request number (both are boarded and labelled alike) and sets the board's Status column to
the one option whose name contains STATUS (case-insensitive), adding the item to the board first when it is missing, and sets
the label in LABELS (done and backlog have none), removing the other LABELS (a project's own `status: ` labels stay). The
four LABELS must exist in the repo: a move checks the repo's labels before any write, and when one is missing it changes
nothing and prints the `gh label create` lines to run. A move costs one GraphQL read and one or two mutations.

`file` creates the issue (REST), boards it, sets its column and its status label, and prints `#N: filed, column C, label
L`; STATUS defaults to backlog. --batch takes a JSON list of {"title", "body", "labels", "status"} and files them all in
one run with three GraphQL calls plus two per 50 issues. If boarding fails after issues were created, the message names
them: run `track.py N STATUS` for each.

With --kind K (goal, story, task, bug, follow-up or retro; a --batch entry's "kind" and "milestone" keys alike), `file`
first checks each body against K's sections (issue_format.py) and, on any finding, lists them and files nothing. It then
sets one type label (the first --label that is one, else K's default from tracker.type_labels), the milestone (M, else the
Parent's) and links the issue under its Parent section's #N; --no-board skips the board. `edit N` does the same to an
existing issue: body, parent (moved from another), milestone (M, else the Parent's when N has none) and exactly one type
label, no version label; it refuses a bot issue (a specter marker line) before any write. `order P N1 N2 ...` makes N1..Nk
the first sub-issues of P in that order, the others after them as they were. All REST; GitHub caps a parent at 100.

--audit is read-only. It prints one line per mismatch among the repo's issues: open and not on the board; a column that
disagrees with the status label (no label means Backlog); closed but not in Done, or still carrying a LABELS label;
Blocked while every blocker is closed. Blockers are GitHub's own blocked-by links when the issue has any; else the #n on
a line that says "blocked by" (not "not blocked by"), in the body or a comment (best effort, the first 100 comments):
another repo's owner/name#n is skipped, and a number that is not an issue here counts as closed, marked "(unknown)". Other
repos' items are ignored, and so is a closed issue that is not on the board. It reads the board and issues in 100-issue
GraphQL pages and the blocked candidates 25 per call, then compares in memory.

The structure check (v220 design.md) runs after that when `tracker.goal` is set in DIR/spec-kit.json (DIR defaults to
.specs under the working directory's repo root) or --goal N is given: the same pages also read each issue's title, body,
author, milestone and parent, and it prints sorted `#N structure:` lines (exit 1) and `#N untriaged:` lines (listed, never
failing), then a summary; the rules are in issue_format.py. --no-board skips the board and its comparison; with no tracker
config either, it exits 0 before any gh call. --next-up prints, read-only, each open story's first open sub-issue in the
goal's order, else the story itself; a title is printed only when a collaborator opened the issue, escaped.

A run first reads `gh api rate_limit`; with fewer than 100 GraphQL points left it exits 2 and says so (a failed read of
the limit does not stop the run). --dry-run runs the reads and prints the writes as `gh api` commands.
Exit 0: moved or filed, or no mismatch. Exit 1: mismatches. Exit 2: bad argument or config, or a gh failure, message on stderr.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # an installed kit must stay free of __pycache__ (guarded path)
sys.path.insert(0, str(Path(__file__).resolve().parent))  # merge_bar.py runs this as python3 -I
import issue_format  # noqa: E402
from track_gh import Fail, chunks, check_labels, edit_labels, gh, gql, link, milestones, parent_milestone, preflight, read, sub_issues  # noqa: E402

STATUSES = ("backlog", "progress", "review", "waiting", "blocked", "done")
LABELS = {"progress": "status: in progress", "review": "status: in review", "waiting": "status: waiting on maintainer",
          "blocked": "status: blocked"}
OWNER = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}")  # a GitHub login: also never an option to gh
REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9._-]{1,100}")
BLOCKED = re.compile(r"^(?!.*\bnot blocked by\b).*\bblocked by\b.*$", re.I | re.M)
REF = re.compile(r"(?<![\w/.-])#(\d+)")  # owner/name#5 is another repo's issue
PAGE, BLOCKER_CHUNK, BOARD_CHUNK = 100, 25, 50  # issues per page, blocked issues per read, board writes per mutation
PROJECT = 'projectV2(number:$n){id field(name:"Status"){... on ProjectV2SingleSelectField{id options{id name}}}}'
OWNER_Q = "repositoryOwner(login:$o){... on User{%s} ... on Organization{%s}}" % (PROJECT, PROJECT)
# shortcut: 50 labels and 20 project items per issue are read, any past them are missed; page them if an issue ever carries more
BASE = "id number url labels(first:50){nodes{name}}"
ITEM = BASE + (' projectItems(first:20){nodes{id project{id} '
               'fieldValueByName(name:"Status"){... on ProjectV2ItemFieldSingleSelectValue{name}}}}')
ISSUE = ITEM + " state"  # a pull request's state is another enum, so a read that takes both types leaves it out
# shortcut: sub-issues required, a host without the parent field fails the page with exit 2; add a body-only read for GHES
CHECKED = " title body authorAssociation milestone{title} parent{number state repository{nameWithOwner}}"
SUB = "number state title authorAssociation repository{nameWithOwner}"  # a sub-issue may live in another repo
NEXT = ("query($ro:String!,$rn:String!,$g:Int!){repository(owner:$ro,name:$rn){issue(number:$g){subIssues(first:50){nodes{%s "
        "subIssues(first:100){nodes{%s}}}}}}}" % (SUB, SUB))  # shortcut: 50 stories, 100 tasks each; page them past that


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


def slug(a):
    return a.repo or gh("api", "repos/{owner}/{repo}")["full_name"]  # REST; gh fills the placeholders from the clone


def board_of(d, project):
    """(project id, Status field id, {option name: id}) from an OWNER_Q answer."""
    pj = (d.get("repositoryOwner") or {}).get("projectV2")
    if not pj:
        raise Fail("project %d not found for that owner" % project)
    status = pj.get("field") or {}
    if not status.get("options"):
        raise Fail("project %d has no Status field with options" % project)
    return pj["id"], status["id"], {o["name"]: o["id"] for o in status["options"]}


def item_of(node, pid):
    """(item id, column) of an issue node on project pid, else None; other projects' items are ignored."""
    for it in node["projectItems"]["nodes"]:
        if it["project"]["id"] == pid:
            return it["id"], (it.get("fieldValueByName") or {}).get("name") or "No status"
    return None


def column(options, status):
    hits = [n for n in options if status in n.lower()]
    if len(hits) != 1:
        raise Fail("want one Status option containing %r, found %d: %s" % (status, len(hits), ", ".join(options)))
    return hits[0]


def add_items(pid, nodes, dry):
    """Item ids for issue node ids, added to the board in aliased mutations of BOARD_CHUNK."""
    ids = []
    for part in chunks(nodes, BOARD_CHUNK):
        m = " ".join("a%d: addProjectV2ItemById(input:{projectId:%s,contentId:%s}){item{id}}" % (i, json.dumps(pid), json.dumps(c)) for i, c in enumerate(part))
        d = gql("mutation{%s}" % m, dry=dry)
        ids += [d["a%d" % i]["item"]["id"] for i in range(len(part))] if d else ["<new item id>"] * len(part)
    return ids


def set_columns(pid, fid, pairs, dry):
    """Set the Status column of [(item id, option id)] in aliased mutations of BOARD_CHUNK."""
    for part in chunks(pairs, BOARD_CHUNK):
        gql("mutation{%s}" % " ".join(
            "s%d: updateProjectV2ItemFieldValue(input:{projectId:%s,itemId:%s,fieldId:%s,value:{singleSelectOptionId:%s}}){projectV2Item{id}}"
            % ((i, json.dumps(pid)) + tuple(map(json.dumps, (item, fid, opt)))) for i, (item, opt) in enumerate(part)), dry=dry)


def move(a, owner, project, repo):
    check_labels(repo, LABELS.values(), "status labels")
    preflight()
    ro, rn = repo.split("/")
    d = gql("query($o:String!,$n:Int!,$ro:String!,$rn:String!,$num:Int!){%s repository(owner:$ro,name:$rn)"
            "{issueOrPullRequest(number:$num){... on Issue{%s} ... on PullRequest{%s}}}}" % (OWNER_Q, ITEM, ITEM),
            o=owner, n=project, ro=ro, rn=rn, num=a.issue)
    pid, fid, options = board_of(d, project)
    issue = d["repository"]["issueOrPullRequest"]  # a pull request is boarded and labelled like an issue
    if issue is None:
        raise Fail("#%d is not an issue or pull request of %s" % (a.issue, repo))
    col = column(options, a.status)
    item = item_of(issue, pid)
    item = item[0] if item else add_items(pid, [issue["id"]], a.dry_run)[0]
    set_columns(pid, fid, [(item, options[col])], a.dry_run)
    have = [l["name"] for l in issue["labels"]["nodes"]]
    want = LABELS.get(a.status)
    edit_labels(repo, a.issue, [want] if want and want not in have else [], [l for l in have if l in LABELS.values() and l != want], a.dry_run)
    print("#%d: column %s, label %s%s" % (a.issue, col, want or "none", " (dry run)" if a.dry_run else ""))
    return 0


def blocker_data(repo, nums):
    """{n: issue node with body, comments and blockedBy} for the blocked candidates, BLOCKER_CHUNK per call."""
    ro, rn = repo.split("/")
    out = {}
    for part in chunks(nums, BLOCKER_CHUNK):
        body = " ".join("i%d: issue(number:%d){number body comments(first:100){nodes{body}} blockedBy(first:100){nodes{number state}}}" % (n, n)
                        for n in part)
        d = gql("query($ro:String!,$rn:String!){repository(owner:$ro,name:$rn){%s}}" % body, ro=ro, rn=rn)["repository"]
        out.update({int(k[1:]): v for k, v in d.items()})
    return out


def blockers(v, state):
    """{"#n": open?} for an issue node: GitHub's blocked-by links, else the text scan (an unknown number counts as closed)."""
    nodes = (v.get("blockedBy") or {}).get("nodes") or []
    if nodes:
        return {"#%d" % b["number"]: b["state"] == "OPEN" for b in nodes}
    # shortcut: the first 100 comments are scanned, a "blocked by" line after them is missed; page the comments then
    texts = [v.get("body") or ""] + [c.get("body") or "" for c in (v.get("comments") or {}).get("nodes") or []]
    refs = {int(m) for t in texts for line in BLOCKED.findall(t) for m in REF.findall(line)}
    return {"#%d" % x + ("" if x in state else " (unknown)"): state.get(x) == "OPEN" for x in sorted(refs)}


def audit(owner, project, repo, cfg):
    """The board comparison (skipped when owner is None), then the structure check when cfg has a goal."""
    preflight()
    ro, rn = repo.split("/")
    board = None if owner is None else board_of(gql("query($o:String!,$n:Int!){%s}" % OWNER_Q, o=owner, n=project), project)
    fields = (ISSUE if board else BASE + " state") + (CHECKED if cfg["goal"] else "")
    nodes, after = [], None
    while True:
        r = gql("query($ro:String!,$rn:String!,$c:String){repository(owner:$ro,name:$rn)"
                "{issues(first:%d,after:$c){pageInfo{hasNextPage endCursor} nodes{%s}}}}" % (PAGE, fields),
                ro=ro, rn=rn, **({"c": after} if after else {}))["repository"]["issues"]
        nodes += r["nodes"]
        if not r["pageInfo"]["hasNextPage"]:
            break
        after = r["pageInfo"]["endCursor"]
    out, failed = [], 0
    if board:
        bad = board_lines(nodes, board[0], board[2], repo)
        out, failed = bad + ["track: %d mismatch(es) among %d issues" % (len(bad), len(nodes))], len(bad)
    if cfg["goal"]:
        found = issue_format.check(nodes, cfg, repo)  # repository.issues has no pull requests; check() keeps the open ones
        n = sum(" structure: " in x for x in found)
        out += found + ["track: %d structure finding(s), %d untriaged among %d open issues"
                        % (n, len(found) - n, sum(x["state"] == "OPEN" for x in nodes))]
        failed += n
    print("\n".join(out))
    return 1 if failed else 0


def board_lines(nodes, pid, options, repo):
    """The v172 mismatch lines: board column against status label, closed items, stale Blocked."""
    issues = [(n["number"], n["state"], [l["name"] for l in n["labels"]["nodes"]], (item_of(n, pid) or (None, None))[1]) for n in nodes]
    state = {n: s for n, s, _, _ in issues}
    by_label = {LABELS[s]: column(options, s) for s in LABELS}
    backlog, blocked, done = column(options, "backlog"), column(options, "blocked"), column(options, "done")
    cands = [n for n, s, ls, col in issues if s == "OPEN" and col is not None and (col == blocked or LABELS["blocked"] in ls)]
    data = blocker_data(repo, cands) if cands else {}
    bad = []
    for n, st, ls, col in sorted(issues):
        labels = [l for l in ls if l in by_label]
        if st != "OPEN":
            if col is not None and col != done:
                bad.append("#%d closed, but in column %s" % (n, col))
            if labels:
                bad.append("#%d closed, but labelled %s" % (n, ", ".join(labels)))
            continue
        if col is None:
            bad.append("#%d open, but not on the board" % n)
            continue
        if len(labels) > 1:
            bad.append("#%d status labels %s: want one of %s" % (n, ", ".join(labels), ", ".join(by_label)))
        elif col != (by_label[labels[0]] if labels else backlog):
            bad.append("#%d in column %s, but %s" % (n, col, "labelled " + labels[0] if labels else "has no status label"))
        if n in data:
            b = blockers(data[n], state)
            if b and not any(b.values()):
                bad.append("#%d blocked, but every blocker is closed: %s" % (n, ", ".join(b)))
    return bad


def screened(node):
    """A sub-issue's title for printing: escaped when a collaborator opened it, withheld otherwise (a stranger writes, and can
    later edit, that text, and the list reaches the controller's context)."""
    if node["authorAssociation"] not in issue_format.COLLABORATORS:
        return "(title withheld: opened by %s)" % node["authorAssociation"]
    return "".join(c if c.isprintable() else c.encode("unicode_escape").decode() for c in node["title"])


def next_up(repo, goal):
    preflight()
    ro, rn = repo.split("/")
    top = gql(NEXT, ro=ro, rn=rn, g=goal)["repository"]["issue"]
    if top is None:
        raise Fail("goal #%d is not an issue of %s" % (goal, repo))
    stories = top["subIssues"]["nodes"]
    for x in stories + [t for s in stories for t in s["subIssues"]["nodes"]]:
        x["title"] = screened(x)
    lines = issue_format.next_up(stories, repo)
    if lines:
        print("\n".join(lines))
    return 0


def tracker(a):
    """The tracker config from DIR/spec-kit.json (DIR: --specs, else .specs under the repo root), --goal over its goal."""
    specs = a.specs
    if specs is None:
        try:
            top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=30,
                                 stdin=subprocess.DEVNULL).stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            top = ""
        specs = Path(top or ".") / ".specs"
    elif not (Path(specs) / "spec-kit.json").is_file():  # an explicit DIR that lost its config must not turn the check off
        raise Fail("--specs %s has no spec-kit.json" % specs)
    try:
        cfg = issue_format.load_config(Path(specs) / "spec-kit.json")
    except ValueError as e:
        raise Fail(str(e))
    return dict(cfg, goal=a.goal) if getattr(a, "goal", None) else cfg


def specs_of(a):
    """The `file` entries from --title/--body-file or --batch; Fail on anything malformed."""
    if a.batch:
        if a.title or a.body_file or a.label or a.kind or a.milestone:
            raise Fail("--batch replaces --title, --body-file, --label, --kind and --milestone")
        try:
            raw = json.loads(read(a.batch, "--batch"))
        except ValueError as e:
            raise Fail("--batch: %s" % e)
    elif a.title is not None and a.body_file:
        raw = [{"title": a.title, "body": read(a.body_file, "--body-file"), "labels": a.label, "kind": a.kind, "milestone": a.milestone}]
    else:
        raise Fail("file wants --title and --body-file, or --batch")
    try:
        return issue_format.entries(raw, a.status, STATUSES)
    except ValueError as e:
        raise Fail(str(e))


def refuse(items):
    bad = issue_format.refusals(items)
    if bad:
        raise Fail("the body does not fit its kind; nothing written:\n" + "\n".join(bad))


def file_issues(specs, owner, project, repo, dry, cfg):
    """v172's create and board, plus for an entry with a kind: the body check, the type label, milestone and parent link."""
    refuse(specs)
    for s in specs:
        s["labels"] = issue_format.labels_for(s["kind"], s["labels"], cfg) if s["kind"] else s["labels"]
        s["parent"] = issue_format.body_parent(s["body"], s["kind"])
    types = sorted({l for s in specs if s["kind"] for l in s["labels"] if l in cfg["type_labels"]})
    check_labels(repo, (list(LABELS.values()) if owner else [LABELS[s["status"]] for s in specs if s["status"] in LABELS]) + types,
                 "labels" if types else "status labels")
    ms = milestones(repo, {s["milestone"] for s in specs if s["milestone"]})
    pms = {p: parent_milestone(repo, p) for p in {s["parent"] for s in specs if s["parent"]}}  # once per distinct parent
    if owner:
        preflight()
        pid, fid, options = board_of(gql("query($o:String!,$n:Int!){%s}" % OWNER_Q, o=owner, n=project), project)
    cols = [column(options, s["status"]) if owner else "none (no board)" for s in specs]  # a bad status fails before any create
    made = []
    try:
        for s in specs:
            want, m = LABELS.get(s["status"]), ms.get(s["milestone"]) or pms.get(s["parent"])
            r = gh("api", "-X", "POST", "repos/%s/issues" % repo, "-f", "title=" + s["title"], "-f", "body=" + s["body"],
                   *[x for l in s["labels"] + ([want] if want else []) for x in ("-f", "labels[]=" + l)],
                   *(["-F", "milestone=%d" % m] if m else []), dry=dry)
            if not dry:
                made.append((r["number"], r["node_id"], want))
            if s["parent"]:
                link(repo, s["parent"], r["id"] if r else "<id of the new issue>", False, dry)
        if dry or not owner:
            return 0 if dry else report(made, cols)
        items = add_items(pid, [m[1] for m in made], False)
        set_columns(pid, fid, [(it, options[c]) for it, c in zip(items, cols)], False)
    except Fail as e:
        if made:
            raise Fail("%s\nfiled, but the run stopped before every parent link and board column: %s; run track.py edit N for a "
                       "missing link and track.py N STATUS for a missing column" % (e, ", ".join("#%d" % m[0] for m in made)))
        raise
    return report(made, cols)


def report(made, cols):
    for (n, _, want), c in zip(made, cols):
        print("#%d: filed, column %s, label %s" % (n, c, want or "none"))
    return 0


def edit(a, repo, cfg):
    """Rewrite issue a.issue to the shape of a.kind: body, parent, milestone, type label. Every read and check comes first."""
    body = read(a.body_file, "--body-file")
    refuse([{"kind": a.kind, "body": body}])
    if a.label and a.label not in cfg["type_labels"]:
        raise Fail("--label %s is not a type label (tracker.type_labels)" % a.label)
    cur = gh("api", "repos/%s/issues/%d" % (repo, a.issue))
    if issue_format.is_bot(cur.get("body")):  # its marker is how specter-run finds it again: never rewrite it
        raise Fail("#%d is a bot issue (a specter marker line); edit refused, nothing changed" % a.issue)
    if cur.get("pull_request"):
        raise Fail("#%d is a pull request, not an issue; edit refused, nothing changed" % a.issue)
    add, drop = issue_format.label_changes(a.kind, [l["name"] for l in cur["labels"]], cfg, a.label)
    if add:
        check_labels(repo, add, "labels")
    par = issue_format.body_parent(body, a.kind)
    m = milestones(repo, [a.milestone])[a.milestone] if a.milestone else par and not cur["milestone"] and parent_milestone(repo, par)
    linked = par and cur["id"] in [k["id"] for k in sub_issues(repo, par)]
    # the body goes as an absolute path: gh would read `@-` as stdin, not the file that passed the check
    gh("api", "-X", "PATCH", "repos/%s/issues/%d" % (repo, a.issue), "-F", "body=@" + os.path.abspath(a.body_file), *(["-F", "milestone=%d" % m] if m else []),
       dry=a.dry_run)
    try:
        if par and not linked:
            link(repo, par, cur["id"], True, a.dry_run)
        edit_labels(repo, a.issue, add, drop, a.dry_run)
    except Fail as e:
        raise Fail("%s\n#%d: the body was written, the parent link or labels may not be: run the same track.py edit again" % (e, a.issue))
    print("#%d: edited%s" % (a.issue, " (dry run)" if a.dry_run else ""))
    return 0


def order(repo, parent, wanted, dry):
    ids = {k["number"]: k["id"] for k in sub_issues(repo, parent)}
    try:
        moves = issue_format.order_moves(list(ids), wanted)
    except ValueError as e:
        raise Fail("#%d: %s" % (parent, e))
    for n, key, ref in moves:
        gh("api", "-X", "PATCH", "repos/%s/issues/%d/sub_issues/priority" % (repo, parent), "-F", "sub_issue_id=%d" % ids[n],
           "-F", "%s=%d" % (key, ids[ref]), dry=dry)
    print("#%d: sub-issues start %s%s" % (parent, ", ".join("#%d" % n for n in wanted), " (dry run)" if dry else ""))
    return 0


def flags(p):
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--owner")
    p.add_argument("--project", type=int)
    p.add_argument("--config", default="~/.specter-run/config.json")
    p.add_argument("--repo")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    cmd = argv[0] if argv and argv[0] in ("file", "edit", "order") else None
    p = argparse.ArgumentParser(prog="track.py" + (" " + cmd if cmd else ""), description="Set an issue's status label and board "
                                "column, file, edit or order issues, or audit them.")
    flags(p)
    argv = argv[1:] if cmd else argv
    if cmd in ("file", "edit"):
        p.add_argument("--kind", choices=issue_format.KINDS, required=cmd == "edit")
        p.add_argument("--body-file", required=cmd == "edit")
        p.add_argument("--milestone")
        p.add_argument("--specs")
    if cmd == "file":
        p.add_argument("status", nargs="?", choices=STATUSES, default="backlog")
        p.add_argument("--title")
        p.add_argument("--label", action="append", default=[])
        p.add_argument("--batch")
        p.add_argument("--no-board", action="store_true")
    elif cmd == "edit":
        p.add_argument("issue", type=int)
        p.add_argument("--label")
    elif cmd == "order":
        p.add_argument("parent", type=int)
        p.add_argument("children", type=int, nargs="+")
    else:
        p.add_argument("issue", nargs="?", type=int)
        p.add_argument("status", nargs="?", choices=STATUSES)
        p.add_argument("--audit", action="store_true")
        p.add_argument("--next-up", action="store_true")
        p.add_argument("--no-board", action="store_true")
        p.add_argument("--specs")
        p.add_argument("--goal", type=int)
    a = p.parse_args(argv)
    if cmd is None and ([a.audit, a.next_up, a.issue is not None].count(True) != 1 or (a.issue is not None and (a.status is None or a.issue <= 0))
                       or (a.no_board and not a.audit) or (a.goal is not None and a.goal <= 0) or (a.issue is not None and (a.specs or a.goal))):
        p.error("give ISSUE STATUS, --audit or --next-up alone (--no-board with --audit; --goal N > 0)")
    if a.repo is not None and not REPO.fullmatch(a.repo):
        p.error("--repo wants OWNER/NAME")
    try:
        if cmd == "order":
            return order(slug(a), a.parent, a.children, a.dry_run)
        if cmd == "edit":
            return edit(a, slug(a), tracker(a))
        if cmd == "file":
            specs = specs_of(a)
            owner, project = (None, None) if a.no_board else target(a)
            return file_issues(specs, owner, project, slug(a), a.dry_run, tracker(a) if any(s["kind"] for s in specs) else None)
        cfg = None if a.issue is not None else tracker(a)
        if cfg and a.next_up:
            if not cfg["goal"]:
                raise Fail("--next-up needs a goal: --goal N, or tracker.goal in spec-kit.json")
            return next_up(slug(a), cfg["goal"])
        if cfg and a.no_board and not cfg["goal"]:
            print("track: no board and no tracker config, nothing to audit")
            return 0
        owner, project = (None, None) if cfg and a.no_board else target(a)
        repo = slug(a)
        return audit(owner, project, repo, cfg) if a.audit else move(a, owner, project, repo)
    except Fail as e:
        print("track: %s" % e, file=sys.stderr)
    except (KeyError, TypeError, AttributeError, IndexError) as e:
        print("track: unexpected gh output (%s: %s)" % (type(e).__name__, e), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
