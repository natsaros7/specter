"""inspection.py's cases (v270 REQ-V270-01 to 05), run by G3 section 33e: brief on a temporary repo with a two-row autonomy
profile, the re-review scope, gates-line, the advisories reader, and follow-up against a fake gh on PATH that logs its argv
and prints the merged PRs two to a page, one JSON array per page as an older gh does. One `ok <name>` or `FAIL <name>:
<why>` line per case; exit 1 if any fails."""
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "kit/scripts"
SCRIPT = SCRIPTS / "inspection.py"
sys.path.insert(0, str(SCRIPTS))
import inspection  # noqa: E402
import pr_body  # noqa: E402

TMP = tempfile.TemporaryDirectory()
T = Path(TMP.name)
failed = []
PROFILE = """# Autonomy

## Tiers
| Tier | Paths | Reviewer | Human |
|---|---|---|---|
| docs | `docs/*` | standard | spot |
| trust | `kit/scripts/*` | deep | required |
"""
BODY = """**In one line:** a review gets its depth from the label.

- **For you:** nothing to decide.

| Area | Before | After |
|---|---|---|
| review | by hand | one command |

**See it in action:** run `inspection.py brief`.

**Not in this PR:** the follow-up.

### Evidence
- the run log
"""
REVIEW = """### Review
VERDICT: BLOCKED
- reviewed at: {sha}
- gates at {sha}: rc PENDING (run by the controller)
| Severity | Location | Evidence | Trigger | Consequence | Fix |
|---|---|---|---|---|---|
| blocker | kit/scripts/x.py:3 | "return 1" | any input | wrong rc | return 0, and a test |
| advisory | kit/scripts/x.py:9 | a long line | | | follow-up: wrap it |
"""
THREE = """### Review
VERDICT: CLEAN
- reviewed at: {sha}
- gates at {sha}: rc 0 (run by the controller)
| Severity | Location | Evidence | Trigger | Consequence | Fix |
|---|---|---|---|---|---|
| advisory | a.py:1 | one | | | split it |
| **advisory** | b.py:2 | two | | | follow-up: rename |

### Blockers
None.

### Advisories
- c.py:3: the third, worth filing

### Notes
- checked the depth code
- ran the tests
- read the card
"""


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd or REPO, capture_output=True, text=True, check=True).stdout.strip()


def commit(path, text, msg):
    f = REPO / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text)
    git("add", path)
    git("commit", "-q", "-m", msg)
    return git("rev-parse", "HEAD")


def run(*args, env=None):
    return subprocess.run([sys.executable, "-B", str(SCRIPT), *args], capture_output=True, text=True, env=env)


def brief(head, out, *extra, feature="v9-demo"):
    return run("brief", "--specs", str(REPO / ".specs"), "--range", BASE + "..." + head, "--feature", feature, "--out", str(out), *extra)


def case(name, fn):
    try:
        why = fn()
    except Exception as e:  # noqa: BLE001 - a crashing case is a failed case, with its error
        why = "%s: %s" % (type(e).__name__, e)
    print("ok " + name if not why else "FAIL %s: %s" % (name, why))
    if why:
        failed.append(name)


REPO = T / "repo"
REPO.mkdir()
git("init", "-q", "-b", "main")
git("config", "user.email", "t@example.com")
git("config", "user.name", "t")
BASE = commit(".specs/steering/autonomy.md", PROFILE, "base")
DOCS = commit("docs/x.md", "doc\n", "docs only")
git("checkout", "-q", "--detach", BASE)
KIT = commit("kit/scripts/x.py", "x = 1\n", "a kit script")
FIX = commit("kit/scripts/x.py", "x = 2\n", "the fix")
git("checkout", "-q", "--detach", BASE)
ORCH = commit("orchestrator/x.py", "y = 1\n", "unmatched")
git("checkout", "-q", "--detach", BASE)
SIDE = commit("kit/scripts/y.py", "z = 1\n", "a side commit")
git("checkout", "-q", "--detach", BASE)
for i in range(7):
    MANY = commit("kit/scripts/m%d.py" % i, "m\n", "many %d" % i)
git("checkout", "-q", "--detach", DOCS)
MIXED = commit("kit/scripts/x.py", "x = 1\n", "a kit script on top of docs")
git("tag", "v1", KIT)
git("checkout", "-q", "--detach", BASE)
commit(".gitattributes", "kit/scripts/h.py -diff\n", "a change that marks its own code -diff")
HID = commit("kit/scripts/h.py", "secret = 1\n", "the code it hides")  # the work tree stays here: git diff reads its attributes
HAND = """### Review
VERDICT: BLOCKED
- reviewed at: {sha}
- gates at {sha}: rc PENDING (run by the session)
| Sev | Location | Evidence |
|---|---|---|
| **Blockers** | k.py:1 | a plural first cell under another header |
| advisory | short row |
### Blockers
1. kit/scripts/x.py:4: a run of five ````` backticks
2. kit/scripts/x.py:5: the second
### Advisories
- none
### Notes
- a note
- must-fix: kit/scripts/x.py:6: one from the notes
"""


def standard():
    out = T / "b-docs"
    r = brief(DOCS, out)
    text = (out / "brief.md").read_text() if r.returncode == 0 else ""
    patch = (out / "review.patch").read_text() if r.returncode == 0 else ""
    return (r.returncode and "exit %d: %s" % (r.returncode, r.stderr)) or \
        (r.stdout.splitlines()[:2] != ["depth: standard", "- why: docs (docs/x.md)"] and "stdout: " + r.stdout) or \
        ("+doc" not in patch and "review.patch: " + patch) or \
        (("Depth: standard" not in text or str(out / "review.patch") not in text or ".specs/features/v9-demo/" not in text
          or "git show %s:AGENTS.md" % BASE not in text or "On deep" in text) and "brief.md: " + text) or \
        ((out / "fix.patch").exists() and "fix.patch written without --since") or \
        ("Scope" in text and "a scope part without --since")


def deep():
    out = T / "b-kit"
    r = brief(KIT, out)
    text = (out / "brief.md").read_text() if r.returncode == 0 else ""
    return (r.returncode and "exit %d: %s" % (r.returncode, r.stderr)) or \
        (r.stdout.splitlines()[:2] != ["depth: deep, adversarial", "- why: trust (kit/scripts/x.py)"] and "stdout: " + r.stdout) or \
        ('"On deep: adversarial" section of your card' not in text and "brief.md: " + text)


def unmatched():
    r = brief(ORCH, T / "b-orch")
    return (r.returncode or r.stdout.splitlines()[:2] != ["depth: deep, adversarial", "- why: trust (orchestrator/x.py)"]) and \
        "exit %d: %s%s" % (r.returncode, r.stdout, r.stderr)


def five():
    r = brief(MANY, T / "b-many")
    why = r.stdout.splitlines()[1] if r.returncode == 0 else ""
    return why != "- why: trust (kit/scripts/m0.py, kit/scripts/m1.py, kit/scripts/m2.py, kit/scripts/m3.py, kit/scripts/m4.py)" and \
        "exit %d: %r %s" % (r.returncode, why, r.stderr)


def mixed():
    r = brief(MIXED, T / "b-mixed")
    return (r.returncode or r.stdout.splitlines()[1] != "- why: trust (kit/scripts/x.py)") and "exit %d: %s%s" % (r.returncode, r.stdout, r.stderr)


def tag_end():
    out = T / "b-tag"
    r = run("brief", "--specs", str(REPO / ".specs"), "--range", BASE + "...v1", "--feature", "v9-demo", "--out", str(out))
    return (r.returncode != 2 or "v1" not in r.stderr or out.exists()) and "exit %d: %s" % (r.returncode, r.stderr)


def bad_feature():
    r = brief(KIT, T / "b-feat", feature="../x")
    return r.returncode != 2 and "exit %d: %s" % (r.returncode, r.stderr)


def prev_file(sha, name="prev.md"):
    p = T / name
    p.write_text(REVIEW.format(sha=sha))
    return p


def scoped():
    out = T / "b-scope"
    r = brief(FIX, out, "--since", KIT, "--prev", str(prev_file(KIT)))
    text = (out / "brief.md").read_text() if r.returncode == 0 else ""
    fix = (out / "fix.patch").read_text() if r.returncode == 0 else ""
    review = (out / "review.patch").read_text() if r.returncode == 0 else ""
    fence = text[text.find("````"):text.rfind("````")] if "````" in text else ""
    return (r.returncode and "exit %d: %s" % (r.returncode, r.stderr)) or \
        (("-x = 1" not in fix or "+x = 2" not in fix or "new file" in fix) and "fix.patch is not the fix commit alone: " + fix) or \
        ("new file" not in review and "review.patch lost the whole change: " + review) or \
        ("| blocker | kit/scripts/x.py:3 |" not in fence and "the blocker row is not quoted in a fence: " + text) or \
        ("kit/scripts/x.py:9: a long line; follow-up: wrap it" not in text and "the advisory is not listed: " + text) or \
        ("- kit/scripts/x.py:3" in text and "the blocker is listed as a recorded advisory: " + text) or \
        ((str(out / "fix.patch") not in text or "(outside the fix)" not in text or "closed" not in text) and "the ask: " + text)


def not_ancestor():
    out = T / "b-anc"
    r = brief(FIX, out, "--since", SIDE, "--prev", str(prev_file(SIDE, "side.md")))
    return (r.returncode != 1 or len(r.stderr.strip().splitlines()) != 1 or out.exists()) and "exit %d: %s" % (r.returncode, r.stderr)


def other_review():
    out = T / "b-other"
    r = brief(FIX, out, "--since", KIT, "--prev", str(prev_file(BASE, "other.md")))
    return (r.returncode != 1 or out.exists()) and "exit %d: %s" % (r.returncode, r.stderr)


def half_since():
    r = brief(FIX, T / "b-half", "--since", KIT)
    return r.returncode != 2 and "exit %d: %s" % (r.returncode, r.stderr)


def gates_file(sha, verdict="ready (3 passed)", name="gates.md"):
    p = T / name
    p.write_text("noise\n### Gates\n- G1 Build: pass (ok)\n- started at: %s\n- commit: %s\n- verdict: %s\n" % (sha, sha, verdict))
    return p


def review_file(text, name="review.md"):
    p = T / name
    p.write_text(text)
    return p


def line_ready():
    rf = review_file(REVIEW.format(sha=KIT).replace("BLOCKED", "CLEAN").split("| Severity")[0])
    gf = gates_file(KIT[:7])
    r = run("gates-line", "--review", str(rf), "--gates", str(gf))
    text = rf.read_text()
    body, why = pr_body.fill_body(BODY, KIT, gf.read_text(), text)
    return (r.returncode and "exit %d: %s" % (r.returncode, r.stderr)) or \
        ("- gates at %s: rc 0 (run by the controller)\n" % KIT not in text and "line: " + text) or \
        (why and "fill_body refused: %s" % why)


def line_other_sha():
    rf = review_file(REVIEW.format(sha=KIT))
    before = rf.read_bytes()
    r = run("gates-line", "--review", str(rf), "--gates", str(gates_file(FIX)))
    return (r.returncode != 1 or rf.read_bytes() != before) and "exit %d: %s" % (r.returncode, r.stderr)


def line_red():
    rf = review_file(REVIEW.format(sha=KIT))
    r = run("gates-line", "--review", str(rf), "--gates", str(gates_file(KIT, "not ready (1 failed, 0 not run)")))
    return (r.returncode or "- gates at %s: rc 1 (run by the controller)\n" % KIT not in rf.read_text()) and \
        "exit %d: %s %s" % (r.returncode, r.stderr, rf.read_text())


def line_count():
    for n, text in ((0, REVIEW.format(sha=KIT).replace("- gates at", "- gated at")),
                    (2, REVIEW.format(sha=KIT) + "- gates at %s: rc 0 (run by me)\n" % KIT)):
        rf = review_file(text, "count%d.md" % n)
        before = rf.read_bytes()
        r = run("gates-line", "--review", str(rf), "--gates", str(gates_file(KIT)))
        if r.returncode != 1 or rf.read_bytes() != before:
            return "%d gates lines: exit %d: %s" % (n, r.returncode, r.stderr)
    return ""


def line_dirty():
    rf = review_file(REVIEW.format(sha=KIT))
    gf = T / "dirty.md"
    gf.write_text("### Gates\n- commit: %s+dirty\n- verdict: ready (1 passed)\n" % KIT)
    r = run("gates-line", "--review", str(rf), "--gates", str(gf))
    return r.returncode != 1 and "exit %d: %s" % (r.returncode, r.stderr)


def three_parts():
    got = inspection.advisories(THREE.format(sha=KIT))
    want = ["a.py:1: one; split it", "b.py:2: two; follow-up: rename", "c.py:3: the third, worth filing"]
    gf, rf = gates_file(KIT), review_file(THREE.format(sha=KIT), "three.md")
    body, why = pr_body.fill_body(BODY, KIT, gf.read_text(), rf.read_text())
    found = [f for f in pr_body.check(body, KIT) if "names a blocker" in f] if body else why
    return (got != want and "advisories: %r" % got) or (found and "check: %s" % found)


def shape():
    out = T / "b-shape"
    r = brief(KIT, out, "--who", "the controller")
    text = (out / "brief.md").read_text() if r.returncode == 0 else ""
    want = ["- rules: %s" % BASE, "- reviewed at: %s" % KIT, "- gates at %s: rc PENDING (run by the controller)" % KIT[:7]]
    block = text[text.rfind("```text\n") + 8:text.rfind("\n```")].replace("CLEAN or BLOCKED", "CLEAN")
    rf = review_file(block, "shaped.md")
    filled = run("gates-line", "--review", str(rf), "--gates", str(gates_file(KIT)))
    again = brief(FIX, T / "b-shape2", "--since", KIT, "--prev", str(rf))
    bar = pr_body.review_rules(pr_body.lines(gates_file(KIT).read_text() + rf.read_text()), KIT)
    dflt, bad, nl = brief(DOCS, T / "b-dflt"), brief(KIT, T / "b-who", "--who", "me) (x"), brief(KIT, T / "b-nl", "--who", "a\nb")
    dtext = (T / "b-dflt/brief.md").read_text() if dflt.returncode == 0 else ""
    return (r.returncode and "exit %d: %s" % (r.returncode, r.stderr)) or \
        (any(w not in text.splitlines() for w in want) and "brief.md lacks the Review block: " + text[-400:]) or \
        ((filled.returncode or again.returncode) and "the block does not round-trip: %s %s" % (filled.stderr, again.stderr)) or \
        (bar and "the bar refuses the block filled as handed out: %s" % bar) or \
        (nl.returncode != 2 and "a --who with a newline: exit %d" % nl.returncode) or \
        ("- gates at %s: rc PENDING (run by the session)" % DOCS[:7] not in dtext and "default who: " + dtext[-300:]) or \
        ((bad.returncode != 2 or (T / "b-who").exists()) and "a --who with parentheses: exit %d" % bad.returncode)


def fence_of(text, start):
    """The lines inside the first fence that opens after the line holding start."""
    lines = text.splitlines()
    i = next((k for k, l in enumerate(lines) if start in l), None)
    j = next((k for k in range(i + 1, len(lines)) if re.fullmatch(r"`{4,}text", lines[k])), None) if i is not None else None
    if j is None:
        return None, []
    k = next(k for k in range(j + 1, len(lines)) if lines[k] == lines[j][:-4])
    return lines[j][:-4], lines[j + 1:k]


def hand_prev():
    out = T / "b-hand"
    r = brief(FIX, out, "--since", KIT, "--prev", str(review_file(HAND.format(sha=KIT), "hand.md")))
    text = (out / "brief.md").read_text() if r.returncode == 0 else ""
    ticks, quoted = fence_of(text, "open blockers")
    return (r.returncode and "exit %d: %s" % (r.returncode, r.stderr)) or \
        (not any("k.py:1" in l for l in quoted) and "the plural row under Sev is not quoted: %r" % quoted) or \
        (not any("the second" in l for l in quoted) and "the heading's numbered items are not quoted: %r" % quoted) or \
        (not any("one from the notes" in l for l in quoted) and "the must-fix item is not quoted: %r" % quoted) or \
        (len(ticks or "") < 6 and "the fence (%r) does not outgrow a run of five backticks" % ticks) or \
        ("Already recorded" in text and "a `- none` item is listed as recorded: " + text)


def recorded_fenced():
    out = T / "b-rec"
    r = brief(FIX, out, "--since", KIT, "--prev", str(prev_file(KIT, "rec.md")))
    _, quoted = fence_of((out / "brief.md").read_text(), "Already recorded") if r.returncode == 0 else (None, [])
    return quoted != ["- kit/scripts/x.py:9: a long line; follow-up: wrap it"] and "recorded advisories not fenced: %r %s" % (quoted, r.stderr)


def blocked_none():
    for name, text in (("colon", REVIEW.format(sha=KIT)), ("bare", REVIEW.format(sha=KIT).replace("VERDICT: BLOCKED", "VERDICT BLOCKED"))):
        out = T / ("b-bnone-" + name)
        r = brief(FIX, out, "--since", KIT, "--prev", str(review_file(text.replace("| blocker |", "| advisory |"), "bnone.md")))
        if r.returncode != 1 or out.exists() or "not CLEAN" not in r.stderr:
            return "%s: exit %d: %s" % (name, r.returncode, r.stderr)
    return ""


def hidden():
    out = T / "b-hid"
    r = brief(HID, out)
    patch = (out / "review.patch").read_text() if r.returncode == 0 else ""
    return "+secret = 1" not in patch and "review.patch hides the code: exit %d %s %s" % (r.returncode, patch[-200:], r.stderr)


def line_last_block():
    red = "not ready (1 failed, 0 not run)"
    for first, last, want in (("ready (1 passed)", red, "1"), (red, "ready (1 passed)", "0")):
        rf, gf = review_file(REVIEW.format(sha=KIT), "last.md"), T / "two.md"
        gf.write_text(gates_file(KIT, first, "g1.md").read_text() + gates_file(KIT, last, "g2.md").read_text())
        r = run("gates-line", "--review", str(rf), "--gates", str(gf))
        if r.returncode or "rc %s (run by" % want not in rf.read_text():
            return "last block %s: exit %d %s %s" % (last, r.returncode, r.stderr, rf.read_text()[:200])
    return ""


def line_short_sha():
    rf = review_file(REVIEW.format(sha=KIT).replace("- gates at %s: rc PENDING" % KIT, "- gates at %s: rc 1" % KIT[:7]), "short.md")
    r = run("gates-line", "--review", str(rf), "--gates", str(gates_file(KIT)))
    return (r.returncode or "- gates at %s: rc 0 (run by the controller)\n" % KIT[:7] not in rf.read_text()) and \
        "exit %d: %s %s" % (r.returncode, r.stderr, rf.read_text()[:300])


def line_verdicts():
    rf = review_file(REVIEW.format(sha=KIT), "odd.md")
    before = rf.read_bytes()
    for verdict in ("readyish", "ready (1 passed) and more"):
        odd = run("gates-line", "--review", str(rf), "--gates", str(gates_file(KIT, verdict)))
        if odd.returncode != 1 or rf.read_bytes() != before:
            return "%s: exit %d, file %s" % (verdict, odd.returncode, "changed" if rf.read_bytes() != before else "kept")
    gf = T / "moved.md"
    gf.write_text("### Gates\n- G1 Build: pass (ok)\n- tree changed during gates\n- commit: %s\n- verdict: ready (1 passed)\n" % KIT)
    r = run("gates-line", "--review", str(rf), "--gates", str(gf))
    return (r.returncode or "rc 1 (run by" not in rf.read_text()) and "tree changed: exit %d %s" % (r.returncode, r.stderr)


def line_keeps_file():
    real, link = T / "crlf.md", T / "link.md"
    real.write_bytes(REVIEW.format(sha=KIT).replace("\n", "\r\n").encode())
    os.chmod(str(real), 0o644)
    link.symlink_to(real)
    r = run("gates-line", "--review", str(link), "--gates", str(gates_file(KIT)))
    want = REVIEW.format(sha=KIT).replace("rc PENDING", "rc 0").replace("\n", "\r\n").encode()
    return (r.returncode and "exit %d: %s" % (r.returncode, r.stderr)) or (real.read_bytes() != want and "bytes: %r" % real.read_bytes()[:300]) or \
        (not link.is_symlink() and "the symlink became a file") or (stat.S_IMODE(real.stat().st_mode) != 0o644 and "mode %o" % real.stat().st_mode)


def advisory_edges():
    text = ("| Severity | Location | Evidence | Fix |\n|---|---|---|---|\n| advisory | a.py:1 | e | f |\n\n### Advisories\n  an indented paragraph\n"
            "- none\n- b.py:2: kept\n#### More\n  not part of b\n")
    got = inspection.advisories(text)
    return got != ["a.py:1: e; f", "b.py:2: kept"] and "advisories: %r" % got


GH = r"""#!/usr/bin/env python3
import json, os, sys
open(os.environ["FAKE_LOG"], "a").write(json.dumps(sys.argv[1:]) + "\n")
if os.environ.get("FAKE_FAIL"):
    sys.exit("gh: HTTP 404: Not Found")
if "FAKE_OUT" in os.environ:
    sys.stdout.write(os.environ["FAKE_OUT"])
    sys.exit(0)
prs = json.load(open(os.environ["FAKE_PRS"]))
sys.stdout.write("".join(json.dumps(prs[i:i + 2]) for i in range(0, len(prs), 2)) or "[]")
"""
(T / "bin").mkdir()
(T / "bin/gh").write_text(GH)
(T / "bin/gh").chmod(0o755)
FILL = ("**In one line:** a task.\n\n### Advisories\n- outside.py: the author's own list, not a review item\n\n"
        "<!-- pr_body:fill -->\n%s\n<!-- /pr_body:fill -->\n")
TABLE = "| Severity | Location | Evidence | Fix |\n|---|---|---|---|\n"
PRS = [{"number": 12, "title": "Task two, by hand", "merged_at": "2026-12-02T10:00:00Z",
        "body": FILL % "### Review\n\n### Advisories\n- b.py:3: the hand item\n  wrapped on\n- dup.py:2:  twice;   fix d\n\n### Notes\n- n.py: a note"},
       {"number": 14, "title": "Closed, not merged", "merged_at": None, "body": FILL % (TABLE + "| advisory | z.py:1 | never | |")},
       {"number": 10, "title": "Task one", "merged_at": "2026-12-01T10:00:00Z",
        "body": FILL % (TABLE + "| advisory | a.py:1 | one | fix a |\n| advisory | dup.py:2 | twice | fix d |\n| blocker | c.py:9 | closed | x |")},
       {"number": 13, "title": "Task three", "merged_at": "2026-12-03T10:00:00Z", "body": FILL % "### Notes\n- only notes"}]
REQS = "# R\n\n## Out of scope\n\n- **Colima**: the session starts it,\n  wrapped here.\n- **Branches**: stay.\n\n## Next\n- not this\n"


def follow(prs, reqs=REQS, *extra, fail=False, out=None, args=None):
    (T / "prs.json").write_text(json.dumps(prs))
    (T / "req.md").write_bytes(reqs if isinstance(reqs, bytes) else reqs.encode())
    (T / "log").write_text("")
    env = dict(os.environ, PATH="%s%s%s" % (T / "bin", os.pathsep, os.environ["PATH"]), FAKE_PRS=str(T / "prs.json"), FAKE_LOG=str(T / "log"))
    if fail:
        env["FAKE_FAIL"] = "1"
    if out is not None:
        env["FAKE_OUT"] = out
    a = dict({"--repo": "o/r", "--integration": "story/x/integration", "--feature": "v9-demo", "--requirements": str(T / "req.md")}, **(args or {}))
    r = run("follow-up", *[x for kv in a.items() for x in kv], *extra, env=env)
    return r, [json.loads(l) for l in (T / "log").read_text().splitlines()]


def item_lines(r):
    return json.loads(r.stdout)["body"].splitlines() if r.returncode == 0 else ["rc %d: %s" % (r.returncode, r.stderr)]


def follow_html():
    rows = ("| advisory | `<!-- x` | hides | |\n| advisory | `> <!-- y` | quoted | |\n| advisory | `1. <textarea` | listed | |\n"
            "| advisory | e.py:1 | opens <details> mid-line | |\n")
    hand = "### Advisories\n- <textarea a.py: rest\n- c.py: `a<b` stays\n- d.py: \\`<sub>` x\n- f.py: \\<details> x\n"
    prs = [{"number": 21, "title": "Plants <details>", "merged_at": "2026-12-01T10:00:00Z", "body": FILL % (TABLE + rows + "\n" + hand)},
           {"number": 22, "title": "After", "merged_at": "2026-12-02T10:00:00Z", "body": FILL % "### Advisories\n- z.py: after"}]
    r, _ = follow(prs, "# R\n\n## Out of scope\n\n- <pre> kept\n- uses <details> inline\n", "--json")
    lines = item_lines(r)
    want = ["## Plants &lt;details> (#21)", "- &lt;!-- x: hides [#21]", "- > &lt;!-- y: quoted [#21]", "- 1. &lt;textarea: listed [#21]",
            "- e.py:1: opens &lt;details> mid-line [#21]", "- &lt;textarea a.py: rest [#21]", "- c.py: `a<b` stays [#21]",
            "- d.py: \\`&lt;sub>` x [#21]", "- f.py: \\&lt;details> x [#21]", "- z.py: after [#22]", "- &lt;pre> kept", "- uses &lt;details> inline"]
    gone = [w for w in want if w not in lines]
    return gone and "missing %r in %r" % (gone, lines)


def follow_replies():
    kept = {"number": 17, "title": "Kept", "merged_at": "2026-12-01T00:00:00Z", "body": FILL % "### Advisories\n- k.py: kept"}
    broken = {"number": 18, "title": "Broken", "merged_at": "2026-12-02T00:00:00Z", "body": "### Advisories\n- w.py: whole body read\n<!-- pr_body:fill -->\n"}
    odd = [1, {"number": "15", "merged_at": "x", "title": "S", "body": FILL % "### Advisories\n- s.py: a string number"},
           {"number": 16, "title": "No merge time"}, kept, broken]
    empty, _ = follow([], "# R\n", out="")
    page, _ = follow([], "# R\n", out=json.dumps({"message": "Not Found"}))
    shape, _ = follow([], "# R\n", "--json", out=json.dumps(odd))
    lines = item_lines(shape)
    return ((empty.returncode != 2 or "nothing" not in empty.stderr)
            and "empty stdout: rc %d %r %r" % (empty.returncode, empty.stdout, empty.stderr)
            or (page.returncode != 2 or "JSON list" not in page.stderr) and "a page not a list: rc %d %r" % (page.returncode, page.stderr)
            or [l for l in lines if l.startswith("- ")] != ["- k.py: kept [#17]", "- w.py: whole body read [#18]"]
            and "shape filter and broken markers: %r" % lines)


def follow_refused():
    bad = [{"--integration": "-x"}, {"--integration": "a b"}, {"--feature": "../x"}, {"--repo": "o/.."}, {"--repo": "o/."},
           {"--requirements": str(T / "nope.md")}]
    got = [(a, follow(PRS, REQS, args=a)) for a in bad] + [("latin-1", follow(PRS, b"## Out of scope\n- caf\xe9\n"))]
    return [(a, r.returncode, r.stderr.strip()[-60:], calls) for a, (r, calls) in got if r.returncode != 2 or calls] and "not refused before gh: %r" % (
        [(a, r.returncode, r.stderr.strip()[-60:], calls) for a, (r, calls) in got if r.returncode != 2 or calls])


def follow_scope():
    def got(reqs):
        r = follow([], "# R\n\n" + reqs, "--json")[0]
        return [l for l in item_lines(r) if l.startswith("- ") or l.startswith("rc ")]
    cases = [("## Out of scope\n\nThe session owns Colima; branches stay.\n\n## Next\n- not this\n", ["pointer"]),
             ("## Out of scope\n\n```\n# not a heading\n- not a bullet\n```\n- **After the fence**: kept\n- None\n", ["- **After the fence**: kept"]),
             ("## Out of scope\n\n```sh``` is inline code, not a fence\n- **A**: kept\n", ["- **A**: kept"]),
             ("## Out of scope\n\n```\n```text\n- not a bullet\n```\n- **B**: kept\n", ["- **B**: kept"]),
             ("## Out of scope\n\n```\nonly code\n```\n", ["pointer"]),
             ("## Out of scope\n<!--\n- hidden\n-->\n- **D**: kept\n", ["- **D**: kept"]),
             ("Text <? odd\n\n## Out of scope\n- **C**: unread\n", ["line 3"]),
             ("Text <? odd\n\n## Next\n- not this\n", []),
             ("## Out of scope\n\n- None\n", []),
             ("## Out of scope\n\n## Next\nprose of the next section\n", [])]
    bad = []
    for reqs, want in cases:
        g = got(reqs)
        ok = (len(g) == 1 and "requirements.md" in g[0] and (want[0] == "pointer" or want[0] in g[0])) if want and want[0] in ("pointer", "line 3") \
            else g == want
        bad += [] if ok else [(reqs, g)]
    return bad and "Out of scope read wrong: %r" % bad


def follow_pr():
    r, calls = follow(PRS, "# R\n", "--json", args={"--pr": "10,13"})
    lines = item_lines(r)
    missing, _ = follow(PRS, "# R\n", args={"--pr": "10,14"})
    bad = [(v, follow(PRS, "# R\n", args={"--pr": v})) for v in ("0", "x", "10,", "10,,12", "-1")]
    return ([l for l in lines if l.startswith("- ")] != ["- a.py:1: one; fix a [#10]", "- dup.py:2: twice; fix d [#10]"]
            and "--pr 10,13 wants #10's items only: %r" % lines
            or ("2 merged" not in lines[0] or "--pr 10,13" not in lines[0]) and "first line %r" % lines[:1]
            or (missing.returncode != 2 or "#14" not in missing.stderr) and "an unmerged --pr: rc %d %r" % (missing.returncode, missing.stderr)
            or [(v, r2.returncode, c) for v, (r2, c) in bad if r2.returncode != 2 or c]
            and "a bad --pr is not refused before gh: %r" % [(v, r2.returncode, c) for v, (r2, c) in bad if r2.returncode != 2 or c])


def follow_up():
    r, calls = follow(PRS, REQS, "--json")
    got = json.loads(r.stdout) if r.returncode == 0 else {}
    body = got.get("body", "")
    want = ["## Task one (#10)", "", "- a.py:1: one; fix a [#10]", "- dup.py:2: twice; fix d [#10]", "", "## Task two, by hand (#12)", "",
            "- b.py:3: the hand item wrapped on [#12]", "", "## Out of scope (requirements.md)", "",
            "- **Colima**: the session starts it, wrapped here.", "- **Branches**: stay."]
    lines = body.splitlines()
    path = calls[0][-1] if calls else ""
    return ((r.returncode != 0 and "rc %d: %s" % (r.returncode, r.stderr))
            or (got.get("title") != "v9-demo follow-ups: what the story left out" and "title %r" % got.get("title"))
            or (got.get("count") != 5 and "count %r" % got.get("count"))
            or (lines[2:] != want and "body %r" % lines)
            or ("story/x/integration" not in lines[0] or "3 merged" not in lines[0]) and "first line %r" % lines[:1]
            or (len(calls) != 1 or calls[0][:2] != ["api", "--paginate"] or not path.startswith("repos/o/r/pulls?")
                or "state=closed" not in path or "base=story%2Fx%2Fintegration" not in path) and "gh calls %r" % calls)


def follow_none():
    r, _ = follow([p for p in PRS if p["number"] in (13, 14)], "# R\n\n## Next\n- not out of scope\n")
    return (r.returncode, r.stdout.strip()) != (0, "follow-up: none") and "rc %d: %r %r" % (r.returncode, r.stdout, r.stderr)


def follow_cap():
    rows = "".join("| advisory | big%d.py:1 | %s | fix it |\n" % (i, "e" * 90) for i in range(700))
    r, _ = follow([{"number": 20, "title": "Big", "merged_at": "2026-12-01T10:00:00Z", "body": FILL % (TABLE + rows)}], "# R\n", "--json")
    body = json.loads(r.stdout)["body"] if r.returncode == 0 else ""
    lines = body.splitlines()
    m = re.fullmatch(r"\(?(\d+) more items? cut.*", lines[-1]) if lines else None
    kept = [l for l in lines if l.startswith("- big")]
    return ((r.returncode != 0 and "rc %d: %s" % (r.returncode, r.stderr)) or (len(body) >= 60000 and "%d chars" % len(body))
            or (not m and "last line %r" % lines[-1:]) or (m and len(kept) + int(m.group(1)) != 700 and "%d kept + %s cut" % (len(kept), m.group(1)))
            or (any(not l.endswith("[#20]") for l in kept) and "an item cut mid-line"))


def follow_fail():
    r, _ = follow(PRS, REQS, fail=True)
    bad = follow(PRS, REQS)[0]
    (T / "log").write_text("")
    r2 = run("follow-up", "--repo", "o/r/../x", "--integration", "b", "--feature", "v9-demo", "--requirements", str(T / "req.md"),
             env=dict(os.environ, PATH="%s%s%s" % (T / "bin", os.pathsep, os.environ["PATH"]), FAKE_PRS=str(T / "prs.json"), FAKE_LOG=str(T / "log")))
    calls = (T / "log").read_text()
    return ((r.returncode != 2 or "gh" not in r.stderr) and "gh failure: rc %d %r" % (r.returncode, r.stderr)
            or bad.returncode != 0 and "the good run: rc %d" % bad.returncode
            or (r2.returncode != 2 or calls) and "bad repo: rc %d, gh calls %r" % (r2.returncode, calls))


for name, fn in (("brief: docs only is standard, writes the patch and the brief", standard),
                 ("brief: a kit script is deep, adversarial and names the card section", deep),
                 ("brief: an unmatched path takes the last row, deep", unmatched),
                 ("brief: the why line names at most 5 files", five),
                 ("brief: the why line names only the files at the label's tier", mixed),
                 ("brief: a tag as the range end exits 2, nothing written", tag_end),
                 ("brief: a feature name with a path exits 2", bad_feature),
                 ("brief --since: fix.patch, the blocker quoted, the advisory recorded, the ask", scoped),
                 ("brief --since: PREV not an ancestor of HEAD exits 1, one line, nothing written", not_ancestor),
                 ("brief --since: a review at another sha exits 1, nothing written", other_review),
                 ("brief: --since without --prev exits 2", half_since),
                 ("gates-line: PENDING and a ready block at the head give rc 0, and fill_body takes them", line_ready),
                 ("gates-line: a block at another sha exits 1, the file unchanged", line_other_sha),
                 ("gates-line: a red block gives rc 1", line_red),
                 ("gates-line: no gates line, or two, exit 1, the file unchanged", line_count),
                 ("gates-line: a +dirty commit exits 1", line_dirty),
                 ("advisories: rows and the Advisories list, never Notes or Blockers; the bar finds no blocker", three_parts),
                 ("brief: brief.md ends with the Review block, --who in it; filled as handed out it passes gates-line, --since and the bar", shape),
                 ("brief --since: the bar's own blocker reader: a plural row, a heading's list, a must-fix item; the fence outgrows the backticks", hand_prev),
                 ("brief --since: recorded advisories are quoted in a fence", recorded_fenced),
                 ("brief --since: a review not CLEAN (colon or not) with no blocker the bar reads exits 1, nothing written", blocked_none),
                 ("brief: a -diff attribute in the change does not hide its code from review.patch", hidden),
                 ("gates-line: the last ### Gates block decides, either way", line_last_block),
                 ("gates-line: a 7-char line sha matches a full commit, and a numeric rc is rewritten", line_short_sha),
                 ("gates-line: a verdict gates.py never writes exits 1; a changed tree gives rc 1", line_verdicts),
                 ("gates-line: only the line changes: CRLF, mode and a symlink kept", line_keeps_file),
                 ("advisories: a `- none` item and a paragraph under the heading are not advisories", advisory_edges),
                 ("follow-up: merged PRs in merge order, fill regions only, a repeat once, the Out of scope; one paged REST call", follow_up),
                 ("follow-up: nothing to file prints follow-up: none, rc 0", follow_none),
                 ("follow-up: a body over the cap is cut at a line end with the count line", follow_cap),
                 ("follow-up: a failing gh exits 2; a bad repo exits 2 before any gh call", follow_fail),
                 ("follow-up --pr: only the named PRs; one not merged into the branch exits 2; a bad list exits 2 before gh", follow_pr),
                 ("follow-up: every < outside a code span is escaped (items, bullets, titles), so no raw HTML hides the rest", follow_html),
                 ("follow-up: an empty gh reply or a page not a list exits 2; odd PR shapes dropped; broken markers read the whole body",
                  follow_replies),
                 ("follow-up: a bad branch, feature, repo . or .., a missing or non-UTF-8 requirements exit 2 before any gh call", follow_refused),
                 ("follow-up: Out of scope as a reader sees it: fences and comments skipped, a pointer for prose, code only or an ambiguous opener",
                  follow_scope)):
    case(name, fn)
TMP.cleanup()
sys.exit(1 if failed else 0)
