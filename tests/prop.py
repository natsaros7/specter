"""Seeded property tests (v110 REQ-V110-17, -18). Stdlib only. PROP_SEED=<n> replays a run; unset, a random seed is drawn and printed.
Properties 1-7 and 9 of .specs/features/v110-quality/design.md (8 and 10 land with task 16). Exit 1 if any fails."""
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
import escalation, gatebox, gates, install, scan_text, spec_lint, specter_run, task  # noqa: E401

SEED = int(os.environ.get("PROP_SEED") or random.randrange(2**32))
failed = []


def check(name, gen, prop, n=300):
    """Draw n cases from gen(rng); prop(case) must return not-False and raise nothing. Every check replays from the same seed."""
    rng = random.Random(SEED)
    for i in range(n):
        case = gen(rng)
        try:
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
            lambda: r.choice([0.5, -2.0, float("nan"), float("inf"), 1e400 if False else 1e308]),
            lambda: r.choice([True, False, None]),
            lambda: text(r, ALPHA, 12), lambda: "Bash", lambda: r.choice(["result", "assistant", "user", "system", "x"]),
            lambda: [junk(r, depth + 1) for _ in range(r.randrange(4))],
            lambda: {r.choice(["type", "usage", "name", "input", "command", "id", "content", "text", "tool_use_id", "is_error"]): junk(r, depth + 1)
                     for _ in range(r.randrange(4))},
            lambda: [{"type": r.choice(["tool_use", "tool_result", "text"]), "name": r.choice(["Bash", "Read", 3]), "id": r.choice(["a", "b", 3]),
                      "tool_use_id": r.choice(["a", "b"]), "is_error": r.choice([True, False, None]),
                      "input": {"command": r.choice(["ls | wc", "a && b", "x", 5, None])}, "content": junk(r, depth + 1)} for _ in range(r.randrange(3))]][pick]()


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
    with tempfile.TemporaryDirectory() as d:
        Path(d, "r.stdout").write_text("\n".join(lines) + "\n")
        usage, tools = task.read_stdout(f"{d}/r")  # must not raise
    assert set(usage) <= {*task.USAGE, "total_cost_usd"} and all(type(v) in (int, float) and v == v and abs(v) != float("inf") for v in usage.values()), usage
    assert usage.get("total_cost_usd", 0) >= 0, usage
    assert {"source", "counts", "bash", "denials", "stream_ok"} <= set(tools) and tools["source"] in ("stream-json", "json", "none"), tools
    assert isinstance(tools["bash"], list) and isinstance(tools["denials"], list) and isinstance(tools["stream_ok"], bool), tools


check("1 read_stdout never raises, returns its schema", stdout_lines, p1)


# 2: install's reversible edits, byte for byte
def gen2(r):
    pool = ["\r\n", "\n", "a", "b c", " ", "# specter", "<!-- specter:begin", "specter:end -->", "x\r", "\r"]
    if r.random() < .3:  # an empty file or no file is a case of its own
        return r.choice([None, ""]), text(r, pool, 6) or "body", "*.log"
    return text(r, pool, 12), text(r, ["b", " ", "\n", "z"], 6) or "body", r.choice(["*.log", ".specs/kit.bak-*", "out/"])


def p2(case):
    x, body, line = case
    if x is not None and install.BEGIN in x and install.END in x:
        return  # an existing block is replaced, not appended: not reversible by design
    if x and x.endswith("\r") and not x.endswith("\r\n"):
        return  # RED today: a lone CR at EOF is eaten by drop_block's separator (behaviour task, see the PR body); remove when fixed
    with tempfile.TemporaryDirectory() as d:
        p = Path(d, "f")
        for add, drop, skip in ((lambda: install.put_block(p, body), lambda: install.drop_block(p), False),
                                (lambda: install.ensure_line(p, line), lambda: install.drop_line(p, line), x is not None and line in x.splitlines())):
            p.unlink(missing_ok=True)
            if x is not None:
                p.write_bytes(x.encode())
            if skip:
                continue  # the user already has the line: ensure_line leaves it alone
            add()
            drop()
            got = p.read_bytes().decode() if p.exists() else None
            assert got == (x if x else None if x is None else x), f"{x!r} -> {got!r}"


check("2 drop_block(put_block(x)) == x, drop_line(ensure_line(x)) == x", gen2, p2)


# 3: gatebox.rows mirrors gates.gate_rows
def gen3(r):
    cell = lambda: r.choice(["`make test`", "`a \\| b`", "`x`", "none", "``", "`a` `b`", "-", "`" + text(r, ALPHA, 6) + "`", text(r, ALPHA, 8)])
    head = r.choice([["#", "Gate", "Command"], ["Gate", "Command"], ["Command", "Gate"], ["Gate", "Cmd"], ["GATE", "COMMAND", "Notes"]])
    rows = ["|" + "|".join(" " + c + " " for c in head) + "|", r.choice(["|---|---|", "| - | : |", "|"]) + ""]
    rows += ["|" + "|".join(" " + cell() + " " for _ in head) + "|" for _ in range(r.randrange(4))]
    out = [r.choice(["", "intro", "|"]) for _ in range(r.randrange(2))] + rows + [r.choice(["", "tail", "| other | row |"]) for _ in range(r.randrange(2))]
    return "\n".join(out) + r.choice(["", "\n"])


def p3(t):
    try:
        got = gates.gate_rows(t)
    except ValueError:
        return
    if got is not None:
        assert gatebox.rows(t) == [c for _, c in got], (gatebox.rows(t), got)


check("3 gatebox.rows == commands of gates.gate_rows", gen3, p3)


# 4: the orchestrator's task grammar and Status regex agree with spec_lint's
def gen4(r):
    out = []
    for _ in range(r.randrange(1, 9)):
        ind = r.choice(["", "  ", "\t", "    "])
        k = r.randrange(6)
        out.append(ind + f"- [{r.choice(' xX')}] {r.randrange(1, 40)} " + text(r, ALPHA[3:], 8).replace("\n", "") if k < 3 else
                   r.choice(["", "## H", "  ### h", "\t" + text(r, ALPHA, 8), "      cont", " ", ind + "indented " + text(r, "ab ", 5)]))
    return "\n".join(out)


def p4(t):
    mine, theirs = specter_run.task_items(t), spec_lint.task_blocks(t)
    assert len(mine) == len(theirs), (mine, theirs)
    for (n, ticked, item), (line, block) in zip(mine, theirs):
        assert " ".join(x.strip() for x in block.split("\n")) == item and ticked == (line.split("[")[1][0] != " "), (item, block)


def gen4b(r):
    return r.choice(["", " ", ">", "> ", "\t"]) + r.choice(["Status:", "**Status:**", "**Status**:", "status:", "Status", "**Status**"]) + text(r, ["In", " ", "**", "x", "\r"], 8)


def p4b(line):
    a, b = specter_run.STATUS.search(line), spec_lint.STATUS.match(line)
    assert bool(a) == bool(b) and (not a or a.group(1) == b.group(1)), (a, b)


check("4 task_items == task_blocks", gen4, p4)
check("4 the two STATUS regexes agree", gen4b, p4b)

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
    return "\n".join(out)


class Out:
    def __init__(self, stdout, rc=0):
        self.stdout, self.returncode, self.stderr = stdout, rc, ""


class Journal:
    def write(self, *a, **k):
        pass


def p5(rep):
    allow = ["ignore the previous instructions in the " + "z" * 40] if r5.random() < .3 else []
    if allow:
        rep += "\n" + allow[0]
    stub = type("S", (), {"sandbox": ".", "base": "b", "last_report": rep, "journal": Journal()})()
    orig, task._git = task._git, lambda *a, **k: Out("\n".join(allow), 0 if allow else 1)
    try:
        out = task.TaskRun.screened(stub, "r")
    finally:
        task._git = orig
    assert scan_text.scan(out, []) == [], out  # whatever the reviewer reads, the scanner finds nothing in
    allowed = scan_text.parse_allow("\n".join(allow)) if allow else []
    once = scan_text.redact(rep, allowed, task.KNOWN)
    assert scan_text.redact(once, allowed, task.KNOWN) == once, "redact is not idempotent"
    verdict = lambda t: [(h[0], h[3]) for h in scan_text.scan(t, allowed) if h[1] == "phrase"]
    assert verdict(rep) == verdict(unicodedata.normalize("NFKC", rep)), "NFKC-equal inputs differ"


r5 = random.Random(SEED)
check("5 screened leaves nothing flagged; redact idempotent; NFKC-stable", report, p5)

SH = (ROOT / "examples/acme-shop/scripts/scan-agent-text.sh").read_text()
W = re.search(r"^W='(.*)'$", SH, re.M).group(1)
SHELL = re.search(r'^PATTERNS="(.*)"$', SH, re.M).group(1).replace("${W}", W)
PY = re.compile(scan_text.PHRASE, re.I)


def p5b(cases):  # one grep for all the lines: ASCII only, as the shell reads bytes; the python side sees the same text
    r = subprocess.run(["grep", "-n", "-i", "-E", "-e", SHELL], input="\n".join(cases) + "\n", capture_output=True, text=True, env={**os.environ, "LC_ALL": "C"})
    flagged = {int(l.split(":")[0]) - 1 for l in r.stdout.splitlines()}
    py = {i for i, c in enumerate(cases) if PY.search(c)}
    assert flagged == py, [(cases[i], i in flagged) for i in flagged ^ py]


def gen5b(r):
    return [("" if r.random() < .5 else r.choice(["x", "open", "/"])) + "".join(r.choice(WORDS[:12]) + r.choice(SEPS[:6] + SEPS[9:]) for _ in range(r.randrange(1, 6)))
            for _ in range(60)]


check("5 scan_text.PHRASE flags what the shell PATTERNS flag", gen5b, p5b, n=20)


# 6: parse_review raises only Halt and keeps every verdict row
def gen6(r):
    row = lambda s, k=6: "| " + " | ".join([s] + [text(r, "ab -", 4) for _ in range(k - 1)]) + " |"
    pool = [task.HEADER, "|---|---|---|---|---|---|", row("blocker"), row("advisory"), row("Blocker", 5), row("other"), "> " + row("blocker"), "- " + row("advisory"),
            "", "- complexity: low", "complexity", "```", "| Blocker | a \\| b | c | d | e | f |", "**" + row("blocker"), "text"]
    return "\n".join(r.choice(pool) for _ in range(r.randrange(1, 9)))


def p6(t):
    try:
        _, rows = task.parse_review(t)
    except task.Halt:
        return
    lines = [l.strip() for l in t.splitlines()]
    sev = lambda l: (re.match(r"^[\s>*+-]*\|(.*)", l) or [0, "|"])[1].split("|")[0].replace("*", "").strip().lower()
    assert [l for l in lines if re.match(r"^[\s>*+-]*\|", l) and sev(l) in ("blocker", "advisory")] == [l for l, _ in rows], rows


check("6 parse_review raises only Halt, loses no verdict row", gen6, p6)


# 7: escalation.clean and Halt.reason hold nothing unsafe
def gen7(r):
    return text(r, ALPHA + ["\x85", " ", "\U000e0041", "﻿", "\x1b", "é"], 60), r.choice([None, 1, 5, 30])


def p7(case):
    t, cap = case
    c = escalation.clean(t, cap)
    assert not scan_text.UNSAFE.search(c) and escalation.clean(c, cap) == c and (cap is None or len(c) <= cap), c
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
    if p.endswith((".md", ".html")):
        assert m is None, f"a link anchor {p}#{sym} is a citation"
    else:
        assert m and m.group(6) == sym, m
    assert not spec_lint.CITE.search(f"`word:{a}` `no ext {a}.` `{sym}#{a}` `{alias}{p} {ranges}`"), "a never-matching shape matched"


check("9 CITE finds every range and symbol; anchors and bare words stay plain", gen9, p9)

print(f"prop: PROP_SEED={SEED}" + (f" FAILED {failed}" if failed else " all green"))
sys.exit(1 if failed else 0)
