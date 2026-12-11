#!/usr/bin/env python3
"""Screenshot a page, an SVG or GitHub-rendered Markdown at 1280 px and 390 px. Run by tests/shots.sh, not by hand.

Usage: shots.py FILE OUTDIR [--md BASE]
  FILE  an .html page, an .svg (shown through <img>, as GitHub embeds it), or with --md a GitHub markdown API fragment
  BASE  with --md: the folder the Markdown came from, a file:// URL, so its relative images resolve
Writes OUTDIR/<stem>-1280.png and -390.png (light) and <stem>-dark-1280.png and -390.png (color_scheme dark); a fragment:
<stem>-md-*.png. Exit 1 when an image did not load or the page is wider than the viewport (an overflow line per hit).
"""
import html
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WIDTHS = (1280, 390)
# shortcut: a few lines of GitHub's look, not its stylesheet (no network in the container); fetch primer CSS if layout matters
MD_CSS = ("body{margin:0;background:#fff;color:#1f2328;font:16px/1.5 -apple-system,BlinkMacSystemFont,'Segoe UI',"
          "Helvetica,Arial,sans-serif}.markdown-body{box-sizing:border-box;max-width:980px;margin:0 auto;"
          "padding:32px 16px;overflow-wrap:break-word}img{max-width:100%;height:auto}"
          "pre,code{font:85% ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;background:#f6f8fa;border-radius:6px}"
          "pre{padding:16px;overflow:auto}table{border-collapse:collapse;display:block;max-width:100%;width:max-content;"
          "overflow:auto}td,th{border:1px solid #d1d9e0;padding:6px 13px}h1,h2{border-bottom:1px solid #d1d9e0;padding-bottom:.3em}")


def overflow(page):
    """Pixels the page is wider than its viewport (0 when it fits)."""
    return page.evaluate("Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth)")


def page_for(src, md_base):
    """The HTML to load, and a URL the page is read from (relative links resolve against it)."""
    if md_base:
        body = src.read_text()
        return (f'<!doctype html><meta charset="utf-8"><base href="{html.escape(md_base)}"><style>{MD_CSS}</style>'
                f'<article class="markdown-body">{body}</article>'), None
    if src.suffix == ".svg":
        return (f'<!doctype html><meta charset="utf-8"><style>body{{margin:0;padding:16px;background:#fff}}'
                f'img{{display:block;max-width:100%;height:auto}}</style><img src="{src.resolve().as_uri()}" alt="">'), None
    return None, src.resolve().as_uri()


def main(argv):
    if len(argv) not in (2, 4) or (len(argv) == 4 and argv[2] != "--md"):
        sys.exit(__doc__)
    src, out = Path(argv[0]), Path(argv[1])
    md_base = argv[3] if len(argv) == 4 else None
    content, url = page_for(src, md_base)
    wide = False
    stem, broken = src.stem + ("-md" if md_base else ""), []
    if content:  # a file:// page, since about:blank may not load file:// images
        wrapper = out / f".{stem}-page.html"
        wrapper.write_text(content)
        url = wrapper.resolve().as_uri()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for w in WIDTHS:
            for theme in ("light", "dark"):
                page = browser.new_page(viewport={"width": w, "height": 800}, color_scheme=theme)
                page.goto(url, wait_until="networkidle")
                page.evaluate("document.fonts.ready")
                broken += page.eval_on_selector_all("img", "els => els.filter(i => !i.complete || !i.naturalWidth).map(i => i.src)")
                excess = overflow(page)
                if excess:
                    print(f"shots: {stem} overflows at {w} px ({theme}): scrollWidth {w + excess}", file=sys.stderr)
                    wide = True
                shot = out / f"{stem}{'-dark' if theme == 'dark' else ''}-{w}.png"
                page.screenshot(path=str(shot), full_page=True)
                print(shot.name)
                page.close()
        browser.close()
    if content:
        wrapper.unlink()
    for b in sorted(set(broken)):
        print(f"shots: image did not load: {b}", file=sys.stderr)
    return 1 if broken or wide else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
