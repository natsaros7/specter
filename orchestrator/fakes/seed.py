"""Fixture writer for the fake platform (G6, o17): journals under $HOME/.specter-run and the fake gh's stores under $HOME.
Usage: seed.py journal <run-id> <events-json> | pr <json> | issue <json> | comments <json> | events <number> <pages-json>
A journal event gets ts and, for task_start, feature f, n 1 and repo o/r unless given (organize_stage: repo o/r, as organize.py
writes it); a pr gets the bot as author, the branch orch/f/task-1, its marker (from headRefOid) and an old createdAt unless given;
an issue is the bot's, numbered from 100."""
import json
import os
import sys

home = os.environ["HOME"]
kind, *a = sys.argv[1:]
BOT = {"login": "factory[bot]", "type": "Bot"}


def load(n):
    f = f"{home}/gh.{n}"
    return json.load(open(f)) if os.path.exists(f) else []


def save(n, v):
    json.dump(v, open(f"{home}/gh.{n}", "w"))


if kind == "journal":
    d = f"{home}/.specter-run/journal"
    os.makedirs(d, exist_ok=True)
    with open(f"{d}/{a[0]}.jsonl", "w") as f:
        for e in json.loads(a[1]):
            e = {"ts": "2026-01-01T00:00:00Z", **e}
            if e["event"] == "task_start":
                e = {"feature": "f", "n": 1, "repo": "o/r", **e}
            if e["event"] == "organize_stage":
                e = {"repo": "o/r", **e}
            f.write(json.dumps(e) + "\n")
elif kind == "pr":
    prs, p = load("prs"), json.loads(a[0])
    p = {"number": len(prs) + 1, "state": "OPEN", "isDraft": False, "author": {"is_bot": True, "login": "app/factory"},
         "headRefName": "orch/f/task-1", "labels": [], "createdAt": "2026-01-01T00:00:00Z", **p}
    p.setdefault("body", f"x\n\n<!-- specter:bot obj=pr task=f/1 head={p['headRefOid']} -->\n")
    p.setdefault("url", f"https://github.com/o/r/pull/{p['number']}")
    save("prs", prs + [p])
elif kind == "issue":
    iss, i = load("issues"), json.loads(a[0])
    i = {"number": 100 + len(iss), "title": "t", "body": "", "labels": [], "user": BOT, "state": "open", **i}
    i["labels"] = [{"name": n} for n in i["labels"]]
    i.setdefault("html_url", f"https://github.com/o/r/issues/{i['number']}")
    save("issues", iss + [i])
elif kind == "comments":
    cs, c = load("comments"), json.loads(a[0])
    save("comments", cs + [{"id": len(cs) + 1, "user": BOT, **c}])
elif kind == "events":
    ev = {}
    if os.path.exists(f"{home}/gh.events"):
        ev = json.load(open(f"{home}/gh.events"))
    ev[a[0]] = json.loads(a[1])
    json.dump(ev, open(f"{home}/gh.events", "w"))
