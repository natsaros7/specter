# v240 One look: every page and picture specter draws wears palette C, and a gate keeps it — Requirements

Status: Done 2026-12-11 (story PR #579 to main; 9 task PRs #569 to #574, #576 to #578 merged at the bar; M1 to M3 and Q1 a, Q2 b decided by the maintainer, P1 to P8 by the planner)
Tracker: #539 (story), part of #343 (goal); task issues filed on approval (`track.py file --kind task`). Branch
`spec/v240-one-look`; story branch `story/one-look/integration`. Size M: one shared module change, two renderers, a
generator extended, a gallery moved in, one check and its gate line, a docs refresh.

## Why

The maintainer, 2026-12-11, on #539: "make sure everything we create has the same look and feel", then, of the
palette: "i approve the style. use this. option C both light and dark options. and use it for anything visual on
specter". v230 task 8 (#547) put the shared module in the kit and the spec page in palette C. The rest did not follow.

Measured on `main` at `61d023f`, 2026-12-11:

- **The board is GitHub Primer.** `orchestrator/board_view.py` (lines 263-273 at `61d023f`, moved by this feature)
  defines its own light and dark palette (`--canvas:#fff`, `--ok:#1a7f37`, ...). Its state words are its own:
  `orchestrator/board_view.py` (line 14 at `61d023f`: "Running", "Escalated", "Stale") and
  `orchestrator/board_view.py` (line 16 at `61d023f`: "Succeeded", "Failed", "Not reached"). No Hand font, no pen, no stars. The file is pinned at 423 lines against a
  400 budget: `.specs/spec-kit.json` (line 19 at `61d023f`).
- **The spec report is navy.** `kit/scripts/spec_report.py` (lines 20-27 at `61d023f`, replaced by this feature)
  copies the pre-C hex values inline and loads no font. Every installed project ships it.
- **Static pages keep the old palette.** `docs/overview/factory.css`, the hand-built deck
  `docs/overview/deck/specter-overview.html` and `kit/docs/org-chart.html` (installed with the kit) carry the navy
  token block. Two point at a moved file: `docs/overview/factory.css` (line 1 at `61d023f`: "Tokens come from
  docs/design/tokens.json") and the deck (line 5 at `61d023f`: "Tokens: docs/design/tokens.json via specter_style.py
  css"); the tokens moved to `kit/scripts/` in #547. `org-chart.html` has no token comment.
  `docs/design/factory-operating-model.html` has no token block: a `--color-*` root of five values (lines 11-15), two CSS rules (`table`, `th, td`, lines 31-32)
  adding `#141b3c` and `#2b3767`, and 195 `fill` and `stroke` hex attributes on 168 lines of its inline SVG (seven
  distinct values, all from the old navy palette (including its accent #ffc75e)), drawn for a dark panel.
- **Three SVGs are drawn by hand in the old palette.** `docs/overview/trust-layer.svg` and `workflow.svg` (and their
  Slidev copies under `docs/overview/deck/public/diagrams/`) hold nine navy colours each. Every off-token colour in
  them maps one to one, by token name, to a navy token (checked with a script against `docs/design/tokens.json` at `3e84855`).
- **The logo generator reads its own output.** `docs/design/docs_diagrams.py` (lines 637-643 at `61d023f`) opens `docs/assets/specter-logo.svg`
  and replaces the original brand hexes (`#1F2A5A`, ...) with tokens. After the first run those hexes are gone, so the
  navy values it wrote (`#0e1430`, `#e6f2ff`, `#bcd6ff`) stay forever and `docs_diagrams.py check` still exits 0.
  `docs/design/docs_diagrams.py` (lines 646-653 at `61d023f`) embeds that ghost, so `docs/assets/social-preview.svg` is partly navy too.
  The 12-11 scope comment on #539 counted social-preview as done; it is not.
- **The roadmap picture shows the old plan.** `docs/design/docs_diagrams.py` (lines 485-529 at `61d023f`) draws "Manager seats" as now and
  #368 and #331 as next; #343's Roadmap (recalibrated 2026-12-11) has 0.13.0 released, 0.14.0 "card to story PR"
  current, then 0.15.0 "scale and see" and 1.0 "any repo".
- **Two words for one state, and free words on chips.** `kit/scripts/specter_style.py` (line 154 at `61d023f`) takes
  any word in `chip()`; `glyph()` (line 133 at `61d023f`, the `ALIAS` map) draws `waiting` in `dim`, which style.md reserves for decoration. The gallery
  decision on #539 (point 3) says waiting is the to-do ring in `faint`.
- **Nothing checks the look.** `tests/gates.sh` (line 73 at `61d023f`, G4) runs no style check; neither `specter_style.py check` nor
  `docs_diagrams.py check` runs in any gate (#389 was folded into #507, still open). An inventory script over every
  `.svg`, `.html` and `.css` in the repo found off-token colours in 15 files.
- **Screenshots miss the dark theme and overflow.** `tests/shots.py` (lines 48-58 at `61d023f`) shoots each width once, in Playwright's
  default light scheme, and never measures `scrollWidth`. Retro 5 (2026-12-11): a screenshot read by eye, not a test,
  caught a 390 px overflow.
- **The browser proof points at a deleted branch.** `tests/spec_view_proof.py` (line 178 at `61d023f`) defaults
  `--v200-ref` to `origin/story/integration-publishing/integration`, deleted at the v200 close-out; v200 is on main
  since #545, so a run by hand on main shoots the v230 page and then fails on the missing ref, before the v200 page
  and the browser steps (Retro 5, 2026-12-11).
- **The reference lives outside the repo.** The approved gallery is local (`~/.specter-run/status/style-gallery/`:
  `build.py` 1110 lines, nine pages, 32 MB of PNGs). It still carries the A, B and navy palette switch, a validator
  path under `/private/tmp`, and one private project name.
- **The colour-blind gap is closed by C.** The #539 comment about `bad` and `now` (deutan ΔE 1.9) measured the navy
  light set. Palette C, measured with the dataviz validator on 2026-12-11 (status set, all pairs, against `sky`):
  worst CVD ΔE 8.7 in light (protan) and 9.3 in dark (deutan), both over the 8 floor. No token change is needed
  (design.md P5).

## User story

As the maintainer, I want every page, picture and deck specter makes to wear the one look I approved, light and dark,
with each state shown the same way everywhere, so that I read the factory at a glance and nothing drifts back.

## Requirements

Terms: **the module** is `kit/scripts/specter_style.py` with `tokens.json` and `fonts/` beside it. **A surface** is a
page or picture specter writes: the factory board, the spec report, the spec page, the static pages and SVGs under
`docs/` and `kit/docs/`, the deck and the gallery. **The table** is the module's state table (design.md "One
vocabulary").

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V240-01] | **One state table drives every star, word and colour.** The module SHALL hold one table: seven star states (done, fell, now, to do, reached its star, waiting for a human, stopped), each with one word, one glyph and one colour token, plus the named aliases design.md "One vocabulary" lists (each an existing star state, its own word, and its surface). `chip(key, detail=None)` SHALL draw the glyph and the table's word, then ` · <detail>` when given, both escaped; a key not in the table SHALL raise `ValueError`. `waiting` SHALL draw the to-do ring in `faint` (was `dim`) and `ready` in `ink` (was `faint`), as the #539 gallery call 3 says. `docs/design/style.md` SHALL show the table. | `tests/look_check.py` unit cases: every key draws its word; a detail is escaped (`<img onerror>`); an unknown key raises; `waiting` holds `var(--faint)` and no `var(--dim)`; `ready` holds `var(--ink)`; the style.md table lists every key in the module's table. |
| [REQ-V240-02] | **An audit finds off-token colours and words outside the table.** `audit(text, path)` in the module SHALL return one finding per colour in a colour context (CSS declarations and custom properties, and SVG `fill`, `stroke`, `stop-color`, `color` and `style` attributes) whose hex is no value in `tokens.json`, and per `chip` whose word is not the table's word for its key. Issue numbers (`#343`), fragment links (`#i-ok`) and text are never colours. `specter_style.py audit FILE...` SHALL print `look: <file>: <finding>` lines and exit 1 on any. | unit cases: a navy hex in a `<style>` block and in a `fill` attribute are found; `#343` in text and `href="#i-ok"` are not; a chip reading `Succeeded` is found; a clean page gives none. |
| [REQ-V240-03] | **G4 fails a surface that leaves the look.** `tests/look_check.py` SHALL render the board (the `--demo` data), the spec page of this feature and the spec report of `.specs` into a temporary folder, audit them and every `.svg`, `.html` and `.css` under `docs/` and `kit/docs/` except the paths design.md "The look check" exempts with a reason, and run `specter_style.py check`, `docs_diagrams.py check` and the gallery's `check`. G4 SHALL run it. | `sh tests/gates.sh --only G4` exits 0; look_check's own red case (an off-token hex written into a temporary copy of one surface) fails; each exempt path is named with its reason in the script. |
| [REQ-V240-04] | **The factory board takes the gallery's layout and look, light and dark.** The maintainer, 2026-12-11 (design.md Q2 b). The board SHALL show the gallery's board page: a header with the live state, the rail of runs with `chip()` states, the selected run as a constellation (one star per step, rows by round; walked, ahead and fell-back paths; the one live step as the `now` star; a vertical path under 640 px), Waiting on you as escalation cards with a "Do this" box and the gate trail per round, and the cast (Planner, Builder, Inspector, Gates & tools, the roster of `kit/roles/README.md`; Architect and Foreman are retired names) with their states. Colours, fonts and radius SHALL come from the module; words from the table. The side panel, hash selection, the no-script fallback, refresh rates, the live tick, escaping, the queue pane and both scripts SHALL keep working; the CSP SHALL add `font-src data:` and nothing else. | `orchestrator/tests/board_sky_test.py` (retired in v380) (positions, path styles, one `now` star, no label over a star or label, hostile labels escaped, the vertical path); the board section, rewritten by the controller for the new markup with the same behaviours, and `sh tests/gates.sh --only G6` exit 0; the page passes the audit; scripted screenshots of `board --demo`, light and dark, at 1280 and 390 px, with `scrollWidth` equal to the viewport width (`tests/shots.sh` rc 0). |
| [REQ-V240-05] | **The spec report wears the look.** `kit/scripts/spec_report.py` SHALL import the module for its CSS and font, and show each feature's status as `chip()` (design.md "One vocabulary": Proposed is waiting for a human). The page SHALL stay script-free, offline and escaped, with the same sections and rows. | `tests/look_check.py`, red first: a fixture `.specs` with one feature per status renders `c-done`, `c-in-progress`, `c-proposed` (never `c-todo`), `c-blocked`, `c-dropped` and `c-todo` for Not started, each with its table word; the citations and lint selftest sections pass unchanged; the page passes the audit; scripted screenshots of the report on `.specs`, light and dark, at 1280 and 390 px, with no horizontal overflow. |
| [REQ-V240-06] | **Static pictures and pages are drawn from the tokens.** `docs/design/docs_diagrams.py` SHALL fill hand-written templates (the trust-layer, workflow and logo SVGs, and the operating-model page, dark only) with token values by name, and rewrite the token block between two marker comments in each listed static page (`factory.css`, the deck, `kit/docs/org-chart.html`) from `css()` and `font_face()`; `check` SHALL cover all of them and name each stale file. No output reads its own previous output. | `python3 docs/design/docs_diagrams.py check` exits 0; changing one token value and running `docs_diagrams.py` changes every listed file, and `check` before that run exits 1; every listed file passes the audit; screenshots of all nine changed files at 1280 and 390 px, light and dark, with no horizontal overflow. |
| [REQ-V240-07] | **The roadmap picture tells today's roadmap.** `roadmap.svg` SHALL show #343's releases as of 2026-12-11 (0.13.0 released, 0.14.0 card to story PR current with its stories, 0.15.0 scale and see, 1.0 any repo) and the Kiro stage band, with no private name, and keep `today (<VERSION>)`. | `docs_diagrams.py check` exits 0; the G4 overview line still finds `today (` and the version; a reviewer reads the picture against #343's Roadmap table. |
| [REQ-V240-08] | **The approved gallery lives in the repo, palette C only.** `docs/design/gallery/` SHALL hold `build.py` and the pages it writes: the eight surfaces and the system page, palette C, light and dark with the theme switch, no palette switch, no validator call, no screenshots folder, no private name. `build.py check` SHALL exit 1 when a page differs from what it would write. `docs/design/style.md` SHALL point to the gallery as what good looks like. | `python3 docs/design/gallery/build.py check` exits 0; `grep` finds no `data-palette`, no `/private/tmp` and no private project name in the folder; every page passes the audit; style.md links the gallery. |
| [REQ-V240-09] | **Screenshots prove both themes and no overflow.** `tests/shots.py` SHALL write, for each width, the light shot `<stem>-<w>.png` and a dark shot `<stem>-dark-<w>.png` (`color_scheme="dark"`), and SHALL exit 1 naming the page, theme and width when `document.documentElement.scrollWidth` differs from its `clientWidth` (the viewport width). The measurement SHALL be one function, `overflow(page)`, that `tests/spec_view_proof.py` uses too, at both widths and themes. The proof's `--v200-ref` SHALL default to `HEAD`. `tests/shots.sh` SHALL keep working unchanged. | `sh tests/shots.sh` on a fixture page writes four PNGs; a fixture with a 600 px wide block at 390 px exits 1 with the overflow line; `tests/spec_view_proof.py` with no arguments exits 0 on main. |
| [REQ-V240-10] | **The overview is refreshed in the look.** One deck, the hand-built HTML (design.md Q1 a), its PDF exported from it, the Slidev source and copies deleted; the terminal screenshots and the spec report screenshot in `docs/overview/screenshots/` redrawn in palette C from their captured text; `docs/overview/README.md` and `CHANGELOG.md` say what changed and how to redo it. | the deck and screenshots pass a read for overlaps; the G4 overview line passes; `docs/overview/README.md` holds the exact commands used. |
| [REQ-V240-11] | **Everything else stays as it is.** Behaviour, escaping, CSPs (apart from `font-src data:` on the board), the pages' content and the other gates stay unchanged; no new dependency; nothing is loaded from a CDN; Python 3.8 clean. | `sh tests/gates.sh --docker` exits 0; tests change only for colour, glyph or word assertions, each named in its task PR. |
| [REQ-V240-12] | **Layout is a gate check where a browser exists.** `tests/look_check.py` SHALL measure, with `tests/shots.py`'s `overflow()` in one browser, every surface it renders, plus the gallery index, `docs/overview/factory.html` and `kit/docs/org-chart.html` (design.md's layout set), at 390 and 1280 px, light and dark, when a Playwright Python is found (`SPECTER_PLAYWRIGHT_PY`, `~/.specter-run/venv-playwright`, or an importable `playwright`), and fail on any overflow. With none it SHALL print one `SKIP layout: no Playwright, <n> pages unchecked` line and pass; with `LOOK_REQUIRE_BROWSER=1` that skip SHALL be a FAIL (design.md P8). | on the host with Playwright, a planted 600 px block in a temporary copy of one surface fails look_check; in the `--docker` gate image the SKIP line shows and G4 exits 0; `LOOK_REQUIRE_BROWSER=1` without Playwright exits 1. |
| [REQ-V240-13] | **Every page has the one theme picker** (#829, the maintainer's "the html please have dark/light theme picker"). Every HTML page specter ships (the control room served and static, the spec page, task-flow, the deck, the org chart, factory.html, the operating model and the gallery; the spec report stays script-free) SHALL carry `kit/scripts/specter_style.py#theme_script` once, in its `<head>`: with no saved choice the page follows `prefers-color-scheme`; a click on its `.specter-theme` button toggles `data-theme` on `<html>` between light and dark and saves it under localStorage `specterTheme`, which every page reads (one store per origin: the file pages share one, the served control room keeps its own); a page with a CSP hashes the script. Each page's CSS honours `:root[data-theme]` and `prefers-color-scheme`. The control room keeps the choice and the label through its 2 s swap. | `tests/look_check.py`: `should_carry_the_one_theme_picker_on_every_page_specter_ships` and, with a browser, `should_switch_the_theme_on_a_click_and_keep_it_across_a_reload`; `tests/theme_proof.py` by hand (every page: follows the OS, a click flips it, a reload and another page keep it, the swap keeps it, no console or CSP error, no overflow). |

## Out of scope

- **README.md**: a separate docs PR is rewriting it now.
- **The rest of board-v2 #216**: the house rules view, navigation between views, a full escalation view and the
  0.15.0 view of several builders on one story (design.md "Against board-v2 #216" lists what this story covers).
- **The #536 advisories** on `spec_view.py` and `spec_format.py`; only the `chip()` key guard the board needs is here.
- **`docs/design/factory-v2/`**: the 12-02 design brief, kept as history and exempt from the check with that reason.
- **Explainers and journal reels** in the sketch-explainer format (#539 body, last bullet): they are made outside the
  repo; the gallery's explainer page is their reference.
- **A minimum text size for HTML pages** and **Safari and Firefox checks of `var(--token)` in SVG attributes**
  (#539 comment 3): one follow-up line on #539; the shots run Chromium.
- **A theme toggle on the board and the spec pages**: they follow the reader's `prefers-color-scheme`; `data-theme`
  already forces either.
