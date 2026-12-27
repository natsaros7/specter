#!/usr/bin/env python3
"""The inspection manager's tool (v270): a review's depth and brief from the risk label, a re-review scoped to the fix, the
review's gates line filled from the gate file, and a review's advisories. Python 3.8+, stdlib and git.

Usage: python3 .specs/kit/scripts/inspection.py brief --specs DIR --range BASE...HEAD --feature F --out OUT
                                                       [--since PREV --prev FILE]
       python3 .specs/kit/scripts/inspection.py gates-line --review FILE --gates FILE
       Run brief from a trusted copy of the kit at the base: it labels with that copy's tiers.py and fills that copy's
       review-loop prompt, so a change cannot pick its own depth or brief. DIR is the .specs/ of the repo holding the range.

brief labels the range with tiers.classify (the code `tiers.py --range` runs) and prints `depth: deep, adversarial` (the
label's reviewer is deep) or `depth: standard`, then `- why: <tier> (<up to 5 files at that tier>)`, then the files it
wrote into OUT: review.patch (the merge base to HEAD, --no-renames --no-ext-diff --no-textconv) and brief.md (the
Inspector prompt of kit/docs/review-loop.md with the patch, the feature and the base filled, then the depth line). A range
tiers.py refuses exits 2 with its message. With --since PREV --prev FILE (a re-review after a fix round): PREV must be an
ancestor of HEAD and FILE's one `- reviewed at:` must name PREV, else exit 1 with one line and nothing written; fix.patch
holds PREV..HEAD, and brief.md gains a scope part: FILE's open blockers quoted in a fence (they are the old review's, not
this one's), its advisories listed as already recorded, and the ask (closed or open per blocker, the fix diff for new
defects, a defect outside the fix still a blocker with a Fix cell that starts `(outside the fix)`).

gates-line rewrites the review file's one `- gates at <sha>: rc <PENDING or n> (run by <who>)` line to rc 0 when the gate
file's last ### Gates block says `- verdict: ready`, else rc 1, keeping <who>, when the block's one `- commit:` (not
+dirty) and the line's sha are prefixes of each other. Any other case exits 1 and leaves the file as it was; the new file
goes through a temporary file in the same folder and a rename. pr_body.py reads the result; it is not changed.

advisories(text), also for the story follow-up (v270 task 2): the table rows of severity advisory, as `Location:
Evidence; Fix`, and the list items under an `### Advisories` heading, in document order; never Notes, never Blockers.
Exit 0 done, 1 refused, 2 bad input.
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gates  # noqa: E402
import pr_body  # noqa: E402
import tiers  # noqa: E402

USAGE = ("usage: inspection.py brief --specs DIR --range BASE...HEAD --feature F --out OUT [--since PREV --prev FILE]"
         " | gates-line --review FILE --gates FILE")
FEATURE = re.compile(r"[a-z0-9][a-z0-9._-]{0,80}")
RANGE = re.compile(r"[^.\s][^\s]*?\.\.\.?[^.\s][^\s]*")  # tiers.main's own
DIFF = ("diff", "--no-renames", "--no-ext-diff", "--no-textconv")
LINE = re.compile(r"(\s*- gates at ([0-9a-f]{7,40}): rc )(PENDING|\d+)( \(run by [^)]+\)\s*)")
DEEP = 'Depth: deep, adversarial: follow the "On deep: adversarial" section of your card.'
ASK = """1. For each quoted blocker: say `closed` with the evidence (a `path:line` and what changed), or `open` as a blocker row again.
2. Review {fix} for new defects. {review} is context: the rest of the change was reviewed at {prev}.
3. A real defect outside the fix diff is still a blocker; its Fix cell starts `(outside the fix)`."""


class Refused(Exception):
    """exit code, one line."""


def opts(argv, names):
    """{--name: value} for --name value pairs; Refused(2) on an unknown, repeated or valueless argument."""
    out = {}
    for i in range(0, len(argv), 2):
        if argv[i] not in names or argv[i] in out or i + 1 >= len(argv):
            raise Refused(2, USAGE)
        out[argv[i]] = argv[i + 1]
    return out


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True)


def commit(root, rev):
    """The full sha of a commit rev names, or None."""
    r = git(root, "rev-parse", "--verify", "-q", rev + "^{commit}")
    return r.stdout.decode().strip() if r.returncode == 0 else None


def clean(cell):
    return re.sub(r"^[\s*_`]+|[\s*_`]+$", "", cell)


def tables(rows):
    """[(n, {header: index}, cells)] for every table row after a separator, with the header row above it."""
    out, head = [], None
    for k, (n, l) in enumerate(rows):
        lead = pr_body.LEAD.match(l)
        s = l[lead.end():] if lead and not l.lstrip().startswith("|") else l
        if pr_body.is_sep(s.strip()) and k:
            head = {clean(c).lower(): i for i, c in enumerate(gates.split_row(rows[k - 1][1]))}
        elif head is not None and "|" in s:
            out.append((n, head, gates.split_row(s)))
        else:
            head = None
    return out


def advisories(text):
    """The open items a review asks to file: rows of severity advisory, and the list items under `### Advisories`."""
    rows = pr_body.lines(text)
    found = []
    for n, head, cells in tables(rows):
        cell = lambda name: clean(cells[head[name]]) if name in head and head[name] < len(cells) else ""
        if cell("severity").lower() == "advisory":
            found.append((n, cell("location") + (": " + cell("evidence") if cell("evidence") else "") + ("; " + cell("fix") if cell("fix") else "")))
    on = 0
    for k, (n, l) in enumerate(rows):
        lv = pr_body.level(rows, k)
        if lv:
            on = lv if re.fullmatch(r"\s*#{1,6}\s+[\W_]*Advisories[\W_]*", l, re.I) else 0 if lv <= on or not on else on
            continue
        lead = pr_body.LEAD.match(l)
        if on and lead and l[lead.end():].strip():
            found.append((n, l[lead.end():].strip()))
        elif on and found and l.strip() and l[:1].isspace() and found[-1][0] < n:
            found[-1] = (n, found[-1][1] + " " + l.strip())  # a wrapped line continues the item above
    return [t for _, t in sorted(found)]


def open_blockers(text):
    """The lines of a review's open blockers: table rows of severity blocker, and what pr_body.blocker reads as one (a
    heading's section with it)."""
    rows = pr_body.lines(text)
    got = {n: "|" + "|".join(" %s " % c for c in cells) + "|" for n, head, cells in tables(rows)
           if "severity" in head and clean(cells[head["severity"]]).lower() == "blocker"}
    for k, (n, l) in enumerate(rows):
        if not pr_body.blocker(rows, k):
            continue
        got[n], lv = l, pr_body.level(rows, k)
        if lv:  # a heading: its section, as pr_body.blocker read it (an ATX heading's next line, a setext one's after the rule)
            for j in range(k + (1 if pr_body.HEADING.match(l) else 2), len(rows)):
                if 0 < pr_body.level(rows, j) <= lv:
                    break
                if rows[j][1].strip():
                    got[rows[j][0]] = rows[j][1]
    return [got[n] for n in sorted(got)]


def fenced(lines):
    """lines inside a fence longer than any backtick run they hold, so none can close it."""
    ticks = "`" * max([4] + [len(m) + 1 for l in lines for m in re.findall(r"`+", l)])
    return [ticks + "text"] + lines + [ticks]


def prompt(path, feature, base):
    """The Inspector prompt of the trusted kit's review-loop.md, filled."""
    doc = (HERE.parent / "docs" / "review-loop.md").read_text()
    m = re.search(r"^## Inspector prompt.*?^```text\n(.*?)^```", doc, re.M | re.S)
    if not m:
        raise Refused(2, "kit/docs/review-loop.md holds no Inspector prompt block")
    return (m.group(1).replace("<patch file>", str(path)).replace("<.specs/features/<feature>/>", ".specs/features/%s/" % feature)
            .replace("<feature>", feature).replace("<base>", base))


def brief(argv):
    o = opts(argv, ("--specs", "--range", "--feature", "--out", "--since", "--prev"))
    if not {"--specs", "--range", "--feature", "--out"} <= set(o) or ("--since" in o) != ("--prev" in o):
        raise Refused(2, USAGE)
    if not FEATURE.fullmatch(o["--feature"]) or not RANGE.fullmatch(o["--range"]):
        raise Refused(2, "--feature must be a feature folder name and --range BASE...HEAD; " + USAGE)
    specs = Path(o["--specs"]).resolve()
    root, out = specs.parent, Path(o["--out"])
    try:
        c = tiers.classify(root, (specs / "steering" / "autonomy.md").relative_to(root).as_posix(), o["--range"], specs)
    except ValueError as e:
        raise Refused(2, "tiers: " + str(e))
    base, head = c["base"], c["head"]
    prev = None
    if "--since" in o:
        since = commit(root, o["--since"])
        if not since or git(root, "merge-base", "--is-ancestor", since, head).returncode:
            raise Refused(1, "--since %s is not an ancestor of %s" % (o["--since"], head[:12]))
        try:
            prev = Path(o["--prev"]).read_text(errors="replace")
        except OSError as e:
            raise Refused(2, "--prev: %s" % e)
        said = re.findall(r"^- reviewed at: *([0-9a-f]{7,40})\s*$", prev, re.M)
        if len(said) != 1 or commit(root, said[0]) != since:
            raise Refused(1, "--prev %s: its - reviewed at: is not %s (found %s)" % (o["--prev"], since[:12], ", ".join(said) or "none"))
    patches = [("review.patch", base)] + ([("fix.patch", since)] if prev is not None else [])
    diffs = {}
    for name, a in patches:
        r = git(root, *DIFF, a, head)
        if r.returncode:
            raise Refused(2, "git diff %s..%s: %s" % (a[:12], head[:12], r.stderr.decode(errors="replace").strip()))
        diffs[name] = r.stdout
    text = prompt(out.resolve() / "review.patch", o["--feature"], base).rstrip("\n").split("\n")
    text += ["", DEEP if c["reviewer"] == "deep" else "Depth: standard"]
    if prev is not None:
        blockers, recorded = open_blockers(prev), advisories(prev)
        text += ["", "Scope: a re-review after a fix round. The change was reviewed at %s; %s holds what changed since." % (since, out.resolve() / "fix.patch"),
                 "", "The open blockers of that review, quoted (its findings, not yours):" if blockers else "That review left no open blocker."]
        text += fenced(blockers) if blockers else []
        text += ["", "Already recorded advisories (do not repeat them):"] + ["- " + a for a in recorded] if recorded else []
        text += ["", ASK.format(fix=out.resolve() / "fix.patch", review=out.resolve() / "review.patch", prev=since)]
    out.mkdir(parents=True, exist_ok=True)  # after every refusal: a refused brief writes nothing
    for name, data in diffs.items():
        (out / name).write_bytes(data)
    (out / "brief.md").write_text("\n".join(text) + "\n")
    print("depth: deep, adversarial" if c["reviewer"] == "deep" else "depth: standard")
    print("- why: %s (%s)" % (c["tier"], ", ".join(c["top"][:5]) or "no files"))
    for name in list(diffs) + ["brief.md"]:
        print("- wrote: %s" % (out / name))
    return 0


def gates_line(argv):
    o = opts(argv, ("--review", "--gates"))
    if set(o) != {"--review", "--gates"}:
        raise Refused(2, USAGE)
    path = Path(o["--review"])
    try:
        text, gate = path.read_text(), Path(o["--gates"]).read_text()
    except (OSError, UnicodeDecodeError) as e:
        raise Refused(2, str(e))
    found = pr_body.gates_lines(pr_body.lines(text))  # the lines the bar reads: none in a fence or a comment
    raw = text.split("\n")
    m = len(found) == 1 and LINE.fullmatch(raw[found[0][0] - 1])
    if not m:
        raise Refused(1, "%s holds %d gates lines, not one `- gates at <sha>: rc <PENDING or n> (run by <who>)`" % (path, len(found)))
    g = gate.replace("\r\n", "\n").split("\n")
    start = max((i for i, l in enumerate(g) if l.strip() == "### Gates"), default=None)
    end = next((j for j in range(start + 1, len(g)) if g[j].startswith("- verdict:")), None) if start is not None else None
    if end is None:
        raise Refused(1, "%s has no ### Gates block through a - verdict: line" % o["--gates"])
    block = g[start:end + 1]
    commits = [l[len("- commit: "):].strip() for l in block if l.startswith("- commit: ")]
    sha = m.group(2)
    if len(commits) != 1 or not re.fullmatch(r"[0-9a-f]{7,40}", commits[0]) or not (sha.startswith(commits[0]) or commits[0].startswith(sha)):
        raise Refused(1, "the gate block's - commit: %s does not match the review's gates line at %s" % (", ".join(commits) or "(none)", sha[:12]))
    rc = "0" if block[-1].startswith("- verdict: ready") else "1"
    raw[found[0][0] - 1] = m.group(1) + rc + m.group(4)
    fd, tmp = tempfile.mkstemp(dir=str(path.resolve().parent), prefix=".gates-line-")
    try:
        with os.fdopen(fd, "w") as f:
            f.write("\n".join(raw))
        os.replace(tmp, str(path))
    except BaseException:
        os.unlink(tmp)
        raise
    print("gates-line: rc %s at %s (%s)" % (rc, sha[:12], path))
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    modes = {"brief": brief, "gates-line": gates_line}
    try:
        if not argv or argv[0] not in modes:
            raise Refused(2, USAGE)
        return modes[argv[0]](argv[1:])
    except Refused as e:
        print("inspection: " + e.args[1], file=sys.stderr)
        return e.args[0]


if __name__ == "__main__":
    sys.exit(main())
