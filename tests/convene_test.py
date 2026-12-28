"""convene.py's cases (v480 REQ-V480-01 and 02), run by G3 section 33f: `brief` writes one brief per lens from a question
file and the card's Lenses table, and refuses a bad question or card before writing anything; `call` reads the five
answers strictly and counts them by rule into the decision record or the escalation to the maintainer. One `ok <name>` or
`FAIL <name>: <why>` line per case; exit 1 if any fails."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "kit/scripts/convene.py"
LENSES = ("planner", "build", "inspection", "operations", "maintainer")
TMP = tempfile.TemporaryDirectory()
T = Path(TMP.name)
failed = []

CARD = """# Role: Board

## Lenses

| Lens | Weighs |
|---|---|
| planner | the spec and the plan |
| build | building it |
| inspection | the bar |
| operations | running it |
| maintainer | the owner's view |

## Never
"""
QUESTION = """Pick the store for run journals

The journals grow by 2 MB a run and the disk fills in a month. Decide where they live before the next release.

Evidence: `du -sh ~/.specter-run/journal` printed 1.9G.

```
A. not an option: inside a fence
```

A. Keep them local and rotate weekly: no new service; a week of history only.
B. Ship them to the object store: full history; one more credential to keep. (one-way)
C. Ask the maintainer to pick a retention policy (maintainer)

Recommended: A
"""


def run(*args, cwd=None):
    return subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), *map(str, args)], capture_output=True, text=True, cwd=cwd)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def case(name, fn):
    try:
        why = fn()
    except Exception as e:  # noqa: BLE001 - a crashing case is a failed case, with its error
        why = "%s: %s" % (type(e).__name__, e)
    print("ok " + name if not why else "FAIL %s: %s" % (name, why))
    if why:
        failed.append(name)


def fresh(name, question=QUESTION, card=CARD):
    d = T / name
    return write(d / "q.md", question), write(d / "board.md", card), d / "out"


def vote(key, why="the cheapest option that holds", reason=None):
    return "## Vote\n%s\n\n## Why\n%s\n%s" % (key, why, "Reason: %s\n" % reason if reason else "")


def answers(name, votes, question=QUESTION):
    """The question file and an answers dir holding one answer per lens; None leaves that lens's file out."""
    q, _, d = fresh(name, question)
    d.mkdir()
    for lens, text in zip(LENSES, votes):
        if text is not None:
            write(d / ("lens-%s.answer.md" % lens), text)
    return q, d


def call(name, votes, *extra, question=QUESTION):
    q, d = answers(name, votes, question)
    r = run("call", "--question", q, "--answers", d, "--json", *extra)
    if r.returncode:
        raise AssertionError("call exited %d: %s" % (r.returncode, r.stderr.strip()))
    return json.loads(r.stdout)


def brief_valid():
    q, c, out = fresh("brief")
    r = run("brief", "--question", q, "--out", out, "--card", c, "--who", "the build manager")
    if r.returncode:
        return "rc %d: %s" % (r.returncode, r.stderr)
    names = sorted(p.name for p in out.iterdir())
    if names != sorted("lens-%s.md" % lens for lens in LENSES):
        return "wrote %s" % names
    for lens, weighs in zip(LENSES, ("the spec and the plan", "building it", "the bar", "running it", "the owner's view")):
        b = (out / ("lens-%s.md" % lens)).read_text()
        for want in (weighs, "Pick the store for run journals", "Recommended: A", "the build manager", "## Vote", "## Why",
                     "Reason: goal change", str(out / ("lens-%s.answer.md" % lens))):
            if want not in b:
                return "%s's brief lacks %r" % (lens, want)
        fence = b.split("Pick the store for run journals")[0].rstrip().splitlines()[-1]
        if not fence.startswith("````"):
            return "the question is not fenced longer than its own fence: %r" % fence
    return None


def brief_answer_path():
    q, c, out = fresh("brief-path")
    r = run("brief", "--question", q, "--out", out, "--card", c, "--answer-path", "/box/outbox/lens-{lens}/report.md")
    b = (out / "lens-inspection.md").read_text() if not r.returncode else ""
    if "/box/outbox/lens-inspection/report.md" not in b or "lens-inspection.answer.md" in b:
        return "rc %d, the brief does not name the given path" % r.returncode
    return None


def brief_real_card():
    q, _, out = fresh("brief-card")
    r = run("brief", "--question", q, "--out", out, "--card", ROOT / "kit/roles/board.md")
    return None if not r.returncode and len(list(out.iterdir())) == 5 else "kit/roles/board.md: rc %d %s" % (r.returncode, r.stderr)


def brief_refused():
    opts = QUESTION.split("A. Keep")[0]
    bad = {
        "one option": opts + "A. Keep them.\n\nRecommended: A\n",
        "four options": QUESTION.replace("Recommended: A", "D. A fourth one.\n\nRecommended: A"),
        "a repeated key": QUESTION.replace("B. Ship", "A. Ship"),
        "keys out of order": QUESTION.replace("B. Ship", "C. Ship").replace("C. Ask", "B. Ask"),
        "a heading title": "# " + QUESTION,
        "no Recommended": QUESTION.replace("Recommended: A\n", ""),
        "an unknown Recommended": QUESTION.replace("Recommended: A", "Recommended: D"),
        "two Recommended": QUESTION + "Recommended: B\n",
    }
    for why, text in bad.items():
        q, c, out = fresh("refused-" + why.replace(" ", "-"), text)
        r = run("brief", "--question", q, "--out", out, "--card", c)
        if r.returncode != 2 or (out.exists() and any(out.iterdir())) or len(r.stderr.strip().splitlines()) != 1:
            return "%s: rc %d, wrote %s, stderr %r" % (why, r.returncode, out.exists() and list(out.iterdir()), r.stderr)
    for why, card in (("no Lenses table", "# Role: Board\n"), ("four lenses", CARD.replace("| maintainer | the owner's view |\n", ""))):
        q, c, out = fresh("card-" + why.replace(" ", "-"), card=card)
        r = run("brief", "--question", q, "--out", out, "--card", c)
        if r.returncode != 2 or (out.exists() and any(out.iterdir())):
            return "card with %s: rc %d" % (why, r.returncode)
    return None


def call_unanimous():
    got = call("five-a", [vote("A")] * 5)
    t = got["text"]
    if got["call"] != "A" or got["handoff"] or got["invalid"] or got["votes"].get("A") != 5:
        return "got %s" % {k: got[k] for k in ("call", "handoff", "votes", "invalid")}
    for want in ("Decision: Pick the store for run journals", "Decided by: the Board", "The call: A.", "Door: two-way",
                 "Options weighed:", "planner (A): the cheapest option that holds"):
        if want not in t:
            return "the record lacks %r:\n%s" % (want, t)
    return None


def call_dissent():
    got = call("four-one", [vote("A")] * 3 + [vote("B", "history matters more")] + [vote("A")])
    t = got["text"]
    if got["call"] != "A" or "operations (B, dissent): history matters more" not in t or "The call: A." not in t:
        return "got %s:\n%s" % (got["call"], t)
    return None


def call_split():
    got = call("three-two", [vote("A"), vote("B", "b1"), vote("A"), vote("B", "b2"), vote("A")])
    t = got["text"]
    if got["call"] != "maintainer" or "Proposals (up to 3):" not in t or "Recommendation: A" not in t:
        return "got %s:\n%s" % (got["call"], t)
    if t.index("1. A.") > t.index("2. B.") or "split" not in t:
        return "A (3 votes) is not ranked first, or no split reason:\n" + t
    return None


def call_maintainer_vote():
    got = call("reserved", [vote("A")] * 4 + [vote("maintainer", "it touches AGENTS.md", "reserved item")])
    if got["call"] != "maintainer" or got["reason"] != "reserved item" or "reserved item" not in got["text"]:
        return "got %s, reason %s" % (got["call"], got["reason"])
    return None


def call_quorum():
    got = call("quorum", [vote("A"), None, vote("A"), "## Vote\nA\n", vote("A")])
    t = got["text"]
    if got["call"] != "maintainer" or sorted(got["invalid"]) != ["build", "operations"] or "Quorum:" not in t \
            or "fewer than 4 valid answers" not in t:
        return "got %s, invalid %s:\n%s" % (got["call"], got["invalid"], t)
    return None


def call_tie():
    q = QUESTION.replace("Recommended: A", "Recommended: B")
    got = call("tie", [vote("A"), vote("B"), vote("A"), vote("B"), vote("C")], question=q)
    t = got["text"]
    if got["call"] != "maintainer" or not t.index("1. B.") < t.index("2. A.") or "Recommendation: B" not in t:
        return "the recommended option does not break the tie:\n" + t
    return None


def call_handoff_door():
    got = call("handoff", [vote("C")] * 4 + [vote("A")])
    if got["call"] != "C" or got["handoff"] is not True or "Hand-off: the call goes to the maintainer" not in got["text"]:
        return "4 votes for a (maintainer) option: %s handoff %s" % (got["call"], got["handoff"])
    got = call("one-way", [vote("B")] * 5)
    if got["call"] != "B" or got["handoff"] or "Door: one-way" not in got["text"] or "(one-way)" in got["text"].split("The call:")[1]:
        return "a (one-way) option: %s\n%s" % (got["call"], got["text"])
    return None


def call_invalid_shapes():
    shapes = {
        "two keys": "## Vote\nA B\n\n## Why\nboth\n",
        "two vote lines": "## Vote\nA\nB\n\n## Why\nboth\n",
        "an unknown key": "## Vote\nD\n\n## Why\nnone of these\n",
        "an empty Why": "## Vote\nA\n\n## Why\n\n",
        "a Why with only the reason": "## Vote\nmaintainer\n\n## Why\nReason: goal change\n",
        "a maintainer vote without a reason": vote("maintainer", "not ours"),
        "an unlisted reason": vote("maintainer", "not ours", "cost"),
        "two Vote sections": "## Vote\nA\n\n## Vote\nA\n\n## Why\nboth\n",
        "two Why sections": vote("A") + "\n## Why\nagain\n",
        "no Why": "## Vote\nA\n",
        "a vote only in a fence": "```\n## Vote\nA\n```\n\n## Why\nfenced\n",
    }
    for why, text in shapes.items():
        got = call("shape-" + why.replace(" ", "-"), [vote("A")] * 4 + [text])
        if got["invalid"] != ["maintainer"] or got["call"] != "A":
            return "%s: invalid %s, call %s" % (why, got["invalid"], got["call"])
    got = call("shape-fenced-extra", [vote("A")] * 4 + ["```\n## Vote\nB\n```\n" + vote("**A**")])
    return None if got["invalid"] == [] and got["votes"].get("A") == 5 else "a fenced Vote beside a real one: %s" % got


def call_plain_and_refused():
    q, d = answers("plain", [vote("A")] * 5)
    r = run("call", "--question", q, "--answers", d)
    if r.returncode or not r.stdout.startswith("Decision: Pick the store"):
        return "plain form: rc %d %r" % (r.returncode, r.stdout[:80])
    r = run("call", "--question", q, "--answers", d.parent / "missing")
    if r.returncode != 2:
        return "a missing answers dir: rc %d" % r.returncode
    bad = write(d.parent / "bad.md", "# heading\n")
    r = run("call", "--question", bad, "--answers", d)
    if r.returncode != 2:
        return "a bad question: rc %d" % r.returncode
    path = write(d.parent / "box/lens-planner/report.md", vote("B"))
    for lens in LENSES[1:]:
        write(d.parent / ("box/lens-%s/report.md" % lens), vote("B"))
    r = run("call", "--question", q, "--answers", d, "--answer-path", str(path).replace("planner", "{lens}"), "--json")
    return None if not r.returncode and json.loads(r.stdout)["call"] == "B" else "--answer-path: rc %d %s" % (r.returncode, r.stdout)


def call_reason_forms():
    """A decorated Reason line still carries the veto: the brief's own backticks, bold, a bullet, a capital, a period."""
    for form in ("`Reason: reserved item`", "**Reason:** reserved item", "- Reason: reserved item", "Reason: Reserved item.",
                 "* `Reason: reserved item`", "reason: reserved item", "_Reason:_ reserved item"):
        text = "## Vote\n`maintainer`\n\n## Why\nit edits AGENTS.md\n%s\n" % form
        got = call("reason-" + str(abs(hash(form))), [vote("A")] * 4 + [text])
        if got["call"] != "maintainer" or got["reason"] != "reserved item" or got["invalid"]:
            return "%r: call %s, reason %s, invalid %s" % (form, got["call"], got["reason"], got["invalid"])
    fenced = "## Vote\nmaintainer\n\n## Why\nnot ours\n```\nReason: goal change\n```\n"
    got = call("reason-fenced", [vote("A")] * 4 + [fenced])
    return None if got["invalid"] == ["maintainer"] and got["call"] == "A" else "a fenced Reason counted: %s" % got


def call_reason_listed():
    """Only a Reason line naming a listed reason counts: a bulleted note beside it keeps the veto, and a vote whose why
    is a line labelled Reason with no listed reason is still a vote."""
    note = "## Vote\nmaintainer\n\n## Why\nit edits AGENTS.md\n- Reason: AGENTS.md is reserved\nReason: reserved item\n"
    got = call("reason-note", [vote("A")] * 4 + [note])
    if got["call"] != "maintainer" or got["reason"] != "reserved item" or got["invalid"]:
        return "a note beside the listed reason: call %s, reason %s, invalid %s" % (got["call"], got["reason"], got["invalid"])
    labelled = "## Vote\nB\n\n## Why\n**Reason:** B keeps full history\n"
    got = call("reason-label", [vote("A")] * 4 + [labelled])
    if got["invalid"] or got["votes"].get("B") != 1 or "B keeps full history" not in got["text"]:
        return "a why labelled Reason lost the vote: %s" % got
    return None


def call_two_reasons():
    """At least one listed reason carries the veto: two listed reasons, or one written twice, are recorded once each."""
    got = call("two-reasons", [vote("A")] * 4 + [vote("maintainer", "not ours\nReason: reserved item", "goal change")])
    if got["call"] != "maintainer" or got["reason"] != "goal change, reserved item" or got["invalid"]:
        return "two listed reasons: %s" % got
    got = call("same-reason", [vote("A")] * 4 + [vote("maintainer", "not ours\n`Reason: reserved item`", "reserved item")])
    return None if got["call"] == "maintainer" and got["reason"] == "reserved item" else "one reason twice: %s" % got


def call_cuts_at_words():
    """The Question line and each why are cut at a word boundary, with a cut mark, within 300 and 200 characters."""
    words = " ".join(["journal"] * 60)  # 479 characters, no word longer than 7
    q = QUESTION.replace("The journals grow by 2 MB a run", words)
    got = call("cut-words", [vote("B", words)] * 5, question=q)
    lines = got["text"].splitlines()
    ask = next(l for l in lines if l.startswith("Question: "))[len("Question: "):]
    why = next(l for l in lines if l.startswith("- planner"))[len("- planner (B): "):]
    for name, text, cap in (("Question", ask, 300), ("why", why, 200)):
        if len(text) > cap or not text.endswith("...") or text[:-3].split(" ")[-1] != "journal":
            return "%s not cut at a word within %d: %d %r" % (name, cap, len(text), text[-20:])
    return None


def call_ask_paragraph():
    """The Question line is the whole first paragraph after the title, and a fence ends it; a title's own mark is kept."""
    q = QUESTION.replace("The journals grow by 2 MB a run and the disk fills in a month. Decide where they live before the next release.",
                         "The journals grow\nby 2 MB a run.\n```\nfenced output\n```\nafter the fence").replace(
                         "Pick the store for run journals", "Where do journals live?")
    got = call("ask-para", [vote("A"), vote("B"), vote("A"), vote("B"), vote("C")], question=q)
    lines = got["text"].splitlines()
    if "Question: The journals grow by 2 MB a run." not in lines:
        return "the ask is not the first paragraph up to the fence: %r" % [l for l in lines if l.startswith("Question")]
    if not lines[0].startswith("Context: Where do journals live? The Board"):
        return "a title's mark doubled: %r" % lines[0]
    tight = "Keep the journals?\n\nThey fill the disk.\nA. Keep them.\nB. Drop them.\nA note after the options.\nRecommended: A\n"
    got = call("ask-tight", [vote("A"), vote("B")] * 2 + [vote("A")], question=tight)
    asked = [l for l in got["text"].splitlines() if l.startswith("Question")]
    return None if asked == ["Question: They fill the disk."] else "an option line did not end the paragraph: %r" % asked


def call_why_cut():
    long = "x" * 250
    got = call("why-cut", [vote("A", long + "\nsecond line")] + [vote("A")] * 4)
    line = next(l for l in got["text"].splitlines() if l.startswith("- planner"))
    if line != "- planner (A): " + "x" * 197 + "...":  # one word longer than the cap: cut inside it, marked
        return "the why is not its first line cut to 200: %r" % line[:60]
    return None


def call_fences_and_tokens():
    tilde = "~~~\n```\n## Vote\nB\n```\n~~~\n" + vote("a.")
    longer = "````\n```\n## Vote\nB\n````\n" + vote("A")
    got = call("fence-close", [tilde, longer] + [vote("A")] * 3)
    if got["invalid"] or got["votes"].get("A") != 5:
        return "a short or other-character fence closed a block, or `a.` is not A: %s" % got
    q = QUESTION.replace("(one-way)", "(one-way) (maintainer)")
    got = call("both-marks", [vote("B")] * 5, question=q)
    if got["call"] != "B" or not got["handoff"] or got["door"] != "one-way":
        return "an option with both marks: %s" % got
    return None


def call_tie_wording():
    q = QUESTION.replace("Recommended: A", "Recommended: C")
    got = call("tie-other", [vote("A"), vote("B"), vote("A"), vote("B"), None], question=q)
    t = got["text"]
    if "Recommendation: A" not in t or "recommendation breaks the tie" in t:
        return "a tie the recommendation does not break claims it does:\n" + t
    return None


def answer_path_needs_lens():
    q, d = answers("no-lens", [vote("A")] * 5)
    r = run("call", "--question", q, "--answers", d, "--answer-path", str(d / "lens-planner.answer.md"))
    if r.returncode != 2:
        return "call --answer-path without {lens}: rc %d (one answer counted five times)" % r.returncode
    q, c, out = fresh("no-lens-brief")
    r = run("brief", "--question", q, "--out", out, "--card", c, "--answer-path", "/x/answer.md")
    return None if r.returncode == 2 and not out.exists() else "brief --answer-path without {lens}: rc %d" % r.returncode


def brief_out_and_encoding():
    q, c, out = fresh("out-file")
    write(out, "a file\n")
    r = run("brief", "--question", q, "--out", out, "--card", c)
    if r.returncode != 2 or "Traceback" in r.stderr:
        return "--out naming a file: rc %d %s" % (r.returncode, r.stderr[-80:])
    q, c, out = fresh("ascii", QUESTION.replace("journals", "journaux \u00e9t\u00e9"))
    # an ASCII locale for real: no -I or -E here (they ignore the two variables that stop Python from coercing C to UTF-8); -s
    # keeps the user's site-packages out, and a script run by path puts only its own folder on sys.path, never the cwd
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "LANG": "C", "PYTHONCOERCECLOCALE": "0", "PYTHONUTF8": "0"}
    r = subprocess.run([sys.executable, "-B", "-s", str(SCRIPT), "brief", "--question", str(q), "--out", str(out), "--card", str(c)],
                       capture_output=True, text=True, env=env, encoding="utf-8", cwd=str(q.parent))
    if r.returncode:
        return "brief under LANG=C: rc %d %s" % (r.returncode, r.stderr[-120:])
    d = out.parent / "ans"
    for lens in LENSES:
        write(d / ("lens-%s.answer.md" % lens), vote("A", "\u00e9t\u00e9"))
    r = subprocess.run([sys.executable, "-B", "-s", str(SCRIPT), "call", "--question", str(q), "--answers", str(d)],
                       capture_output=True, text=True, env=env, encoding="utf-8", cwd=str(q.parent))
    return None if not r.returncode and "\u00e9t\u00e9" in r.stdout else "call under LANG=C: rc %d %s" % (r.returncode, r.stderr[-120:])


def usage():
    for args in ((), ("brief",), ("call", "--question"), ("vote", "--question", "q"), ("brief", "--question", "a", "--question", "b"),
                 ("call", "--json", "--json")):
        r = run(*args)
        if r.returncode != 2:
            return "%s: rc %d" % (args, r.returncode)
    return None


for name, fn in (("brief: five briefs quoting the question in a longer fence, the lens row, the answer shape and path", brief_valid),
                 ("brief: --answer-path replaces each lens's answer path", brief_answer_path),
                 ("brief: kit/roles/board.md has the Lenses table", brief_real_card),
                 ("brief: a bad question or card exits 2 with one line and writes nothing", brief_refused),
                 ("call: 5 votes for A give the record, call A, door two-way", call_unanimous),
                 ("call: 4 to 1 is the call with the dissent marked by its lens", call_dissent),
                 ("call: 3 to 2 is a split: the escalation, A ranked first", call_split),
                 ("call: one maintainer vote with a listed reason goes to the maintainer whatever the rest", call_maintainer_vote),
                 ("call: two invalid answers give the escalation with the quorum line", call_quorum),
                 ("call: the recommended option breaks a tie", call_tie),
                 ("call: a (maintainer) option is a hand-off; a (one-way) option sets the door", call_handoff_door),
                 ("call: each bad answer shape counts as invalid; a fenced Vote is not read", call_invalid_shapes),
                 ("call: the plain form; a missing dir or bad question exits 2; --answer-path reads those files", call_plain_and_refused),
                 ("call: a decorated Reason line keeps the maintainer veto; a fenced one is not read", call_reason_forms),
                 ("call: only a listed reason counts as the Reason line; a why labelled Reason is still a why", call_reason_listed),
                 ("call: at least one listed reason carries the veto; two are recorded once each", call_two_reasons),
                 ("call: the Question line and each why are cut at a word, with a mark", call_cuts_at_words),
                 ("call: the Question line is the first paragraph, ended by a fence; a title keeps its own mark", call_ask_paragraph),
                 ("call: each why is its first line, cut to 200 characters", call_why_cut),
                 ("call: a fence closes only on its own character and length; `a.` votes A; an option may carry both marks", call_fences_and_tokens),
                 ("call: a tie the recommendation does not break does not claim it did", call_tie_wording),
                 ("--answer-path without {lens} exits 2 in both modes", answer_path_needs_lens),
                 ("brief: --out naming a file exits 2; both modes write UTF-8 under an ASCII locale", brief_out_and_encoding),
                 ("usage errors exit 2", usage)):
    case(name, fn)
TMP.cleanup()
sys.exit(1 if failed else 0)
