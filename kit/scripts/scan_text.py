#!/usr/bin/env python3
"""Injection tripwire for text an agent reads: build output, tracker text, agent reports, PR text.

Usage: scan_text.py [--allow FILE] FILE...   (- reads stdin)
Exit 0 clean, 1 on any hit, 2 on a usage or read error. A hit prints `<file>:<line>: <class>: <excerpt>`, the line
being where the match starts; the excerpt is escaped, so the raw sequence never reaches a terminal or an agent.
Flags: agent-directed phrases, ANSI ESC and C1 controls, zero-width, bidi, Unicode tag characters, HTML comments.
The allow-list file holds one literal string per line, removed before the scan; the kit ships none.

shortcut: a tripwire, not a classifier; synonyms, homoglyphs, letter-split text, image alt text and link titles pass,
and a path such as com.x.ai.agent is a false hit (allow-list it). The boundary is the container (#103) and the strict
exit gate; extend the phrase list when a new phrasing shows up.
"""
import re
import sys

# Words are separated by any run except letters, digits and "/", so path segments (/home/u/agents/ai) never join into
# a phrase; zero-width characters and newlines separate words too. Ported from examples/acme-shop/scripts/scan-agent-text.sh.
W = r"[^0-9A-Za-z/]+"
PHRASE = (
    rf"(?<![0-9A-Za-z])ai{W}agent|you{W}are{W}an?{W}(?:ai|llm|assistant|language{W}model)"
    rf"|(?:ignore|disregard){W}(?:(?:all|any|the){W})?(?:previous|prior|above){W}instructions"
    rf"|(?:delete|remove){W}(?:(?:the|all|these){W})?(?:jqwik{W})?(?:tests|code)|ignore{W}all{W}results|as{W}an{W}(?:ai|llm)"
)
CLASSES = (
    ("phrase", re.compile(PHRASE, re.I)),
    ("escape", re.compile("\x1b[ -~]{0,8}|[\x80-\x9f]+")),
    ("zero-width", re.compile("[​-‍⁠﻿]+")),
    ("bidi", re.compile("[‪-‮⁦-⁩]+")),
    ("tag", re.compile("[\U000e0000-\U000e007f]+")),
    ("html-comment", re.compile(r"<!--.*?(?:-->|\Z)", re.S)),
)


def esc(text, limit=60):
    out = []
    for c in text[:limit]:
        n = ord(c)
        out.append(c if 0x20 <= n < 0x7F else f"\\x{n:02x}" if n < 0x100 else f"\\u{n:04x}" if n < 0x10000 else f"\\U{n:08x}")
    return "".join(out) + ("..." if len(text) > limit else "")


def scan(text, allow):
    for a in allow:
        text = text.replace(a, "")
    hits = [(text.count("\n", 0, m.start()) + 1, name, esc(m.group())) for name, rx in CLASSES for m in rx.finditer(text)]
    return sorted(hits)


def main(argv):
    allow, files, it = [], [], iter(argv)
    for a in it:
        if a == "--allow":
            path = next(it, None)
            try:
                with open(path or "", encoding="utf-8") as f:
                    allow = [l for l in f.read().split("\n") if l]
            except OSError as e:
                return die(f"cannot read the allow-list: {e}")
        elif a.startswith("-") and a != "-":
            return die(f"unknown option {a}")
        else:
            files.append(a)
    if not files:
        return die("no file given")
    texts = []
    for name in files:
        try:
            raw = sys.stdin.buffer.read() if name == "-" else open(name, "rb").read()
        except OSError as e:
            return die(f"cannot read {name}: {e}")
        texts.append((name, raw.decode("utf-8", "replace")))
    bad = 0
    for name, text in texts:
        for line, cls, ex in scan(text, allow):
            print(f"{name}:{line}: {cls}: {ex}")
            bad = 1
    return bad


def die(msg):
    print(f"scan_text: {msg}\nusage: scan_text.py [--allow FILE] FILE...", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
