"""The look check's unit cases (v240 REQ-V240-01 and -02): the state table, chip() and audit(). One `ok <name>` or
`FAIL <name>: <why>` line per case; exit 1 if any fails. Stdlib only; Python 3.8+. Task 8 adds the rendered surfaces."""
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit/scripts"))
import specter_style as S  # noqa: E402

failed = 0


class Skip(Exception):
    """A check that needs a browser and found none."""


HOSTILE = "<img src=x onerror=alert(1)>"


def case(fn):
    global failed
    try:
        fn()
        print("ok " + fn.__name__)
    except Skip as e:
        if os.environ.get("LOOK_REQUIRE_BROWSER") == "1":
            failed += 1
            print("FAIL %s: %s (LOOK_REQUIRE_BROWSER=1)" % (fn.__name__, e))
        else:
            print("SKIP " + str(e))
    except Exception:  # noqa: BLE001 - report any failure as one FAIL line
        failed += 1
        print("FAIL %s: %s" % (fn.__name__, traceback.format_exc().strip().splitlines()[-1]))
    return fn


@case
def should_draw_every_key_with_its_word():
    for key, (_, word, _) in S.STATES.items():
        c = S.chip(key)
        assert c.startswith('<span class="chip c-%s"><svg' % key) and c.endswith("</svg>%s</span>" % word), key
    assert len(S.STATES) >= 7 and S.STATES["dest"][1] == "delivered" and S.STATES["bad"][1] == "failed"


@case
def should_escape_the_detail_and_add_it_after_the_word():
    c = S.chip("done", HOSTILE)
    assert "<img" not in c and "&lt;img" in c and c.endswith("done · %s</span>" % S.html.escape(HOSTILE)), c


@case
def should_raise_on_a_key_outside_the_table():
    for bad in ("Succeeded", '"><script>', ""):
        try:
            S.chip(bad)
        except ValueError:
            continue
        raise AssertionError("no ValueError for %r" % bad)


@case
def should_draw_waiting_in_faint_and_ready_in_ink():
    w, r = S.chip("waiting"), S.chip("ready")
    assert "var(--faint)" in w and "var(--dim)" not in w, w
    assert "var(--ink)" in r and "var(--faint)" not in r, r
    assert "stroke-dasharray" in w and "stroke-dasharray" in r  # both still read as the to-do ring


@case
def should_draw_stopped_as_a_ring_with_a_slash_never_dashed():
    c = S.chip("stopped")
    assert "stroke-dasharray" not in c and "var(--faint)" in c and "<path" in c, c


@case
def should_list_every_key_in_style_md():
    md = (ROOT / "docs/design/style.md").read_text()
    missing = [k for k in S.STATES if "`%s`" % k not in md]
    assert not missing, missing


@case
def should_use_only_token_colours_and_real_star_states_in_the_table():
    for key, (star, _, colour) in S.STATES.items():
        assert colour in S.TOKENS["dark"] and colour in S.TOKENS["light"], (key, colour)
        assert S.STATES[star][0] == star, (key, star)  # an alias maps to one of the seven base states


NAVY = "#0b1530"


@case
def should_find_a_navy_hex_in_a_style_block_and_in_attributes():
    assert S.audit("<style>body{background:%s}</style>" % NAVY, "p.html")
    assert S.audit('<svg><rect fill="%s"/></svg>' % NAVY, "p.svg")
    assert S.audit('<rect stroke="%s"/>' % NAVY, "p.svg") and S.audit('<stop stop-color="%s"/>' % NAVY, "p.svg")
    assert S.audit('<div style="color:%s">x</div>' % NAVY, "p.html")
    assert S.audit(":root{--x:%s}" % NAVY, "site.css")


@case
def should_accept_token_values_and_ignore_issue_numbers_and_anchors():
    tok = S.TOKENS["dark"]["sky"]
    clean = ('<style>body{background:%s;color:var(--ink)}a:hover #beef{color:red}</style><p>see #343 and #bad</p>'
             '<a href="#i-ok">x</a><svg><use href="#i-ok"/><rect fill="%s"/><path fill="url(#g)"/></svg>' % (tok, tok.upper()))
    assert S.audit(clean, "p.html") == [], S.audit(clean, "p.html")


@case
def should_find_a_chip_word_outside_the_table():
    bad = '<span class="chip c-done"><svg></svg>Succeeded</span>'
    assert S.audit(bad, "p.html")
    assert S.audit('<span class="chip c-wat"><svg></svg>done</span>', "p.html")
    assert S.audit(S.chip("done", "merged") + S.chip("dest") + S.chip("proposed"), "p.html") == []


@case
def should_give_no_findings_on_a_clean_page():
    page = "<style>%s</style><p>%s</p>" % (S.css(), "".join(S.chip(k) for k in S.STATES))
    assert S.audit(page, "p.html") == [], S.audit(page, "p.html")


@case
def should_print_look_lines_and_exit_by_the_findings():
    cli = [sys.executable, "-B", str(ROOT / "kit/scripts/specter_style.py"), "audit"]
    with tempfile.TemporaryDirectory() as d:
        bad, good = Path(d, "bad.html"), Path(d, "good.html")
        bad.write_text("<style>a{color:%s}</style>" % NAVY)
        good.write_text(S.chip("done"))
        r = subprocess.run(cli + [str(bad), str(good)], capture_output=True, text=True)
        assert r.returncode == 1 and r.stdout.startswith("look: %s: " % bad) and "good.html" not in r.stdout, (r.stdout, r.stderr)
        assert subprocess.run(cli + [str(good)], capture_output=True, text=True).returncode == 0
        assert subprocess.run(cli + [d + "/missing.html"], capture_output=True, text=True).returncode == 2


def _report_page():
    """spec_report.py on a throwaway .specs with one feature per status; returns the page text."""
    import spec_report as R  # noqa: PLC0415 - after sys.path is set
    with tempfile.TemporaryDirectory() as d:
        feats = {"f-done": ("Done", None), "f-prog": ("In progress", None), "f-prop": ("Proposed", None),
                 "f-block": ("Blocked on something", None), "f-drop": ("Dropped", None), "f-new": (None, None)}
        for name, (st, _) in feats.items():
            fd = Path(d, ".specs", "features", name)
            fd.mkdir(parents=True)
            fd.joinpath("requirements.md").write_text("# %s\n\n%s\n## Requirements\n" % (name, "Status: %s\n" % st if st else ""))
        out = Path(d, "report.html")
        with contextlib.redirect_stdout(io.StringIO()):
            assert R.main(["--specs", str(Path(d, ".specs")), "--out", str(out)]) == 0
        return out.read_text()


@case
def should_render_each_report_status_as_its_own_chip():
    page = _report_page()
    for key in ("done", "in-progress", "proposed", "blocked", "dropped", "todo"):
        assert 'class="chip c-%s"' % key in page, key
    assert page.count('class="chip c-todo"') == 1, "Proposed or Dropped fell back to to do"
    assert "<td>Done</td>" not in page and 'class="warn">In progress' not in page


@case
def should_map_every_lint_status_to_a_table_key():
    import spec_lint  # noqa: PLC0415
    import spec_report as R  # noqa: PLC0415
    for name in [n for _, n in spec_lint.STATES] + ["Not started"]:
        assert R.STATUS_KEY[name] in S.STATES, name


@case
def should_wear_the_look_and_stay_script_free_and_url_free():
    page = _report_page()
    assert "<script" not in page and "http://" not in page and "https://" not in page
    assert S.css() in page and "@font-face" in page and "--fill-neutral" in page
    assert S.audit(page, "report.html") == [], S.audit(page, "report.html")
    assert ".bar i{display:block;height:100%;background:var(--done)}" in page



# --- task 8: rendered surfaces, the file scan, the generators, layout (design.md "The look check") ---
SURFACES = None

# Dated records and history, not surfaces: the audit would only report what they were drawn with.
EXEMPT = {
    "docs/retro/": "dated retro records",
    "docs/research/": "dated research records",
}
SKIP_DIRS = {"node_modules", ".shots", ".git", ".claude"}
GENERATORS = [["kit/scripts/specter_style.py", "check"], ["docs/design/docs_diagrams.py", "check"],
              ["docs/design/gallery/build.py", "check"]]
LAYOUT_PAGES = ["docs/design/gallery/index.html", "docs/overview/factory.html", "kit/docs/org-chart.html"]
# Elements meant to scroll sideways, by page name ("*" = every page); anything else wider than itself is a bug.
SCROLLERS = {"*": ["pre", ".scroll"], "report.html": ["section.flight"],  # only In flight (branch and worktree paths) scrolls inside its card
             "factory.html": [".fig", "nav.rail"]}  # wide figures, and the phone's tab strip
INNER_JS = """sel => [...document.querySelectorAll('body *')].filter(e => !e.closest('svg') && !e.closest(sel)
  && e.scrollWidth - e.clientWidth > 1)
  .map(e => e.tagName.toLowerCase() + (typeof e.className === 'string' && e.className ? '.' + e.className : '') + ' ' + e.scrollWidth + '>' + e.clientWidth)"""
# shortcut: one browser measures every page (tests/shots.py would launch one per page, ~4 s each); it shares overflow() but
# not the broken-image check or the PNGs, upgrade if a surface needs them
LAYOUT_PY = """import json, sys
sys.path.insert(0, sys.argv[3])
from shots import overflow  # the one page-overflow measurement, shared with tests/shots.py
from playwright.sync_api import sync_playwright
out = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for f, sel in json.loads(sys.argv[1]):
        for w in (390, 1280):
            for theme in ('light', 'dark'):
                pg = b.new_page(viewport={'width': w, 'height': 800}, color_scheme=theme)
                pg.goto('file://' + f, wait_until='load')
                pg.evaluate('document.fonts.ready')
                tag = '%s %d %s' % (f.rsplit('/', 1)[-1], w, theme)
                if overflow(pg):
                    out.append(tag + ': page wider than the viewport by %d px' % overflow(pg))
                if w == 390:
                    hits = pg.evaluate(sys.argv[2], sel)
                    if hits:
                        out.append(tag + ': element wider than itself: ' + ', '.join(hits[:5]))
                pg.close()
    b.close()
print(json.dumps(out))
"""


DEMO_NOW = 1798200194  # #834: a clock whose axis ticks put a label at the right edge (it overflowed 242>232 at 390 px)


def surfaces():
    """The board demo at a fixed clock, this feature's spec page and the spec report, rendered once into a temp folder."""
    global SURFACES
    if SURFACES is None:
        d = Path(tempfile.mkdtemp(prefix="look_check_"))
        sys.path.insert(0, str(ROOT / "orchestrator"))
        import board  # noqa: PLC0415
        with contextlib.redirect_stdout(io.StringIO()):
            board.demo(d, now=DEMO_NOW)
            b = board.demo_model(DEMO_NOW)  # and one story's page, its long state line included (v470)
            s = next(s for s in b["lanes"] if s["esc"])
            s = {**s, "held": "over budget, and then a reason long enough to wrap at any width: " + "orch/pay-198-currency-rounding/integration " * 4,
                 "why": "held"}
            tasks = [board.board_journey.follow(r, None, calls=False) for r in s["tasks"]]
            (d / "board-story.html").write_text(board.board_view.render({**b, "lane": s, "timelines": tasks}))
            for cmd in (["spec_view.py", "--specs", ".specs", "v240-one-look", "--out", str(d / "spec.html")],
                        ["spec_report.py", "--specs", ".specs", "--out", str(d / "report.html")]):
                subprocess.run([sys.executable, "-B", str(ROOT / "kit/scripts" / cmd[0])] + cmd[1:], cwd=str(ROOT), check=True,
                               capture_output=True)
        SURFACES = {"board-demo.html": d / "board-demo.html", "board-story.html": d / "board-story.html",
                    "spec.html": d / "spec.html", "report.html": d / "report.html"}
    return SURFACES


def scan_files():
    out = []
    for top in ("docs", "kit/docs"):
        for dp, dn, fn in os.walk(ROOT / top):
            dn[:] = sorted(x for x in dn if x not in SKIP_DIRS)
            out += [str(Path(dp, f).relative_to(ROOT)) for f in sorted(fn) if f.endswith((".svg", ".html", ".css"))]
    return [f for f in out if not any(f.startswith(e) for e in EXEMPT)]


def playwright_py():
    cands = [os.environ.get("SPECTER_PLAYWRIGHT_PY"), str(Path.home() / ".specter-run/venv-playwright/bin/python"), sys.executable]
    for c in cands:
        if c and Path(c).exists() and subprocess.run([c, "-c", "import playwright"], capture_output=True).returncode == 0:
            return c
    return None


def layout(py, pages):
    """Findings: a page wider than its viewport at 390 or 1280 px, or an element wider than itself (over 1 px) at 390 px,
    light and dark, outside the intended scrollers. One browser for all pages."""
    todo = [[str(Path(p).resolve()), ", ".join(SCROLLERS["*"] + SCROLLERS.get(Path(p).name, []))] for p in pages]
    r = subprocess.run([py, "-c", LAYOUT_PY, json.dumps(todo), INNER_JS, str(ROOT / "tests")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-300:]
    return json.loads(r.stdout.strip().splitlines()[-1])



@case
def should_render_and_audit_every_surface():
    for name, path in surfaces().items():
        found = S.audit(path.read_text(), name)
        print("  read surface %s (%d bytes)" % (name, path.stat().st_size))
        assert not found, (name, found)


@case
def should_audit_every_svg_html_and_css_under_docs():
    files = scan_files()
    assert any(f.endswith("gallery/index.html") for f in files) and any(f.endswith(".svg") for f in files), files[:3]
    bad = {}
    for f in files:
        found = S.audit((ROOT / f).read_text(), f)
        if found:
            bad[f] = found[0]
    for f in files:
        print("  read " + f)
    assert not bad, bad
    for ex in EXEMPT:
        assert not any(f.startswith(ex) for f in files) and (ROOT / ex).exists(), ex


@case
def should_flag_a_single_quoted_colour_attribute():
    assert S.audit("<rect fill='%s'/>" % NAVY, "p.svg")


@case
def should_pass_every_generator_check():
    for cmd in GENERATORS:
        r = subprocess.run([sys.executable, "-B"] + cmd, cwd=str(ROOT), capture_output=True, text=True)
        assert r.returncode == 0, (cmd, r.stdout[-300:], r.stderr[-300:])


@case
def should_draw_the_roadmap_after_the_next_release_and_from_loose_bullets():
    sys.path.insert(0, str(ROOT / "docs/design"))
    import docs_diagrams as D
    md = (ROOT / "docs/roadmap.md").read_text().splitlines(True)
    at = md.index("## Shipped\n")
    a = next(i for i in range(at, len(md)) if md[i].startswith("|"))
    z = next(i for i in range(a, len(md)) if not md[i].startswith("|"))  # the live table, swapped for twelve dated releases
    table = ["| Release | Date | What it added |\n", "|---|---|---|\n"] + [f"| 0.{i}.0 | 2026-11-{i:02d} | r{i} |\n" for i in range(1, 13)]
    md = "".join(md[:a] + table + md[z:])
    for a, b in [("- Parallel builders: up to three", "- Parallel builders, up to three"),  # a Next bullet with no colon
                 ("alone (#543, parked for now).\n", "alone.\n")]:  # a 1.0 bullet with no ref
        assert md.count(a) == 1, a
        md = md.replace(a, b)
    done = 'r="7" fill="%s"' % S.TOKENS["dark"]["done"]
    pending = md.replace("| r12 |\n", "| r12 |\n| 0.13.0 | on `main`, release pending | p |\n")
    for page, now, drawn in ((md, "2026-11-12", 10), (pending, "on main, release pending", 10)):
        out = D.timeline(page)
        assert "(None)" not in out and "Parallel builders, up to three" in out, out[-400:]
        # every dated release counts, the newest too, whether or not a release is pending
        assert "Shipped: 12 releases, 2026-11-01 to 2026-11-12, the last ten drawn" in out and now in out, out[:600]
        assert out.count(done) == drawn, "the strip draws the last ten releases"
        assert out.count(">0.12.0</text>") == 1, "the newest release is drawn once, in the strip or as now"
    try:
        D.timeline(md.replace("alone.\n", "alone.\n- One bullet too many for the card.\n"))
        raise AssertionError("an overflowing card drew")
    except ValueError as e:
        assert "7 fit" in str(e), e


@case
def should_fail_on_a_planted_off_token_fill_in_a_copy_of_a_surface():
    page = surfaces()["spec.html"].read_text()
    assert S.audit(page, "x") == []
    planted = page.replace("<body", '<svg><rect fill="#123456"/></svg><body', 1)
    assert planted != page and any("#123456" in f for f in S.audit(planted, "x")), "planted fill not found"


@case
def should_fail_the_layout_check_on_a_planted_600px_block_and_an_inner_overflow():
    py = playwright_py()
    if not py:
        return  # the next case prints the one SKIP (or the FAIL under LOOK_REQUIRE_BROWSER=1)
    head = "<!doctype html><meta charset=utf-8><body>"
    box = '<div class="%s" style="width:100px;overflow:hidden"><div style="width:300px">x</div></div>'
    with tempfile.TemporaryDirectory() as d:  # one browser for the three plants
        pages = {"wide": head + '<div style="width:600px;height:20px">x</div>', "inner": head + box % "card",
                 "scroller": head + box % "scroll"}
        for name, text in pages.items():
            Path(d, name + ".html").write_text(text)
        found = layout(py, [Path(d, n + ".html") for n in pages])
    assert any(f.startswith("wide.html") and "page wider" in f for f in found), "page overflow went unseen"
    assert any(f.startswith("inner.html") and "element wider" in f for f in found), "inner overflow went unseen"
    assert not any(f.startswith("scroller.html") for f in found), "an intended scroll container was flagged"


# #829: every HTML page specter ships carries the one picker; the spec report stays script-free (its own case above)
THEMED = ["docs/overview/deck/specter-overview.html", "docs/overview/task-flow.html", "kit/docs/org-chart.html",
          "docs/overview/factory.html", "docs/design/factory-operating-model.html"]
THEME_PY = """import json, sys
from playwright.sync_api import sync_playwright
SKY = "getComputedStyle(document.documentElement).getPropertyValue('--sky').trim()"
THEME = "document.documentElement.getAttribute('data-theme')"
SWAP = "() => {var w = document.querySelector('.wrap'), n = w.cloneNode(true); n.querySelector('.specter-theme').textContent = 'x'; w.replaceWith(n);}"
out = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for f in json.loads(sys.argv[1]):
        ctx = b.new_context(color_scheme='dark')
        pg, name = ctx.new_page(), f.rsplit('/', 1)[-1]
        pg.goto('file://' + f, wait_until='load')
        dark, said = pg.evaluate(SKY), pg.inner_text('.specter-theme')
        pg.click('.specter-theme')
        if said != 'light theme' or pg.evaluate(THEME) != 'light' or pg.evaluate(SKY) == dark:
            out.append(name + ': a click on %r did not switch to light' % said)
        pg.reload(wait_until='load')
        if pg.evaluate(THEME) != 'light' or pg.evaluate(SKY) == dark or pg.inner_text('.specter-theme') != 'dark theme':
            out.append(name + ': the choice or its label did not survive a reload')
        if name == 'board-demo.html':  # the served control room swaps .wrap every 2 s: the new button gets its label
            pg.evaluate(SWAP)
            pg.wait_for_timeout(50)
            if pg.evaluate(THEME) != 'light' or pg.inner_text('.specter-theme') != 'dark theme':
                out.append(name + ': the choice or its label did not survive a swap of .wrap')
        ctx.close()
    b.close()
print(json.dumps(out))
"""


def themed_pages():
    gallery = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "docs/design/gallery").glob("*.html"))
    return {**{p: ROOT / p for p in THEMED + gallery}, **{n: p for n, p in surfaces().items() if n != "report.html"}}


@case
def should_carry_the_one_theme_picker_on_every_page_specter_ships():
    pages = themed_pages()
    assert len(pages) > len(THEMED) + 2, sorted(pages)
    for name, path in pages.items():
        html = path.read_text()
        assert html.count(S.theme_script()) == 1, name
        rest = html.replace(S.theme_script(), "")  # no second switch beside it (task-flow kept its own, #829 review)
        assert not re.search(r"dataset\.theme|setAttribute\(\s*['\"]data-theme", rest), name


@case
def should_switch_the_theme_on_a_click_and_keep_it_across_a_reload():
    py = playwright_py()
    pages = [ROOT / p for p in THEMED] + [surfaces()[n] for n in ("board-demo.html", "spec.html")]
    if not py:
        raise Skip("theme: no Playwright, %d pages unchecked" % len(pages))
    r = subprocess.run([py, "-c", THEME_PY, json.dumps([str(p.resolve()) for p in pages])], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-400:]
    bad = json.loads(r.stdout.strip().splitlines()[-1])
    assert not bad, bad


# #834: the picker's button covers no text, link or image, at the top of the page or after a scroll, at 390 and 1280 px
COVER_PY = """import json, sys
sys.path.insert(0, sys.argv[2])
from shots import covered  # the one cover measurement, shared with tests/theme_proof.py
from playwright.sync_api import sync_playwright
out = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for f in json.loads(sys.argv[1]):
        for w in (390, 1280):
            pg = b.new_page(viewport={'width': w, 'height': 800}, color_scheme='light')
            pg.goto('file://' + f, wait_until='load')
            pg.evaluate('document.fonts.ready')
            for y in (0, 900):
                pg.evaluate('window.scrollTo(0, %d)' % y)
                hits = covered(pg)
                if hits:
                    out.append('%s %d at y %d: the theme button covers %s' % (f.rsplit('/', 1)[-1], w, y, ', '.join(hits[:3])))
            pg.close()
    b.close()
print(json.dumps(out))
"""


@case
def should_keep_the_theme_button_off_every_text_link_and_image():
    py = playwright_py()
    pages = [ROOT / p for p in THEMED] + [surfaces()[n] for n in ("board-demo.html", "spec.html")]
    if not py:
        raise Skip("theme button: no Playwright, %d pages unchecked" % len(pages))
    r = subprocess.run([py, "-c", COVER_PY, json.dumps([str(p.resolve()) for p in pages]), str(ROOT / "tests")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-400:]
    bad = json.loads(r.stdout.strip().splitlines()[-1])
    assert not bad, bad


@case
def should_have_no_overflow_on_any_surface_at_390_and_1280_light_and_dark():
    py = playwright_py()
    pages = list(surfaces().values()) + [ROOT / p for p in LAYOUT_PAGES]
    if not py:
        raise Skip("layout: no Playwright, %d pages unchecked" % len(pages))
    for pg in pages:
        print("  layout " + pg.name)
    bad = layout(py, pages)
    assert not bad, bad

print("look_check: %d failed" % failed)
sys.exit(1 if failed else 0)
