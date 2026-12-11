#!/usr/bin/env python3
"""Browser proof for spec_view.py (v230 task 7: REQ-V230-11, 12, 15). Run by hand, never by a gate, with a Playwright Python:
  ~/.specter-run/venv-playwright/bin/python tests/spec_view_proof.py [--out DIR] [--v200-ref GIT_REF (default HEAD)]
Renders this repo's v230 spec and the v200 integration-branch feature (read from GIT_REF) and shoots both at 1280 and 390 px
into DIR, light and dark, asserting no horizontal overflow; then drives the page in Chromium on a temporary copy of v230 whose Q8 is open:
Pick, badge, note, copied block, reload,
a re-render with a changed `decided:`, Reset, and a pasted line recorded into design.md and rendered again.
One `ok <step>` line per step; exit 1 on the first failure. Required, not skippable: no Playwright means the task is blocked."""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

from shots import overflow  # same folder: python puts the script's folder on sys.path

ROOT = Path(__file__).resolve().parent.parent
FEATURE = "v230-visual-spec-review"
V200 = "v200-integration-publishing"
steps = 0


def ok(name):
    global steps
    steps += 1
    print("ok " + name, flush=True)


def check(cond, what):
    if not cond:
        print("FAIL " + what, flush=True)
        sys.exit(1)


def render(specs, feature, out):
    r = subprocess.run([sys.executable, "-B", str(ROOT / "kit/scripts/spec_view.py"), "--specs", str(specs), feature, "--out", str(out)],
                       capture_output=True, text=True)
    check(r.returncode == 0, "render %s: %s" % (feature, r.stderr))


def edit_entry(design, qid, fn):
    """Apply fn to the text of one `### <qid> ` entry of design.md (up to the next ### or ##)."""
    text = design.read_text()
    m = re.search(r"^### %s .*?(?=^##)" % qid, text, re.M | re.S)
    check(m is not None, "no entry " + qid)
    design.write_text(text[:m.start()] + fn(m.group(0)) + text[m.end():])


def fixture(work):
    """A copy of this repo's v230 spec with Q8 open (its `decided:` line removed), at work/.specs."""
    specs = work / ".specs"
    shutil.copytree(ROOT / ".specs/features" / FEATURE, specs / "features" / FEATURE)
    shutil.copy(ROOT / ".specs/spec-kit.json", specs / "spec-kit.json")
    edit_entry(specs / "features" / FEATURE / "design.md", "Q8", lambda t: re.sub(r"^- decided:.*\n", "", t, flags=re.M))
    return specs


def v200_specs(work, ref):
    specs = work / "v200/.specs"
    specs.mkdir(parents=True)
    have = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--verify", "-q", ref + "^{commit}"], capture_output=True)
    check(have.returncode == 0, "v200 source %r not found: pass --v200-ref with a ref that has .specs/features/%s" % (ref, V200))
    tar = subprocess.run(["git", "-C", str(ROOT), "archive", ref, ".specs/features/" + V200], capture_output=True)
    check(tar.returncode == 0, "git archive %s: %s" % (ref, tar.stderr.decode()))
    subprocess.run(["tar", "-x", "-C", str(work / "v200")], input=tar.stdout, check=True)
    shutil.copy(ROOT / ".specs/spec-kit.json", specs / "spec-kit.json")
    return specs


def shoot(browser, page_path, stem, out):
    for width in (1280, 390):
        for theme in ("light", "dark"):
            pg = browser.new_page(viewport={"width": width, "height": 900}, color_scheme=theme)
            pg.goto(page_path.as_uri())
            check(pg.locator("h1").count() == 1 and pg.locator("details.rq").count() > 0, "%s renders at %d" % (stem, width))
            check(overflow(pg) == 0, "%s overflows at %d px (%s)" % (stem, width, theme))
            pg.screenshot(path=str(out / ("%s%s-%d.png" % (stem, "-dark" if theme == "dark" else "", width))), full_page=True)
            pg.close()
    ok("render and shoot %s at 1280 and 390, light and dark, no overflow" % stem)


def card(pg, qid, key):
    return pg.locator('.opt[data-id="%s"][data-key="%s"]' % (qid, key))


def text_of(loc):
    return " ".join(loc.inner_text().split())


def block(pg):
    pg.click("#copy")
    pg.wait_for_timeout(300)
    shown = pg.locator("#line").inner_text()
    msg = pg.locator("#msg").inner_text()
    if msg.startswith("Selected"):  # no clipboard (a file:// page): the text is in a selected field
        check(pg.locator("#fallback").input_value() == shown, "the fallback field holds the block")
    else:
        check(pg.locator("#copy").inner_text() == "Copied", "Copy confirms")
        clip = pg.evaluate("navigator.clipboard.readText()")
        check(clip == shown, "the clipboard holds the block: %r" % clip)
    return shown


def pick_and_note(pg):
    check(text_of(pg.locator('.q[data-id="Q8"] .live')) == "no pick", "Q8 starts with no pick")
    card(pg, "Q8", "b").locator("button.pick").click()
    check("on" in card(pg, "Q8", "b").get_attribute("class").split(), "the picked card is on")
    check(text_of(card(pg, "Q8", "b").locator(".pick-badge")) == "✓ your pick", "the badge is in the picked card")
    check(card(pg, "Q8", "a").locator(".pick-badge").count() == 0, "no badge elsewhere")
    pick = card(pg, "Q8", "b").locator("button.pick")
    check(text_of(pick) == "✓ Picked" and pick.get_attribute("aria-pressed") == "true", "the Pick button reads ✓ Picked")
    check(text_of(pg.locator('.q[data-id="Q8"] .live')) == "your pick: b", "the header shows the live pick")
    ok("Pick shows the badge, ✓ Picked and the live pick")
    card(pg, "Q3", "c").locator("button.pick").click()
    check(pg.locator('.q[data-id="Q3"] .changed').is_visible(), "a changed pick on a decided entry shows `changed`")
    card(pg, "Q8", "a").locator("button.dis").click()
    check(text_of(card(pg, "Q8", "a").locator("button.dis")) == "Undo", "a dismissed card offers Undo")
    card(pg, "Q8", "a").locator("button.dis").click()
    ok("a changed pick shows `changed`; Dismiss and Undo")
    pg.fill('.note[data-id="Q8"]', "needs a look\nsecond line")
    pg.fill('.note[data-id="Q3"]', "other")
    want = "decisions %s: Q3 c, Q8 b\nQ3: other\nQ8: needs a look second line" % FEATURE
    check(block(pg) == want, "the copied block")
    ok("the copied block carries the picks and one line per note")


def survive_reload(pg):
    pg.reload()
    check("on" in card(pg, "Q8", "b").get_attribute("class").split() and "on" in card(pg, "Q3", "c").get_attribute("class").split(),
          "the picks survive a reload")
    check(pg.locator('.note[data-id="Q8"]').input_value() == "needs a look second line", "the note survives (separators as spaces)")
    ok("pick and note survive a reload")


def changed_decided_resets_one_entry(pg, specs, page_path):
    edit_entry(specs / "features" / FEATURE / "design.md", "Q3", lambda t: re.sub(r"^- decided: a ", "- decided: b ", t, flags=re.M))
    render(specs, FEATURE, page_path)
    pg.reload()
    check("on" in card(pg, "Q3", "b").get_attribute("class").split(), "Q3 is back on its decided key")
    check(text_of(pg.locator('.q[data-id="Q3"] .live')) == "your pick: b" and not pg.locator('.q[data-id="Q3"] .changed').is_visible(),
          "Q3 is no longer changed")
    check(pg.locator('.note[data-id="Q3"]').input_value() == "", "Q3's note is gone")
    check("on" in card(pg, "Q8", "b").get_attribute("class").split(), "Q8's pick stays")
    check(pg.locator('.note[data-id="Q8"]').input_value() == "needs a look second line", "Q8's note stays")
    ok("a changed decided: resets that entry only")


def reset_to_recorded(pg):
    pg.click("#reset")
    check(text_of(pg.locator('.q[data-id="Q8"] .live')) == "no pick" and pg.locator('.note[data-id="Q8"]').input_value() == "",
          "Reset clears Q8")
    check("on" in card(pg, "Q3", "b").get_attribute("class").split(), "Reset keeps the recorded pick")
    check(pg.evaluate("Object.keys(localStorage).filter(k => k.startsWith('specter-view:')).length") == 0, "Reset removes the stored key")
    check(pg.locator("#line").inner_text() == "decisions %s: (nothing picked)" % FEATURE, "nothing picked after Reset")
    ok("Reset restores the recorded picks and forgets the rest")


def record_pasted_line(browser, pg, specs, page_path):
    card(pg, "Q8", "b").locator("button.pick").click()
    line = block(pg).splitlines()[0]
    check(line == "decisions %s: Q8 b" % FEATURE, "the pasted line: " + line)
    key = re.search(r"Q8 (\w)", line).group(1)  # the controller's recording rule: a decided: line on the picked open entry
    edit_entry(specs / "features" / FEATURE / "design.md", "Q8", lambda t: t.rstrip("\n") + "\n- decided: %s 2026-12-11 maintainer (#521)\n\n" % key)
    r = subprocess.run([sys.executable, "-B", str(ROOT / "kit/scripts/spec_lint.py"), "--specs", str(specs)], capture_output=True, text=True)
    check(r.returncode == 0 and "0 FAIL" in r.stdout, "the lint accepts the recorded key: " + r.stdout[-200:])
    render(specs, FEATURE, page_path)
    fresh = browser.new_context(viewport={"width": 1280, "height": 900}).new_page()  # empty storage: only design.md remembers
    fresh.goto(page_path.as_uri())
    check(fresh.locator('.q[data-id="Q8"]').get_attribute("data-status") == "decided", "Q8 renders decided")
    check("on" in card(fresh, "Q8", "b").get_attribute("class").split(), "the recorded key starts selected")
    check("decided 2026-12-11 by maintainer (#521)" in text_of(card(fresh, "Q8", "b")), "the decided tag names date and who")
    check(not fresh.locator('.q[data-id="Q8"] .changed').is_visible(), "no `changed` on a recorded pick")
    ok("a pasted line recorded into design.md renders decided and preselected, and the lint accepts it")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path.home() / ".specter-run/v230-t7"))
    ap.add_argument("--v200-ref", default="HEAD")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:  # SystemExit from check() unwinds through both
        work = Path(tmp)
        browser = p.chromium.launch()
        render(ROOT / ".specs", FEATURE, out / "v230.html")
        shoot(browser, out / "v230.html", "v230", out)
        render(v200_specs(work, args.v200_ref), V200, out / "v200.html")
        shoot(browser, out / "v200.html", "v200", out)
        specs, page_path = fixture(work), work / "page.html"
        render(specs, FEATURE, page_path)
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
        pg = ctx.new_page()
        pg.goto(page_path.as_uri())
        pick_and_note(pg)
        pg.screenshot(path=str(out / "proof-picked-1280.png"), full_page=True)
        survive_reload(pg)
        changed_decided_resets_one_entry(pg, specs, page_path)
        reset_to_recorded(pg)
        record_pasted_line(browser, pg, specs, page_path)
        browser.close()
    print("spec_view_proof: %d steps ok" % steps)


if __name__ == "__main__":
    main()
