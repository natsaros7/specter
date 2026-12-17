"""track.py's cases (v172 design.md, "Tests"), run by G3 section 32. One `ok <name>` or `FAIL <name>: <why>` line per case;
exit 1 if any fails. Stdlib only. The fake gh is a Python script on PATH: it logs each call's argv as one JSON line, answers
GraphQL by query text and REST by path from a state file, and refuses every call that is not `gh api`."""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
TRACK = Path(__file__).resolve().parent.parent / "kit/scripts/track.py"
TMP = Path(tempfile.mkdtemp())
FAKE = r'''#!/usr/bin/env python3
import json, os, re, sys
a = sys.argv[1:]
open(os.environ["FAKE_LOG"], "a").write(json.dumps(a) + "\n")
S = json.load(open(os.environ["FAKE_STATE"]))
def out(v): print(json.dumps(v)); sys.exit(0)
if a[0] != "api":
    sys.exit("fake gh: not gh api: %s" % a)
if a[1] == "rate_limit":
    if S.get("ratefail"): sys.exit("rate_limit refused")
    out({"resources": {"graphql": {"remaining": S.get("remaining", 5000)}}})
if a[1] == "repos/{owner}/{repo}": out({"full_name": "o/r"})
fields = {}
for i, x in enumerate(a):
    if x in ("-f", "-F") and "=" in a[i + 1]:
        k, v = a[i + 1].split("=", 1); fields.setdefault(k, []).append(v)
if a[1] == "graphql":
    q = fields["query"][0]
    v = {k: x[0] for k, x in fields.items()}
    if "addProjectV2ItemById" in q:
        pat = r'(\w+): addProjectV2ItemById\(input:\{projectId:"[^"]*",contentId:"([^"]*)"'
        out({"data": {al: {"item": {"id": "ITEM_" + c}} for al, c in re.findall(pat, q)}})
    if "updateProjectV2ItemFieldValue" in q:
        out({"data": {al: {"projectV2Item": {"id": "x"}} for al in re.findall(r"(\w+): updateProjectV2ItemFieldValue", q)}})
    proj = {"id": "PVT_p", "field": {"id": "F_s", "options": [{"id": i, "name": n} for n, i in S["opts"].items()]}}
    owner = {"projectV2": proj}
    def node(i):
        its = [{"id": i["item"], "project": {"id": "PVT_p"}, "fieldValueByName": {"name": i["col"]} if i["col"] != "No status" else None}] if i["col"] else []
        its += [{"id": "OTHER", "project": {"id": "PVT_other"}, "fieldValueByName": {"name": "Done"}}]
        return {"id": "I_%d" % i["number"], "number": i["number"], "state": i["state"], "url": "https://github.com/o/r/issues/%d" % i["number"],
                "labels": {"nodes": [{"name": n} for n in i["labels"]]}, "projectItems": {"nodes": its}}
    if "$num" in q:
        assert "issueOrPullRequest(number:$num)" in q, "the move read must resolve a pull request number too"
        i = next((i for i in S["issues"] + S.get("prs", []) if i["number"] == int(v["num"])), None)
        out({"data": {"repositoryOwner": owner, "repository": {"issueOrPullRequest": node(i) if i else None}}})
    if "issues(first" in q:
        n = int(v.get("c", 0)); page = S["issues"][n:n + 100]
        out({"data": {"repository": {"issues": {"nodes": [node(i) for i in page],
             "pageInfo": {"hasNextPage": n + 100 < len(S["issues"]), "endCursor": str(n + 100)}}}}})
    if re.search(r"\bi\d+: issue\(number:", q):
        r = {}
        for n in map(int, re.findall(r"i(\d+): issue\(number:", q)):
            r["i%d" % n] = {"number": n, "body": S.get("body", {}).get(str(n), "Waits."),
                            "comments": {"nodes": [{"body": b} for b in S.get("comments", {}).get(str(n), [])]},
                            "blockedBy": {"nodes": [{"number": b, "state": s} for b, s in S.get("native", {}).get(str(n), [])]}}
        out({"data": {"repository": r}})
    out({"data": {"repositoryOwner": owner}})
if a[1].startswith("repos/o/r/") and not a[1].startswith("repos/o/r/labels") and a[1] != "-X":
    if S.get("restfail"): sys.exit("rest refused")
    from urllib.parse import unquote
    path, _, qs = a[1].partition("?")
    q = dict(x.split("=", 1) for x in qs.split("&") if "=" in x)
    data = S["rest"].get(path + ("?closed" if q.get("state") == "closed" else ""), [])
    if isinstance(data, list):
        if path.endswith("/issues") and "labels" in q:
            data = [i for i in data if unquote(q["labels"]) in [l["name"] for l in i.get("labels", [])]]
        pg = int(q.get("page", 1)); data = data[(pg - 1) * 100:pg * 100]
    out(data)
if a[1].startswith("repos/o/r/labels"):
    p = int(re.search(r"&page=(\d+)", a[1]).group(1))
    out([{"name": n} for n in S["labels"][(p - 1) * 100:p * 100]])
if a[1] == "-X" and a[2] == "POST" and a[3] == "repos/o/r/issues":
    n = S.get("next", 1000) + len(open(os.environ["FAKE_LOG"]).read().split("repos/o/r/issues\"")) - 1
    if S.get("failafter") and n >= S["failafter"]: sys.exit("create refused")
    out({"number": n, "node_id": "N_%d" % n, "html_url": "https://github.com/o/r/issues/%d" % n})
if a[1] == "-X" and "labels" in a[3]: out([])
sys.exit("fake gh: unexpected call: %s" % a)
'''
(TMP / "bin").mkdir()
(TMP / "bin/gh").write_text(FAKE)
(TMP / "bin/gh").chmod(0o755)
OPTS = {"Backlog": "o_back", "In progress": "o_prog", "In review": "o_rev", "Waiting on Nikos": "o_wait", "Blocked": "o_block", "Done": "o_done"}
LABELS = ["bug", "status: in progress", "status: in review", "status: waiting on maintainer", "status: blocked"]
failed = []


def iss(n, state, labels, col):
    return {"number": n, "state": state, "labels": labels, "col": col, "item": "PVTI_%d" % n}


# 1 agrees; 2 column In progress, no label; 3 off the board; 4 closed, not Done; 5 Blocked by a closed issue; 6 closed, Done;
# 7 blocked by an open and a closed one (named in a comment); 8 a project's own status label beside ours; 9 natively blocked
# by closed #6 while its text names open #1; 10 text only: another repo's #1, "not blocked by #1", unknown #99999;
# 11 natively blocked by open #1 while its text names closed #6; 12 closed, Done, still labelled
SMALL = [iss(1, "OPEN", ["status: in progress", "bug"], "In progress"), iss(2, "OPEN", [], "In progress"), iss(3, "OPEN", [], None),
         iss(4, "CLOSED", [], "In review"), iss(5, "OPEN", ["status: blocked"], "Blocked"), iss(6, "CLOSED", [], "Done"),
         iss(7, "OPEN", ["status: blocked"], "Blocked"), iss(8, "OPEN", ["status: needs triage", "status: in review"], "In review"),
         iss(9, "OPEN", ["status: blocked"], "Blocked"), iss(10, "OPEN", ["status: blocked"], "Blocked"),
         iss(11, "OPEN", ["status: blocked"], "Blocked"), iss(12, "CLOSED", ["status: in review"], "Done")]
EXTRA = {"body": {"5": "Blocked by #6.", "9": "Blocked by #1.", "11": "Blocked by #6.",
                  "10": "Blocked by other/repo#1.\nNot blocked by #1 any more.\nblocked by #99999"},
         "comments": {"7": ["Blocked by #1 and #6"]}, "native": {"9": [[6, "CLOSED"]], "11": [[1, "OPEN"]]}}


def run(args, issues=SMALL, labels=LABELS, config=None, **state):
    """(rc, stdout+stderr, [argv of each gh call]) of track.py --owner o --project 6 --repo o/r ARGS."""
    (TMP / "state.json").write_text(json.dumps(dict({"issues": issues, "opts": OPTS, "labels": labels}, **EXTRA, **state)))
    (TMP / "log").write_text("")
    env = dict(os.environ, PATH="%s:%s" % (TMP / "bin", os.environ["PATH"]), FAKE_STATE=str(TMP / "state.json"), FAKE_LOG=str(TMP / "log"))
    cmd = ["python3", "-I", str(TRACK)] + (["--config", config] if config else [])
    p = subprocess.run(cmd + args, capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL)
    calls = [json.loads(x) for x in (TMP / "log").read_text().splitlines()]
    return p.returncode, p.stdout + p.stderr, calls


BOARD = ["--owner", "o", "--project", "6", "--repo", "o/r"]
gql = lambda calls: [c for c in calls if c[:2] == ["api", "graphql"]]
query = lambda c: next(x for x in c if x.startswith("query="))
text = lambda calls: "\n".join(" ".join(c) for c in calls)
rest_writes = lambda calls: [c for c in calls if c[:2] == ["api", "-X"] and "graphql" not in c]


def case(name, fn):
    try:
        fn()
        print("ok", name)
    except AssertionError as e:
        failed.append(name)
        print("FAIL %s: %s" % (name, e))
    except Exception as e:  # a crash is red too, never a stack trace that hides the other cases
        failed.append(name)
        print("FAIL %s: %s: %s" % (name, type(e).__name__, e))


def audit_lists_the_old_mismatches():
    rc, out, calls = run(BOARD + ["--audit"])
    lines = [l for l in out.splitlines() if l.startswith("#")]
    assert rc == 1, "rc=%d: %s" % (rc, out)
    assert [l.split()[0] for l in lines] == ["#2", "#3", "#4", "#5", "#9", "#10", "#12"], out
    assert "#5 blocked, but every blocker is closed: #6" in lines and "#9 blocked, but every blocker is closed: #6" in lines, out
    assert "#10 blocked, but every blocker is closed: #99999 (unknown)" in lines and "#12 closed, but labelled status: in review" in lines, out
    assert out.splitlines()[-1] == "track: 7 mismatch(es) among 12 issues", out
    assert not rest_writes(calls), "an audit wrote"


def audit_clean_exits_0():
    rc, out, _ = run(BOARD + ["--audit"], issues=[i for i in SMALL if i["number"] in (1, 6, 7, 8, 11)])
    assert rc == 0, "rc=%d: %s" % (rc, out)


def audit_is_o_pages_not_o_n():
    big = [iss(n, "OPEN", [], "Backlog") for n in range(1, 251)] + [iss(n, "OPEN", ["status: blocked"], "Blocked") for n in range(251, 301)]
    rc, out, calls = run(BOARD + ["--audit"], issues=big)
    assert rc == 0, "rc=%d: %s" % (rc, out)
    n = len(gql(calls))
    assert n == 1 + 3 + 2, "want ctx + 3 pages + 2 blocker chunks of 25 = 6 GraphQL calls over 300 issues, got %d" % n
    assert all(c[0] == "api" for c in calls), "a call that is not gh api: %s" % calls


def move_each_status():
    want = {"backlog": ("o_back", ["DELETE"]), "progress": ("o_prog", []), "review": ("o_rev", ["POST", "DELETE"]),
            "waiting": ("o_wait", ["POST", "DELETE"]), "blocked": ("o_block", ["POST", "DELETE"]), "done": ("o_done", ["DELETE"])}
    for st, (opt, verbs) in want.items():
        rc, out, calls = run(BOARD + ["1", st])
        assert rc == 0, "%s rc=%d: %s" % (st, rc, out)
        assert len(gql(calls)) == 2, "%s: want 1 read + 1 mutation, got %d" % (st, len(gql(calls)))
        m = query(gql(calls)[1])
        assert 'itemId:"PVTI_1"' in m and 'projectId:"PVT_p"' in m and 'fieldId:"F_s"' in m and 'singleSelectOptionId:"%s"' % opt in m, m
        assert sorted(c[2] for c in rest_writes(calls)) == sorted(verbs), "%s: label writes %s" % (st, rest_writes(calls))
        assert out.startswith("#1: column"), out
    rc, out, calls = run(BOARD + ["1", "review"])
    w = rest_writes(calls)
    assert ["api", "-X", "POST", "repos/o/r/issues/1/labels", "-f", "labels[]=status: in review"] in w, w
    assert ["api", "-X", "DELETE", "repos/o/r/issues/1/labels/status%3A%20in%20progress"] in w, w


def move_resolves_a_pull_request_number():
    pr = iss(441, "OPEN", ["status: in progress"], "In progress")
    rc, out, calls = run(BOARD + ["441", "review"], prs=[pr])
    assert rc == 0, out
    assert 'itemId:"PVTI_441"' in query(gql(calls)[1]) and 'singleSelectOptionId:"o_rev"' in query(gql(calls)[1]), calls
    w = [c[3:] for c in rest_writes(calls)]
    assert ["repos/o/r/issues/441/labels", "-f", "labels[]=status: in review"] in w, w
    assert ["repos/o/r/issues/441/labels/status%3A%20in%20progress"] in w, w
    assert "state" not in query(gql(calls)[0]).split("issueOrPullRequest")[1], "state differs by type: not in the shared read"


def audit_ignores_a_pull_request_on_the_board():
    """The old audit listed `gh issue list`, which has no PRs: a PR item on the board was never compared. Same now."""
    pr = iss(441, "OPEN", [], "In review")  # would be a column/label mismatch if it were audited
    rc, out, _ = run(BOARD + ["--audit"], issues=[i for i in SMALL if i["number"] in (1, 6, 7, 8, 11)], prs=[pr])
    assert rc == 0 and "among 5 issues" in out, (rc, out)


def move_cost_is_flat():
    rc, out, calls = run(BOARD + ["1", "review"])
    assert not [c for c in calls if c[0] != "api"], "porcelain call: %s" % calls
    assert "label" not in text(gql(calls)).replace("labels(first", ""), "labels read over GraphQL"
    assert len(gql(calls)) <= 3


def move_adds_an_off_board_issue():
    rc, out, calls = run(BOARD + ["3", "progress"])
    g = gql(calls)
    assert rc == 0 and len(g) == 3, "rc=%d, %d GraphQL calls: %s" % (rc, len(g), out)
    assert 'contentId:"I_3"' in query(g[1]) and 'itemId:"ITEM_I_3"' in query(g[2]) and 'singleSelectOptionId:"o_prog"' in query(g[2]), calls


def move_keeps_a_projects_own_status_label():
    rc, out, calls = run(BOARD + ["8", "progress"])
    w = rest_writes(calls)
    assert len(w) == 2 and w[0][3] == "repos/o/r/issues/8/labels" and w[1][3].endswith("labels/status%3A%20in%20review"), w


def move_dry_run_writes_nothing():
    rc, out, calls = run(BOARD + ["--dry-run", "2", "review"])
    assert rc == 0 and "(dry run)" in out, out
    assert len(gql(calls)) == 1 and not rest_writes(calls), "a dry run wrote: %s" % calls
    assert "updateProjectV2ItemFieldValue" in out and "issues/2/labels" in out, out


def move_config_gives_the_board():
    cfg = TMP / "cfg.json"
    cfg.write_text('{"queue": {"owner": "o", "project": 6}}')
    rc, out, calls = run(["--repo", "o/r", "2", "waiting"], config=str(cfg))
    assert rc == 0 and 'singleSelectOptionId:"o_wait"' in query(gql(calls)[1]), out


def move_without_repo_asks_rest_once():
    rc, out, calls = run(["--owner", "o", "--project", "6", "1", "progress"])
    assert rc == 0 and len([c for c in calls if c[1] == "repos/{owner}/{repo}"]) == 1, (rc, out, calls)


def move_missing_labels_changes_nothing():
    rc, out, calls = run(BOARD + ["1", "review"], labels=["bug", "status: in review"])
    assert rc == 2 and "gh label create 'status: blocked' -R o/r" in out and not rest_writes(calls) and len(gql(calls)) == 0, (rc, out, calls)


def move_labels_page_over_100():
    many = ["l%d" % i for i in range(150)] + LABELS
    rc, out, calls = run(BOARD + ["1", "progress"], labels=many)
    assert rc == 0, out
    assert len([c for c in calls if c[1].startswith("repos/o/r/labels")]) == 2, calls


def bad_arguments_exit_2_without_a_write():
    for bad in (["1", "shipped"], ["0", "done"], ["x", "done"], ["1"]):
        rc, out, calls = run(BOARD + bad)
        assert rc == 2 and not rest_writes(calls) and not gql(calls), (bad, rc, out)
    rc, out, calls = run(["--config", str(TMP / "none.json"), "--repo", "o/r", "1", "done"])
    assert rc == 2 and calls == [], (rc, calls)
    rc, out, calls = run(["--owner", "-x", "--project", "6", "1", "done"])
    assert rc == 2 and calls == [], (rc, calls)


def preflight_refuses_a_low_budget():
    rc, out, calls = run(BOARD + ["--audit"], remaining=50)
    assert rc == 2 and "50" in out and "GraphQL" in out and not gql(calls), (rc, out)


def preflight_failure_does_not_block():
    rc, out, calls = run(BOARD + ["--audit"], ratefail=True)
    assert rc == 1 and gql(calls), (rc, out)


def file_one_issue():
    (TMP / "b.md").write_text("the body\nline two")
    rc, out, calls = run(["file"] + BOARD + ["--title", "T", "--body-file", str(TMP / "b.md"), "--label", "bug", "progress"])
    assert rc == 0, out
    create = next(c for c in calls if c[:4] == ["api", "-X", "POST", "repos/o/r/issues"])
    assert "title=T" in create and "body=the body\nline two" in create and "labels[]=bug" in create and "labels[]=status: in progress" in create, create
    assert len(gql(calls)) == 3, "want ctx + add + set, got %d" % len(gql(calls))
    assert re.fullmatch(r"#\d+: filed, column In progress, label status: in progress", out.strip()), out


def file_defaults_to_backlog():
    (TMP / "b.md").write_text("x")
    rc, out, calls = run(["file"] + BOARD + ["--title", "T", "--body-file", str(TMP / "b.md")])
    create = next(c for c in calls if c[:4] == ["api", "-X", "POST", "repos/o/r/issues"])
    assert rc == 0 and not [x for x in create if x.startswith("labels[]")] and "o_back" in text(gql(calls)), out


def file_twenty_is_under_twenty_calls():
    specs = [{"title": "T%d" % i, "body": "b", "labels": ["bug"], "status": "review" if i % 2 else "backlog"} for i in range(20)]
    (TMP / "batch.json").write_text(json.dumps(specs))
    rc, out, calls = run(["file"] + BOARD + ["--batch", str(TMP / "batch.json")])
    assert rc == 0, out
    creates = [c for c in calls if c[:4] == ["api", "-X", "POST", "repos/o/r/issues"]]
    assert len(creates) == 20 and len(gql(calls)) < 20 and len(gql(calls)) == 3, "%d creates, %d GraphQL" % (len(creates), len(gql(calls)))
    assert len([l for l in out.splitlines() if ": filed, column" in l]) == 20, out
    assert not [c for c in calls if c[0] != "api"], "porcelain call"


def file_failure_names_what_was_filed():
    specs = [{"title": "T%d" % i, "body": "b"} for i in range(3)]
    (TMP / "batch.json").write_text(json.dumps(specs))
    rc, out, calls = run(["file"] + BOARD + ["--batch", str(TMP / "batch.json")], failafter=1002)
    assert rc == 2 and "#1001" in out and "#1002" not in out.split("filed")[-1] and "track.py N STATUS" in out, (rc, out)


def file_missing_label_creates_nothing():
    (TMP / "b.md").write_text("x")
    rc, out, calls = run(["file"] + BOARD + ["--title", "T", "--body-file", str(TMP / "b.md"), "blocked"], labels=["bug"])
    assert rc == 2 and not rest_writes(calls) and "gh label create" in out, (rc, out)


def file_bad_input_exits_2():
    for bad in (["--title", "T"], ["--body-file", "x"], ["--batch", str(TMP / "nope.json")], ["--title", "", "--body-file", str(TMP / "b.md")]):
        rc, out, calls = run(["file"] + BOARD + bad)
        assert rc == 2 and not rest_writes(calls), (bad, rc, out)


def file_dry_run_creates_nothing():
    (TMP / "b.md").write_text("x")
    rc, out, calls = run(["file"] + BOARD + ["--dry-run", "--title", "T", "--body-file", str(TMP / "b.md")])
    assert rc == 0 and not rest_writes(calls) and "repos/o/r/issues" in out, (rc, out)


from datetime import datetime, timedelta, timezone
NOW = datetime.now(timezone.utc)
ago = lambda **k: (NOW - timedelta(**k)).strftime("%Y-%m-%dT%H:%M:%SZ")


def ri(n, title, ago_, labels=(), body="", pr=False, draft=False, user="Bot"):
    d = {"number": n, "title": title, "body": body, "updated_at": ago_, "draft": draft, "labels": [{"name": x} for x in labels],
         "user": {"type": user}}
    if pr:
        d["pull_request"] = {}
    return d


def rest_run(args, issues=(), prs=(), closed=(), milestones=(), extra=None, **state):
    base = "repos/o/r/"
    rest = {base + "issues": list(issues) + list(prs), base + "pulls": list(prs), base + "pulls?closed": list(closed),
            base + "milestones": list(milestones)}
    rest.update(extra or {})
    return run(["--repo", "o/r"] + args, rest=rest, **state)


def stale_lists_quiet_work():
    issues = [ri(1, "quiet work", ago(hours=5), ["status: in progress"]), ri(2, "busy work", ago(hours=5), ["status: in progress"]),
              ri(3, "no pr", ago(hours=3), ["status: in progress"])]
    prs = [ri(10, "old pr for #1", ago(hours=2), body="x", pr=True), ri(11, "fresh pr", ago(minutes=10), body="Closes #2", pr=True),
           ri(12, "clean three hours", ago(hours=3), pr=True), ri(13, "a draft", ago(hours=9), pr=True, draft=True),
           ri(14, "escalated", ago(hours=9), ["specter:escalated"], pr=True)]
    extra = {"repos/o/r/pulls/10": {"mergeable_state": "blocked"}, "repos/o/r/pulls/12": {"mergeable_state": "clean"}}
    rc, out, calls = rest_run(["--stale", "45m"], issues=issues, prs=prs, extra=extra)
    nums = [l.split()[0] for l in out.splitlines()]
    assert rc == 0 and sorted(nums) == ["#1", "#10", "#12", "#3"], (rc, out)
    assert "#2" not in nums and "#11" not in nums and "#13" not in nums and "#14" not in nums, out
    line = {l.split()[0]: l for l in out.splitlines()}
    assert "merge at the bar" in line["#12"] and "ping" in line["#10"] and "re-brief" in line["#3"] and "ping" in line["#1"], out
    assert "3h00m" in line["#12"] or "3h" in line["#12"], out
    assert not gql(calls) and not rest_writes(calls) and not [c for c in calls if c[0] != "api"], "stale read the board or wrote"
    rc, out, _ = rest_run(["--stale", "6h"], issues=issues, prs=prs, extra=extra)
    assert rc == 0 and [l.split()[0] for l in out.splitlines()] == [], out


def stale_failure_and_bad_duration_exit_2():
    rc, out, _ = rest_run(["--stale", "45m"], restfail=True)
    assert rc == 2 and "track:" in out, (rc, out)
    for bad in ("45", "0m", "x", "2w"):
        rc, out, calls = rest_run(["--stale", bad])
        assert rc == 2 and not calls, (bad, rc, out)


def status_prints_four_sections():
    issues = [ri(1, "quiet work", ago(hours=5), ["status: in progress"]),
              ri(20, "needs you", ago(hours=1), ["status: waiting on maintainer"])]
    prs = [ri(11, "fresh pr", ago(minutes=10), pr=True), ri(30, "stuck", ago(hours=2), ["specter:escalated"], pr=True)]
    closed = [dict(ri(40, "merged now", ago(hours=1), pr=True), merged_at=ago(hours=1)),
              dict(ri(41, "merged long ago", ago(days=3), pr=True), merged_at=ago(days=3)),
              dict(ri(42, "closed unmerged", ago(hours=1), pr=True), merged_at=None)]
    comments = {"repos/o/r/issues/20/comments": [{"user": {"type": "Bot"}, "body": "old\n- next: stale"},
                                                 {"user": {"type": "User"}, "body": "- next: human"},
                                                 {"user": {"type": "Bot"}, "body": "hold\n- next: say go"}],
                "repos/o/r/issues/30/comments": [{"user": {"type": "Bot"}, "body": "no next line"}]}
    ms = [{"title": "0.14", "open_issues": 3, "closed_issues": 5}]
    rc, out, calls = rest_run(["--status"], issues=issues, prs=prs, closed=closed, milestones=ms, extra=comments)
    heads = [l for l in out.splitlines() if not l.startswith(" ")]
    assert rc == 0 and heads == ["Merged since " + heads[0][13:], "In flight", "Waiting on you", "Milestones"], out
    assert "#40" in out and "#41" not in out and "#42" not in out, out
    inflight = out.split("In flight")[1].split("Waiting on you")[0]
    assert "#1 " in inflight and "(stale)" in inflight.split("#1 ")[1].splitlines()[0] and "(stale)" not in inflight.split("#11 ")[1].splitlines()[0], out
    waiting = out.split("Waiting on you")[1].split("Milestones")[0]
    assert "#20" in waiting and "- next: say go" in waiting and "human" not in waiting and "#30" in waiting, out
    assert "0.14: 3 open, 5 closed" in out, out
    assert not gql(calls) and not rest_writes(calls), "status read the board or wrote"
    rc, out, _ = rest_run(["--status", "--since", ago(days=5)], closed=closed)
    assert "#41" in out, out
    rc, out, _ = rest_run(["--status"])
    assert rc == 0 and out.count("none") == 4, out


for name, fn in list(globals().items()):
    if name.startswith(("audit_", "stale_", "status_", "move_", "bad_", "preflight_", "file_")) and callable(fn):
        case(name, fn)
sys.exit(1 if failed else 0)
