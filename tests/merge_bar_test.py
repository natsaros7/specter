"""The merge bar's cases (v170 design.md, "Tests: one G3 section running one Python file"), run by G3 section 33b.
Task 1: the PR-body check (kit/scripts/pr_body.py). One `ok <name>` or `FAIL <name>: <why>` line per case; exit 1 if any
fails. Stdlib only; the fake gh is a Python script on PATH that logs its argv and answers from a canned file."""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "kit/scripts/pr_body.py"
FIX = ROOT / "tests/pr_bodies"
sys.path.insert(0, str(SCRIPT.parent))
try:
    import pr_body
except ImportError:
    pr_body = None  # red on the base: every case fails, none crashes the run
TMP = tempfile.TemporaryDirectory()
failed = []

HEAD = "abc1234def5678" + "0" * 26
OPEN, CLOSE = "<!-- pr_body:fill -->", "<!-- /pr_body:fill -->"
BASE = """**In one line:** the check reads a PR body before the merge.

- **For you:** one command tells you what the body still lacks.

| Area | Before | After |
|---|---|---|
| PR body | read by eye | checked by a script |

**See it in action:**

![the check run](https://example.com/run.png)

**Not in this PR:** the filler.
"""
GATES = """### Gates
- G1 Lint: pass (G1 rc=0)
- commit: abc1234
- verdict: ready (1 passed)
"""
REVIEW = """VERDICT: CLEAN
- reviewed at: abc1234def5678
- gates at abc1234de: rc 0 (run by the reviewer)

| severity | location | evidence | trigger | consequence | fix |
|---|---|---|---|---|---|
| advisory | a.py:3 | a long line | | | |
"""


def body(base=BASE, review=REVIEW, gates=GATES, tail=""):
    return base + "\n" + OPEN + "\n" + gates + "\n### Review\n" + review + CLOSE + "\n\nfooter line\n" + tail


def rv(old, new):
    """REVIEW with one piece replaced; the piece must be there."""
    assert old in REVIEW, old
    return REVIEW.replace(old, new)


def bs(old, new):
    assert old in BASE, old
    return BASE.replace(old, new)


def case(name, fn):
    try:
        why = fn()
    except Exception as e:  # a crash is a failed case, never a stopped run
        why = "%s: %s" % (type(e).__name__, e)
    if why:
        failed.append(name)
    print(("FAIL %s: %s" % (name, why)) if why else ("ok " + name), flush=True)


def expect(name, text, want=(), head=None):
    """check(text, head) gives exactly len(want) findings, each want a substring of one of them."""
    def run():
        got = pr_body.check(text, head)
        miss = [w for w in want if not any(w in g for g in got)]
        if miss or len(got) != len(want):
            return "want %s, got %s" % (list(want), got)
    case(name, run)


def cli(*args, stdin="", env=None):
    e = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", **(env or {}))
    r = subprocess.run([sys.executable, "-I", str(SCRIPT), *args], input=stdin, capture_output=True, text=True, env=e, timeout=60)
    return r.returncode, r.stdout, r.stderr


def fake_gh(reply, rc=0):
    """PATH entries for a gh that logs argv to GH_LOG and prints `reply` (JSON) with exit rc."""
    d = Path(TMP.name) / "bin"
    d.mkdir(exist_ok=True)
    (d / "gh").write_text("#!%s\nimport json, os, sys\nopen(os.environ['GH_LOG'], 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n"
                          "sys.stdout.write(open(os.environ['GH_REPLY']).read())\nsys.exit(int(os.environ['GH_RC']))\n" % sys.executable)
    (d / "gh").chmod(0o755)
    (Path(TMP.name) / "reply.json").write_text(json.dumps(reply))
    log = Path(TMP.name) / "gh.log"
    log.write_text("")
    return {"PATH": "%s:%s" % (d, os.environ["PATH"]), "GH_LOG": str(log), "GH_REPLY": str(Path(TMP.name) / "reply.json"),
            "GH_RC": str(rc)}, log


# --- parts (REQ-V170-01) ---
expect("a base with all five parts and a clean Review passes", body())
expect("a clean body passes with the head", body(), head=HEAD)
expect("missing In one line", body(bs("**In one line:** the check reads a PR body before the merge.\n", "")), ["part: In one line"])
expect("missing For you", body(bs("- **For you:** one command tells you what the body still lacks.\n", "")), ["part: For you"])
expect("missing before and after table", body(bs("| Area | Before | After |\n|---|---|---|\n| PR body | read by eye | checked by a script |\n", "")),
       ["part: before and after table"])
expect("missing See it in action", body(bs("**See it in action:**", "### Evidence")), ["part: See it in action"])
expect("missing Not in this PR", body(bs("**Not in this PR:** the filler.\n", "")), ["part: Not in this PR"])
expect("For users counts as For you", body(bs("- **For you:**", "### For users:")))
expect("empty In one line (label, then the next label)", body(bs(" the check reads a PR body before the merge.", ""))
       , ["part: In one line is empty"])
expect("empty For you (n/a, then a heading; a table right after a label is its text)",
       body(bs(" one command tells you what the body still lacks.", " n/a\n\n### The change")), ["part: For you is empty"])
expect("empty table (header only)", body(bs("| PR body | read by eye | checked by a script |\n", "")), ["part: before and after table is empty"])
expect("empty See it in action (…), Evidence elsewhere",
       body(bs("**See it in action:**\n\n![the check run](https://example.com/run.png)\n", "**See it in action:** …\n\n## Evidence\n- the log\n")),
       ["part: See it in action is empty"])
expect("empty Not in this PR (...) before the region", body(bs(" the filler.", " ...")), ["part: Not in this PR is empty"])
expect("a label at 4 spaces is code, so the part is missing", body(bs("**Not in this PR:**", "    **Not in this PR:**")), ["part: Not in this PR"])
expect("labels only inside the region count for nothing", body("### Evidence\n- the log\n", BASE + "\n" + REVIEW),
       ["part: In one line", "part: For you", "part: before and after table", "part: See it in action", "part: Not in this PR"])
expect("one marker", body().replace(CLOSE + "\n", ""), ["part: fill markers unpaired"])
expect("two pairs", body(tail=OPEN + "\nmore\n" + CLOSE + "\n"), ["part: fill markers unpaired"])
expect("closing marker first", body().replace(OPEN, "@@").replace(CLOSE, OPEN).replace("@@", CLOSE), ["part: fill markers unpaired"])
expect("a ### Review below the closing marker", body(tail="### Review\nVERDICT: CLEAN\n"), ["part: fill markers unpaired"])
expect("a ### Gates above the opening marker", body(BASE + "\n" + GATES), ["part: fill markers unpaired"])
expect("a marker quoted in a fence or a code span is no marker", body(BASE + "\n```\n" + CLOSE + "\n```\nsee `" + OPEN + "`\n"))

# --- placeholders (REQ-V170-02) ---
for word in ("(filling)", "TBD", "TODO", "comes with task 3", "<one line about the change>"):
    expect("placeholder %s fails with its line" % word, body(bs("the filler.", "the filler, " + word + ".")), ["placeholder: line 13"])
expect("placeholders in a comment, a fence and a code span pass",
       body(BASE + "\n<!-- TODO: x\nTBD -->\n```\n(filling)\n```\nthe words `TODO` and ``<a b>`` are quoted\n"))
expect("TODO in a review advisory inside the region passes", body(review=rv("a long line", "a TODO left in a.py")))
expect("HTML tags pass", body(BASE + '\n<details>\n<summary>more</summary>\n\na<br>b\n</details>\n<p align="center">x</p>\n'))

# --- evidence (REQ-V170-03) ---
NOLINK = bs("![the check run](https://example.com/run.png)", "run the check")
expect("no evidence fails", body(NOLINK), ["evidence:"])
expect("an empty Evidence heading fails", body(NOLINK + "\n### Evidence\n\n### Notes\nx\n"), ["evidence:"])
expect("a cited but absent Evidence block fails with its line", body(BASE + "\nThe renders are in the Evidence block.\n"),
       ["evidence: line 15"])
expect("an Evidence heading only inside the region fails", body(NOLINK, REVIEW + "\n### Evidence\n- the log\n"), ["evidence:"])
expect("an Evidence heading with a line passes", body(NOLINK + "\n## Evidence\n- the run log\n"))
expect("a bold Evidence label with text passes", body(NOLINK + "\n**Evidence:** the run log\n"))
expect("See it in action with a link passes", body(bs("![the check run](https://example.com/run.png)", "[the run](https://example.com/run)")))

# --- the Review scope (REQ-V170-04) ---
expect("two Review blocks", body(review=REVIEW + "\n### Review\nVERDICT: CLEAN\n"), ["review: needs exactly one ### Review"])
expect("no verdict", body(review=rv("VERDICT: CLEAN\n", "")), ["review: needs exactly one VERDICT"])
expect("two verdicts", body(review=REVIEW + "**Verdict:** clean\n"), ["review: needs exactly one VERDICT"])
expect("Verdict: blocked", body(review=rv("VERDICT: CLEAN", "Verdict: blocked")), ["review: VERDICT is BLOCKED"])
expect("CLEAN with a ### BLOCKER section holding an item", body(review=REVIEW + "\n### BLOCKER\n1. a.py:3 drops the lock\n"), ["review: line"])
expect("CLEAN with a - BLOCKER item", body(review=REVIEW + "\n- BLOCKER a.py:3 drops the lock\n"), ["review: line"])
expect("- BLOCKER: None of the callers check x", body(review=REVIEW + "\n- BLOCKER: None of the callers check x\n"), ["review: line"])
expect("- BLOCKER 0-length buffer", body(review=REVIEW + "\n- BLOCKER 0-length buffer\n"), ["review: line"])
expect("a quoted ordered BLOCKER item", body(review=REVIEW + "\n> 2) **Blocker:** a.py:3\n"), ["review: line"])
expect("### BLOCKER, None at first; on re-read:, an item",
       body(review=REVIEW + "\n### BLOCKER\nNone at first; on re-read:\n- a.py:3 drops the lock\n"), ["review: line"])
expect("### BLOCKER, None., a #### sub-heading with detail (advisory 2)",
       body(review=REVIEW + "\n### BLOCKER\nNone.\n#### a.py:3 drops the lock\ndetail\n"), ["review: line"])
expect("CLEAN with a listed must-fix item", body(review=REVIEW + "\n- must-fix: a.py:3 drops the lock\n"), ["review: line"])
expect("a six-column blocker row under a ### sub-heading",
       body(review=REVIEW + "\n### Findings\n| severity | location | evidence | trigger | consequence | fix |\n|---|---|---|---|---|---|\n"
                             "| blocker | a.py:3 | x | y | z | w |\n"), ["review: line"])
expect("a three-column blocker row", body(review=REVIEW + "\n| sev | where | what |\n|---|---|---|\n| **blocker** | a.py:3 | |\n"),
       ["review: line"])
expect("a pipe-less blocker row (advisory 3)", body(review=REVIEW + "\nsev | where | what\n--- | --- | ---\nblockers | a.py:3 | x\n"),
       ["review: line"])
expect("a quoted blocker row (advisory 3)", body(review=REVIEW + "\n> | sev | where |\n> |---|---|\n> | blocker | a.py:3 |\n"), ["review: line"])
expect("no gates line", body(review=rv("- gates at abc1234de: rc 0 (run by the reviewer)\n", "")), ["review: needs exactly one `- gates at"])
expect("two gates lines", body(review=REVIEW + "- gates at abc1234: rc 0 (run by the lead)\n"), ["review: needs exactly one `- gates at"])
expect("gates rc 1", body(review=rv("rc 0", "rc 1")), ["review: gates line rc 1"])
expect("no (run by ...)", body(review=rv(" (run by the reviewer)", "")), ["review: line"])
expect("gates sha not the Gates commit", body(review=rv("abc1234de:", "fff1234:")), ["review: gates line sha fff1234"])
expect("the Gates commit is not the head", body(review=rv("abc1234de:", "abc1234:"), gates=GATES.replace("abc1234", "abc1234e")),
       ["review: Gates commit abc1234e"], head=HEAD)
expect("the gates line sha is not the head", body(review=rv("abc1234de:", "abc1234e:")), ["review: gates line sha abc1234e"], head=HEAD)
expect("reviewed at is not the head", body(review=rv("abc1234def5678", "abc1234e")), ["review: reviewed at abc1234e"], head=HEAD)
expect("### BLOCKER then None. passes", body(review=REVIEW + "\n### BLOCKER\n\nNone.\n\n### ADVISORY\n1. a long line\n"))
expect("**Blockers:** none and - BLOCKERS: 0 pass", body(review=REVIEW + "\n**Blockers:** none\n- BLOCKERS: 0\n"))
expect("#### Round-1 blocker: closed passes", body(review=REVIEW + "\n#### Round-1 blocker: closed\n- a.py:3 fixed in round 2\n"))
expect("a prose sentence on must-fix items passes", body(review=REVIEW + "\nIts four must-fix-before-merge items are fixed in #378.\n"))

# --- the four real bodies (REQ-V170-05), scrubbed ---
real = {n: (FIX / (n + ".md")).read_text() for n in ("359-first", "359-merged", "382-first", "382-merged")}
expect("#382 merged fails on the gates line alone", real["382-merged"], ["review: needs exactly one `- gates at"])
expect("#359 merged fails on the gates line and the verdict alone", real["359-merged"],
       ["review: needs exactly one VERDICT", "review: needs exactly one `- gates at"])
expect("#382 first body: eight placeholders, no evidence, no Review", real["382-first"],
       ["placeholder: line %d:" % n for n in (8, 9, 10, 11, 12, 13, 15, 19)] + ["evidence:", "review: needs exactly one ### Review"])
expect("#359 first body: no part, no evidence, no Review", real["359-first"],
       ["part: In one line", "part: For you", "part: before and after table", "part: See it in action", "part: Not in this PR",
        "evidence:", "review: needs exactly one ### Review"])
expect("#382 merged with a gates line passes (its A. Provenance table and ### BLOCKER None.)",
       real["382-merged"].replace("- reviewed at: 43b70fe", "- gates at 43b70fe: rc 0 (run by the lead)\n- reviewed at: 43b70fe"))


def scrubbed():
    for n, t in real.items():
        owners = set(re.findall(r"https?://(?:[\w.-]+\.)?github(?:usercontent)?\.com/([^/\s)]+)", t)) - {"owner"}
        logins = re.findall(r"(?<![\w.@/])@[A-Za-z0-9][A-Za-z0-9-]*", t)
        if owners or logins:
            return "%s: URL owners %s, mentions %s" % (n, sorted(owners), logins)


case("the fixtures name no URL owner but `owner` and no @login", scrubbed)


# --- the CLI (REQ-V170-05) ---
def cli_file():
    p = Path(TMP.name) / "good.md"
    p.write_text(body())
    rc, out, _ = cli("check", str(p))
    bad = Path(TMP.name) / "bad.md"
    bad.write_text(body(review=rv("rc 0", "rc 1")))
    rc1, out1, _ = cli("check", str(bad))
    if (rc, rc1) != (0, 1) or not out1.startswith("pr_body: review: ") or len(out1.splitlines()) != 1:
        return "rc %s/%s: %r %r" % (rc, rc1, out, out1)


def cli_stdin():
    rc, out, _ = cli("check", "-", stdin=real["359-first"])
    if rc != 1 or len(out.splitlines()) != 7 or not all(l.startswith("pr_body: ") for l in out.splitlines()):
        return "rc %s: %r" % (rc, out)


def cli_bad_input():
    rc, _, err = cli("check", str(Path(TMP.name) / "absent.md"))
    rc2, _, _ = cli("check", "--pr", "7", "--repo", "not a repo")
    if (rc, rc2) != (2, 2):
        return "rc %s/%s: %s" % (rc, rc2, err)


def cli_pr():
    env, log = fake_gh({"body": body(), "head": {"sha": HEAD}})
    rc, out, err = cli("check", "--pr", "7", "--repo", "o/r", env=env)
    calls = [json.loads(l) for l in log.read_text().splitlines()]
    if rc != 0 or calls != [["api", "repos/o/r/pulls/7"]]:
        return "rc %s, gh %s: %s %s" % (rc, calls, out, err)
    env, _ = fake_gh({"body": body(), "head": {"sha": "f" * 40}})
    rc, out, _ = cli("check", "--pr", "7", "--repo", "o/r", env=env)
    if rc != 1 or "not a prefix of the head" not in out:
        return "a body not at the gh head: rc %s: %s" % (rc, out)
    env, _ = fake_gh({}, rc=1)
    rc, out, _ = cli("check", "--pr", "7", "--repo", "o/r", env=env)
    if rc != 2:
        return "a gh failure: rc %s: %s" % (rc, out)


case("CLI: a file, exit 0 clean and 1 with one pr_body: line per finding", cli_file)
case("CLI: stdin", cli_stdin)
case("CLI: an absent file or a bad --repo exits 2", cli_bad_input)
case("CLI: --pr reads body and head with one REST read; a gh failure exits 2", cli_pr)

print("merge_bar_test: %d failed" % len(failed) if failed else "merge_bar_test: all passed", flush=True)
TMP.cleanup()
sys.exit(1 if failed else 0)
