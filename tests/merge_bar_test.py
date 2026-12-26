"""The merge bar's cases (v170 design.md, "Tests: one G3 section running one Python file"), run by G3 section 33b.
Tasks 1 to 3: the PR-body check and filler (kit/scripts/pr_body.py) and the merge bar (kit/scripts/merge_bar.py). One
`ok <name>` or `FAIL <name>: <why>` line per case; exit 1 if any fails. Stdlib only; each fake gh is a Python script on
PATH that logs its argv and answers from a canned file; the bar's cases run against a git fixture with a bare origin."""
import json
import os
import re
import shutil
import signal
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


FAKE_GH = """#!%s
import json, os, sys
a = sys.argv[1:]
data = sys.stdin.read() if "--input" in a else ""
open(os.environ["GH_LOG"], "a").write(json.dumps([a, data]) + "\\n")
if "PATCH" in a:  # echo the body it was sent, or (GH_PATCH=other) a different one, or fail, or answer non-JSON
    sent = json.loads(data)["body"]
    if os.environ.get("GH_PATCH") in ("fail", "garbage"):
        sys.stdout.write("not json")
        sys.exit(1 if os.environ["GH_PATCH"] == "fail" else 0)
    sys.stdout.write(json.dumps({"body": sent if os.environ.get("GH_PATCH") != "other" else sent + "x", "number": 7}))
    sys.exit(0)
sys.stdout.write(open(os.environ["GH_REPLY"]).read())
sys.exit(int(os.environ["GH_RC"]))
"""


def fake_gh(reply, rc=0, patch="echo"):
    """PATH entries for a gh that logs [argv, stdin] to GH_LOG, answers a PATCH with the body sent (or another with
    patch="other") and anything else with `reply` (JSON) and exit rc."""
    d = Path(TMP.name) / "bin"
    d.mkdir(exist_ok=True)
    (d / "gh").write_text(FAKE_GH % sys.executable)
    (d / "gh").chmod(0o755)
    if isinstance(reply, dict) and isinstance(reply.get("head"), dict):  # the strict PR read (_lib.pr_facts) wants a whole PR
        whole = {"state": "open", "merged": False, "draft": False, "base": {"ref": "main"}}
        reply = dict(whole, **dict(reply, head=dict({"ref": "t", "repo": None}, **reply["head"])))
    (Path(TMP.name) / "reply.json").write_text(json.dumps(reply))
    log = Path(TMP.name) / "gh.log"
    log.write_text("")
    return {"PATH": "%s:%s" % (d, os.environ["PATH"]), "GH_LOG": str(log), "GH_REPLY": str(Path(TMP.name) / "reply.json"),
            "GH_RC": str(rc), "GH_PATCH": patch}, log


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
expect("CLEAN with a ### BLOCKER section holding an item", body(review=REVIEW + "\n### BLOCKER\n1. a.py:3 drops the lock\n"), ["names a blocker"])
expect("CLEAN with a - BLOCKER item", body(review=REVIEW + "\n- BLOCKER a.py:3 drops the lock\n"), ["names a blocker"])
expect("- BLOCKER: None of the callers check x", body(review=REVIEW + "\n- BLOCKER: None of the callers check x\n"), ["names a blocker"])
expect("- BLOCKER 0-length buffer", body(review=REVIEW + "\n- BLOCKER 0-length buffer\n"), ["names a blocker"])
expect("a quoted ordered BLOCKER item", body(review=REVIEW + "\n> 2) **Blocker:** a.py:3\n"), ["names a blocker"])
expect("### BLOCKER, None at first; on re-read:, an item",
       body(review=REVIEW + "\n### BLOCKER\nNone at first; on re-read:\n- a.py:3 drops the lock\n"), ["names a blocker"])
expect("### BLOCKER, None., a #### sub-heading with detail (advisory 2)",
       body(review=REVIEW + "\n### BLOCKER\nNone.\n#### a.py:3 drops the lock\ndetail\n"), ["names a blocker"])
expect("CLEAN with a listed must-fix item", body(review=REVIEW + "\n- must-fix: a.py:3 drops the lock\n"), ["lists a must-fix item"])
expect("a six-column blocker row under a ### sub-heading",
       body(review=REVIEW + "\n### Findings\n| severity | location | evidence | trigger | consequence | fix |\n|---|---|---|---|---|---|\n"
                             "| blocker | a.py:3 | x | y | z | w |\n"), ["is a blocker row"])
expect("a three-column blocker row", body(review=REVIEW + "\n| sev | where | what |\n|---|---|---|\n| **blocker** | a.py:3 | |\n"),
       ["is a blocker row"])
expect("a pipe-less blocker row (advisory 3)", body(review=REVIEW + "\nsev | where | what\n--- | --- | ---\nblockers | a.py:3 | x\n"),
       ["is a blocker row"])
expect("a quoted blocker row (advisory 3)", body(review=REVIEW + "\n> | sev | where |\n> |---|---|\n> | blocker | a.py:3 |\n"), ["is a blocker row"])
expect("no gates line", body(review=rv("- gates at abc1234de: rc 0 (run by the reviewer)\n", "")), ["review: needs exactly one `- gates at"])
expect("two gates lines", body(review=REVIEW + "- gates at abc1234: rc 0 (run by the lead)\n"), ["review: needs exactly one `- gates at"])
expect("gates rc 1", body(review=rv("rc 0", "rc 1")), ["review: gates line rc 1"])
expect("no (run by ...)", body(review=rv(" (run by the reviewer)", "")), ["is not `- gates at"])
expect("gates sha not the Gates commit", body(review=rv("abc1234de:", "fff1234:")), ["review: gates line sha fff1234"])
expect("the Gates commit is not the head", body(review=rv("abc1234de:", "abc1234:"), gates=GATES.replace("abc1234", "abc1234e")),
       ["review: Gates commit abc1234e"], head=HEAD)
expect("the gates line sha is not the head", body(review=rv("abc1234de:", "abc1234e:")), ["review: gates line sha abc1234e"], head=HEAD)
# v250 (REQ-V250-07, Q2 b): this case wanted "reviewed at ... is not a prefix of the head"; provenance, which the bar
# runs first, now owns the relation, so check(body, head) reads the line's form only and the older sha passes
expect("reviewed at an older sha passes check with the head (provenance owns the relation)",
       body(review=rv("abc1234def5678", "fff0000aaa1111")), head=HEAD)
expect("### BLOCKER then None. passes", body(review=REVIEW + "\n### BLOCKER\n\nNone.\n\n### ADVISORY\n1. a long line\n"))
expect("**Blockers:** none and - BLOCKERS: 0 pass", body(review=REVIEW + "\n**Blockers:** none\n- BLOCKERS: 0\n"))
expect("#### Round-1 blocker: closed passes", body(review=REVIEW + "\n#### Round-1 blocker: closed\n- a.py:3 fixed in round 2\n"))
expect("a prose sentence on must-fix items passes", body(review=REVIEW + "\nIts four must-fix-before-merge items are fixed in #378.\n"))

# --- review round 1 at 19541c3: hidden text (B1), BLOCKER behind markup (B2), setext headings (B3), advisories ---
F = "`" * 3
B = REVIEW + "\n"
LOCK = "\n### BLOCKER\n- a.py:3 drops the lock\n"
expect("B1: a comment opened inside a fence hides nothing", body(review=B + F + "\n<!--\n" + F + LOCK + F + "\n-->\n" + F + "\n"),
       ["names a blocker"])
expect("B1: <!--> is an empty comment, closed on its line", body(review=B + "<!-->" + LOCK + "x -->\n"), ["names a blocker"])
expect("B1: a mid-line <!-- across a blank line is ambiguous: one html finding (v171, fail closed)",
       body(review=B + "note <!--\n" + LOCK + "\n-->\n"), ["html: line 30: a comment opener GitHub may hide"])
expect("B1: U+2028 is no line break", body(review=B + "note\u2028" + F + LOCK + "end\u2028" + F + "\n"), ["names a blocker"])
expect("B1: a `<!--` code span, then a BLOCKER section", body(review=B + "- an unclosed `<!--` hides text\n" + LOCK + "\nclose it with `-->`.\n"),
       ["names a blocker"])
expect("B1: a `<!--` code span in the base is no unpaired marker", body(bs("the filler.", "the filler, which refuses an unclosed `<!--`.")))
expect("B1: a `<!--` code span in the review is no unpaired marker", body(review=B + "- advisory: the filler should refuse an unclosed `<!--`.\n"))
for name, extra in (("> ### BLOCKER", "> ### BLOCKER\n> a.py:3 drops the lock\n"), ("- ### BLOCKER x", "- ### BLOCKER a.py:3 drops the lock\n"),
                    ("- [BLOCKER] x", "- [BLOCKER] a.py:3 drops the lock\n"), ("- [ ] BLOCKER x", "- [ ] BLOCKER a.py:3 drops the lock\n"),
                    ("### \U0001F534 Blocker: x", "### \U0001F534 Blocker: a.py:3 drops the lock\n")):
    expect("B2: " + name, body(review=B + extra), ["names a blocker"])
expect("B3: a setext Blockers heading (---)", body(review=B + "Blockers\n--------\n- a.py:3 drops the lock\n"), ["names a blocker"])
expect("B3: a setext BLOCKER heading (===)", body(review=B + "BLOCKER\n=======\na.py:3 drops the lock\n"), ["names a blocker"])
expect("B3: a setext heading ends a ### BLOCKER section", body(review=B + "### BLOCKER\nNone.\n\nDetail\n===\n- a.py:3\n"))
expect("a second VERDICT: NOT CLEAN line", body(review=B + "VERDICT: NOT CLEAN\n"), ["review: needs exactly one VERDICT"])
expect("a second **Verdict** - BLOCKED line", body(review=B + "**Verdict** - BLOCKED\n"), ["review: needs exactly one VERDICT"])
expect("VERDICT: NOT CLEAN alone", body(review=rv("VERDICT: CLEAN", "VERDICT: NOT CLEAN")), ["review: VERDICT"])
expect("a second gates line as a * item", body(review=B + "* gates at abc1234: rc 1 (run by the lead)\n"), ["review: needs exactly one `- gates at"])
expect("a second gates line, indented", body(review=rv("(run by the reviewer)\n", "(run by the reviewer)\n  - gates at abc1234: rc 1 (run by x)\n")),
       ["review: needs exactly one `- gates at"])
expect("text after (run by ...)", body(review=rv("(run by the reviewer)", "(run by the reviewer) but G3 failed")), ["is not `- gates at"])
expect("### Review (round 1) below the closing marker", body(tail="### Review (round 1)\nVERDICT: BLOCKED\n"), ["part: fill markers unpaired"])
expect("## **Review** below the closing marker", body(tail="## **Review**\nVERDICT: BLOCKED\n"), ["part: fill markers unpaired"])
expect("a blocker row whose first cell is Blocker:", body(review=B + "| sev | where |\n|---|---|\n| Blocker: | a.py:3 |\n"), ["is a blocker row"])
expect("<hr /> and x < 5 and y > 3 are no placeholders", body(BASE + "\n<hr />\n\nruns if x < 5 and y > 3\n"))
expect("__In one line:__ is a label", body(bs("**In one line:**", "__In one line:__")))
expect("a closing marker with trailing spaces", body().replace(CLOSE, CLOSE + "  "))
expect("a CRLF body", body().replace("\n", "\r\n"))
expect("NUL-forged markers are text", body(BASE + "\n\0open\nthe TODO list\n\0close\n"), ["placeholder: line 16"])

# --- review round 2 at a8d7d11 ---
expect("B1: a line-start comment ends at a `-->` inside a code span", body(review=B + "<!-- `-->`" + LOCK + "-->\n"), ["names a blocker"])
expect("B1: a `<!--` code span opens no comment on its line", body(bs("the filler.", "the filler refuses `<!--` TODO -->")),
       ["placeholder: line 13"])
expect("B2: a padded placeholder < one line about the change >", body(bs("the filler.", "< one line about the change >")),
       ["placeholder: line 13"])
expect("B2: old <- new -> next is prose", body(bs("the filler.", "the filler (old <- new -> next).")))
# v171: a mid-line comment that spans lines is ambiguous (it was read as text): one html finding, nothing read past it
expect("B3: a mid-line comment over two lines is ambiguous: one html finding", body(bs("the filler.", "the filler. <!-- note\nTODO later -->")),
       ["html: line 13: a comment opener GitHub may hide"])
expect("prose 'Verdict not affected by ...' is no verdict line", body(review=B + "Verdict not affected by the advisory below.\n"))
expect("'Verdict: not affected' is a second verdict line", body(review=B + "Verdict: not affected by the advisory below.\n"),
       ["review: needs exactly one VERDICT"])
expect("the Gates block's - verdict: ready below the Review (no markers) is no verdict line",
       BASE + "\n### Review\n" + REVIEW + "\n" + GATES)
expect("prose 'Gates at the head ran green' is no gates line", body(review=B + "Gates at the head ran green, see above.\n- Gates at the head: green\n"))
expect("a quoted second gates line", body(review=B + "> - gates at abc1234: rc 1 (run by x)\n"), ["review: needs exactly one `- gates at"])
expect("a base heading '## Review notes' is the author's", body(BASE + "\n## Review notes\nread a.py first\n"))
expect("a base heading '### Review (round 2)' is a stray Review", body(BASE + "\n### Review (round 2)\nVERDICT: BLOCKED\n"),
       ["part: fill markers unpaired"])

# --- the four real bodies (REQ-V170-05), scrubbed ---
real = {n: (FIX / (n + ".md")).read_text() for n in ("359-first", "359-merged", "382-first", "382-merged", "v170-t1-review")}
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

# --- task 3: a line whose value after `verdict:` is ready or not ready is gates.py's, never a verdict (#419) ---
expect("a wrapped list line quoting `- verdict: ready (N passed)` is no verdict line",
       body(review=B + "- two cases pass: the quote and\n  `- verdict: ready (3 passed)` below the Review.\n"))
expect("gates.py's `- verdict: not ready (1 failed, 0 not run)` is no verdict line",
       body(review=B + "- verdict: not ready (1 failed, 0 not run)\n"))
expect("'VERDICT: not ready, BLOCKED' beside CLEAN is a second verdict line (not gates.py's form)",
       body(review=B + "VERDICT: not ready, BLOCKED\n"), ["review: needs exactly one VERDICT"])
expect("'verdict: ready-BLOCKED' beside CLEAN is a second verdict line", body(review=B + "- verdict: ready-BLOCKED\n"),
       ["review: needs exactly one VERDICT"])
expect("'Verdict: readying' is still a second verdict line", body(review=B + "Verdict: readying the fix\n"),
       ["review: needs exactly one VERDICT"])
T1 = "95015dfc4bee810b2d5ef26f544afb11a6ef42f3"
T1_REVIEW = real["v170-t1-review"].replace("- reviewed at: " + T1, "- reviewed at: %s\n- gates at %s: rc 0 (run by the reviewer)" % (T1, T1[:7]))
QUOTED = "2. `### BLOCKER` / blank"  # a list item that opens with a quoted BLOCKER: REQ-V170-04 refuses it (markup aside)


def t1_body(review):
    return BASE + "\n" + OPEN + "\n" + GATES.replace("abc1234", T1[:7]) + "\n" + review + CLOSE + "\n"


expect("task 1's real CLEAN round-3 review passes with its gates line (advisory 2 not opening on the quote)",
       t1_body(T1_REVIEW.replace(QUOTED, "2. A `### BLOCKER` / blank")), head=T1)
expect("task 1's review as written: its advisory 2 opens on a quoted `### BLOCKER`, a blocker by REQ-V170-04", t1_body(T1_REVIEW),
       ["review: line 54 names a blocker"], head=T1)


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
    if rc != 0 or calls != [[["api", "repos/o/r/pulls/7"], ""]]:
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



# --- task 2: the filler (REQ-V170-06, REQ-V170-07) ---
PAIRED = BASE + "\n" + OPEN + "\n" + CLOSE + "\n\nfooter line\n"  # the templates' empty pair above the footer
GATEFILE = ("old run\n### Gates\n- G1 Lint: pass (G1 rc=0)\n- commit: fff0000\n- verdict: ready (1 passed)\n\nnew run\n"
            + GATES + "trailing output\n")
REVIEWFILE = "### Review\n" + REVIEW


def fill(base, gates=GATEFILE, review=REVIEWFILE, patch="echo", rc=0):
    """(rc, stdout + stderr, [PATCH bodies sent]) of one fill against a fake gh holding `base` at HEAD."""
    g, r = Path(TMP.name) / "gates.txt", Path(TMP.name) / "review.md"
    g.write_text(gates)
    r.write_text(review)
    env, log = fake_gh({"body": base, "head": {"sha": HEAD}}, rc=rc, patch=patch)
    code, out, err = cli("fill", "--pr", "7", "--repo", "o/r", "--gates", str(g), "--review", str(r), env=env)
    calls = [json.loads(l) for l in log.read_text().splitlines()]
    sent = [json.loads(d)["body"] for a, d in calls if "PATCH" in a]
    if sent and calls[-1][0] != ["api", "-X", "PATCH", "repos/o/r/pulls/7", "--input", "-"]:
        sent.append("unexpected PATCH call %s" % calls[-1][0])
    return code, out + err, sent


def refused(name, base=PAIRED, gates=GATEFILE, review=REVIEWFILE, why=""):
    def run():
        code, out, sent = fill(base, gates, review)
        if code != 1 or sent or why not in out:
            return "want exit 1, %r, no PATCH; got rc %s, %d PATCH: %s" % (why, code, len(sent), out.strip()[-200:])
    case("fill refuses " + name, run)


def gfile(old, new):
    assert old in GATEFILE, old
    return GATEFILE.replace(old, new)


def rfile(old, new):
    assert old in REVIEWFILE, old
    return REVIEWFILE.replace(old, new)


# v250 (REQ-V250-07): "a stale review" (reviewed at abc1234e) was refused here; it is written now, see the v250 section
refused("a review with no reviewed at", review=rfile("- reviewed at: abc1234def5678\n", ""), why="reviewed at")
refused("a review with two reviewed at", review=rfile("- reviewed at: abc1234def5678\n", "- reviewed at: abc1234def5678\n" * 2),
        why="reviewed at")
refused("a review with no gates line", review=rfile("- gates at abc1234de: rc 0 (run by the reviewer)\n", ""), why="gates at")
refused("a review with two gates lines", review=REVIEWFILE + "- gates at abc1234: rc 0 (run by the lead)\n", why="gates at")
refused("a stale gates line", review=rfile("abc1234de:", "abc1234e:"), why="gates at")
refused("a stale gate commit", gates=gfile("- commit: abc1234", "- commit: abc1235"), why="commit")
refused("a short gate commit", gates=gfile("- commit: abc1234", "- commit: abc12"), why="commit")
refused("a dirty gate commit", gates=gfile("- commit: abc1234", "- commit: abc1234+dirty"), why="commit")
refused("a gate file with no Gates block", gates="G1 rc=0\n", why="Gates")
refused("a gate block with no verdict line", gates=GATEFILE.replace("- verdict: ready (1 passed)\n", ""), why="Gates")
refused("a marker in the gate file", gates=GATEFILE + CLOSE + "\n", why="marker")
refused("a marker in the review file", review=REVIEWFILE + OPEN + "\n", why="marker")
refused("an unclosed fence in the gate file", gates=GATEFILE + "```\nlog\n", why="open")
refused("an unclosed fence in the review file", review=REVIEWFILE + "~~~\nlog\n", why="open")
refused("an unclosed comment in the gate file", gates=GATEFILE + "<!-- note\n", why="open")
refused("an unclosed comment in the review file (advisory 4)", review=REVIEWFILE + "<!--\nhidden\n", why="open")
refused("a base with a ### Gates heading", base=BASE + "\n" + GATES + "\nfooter line\n", why="Gates")
refused("a base with a ### Review heading outside the pair", base=PAIRED + "\n### Review\nold\n", why="Review")
refused("a base with one marker", base=PAIRED.replace(CLOSE + "\n", ""), why="marker")
refused("a base with two pairs", base=PAIRED + OPEN + "\n" + CLOSE + "\n", why="marker")


def appended():
    code, out, sent = fill(BASE + "\nfooter line\n")
    want = BASE + "\nfooter line\n\n" + OPEN + "\n" + GATES + "\n" + REVIEWFILE.rstrip("\n") + "\n" + CLOSE + "\n"
    if code != 0 or sent != [want]:
        return "rc %s: %s / sent %r" % (code, out.strip()[-200:], sent)
    if pr_body.check(sent[0], HEAD):
        return "the filled body fails the check: %s" % pr_body.check(sent[0], HEAD)


def in_place():
    code, out, sent = fill(PAIRED)
    want = BASE + "\n" + OPEN + "\n" + GATES + "\n" + REVIEWFILE.rstrip("\n") + "\n" + CLOSE + "\n\nfooter line\n"
    if code != 0 or sent != [want]:
        return "rc %s: %s / sent %r" % (code, out.strip()[-200:], sent)


def refill():
    _, _, first = fill(PAIRED)
    code, out, second = fill(first[0] if first else "", review=REVIEWFILE.replace("a long line", "a longer line"))
    _, _, third = fill(second[0] if second else "")
    if code != 0 or not second or second[0].count("### Gates") != 1 or second[0].count("### Review") != 1 or "a longer line" not in second[0]:
        return "rc %s: %s / %r" % (code, out.strip()[-200:], second)
    if third != first:
        return "a refill with the first files is not byte-identical: %r" % third


def quoted_marker():
    base = BASE + "\n```\n" + CLOSE + "\n```\nquote `" + OPEN + "`\n\n" + OPEN + "\n" + CLOSE + "\n"
    code, out, sent = fill(base)
    if code != 0 or not sent or not sent[0].startswith(BASE + "\n```\n" + CLOSE + "\n```\nquote `" + OPEN + "`\n\n" + OPEN + "\n### Gates"):
        return "rc %s: %s / %r" % (code, out.strip()[-200:], sent)


def heading_added():
    code, out, sent = fill(PAIRED, review=REVIEW)
    if code != 0 or not sent or "\n### Review\nVERDICT: CLEAN\n" not in sent[0] or pr_body.check(sent[0], HEAD):
        return "rc %s: %s / %r" % (code, out.strip()[-200:], sent and pr_body.check(sent[0], HEAD))


def response_differs():
    code, out, sent = fill(PAIRED, patch="other")
    if code != 2 or len(sent) != 1:
        return "rc %s, %d PATCH: %s" % (code, len(sent), out.strip()[-200:])


def gh_fails():
    code, out, sent = fill(PAIRED, rc=1)
    if code != 2 or sent:
        return "rc %s, %d PATCH: %s" % (code, len(sent), out.strip()[-200:])


refused("a body that ends inside an open fence", base=BASE + "\n```\nlog\n", why="the body ends inside an open fence")
refused("a body that ends inside an open line-start comment", base=BASE + "\n<!-- template note\n", why="the body ends inside an open fence")
refused("a review file with a title above ### Review", review="# Review of task 2\n\n" + REVIEWFILE, why="before its ### Review")
refused("a review file with a BLOCKED verdict above ### Review",
        review="VERDICT: BLOCKED\n### BLOCKER\n- a.py:3 drops the lock\n\n" + REVIEWFILE, why="before its ### Review")
refused("a stale second reviewed at under a ## heading", review=REVIEWFILE + "\n## Round 1\n- reviewed at: fff0000\n", why="reviewed at")
refused("a review file holding a ### Gates block", review=REVIEWFILE + "\n### Gates\n- commit: fff0000\n- verdict: ready (1 passed)\n",
        why="### Gates or a second Review heading")
refused("a review file holding ### Review (round 1)", review=REVIEWFILE + "\n### Review (round 1)\nVERDICT: BLOCKED\n",
        why="### Gates or a second Review heading")
refused("a review file with no ### Review but a ## Review heading", review="## Review\n" + REVIEW, why="### Gates or a second Review heading")


def written(name, review, base=PAIRED):
    def run():
        code, out, sent = fill(base, review=review)
        if code != 0 or len(sent) != 1 or pr_body.check(sent[0], HEAD):
            return "rc %s: %s / %s" % (code, out.strip()[-200:], sent and pr_body.check(sent[0], HEAD))
    case("fill writes " + name, run)


written("a review whose reviewed at sits under a ### Findings heading",
        rfile("- reviewed at: abc1234def5678\n", "### Findings\n- reviewed at: abc1234def5678\n"))
written("a review quoting `<!--` before its reviewed at", rfile("VERDICT: CLEAN\n", "- note: an unclosed `<!--` hides text\nVERDICT: CLEAN\n"))
written("a review file with blank lines and a comment above ### Review", "\n<!-- round 2 -->\n\n" + REVIEWFILE)


def patch_fails():
    code, out, sent = fill(PAIRED, patch="fail")
    if code != 2 or len(sent) != 1 or "fill failed" not in out:
        return "rc %s, %d PATCH: %s" % (code, len(sent), out.strip()[-200:])


def patch_garbage():
    code, out, sent = fill(PAIRED, patch="garbage")
    if code != 2 or len(sent) != 1 or "written, reply unreadable" not in out:
        return "rc %s, %d PATCH: %s" % (code, len(sent), out.strip()[-200:])


case("a failed PATCH exits 2", patch_fails)
case("a PATCH with a non-JSON reply exits 2 as written, reply unreadable", patch_garbage)
case("fill appends the region to a body with no pair, and the filled body passes the check", appended)
case("fill replaces an empty pair in place: text above and below unchanged", in_place)
case("a refill replaces the region (one Gates, one Review) and is byte-identical with the same files", refill)
case("a marker quoted in a fence or a code span is no marker", quoted_marker)
case("a review file without a ### Review heading gets one", heading_added)
case("a PATCH response with another body exits 2", response_differs)
case("a gh read failure exits 2 with no PATCH", gh_fails)


# --- task 3: the merge bar (REQ-V170-08, REQ-V170-09) ---
BAR = ROOT / "kit/scripts/merge_bar.py"
GENV = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
RULES = "| # | Gate | Command |\n|---|---|---|\n| G1 | Lint | `true` |\n"
HEAD_REF = "story/t-1"
FAKE_BAR_GH = """#!%s
import json, os, sys
a = sys.argv[1:]
open(os.environ["GH_LOG"], "a").write(json.dumps(a) + "\\n")
path = next((x for x in a if x.startswith("repos/")), "")
q = next((x for x in a if x.startswith("query=")), "")  # track.py's GraphQL reads, told apart by their text
kind = ("view" if a[:2] == ["pr", "view"] else "issues" if "issues(first" in q else "project-ctx" if "repositoryOwner" in q
        else "PUT" if "PUT" in a else "PATCH" if "PATCH" in a else "DELETE" if "DELETE" in a
        else "closed" if "state=closed&head=" in path else "branch" if "/branches/" in path else "heads" if "&head=" in path
        else "list" if "/pulls?" in path else "pr" if path.endswith("/pulls/7") else "repo" if path.count("/") == 2 else "?")
spec = json.load(open(os.environ["GH_SPEC"]))
seen = os.environ["GH_LOG"] + "." + kind
n = int(open(seen).read()) if os.path.exists(seen) else 0
open(seen, "w").write(str(n + 1))
replies = spec.get(kind) or [[99, "", "fake gh: no reply for " + kind]]
rc, out, err = replies[min(n, len(replies) - 1)]
if out == "SIGINT":  # Ctrl-C at the bar while it waits on this call
    import signal, time
    os.kill(os.getppid(), signal.SIGINT)
    time.sleep(5)
sys.stdout.write(out if isinstance(out, str) else json.dumps(out))
sys.stderr.write(err)
sys.exit(rc)
"""


def git_(cwd, *args):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=dict(os.environ, **GENV), timeout=60)
    assert r.returncode == 0, "git %s: %s" % (args, r.stderr)
    return r.stdout.strip()


def bar_template():
    """(origin, clone, base sha, first head commit, head sha): base `integ`, the PR's head `story/t-1` two commits on, at
    refs/pull/7/head on the origin; the clone sits on `integ` with a local `story/t-1` at the head."""
    t = Path(TMP.name) / "bar"
    origin, clone = t / "origin.git", t / "clone"
    t.mkdir()
    git_(t, "init", "-q", "--bare", "-b", "main", str(origin))
    git_(t, "clone", "-q", str(origin), str(clone))
    (clone / ".specs/steering").mkdir(parents=True)
    (clone / ".specs/steering/spec-rules.md").write_text(RULES)
    (clone / ".specs/kit/scripts").mkdir(parents=True)  # an installed kit: the audit's kit folder is .specs/kit/
    (clone / ".specs/kit/scripts/README").write_text("installed kit\n")
    git_(clone, "add", "-A")
    git_(clone, "commit", "-q", "-m", "base")
    git_(clone, "push", "-q", "origin", "HEAD:main", "HEAD:integ")
    git_(clone, "checkout", "-q", "-b", HEAD_REF)
    for n in (1, 2):
        (clone / ("f%d.txt" % n)).write_text("x\n")
        git_(clone, "add", "-A")
        git_(clone, "commit", "-q", "-m", "c%d" % n)
    git_(clone, "push", "-q", "origin", "HEAD:" + HEAD_REF, "HEAD:refs/pull/7/head")
    git_(clone, "checkout", "-q", "-b", "integ", "origin/integ")
    for b in git_(clone, "for-each-ref", "--format=%(refname:short)", "refs/heads/").splitlines():
        if b not in ("integ", HEAD_REF):
            git_(clone, "branch", "-q", "-D", b)
    return origin, clone, git_(clone, "rev-parse", "origin/integ"), git_(clone, "rev-parse", HEAD_REF + "~1"), git_(clone, "rev-parse", HEAD_REF)


try:
    ORIGIN, CLONE, BSHA, H1, H = bar_template()
except Exception as e:  # a broken fixture fails its cases, never the run
    ORIGIN = CLONE = None
    BSHA = H1 = H = "0" * 40
    print("FAIL the merge bar fixture: %s" % e)
    failed.append("the merge bar fixture")


def bound(text, sha):
    """A body whose Gates commit, gates line and reviewed at name sha."""
    return text.replace("abc1234def5678", sha[:14]).replace("abc1234de", sha[:9]).replace("abc1234", sha[:7])


GOOD = bound(body(), H)


def pr(state="open", merged=False, draft=False, base="integ", sha=H, repo="o/r", text=GOOD, ref=HEAD_REF):
    return {"state": state, "merged": merged, "draft": draft, "body": text, "base": {"ref": base},
            "head": {"ref": ref, "sha": sha, "repo": {"full_name": repo} if repo else None}}


def stacked_on(n, ref=HEAD_REF):
    """An open PR as the base= list returns it: number and base ref."""
    return {"number": n, "base": {"ref": ref}}


def headed_by(n, ref=HEAD_REF, repo="o/r"):
    """An open PR as the head= list returns it: number, head ref and head repo."""
    return {"number": n, "head": {"ref": ref, "repo": {"full_name": repo} if repo else None}}


def branch_at(sha=H, protected=False):
    """The protected read of the head branch: GitHub's branch object, its tip at sha."""
    return [[0, {"protected": protected, "commit": {"sha": sha}}, ""]]


def view(text=GOOD, sha=H):
    return [[0, {"body": text, "headRefOid": sha, "baseRefName": "integ", "baseRefOid": BSHA}, ""]]


CTX = {"data": {"repositoryOwner": {"projectV2": {"id": "P", "field": {"id": "F", "options": [
    {"name": n, "id": n} for n in ("Backlog", "In progress", "In review", "Waiting", "Blocked", "Done")]}}}}}


def issues_page(*nodes):
    """track.py's one page of repo issues, as the fake gh answers it."""
    return {"data": {"repository": {"issues": {"nodes": list(nodes), "pageInfo": {"hasNextPage": False, "endCursor": None}}}}}
CFG = Path(TMP.name) / "config.json"
CFG.write_text(json.dumps({"queue": {"owner": "o", "project": 1}}))


def sigint():
    """The bar takes Ctrl-C as a terminal gives it, even when this run inherited SIGINT ignored (a job started with &)."""
    signal.signal(signal.SIGINT, signal.SIG_DFL)


def run_bar(reads=None, put=None, view_=None, listed=None, patch=None, setup=None, args=("7", "--repo", "o/r"), heads=None,
            delete=None, kit=None, closed=False, more=None, specs=True):
    """(rc, output, [gh argv], clone): one bar run in a fresh copy of the fixture clone, against the fake gh."""
    d = Path(tempfile.mkdtemp(dir=TMP.name))
    clone = d / "clone"
    shutil.copytree(str(CLONE), str(clone), symlinks=True)
    if setup:
        setup(clone, d)
    merged = pr(state="closed", merged=True)
    spec = {"pr": reads or [[0, pr(), ""], [0, pr(), ""], [0, merged, ""]], "repo": [[0, {"default_branch": "main"}, ""]], "view": view_ or view(),
            "PUT": put or [[0, {"merged": True, "sha": "f" * 40}, ""]], "list": listed or [[0, [], ""]],
            "PATCH": patch or [[0, {"number": 8}, ""]], "DELETE": delete or [[0, "", ""]],
            "heads": heads or [[0, [], ""]], "closed": [[0, [], ""]], "branch": branch_at(),
            "project-ctx": [[0, CTX, ""]], "issues": [[0, issues_page(), ""]]}
    spec.update(more or {})
    b = d / "bin"
    b.mkdir()
    (b / "gh").write_text(FAKE_BAR_GH % sys.executable)
    (b / "gh").chmod(0o755)
    (d / "spec.json").write_text(json.dumps(spec))
    log = d / "gh.log"
    log.write_text("")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PATH="%s:%s" % (b, os.environ["PATH"]), GH_LOG=str(log),
               GH_SPEC=str(d / "spec.json"), **GENV)
    cmd = [sys.executable, "-I", str(Path(kit or BAR.parent) / "merge_bar.py"), *args, "--config", str(CFG)]
    cmd += ["--specs", str(clone / ".specs")] if specs else []  # specs=False: the bar's own default
    if closed:  # a caller that closes the pipe at once, as `| head -n 0` would
        p = subprocess.Popen(cmd, cwd=clone, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, preexec_fn=sigint)
        p.stdout.close()
        err = p.stderr.read()
        rc, out = p.wait(timeout=300), err
    else:
        r = subprocess.run(cmd, cwd=clone, capture_output=True, text=True, env=env, timeout=300, preexec_fn=sigint)
        rc, out = r.returncode, r.stdout + r.stderr
    return rc, out, [json.loads(l) for l in log.read_text().splitlines()], clone


def reads3(first=None, last=None):
    """The three REST reads of a landing: the check's, the one before the PUT (the same PR) and the one after it."""
    first = first or pr()
    return [[0, first, ""], [0, first, ""], [0, last or dict(first, state="closed", merged=True), ""]]


def writes(calls):
    """The gh calls that write: any -X other than GET, a POST by -f/-F without -X, gh pr ready/merge/edit, a GraphQL mutation
    (track.py's audit reads over GraphQL queries)."""
    return [a for a in calls if any(m in a for m in ("PUT", "PATCH", "DELETE", "POST")) or a[:2] in (["pr", "ready"], ["pr", "merge"],
            ["pr", "edit"]) or any(x.startswith("query=mutation") for x in a)
            or (a[:1] == ["api"] and "-X" not in a and ("-f" in a or "-F" in a) and "graphql" not in a)]


def local(clone, ref=HEAD_REF):
    r = subprocess.run(["git", "rev-parse", "--verify", "--quiet", "refs/heads/" + ref], cwd=clone, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def bar_refused(name, why, **kw):
    def run():
        rc, out, calls, clone = run_bar(**kw)
        if rc != 1 or writes(calls) or why not in out or local(clone) != H:
            return "want exit 1, %r, no write; got rc %s, writes %s: %s" % (why, rc, writes(calls), out.strip()[-300:])
    case("bar refuses " + name, run)


def put_of(sha=H):
    return ["api", "-X", "PUT", "repos/o/r/pulls/7/merge", "-f", "merge_method=merge", "-f", "sha=" + sha]


DELETE = ["api", "-X", "DELETE", "repos/o/r/git/refs/heads/story%2Ft-1"]
bar_refused("a merged PR, with its state", "merged", reads=[[0, pr(state="closed", merged=True), ""]])
bar_refused("a closed PR, with its state", "closed", reads=[[0, pr(state="closed"), ""]])
bar_refused("a draft", "draft", reads=[[0, pr(draft=True), ""]])
bar_refused("a PR into the default branch", "default branch", reads=[[0, pr(base="main"), ""]])
bar_refused("a provenance FAIL", "provenance.py exited 1", view_=view(bound(body(gates=GATES.replace("pass (G1", "fail (G1")), H)))
bar_refused("a provenance exit 2 (gh failure)", "provenance.py exited 2", view_=[[1, "", "HTTP 502"]])
bar_refused("a check finding (no Not in this PR)", "Not in this PR", reads=[[0, pr(text=bound(body(bs("**Not in this PR:** the filler.\n",
            "")), H)), ""]], view_=view(bound(body(bs("**Not in this PR:** the filler.\n", "")), H)))
bar_refused("a provenance head that differs from the REST head", "head", view_=view(bound(body(), H1), H1))


def provenance_first():
    bad = bound(body(bs("**Not in this PR:** the filler.\n", "")), H)
    rc, out, calls, _ = run_bar(reads=[[0, pr(text=bad), ""]], view_=view(bound(body(gates=GATES.replace("pass (G1", "fail (G1")), H)))
    if rc != 1 or writes(calls) or "provenance: FAIL" not in out or "provenance.py exited 1" not in out or "pr_body:" in out:
        return "rc %s, writes %s: %s" % (rc, writes(calls), out.strip()[-300:])


def put_409():
    rc, out, calls, clone = run_bar(put=[[1, "", "gh: Head branch was modified (HTTP 409)"]], reads=[[0, pr(), ""]])
    if rc != 1 or writes(calls) != [put_of()] or "not merged" not in out or local(clone) != H:
        return "rc %s, writes %s: %s" % (rc, writes(calls), out.strip()[-300:])


case("bar runs provenance first and refuses on its exit code before the body check", provenance_first)
case("bar: a refused merge call (409) that left the PR unmerged exits 1 with no cleanup", put_409)


def put_once():
    rc, out, calls, clone = run_bar()
    w = writes(calls)
    if subprocess.run(["git", "rev-parse", "--verify", "--quiet", "refs/remotes/origin/" + HEAD_REF], cwd=clone).returncode == 0:
        return "the remote-tracking ref of the deleted branch is still there"
    if rc != 0 or w != [put_of(), DELETE] or local(clone) is not None:
        return "rc %s, writes %s, local %s: %s" % (rc, w, local(clone), out.strip()[-300:])


def put_405():
    rc, out, calls, _ = run_bar(put=[[1, "", "gh: Merge commits are not allowed (HTTP 405)"]], reads=[[0, pr(), ""]])
    if rc != 1 or writes(calls) != [put_of()] or "allow merge commits" not in out:
        return "rc %s, writes %s: %s" % (rc, writes(calls), out.strip()[-300:])


def put_failed_merged():
    rc, out, calls, clone = run_bar(put=[[1, "", "gh: Bad Gateway (HTTP 502)"]])
    if rc != 3 or writes(calls) != [put_of(), DELETE]:
        return "rc %s, writes %s: %s" % (rc, writes(calls), out.strip()[-300:])


def base_moved():
    rc, out, calls, clone = run_bar(reads=reads3(last=pr(state="closed", merged=True, base="other")))
    if rc != 3 or writes(calls) != [put_of()] or "integ" not in out or "other" not in out or local(clone) != H:
        return "rc %s, writes %s: %s" % (rc, writes(calls), out.strip()[-300:])


def reread_other_head():
    rc, out, calls, clone = run_bar(reads=reads3(last=pr(state="closed", merged=True, sha=H1)))
    if rc != 3 or writes(calls) != [put_of()] or local(clone) != H:
        return "rc %s, writes %s: %s" % (rc, writes(calls), out.strip()[-300:])


def stacked():
    rc, out, calls, clone = run_bar(listed=[[0, [stacked_on(8)], ""]])
    w = writes(calls)
    lists = [a for a in calls if any("/pulls?state=open" in x for x in a)]  # the audit's closed-PR reads come after
    if rc != 0 or w != [put_of(), ["api", "-X", "PATCH", "repos/o/r/pulls/8", "-f", "base=integ"], DELETE]:
        return "rc %s, writes %s: %s" % (rc, w, out.strip()[-300:])
    if lists != [["api", "repos/o/r/pulls?state=open&head=o%3Astory%2Ft-1&per_page=100"],
                 ["api", "repos/o/r/pulls?state=open&base=story%2Ft-1&per_page=100"]]:
        return "list call %s" % lists


def stacked_fails():
    rc, out, calls, clone = run_bar(listed=[[0, [stacked_on(8)], ""]], patch=[[1, "", "gh: Validation Failed (HTTP 422)"]])
    if rc != 3 or DELETE in writes(calls) or local(clone) != H or "#8" not in out:
        return "rc %s, writes %s: %s" % (rc, writes(calls), out.strip()[-300:])


def kept(name, why, setup=None, remote=False, nolist=False, **kw):
    """A cleanup case: the merge goes through (exit 0), the reason prints, the local branch stays; the remote branch is
    deleted only when remote=True."""
    def run():
        rc, out, calls, clone = run_bar(setup=setup, **kw)
        w = writes(calls)
        want = [put_of(), DELETE] if remote else [put_of()]
        if nolist and any("pulls?state=open" in x for a in calls for x in a):  # the audit's closed-PR read comes after
            return "a list call before the keep: %s" % calls
        if rc != 0 or w != want or why not in out or local(clone) is None:
            return "rc %s, writes %s, local %s: %s" % (rc, w, local(clone), out.strip()[-300:])
    case("bar keeps the branch: " + name, run)


def wt_branch(clone, d):
    git_(clone, "worktree", "add", "-q", str(d / "wt"), HEAD_REF)


def wt_detached(clone, d):
    git_(clone, "worktree", "add", "-q", "--detach", str(d / "wt"), H)


def tip_ahead(clone, d):
    git_(clone, "update-ref", "refs/heads/" + HEAD_REF, git_(clone, "commit-tree", H + "^{tree}", "-p", H, "-m", "unpushed"))


def cut_from(clone, d):
    git_(clone, "branch", "story/t-2", H)


case("bar: a passing PR logs one PUT with the full head sha, then the DELETE (branch URL-encoded); local branch gone", put_once)
case("bar: a 405 prints the merge-commit hint and exits 1", put_405)
case("bar: a failed merge call that left the PR merged goes on to cleanup and exits 3", put_failed_merged)
case("bar: a base retargeted during the merge exits 3 naming both, before cleanup", base_moved)
case("bar: a re-read at another head exits 3 with no cleanup", reread_other_head)
case("bar: a stacked open PR is retargeted (PATCH) before the DELETE", stacked)
case("bar: a failed retarget keeps the branch and exits 3", stacked_fails)
kept("a fork head", "fork", reads=reads3(pr(repo="fork/r")))
kept("a head repo that is gone", "fork", reads=reads3(pr(repo=None)))
kept("a worktree on the branch", "worktree", setup=wt_branch)
kept("a detached worktree at the head", "worktree", setup=wt_detached)
kept("a local tip ahead of the head (local only)", "not the merged head", setup=tip_ahead, remote=True)
kept("a local branch cut from the head (local only)", "story/t-2", setup=cut_from, remote=True)

# --- task 3 review (BLOCKED at fd8681c): blockers 1 and 2, advisories 2 to 5, 7 and 11 ---
kept("a head that is the default branch (a back-merge), before any list call", "default branch", nolist=True,
     reads=reads3(pr(ref="main")), listed=[[0, [stacked_on(9)], ""]])
kept("a protected branch, before any retarget", "protected", more={"branch": branch_at(protected=True)},
     listed=[[0, [stacked_on(8)], ""]])
kept("another open PR from the same head branch, named, with no retarget", "#9", heads=[[0, [headed_by(9)], ""]],
     listed=[[0, [stacked_on(8)], ""]])


def changed_before_put(name, second, why):
    def run():
        rc, out, calls, clone = run_bar(reads=[[0, pr(), ""], [0, second, ""]])
        if rc != 1 or writes(calls) or why not in out or local(clone) != H:
            return "rc %s, writes %s: %s" % (rc, writes(calls), out.strip()[-300:])
    case("bar refuses, with no write, " + name, run)


changed_before_put("a body edited between the check and the PUT", pr(text=GOOD + "\nedited\n"), "body")
changed_before_put("a head that moved between the check and the PUT", pr(sha=H1), "sha")
changed_before_put("a PR turned back into a draft between the check and the PUT", pr(draft=True), "draft")
changed_before_put("a base retargeted between the check and the PUT", pr(base="other"), "base")


def broken_pipe():
    rc, out, calls, clone = run_bar(closed=True)
    if rc != 0 or writes(calls) != [put_of(), DELETE] or local(clone) is not None:
        return "rc %s, writes %s, local %s: %s" % (rc, writes(calls), local(clone), out.strip()[-300:])


def already_deleted():
    rc, out, calls, clone = run_bar(delete=[[1, "", "gh: Reference does not exist (HTTP 422)"]],
                                    more={"branch": [[1, "", "gh: Branch not found (HTTP 404)"]]})
    if rc != 0 or writes(calls) != [put_of(), DELETE] or "already deleted" not in out or local(clone) is not None:
        return "rc %s, writes %s, local %s: %s" % (rc, writes(calls), local(clone), out.strip()[-300:])


def delete_fails():
    rc, out, calls, clone = run_bar(delete=[[1, "", "gh: Not Found (HTTP 404)"]])
    if rc != 3 or writes(calls) != [put_of(), DELETE] or local(clone) != H:
        return "rc %s, writes %s, local %s: %s" % (rc, writes(calls), local(clone), out.strip()[-300:])


def other_405():
    rc, out, calls, _ = run_bar(put=[[1, "", "gh: Pull Request is not mergeable (HTTP 405)"]], reads=[[0, pr(), ""]])
    if rc != 1 or writes(calls) != [put_of()] or "allow merge commits" in out:
        return "rc %s, writes %s: %s" % (rc, writes(calls), out.strip()[-300:])


case("bar: a closed stdout pipe does not stop the landing halfway (PUT, DELETE, local branch gone, exit 0)", broken_pipe)
case("bar: a DELETE of a branch GitHub already deleted (Reference does not exist) counts as cleaned up", already_deleted)
case("bar: any other DELETE failure keeps the local branch and exits 3", delete_fails)
case("bar: a 405 for another reason (not mergeable) prints no merge-commit hint", other_405)

PROV_MAIN = 'if __name__ == "__main__":\n    sys.exit(main())\n'


def fake_kit(main_src):
    """A copy of kit/scripts whose provenance.py, run as a script, runs main_src instead (its module code is the real one)."""
    d = Path(tempfile.mkdtemp(dir=TMP.name)) / "scripts"
    shutil.copytree(str(SCRIPT.parent), str(d), ignore=shutil.ignore_patterns("__pycache__"))
    src = (d / "provenance.py").read_text()
    assert src.count(PROV_MAIN) == 1
    (d / "provenance.py").write_text(src.replace(PROV_MAIN, 'if __name__ == "__main__":\n' + main_src))
    return d


def fake_provenance(name, main_src, why):
    def run():
        rc, out, calls, clone = run_bar(kit=fake_kit(main_src))
        if rc != 1 or writes(calls) or why not in out or local(clone) != H:
            return "rc %s, writes %s: %s" % (rc, writes(calls), out.strip()[-300:])
    case("bar refuses " + name, run)


PASS = 'print("provenance: PASS #7: merge it with: gh pr merge 7 --match-head-commit %s")\n' % H
fake_provenance("a provenance that prints its PASS sha but exits 1 (the exit code decides)", "    " + PASS + "    sys.exit(1)\n",
                "provenance.py exited 1")
fake_provenance("a provenance output naming the head sha twice (one sha only)", "    " + PASS + "    " + PASS + "    sys.exit(0)\n",
                "is not the REST head")


def bar_bad(name, args, reads=None):
    def run():
        rc, out, calls, _ = run_bar(args=args, reads=reads)
        if rc != 2 or writes(calls):
            return "want exit 2, no write; got rc %s, writes %s: %s" % (rc, writes(calls), out.strip()[-300:])
    case("bar exits 2 on " + name, run)


bar_bad("a bad --repo", ("7", "--repo", "o"))
bar_bad("a PR that is not a positive number", ("0", "--repo", "o/r"))
bar_bad("a gh failure on the first read", ("7", "--repo", "o/r"), reads=[[1, "", "HTTP 502"]])
bar_bad("a REST read with no head sha", ("7", "--repo", "o/r"), reads=[[0, {"state": "open"}, ""]])


# --- task 4: the landing audit (REQ-V170-10), alone and after a merge ---
AUDIT = ("--audit", "--repo", "o/r")
MERGED_AT_H = [[0, [{"number": 7, "merged_at": "2026-12-07T10:00:00Z", "head": {"sha": H}}], ""]]


def audited(name, rc_want, why=(), absent=(), setup=None, args=AUDIT, **kw):
    """One --audit run: exit rc_want, each why in the output and no absent one, no GitHub write."""
    def run():
        rc, out, calls, _ = run_bar(setup=setup, args=args, **kw)
        miss = [w for w in why if w not in out] + ["no " + a for a in absent if a in out]
        if rc != rc_want or writes(calls) or miss:
            return "want rc %s; got rc %s, writes %s, missing %s: %s" % (rc_want, rc, writes(calls), miss, out.strip()[-400:])
    case("audit: " + name, run)


def wt_new_commit(clone, d):
    wt_branch(clone, d)
    git_(d / "wt", "commit", "-q", "--allow-empty", "-m", "reused")


def pycache_kit(clone, d, kit="kit"):
    """A __pycache__ in the kit folder of a second worktree: kit/ for a bar run from kit/scripts (the kit's source)."""
    wt_branch(clone, d)
    (d / "wt" / kit / "scripts/__pycache__").mkdir(parents=True)


def pycache_installed(clone, d):
    pycache_kit(clone, d, ".specs/kit")


def pycache_source(clone, d):
    (clone / "kit/scripts/__pycache__").mkdir(parents=True)


def kit_copy():
    """An installed kit (.specs/kit/scripts) copied outside any git repo: G3 runs the kit from a tree without .git."""
    d = Path(tempfile.mkdtemp(dir=TMP.name)) / ".specs/kit/scripts"
    shutil.copytree(str(SCRIPT.parent), str(d), ignore=shutil.ignore_patterns("__pycache__"))
    return d


def pycache_src(clone, d):
    (clone / "src/__pycache__").mkdir(parents=True)


def ahead(clone, of=None, msg="ahead"):
    """A new commit on top of `of` (the head by default) that no origin/ ref holds."""
    return git_(clone, "commit-tree", H + "^{tree}", "-p", of or H, "-m", msg)


def gone(clone, d, ref="old", tip=None):
    """A local branch whose upstream is [gone] (its remote-tracking ref existed, then went), at `tip` (the head, which
    origin/story/t-1 holds, by default)."""
    git_(clone, "update-ref", "refs/remotes/origin/landed", H)  # the base it merged into holds the head (and story/t-1)
    git_(clone, "update-ref", "refs/remotes/origin/" + ref, tip or H)
    git_(clone, "branch", "-q", "--track", ref, "origin/" + ref)
    git_(clone, "update-ref", "-d", "refs/remotes/origin/" + ref)


def gone_stacked(clone, d):
    gone(clone, d)
    git_(clone, "branch", "-q", "story/t-2", ahead(clone))


def gone_stacked_pushed(clone, d):
    """The stacked branch pushed: its own origin/story/t-2 (its upstream) holds it, which is no merge."""
    gone_stacked(clone, d)
    git_(clone, "update-ref", "refs/remotes/origin/story/t-2", "story/t-2")
    git_(clone, "branch", "-q", "-u", "origin/story/t-2", "story/t-2")


def gone_container_merged(clone, d):
    """The stacked branch landed: another origin/ ref (its base) holds it, so it keeps nothing."""
    gone_stacked(clone, d)
    git_(clone, "update-ref", "refs/remotes/origin/other", "story/t-2")


def gone_unpushed(clone, d):
    gone(clone, d, tip=ahead(clone))


def gone_in_wt(clone, d):
    gone(clone, d)
    git_(clone, "worktree", "add", "-q", str(d / "wt"), "old")


NODE5 = {"id": "I5", "number": 5, "state": "OPEN", "url": "u5", "labels": {"nodes": []}, "projectItems": {"nodes": []}}
ISSUE5 = {"issues": [[0, issues_page(NODE5), ""]]}
audited("a clean fixture exits 0", 0, ["track: 0 mismatch", "audit clean"])
audited("track.py --audit exit 1 through the fake gh: its lines printed, a finding", 1, ["#5 open, but not on the board"], more=ISSUE5)
audited("track.py exit 2 is a finding (could not run), not an audit error", 1, ["track: could not run"],
        more={"project-ctx": [[1, "", "HTTP 401"]]})
audited("--skip-track prints track: skipped and runs no track", 0, ["track: skipped"], ["#5"], args=AUDIT + ("--skip-track",), more=ISSUE5)
audited("a worktree at a merged PR's head", 1, ["#7"], setup=wt_branch, more={"closed": MERGED_AT_H})
def main_at_head(clone, d):
    git_(clone, "checkout", "-q", HEAD_REF)


audited("the main clone checked out at a merged PR's head is no finding", 0, setup=main_at_head, more={"closed": MERGED_AT_H})
audited("a worktree on a reused branch with a new commit is no finding", 0, setup=wt_new_commit, more={"closed": MERGED_AT_H})
audited("a __pycache__ in the kit folder of a worktree", 1, ["__pycache__"], setup=pycache_kit)
audited("a __pycache__ in a source folder is no finding", 0, absent=["__pycache__"], setup=pycache_src)
audited("a bar run from kit/scripts scans kit/ (the kit's source)", 1, ["kit/scripts/__pycache__"], setup=pycache_source)
audited("an installed kit copy outside any git repo audits the working directory's repo (clean)", 0, ["audit clean"],
        kit=kit_copy())
audited("an installed kit copy outside any git repo scans .specs/kit/ of each worktree", 1, [".specs/kit/scripts/__pycache__"],
        setup=pycache_installed, kit=kit_copy())
audited("a local branch whose upstream is gone, kept by nothing: delete it", 1, ["old"], setup=gone)
audited("a gone branch that an unpushed stacked branch contains is no finding", 0, setup=gone_stacked)
audited("a gone branch that a pushed stacked branch contains is no finding (its own push is no merge)", 0, setup=gone_stacked_pushed)
audited("a gone branch whose stacked branch another origin/ ref holds is a finding", 1, ["old"], setup=gone_container_merged)
audited("a gone branch with unpushed commits is never flagged for deletion", 0, absent=["delete it"], setup=gone_unpushed)
audited("a gone branch checked out in a worktree is no finding", 0, setup=gone_in_wt)
audited("a gh failure of the audit itself exits 2", 2, setup=wt_branch, more={"closed": [[1, "", "HTTP 502"]]})
audited("--audit with a PR is a bad argument", 2, args=("7",) + AUDIT)
audited("neither a PR nor --audit is a bad argument", 2, args=("--repo", "o/r"))


def landing_audit(name, rc_want, why=(), absent=(), setup=None, want=None, **kw):
    """A merge followed by the audit: the exit code and the lines (REQ-V255-02)."""
    def run():
        rc, out, calls, _ = run_bar(setup=setup, **kw)
        miss = [w for w in why if w not in out] + ["no " + a for a in absent if a in out]
        if rc != rc_want or writes(calls)[:len(want or [0])] != (want or [put_of()]) or miss:
            return "want rc %s; got rc %s, writes %s, missing %s: %s" % (rc_want, rc, writes(calls), miss, out.strip()[-400:])
    case("bar: " + name, run)


NOT_MINE = "audit (not this landing): "
landing_audit("a merge followed by someone else's track finding exits 0 and says whose it is", 0,
              [NOT_MINE + "track: mismatches", "#5 open, but not on the board"], want=[put_of(), DELETE], more=ISSUE5)
landing_audit("a merge while track could not run exits 3", 3, ["audit: track: could not run"], more={"project-ctx": [[1, "", "HTTP 401"]]})
landing_audit("a merge while a worktree sits at the merged head exits 3", 3, ["audit: the worktree", "merged head"], setup=wt_branch,
              more={"closed": MERGED_AT_H})


def tracked(clone):
    git_(clone, "branch", "-q", "-u", "origin/" + HEAD_REF, HEAD_REF)


def pushed_stack(clone, d):
    tracked(clone)
    git_(clone, "branch", "-q", "story/t-2", ahead(clone))
    git_(clone, "update-ref", "refs/remotes/origin/story/t-2", "story/t-2")


def tracked_ahead(clone, d):
    tracked(clone)
    tip_ahead(clone, d)


def landing(name, setup, want_writes, rc_want=0, gone_local=False, **kw):
    def run():
        rc, out, calls, clone = run_bar(setup=setup, **kw)
        if rc != rc_want or writes(calls) != want_writes or (local(clone) is None) != gone_local:
            return "rc %s, writes %s, local %s: %s" % (rc, writes(calls), local(clone), out.strip()[-400:])
    case("bar: " + name, run)


landing("a tracked head with a pushed stacked branch: kept local ref, a clean audit, exit 0", pushed_stack, [put_of(), DELETE])
landing("a tracked head with an unpushed commit: kept, never flagged for deletion, exit 0", tracked_ahead, [put_of(), DELETE])
landing("a 404 on the protected read still retargets the stacked PR before the DELETE", None,
        [put_of(), ["api", "-X", "PATCH", "repos/o/r/pulls/8", "-f", "base=integ"], DELETE], gone_local=True,
        listed=[[0, [stacked_on(8)], ""]], more={"branch": [[1, "", "gh: Branch not found (HTTP 404)"]]})
landing("a 502 on the protected read keeps the branch and exits 3", None, [put_of()], rc_want=3,
        more={"branch": [[1, "", "gh: Bad Gateway (HTTP 502)"]]})

# --- task 5: the #421 fixes and the two doc cases (REQ-V170-11) ---
def no_specs():
    """The bar run from kit/scripts (the kit's source layout) with no --specs reads .specs under the cwd's repo root."""
    rc, out, calls, clone = run_bar(specs=False)
    if rc != 0 or writes(calls) != [put_of(), DELETE]:
        return "rc %s, writes %s: %s" % (rc, writes(calls), out.strip()[-300:])


case("bar: no --specs, run from the kit's source layout, defaults to .specs under the working directory's repo root", no_specs)


def gone_base_pulled(clone, d):
    """The landed branch merged into integ by a merge commit; the local integ pulled past it, so integ contains it and
    its only origin/ holder is its own upstream. A base takes it via a merge's second parent: it keeps nothing."""
    gone(clone, d)
    git_(clone, "update-ref", "-d", "refs/remotes/origin/landed")
    m = git_(clone, "commit-tree", H + "^{tree}", "-p", BSHA, "-p", H, "-m", "Merge story/t-1")
    git_(clone, "update-ref", "refs/remotes/origin/integ", m)
    git_(clone, "reset", "-q", "--hard", m)


def gone_stacked_renamed(clone, d):
    """The stacked branch pushed under another name: its upstream origin/t2-remote holds it, which is still its own push."""
    gone_stacked(clone, d)
    git_(clone, "update-ref", "refs/remotes/origin/t2-remote", "story/t-2")
    git_(clone, "branch", "-q", "-u", "origin/t2-remote", "story/t-2")


audited("a gone branch that a pulled base holds through a merge's second parent is a finding", 1, ["old"], setup=gone_base_pulled)
audited("a gone branch whose stacked branch pushed under another upstream name is no finding", 0, setup=gone_stacked_renamed)


def fenced(path, start):
    """The lines of the first fenced block in a kit doc after the line that starts with `start`."""
    rows = (ROOT / path).read_text().split("\n")
    i = next(n for n, l in enumerate(rows) if l.startswith(start))
    a = next(n for n in range(i, len(rows)) if rows[n].startswith("```"))
    b = next(n for n in range(a + 1, len(rows)) if rows[n].startswith("```"))
    return rows[a + 1:b]


def final_pr_template():
    """final-pr.md's template, every <placeholder> replaced by fixed text: the part, placeholder and evidence rules pass
    (its Review region holds placeholders, so only review findings may remain)."""
    text = re.sub(r"<(?!!)[^<>\n]+>", "fixed text", "\n".join(fenced("kit/playbooks/final-pr.md", "## Template")))  # not the markers
    got = [f for f in pr_body.check(text) if not f.startswith("review:")]
    if got or "## 1. " not in text:
        return "findings %s" % got
    rows = text.split("\n")
    if rows.count(OPEN) != 1 or rows.count(CLOSE) != 1:  # the two fill marker lines, each whole
        return "the template needs one of each fill marker line, found %d and %d" % (rows.count(OPEN), rows.count(CLOSE))
    filled, why = pr_body.fill_body(text, HEAD, GATES, REVIEW)
    if why or pr_body.check(filled, HEAD):
        return "fill refused %s or the filled template has findings %s" % (why, filled and pr_body.check(filled, HEAD))


def review_example():
    """review-loop.md's Review example, shas bound to the head and other placeholders fixed, under a Gates block at the
    head: the Review rules pass."""
    ex = "\n".join(fenced("kit/docs/review-loop.md", "Verdict table"))
    ex = re.sub(r"<n>", "0", re.sub(r"<[^<>\n]*sha>", HEAD[:14], ex))
    ex = re.sub(r"<[^<>\n]+>", "fixed text", ex)
    if not ex.startswith("### Review"):
        return "the example does not start with ### Review: %r" % ex[:40]
    got = pr_body.check(BASE + "\n" + OPEN + "\n" + GATES + "\n" + ex + "\n" + CLOSE + "\n", HEAD)
    if got:
        return "findings %s" % got


case("doc: final-pr.md's template, filled with fixed text and then by fill, passes the check; it keeps both fill markers", final_pr_template)
case("doc: review-loop.md's Review example, bound to the head, passes the Review rules", review_example)

# --- v171: ready.visible as GitHub renders (#424) and the bar's hardening (#436 items 1, 2 and 4) ---
try:
    import ready
except ImportError:
    ready = None


def gates_seen(before, want=1, after=GATES):
    """`before`, a blank line and `after`: ready.visible keeps one Gates block (want=1) or none (want=0)."""
    def run():
        n = len(ready.block(ready.visible(before + "\n" + after), "Gates"))
        if n != want:
            return "want %d Gates block(s) in %r, found %d" % (want, before + "\n" + after, n)
    return run


case("ready.visible: a comment opener inside a fence hides nothing after the fence", gates_seen("```\n<!--\n```\n"))
case("ready.visible: a comment opener in a code span is text", gates_seen("Quote `<!--` here.\n"))
case("ready.visible: an empty <!--> closes where it opens", gates_seen("<!-->\n"))
case("ready.visible: an empty <!---> closes where it opens", gates_seen("<!--->\n"))
case("ready.visible: a mid-line unclosed opener is ambiguous: hidden to the end (fail closed)", gates_seen("text <!-- note\n", 0))
case("ready.visible: a U+2028 fake fence line opens no fence", gates_seen("intro\u2028```\n"))
case("ready.visible: a real comment still hides its block", gates_seen("<!--\n" + GATES + "-->\n", 0, ""))
case("ready.visible: a real fence still hides its block", gates_seen("```\n" + GATES + "```\n", 0, ""))
case("ready.visible: a ### Gates after a U+2028 is no heading", gates_seen("intro\u2028" + GATES.replace("\n", "\u2028"), 0, ""))


def inline_comment():
    got = ready.visible("a <!-- x --> b\r\nc\rd")
    if got != "a  b\nc\nd":
        return "got %r" % got


case("ready.visible: a comment closed on its line is cut out; CR LF and CR are line ends", inline_comment)


def last_line_end():
    got = [ready.visible(x) for x in ("a\n", "a\r\n", "a\r", "a\n\n", "a")]
    if got != ["a", "a", "a", "a\n", "a"]:
        return "got %r" % got


case("ready.visible: a final line end makes no empty last line, as splitlines read it", last_line_end)


def provenance_code_span():
    """v170 #425: a body quoting a bare opener in a code span above its Gates block; provenance read 'found 0'."""
    text = bound(BASE + "\nIt quotes `<!--` in a code span.\n\n" + GATES + "\n### Review\n" + REVIEW, H)  # no fill marker closes it
    rc, out, calls, clone = run_bar(reads=reads3(pr(text=text)), view_=view(text))
    if rc != 0 or writes(calls) != [put_of(), DELETE]:
        return "rc %s, writes %s: %s" % (rc, writes(calls), out.strip()[-300:])


case("bar: provenance finds the Gates block after a code span quoting a bare comment opener (#425)", provenance_code_span)
landing("a head= reply whose PRs have another head or repo is skipped: the branch is deleted", None, [put_of(), DELETE],
        gone_local=True, heads=[[0, [headed_by(9, ref="other"), headed_by(10, repo="fork/r"), headed_by(11, repo=None)], ""]])
landing("a base= reply whose PR has another base gets no PATCH", None, [put_of(), DELETE], gone_local=True,
        listed=[[0, [stacked_on(8, ref="other")], ""]])


def pushed_after():
    rc, out, calls, clone = run_bar(listed=[[0, [stacked_on(8)], ""]], more={"branch": branch_at(H1)})
    if rc != 0 or writes(calls) != [put_of()] or local(clone) != H or "pushed after the merge" not in out or "audit clean" not in out:
        return "rc %s, writes %s, local %s: %s" % (rc, writes(calls), local(clone), out.strip()[-400:])


case("bar keeps the branch, remote and local, with no retarget, when its remote tip is not the merged head", pushed_after)
INF = '[{"number": Infinity, "merged_at": "2026-12-07T10:00:00Z", "head": {"ref": "%s", "sha": "%s", "repo": {"full_name": "o/r"}}}]' % (
    HEAD_REF, H)


def boom(name, **kw):
    def run():
        rc, out, calls, clone = run_bar(**kw)
        if rc != 3 or writes(calls)[:1] != [put_of()] or "never retry" not in out:
            return "rc %s, writes %s: %s" % (rc, writes(calls), out.strip()[-400:])
    case("bar: an unexpected exception " + name + " exits 3", run)


boom("in the cleanup (an int overflow on a PR number)", heads=[[0, INF, ""]])
boom("in the audit after a merge", setup=wt_branch, more={"closed": [[0, INF, ""]]})

# --- v171 review (BLOCKED at 7132b10): a comment inside a CommonMark HTML block hides on GitHub ---
# each input's GitHub render checked with `gh api markdown -f mode=gfm` (2026-12-07)
for name, text, want in [
        ("<div><!-- hides up to -->", "<div><!--\n" + GATES + "-->\n</div>", 0),
        ("<details><summary>x</summary><!-- hides up to -->", "<details><summary>x</summary><!--\n" + GATES + "-->", 0),
        ("<div>, a ``` line, <!--: no fence inside an HTML block", "<div>\n```\n<!--\n```\n" + GATES + "-->", 0),
        ("<div><!-- still open at the block's blank line hides the rest of the body", "<div><!--\n\n" + GATES + "\nafter -->\n", 0),
        ("<pre> runs past blank lines to </pre>: a mid-line <!-- in it hides", "<pre>\n\nfoo <!--\n\n" + GATES + "-->\n</pre>", 0),
        ("<!-- a --> <!-- on one line: the second opener hides the rest", "<!-- a --> <!--\n" + GATES + "-->", 0),
        ("<?x ... ?> is hidden whole", "<?x\n" + GATES + "?>", 0),
        ("<span><!-- is ambiguous: hidden to the end (fail closed)", "<span><!--\n" + GATES + "-->", 0),
        ("a mid-line opener after a <div> block is ambiguous", "<div>\nfoo\n\nbar <!--\n" + GATES + "-->", 0),
        ("<div><!-- closed on a later line is still ambiguous", "<div><!--\n-->\n\n" + GATES, 0),
        ("a comment closed on its own line inside a <div> hides only itself", "<div>\n<!-- x -->\n</div>\n\n" + GATES, 1),
        ("a <!-- in a code span on a <div> line is ambiguous (raw HTML reads no code span)", "<div> `<!--`\n" + GATES + "-->", 0)]:
    case("ready.visible: " + name, gates_seen(text, want, ""))


def html_block_forged():
    """The review's repro: a Gates and Review block GitHub hides in a <div> comment; provenance must refuse it."""
    t = bound(BASE + "\n<div><!--\n" + GATES + "\n### Review\n" + REVIEW + "-->\n</div>\n", H)
    rc, out, calls, clone = run_bar(reads=reads3(pr(text=t)), view_=view(t))
    if rc != 1 or writes(calls) or "provenance.py exited" not in out:
        return "rc %s, writes %s: %s" % (rc, writes(calls), out.strip()[-300:])


case("bar refuses a Gates and Review block hidden in an HTML block's comment", html_block_forged)
boom("from Ctrl-C in the cleanup (not 130)", heads=[[0, "SIGINT", ""]])

# --- v171 review round 2 (BLOCKED at 05aeac4): no emulation; an ambiguous opener fails closed ---
def forged(prefix):
    """A Gates and Review block after an opener GitHub hides behind (checked with gh api markdown): the bar refuses it."""
    def run():
        t = bound(BASE + "\n" + prefix + "\n" + GATES + "\n### Review\n" + REVIEW, H)
        if ready.block(ready.visible(t), "Gates"):
            return "visible keeps the Gates block after %r" % prefix
        rc, out, calls, clone = run_bar(reads=reads3(pr(text=t)), view_=view(t))
        if rc != 1 or writes(calls) or "provenance.py exited" not in out:
            return "rc %s, writes %s: %s" % (rc, writes(calls), out.strip()[-300:])
    return run


for prefix in ("> <!--", "- <!--", "> <div><!--", "<source><!--"):
    case("bar refuses a Gates block after %s (provenance finds none)" % prefix, forged(prefix))
OPENER = "comment opener GitHub may hide"
expect("check: <search><!-- before a BLOCKER item is one finding", body(review=REVIEW + "\n<search><!--\n- BLOCKER: x\n-->\n"), [OPENER])
expect("check: a lone <span> after a paragraph, then foo <!-- before a BLOCKER item, is one finding",
       body(review=REVIEW + "\nsome text\n<span>\nfoo <!--\n- BLOCKER: x\n-->\n"), [OPENER])
expect("check: a tag line whose code span quotes <!-- (raw HTML and markdown disagree) is one finding",
       body(review=REVIEW + "\n- <b>`<!--`</b> BLOCKER: x -->\n"), [OPENER])
expect("check: a <? x > block holding a BLOCKER item is one finding", body(review=REVIEW + "\n<? x >\n- BLOCKER: y\n?>\n"), [OPENER])


def clean_template():
    """A clean template body with no HTML but the fill markers: check finds nothing and the bar merges it."""
    if pr_body.check(GOOD, H):
        return "check: %s" % pr_body.check(GOOD, H)
    rc, out, calls, clone = run_bar()
    if rc != 0 or writes(calls) != [put_of(), DELETE]:
        return "rc %s, writes %s: %s" % (rc, writes(calls), out.strip()[-300:])


case("a clean template body with no HTML passes check and provenance, and the bar merges it", clean_template)

# --- v250 task 3: the skeleton (REQ-V250-04), the closed blocker (REQ-V250-06, Q1 c), the reviewed sha (REQ-V250-07, Q2 b) ---
SLOT = re.compile(r"<[A-Za-z][^<>]*>")  # a skeleton slot; the fill markers start with `<!`, so they are no slot


def skel():
    return pr_body.skeleton()


def skeleton_labels():
    text = skel()
    rows = pr_body.lines(text)
    bold = [l for _, l in rows if re.match(r"\s*(?:[-*+]\s+)?(?:\*\*|__)", l)]
    stray_ = [l for l in bold if not (pr_body.LABEL.match(l) or pr_body.EVIDENCE.match(l))]
    missing = [name for name, *keys in pr_body.PARTS if not pr_body.labelled(rows, keys)]
    lines_ = text.splitlines()
    shape = [w for w in ("| Area | Before | After |", "### Evidence", OPEN, CLOSE) if lines_.count(w) != 1]
    if stray_ or missing or shape or lines_.index(OPEN) + 1 != lines_.index(CLOSE):
        return "labels outside the check's pattern %s, parts the check cannot find %s, lines not there once %s" % (stray_, missing, shape)


def skeleton_raw():
    text, got = skel(), pr_body.check(skel())
    slots = [n for n, l in enumerate(text.splitlines(), 1) if SLOT.search(l)]
    base = [g for g in got if not g.startswith("review: ")]
    want = ["placeholder: line %d:" % n for n in slots]
    if not slots or len(base) != len(slots) or any(not any(g.startswith(w) for g in base) for w in want):
        return "want one placeholder finding per slot line %s, got %s" % (slots, got)
    if [g for g in got if g.startswith("review: ")] != ["review: needs exactly one ### Review line, found 0"]:
        return "the region should be empty (the filler writes it): %s" % got


def skeleton_filled():
    got = [g for g in pr_body.check(SLOT.sub("word", skel())) if not g.startswith("review: ")]
    if got:
        return "base findings with every slot filled: %s" % got


def skeleton_cli():
    rc, out, err = cli("skeleton")
    rc2, out2, _ = cli("check", "-", stdin=out)
    found = out2.splitlines()
    if rc != 0 or out != skel() or rc2 != 1 or not found or not all(re.match(r"pr_body: (placeholder|review): ", l) for l in found):
        return "skeleton rc %s, check rc %s: %s %s" % (rc, rc2, out2, err)


case("skeleton: every bold label is one the check reads, the four parts, the table, Evidence and the marker pair", skeleton_labels)
case("skeleton: the raw skeleton fails with one placeholder finding per slot and the empty region's Review finding", skeleton_raw)
case("skeleton: every slot replaced by a word gives no base finding", skeleton_filled)
case("skeleton: the CLI prints it, and `skeleton | check -` exits 1 with placeholder and Review findings only", skeleton_cli)

NOTES = REVIEW + "\n### Notes\n"
expect("Q1: - Blocker 1 (scratch-copy PR attribution): fixed. under ### Notes passes",
       body(review=NOTES + "- Blocker 1 (scratch-copy PR attribution): fixed. The line now names the author.\n"))
expect("Q1: - **Blocker 2** resolved at 9ee9c89 under ### Notes passes", body(review=NOTES + "- **Blocker 2** resolved at 9ee9c89\n"))
expect("Q1: - Blocker 1: the null case still crashes under ### Notes fails",
       body(review=NOTES + "- Blocker 1: the null case still crashes\n"), ["names a blocker"])
expect("Q1: ### Blockers then - Blocker 1: fixed fails on the heading, as today", body(review=B + "### Blockers\n- Blocker 1: fixed\n"),
       ["line 30 names a blocker: ### Blockers"])
expect("Q1: a parenthesis holding 'fixed' does not count, only the words after it",
       body(review=NOTES + "- Blocker 1 (fixed in a later PR): the null case crashes\n"), ["names a blocker"])
expect("Q1: - Blocker: not fixed fails", body(review=NOTES + "- Blocker: not fixed\n"), ["names a blocker"])
expect("Q1: - Blocker fixed-later: ... fails (fixed must be a whole word)", body(review=NOTES + "- Blocker fixed-later: a.py:3 crashes\n"),
       ["names a blocker"])
expect("Q1: - Blocker 1 closed-form parser crashes fails", body(review=NOTES + "- Blocker 1 closed-form parser crashes\n"), ["names a blocker"])
expect("Q1: ### Blocker 1: fixed is a heading and still fails", body(review=B + "### Blocker 1: fixed\n"), ["names a blocker"])
expect("Q1: a bold lead **Blocker 3:** closed in 1a2b3c4 passes", body(review=NOTES + "**Blocker 3:** closed in 1a2b3c4\n"))
# review at 2b74d5f, blocker 1: the id slot must be a real id (a digit or #, or none), and a closed item names no other blocker
for line in ("- Blocker not fixed", "- Blocker unresolved", "- Blocker unfixed: a.py:3 crashes", "- **Blocker** not fixed",
             "- **Blocker** never resolved", "- **Blocker** unresolved: the null case", "- Blocker partially-fixed: still crashes",
             "- Blocker 1: fixed; Blocker 2: crashes"):
    expect("Q1: %s fails" % line, body(review=NOTES + line + "\n"), ["names a blocker"])
# the trust Q1 c takes: the reviewer's leading word is read as VERDICT: CLEAN is, so what follows it is not parsed
expect("Q1: - Blocker 1: fixed? no, still crashes passes (the leading word is trusted)",
       body(review=NOTES + "- Blocker 1: fixed? no, still crashes\n"))

REV_FORM = "review: needs one - reviewed at: line holding a 7 to 40 hex sha"
expect("Q2: a non-hex reviewed at fails with the head", body(review=rv("- reviewed at: abc1234def5678", "- reviewed at: the head")),
       [REV_FORM], head=HEAD)
expect("Q2: a 6-hex reviewed at fails with the head", body(review=rv("abc1234def5678", "abc123")), [REV_FORM], head=HEAD)
expect("Q2: two reviewed at lines fail with the head", body(review=REVIEW + "- reviewed at: fff0000\n"), ["reviewed at"], head=HEAD)
expect("Q2: no reviewed at fails with the head", body(review=rv("- reviewed at: abc1234def5678\n", "")), ["reviewed at"], head=HEAD)
expect("Q2: the Gates commit and gates line stay bound to the head", body(review=rv("abc1234de:", "fff0000:"),
       gates=GATES.replace("abc1234", "fff0000")), ["review: Gates commit fff0000", "review: gates line sha fff0000"], head=HEAD)
written("a review at an older sha (Q2 b)", rfile("abc1234def5678", "fff0000aaa1111"))
refused("a non-hex reviewed at", review=rfile("- reviewed at: abc1234def5678", "- reviewed at: the head"), why="reviewed at")
refused("a 6-hex reviewed at", review=rfile("abc1234def5678", "abc123"), why="reviewed at")


def stale_review_bar():
    """An older reviewed sha passes check alone; provenance, run first, refuses it (a commit after the review)."""
    t = bound(body(), H).replace("- reviewed at: " + H[:14], "- reviewed at: " + H1[:14])
    if H1[:14] not in t or pr_body.check(t, H):
        return "check(body, head) should pass the older reviewed sha: %s" % pr_body.check(t, H)
    rc, out, calls, _ = run_bar(reads=[[0, pr(text=t), ""]], view_=view(t))
    if rc != 1 or writes(calls) or "provenance.py exited 1" not in out or "never reviewed" not in out:
        return "rc %s, writes %s: %s" % (rc, writes(calls), out.strip()[-300:])


case("Q2: bar refuses a review at an older non-merge commit through provenance, nothing written", stale_review_bar)

# --- v265 task 2: the bar takes a scoped block into a story branch only (REQ-V265-04, REQ-V265-05, REQ-V265-09) ---
import ready  # noqa: E402


def need_case(name, rows, need, want_ok, want=()):
    """ready.check_gates on a block of rows over labels G1 to G3 at H, with need; ok as want_ok, each want in a problem."""
    def run():
        text = "### Gates\n%s\n- commit: %s\n" % (rows, H[:7])
        g = ready.check_gates(text, ["G1", "G2", "G3"], H, True, need=need)
        if g["ok"] != want_ok or any(not any(w in p for p in g["problems"]) for w in want):
            return "want ok %s and %s, got ok %s: %s" % (want_ok, list(want), g["ok"], g["problems"])
    case("REQ-V265-05: check_gates " + name, run)


S_G2 = "- G1: pass (a)\n- G2: skipped (out of scope)\n- G3: pass (c)\n- verdict: ready (2 passed, 1 out of scope)"
S_G3 = "- G1: pass (a)\n- G2: pass (b)\n- G3: skipped (out of scope)\n- verdict: ready (2 passed, 1 out of scope)"
need_case("with need {G1, G3} accepts G2 skipped and the scoped verdict", S_G2, {"G1", "G3"}, True)
need_case("with need {G1, G3} fails G3 skipped", S_G3, {"G1", "G3"}, False, ["lane 'G3' is skipped"])
need_case("with need fails a FAIL row outside need", S_G2.replace("G2: skipped (out of scope)", "G2: FAIL (exit 1)"), {"G1", "G3"},
          False, ["lane 'G2' is FAIL"])
need_case("with need passes a full block", "- G1: pass (a)\n- G2: pass (b)\n- G3: pass (c)\n- verdict: ready (3 passed)", {"G1"}, True)
need_case("with no need fails a scoped block (REQ-V265-04: main keeps today's verdicts)", S_G2, None, False, ["G2", "verdict"])

# a story repo: integ cut at B0 under a three-row table with a Runs on column; the task head SH edits docs/a.md, SN then
# narrows G2's globs at the head; integ moves on to B1 (src/x.py, outside the task's diff) and B2 (G3 widened to docs/**);
# SO is an orphan head with no merge base
S_TABLE = ("| # | Gate | Command | Runs on |\n|---|---|---|---|\n| G1 | Lint | `true` | |\n| G2 | Docs | `true` | `docs/**` |\n"
           "| G3 | Code | `true` | `src/**` |\n")


def scoped_repo():
    t = Path(tempfile.mkdtemp(dir=TMP.name)) / "story"
    git_(TMP.name, "init", "-q", "-b", "integ", str(t))
    rules = t / ".specs/steering/spec-rules.md"

    def commit(path, text, msg):
        (t / path).parent.mkdir(parents=True, exist_ok=True)
        (t / path).write_text(text)
        git_(t, "add", "-A")
        git_(t, "commit", "-q", "-m", msg)
        return git_(t, "rev-parse", "HEAD")
    b0 = commit(rules, S_TABLE, "base")
    git_(t, "checkout", "-q", "-b", "task")
    sh = commit("docs/a.md", "a\n", "docs")
    sn = commit(rules, S_TABLE.replace("`docs/**`", "`docs/api/**`"), "narrow G2")
    git_(t, "checkout", "-q", "integ")
    b1 = commit("src/x.py", "x\n", "code on integ")
    b2 = commit(rules, S_TABLE.replace("`src/**` |", "`src/**` `docs/**` |"), "widen G3")
    git_(t, "checkout", "-q", "--orphan", "lone")
    git_(t, "rm", "-rfq", ".")
    so = commit("docs/a.md", "lone\n", "orphan")
    git_(t, "checkout", "-qf", "integ")
    return t, b0, sh, sn, b1, b2, so


try:
    SREPO, SB0, SH, SN, SB1, SB2, SO = scoped_repo()
except Exception as e:  # a broken fixture fails its cases, never the run
    SREPO, SB0 = None, "0" * 40
    SH = SN = SB1 = SB2 = SO = SB0
    print("FAIL the v265 story fixture: %s" % e)
    failed.append("the v265 story fixture")
G_ROWS = "### Gates\n- G1 Lint: pass (a)\n%s\n- commit: abc1234\n- verdict: %s\n"
S_FULL = G_ROWS % ("- G2 Docs: pass (b)\n- G3 Code: pass (c)", "ready (3 passed)")
S_RAN = G_ROWS % ("- G2 Docs: pass (b)\n- G3 Code: skipped (out of scope)\n- scope: 1 changed paths since abc1234; 2 of 3 rows",
                  "ready (2 passed, 1 out of scope)")
S_SKIPPED_G2 = G_ROWS % ("- G2 Docs: skipped (out of scope)\n- G3 Code: pass (c)", "ready (2 passed, 1 out of scope)")


def prov(gates_block, head, base_oid, scoped=True, repo=None, specs=".specs"):
    """(rc, output) of provenance.py on PR 7 in the story repo (or repo, its profile at specs), the fake gh answering its
    view with the body bound to head."""
    repo = repo or SREPO
    d = Path(tempfile.mkdtemp(dir=TMP.name))
    (d / "gh").write_text(FAKE_BAR_GH % sys.executable)
    (d / "gh").chmod(0o755)
    view_ = {"body": bound(body(gates=gates_block), head), "headRefOid": head, "baseRefName": "integ", "baseRefOid": base_oid}
    (d / "spec.json").write_text(json.dumps({"view": [[0, view_, ""]]}))
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PATH="%s:%s" % (d, os.environ["PATH"]), GH_LOG=str(d / "gh.log"),
               GH_SPEC=str(d / "spec.json"), **GENV)
    cmd = [sys.executable, "-I", str(ROOT / "kit/scripts/provenance.py"), "7", "--repo", "o/r", "--specs", str(repo / specs)]
    r = subprocess.run(cmd + (["--scoped"] if scoped else []), cwd=repo, capture_output=True, text=True, env=env, timeout=120)
    return r.returncode, r.stdout + r.stderr


def prov_case(name, gates_block, head, base_oid, rc_want, want, scoped=True, repo=lambda: None):
    def run():
        rc, out = prov(gates_block, head(), base_oid(), scoped, repo())
        if rc != rc_want or any(w not in out for w in want):
            return "want rc %s and %s, got rc %s: %s" % (rc_want, want, rc, out.strip()[-400:])
    case("provenance: " + name, run)


prov_case("--scoped passes a scoped block that ran the base table's scope of merge-base..head", S_RAN, lambda: SH, lambda: SB1, 0,
          ["PASS", "scoped: 2 of 3 rows"])
prov_case("--scoped fails a block that skipped a row the base's globs need", S_SKIPPED_G2, lambda: SH, lambda: SB1, 1,
          ["FAIL", "lane 'G2 Docs' is skipped"])
prov_case("--scoped fails it also when the head's own table narrowed that row's globs (a rules change: every row)", S_SKIPPED_G2, lambda: SN, lambda: SB1, 1,
          ["FAIL", "lane 'G2 Docs' is skipped"])
prov_case("--scoped reads baseRefOid's table: a row the base widened onto the diff is needed", S_RAN, lambda: SH, lambda: SB2, 1,
          ["FAIL", "lane 'G3 Code' is skipped"])
prov_case("--scoped passes a full block", S_FULL, lambda: SH, lambda: SB1, 0, ["PASS"])
prov_case("without --scoped fails a scoped block whose needed rows all passed (REQ-V265-04)", S_RAN, lambda: SH, lambda: SB1, 1,
          ["FAIL", "lane 'G3 Code' is skipped"], scoped=False)
prov_case("--scoped on a head with no merge base with baseRefOid exits 2", S_RAN, lambda: SO, lambda: SB1, 2, ["no merge base"])


# v430 lever 3: into the default branch, a scoped block passes only for a diff that needs no row outside the base's
# gates_docs_rows (REQ-V430-08). Each refused block ran every row its diff's per-row scope needs, so only the docs rule
# refuses it.
D_TABLE = S_TABLE.replace("`docs/**` |", "`docs/**` `.specs/**` |") + "| G4 | Tests | `true` | `tests/**` |\n"


def docs_repo():
    """main lists G1 and G2 (the docs row, which also claims .specs/) in gates_docs_rows; heads off it: docs only, docs and
    code, code only, and one that widens its own list to G3 beside a code change (only its own list would pass it)."""
    t = Path(tempfile.mkdtemp(dir=TMP.name)) / "docs"
    git_(TMP.name, "init", "-q", "-b", "main", str(t))

    def commit(files, msg, start=None):
        if start:
            git_(t, "checkout", "-q", "-b", msg, start)
        for path, text in files.items():
            (t / path).parent.mkdir(parents=True, exist_ok=True)
            (t / path).write_text(text)
        git_(t, "add", "-A")
        git_(t, "commit", "-q", "-m", msg)
        return git_(t, "rev-parse", "HEAD")
    kit = lambda rows: json.dumps({"gates_docs_rows": rows}) + "\n"
    b = commit({".specs/steering/spec-rules.md": D_TABLE, ".specs/spec-kit.json": kit(["G1", "G2"])}, "base")
    heads = [commit(f, n, b) for n, f in (("d", {"docs/a.md": "a\n"}), ("m", {"docs/a.md": "a\n", "src/x.py": "x\n"}),
                                          ("c", {"src/x.py": "x\n"}),
                                          ("w", {".specs/spec-kit.json": kit(["G1", "G2", "G3"]), "src/x.py": "x\n"}))]
    git_(t, "checkout", "-qf", "main")
    return [t, b] + heads


try:
    DREPO, DB, DD, DM, DC, DW = docs_repo()
except Exception as e:  # a broken fixture fails its cases, never the run
    DREPO, DB = None, "0" * 40
    DD = DM = DC = DW = DB
    print("FAIL the v430 docs fixture: %s" % e)
    failed.append("the v430 docs fixture")
SKIP = "skipped (out of scope)"
D_BLOCK = lambda g2, g3, g4, verdict: G_ROWS % ("- G2 Docs: %s\n- G3 Code: %s\n- G4 Tests: %s" % (g2, g3, g4), verdict)
D_DOC = D_BLOCK("pass (b)", SKIP, SKIP, "ready (2 passed, 2 out of scope)")
D_NO_G4 = D_BLOCK("pass (b)", "pass (c)", SKIP, "ready (3 passed, 1 out of scope)")
D_CODE = D_BLOCK(SKIP, "pass (c)", SKIP, "ready (2 passed, 2 out of scope)")
D_FULL = D_BLOCK("pass (b)", "pass (c)", "pass (d)", "ready (4 passed)")
for name, block, head, rc_want, want in (
        ("passes a scoped block when the diff needs only the base's gates_docs_rows", D_DOC, lambda: DD, 0,
         ["PASS", "docs only: 2 of 4 rows"]),
        ("fails a block that ran a docs and code diff's per-row scope (main needs every row then)", D_NO_G4, lambda: DM, 1,
         ["FAIL", "lane 'G4 Tests' is skipped"]),
        ("fails a block that ran a code-only diff's per-row scope", D_CODE, lambda: DC, 1, ["FAIL", "is skipped"]),
        ("reads gates_docs_rows at the base: a head that adds G3 to its own list still needs every row", D_NO_G4,
         lambda: DW, 1, ["FAIL", "lane 'G4 Tests' is skipped"]),
        ("passes a full block on a docs-only diff", D_FULL, lambda: DD, 0, ["PASS"])):
    prov_case("without --scoped " + name, block, head, lambda: DB, rc_want, want, scoped=False, repo=lambda: DREPO)


def subfolder_rules():
    """A profile under app/: a head that edits its Gates table is a rules change (the path from the repo top), so every
    row is needed and a block that skipped G2 and G3 is refused."""
    t = Path(tempfile.mkdtemp(dir=TMP.name)) / "sub"
    git_(TMP.name, "init", "-q", "-b", "integ", str(t))
    rules = t / "app/.specs/steering/spec-rules.md"
    rules.parent.mkdir(parents=True)
    table = ("| # | Gate | Command | Runs on |\n|---|---|---|---|\n| G1 | Lint | `true` | |\n| G2 | Docs | `true` | `app/docs/**` |\n"
             "| G3 | Code | `true` | `app/src/**` |\n| G4 | Specs | `true` | `app/.specs/**` |\n")
    rules.write_text(table)
    git_(t, "add", "-A")
    git_(t, "commit", "-q", "-m", "base")
    base = git_(t, "rev-parse", "HEAD")
    git_(t, "checkout", "-q", "-b", "task")
    rules.write_text(table.replace("| G3 | Code | `true` |", "| G3 | Code | `echo x` |"))
    git_(t, "commit", "-qam", "G3 command")
    head = git_(t, "rev-parse", "HEAD")
    block = G_ROWS % ("- G2 Docs: skipped (out of scope)\n- G3 Code: skipped (out of scope)\n- G4 Specs: pass (d)",
                      "ready (2 passed, 2 out of scope)")
    rc, out = prov(block, head, base, repo=t, specs="app/.specs")
    if rc != 1 or "lane 'G2 Docs' is skipped" not in out or "lane 'G3 Code' is skipped" not in out:
        return "want rc 1 and G2, G3 skipped refused, got rc %s: %s" % (rc, out.strip()[-400:])


case("provenance: --scoped with the profile in a subfolder (app/.specs) sees a Gates table edit as a rules change", subfolder_rules)


def runs_on_edit():
    """ready.py --range: a head whose table differs only in a Runs on cell goes to the human."""
    pr_md = Path(tempfile.mkdtemp(dir=TMP.name)) / "pr.md"
    pr_md.write_text(bound(body(gates=S_FULL), SN))
    r = subprocess.run([sys.executable, "-I", str(ROOT / "kit/scripts/ready.py"), "--specs", str(SREPO / ".specs"), "--range",
                        SB0 + "..." + SN, "--pr", str(pr_md)], cwd=SREPO, capture_output=True, text=True, timeout=120)
    if r.returncode != 1 or "Gates table changed in this change" not in r.stdout + r.stderr:
        return "rc %s: %s" % (r.returncode, (r.stdout + r.stderr).strip()[-400:])


case("ready.py: a Runs on edit at the head goes to the human (gate_rows globs)", runs_on_edit)


def ready_run(gates_block, a, b, *flags):
    """(rc, output) of ready.py --range a...b (no --range when a is None) on the story repo; the body holds gates_block bound to b and a Review that
    ready.py takes (rules: the merge base SB0)."""
    review = ("### Review\n- implementer: claude-sonnet-5-5\n- reviewer: gpt-5-1 (deep)\n- rules: %s\n- rounds: 1\n"
              "| Severity | Location | Evidence | Trigger | Consequence | Fix |\n|---|---|---|---|---|---|\n"
              "| advisory | docs/a.md:1 | | | | follow-up |\n" % SB0[:7])
    pr_md = Path(tempfile.mkdtemp(dir=TMP.name)) / "pr.md"
    pr_md.write_text("Body\n\n" + gates_block.replace("abc1234", b[:7]) + "\n" + review)
    r = subprocess.run([sys.executable, "-I", str(ROOT / "kit/scripts/ready.py"), "--specs", str(SREPO / ".specs"), "--pr", str(pr_md),
                        *(["--range", a + "..." + b] if a else []), *flags], cwd=SREPO, capture_output=True, text=True, timeout=120)
    return r.returncode, r.stdout + r.stderr


def ready_case(name, gates_block, a, b, rc_want, want, *flags):
    def run():
        rc, out = ready_run(gates_block, a(), b(), *flags)
        if rc != rc_want or any(w not in out for w in want):
            return "want rc %s and %s, got rc %s: %s" % (rc_want, want, rc, out.strip()[-400:])
    case("ready.py: " + name, run)


ready_case("--scoped passes a scoped block covering its diff", S_RAN, lambda: SB1, lambda: SH, 0, ["verdict: ready"], "--scoped")
ready_case("--scoped fails a block with a needed row skipped", S_SKIPPED_G2, lambda: SB1, lambda: SH, 1,
           ["lane 'G2 Docs' is skipped"], "--scoped")
ready_case("without --scoped fails the same scoped block (REQ-V265-04)", S_RAN, lambda: SB1, lambda: SH, 1, ["lane 'G3 Code' is skipped"])
ready_case("--scoped needs --range", S_RAN, lambda: None, lambda: SH, 2, ["--scoped needs --range"], "--scoped")
ready_case("--scoped refuses --auto-merge (a scoped block never merges without the bar)", S_RAN, lambda: SB1, lambda: SH, 2,
           ["--scoped needs --range and no --auto-merge"], "--scoped", "--auto-merge")


def need_no_merge_base():
    """The shared helper: no merge base of the base and the head raises, so ready.py --scoped and provenance --scoped fail."""
    rows = [("G1 Lint", "true", ()), ("G2 Docs", "true", ("docs/**",)), ("G3 Code", "true", ("src/**",))]
    try:
        got = ready.scoped_need(SREPO, rows, SB1, SO, ".specs/steering/spec-rules.md")
    except ValueError as e:
        return None if "no merge base" in str(e) else "wrong error: %s" % e
    return "want ValueError, got %s" % got


case("ready.scoped_need: no merge base raises (ready.py --scoped and provenance --scoped fail)", need_no_merge_base)
ready_case("--scoped on a head with no merge base fails (the range has none: refused before the scope)", S_RAN, lambda: SB1,
           lambda: SO, 2, ["cannot resolve --range"], "--scoped")
ARGV = "    print('provenance argv: %r' % sys.argv[1:])\n    " + PASS + "    sys.exit(0)\n"


def bar_scoped():
    rc, out, calls, _ = run_bar(kit=fake_kit(ARGV))
    if rc != 0 or "provenance argv:" not in out or "'--scoped'" not in out:
        return "rc %s: %s" % (rc, out.strip()[-400:])


def bar_main_first():
    rc, out, calls, _ = run_bar(kit=fake_kit(ARGV), reads=[[0, pr(base="main"), ""]])
    if rc != 1 or writes(calls) or "default branch" not in out or "provenance argv:" in out:
        return "rc %s, writes %s: %s" % (rc, writes(calls), out.strip()[-400:])


case("bar: provenance runs with --scoped (REQ-V265-05)", bar_scoped)
case("bar: a PR into the default branch is refused before provenance runs (REQ-V265-04)", bar_main_first)
expect("REQ-V265-09: a scoped gates verdict line in a Review block is a gates verdict line, not a second VERDICT",
       body(review=REVIEW + "- verdict: ready (2 passed, 3 out of scope)\n"))

print("merge_bar_test: %d failed" % len(failed) if failed else "merge_bar_test: all passed", flush=True)
TMP.cleanup()
sys.exit(1 if failed else 0)
