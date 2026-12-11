"""The issue format (v220 design.md): the section parser, the kind rule, the structure findings `track.py --audit` prints,
the `tracker` config of spec-kit.json, the type label `file` and `edit` set, and the Next up list. Python 3.8+, stdlib only,
no gh call and no CLI: track.py reads and writes, this module only judges. Issue bodies are untrusted text: parsed, never
run, and never quoted in a finding (fixed words, numbers, label and repo names only).

An issue is a node as the audit's GraphQL page gives it: number, state, title, body, authorAssociation, milestone{title},
labels{nodes{name}}, parent{number state repository{nameWithOwner}}.
"""
import json
import re

KINDS = ("goal", "story", "task", "bug", "follow-up", "retro")
_SHARED = ("Goal", "Why", "Done when", "Parent", "Spec")
_OWN = {"goal": (), "story": ("Tasks",), "task": ("Spec task", "Touches"), "bug": ("Repro", "Expected"), "follow-up": ("Source",),
        "retro": ("Root cause", "Source")}
SECTIONS = {k: _SHARED + own + ("Pick-up prompt",) for k, own in _OWN.items()}  # template order; kit/templates/issues/<kind>.md
DEFAULTS = {"goal": None,
            "type_labels": {"enhancement": "task", "documentation": "task", "bug": "bug", "follow-up": "follow-up", "retro": "retro"},
            "version_label": "^v[0-9]+$"}
COLLABORATORS = ("OWNER", "MEMBER", "COLLABORATOR")
PROMPT_KEYS, PROMPT_MAX = ("Goal", "Read", "Do", "Gate"), 8
BOT = re.compile(r"^<!-- specter:\w+ obj=", re.M)  # the marker orchestrator/platform_gh.py `_find` matches
FRONT = re.compile(r"---\n.*?^---[ \t]*$\n?", re.S | re.M)
HEADING = re.compile(r"^##\s+(.+?)\s*#*\s*$")
REF = re.compile(r"(?<![\w/.-])#(\d+)")  # owner/name#5 is another repo's issue, as in track.py
PLACEHOLDER = re.compile(r"<[^<>]*>")
MARKS = re.compile(r"^\s*(?:[-*]\s+|\d+\.\s+)?(?:\[[ xX]?\]\s*)?#*\s*")  # list, checkbox and # marks
KEY = re.compile(r"^\s*[A-Za-z][\w -]*:")


def is_fence(line):
    return line.lstrip().startswith(("```", "~~~"))


def is_empty(line):
    """Blank, a fence line, or a placeholder: no letter or digit left once <...> spans, list marks and a Key: label go.
    shortcut: a line that is only an <https://...> autolink reads as empty; write the link bare."""
    if is_fence(line):
        return True
    prev = None
    while prev != line:
        prev, line = line, PLACEHOLDER.sub("", line)
    return not re.search(r"[^\W_]", KEY.sub("", MARKS.sub("", line), count=1))


def is_bot(body):
    return bool(BOT.search(body or ""))


def parse(body):
    """(summary lines, {section name: its lines}): front matter and comments dropped, `## ` headings outside fences start
    sections, names lower-cased. shortcut: a repeated section keeps the first and is not reported; report it if seen."""
    text = (body or "").replace("\r\n", "\n")
    m = FRONT.match(text)
    text = re.sub(r"<!--.*?-->", "", text[m.end():] if m else text, flags=re.S)
    summary, sections, cur, fence = [], {}, None, False
    for line in text.splitlines():
        head = None if fence else HEADING.match(line)
        if head:
            name = " ".join(head.group(1).rstrip(":").lower().split())
            cur = None if name in sections else sections.setdefault(name, [])
            continue
        fence ^= is_fence(line)
        if cur is not None:
            cur.append(line)
        elif not sections and not is_empty(line):
            summary.append(line)
    return summary, sections


def present(lines):
    return any(not is_empty(line) for line in lines)


def said_parent(sections):
    """The Parent section's first #N in this repo, or None."""
    m = REF.search(" ".join(sections.get("parent", [])))
    return int(m.group(1)) if m else None


def body_findings(body, kind):
    """The findings a body gives on its own, for its kind: summary, missing sections, the pick-up prompt, the Parent text."""
    summary, secs = parse(body)
    out = [] if len(summary) == 1 else ["summary is %d lines, want 1" % len(summary)] if summary else ["no summary line"]
    missing = [s for s in SECTIONS[kind] if not present(secs.get(s.lower(), []))]
    if missing:
        out.append("missing section(s): %s (%s)" % (", ".join(missing), kind))
    prompt = secs.get("pick-up prompt", [])
    if present(prompt):
        n = sum(1 for line in prompt if line.strip() and not is_fence(line))
        if n > PROMPT_MAX:
            out.append("pick-up prompt has %d lines, want at most %d" % (n, PROMPT_MAX))
        filled = [line.lstrip() for line in prompt if not is_empty(line)]  # a key on a placeholder line is not there
        out += ["pick-up prompt lacks %s:" % k for k in PROMPT_KEYS if not any(line.startswith(k + ":") for line in filled)]
    parent = [line for line in secs.get("parent", []) if not is_empty(line)]  # never quoted: findings carry no issue text
    if parent and kind == "goal" and not re.search(r"\bgoal\b", " ".join(parent), re.I):
        out.append("Parent does not say goal")
    elif parent and kind != "goal" and said_parent(secs) is None:
        out.append("Parent has no #N")
    return out


def labels_of(issue):
    return [x["name"] for x in issue["labels"]["nodes"]]


def kind(issue, cfg, parent):
    """goal by number; else bug, follow-up or retro by its one type label; else story under the goal, task anywhere else."""
    if issue["number"] == cfg["goal"]:
        return "goal"
    types = [cfg["type_labels"][x] for x in labels_of(issue) if x in cfg["type_labels"]]
    if len(types) == 1 and types[0] in ("bug", "follow-up", "retro"):
        return types[0]
    return "story" if parent is not None and parent == cfg["goal"] else "task"


def check(issues, cfg, repo):
    """The structure check over the open issues: `#N structure: <finding>` and `#N untriaged: <title>` lines, sorted by
    number then text. The parent is the native sub-issue parent when it is in repo, else the Parent section's #N."""
    opn = {i["number"]: i for i in issues if i["state"] == "OPEN"}
    info = {}
    for n, i in opn.items():
        nat = i.get("parent")
        here = nat and nat["repository"]["nameWithOwner"].lower() == repo.lower()
        native = nat["number"] if here else None
        foreign = "%s#%d" % (nat["repository"]["nameWithOwner"], nat["number"]) if nat and not here else None
        said = said_parent(parse(i.get("body"))[1])
        par = native or said
        info[n] = (native, foreign, said, par, kind(i, cfg, par))
    goal = cfg["goal"]
    lines = [] if goal in opn else ["#%d structure: goal #%d is not an open issue" % (goal, goal)]
    for n, i in opn.items():
        lines += ["#%d %s" % (n, text) for text in issue_lines(i, info, cfg)]
    return sorted(lines, key=lambda line: (int(line[1:].split(" ", 1)[0]), line))


def issue_lines(issue, info, cfg):
    body = issue.get("body") or ""
    if is_bot(body):  # bot-filed items keep the orchestrator's shape; shortcut: the marker alone decides, add _find's author test if abused
        return []
    if issue["authorAssociation"] not in COLLABORATORS and not issue["milestone"]:  # by key: a query without them fails
        # a stranger's issue lists, never fails; its title stays out: merge_bar prints findings into the controller's context
        return ["untriaged: opened by %s, no milestone" % issue["authorAssociation"]]
    native, foreign, said, par, k = info[issue["number"]]
    out = []
    if k != "goal":
        if foreign:
            out.append("parent %s is in another repository" % foreign)
        if native and said and native != said:
            out.append("parent #%d, but the body says #%d" % (native, said))
        if k != "story" and par is None and not foreign:
            out.append("no parent")
        elif k != "story" and par is not None and par not in info:
            out.append("parent #%d is not open" % par)
        elif k != "story" and par is not None and info[par][4] != "story":
            out.append("parent #%d is not a story" % par)
    if not issue["milestone"]:
        out.append("no milestone")
    names = labels_of(issue)
    types = sorted(x for x in names if x in cfg["type_labels"])
    if not types:
        out.append("type labels: none, want one of " + ", ".join(cfg["type_labels"]))
    elif len(types) > 1:
        out.append("type labels: %s, want one" % ", ".join(types))
    out += ["version label " + x for x in names if re.search(cfg["version_label"], x)]
    return ["structure: " + x for x in out + body_findings(body, k)]


def load_config(path):
    """The `tracker` key of the spec-kit.json at path, each missing key at its default; ValueError naming a bad key."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return dict(DEFAULTS)
    except (OSError, ValueError) as e:
        raise ValueError("spec-kit.json: %s" % e)
    if not isinstance(data, dict):
        raise ValueError("spec-kit.json: not a JSON object")
    tracker = data.get("tracker", {})
    if not isinstance(tracker, dict):
        bad("", "an object", tracker)
    for key in tracker:
        if key not in DEFAULTS:
            raise ValueError("spec-kit.json: tracker.%s is not a key, want %s" % (key, ", ".join(DEFAULTS)))
    cfg = dict(DEFAULTS, **tracker)
    g, t, v = cfg["goal"], cfg["type_labels"], cfg["version_label"]
    if not (g is None or (type(g) is int and g > 0)):
        bad("goal", "a positive integer or null", g)
    if not (isinstance(t, dict) and all(k in KINDS for k in t.values()) and "task" in t.values()):
        bad("type_labels", "an object of label to kind (%s), one kind task at least" % ", ".join(KINDS), t)
    try:
        compiles = isinstance(v, str) and re.compile(v)
    except re.error:
        compiles = False
    if not compiles:
        bad("version_label", "a regular expression string", v)
    return cfg


def bad(key, want, value):
    raise ValueError("spec-kit.json: tracker%s must be %s, got %s" % (key and "." + key, want, json.dumps(value)))


def type_label(kind_, labels, cfg):
    """The first of labels that is a type label, else the kind's default: the first type label of that kind (task for a
    goal or story)."""
    want = "task" if kind_ in ("goal", "story") else kind_
    found = next((x for x in labels if x in cfg["type_labels"]), None)
    found = found or next((x for x, k in cfg["type_labels"].items() if k == want), None)
    if found is None:
        raise ValueError("spec-kit.json: tracker.type_labels has no label of kind %s" % want)
    return found


def label_changes(kind_, current, cfg, label=None):
    """(labels to add, labels to remove) so an issue holding current ends with exactly one type label (label, else the
    first current one of the kind's own, so documentation stays documentation, else the kind's default) and no version
    label."""
    want = "task" if kind_ in ("goal", "story") else kind_
    t = type_label(kind_, [label] if label else [x for x in current if cfg["type_labels"].get(x) == want], cfg)
    drop = [x for x in current if x != t and (x in cfg["type_labels"] or re.search(cfg["version_label"], x))]
    return ([] if t in current else [t]), drop


def next_up(stories, repo=None):
    """`N. #n title` for each open story in the goal's order: its first open sub-issue in order, else the story itself; one
    from another repository than repo reads `owner/name#n`. stories: the goal's subIssues nodes, each with its own
    subIssues{nodes}; a node without repository{nameWithOwner} counts as repo's."""
    picks = [next((t for t in s["subIssues"]["nodes"] if t["state"] == "OPEN"), s) for s in stories if s["state"] == "OPEN"]
    where = lambda p: (p.get("repository") or {}).get("nameWithOwner") or repo or ""
    return ["%d. %s#%d %s" % (i, "" if where(p).lower() == (repo or "").lower() else where(p), p["number"], p["title"])
            for i, p in enumerate(picks, 1)]


def entries(raw, status, statuses):
    """The `track.py file` entries, checked: [{title, body, labels, status, kind, milestone}]; ValueError on a bad one."""
    out = []
    for i, r in enumerate(raw if isinstance(raw, list) else [None], 1):
        if not (isinstance(r, dict) and isinstance(r.get("title"), str) and r["title"].strip() and isinstance(r.get("body", ""), str)
                and isinstance(r.get("labels") or [], list) and all(isinstance(x, str) for x in r.get("labels") or [])
                and r.get("status", status) in statuses and r.get("kind") in KINDS + (None,) and isinstance(r.get("milestone") or "", str)):
            raise ValueError("entry %d wants a title, a string body, a list of labels, a status of %s, a kind of %s or none, and a "
                             "milestone title or none: %r" % (i, ", ".join(statuses), ", ".join(KINDS), r))
        out.append({"title": r["title"], "body": r.get("body", ""), "labels": list(r.get("labels") or []), "status": r.get("status", status),
                    "kind": r.get("kind"), "milestone": r.get("milestone")})
    if not out:
        raise ValueError("nothing to file")
    return out


def refusals(items):
    """`entry N: <finding>` for a bot marker in any item's body (it would exempt the issue from the check, and only
    specter-run writes one), and each body finding of each item that names a kind (items: dicts with kind and body)."""
    return ["entry %d: %s" % (i, f) for i, s in enumerate(items, 1)
            for f in (["the body carries a bot marker line"] if is_bot(s["body"]) else []) + (body_findings(s["body"], s["kind"]) if s["kind"] else [])]


def labels_for(kind_, labels, cfg):
    """labels with exactly one type label (the first given, else the kind's default) and no version label."""
    add, drop = label_changes(kind_, labels, cfg, type_label(kind_, labels, cfg))
    return [x for x in labels if x not in drop] + add


def body_parent(body, kind_):
    """The issue a body of this kind goes under: its Parent section's #N; none for a goal or no kind."""
    return None if kind_ in (None, "goal") else said_parent(parse(body)[1])


def order_moves(current, wanted):
    """The sub-issue priority moves that make wanted the first sub-issues, in that order, the rest after them as they were:
    (number, "before_id" or "after_id", the number it goes next to)."""
    if not wanted or len(set(wanted)) < len(wanted) or not set(wanted) <= set(current):
        raise ValueError("want distinct sub-issues of the parent, got %s" % ", ".join("#%d" % n for n in wanted))
    first = [] if wanted[0] == current[0] else [(wanted[0], "before_id", current[0])]
    return first + [(n, "after_id", prev) for prev, n in zip(wanted, wanted[1:])]
