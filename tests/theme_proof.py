#!/usr/bin/env python3
"""Browser proof for the one theme picker (#829). Run by hand, never by a gate, with a Playwright Python:
    ~/.specter-run/venv-playwright/bin/python tests/theme_proof.py [--out DIR]
Every page that ships the picker: the served control room (control_room_proof's fixture, a temp HOME, a free loopback
port), the spec page, task-flow, the deck, org-chart, factory.html, the operating model and the gallery. On each: with no
saved choice the page follows the OS (light, then dark); a click flips data-theme and a computed background; a reload
keeps it; no console error or CSP violation; no overflow at 1280 and 390 in either theme; the button covers no text,
link or image at the top or after a scroll (#834). Across the file pages the
choice carries through localStorage 'specterTheme' (the served page is another origin, so it keeps its own). On the
control room the choice and the button label survive the 2 s swap. Light and dark screenshots of the control room at
1280 go to DIR. One `ok <step>` line per step; exit 1 on the first failure."""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import control_room_proof as C  # same folder: its fixture, server and swap
from playwright.sync_api import sync_playwright
from shots import covered, overflow

ROOT = C.ROOT
FILES = ["docs/overview/task-flow.html", "docs/overview/deck/specter-overview.html", "kit/docs/org-chart.html",
         "docs/overview/factory.html", "docs/design/factory-operating-model.html"]
BG = """() => { for (const e of [document.body, document.documentElement]) { const c = getComputedStyle(e).backgroundColor;
  if (c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent') return c; } return ''; }"""
THEME = "document.documentElement.getAttribute('data-theme')"
LABEL = "document.querySelector('.specter-theme').textContent"
WATCH = """window.__errors = []; document.addEventListener('securitypolicyviolation',
  e => window.__errors.push('CSP ' + e.violatedDirective + ' ' + e.blockedURI));"""


def opened(ctx, url, errors):
    pg = ctx.new_page()
    pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.add_init_script(WATCH)
    pg.goto(url, wait_until="load")
    return pg


def clean(pg, errors, name):
    errors += pg.evaluate("window.__errors")
    C.check(not errors, f"{name}: console or CSP errors: {errors[:3]}")


def follows_os(b, url, name):
    seen = {}
    for scheme in ("light", "dark"):
        ctx, errors = b.new_context(color_scheme=scheme, viewport={"width": 1280, "height": 900}), []
        pg = opened(ctx, url, errors)
        seen[scheme] = pg.evaluate(BG)
        C.check(pg.evaluate(THEME) is None, f"{name}: a saved choice before any click ({scheme})")
        C.check(pg.evaluate(LABEL) == ("dark theme" if scheme == "light" else "light theme"), f"{name}: label {pg.evaluate(LABEL)!r} under {scheme}")
        clean(pg, errors, name)
        ctx.close()
    C.check(seen["light"] and seen["light"] != seen["dark"], f"{name}: the background does not follow the OS: {seen}")
    C.ok(f"{name}: no saved choice follows the OS ({seen['light']} light, {seen['dark']} dark)")
    return seen


def flips(ctx, url, name, seen, errors):
    pg = opened(ctx, url, errors)
    pg.click(".specter-theme")
    C.check(pg.evaluate(THEME) == "light" and pg.evaluate(BG) == seen["light"], f"{name}: a click did not switch to light")
    C.ok(f"{name}: a click flips it to light ({pg.evaluate(BG)})")
    pg.reload(wait_until="load")
    C.check(pg.evaluate(THEME) == "light" and pg.evaluate(BG) == seen["light"] and pg.evaluate(LABEL) == "dark theme",
            f"{name}: the reload lost the choice")
    C.ok(f"{name}: a reload keeps it")
    return pg


def no_overflow(b, url, name):
    for w in (1280, 390):
        for scheme in ("light", "dark"):
            ctx = b.new_context(color_scheme=scheme, viewport={"width": w, "height": 900})
            pg = ctx.new_page()
            pg.goto(url, wait_until="load")
            C.check(overflow(pg) == 0, f"{name}: {w} {scheme}: {overflow(pg)} px wider than the viewport")
            ctx.close()
    C.ok(f"{name}: no overflow at 1280 and 390, light and dark")


def uncovered(b, url, name):
    for w in (1280, 390):
        pg = b.new_page(viewport={"width": w, "height": 800})
        pg.goto(url, wait_until="load")
        for y in (0, 900):
            pg.evaluate(f"window.scrollTo(0, {y})")
            C.check(not covered(pg), f"{name}: {w} at y {y}: the theme button covers {covered(pg)[:3]}")
        pg.close()
    C.ok(f"{name}: the theme button covers nothing at 1280 and 390, at the top or after a scroll")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=tempfile.mkdtemp(prefix="theme-proof-"))
    out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="theme-pages-"))
    subprocess.run([sys.executable, "-B", str(ROOT / "kit/scripts/spec_view.py"), "--specs", str(ROOT / ".specs"), "v240-one-look",
                    "--out", str(tmp / "spec.html")], cwd=str(ROOT), check=True, capture_output=True)
    pages = [(f.rsplit("/", 1)[-1], (ROOT / f).resolve().as_uri()) for f in FILES]
    pages += [("spec.html", (tmp / "spec.html").as_uri())]
    pages += [("gallery/" + p.name, p.resolve().as_uri()) for p in sorted((ROOT / "docs/design/gallery").glob("*.html"))]
    home = Path(tempfile.mkdtemp(prefix="tpp-"))
    sleeper = subprocess.Popen(["sleep", "900"])  # the live run's process, so the served page polls and swaps
    state, live, old, path = C.fixture(home, sleeper.pid)
    port = C.free_port()
    server = subprocess.Popen([sys.executable, "-B", "-c", C.SERVE, str(state), str(port), str(ROOT / "orchestrator")],
                              stdout=subprocess.PIPE, env={**os.environ, "HOME": str(home)})
    try:
        C.check(server.stdout.readline().strip() == b"ready", "the control room server did not start")
        base = f"http://127.0.0.1:{port}/"
        with sync_playwright() as p:
            b = p.chromium.launch()
            served(b, base, path, out)
            carried = b.new_context(color_scheme="dark", viewport={"width": 1280, "height": 900})  # one storage for the file pages
            for i, (name, url) in enumerate(pages):
                seen = follows_os(b, url, name)
                errors = []
                if i == 0:
                    pg = flips(carried, url, name, seen, errors)
                else:
                    pg = opened(carried, url, errors)
                    C.check(pg.evaluate(THEME) == "light" and pg.evaluate(BG) == seen["light"] and pg.evaluate(LABEL) == "dark theme",
                            f"{name}: the choice made on {pages[0][0]} did not carry here")
                    C.ok(f"{name}: the choice carries here from {pages[0][0]}")
                clean(pg, errors, name)
                C.ok(f"{name}: no console error or CSP violation")
                pg.close()
                no_overflow(b, url, name)
                uncovered(b, url, name)
            carried.close()
            b.close()
    finally:
        server.terminate()
        sleeper.terminate()
        shutil.rmtree(home, ignore_errors=True)
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"theme_proof: {C.steps} steps ok; screenshots in {out}")


def served(b, base, path, out):
    name = "control room"
    seen = follows_os(b, base, name)
    ctx, errors = b.new_context(color_scheme="dark", viewport={"width": 1280, "height": 900}), []
    pg = opened(ctx, base, errors)
    pg.screenshot(path=str(out / "control-room-1280-dark.png"))
    pg = flips(ctx, base, name, seen, errors)
    C.swap(pg, path)  # a journal line lands, the page fetches and swaps .wrap
    pg.wait_for_timeout(2500)
    C.check(pg.evaluate(THEME) == "light" and pg.evaluate(BG) == seen["light"] and pg.evaluate(LABEL) == "dark theme",
            f"{name}: the swap lost the choice or the label ({pg.evaluate(THEME)}, {pg.evaluate(LABEL)!r})")
    C.ok(f"{name}: the choice and the label survive the 2 s swap")
    pg.screenshot(path=str(out / "control-room-1280-light.png"))
    clean(pg, errors, name)
    C.ok(f"{name}: no console error or CSP violation")
    ctx.close()
    no_overflow(b, base, name)
    uncovered(b, base, name)


if __name__ == "__main__":
    main()
