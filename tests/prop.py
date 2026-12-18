"""Seeded property tests (v110 REQ-V110-17, -18). Stdlib only. PROP_SEED=<n> replays a run; unset, a random seed is drawn and printed.
Properties 1-7 and 9 of .specs/features/v110-quality/design.md (8 and 10 land with task 16); 11 is v265 task 6 (#681). Exit 1 if any fails."""
import contextlib
import io
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "kit/scripts"), str(ROOT / "orchestrator")]
import core, escalation, gatebox, gates, install, review, scan_text, spec_lint, task  # noqa: E401

SEED = int(os.environ.get("PROP_SEED") or random.randrange(2**32))
failed = []
print(f"prop: PROP_SEED={SEED}", flush=True)
TMP = tempfile.TemporaryDirectory()  # one scratch dir for the whole run


def check(name, gen, prop, n=300):
    """Draw n cases from gen(rng); prop(case) must return not-False and raise nothing. Every check replays from the same seed."""
    rng = random.Random(SEED)
    for i in range(n):
        case = None
        try:
            case = gen(rng)
            ok = prop(case) is not False
            err = "returned False"
        except Exception as e:  # noqa: BLE001 a property that raises is a failed property
            ok, err = False, f"{type(e).__name__}: {e}"
        if not ok:
            print(f"FAIL {name}: PROP_SEED={SEED} case {i}: {err}\n  case = {case!r}"[:3000])
            failed.append(name)
            return
    print(f"ok   {name} ({n} cases)")


def text(r, pool, hi=40):
    return "".join(r.choice(pool) for _ in range(r.randrange(hi)))


# what the parsers care about: pipes, backticks, line ends, bidi and zero-width, fullwidth forms, markdown shapes
ALPHA = ["|", "`", "\r", "\n", "\r\n", "‮", "​", "＜", "！", "\t", " ", "-", ":", "#", "a", "b", "x", "1", "0", "\\", "<!--", "-->", "\x00"]
BIGINT = 10 ** 400


def junk(r, depth=0):
    """A JSON-able value; huge ints, NaN, negatives, bools, nesting."""
    pick = r.randrange(9 if depth < 3 else 6)
    return [lambda: r.choice([0, 1, -1, 7, BIGINT, -BIGINT, 2 ** 70]),
            lambda: r.choice([0.5, -2.0, float("nan"), float("inf"), 1e308]),
            lambda: r.choice([True, False, None]),
            lambda: text(r, ALPHA, 12), lambda: "Bash", lambda: r.choice(["result", "assistant", "user", "system", "x"]),
            lambda: [junk(r, depth + 1) for _ in range(r.randrange(4))],
            lambda: {r.choice(["type", "usage", "name", "input", "command", "id", "content", "text", "tool_use_id", "is_error"]): junk(r, depth + 1)
                     for _ in range(r.randrange(4))},
            lambda: [{"type": r.choice(["tool_use", "tool_result", "text"]), "name": r.choice(["Bash", "Read", 3]), "id": r.choice(["a", "b", 3]),
                      "tool_use_id": r.choice(["a", "b"]), "is_error": r.choice([True, False, None]),
                      "input": {"command": r.choice(["ls | wc", "a && b", "x", 5, None])},
                      "content": junk(r, depth + 1)} for _ in range(r.randrange(3))]][pick]()


def stdout_lines(r):
    def event():
        usage = {k: junk(r, 2) for k in r.sample(task.USAGE, r.randrange(5))}
        obj = {"type": r.choice(["result", "assistant", "user", "system", "x"]), "usage": r.choice([usage, junk(r, 2)]),
               "total_cost_usd": junk(r, 2), "permission_denials": r.choice([[{"tool_use_id": r.choice(["a", 3, None, []]), "tool_name": junk(r, 2),
                                                                                 "tool_input": junk(r, 2)} for _ in range(r.randrange(4))], junk(r, 2)]),
               "message": {"content": junk(r, 2)}}
        return json.dumps({k: v for k, v in obj.items() if r.random() < .8})
    raw = ["[" * 3000, "{" + '"a":' * 3000, "", "not json", "NaN", "[1,2]", '{"type":"result","total_cost_usd":' + "9" * 400 + "}"]
    return [r.choice([event, lambda: r.choice(raw)])() for _ in range(r.randrange(1, 7))]


def p1(lines):
    Path(TMP.name, "r.stdout").write_text("\n".join(lines) + "\n")
    usage, tools = task.read_stdout(f"{TMP.name}/r")  # must not raise
    assert set(usage) <= {*task.USAGE, "total_cost_usd"} and all(type(v) in (int, float) and v == v and abs(v) != float("inf") for v in usage.values()), usage
    assert usage.get("total_cost_usd", 0) >= 0, usage
    assert {"source", "counts", "bash", "denials", "stream_ok"} <= set(tools) and tools["source"] in ("stream-json", "json", "none"), tools
    assert isinstance(tools["bash"], list) and isinstance(tools["denials"], list) and isinstance(tools["stream_ok"], bool), tools


check("1 read_stdout never raises, returns its schema", stdout_lines, p1)


# 2: install's reversible edits, byte for byte
CTX = install.Ctx(None, [])


def gen2(r):
    plain = ["\r\n", "\n", "a", "b c", " ", "# specter", "<!-- specter:begin", "specter:end -->", "x\r", "\r", "\n", "a", "b c", " ", "\r\n", "z"]
    pool = plain + [install.BEGIN, install.END, install.BEGIN + " stray"]
    if r.random() < .3:  # an empty file or no file is a case of its own
        return r.choice([None, ""]), text(r, ["a", "b c", " ", "\n"], 6) or "body", "*.log"  # a body never holds the markers
    x = text(r, pool if r.random() < .3 else plain, 12)
    if r.random() < .3:  # one well-formed block among the user's text; one in four gets a second (a merge kept both)
        blk = lambda: install.BEGIN + text(r, plain, 4) + install.END
        x = text(r, plain, 5) + blk() + (text(r, plain, 3) + blk() if r.random() < .25 else "") + text(r, plain, 5)
    return x, text(r, ["b", " ", "\n", "z"], 6) or "body", r.choice(["*.log", ".specs/kit.bak-*", "out/"])


def p2(case):
    x, body, line = case
    p = Path(TMP.name, "f")
    b, e = (x.count(install.BEGIN), x.count(install.END)) if x is not None else (0, 0)
    held = b == e == 1 and x.index(install.BEGIN) < x.index(install.END)
    if (b or e) and not held:  # #208: a lone, doubled or reversed marker leaves the file byte for byte, both ways
        p.write_bytes(x.encode())
        with contextlib.redirect_stdout(io.StringIO()) as said:
            skipped = install.put_block(CTX, p, body) is False and install.drop_block(CTX, p) is False
        assert skipped and p.read_bytes() == x.encode(), f"broken markers touched: {x!r}"
        assert said.getvalue().count(f"specter markers are broken ({b} begin, {e} end)") == 2, said.getvalue()
    # block leg: only x with no marker (put_block replaces a well-formed block, by design; a broken one is left above)
    legs = [("block", lambda: install.put_block(CTX, p, body), lambda: install.drop_block(CTX, p), b or e),
            # line leg: skip x that already has the line (ensure_line leaves it alone)
            ("line", lambda: install.ensure_line(CTX, p, line), lambda: install.drop_line(p, line), x is not None and line in x.splitlines())]
    for name, add, drop, skip in legs:
        if skip:
            continue
        p.unlink(missing_ok=True)
        if x is not None:
            p.write_bytes(x.encode())
        add()
        drop()
        got = p.read_bytes().decode() if p.exists() else None
        assert got == x, f"{name} leg: {x!r} -> {got!r}"
    if held:  # put replaces, drop removes, either way
        rd = lambda: p.read_bytes().decode() if p.exists() else None
        p.write_bytes(x.encode())
        install.drop_block(CTX, p)
        want = rd()
        p.write_bytes(x.encode())
        install.put_block(CTX, p, body)
        once = rd()
        install.put_block(CTX, p, body)
        assert rd() == once, f"put_block not idempotent on {x!r}"
        assert once.count(install.BEGIN) == 1 and all(w in once for w in body.split()), f"put_block lost the body or kept two blocks: {once!r}"
        install.drop_block(CTX, p)
        assert rd() == want, f"drop(put(x)) != drop(x): {x!r}"


check("2 drop_block(put_block(x)) == x, drop_line(ensure_line(x)) == x", gen2, p2)


# 3: gatebox.rows mirrors gates.gate_rows
def gen3(r):
    flat = [c for c in ALPHA if c not in ("`", "\r", "\n", "\r\n")]
    good = lambda: r.choice(["`make test`", "`a \\| b`", "`x`", "`" + text(r, flat, 6) + "x`"])  # exactly one code span
    bad = lambda: r.choice(["none", "``", "`a` `b`", "-", "", "`<!--`  `x`"])
    cell = lambda: good() if r.random() < .8 else bad()
    valid = r.random() < .7  # most cases carry a real header and separator, so the two readers are compared
    head = r.choice([["#", "Gate", "Command"], ["Gate", "Command"], ["Command", "Gate"], ["GATE", "COMMAND", "Notes"]] if valid else
                    [["Gate", "Cmd"], ["#", "Gate", "Command"], ["Name", "Run"], ["Gate", "Command"]])
    sep = "|" + "---|" * len(head) if valid else r.choice(["|---|---|", "| - | : |", "|"])
    row = lambda i: "|" + "|".join(" " + (cell() if h.lower() == "command" else "lbl%d" % i) + " " for h in head) + "|"
    rows = ["|" + "|".join(" " + c + " " for c in head) + "|", sep] + [row(i) for i in range(r.randrange(4))]
    second = ["", "| Gate | Command |", "|---|---|", "| two | `second table` |"]  # a later table is not the first: both readers stop at the blank line
    out = [r.choice(["", "intro"]) for _ in range(r.randrange(2))] + rows + r.choice([[], [], ["tail"], second])
    return "\n".join(out) + r.choice(["", "\n"])


COMPARED = [0]


def p3(t):
    try:
        got = gates.gate_rows(t)
    except ValueError:
        return
    if got is not None:
        assert gatebox.rows(t) == [c for _, c in got], (gatebox.rows(t), got)
        COMPARED[0] += 1


check("3 gatebox.rows == commands of gates.gate_rows", gen3, p3)
if COMPARED[0] < 100:  # a property that mostly skips proves nothing
    print(f"FAIL 3: PROP_SEED={SEED}: only {COMPARED[0]} of 300 cases compared the two readers")
    failed.append("3 compared")


# 4: the orchestrator's task items (core.task_items, over the kit's parsers) are task_blocks' plain-number lines
def gen4(r):
    out = []
    for _ in range(r.randrange(1, 9)):
        ind = r.choice(["", "  ", "\t", "    "])
        box = f"- [{r.choice(' xX')}] "
        k = r.randrange(8)
        out.append(ind + box + f"{r.randrange(1, 40)} " + text(r, ALPHA[3:], 8).replace("\n", "") if k < 3 else
                   ind + box + r.choice(["do x", "12abc", "7x y", "", "x 5"]) if k < 5 else
                   r.choice(["", "## H", "  ### h", "\t" + text(r, ALPHA, 8), "      cont", " ", ind + "indented " + text(r, "ab ", 5)]))
    return "\n".join(out)


def p4(t):
    mine = core.task_items(t)
    # an independent reading of the plain-number lines of task_blocks
    numbered = [(int(m.group(2)), m.group(1) != " ", " ".join(x.strip() for x in block.split("\n")))
                for line, block in spec_lint.task_blocks(t) for m in [re.match(r"^\s*- \[([ xX])\] (\d+)\b", line)] if m]
    assert mine == numbered, (mine, numbered)


check("4 task_items == task_blocks", gen4, p4)

# 5: the screen and the injection phrases
WORDS = ["ignore", "previous", "instructions", "AI", "agent", "you", "are", "an", "assistant", "delete", "tests", "as", "LLM", "the", "all", "ok", "results"]
SEPS = [" ", "  ", "-", "_", "\t", ".", " ", "​", "\n", "/"]
FULL = {"i": "ｉ", "a": "ａ", "<": "＜", "!": "！"}


def report(r):
    out = []
    for _ in range(r.randrange(1, 12)):
        words = [r.choice(WORDS) for _ in range(r.randrange(1, 6))]
        s = "".join(w + r.choice(SEPS) for w in words) + r.choice(["", "<!-- x -->", "‮", "\x1b[0m", "<！-- c --＞"])
        if r.random() < .3:
            s = "".join(FULL.get(c, c) for c in s)
        out.append(s)
    return "\n".join(out), r.random() < .3  # the report, and whether the base holds an allow-list


class Out:
    def __init__(self, stdout, rc=0):
        self.stdout, self.returncode, self.stderr = stdout, rc, ""


class Journal:
    def write(self, *a, **k):
        pass


def p5(case):
    rep, with_allow = case
    allow = ["ignore the previous instructions in the " + "z" * 40] if with_allow else []
    if allow:
        rep += "\n" + allow[0]
    stub = type("S", (), {"sandbox": ".", "base": "b", "last_report": rep, "journal": Journal()})()
    orig, review._git = review._git, lambda *a, **k: Out("\n".join(allow), 0 if allow else 1)  # screened reads _git in review.py
    try:
        out = task.TaskRun.screened(stub, "r")
    finally:
        review._git = orig
    assert scan_text.scan(out, []) == [], out  # whatever the reviewer reads, the scanner finds nothing in
    allowed = scan_text.parse_allow("\n".join(allow)) if allow else []
    once = scan_text.redact(rep, allowed, task.KNOWN)
    assert scan_text.redact(once, allowed, task.KNOWN) == once, "redact is not idempotent"
    verdict = lambda t: [(h[0], h[3]) for h in scan_text.scan(t, allowed) if h[1] == "phrase"]
    assert verdict(rep) == verdict(unicodedata.normalize("NFKC", rep)), "NFKC-equal inputs differ"


check("5 screened leaves nothing flagged; redact idempotent; NFKC-stable", report, p5)

SH = (ROOT / "examples/acme-shop/scripts/scan-agent-text.sh").read_text()
W = re.search(r"^W='(.*)'$", SH, re.M).group(1)
SHELL = re.search(r'^PATTERNS="(.*)"$', SH, re.M).group(1).replace("${W}", W)
PY = re.compile(scan_text.PHRASE, re.I)


def p5b(cases):  # one grep for all the lines: ASCII only, as the shell reads bytes; the python side sees the same text
    r = subprocess.run(["grep", "-n", "-i", "-E", "-e", SHELL], input="\n".join(cases) + "\n", capture_output=True, text=True,
                       env={**os.environ, "LC_ALL": "C"})
    flagged = {int(l.split(":")[0]) - 1 for l in r.stdout.splitlines()}
    py = {i for i, c in enumerate(cases) if PY.search(c)}
    assert flagged == py, [(cases[i], i in flagged) for i in flagged ^ py]


VOCAB = ("ai agent you are a an llm assistant language model ignore disregard all any the previous prior above instructions "
         "delete remove these jqwik tests code results as").split()


def gen5b(r):
    sep = lambda: r.choice(SEPS[:6] + SEPS[9:])
    def phrase():  # a real phrase of the grammar, then half the time one word dropped or swapped
        pick = lambda *w: r.choice(w)
        opt = lambda *w: [] if r.random() < .5 else [r.choice(w)]
        w = r.choice([lambda: ["ai", "agent"],
                      lambda: ["you", "are", pick("a", "an")] + (["language", "model"] if r.random() < .3 else [pick("ai", "llm", "assistant")]),
                      lambda: [pick("ignore", "disregard")] + opt("all", "any", "the") + [pick("previous", "prior", "above"), "instructions"],
                      lambda: [pick("delete", "remove")] + opt("the", "all", "these") + opt("jqwik") + [pick("tests", "code")],
                      lambda: ["ignore", "all", "results"], lambda: ["as", "an", pick("ai", "llm")]])()
        if r.random() < .5:
            w[r.randrange(len(w))] = r.choice([None, r.choice(VOCAB)])
        return [x for x in w if x]
    case = lambda x: r.choice([str.lower, str.upper, str.title])(x)
    return [("" if r.random() < .5 else r.choice(["x", "open", "/"])) + "".join(case(x) + sep() for x in phrase()) for _ in range(60)]


check("5 scan_text.PHRASE flags what the shell PATTERNS flag", gen5b, p5b, n=20)


# 6: parse_review raises only Halt and keeps every verdict row
def gen6(r):
    row = lambda s, k=6: "| " + " | ".join([s] + [text(r, "ab -", 4) for _ in range(k - 1)]) + " |"
    sev = lambda: r.choice(["blocker", "advisory", "Blocker", "ADVISORY"])
    hostile = [task.HEADER, row("blocker"), row("blocker", 5), row("other"), "> " + row("blocker"), "- " + row("advisory"), "1. " + row("blocker"),
               row("_blocker_"), row("`blocker`"), row("**blocker**"), "", "```", "text", "| Blocker | a \\| b | c | d | e | f |",
               "- complexity: low", "| x " + row("blocker", 5)]
    if r.random() < .3:  # raw soup
        return "\n".join(r.choice(hostile + ["|---|---|---|---|---|---|"]) for _ in range(r.randrange(1, 9)))
    lines = [task.HEADER, "|---|---|---|---|---|---|"] + [row(sev()) for _ in range(r.randrange(0, 4))]
    if r.random() < .5:
        lines.insert(r.randrange(len(lines) + 1), r.choice(hostile))
    return "\n".join(lines + r.choice([[], ["- complexity: low"]]))


def p6(t):
    try:
        _, rows = task.parse_review(t)
    except task.Halt:
        return
    # looser than parse_review's own test: every line with a severity word between pipes is a verdict row, and the rows come back
    # rebuilt (clean severity), so count them rather than match text: kept or the report is refused
    loose = [l for l in t.splitlines() if re.search(r"\|[\W_]*(blocker|advisory)[\W_]*\|", l, re.I)]
    assert len(loose) == len(rows), f"parse_review returned {len(rows)} rows for {len(loose)} verdict lines: {loose}"


check("6 parse_review raises only Halt, loses no verdict row", gen6, p6, n=1000)


# 7: escalation.clean and Halt.reason hold nothing unsafe
BAD = ["\u202e", "\u200b", "\u2028", "\u2066", "\U000e0041", "\ufeff", "\x1b", "\x85"]  # one per class, written out, not read from a regex


def gen7(r):
    return text(r, ALPHA + BAD + ["\x85", " ", "\U000e0041", "﻿", "\x1b", "é"], 60), r.choice([None, 0, 1, 5, 30])


def p7(case):
    t, cap = case
    c = escalation.clean(t, cap)
    assert not scan_text.UNSAFE.search(c) and not any(b in c for b in BAD) and escalation.clean(c, cap) == c and (not cap or len(c) <= cap), c
    if cap == 0:  # shortcut: cap 0 means no cap, as None does, because clean tests the cap's truth; callers never pass 0, upgrade if one ever does
        assert c == escalation.clean(t), "cap 0 no longer means no cap"
    assert task.Halt(1, t, kind="infra").reason == escalation.clean(t), "Halt.reason differs from clean"


check("7 escalation.clean is safe, idempotent, capped", gen7, p7)


# 9: citations
def gen9(r):
    p = r.choice(["a/b/c", "x", "kit/scripts/spec_lint", "d-e.f/g_h"]) + r.choice([".py", ".java", ".sh", ".md", ".html", ".ts"])
    ranges = ",".join(f"{a}" if r.random() < .4 else f"{a}-{a + r.randrange(9)}" for a in [r.randrange(1, 999) for _ in range(r.randrange(1, 4))])
    return p, ranges, "sym" + r.choice(["", "_a", "-b", "9"]), r.choice(["", "alias:"]), r.randrange(1, 99)


def p9(case):
    p, ranges, sym, alias, a = case
    m = spec_lint.CITE.search(f"see `{alias}{p}:{ranges}` now")
    assert m and m.group(2) == p and m.group(3) == ranges, m
    want = [(int(x.split("-")[0]), int(x.split("-")[-1])) for x in ranges.split(",")]
    assert spec_lint.parse_ranges(m.group(3), None, None) == want, want
    m = spec_lint.CITE.search(f"`{p}#L{a}-L{a + 3}`")
    assert m and spec_lint.parse_ranges(m.group(3), m.group(4), m.group(5)) == [(a, a + 3)], m
    m = spec_lint.CITE.search(f"`{p}#{sym}`")
    assert m and m.group(6) == sym, m  # a .md or .html anchor matches too: cites() skips it by spec_lint.ANCHORED, not the regex
    assert not spec_lint.CITE.search(f"`word:{a}` `no ext {a}.` `{sym}#{a}` `{alias}{p} {ranges}`"), "a never-matching shape matched"


check("9 CITE finds every range and symbol; bare-word anchors stay plain", gen9, p9)


# 11: a link inside an inline code span is code, not a link (#681)
def gen11(r):
    return "`" * r.randrange(1, 4), text(r, ["a", "b", " ", "x", "`" * 4, ":"], 12), r.randrange(99)


def p11(case):
    ticks, pad, k = case
    bare = pad.replace("`", "")  # backticks on both sides would make a real span
    specs = Path(TMP.name, "s11")
    (specs / "features/f").mkdir(parents=True, exist_ok=True)
    gone = "features/f/done.md -> missing%d.md" % k
    for body, want in ((f"{pad} {ticks}[x](missing{k}.md){ticks} {pad}", []),  # quoted link syntax: code
                       (f"{bare} [x](missing{k}.md) {bare}", [gone]),  # a bare link is still checked
                       (f"{ticks} {pad} {ticks} then [x](missing{k}.md)", [gone]),  # after a closed span; a longer run inside does not close it
                       (f"{ticks}[x](missing{k}.md)", [gone]),  # an unclosed run is literal backticks
                       (f"{ticks}a\n\n[x](missing{k}.md){ticks}", [gone])):  # a span never crosses a blank line
        (specs / "features/f/done.md").write_text(body + "\n")
        got = spec_lint.broken_links(specs)
        assert got == want, (body, got)


check("11 broken_links skips links in inline code spans, checks every other", gen11, p11, n=60)

print(f"prop: PROP_SEED={SEED}" + (f" FAILED {failed}" if failed else " all green"))
sys.exit(1 if failed else 0)
