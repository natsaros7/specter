"""The pull requests that wait for the maintainer (v400, #845): `board --refresh-prs` writes them per repository into prs.json
(REQ-V400-01); the board reads that file back with its age (REQ-V400-02) and adds a delivered run's own PR at a human tier
from its journal, before any refresh (REQ-V400-03). Only refresh() touches the network (one or two read-only `gh pr list` calls); PR text
is untrusted: bodies are read for the Risk tier line and never kept, titles are escaped by the view. Stdlib only."""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

from board_proc import ts

REPO = re.compile(r"[A-Za-z0-9][\w.-]{0,99}/[\w.-]{1,100}")  # owner/name: never an option to gh
TIER = re.compile(r"^- tier: \S+ \(reviewer: \S+, human: (none|spot|required)\)", re.M)
RAISED = re.compile(r"^- human: none → (spot|required)", re.M)  # ready.py's raise
TASK = re.compile(r"orch/[\w.-]+/task-\d+")
INTEGRATION = re.compile(r"orch/[\w.-]+/integration")
HUMAN = ("spot", "required")
STALE_S = 86400  # a list older than a day is greyed
FRESH_S = 7 * 86400  # a run's own PR shows from its journal this long after it opened; older, only a refreshed list shows it (#852)
MAX_PRS, MAX_TEXT, MAX_FILE = 200, 300, 5_000_000
MAX_OWN = 100  # a repository's newest story and spec PRs whose state a refresh keeps
OPENED = ("spec_pr_opened", "story_pr_opened")
FIELDS = "number,title,url,author,baseRefName,headRefName,isDraft,body"


def needs(p):
    """Why an open PR waits for a human, or None: its Risk tier, a story PR, or a hand PR into a story's integration branch."""
    body = p.get("body") if isinstance(p.get("body"), str) else ""
    head, base = str(p.get("headRefName") or ""), str(p.get("baseRefName") or "")
    human = (RAISED.search(body) or TIER.search(body) or [None, None])[1]
    if human in HUMAN:
        return f"human {human}"
    if INTEGRATION.fullmatch(head):
        return "story PR"
    if INTEGRATION.fullmatch(base) and not TASK.fullmatch(head):
        return f"into {base}"
    return None


def _text(v):
    return str(v)[:MAX_TEXT].encode("utf-8", "replace").decode() if isinstance(v, (str, int)) and not isinstance(v, bool) else ""


def _item(p, why=None):
    """The fields the pane shows; checked again on read, as prs.json is plain JSON anyone could have written."""
    a = p.get("author")
    return {"number": p["number"] if type(p.get("number")) is int else "?", "title": _text(p.get("title")), "url": _text(p.get("url")),
            "author": _text(a.get("login") if isinstance(a, dict) else a), "why": _text(why if why is not None else p.get("why"))}


def repo_of(path):
    try:
        r = json.loads(Path(path).read_text()).get("platform", {}).get("repo")
    except (OSError, ValueError, AttributeError, RecursionError):
        return None
    return r if isinstance(r, str) and REPO.fullmatch(r) else None


def own(state, repo):
    """The urls of repo's spec and story PRs the organizer's journals opened, newest first, MAX_OWN at most."""
    out, at = [], f"https://github.com/{repo}/pull/"
    for p in sorted((Path(state) / "journal").glob("*.jsonl"), reverse=True):
        try:
            lines = [ln for ln in p.read_text(errors="replace").splitlines() if "_pr_opened" in ln]
        except OSError:
            continue
        for ln in lines:
            try:
                e = json.loads(ln)
            except (ValueError, RecursionError):
                continue
            url = e.get("url") if isinstance(e, dict) and e.get("event") in OPENED else None
            if isinstance(url, str) and url.startswith(at) and url[len(at):].isdigit() and url not in out:
                out.append(url)
        if len(out) >= MAX_OWN:
            break
    return out[:MAX_OWN]


def _gh(args):
    """The JSON list a read-only gh call prints; None, said on stderr, when it fails."""
    try:
        r = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)  # noqa: env - the user's own gh login
        raw = json.loads(r.stdout) if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, ValueError, RecursionError) as e:
        print(f"prs: gh failed: {e}", file=sys.stderr)
        return None
    if isinstance(raw, list):
        return raw
    print(f"prs: gh exited {r.returncode}: {r.stderr.strip()[-300:]}", file=sys.stderr)
    return None


def _own_states(state, repo, raw, known):
    """REQ-V470-06: {url: {"state", "merged"}} of the repo's story and spec PRs: the open list answers most; one more read-only call
    answers those that left it since. A merged one stays merged and is never asked again; one gh cannot answer keeps what was known."""
    urls = own(state, repo)
    draft = {p.get("url"): bool(p.get("isDraft")) for p in raw if isinstance(p, dict)}
    out = {u: {"state": "draft" if draft[u] else "open", "merged": None} if u in draft else known[u] for u in urls if u in draft or u in known}
    left = [u for u in urls if u not in draft and (known.get(u) or {}).get("state") not in ("merged", "closed")]
    if left:
        for p in _gh(["pr", "list", "--repo", repo, "--state", "closed", "--json", "url,state,mergedAt", "--limit", str(MAX_PRS)]) or ():
            if isinstance(p, dict) and p.get("url") in left:
                out[p["url"]] = {"state": "merged" if p.get("state") == "MERGED" else "closed", "merged": ts(p.get("mergedAt"))}
    return {u: out[u] for u in urls if u in out}


def refresh(state, write_file, path=None):
    """At most two read-only gh calls for the config's platform.repo; its entry in prs.json rewritten (atomic), the others kept. 0 ok,
    1 gh failed (the file stays), 2 no repository."""
    repo = repo_of(path or Path(state) / "config.json")
    if repo is None:
        print('prs: the config names no platform.repo ("owner/name")', file=sys.stderr)
        return 2
    # shortcut: the first MAX_PRS open PRs only, with no sign of a cut; upgrade when a repository passes it
    t0 = time.time()  # before the call: a PR that opens while gh runs is not read as merged
    raw = _gh(["pr", "list", "--repo", repo, "--state", "open", "--json", FIELDS, "--limit", str(MAX_PRS)])
    if raw is None:
        return 1
    keep = [_item(p, why) for p in raw if isinstance(p, dict) and not p.get("isDraft") and (why := needs(p))]
    was = _repos(state)
    repos = {k: v for k, v in was.items() if k and k != repo}  # "": the old hand-made list goes on the first refresh
    repos[repo] = {"fetched": t0, "prs": keep, "own": _own_states(state, repo, raw, (was.get(repo) or {}).get("own", {}))}
    write_file(Path(state) / "prs.json", json.dumps({"repos": repos}, indent=1) + "\n")
    print(f"prs: {len(keep)} waiting for a human in {repo}")
    return 0


def _repos(state):
    """prs.json's {repo: {"fetched", "prs"}}; the old hand-made bare list reads as one list of unknown age."""
    try:
        p = Path(state) / "prs.json"
        data = json.loads(p.read_text(errors="replace")) if p.stat().st_size <= MAX_FILE else {}
    except (OSError, ValueError, RecursionError):
        return {}
    if isinstance(data, list):
        data = {"repos": {"": {"fetched": None, "prs": data}}}
    out = {}
    for repo, e in (data.get("repos") or {}).items() if isinstance(data, dict) and isinstance(data.get("repos"), dict) else ():
        if isinstance(e, dict) and isinstance(repo, str):
            prs = e.get("prs") if isinstance(e.get("prs"), list) else []
            out[repo] = {"fetched": _epoch(e.get("fetched")),
                         "prs": [_item(p) for p in prs[:MAX_PRS] if isinstance(p, dict)], "own": _known(e.get("own"))}
    return out


def _epoch(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and 9e8 < v < 4e9 else None


def _known(own_):
    """The kept states, checked again on read: prs.json is plain JSON anyone could have written."""
    return {u: {"state": x["state"], "merged": _epoch(x.get("merged"))} for u, x in list(own_.items())[:MAX_OWN]
            if isinstance(x, dict) and x.get("state") in ("open", "draft", "merged", "closed")} if isinstance(own_, dict) else {}


def states(state):
    """{url: {"state", "merged", "fetched"}} of every story and spec PR the last refreshes kept (REQ-V470-06)."""
    return {u: {**x, "fetched": e["fetched"]} for e in _repos(state).values() for u, x in e["own"].items()}


def ask(ev):
    """A delivered run's PR that waits for a human, from its journal: (human, url, opened) or None."""
    tier = next((e.get("tier") for e in reversed(ev) if e.get("event") == "tier"), None)
    human = tier.get("human") if isinstance(tier, dict) else None
    opened = next((e for e in reversed(ev) if e.get("event") == "pr_opened"), None)
    if human not in HUMAN or not opened or opened.get("draft") or not isinstance(opened.get("url"), str):
        return None
    return human, opened["url"], ts(opened.get("ts"))


def waiting(state, runs, now, only=None):
    """(the PRs for Waiting on you, {repo: fetched}): the refreshed lists, then each delivered run's own PR at a human tier that
    no newer refresh of its repository has dropped (merged or closed) and no refreshed entry already shows. only: that repository's."""
    repos = {r: e for r, e in _repos(state).items() if only in (None, r)}
    out = [{**p, "stale": f is None or now - f > STALE_S, "fetched": f, "source": "refresh"}
           for r, e in repos.items() for f in (e["fetched"],) for p in e["prs"]]
    seen = {p["url"] for p in out}
    for run in runs:
        a = run.get("ask") if run.get("outcome") == "PR pushed" else None
        if not a or a[1] in seen:
            continue
        human, url, opened = a
        if opened is None or now - opened > FRESH_S:
            continue  # an old journal is no live ask: a refresh lists it if it still waits
        e = repos.get(run.get("repo") or "")
        if e and e["fetched"] is not None and opened is not None and e["fetched"] > opened:
            continue  # refreshed after it opened and not listed: merged or closed
        m = re.search(r"/pull/(\d+)$", url)
        seen.add(url)
        out.append({"number": int(m[1]) if m else "?", "title": f'{run["feature"]} · task {run["n"]}', "url": url[:MAX_TEXT],
                    "author": "the factory", "why": f"human {human}", "stale": False, "fetched": None,
                    "source": "journal"})
    return out, {r: e["fetched"] for r, e in repos.items()}
