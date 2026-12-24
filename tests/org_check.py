#!/usr/bin/env python3
"""org_check.py: keep the factory's documented company structure consistent (roster, cards, playbooks, org chart, names, tiers).

Usage: org_check.py [--root DIR] [--config JSON]...   Exit 0 clean, 1 findings (one `org: file[:line]: text` each), 2 bad input.
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

ROSTER_HEAD = "| Role | Card | Tier | Also runs on | Reports to | Owns | Never | Seat today |"
ALIAS_HEAD = "| Old name | New name | Pattern |"
HEADINGS = ["Purpose", "Tier", "Reports to", "Owns", "Decides alone", "Escalates when", "Never", "Inputs and outputs",
            "Rules that bind", "What good looks like"]
FAMILY_TIER = {"opus": "deep", "sonnet": "standard", "haiku": "light"}  # copy of orchestrator/dispatch.py: the kit cannot import it
SCAN = ["kit/roles/*.md", "kit/playbooks/*.md", "kit/docs/*.md", "kit/CHARTER.md", "kit/adapters/**/*", "kit/skill/**/*",
        "orchestrator/prompts/*.md", "kit/scripts/*.py", "README.md", "docs/*.md"]


class Bad(Exception):
    pass


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def read(path, root):
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise Bad("%s: not UTF-8" % path.relative_to(root).as_posix())


def table(lines, head):
    """(line number, cells) of each body row of the table whose header is exactly `head`."""
    width = len(cells(head))
    for i, ln in enumerate(lines):
        if ln.strip() == head:
            rows = []
            for j in range(i + 2, len(lines)):
                if not lines[j].lstrip().startswith("|"):
                    break
                c = cells(lines[j])
                if len(c) < width:
                    raise Bad("kit/roles/README.md:%d: row has %d cells, header has %d" % (j + 1, len(c), width))
                rows.append((j + 1, c))
            return rows
    return None


def parse_readme(root):
    path = root / "kit/roles/README.md"
    if not path.is_file():
        raise Bad("kit/roles/README.md not found")
    lines = read(path, root).splitlines()
    rows = table(lines, ROSTER_HEAD)
    if not rows:
        raise Bad("kit/roles/README.md has no roster table (header: %s)" % ROSTER_HEAD)
    roster = []
    for _, c in rows:
        m = re.search(r"\]\(([^)#]+)", c[1])
        also = [] if c[3] in ("-", "") else [t.strip() for t in c[3].split(",")]
        roster.append({"role": c[0], "card": (m.group(1)[2:] if m.group(1).startswith("./") else m.group(1)) if m else c[1], "tiers": [c[2]] + also,
                       "reports": c[4], "owns": c[5], "seat": c[7]})  # the last three: docs_diagrams.py draws the org chart from them
    aliases = []
    for n, c in table(lines, ALIAS_HEAD) or []:
        pat = c[2][1:-1] if len(c[2]) > 1 and c[2][0] == c[2][-1] == "`" else c[2]
        try:
            rx = re.compile(pat, re.I)  # a lowercase leftover is still a leftover
        except re.error as e:
            raise Bad("kit/roles/README.md:%d: invalid pattern %r: %s" % (n, pat, e))
        if rx.search(""):
            raise Bad("kit/roles/README.md:%d: pattern matches the empty string" % n)
        aliases.append({"old": c[0].strip("`"), "new": c[1].strip("`"), "rx": rx, "line": n})
    return roster, aliases


def check_cards(root, roster, aliases, out):
    old = {a["old"].lower() for a in aliases}
    declared = {r["card"] for r in roster}
    for r in roster:
        if not (root / "kit/roles" / r["card"]).is_file():
            out.append("kit/roles/README.md: no card for %s: %s" % (r["role"], r["card"]))
    for p in sorted((root / "kit/roles").glob("*.md")):
        rel = p.relative_to(root).as_posix()
        if p.name == "README.md":
            continue
        if p.stem.lower() in old:
            continue  # a retired card is a stub: no roster row, no sections
        if p.name not in declared:
            out.append("%s: card %s has no roster row" % (rel, rel))
        have = {ln.rstrip() for ln in read(p, root).splitlines()}
        out.extend('%s: missing section "## %s"' % (rel, h) for h in HEADINGS if "## " + h not in have)


def check_playbooks(root, roster, aliases, out):
    roles = {r["role"].lower() for r in roster}
    old = {a["old"].lower(): a["new"] for a in aliases}
    books = sorted((root / "kit/playbooks").glob("*.md"))
    for p in books:
        rel = p.relative_to(root).as_posix()
        head = read(p, root).splitlines()[:10]
        owner = next((m.group(1) for m in (re.match(r"\*{0,2}Owner:\*{0,2}\s*(.+)$", ln) for ln in head) if m), None)
        owner = None if owner is None else re.sub(r"[*`]", "", owner).strip().rstrip(".,").strip()
        if owner is None:
            out.append("%s: no Owner: line" % rel)
        elif owner.lower() in old:
            out.append('%s: Owner "%s" is a retired name: use %s' % (rel, owner, old[owner.lower()]))
        elif owner.lower() not in roles:
            out.append('%s: Owner "%s" is not a roster role' % (rel, owner))
    return len(books)


def check_chart(root, roster, out):
    path = root / "kit/docs/org-chart.html"
    text = html.unescape(read(path, root)).lower() if path.is_file() else ""
    out.extend('kit/docs/org-chart.html: org chart lacks "%s"' % r["role"] for r in roster if r["role"].lower() not in text)


def check_aliases(root, aliases, out):
    files = sorted({p for g in SCAN for p in root.glob(g) if p.is_file()})
    for p in files:
        rel = p.relative_to(root).as_posix()
        own = {a["line"] for a in aliases} if rel == "kit/roles/README.md" else set()
        for n, ln in enumerate(read(p, root).splitlines(), 1):
            low = ln.lower()
            if n in own or "alias" in low or "retired" in low:
                continue
            for a in aliases:
                m = a["rx"].search(ln)
                if m:
                    out.append('%s:%d: retired name "%s": use %s' % (rel, n, m.group(0), a["new"]))


def check_installed(root, out):
    """A kit paragraph naming a specter-only path must say the file is not installed (REQ-V255-21)."""
    for g in ("kit/roles/*.md", "kit/playbooks/*.md", "kit/docs/*.md"):
        for p in sorted(root.glob(g)):
            rel, n = p.relative_to(root).as_posix(), 0
            for para in re.split(r"\n\s*\n", read(p, root)):
                first = n + 1 + (len(para) - len(para.lstrip("\n")))
                n += para.count("\n") + 2
                if re.search(r"orchestrator/|tests/live/", para) and "not installed" not in para.lower().replace("\n", " "):
                    out.append('%s:%d: names orchestrator/ or tests/live/ without "not installed"' % (rel, first))


def check_config(path, roster, aliases, out):
    try:
        runners = json.loads(Path(path).read_text(encoding="utf-8")).get("runners", {})
    except (OSError, ValueError, AttributeError) as e:
        raise Bad("cannot read config %s: %s" % (path, e))
    if not isinstance(runners, dict):
        raise Bad("%s: runners is not an object" % path)
    by_stem = {Path(r["card"]).stem: r for r in roster}
    by_role = {r["role"].lower(): r for r in roster}
    for key, cfg in runners.items():
        alias = next((a for a in aliases if a["old"] == key), None)
        role = by_stem.get(key) or (by_role.get(alias["new"].lower()) if alias else None)
        if role is None:
            out.append("%s: runners.%s is not a roster role" % (path, key))
            continue
        model = str(cfg.get("model", "")) if isinstance(cfg, dict) else ""
        tier = next((t for f, t in FAMILY_TIER.items() if f in model.lower()), None)
        if tier is None:
            out.append('%s: runners.%s: model "%s" has no known tier' % (path, key, model))
        elif tier not in role["tiers"]:
            out.append('%s: runners.%s: %s model "%s", but %s runs on %s' % (path, key, tier, model, role["role"], ", ".join(role["tiers"])))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--config", action="append", default=[])
    a = ap.parse_args(argv)
    root, out = Path(a.root), []
    try:
        roster, aliases = parse_readme(root)
        check_cards(root, roster, aliases, out)
        books = check_playbooks(root, roster, aliases, out)
        check_chart(root, roster, out)
        check_aliases(root, aliases, out)
        check_installed(root, out)
        for c in a.config:
            check_config(c, roster, aliases, out)
    except (Bad, OSError) as e:
        print("org: %s" % e, file=sys.stderr)
        return 2
    for f in out:
        print("org: " + f)
    if out:
        return 1
    print("org: ok (%d roles, %d playbooks)" % (len(roster), books))
    return 0


if __name__ == "__main__":
    sys.exit(main())
