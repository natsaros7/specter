# Visual overview

Diagrams, screenshots from real runs, and a slide deck for specter. Diagrams, pages, the deck and the screenshots use the one specter look (palette C, light and dark) from [`docs/design/style.md`](../design/style.md); the terminal screenshots are real output, only coloured. Releases 0.6.0 to 0.14.0 are shipped (0.14.0 takes a picked card to a story PR: task PRs merge into the story's integration branch at the bar, `organize.py` carries the card from spec to a filled draft story PR, plus visual spec review, the one look and first-try handover). Stage 4 is built but off: the `none` human setting stays off until it is verified live. R3 stands at 14 of 20. Next, in 0.15.0: the org runs itself (#597), every seat of the org chart in code, the operations manager (v260) first, then parallel builders (#332).

## Diagrams

[`factory.html`](factory.html): the factory told in seven short chapters (2026-11-30), one diagram each: the idea, one task minute by minute from the container trial, the box, when it gets stuck, how it learns (sprint loop and retro board), where we are on the ladder, what is next. A rail on the left (a strip on phones) moves between them.

[`factory-appendix.html`](factory-appendix.html): the reference behind the story: the stage table, the pain table, the direction check, scaling to a team and docs mode. [`factory.css`](factory.css) is the style both pages share.

[`factory-cast.svg`](factory-cast.svg): the ten roles of the factory's company and who each reports to.

[`factory-flow.svg`](factory-flow.svg): one task through the line, the escalation ladder as its exit.

![Spec-first workflow: GO, install, setup interview, then spec, implement, gates, review, human check, sync](workflow.svg)

`workflow.svg`: the one-time setup and the loop every change follows.

![Trust layer (drawn at 0.8.0): tiers and guardrails give a label, gates, review and verification feed a readiness verdict, evidence flows back from merged history](trust-layer.svg)

`trust-layer.svg`: how a change is judged, and how merged history reports which tier earned more autonomy. Drawn at 0.8.0; it does not yet show the 0.9.0 human values `required`, `spot` and `none`.

![Specter on the Kiro stage ladder, 2026-12-14: stage 3 shipped, stage 4 built but off, stage 5 begun; releases 0.6.0 to 0.14.0, review scaling, orchestrator slice 1, R1, R2, R3 runs 1 to 3, the operating model, the manager seats and 0.14.0 (card to story PR) landed; 0.15.0, the org runs itself, now](roadmap.svg)

`roadmap.svg`: what has landed against the Kiro five-stage ladder, as of 2026-12-14 (0.14.0). Drawn by `docs/design/docs_diagrams.py`; redrawn at each release or milestone.

![The factory's company: ten roles and who reports to whom](../img/org-chart.svg)

`../img/org-chart.svg`: the ten roles, their tiers and which seats are filled.

![The escalation ladder and the two merge levels](../img/ladder.svg)

`../img/ladder.svg`: station, manager, Board, Maintainer; the tripwire; task PRs merged at the bar, story PRs by the Maintainer.

![How the factory learns: wave retro, story retro, rule to gate, gate inspection](../img/learning-loop.svg)

`../img/learning-loop.svg`: how retros turn a recurring problem into a scripted check.

## Screenshots

Every screenshot comes from a command run on the acme-shop example in a sandbox built with the recipe in [`examples/acme-shop/README.md`](../../examples/acme-shop/README.md). The raw text sits next to each PNG. `tiers-staged`, `tiers-range`, `ready` and `evidence` were re-captured at 0.10.0 (new reason lines, `- relabelled:`, the `none` size and complexity rules); `tiers --check` and `gates` are from 0.8.0, and their output has not changed since; the spec report was regenerated on 2026-12-11 (0.13.0). Absolute paths are replaced by `~`.

| Screenshot | Command | Raw text |
|---|---|---|
| ![spec report](screenshots/07-spec-report.png) | `spec_report.py`, page opened in headless Chrome | [txt](screenshots/07-spec-report.txt) |
| ![tiers check](screenshots/01-tiers-check.png) | `tiers.py --check` | [txt](screenshots/01-tiers-check.txt) |
| ![staged label](screenshots/02-tiers-staged.png) | `tiers.py` on a staged `pom.xml` change | [txt](screenshots/02-tiers-staged.txt) |
| ![range label](screenshots/03-tiers-range.png) | `tiers.py --range main...HEAD` | [txt](screenshots/03-tiers-range.txt) |
| ![gates](screenshots/04-gates.png) | `gates.py` | [txt](screenshots/04-gates.txt) |
| ![ready](screenshots/05-ready.png) | `ready.py --range main...HEAD --pr pr.md` ([PR text](screenshots/05a-pr-text.txt)) | [txt](screenshots/05-ready.txt) |
| ![evidence](screenshots/06-evidence.png) | `tiers.py --evidence` | [txt](screenshots/06-evidence.txt) |

Sandbox changes you should know about, since the screenshots depend on them:

- `merged_ref` is set to `main`, so staged and range labels have a base.
- The Gates table is cut to the two script rows (G4, G5) because the Maven gates need JDK 21.
- Evidence thresholds are small (min merged 3, human-caught max 50%) so nine demo commits can show `eligible` and `breach`.
- The history has `Human-Findings: 0` trailers on the domain commits (the routine tier is `none`, so it carries none) and one `git revert`. The PR text (with `rounds:` and `complexity: trivial`), including the reviewer model ids, is written by hand as demo input; only the scripts' output is real.
- The terminal PNGs are the captured text rendered into a dark HTML page (redrawn in palette C on 2026-12-11, text unchanged). The spec report is the real page, generated from the acme-shop example.

## Deck

[`deck/specter-overview.html`](deck/specter-overview.html) is the one deck, hand-built: 16 slides at 1920 by 1080 on desktop, one column of cards on a phone (nothing scrolls sideways at 390 px), light or dark by the reader's setting. [`deck/specter-overview.pdf`](deck/specter-overview.pdf) is exported from it (2026-12-11, 16 pages, cream light look; not re-exported for 0.14.0, so its cover and roadmap still say 0.13.0). The colours come from `kit/scripts/tokens.json` through `python3 docs/design/docs_diagrams.py`; the rest of the HTML is edited by hand.

Open the deck: `open docs/overview/deck/specter-overview.html`. Export the PDF (needs Playwright for Python; the page's print rule sets one slide per page):

```bash
python3 - <<'PY'
from pathlib import Path
from playwright.sync_api import sync_playwright
src = Path("docs/overview/deck/specter-overview.html").resolve()
with sync_playwright() as p:
    page = p.chromium.launch().new_page(viewport={"width": 1920, "height": 1080}, color_scheme="light")
    page.goto(src.as_uri(), wait_until="networkidle")
    page.pdf(path=str(src.with_suffix(".pdf")), width="1920px", height="1080px", print_background=True, prefer_css_page_size=True)
PY
pdfinfo docs/overview/deck/specter-overview.pdf | grep Pages   # 16
```

## Redrawing the screenshots

The six terminal PNGs are drawn from their `.txt` captures at their current size (`WIDTH` and `HEIGHT` are the PNG's pixels divided by 2) and shot at 2x with a transparent surround, in the dark look:

```bash
python3 docs/design/terminal_shot.py docs/overview/screenshots/04-gates.txt 760 288 > frame.html
# Playwright: viewport WIDTH x HEIGHT, device_scale_factor=2, color_scheme="dark", set_content(frame),
# screenshot(omit_background=True, clip={"x": 0, "y": 0, "width": WIDTH, "height": HEIGHT})
```

`07-spec-report.png` is the real report of the `examples/acme-shop` specs, copied to a scratch folder with its own `git init` so the "In flight" card holds no path of the host, shot at 1200 by 1100, dark:

```bash
cp -R examples/acme-shop "$TMPDIR/acme-shop" && git -C "$TMPDIR/acme-shop" init -q -b main && git -C "$TMPDIR/acme-shop" add -A \
  && git -C "$TMPDIR/acme-shop" -c user.name=demo -c user.email=demo@example.com commit -qm init
python3 kit/scripts/spec_report.py --specs "$TMPDIR/acme-shop/.specs" --out "$TMPDIR/report.html"
```

Before each shot, check that the page's HTML holds none of `/Users/`, `/home/`, `/private/` and `.specter-run`, then read the PNG.
