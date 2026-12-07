#!/usr/bin/env python3
"""Check a PR body before the merge: the summary-first parts, no placeholder, evidence, and a clean Review at the head.
Python 3.8+, stdlib and the gh CLI.

Usage: python3 .specs/kit/scripts/pr_body.py check [FILE | - | --pr N --repo OWNER/NAME]
       FILE, else stdin; --pr reads the body and the head with one REST read (gh api repos/OWNER/NAME/pulls/N).

Scopes. One `<!-- pr_body:fill -->` / `<!-- /pr_body:fill -->` pair, each a whole line outside fences, splits the body into
the base (the author's text) and the region (the Gates block and the review). With no marker the whole body is both. Any
other marker count, or a `### Gates` or `### Review` line in the base of a pair, is `part: fill markers unpaired` and
nothing else is read. HTML comments and fenced code count for nothing, as in ready.visible.
The base:
  part         "In one line", "For you" or "For users", a before and after table, "See it in action", "Not in this PR".
               A label is bold or a heading at 0 to 3 spaces, optionally in a list item, any case; it needs text after it
               on its line or on a later line before the next label or heading. `...`, `…` and `n/a` are no text.
  placeholder  `(filling)`, TBD, TODO, "comes with task N", or a `<...>` holding a space and no `=` whose first word is no
               HTML tag; inline code is not read.
  evidence     an Evidence heading or bold label with text, or an image or link in "See it in action". A line saying
               "Evidence block" or "Evidence section" with no Evidence heading fails on its line.
The Review scope, `### Review` to the closing marker or the end of the body: one `### Review` line; one `VERDICT: CLEAN`
line; no heading, list item or bold lead starting with BLOCKER or BLOCKERS unless it says only none or 0 (a heading: its
section, up to the next heading of the same or a higher level, is that one line); no table row whose first cell is
blocker or blockers; no list item or table row naming a must-fix item; one `- gates at <sha>: rc 0 (run by <who>)` line
whose sha and the Gates block's `- commit:` are a prefix of each other. Given the head (--pr, or check(body, head)), the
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
LABEL = re.compile(r" {0,3}(?:[-*+]\s+)?(?:\*\*|#{1,6}\s+)(in one line|for you|for users|see it in action|not in this pr)", re.I)
PARTS = (("In one line", "in one line"), ("For you", "for you", "for users"), ("See it in action", "see it in action"),
         ("Not in this PR", "not in this pr"))
EVIDENCE = re.compile(r" {0,3}(?:#{2,4}\s+|(?:[-*+]\s+)?\*\*)Evidence\b", re.I)
WORDS = re.compile(r"(?i:\(filling\)|comes with task \d+)|\bTBD\b|\bTODO\b")
TAGS = {"details", "summary", "img", "a", "br", "sub", "sup", "kbd"}
SEP = re.compile(r"\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?")
CODE = re.compile(r"(`+).+?\1")
NONE = re.compile(r"\W*(?:none|0)\W*", re.I)
VERDICT = re.compile(r"\W*VERDICT\W*:\W*(CLEAN|BLOCKED)\b", re.I)
GATES_LINE = re.compile(r"- gates at ([0-9a-f]{7,40}): rc (\d+) \(run by [^)]+\)")


def lines(text):
    """[(line number, line)] as ready.visible reads the body, numbered from the raw text: HTML comments blanked (newlines
    kept), fenced lines dropped, and a fill marker on its own line outside a fence turned into "\\0open" or "\\0close"."""
    def blank(m):
        s, e = m.start(), m.end()
        end = text.find("\n", e)
        own = not text[text.rfind("\n", 0, s) + 1:s].strip() and not text[e:end if end >= 0 else len(text)].strip()
        return MARKS[m.group()] if own and m.group() in MARKS else "\n" * m.group().count("\n")
    out, fence = [], None
    # fence rules copied from ready.visible, which keeps no line numbers: keep the two in step
    for n, line in enumerate(re.sub(r"<!--.*?(?:-->|\Z)", blank, text, flags=re.S).splitlines(), 1):
        m = re.match(r"\s*(`{3,}|~{3,})(.*)", line)
        if fence:
            fence = None if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not m.group(2).strip() else fence
        elif m and re.match(" {0,3}[`~]", line) and not (m.group(1)[0] == "`" and "`" in m.group(2)):
            fence = m.group(1)
        else:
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
    stray = [n for n, l in base if l.strip() in ("### Gates", "### Review")]
    if stray:
        return None, None, "a ### Gates or ### Review line at %d is outside the region" % stray[0]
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
    return " " in inner and "=" not in inner and (not words or words[0].lower() not in TAGS)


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


def blocker(scope, i):
    """True when scope[i] is a heading, list item or bold lead starting with BLOCKER(S) that says more than none or 0."""
    l = scope[i][1]
    h = HEADING.match(l)
    lead = h or LEAD.match(l) or re.match(r"\s*(?:\*\*|__)", l)
    m = lead and re.match(r"BLOCKERS?\b(.*)", l[lead.end():].lstrip("*_` "), re.I)
    if not m:
        return False
    said = [m.group(1)] if re.search(r"\w", m.group(1)) else []
    if not h:
        return not (said and NONE.fullmatch(said[0]))
    for _, s in scope[i + 1:]:
        g = HEADING.match(s)
        if g and len(g.group(1)) <= len(h.group(1)):
            break
        said += [s] if s.strip() else []
    return not (len(said) == 1 and NONE.fullmatch(said[0].strip()))


def review_rules(region, head):
    at = [i for i, (_, l) in enumerate(region) if l.strip() == "### Review"]
    if len(at) != 1:
        return ["review: needs exactly one ### Review line, found %d" % len(at)]
    scope, out = region[at[0] + 1:], []
    verdicts = [m.group(1).upper() for _, l in scope for m in [VERDICT.match(l)] if m]
    if len(verdicts) != 1:
        out.append("review: needs exactly one VERDICT: CLEAN or BLOCKED line, found %d" % len(verdicts))
    elif verdicts[0] != "CLEAN":
        out.append("review: VERDICT is %s, not CLEAN" % verdicts[0])
    rows = table_rows(scope)
    for i, (n, l) in enumerate(scope):
        why = ("is a blocker row" if n in rows and gates.split_row(rows[n])[0].strip("_*` ").lower() in ("blocker", "blockers")
               else "names a blocker" if blocker(scope, i)
               else "lists a must-fix item" if (n in rows or LEAD.match(l)) and re.search(r"must[- ]fix", l, re.I) else None)
        if why:
            out.append("review: line %d %s: %s" % (n, why, l.strip()[:80]))
    commits = [x[len("- commit: "):].strip() for b in ready.block("\n".join(l for _, l in region), "Gates") for x in b
               if x.startswith("- commit: ")]
    loose = [(n, l) for n, l in scope if l.startswith("- gates at")]
    sha = None
    if len(loose) != 1:
        out.append("review: needs exactly one `- gates at <sha>: rc <n> (run by <who>)` line, found %d" % len(loose))
    elif not GATES_LINE.match(loose[0][1]):
        out.append("review: line %d is not `- gates at <sha>: rc <n> (run by <who>)`: %s" % (loose[0][0], loose[0][1][:80]))
    else:
        sha, rc = GATES_LINE.match(loose[0][1]).groups()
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
