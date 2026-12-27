"""inspection.py's cases (v270 REQ-V270-01 to 04), run by G3 section 33e: brief on a temporary repo with a two-row autonomy
profile, the re-review scope, gates-line and the advisories reader. One `ok <name>` or `FAIL <name>: <why>` line per case;
exit 1 if any fails."""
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


def run(*args):
    return subprocess.run([sys.executable, "-B", str(SCRIPT), *args], capture_output=True, text=True)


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
                 ("advisories: rows and the Advisories list, never Notes or Blockers; the bar finds no blocker", three_parts)):
    case(name, fn)
TMP.cleanup()
sys.exit(1 if failed else 0)
