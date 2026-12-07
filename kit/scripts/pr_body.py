#!/usr/bin/env python3
"""Check a PR body before the merge: the summary-first parts, no placeholder, evidence, and a clean Review at the head.
Python 3.8+, stdlib and the gh CLI.

Usage: python3 .specs/kit/scripts/pr_body.py check [FILE | - | --pr N --repo OWNER/NAME]
       FILE, else stdin; --pr reads the body and the head with one REST read (gh api repos/OWNER/NAME/pulls/N).

Scopes. One `<!-- pr_body:fill -->` / `<!-- /pr_body:fill -->` pair, each a whole line outside fences, splits the body into
the base (the author's text) and the region (the Gates block and the review). With no marker the whole body is both. Any
other marker count, or a `### Gates` line or a Review heading in the base of a pair, is `part: fill markers unpaired` and
nothing else is read. HTML comments and fenced code count for nothing, as in ready.visible.
The base:
  part         "In one line", "For you" or "For users", a before and after table, "See it in action", "Not in this PR".
               A label is bold or a heading at 0 to 3 spaces, optionally in a list item, any case; it needs text after it
               on its line or on a later line before the next label or heading. `...`, `…` and `n/a` are no text.
  placeholder  `(filling)`, TBD, TODO, "comes with task N", or a `<...>` whose text starts with a letter, holds a space
               and no `=`, does not end in `/` and whose first word is no HTML tag; inline code is not read.
  evidence     an Evidence heading or bold label with text, or an image or link in "See it in action". A line saying
               "Evidence block" or "Evidence section" with no Evidence heading fails on its line.
The Review scope, `### Review` to the closing marker or the end of the body: one `### Review` line; one `VERDICT: CLEAN`
line and no other verdict line; no heading (ATX or setext), list item or bold lead starting with BLOCKER or BLOCKERS,
behind any markup, a [tag] or a checkbox, unless it says only none or 0 (a heading: its section, up to the next heading
of the same or a higher level, is that one line); no table row whose first cell is blocker or blockers; no list item or
table row naming a must-fix item; one `- gates at <sha>: rc 0 (run by <who>)` line, nothing after it and no other gates
line in any bullet form, whose sha and the Gates block's `- commit:` are a prefix of each other. Given the head (--pr, or check(body, head)), the
Gates commit, the gates line's sha and `- reviewed at:` must each be a 7 to 40 hex prefix of it.
The body is untrusted: it is parsed, never run. One `pr_body: <rule>: <detail>` line per finding.
Exit 0 clean, 1 a finding, 2 bad input or a gh failure.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # an installed kit must stay free of __pycache__ (guarded path)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gates  # noqa: E402
import provenance  # noqa: E402
import ready  # noqa: E402
import tiers  # noqa: E402

MARKS = {"<!-- pr_body:fill -->": "\0open", "<!-- /pr_body:fill -->": "\0close"}
LEAD = re.compile(r"\s*(?:(?:[-*+>]|\d+[.)])\s*)+")  # ready.check_review's list and quote lead
HEADING = re.compile(r" {0,3}(#{1,6})(?:\s|$)")
LABEL = re.compile(r" {0,3}(?:[-*+]\s+)?(?:\*\*|__|#{1,6}\s+)(in one line|for you|for users|see it in action|not in this pr)", re.I)
PARTS = (("In one line", "in one line"), ("For you", "for you", "for users"), ("See it in action", "see it in action"),
         ("Not in this PR", "not in this pr"))
EVIDENCE = re.compile(r" {0,3}(?:#{2,4}\s+|(?:[-*+]\s+)?\*\*)Evidence\b", re.I)
WORDS = re.compile(r"(?i:\(filling\)|comes with task \d+)|\bTBD\b|\bTODO\b")
TAGS = {"details", "summary", "img", "a", "br", "sub", "sup", "kbd"}
SEP = re.compile(r"\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?")
CODE = re.compile(r"(`+).+?\1")
NONE = re.compile(r"\W*(?:none|0)\W*", re.I)
VERDICT = re.compile(r"\W*VERDICT\W*:\W*(CLEAN|BLOCKED)\b", re.I)
ANY_VERDICT = re.compile(r"\W*VERDICT\b[\W_]*(?::|(?:CLEAN|BLOCKED)\b)", re.I)  # a colon (any value), or CLEAN or BLOCKED
GATES_LINE = re.compile(r"- gates at ([0-9a-f]{7,40}): rc (\d+) \(run by [^)]+\)\s*")
COMMENT = re.compile(r"<!--(?:-?>|.*?-->)")  # <!--> and <!---> close where they open (CommonMark)
SETEXT = re.compile(r" {0,3}(=+|-+)\s*")


def lines(text):
    """[(line number, line)] of the text a reader sees, in document order: lines split on \\n only (CR LF and CR read as
    \\n); a fence first, and nothing inside it is a comment; outside one, a `<!--` at 0 to 3 spaces opens a comment that
    ends on the first line holding `-->`, a comment closed on its line is blanked, and any other `<!--` is text. Fenced
    and commented lines are dropped; a fill marker on its own line becomes "\\0open" or "\\0close" (a NUL in the body
    reads as U+FFFD, as a browser shows it, so the body cannot forge one)."""
    # fence rules as in ready.visible; comments differ from it on purpose (ready.py stays unchanged)
    # shortcut: a mid-line `<!--` that spans lines is read as text, though GitHub hides it inside a paragraph; upgrade to
    # paragraph tracking when a real body is refused or passed because of it
    out, fence, comment = [], None, False
    for n, line in enumerate(text.replace("\0", "\ufffd").replace("\r\n", "\n").replace("\r", "\n").split("\n"), 1):
        m = re.match(r"\s*(`{3,}|~{3,})(.*)", line)
        if comment:
            comment = "-->" not in line
            rest = "" if comment else line.split("-->", 1)[1]
            if rest.strip():
                out.append((n, rest))
        elif fence:
            fence = None if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not m.group(2).strip() else fence
        elif line.strip() in MARKS:
            out.append((n, MARKS[line.strip()]))
        elif m and re.match(" {0,3}[`~]", line) and not (m.group(1)[0] == "`" and "`" in m.group(2)):
            fence = m.group(1)
        else:
            masked = CODE.sub(lambda c: "\1" * len(c.group()), line)  # a `<!--` in a code span is text
            comment = bool(re.match(r" {0,3}<!--", line)) and not COMMENT.match(line.lstrip(" "))  # an HTML block reads no code span
            for c in reversed(list(COMMENT.finditer(masked)) if not comment else []):
                line = line[:c.start()] + line[c.end():]
            if not comment:
                out.append((n, line))
    return out


def split(rows):
    """(base, region, None), or (None, None, why) when the markers are not absent or one ordered pair."""
    at = [i for i, (_, l) in enumerate(rows) if l in MARKS.values()]
    if not at:
        return rows, rows, None
    if [rows[i][1] for i in at] != ["\0open", "\0close"]:
        return None, None, "%d marker line(s), not one opening then one closing" % len(at)
    a, b = at
    base = rows[:a] + rows[b:]  # the closing marker stays as a stop: a label's text never runs across the cut
    stray = [n for n, l in base if l.strip() == "### Gates" or re.match(r" {0,3}#{1,6}\s+[\W_]*Review[\W_]*(?:\(.*\))?\s*$", l, re.I)]
    if stray:
        return None, None, "a ### Gates or Review heading at line %d is outside the region" % stray[0]
    return base, rows[a + 1:b], None


def has_text(s):
    return s.strip().strip("*_`: ").strip().lower() not in ("", "...", "…", "n/a")


def after(rows, i, rest):
    """The text lines of a label at rows[i]: the rest of its line, then lines up to the next label, heading or the cut."""
    out = [rest] if has_text(rest) else []
    for _, l in rows[i + 1:]:
        if HEADING.match(l) or LABEL.match(l) or l in MARKS.values():
            break
        if has_text(l):
            out.append(l)
    return out


def labelled(rows, keys):
    """[text lines] of every occurrence of a label in keys."""
    return [after(rows, i, l[m.end():]) for i, (_, l) in enumerate(rows) for m in [LABEL.match(l)] if m and m.group(1).lower() in keys]


def is_sep(line):
    return "|" in line and bool(SEP.fullmatch(line.strip()))


def table(base):
    """None for a before (or today) and after table with a body row; else "missing" or "is empty"."""
    found = False
    for k in range(len(base) - 1):
        cells = gates.split_row(base[k][1]) if "|" in base[k][1] else []
        b = [j for j, c in enumerate(cells) if re.search(r"\b(?:before|today)\b", c, re.I)]
        a = [j for j, c in enumerate(cells) if re.search(r"\bafter\b", c, re.I)]
        if any(x != y for x in b for y in a) and is_sep(base[k + 1][1]):
            found = True
            if k + 2 < len(base) and "|" in base[k + 2][1] and base[k + 2][1].strip("| \t"):
                return None
    return "is empty" if found else "missing"


def base_rules(base):
    out = []
    for name, *keys in PARTS:
        seen = labelled(base, keys)
        if not seen or not any(seen):
            out.append("part: %s %s" % (name, "is empty" if seen else "missing"))
    why = table(base)
    if why:
        out.append("part: before and after table " + why)
    for n, l in base:
        l = CODE.sub("", l)
        m = WORDS.search(l) or next((p for p in tiers.PLACEHOLDER.finditer(l) if template(p.group()[1:-1])), None)
        if m:
            out.append("placeholder: line %d: %s" % (n, m.group()))
    heads = [(n, after(base, i, l[m.end():])) for i, (n, l) in enumerate(base) for m in [EVIDENCE.match(l)] if m]
    link = any(re.search(r"!\[|\]\(|https://", x) for t in labelled(base, ("see it in action",)) for x in t)
    if not link and not any(t for _, t in heads):
        out.append("evidence: " + ("the Evidence heading at line %d is empty" % heads[0][0] if heads
                                   else "no Evidence section with text and no image or link in See it in action"))
    if not heads:
        out += ["evidence: line %d cites an Evidence block or section, but there is no Evidence heading" % n
                for n, l in base if re.search(r"\bEvidence (?:block|section)", CODE.sub("", l), re.I)]
    return out


def template(inner):
    """True for the inside of a <...> that is a template placeholder: a space, no `=`, and not an HTML tag."""
    words = inner.lstrip("/").split()
    # a space at either end is prose (x < 5 and y > 3); a trailing / closes a tag (<hr />)
    return " " in inner.strip() and "=" not in inner and inner.strip()[:1].isalpha() and not inner.endswith("/") and \
        (not words or words[0].lower() not in TAGS)


def table_rows(scope):
    """{line number: row} for every line of a table block after its separator row; list and quote leads dropped."""
    rows, on = {}, False
    for n, l in scope:
        m = LEAD.match(l)
        s = l[m.end():] if m else l
        if on and "|" in s:
            rows[n] = s
        else:
            on = is_sep(s)
    return rows


def level(rows, i):
    """The heading level of rows[i]: ATX, or setext (1 for =, 2 for -) when the next line underlines it; 0 for none."""
    h = HEADING.match(rows[i][1])
    u = i + 1 < len(rows) and rows[i][1].strip() and SETEXT.fullmatch(rows[i + 1][1])
    return len(h.group(1)) if h else (1 if u.group(1)[0] == "=" else 2) if u else 0


def blocker(scope, i):
    """True when scope[i] is a heading, list item or bold lead starting with BLOCKER(S), behind any markup, a [tag] or a
    checkbox, that says more than none or 0. Only a heading at the line start owns a section; a quoted or listed one is
    read by its line alone."""
    l, lv = scope[i][1], level(scope, i)
    h = HEADING.match(l)
    lead = h or LEAD.match(l) or re.match(r"\s*(?:\*\*|__)", l) or (re.match(r"\s*", l) if lv else None)
    m = lead and re.match(r"(?:[\W_]|\[[ xX]\])*BLOCKERS?\b(.*)", l[lead.end():], re.I)
    if not m:
        return False
    said = [m.group(1)] if re.search(r"\w", m.group(1)) else []
    if not lv:
        return not (said and NONE.fullmatch(said[0]))
    for j in range(i + (1 if h else 2), len(scope)):
        if 0 < level(scope, j) <= lv:
            break
        said += [scope[j][1]] if scope[j][1].strip() else []
    return not (len(said) == 1 and NONE.fullmatch(said[0].strip()))


def review_rules(region, head):
    at = [i for i, (_, l) in enumerate(region) if l.strip() == "### Review"]
    if len(at) != 1:
        return ["review: needs exactly one ### Review line, found %d" % len(at)]
    scope, out = region[at[0] + 1:], []
    verdicts = [l for _, l in scope if ANY_VERDICT.match(l) and not re.fullmatch(r"- verdict: ready \(\d+ passed\)", l)]  # gates.py's line
    if len(verdicts) != 1:
        out.append("review: needs exactly one VERDICT: CLEAN or BLOCKED line, found %d" % len(verdicts))
    else:
        v = VERDICT.match(verdicts[0])
        if not v or v.group(1).upper() != "CLEAN":
            out.append("review: VERDICT is %s, not CLEAN" % (v.group(1).upper() if v else "'%s'" % verdicts[0].strip()[:40]))
    rows = table_rows(scope)
    for i, (n, l) in enumerate(scope):
        why = ("is a blocker row" if n in rows and re.sub(r"[\W_]", "", gates.split_row(rows[n])[0]).lower() in ("blocker", "blockers")
               else "names a blocker" if blocker(scope, i)
               else "lists a must-fix item" if (n in rows or LEAD.match(l)) and re.search(r"must[- ]fix", l, re.I) else None)
        if why:
            out.append("review: line %d %s: %s" % (n, why, l.strip()[:80]))
    commits = [x[len("- commit: "):].strip() for b in ready.block("\n".join(l for _, l in region), "Gates") for x in b
               if x.startswith("- commit: ")]
    loose = [(n, l) for n, l in scope if LEAD.match(l) and re.match(r"[\W_]*gates at\s+[0-9a-f]{7}", l[LEAD.match(l).end():], re.I)]
    sha = None
    if len(loose) != 1:
        out.append("review: needs exactly one `- gates at <sha>: rc <n> (run by <who>)` line, found %d" % len(loose))
    elif not GATES_LINE.fullmatch(loose[0][1]):
        out.append("review: line %d is not `- gates at <sha>: rc <n> (run by <who>)`: %s" % (loose[0][0], loose[0][1][:80]))
    else:
        sha, rc = GATES_LINE.fullmatch(loose[0][1]).groups()
        if rc != "0":
            out.append("review: gates line rc %s, not 0" % rc)
        if len(commits) != 1:
            out.append("review: needs one ### Gates `- commit:` to tie the gates line to, found %d" % len(commits))
        elif not (commits[0].startswith(sha) or sha.startswith(commits[0])):
            out.append("review: gates line sha %s does not agree with the Gates commit %s" % (sha, commits[0]))
    if head:
        rev = [m.group(1) for _, l in scope for m in [re.match(r"- reviewed at: *(\S*)", l)] if m]
        for what, v in (("Gates commit", commits), ("gates line sha", [sha] if sha else []), ("reviewed at", rev)):
            if len(v) == 1 and not (re.fullmatch(r"[0-9a-f]{7,40}", v[0]) and head.startswith(v[0])):
                out.append("review: %s %s is not a prefix of the head %s" % (what, v[0], head[:12]))
            elif len(v) != 1 and what != "gates line sha":  # a missing gates line is reported above
                out.append("review: needs one %s line to match the head, found %d" % (what, len(v)))
    return out


def check(body, head=None):
    """["<rule>: <detail>"] for a PR body; head (a full sha) also binds the Gates, gates line and reviewed-at shas to it."""
    base, region, why = split(lines(body))
    if why:
        return ["part: fill markers unpaired (%s)" % why]
    return base_rules(base) + review_rules(region, head)


def read(a):
    """(body, head or None) from --pr, FILE or stdin; ValueError, OSError or provenance.Fail on bad input."""
    if a.pr is None:
        return (sys.stdin.buffer.read() if a.file in (None, "-") else Path(a.file).read_bytes()).decode("utf-8"), None
    _, out = provenance.run(["gh", "api", "repos/%s/pulls/%d" % (a.repo, a.pr)])
    v = json.loads(out)
    if not isinstance(v.get("body") or "", str) or not re.fullmatch(r"[0-9a-f]{40}", str(v["head"]["sha"])):
        raise ValueError("unexpected gh output: no body or head sha")
    return v["body"] or "", v["head"]["sha"]


def main(argv=None):
    p = argparse.ArgumentParser(prog="pr_body.py", description="Check a PR body's parts, evidence and Review block.")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="check a body from FILE, stdin (-) or a PR")
    c.add_argument("file", nargs="?")
    c.add_argument("--pr", type=int)
    c.add_argument("--repo")
    a = p.parse_args(argv)
    if a.pr is not None and (a.file or a.pr <= 0 or not provenance.REPO.fullmatch(a.repo or "")) or a.pr is None and a.repo:
        c.error("give FILE, -, or --pr N (positive) with --repo OWNER/NAME")
    try:
        body, head = read(a)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, provenance.Fail) as e:  # UnicodeDecodeError is a ValueError
        print("pr_body: cannot read the body: %s" % e, file=sys.stderr)
        return 2
    found = check(body, head)
    print("\n".join("pr_body: " + f for f in found) or "pr_body: clean")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
