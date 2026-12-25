# v240 One look — Design

Mixed tiers (`.specs/steering/autonomy.md`): tasks 1, 2, 5 and 8 change `kit/scripts/*` or `tests/*` (trust: built by
hand on deep, inspected deep); task 8 also changes the G4 line of `tests/gates.sh` and task 4 rewrites
`orchestrator/tests/sections/board.sh` (shell: the controller applies them); tasks 3 and 4 are orchestrator code;
tasks 6, 7 and 9 are docs, plus `kit/docs/org-chart.html` (kit). Task PRs merge into the
story branch at the bar; the maintainer merges the story PR. No behaviour change beyond the look (REQ-V240-11).

## Approach ([REQ-V240-01] to [REQ-V240-11])

One table and one audit in the kit module; every renderer draws from them; one generator owns the static files; one
check in G4 keeps it.

| Piece | Where | REQs |
|---|---|---|
| The state table, `chip(key, detail)`, the `waiting` colour, `audit()` and its CLI | `kit/scripts/specter_style.py` (263 lines today, budget 500) | [REQ-V240-01] [REQ-V240-02] |
| The table and the chip rule in prose; the Evidence section says light and dark and overflow | `docs/design/style.md` | [REQ-V240-01] [REQ-V240-09] |
| Shots in both themes, overflow fails; the proof's default ref and its overflow check | `tests/shots.py` (`tests/shots.sh` unchanged), `tests/spec_view_proof.py` | [REQ-V240-09] |
| The constellation renderer, pure (retired in v380: the floor and the trace replaced it) | new `orchestrator/board_sky.py` and its test | [REQ-V240-04] |
| The board page in the gallery layout, its CSS and sprite, the board.sh rewrite | new `orchestrator/board_style.py`; `orchestrator/board_view.py`, `orchestrator/board_queue.py`; `orchestrator/tests/sections/board.sh` (shell handover) | [REQ-V240-04] |
| The spec report | `kit/scripts/spec_report.py` | [REQ-V240-05] |
| SVG templates and marked token blocks; the roadmap text | `docs/design/docs_diagrams.py`, new `docs/design/src/` | [REQ-V240-06] [REQ-V240-07] |
| The gallery, palette C only | new `docs/design/gallery/` | [REQ-V240-08] |
| The look check (colours, words, layout) and its G4 line | new `tests/look_check.py`; `tests/gates.sh` G4 (shell handover) | [REQ-V240-03] [REQ-V240-12] |
| Deck, screenshots, overview README, changelog | `docs/overview/`, `CHANGELOG.md` | [REQ-V240-10] |

**Reuse.** The module already has `css()`, `font_face()`, `pen()`, `star(css=True)`, `glyph()` and `chip()` (v230 task
8). The board loads it the way `orchestrator/scan.py#load` loads the kit's scanner: `importlib` from
`../kit/scripts/` beside the orchestrator. `docs_diagrams.py` already writes 14 files and has a `check`; it gains two
input kinds, not a new tool. The gallery's `build.py` re-implemented `star`, `mini` and `chip` before the kit had them;
the move deletes those copies and calls the module.

## One vocabulary ([REQ-V240-01])

One dict in the module, `STATES`: key → (star state, word, glyph, colour token). `chip(key, detail=None)` renders
`<span class="chip c-<key>"><svg …>glyph</svg>word</span>`, with ` · <detail>` after the word when given; key and detail
pass through `html.escape`; a key not in `STATES` raises `ValueError`, so no journal text reaches the class attribute.
`glyph(key)` takes the same keys. The seven star states, from style.md:

| Key | Star state | Word | Glyph | Colour |
|---|---|---|---|---|
| `done` | done | done | filled disc, inked ring | `done` |
| `bad` | fell | fell | disc with a ✕ | `bad` |
| `now` | now | now | disc and inked ring; the glow and ghost only on the one focal item (`star()`) | `now` |
| `todo` | to do | to do | dashed ring | `faint` |
| `dest` | reached its star | reached its star | four-point sparkle | `ink` |
| `review` | waiting for a human | waiting for a human | ring with a dot | `review` |
| `stopped` | stopped | stopped | ring with a slash (the board's old skip mark); changed from style.md's "to-do ring plus a label" so stopped never reads as to do, and style.md follows in task 2 | `faint` |

Aliases: a surface that already shows a word readers know keeps it, mapped to a star state. Each is a row of the
table, so the check knows it.

| Key | Star state | Word | Colour | Surface |
|---|---|---|---|---|
| `ready` | to do | ready | `ink` (was `faint`) | spec page task: open, every prerequisite ticked |
| `waiting` | to do | waiting | `faint` (was `dim`) | spec page task: open, a prerequisite open |
| `stale` | stopped | stale | `faint` | board run: no journal line for a while |
| `unreadable` | stopped | unreadable | `faint` | board run: a journal it cannot read, or an unknown outcome |
| `proposed` | waiting for a human | proposed | `review` | spec report status (the #539 gallery call 4) |
| `in-progress` | now | in progress | `now` (no glow) | spec report status |
| `blocked` | fell | blocked | `bad` | spec report status |
| `dropped` | stopped | dropped | `faint` | spec report status |
| `live` / `built` / `paper` | done / to do / to do | live / built / paper | `done` / `ink` / `faint` | maturity, on the gallery's org page |

Mappings, so no surface invents a word:

| Surface | Raw value → key |
|---|---|
| Board run (`STATUS`) | running → `now`, PR pushed → `dest`, escalated → `bad`, stopped → `stopped`, stale → `stale`, unreadable or unknown → `unreadable` (the raw outcome stays in the panel as escaped text) |
| Board step (`OUTCOME`) | ok → `done`, bad → `bad`, live → `now`, todo → `todo` |
| Board queue icon | In progress → `now`, In review and Waiting on … → `review`, Blocked → `bad`, Backlog → `todo`, Done → `done`; the group headings stay the project's own column names (data) |
| Spec report status | Done → `done`, In progress → `in-progress`, Proposed → `proposed`, Blocked → `blocked`, Dropped → `dropped`, Not started → `todo` |
| Spec page task | done → `done`, ready → `ready`, waiting → `waiting` (unchanged words) |

The spec page's decision tags (open, decided, superseded, recommended, your pick) are tags on the pastel fills, not
state chips, and stay as v230 drew them. The board's gate chips (`class="chip ok|bad|todo"`, text `G1`) are not state chips: they have no `c-` class, keep their
markup (`orchestrator/tests/sections/board.sh` asserts it) and are styled from the tokens.

## The audit ([REQ-V240-02])

`audit(text, path)` returns findings, pure, no I/O. Colours: a hex `#[0-9a-fA-F]{3,8}` counts only in a colour context,
that is inside a CSS declaration value (`<style>` blocks, `.css` files, `style="…"`), a custom property, or an SVG
`fill`, `stroke`, `stop-color` or `color` attribute; it is a finding when its lower-case value is no value in
`tokens.json` (either theme). So `#343` in prose and `href="#i-ok"` never count. Words: each
`<span class="chip c-<key>">…</svg><word>( · …)?</span>` is a finding when `<key>` is not in `STATES` or `<word>` is not
its word. `specter_style.py audit FILE...` prints `look: <file>: <finding>` per finding and exits 1 on any, 0 when
clean, 2 on an unreadable file. `shortcut:` regex over the text, no HTML parser; a colour built at run time in a script
or a `color-mix()` of tokens is not seen, which is fine because only tokens enter a mix.

## The board ([REQ-V240-04])

Q2 b (the maintainer, 2026-12-11): the board takes the gallery's layout now. The reference is the gallery's board page
(`board()` and `run_svg()`/`run_vsvg()` in the local `~/.specter-run/status/style-gallery/build.py`, `docs/design/gallery/`
once task 7 lands). Data comes from `board_model` as today; nothing new is read.

| Region | What it shows | From |
|---|---|---|
| Header | eyebrow (`specter · factory board · live · as of HH:MM`), serif title, one lead line saying what needs the reader | `b["live"]`, `b["now"]`, the escalation and PR counts |
| Rail | the runs, each a name and a `chip()` with a detail (`fell · at Gates, round 1`), then today's runs and cost | `b["runs"]`, `STATUS` mapping |
| Live run | the selected run as a constellation: one star per step, columns by step kind, rows by round (today's `layout()`); solid pen where walked, dashed `4 8` ahead, dashed `6 6` in `bad` where a round fell back, with the hand label "back to the Builder"; the destination a sparkle; the one live step the `now` star with glow and ghost; under 640 px the same run as a vertical path; a legend of chips | `r["steps"]` |
| Waiting on you | escalation cards: who and where (mono), the hand "Do this" box on `fill-now`, the gate trail per round (gate ids with glyphs), the work path; then open PRs as `review` chips | `b["escalations"]`, `b["prs"]` |
| The cast | Planner, Builder, Inspector, Gates & tools on `fill-neutral` cards: hand name, model or "a script" in mono, a chip: `now` for the role on the live step, `to do · idle` for the rest | the live step's role, the run's models |
| Queue pane | as today, restyled | `board_queue` |

Kept as they are: the side panel with a step's agent, cost, gates, files and raw journal lines (each star is an `<a>`
to it, as each node is today); hash selection and the no-script fallback; the refresh rates (5 s live, 15 s idle); the
live tick; escaping (every journal value through `esc()`, links only http(s)); the two scripts and their CSP hashes.

- **`orchestrator/board_sky.py` (new, about 200 lines, pure; retired in v380, its style loader moved to board_style.py).** `sky(steps, refs, wide=True)` returns the constellation
  SVG: positions from `layout()` (copied here from `board_view.py` in task 3; task 4 deletes the old one and `connectors()`, which the pen paths replace),
  stars from the module's `star(css=True)`, labels (hand name; mono `agent · duration` or the gate count), seeded dust
  kept off stars and labels, `role="img"` with a `<title>` and `<desc>` in words. Each star is
  `<a class="node <state>" data-kind="<kind>" href="#<ref>">`, the live one with `aria-current="step"`. Escaped like
  the rest. Its test, `orchestrator/tests/board_sky_test.py`: positions per round, path styles (walked, ahead, fell
  back), exactly one `now` star, no label box over a star or another label (geometry), hostile step labels escaped,
  the vertical variant.
- **`orchestrator/board_style.py` (new, about 180 lines).** Loads the module as `orchestrator/scan.py#load` loads the
  scanner; `CSS = css() + font_face() + BOARD_CSS` (the gallery page's rules for header, rail, panels, cards, cast,
  trail and the 640 px and 900 px breakpoints, plus the kept panel and queue rules on token names; no drop shadows) and
  the `ICONS` sprite drawn from `glyph()`.
- **`board_view.py`.** The page: header, rail, run section (constellation, legend, annotation, no-script steps),
  Waiting on you, cast, panel, scripts. Its CSS (lines 263-394 at `61d023f`), sprite and grid graph leave for the two
  new modules; the header, cast and trail add about 70 lines. Expected size about 330 lines, so the pin (423, over the
  400 budget) is dropped. If the measured file still passes 400, the pin is set to the measured size, at most 440,
  and the task PR says which section kept it there.
- **`board.sh` rewrite.** `orchestrator/tests/sections/board.sh` asserts today's markup (node grid, `chip ok` gate chips,
  `data-loop`, `Done <span class="count">`). Builders cannot write `*.sh`: the builder of task 4 writes the new section as
  ANCHOR blocks in its handover (old line, new line, why), the controller applies them, and one added line runs
  `board_sky_test.py`. The behaviours it checks stay the same list (run selection, live refresh, panel, escaping,
  demo, queue); only markup strings change.
- **Two variants, one visible.** The wide and the vertical constellation are both in the page; CSS shows one
  (`display:none` on the other, which also takes it out of the accessibility tree). Each carries its own links and
  one `aria-current="step"`; the rewritten `board.sh` counts exactly one per variant.
- **Cast names are the current roster** (`kit/roles/README.md` aliases): journal role planner → Planner, builder →
  Builder, inspector → Inspector, none → Gates & tools. Architect and Foreman are retired names and must not appear.
  The panel's `AGENT` words stay as they are. `orchestrator/tests/sections/board.sh` lines 26-27 and 39 assert the
  board shows none of the retired names and stay; task 4's ANCHOR blocks must not remove them.
- **Non-state icons.** The queue's and panel's `pr`, `list`, `wait`, `loop` and `x` icons are not states: they stay
  line icons in the sprite, drawn in `currentColor` and coloured from tokens; only state icons come from `glyph()`.
- **Over 440 lines.** If `board_view.py` measures over 440 after the split, the builder stops and hands back: a pin
  past that cap is the maintainer's call.
- **CSP.** `default-src 'none'; style-src 'unsafe-inline'; font-src data:; script-src <hashes>`.
- **`board_queue.py`.** Its CSS on token names; its icons from the shared sprite.
- **Fail mode.** If the module does not load, `board_style` raises; the journal's render already swallows board errors
  (`Journal.write` in `orchestrator/specter_run.py`), so a run never fails on the page.

**Against board-v2 #216.** Covered here: its task 1 (shared tokens), task 3 (the constellation renderer for the
pipeline) and task 4 (the factory floor view: runs, live run, waiting, cast). Partly: task 2 (page shell: one page, no
navigation between views) and task 5 (escalation: a card in Waiting on you, not a view of its own). Left for #216:
task 6 (the house rules view), navigation between views, a full escalation view, and the 0.15.0 view of several
builders on one story. #216's spec is rewritten against this board when 0.15.0 plans.

## The spec report ([REQ-V240-05])

`spec_report.py` imports the module the house way (its folder is already on `sys.path` for `spec_lint`): `CSS =
css() + font_face() + REPORT_CSS`, where `REPORT_CSS` is today's rules on the token names. The Status cell becomes
`chip(key)` from the mapping above; today it writes the status string unescaped, and the mapping removes that path (an
unknown string cannot occur: `spec_lint.STATES` is a fixed set, and the code falls back to `todo`). The mapping is a
module-level dict, `STATUS_KEY`, so `tests/look_check.py` can render a fixture `.specs` with one feature per status and
check each chip (task 5, red first: Proposed must render `c-proposed`, never `c-todo`). The progress bar
fills with `--done`. Still no `<script>`, no URL, same sections and rows, so `tests/sections/citations.sh` and
`tests/sections/lint.sh` (they grep the page) pass unchanged.

## Static visuals ([REQ-V240-06] [REQ-V240-07])

`docs_diagrams.py` gains two input kinds and fixes its loop.

- **Templates.** `docs/design/src/{trust-layer,workflow,specter-logo}.svg` and
  `docs/design/src/factory-operating-model.html` hold today's shapes and markup with every colour
  written as `{{sky}}` (a dark token) or `{{light:done}}`, and the embedded font as `{{font_face}}`. `fill(name)` swaps
  them from `TOKENS`; an unknown name raises. The first conversion maps each navy hex to its navy token name (all nine
  per file map one to one; the logo's four and the operating model's seven too), then puts the C value in by name.
  FILES gains the two overview SVGs and the operating-model page and keeps the logo; `logo()` and `social()` read the
  filled template, never their own output. The operating-model page stays dark only (`color-scheme: dark`, the dark
  token values written in): its 195 inline SVG `fill`/`stroke` hex attributes (168 lines) are drawn for a dark panel, and following light mode would need
  `var(--token)` in SVG attributes, unchecked in Safari and Firefox. `shortcut:` dark only; give it the light set when
  the page becomes a living document again.
- **Page blocks.** `factory.css`, `deck/specter-overview.html` and `kit/docs/org-chart.html` each get `/* specter-tokens:start */` and `/* specter-tokens:end */` around their token
  block; `docs_diagrams.py` rewrites what lies between with a one-line "generated from kit/scripts/tokens.json" comment,
  `css()` and `font_face()`. Each page's own aliases (`--paper: var(--sky)`) sit
  after the end marker, as `var()` of tokens. `check` compares every block and every templated file and prints
  `stale: <path>` for each that differs.
- **The Slidev deck goes here.** Q1 a: task 6 deletes `deck/slides.md`, `package.json`, `.gitignore` and `public/`,
  and the two `deck/public/` FILES entries, so no navy file is left for the look check (task 8) and task 9 needs
  nothing in `docs_diagrams.py`. This keeps tasks 8 and 9 parallel; making 8 wait for 9 would serialise them, and a
  temporary exemption would need a later edit to `look_check.py`, which task 8 owns.
- **Roadmap.** `roadmap()` takes its rows from #343's Roadmap table (2026-12-11): 0.13.0 released (operating model,
  manager seats, run 3), 0.14.0 card to story PR as `now` (v200, v210, v220, v230, v240, release #540), 0.15.0 scale
  and see, 1.0 any repo; the Kiro stage band stays; the Next box names the P2 path (the organizer and its live proof,
  then the release). "The maintainer", never a name.

## The gallery ([REQ-V240-08])

`docs/design/gallery/build.py` is the local `build.py` minus the palette switch (`PALETTES`, `palette_css`, `PAL_CTL`,
the three retired token files), the validator call (`subprocess`, the `/private/tmp` path), the index thumbnails
(tiles become text cards linking the pages), the "Not this" screenshots (their text stays) and its copies of the
module's helpers. It imports the module through `docs/design/` (path from its own file, not `~`), keeps the theme
switch and the pure-Python AA table for C, and scrubs the private project name and the maintainer's name. `build.py`
writes the nine pages and `diagram.svg` beside itself; `build.py check` exits 1 when one differs. Its chips go through
`chip(key, detail)` (the gallery's "fell at Gates, round 1" becomes `chip("bad", "at Gates, round 1")`, which reads
"fell · at Gates, round 1"). style.md gets one line: the gallery is what good looks like.

## Screenshots ([REQ-V240-09])

`tests/shots.py`: for each width, two pages, `color_scheme="light"` writing `<stem>-<w>.png` (today's name, which
`tests/shots.sh` deletes and checks) and `color_scheme="dark"` writing `<stem>-dark-<w>.png`. After load,
`overflow(page)` compares `document.documentElement.scrollWidth` with its `clientWidth` and returns the excess (0 when
the page fits); on any excess it prints `shots: <stem> overflows at <w> px (<theme>): scrollWidth <n>` and the run
exits 1. `tests/spec_view_proof.py` imports `overflow` from `shots.py` (same folder) and asserts 0 on its v230 and v200
renders at both widths and themes; its `--v200-ref` defaults to `HEAD`, since v200 is on main. `.shots/` goes into `.gitignore`: a task renders a page there so `shots.sh`,
which accepts only files inside the repo, can shoot it.

**The proof every visual task runs** (light and dark at 1280 and 390, overflow asserted):

```sh
mkdir -p .shots && <render the page to .shots/NAME.html> && sh tests/shots.sh .shots/NAME.html ~/.specter-run/shots/v240-tN
```

rc 0 means four PNGs and no overflow; the PNGs are read for overlaps and linked in the task PR's Evidence.

## The look check ([REQ-V240-03])

`tests/look_check.py`, stdlib, the house import guard (`sys.dont_write_bytecode = True`), one `ok`/`FAIL` line per case:

1. **Unit cases** (task 2): the table, `chip()`, `audit()` red and green.
2. **Rendered surfaces** (task 8) into a `tempfile` folder: `board.demo()` (orchestrator on `sys.path`), `spec_view.py
   --specs .specs v240-one-look --out`, `spec_report.py --specs .specs --out`; each audited.
3. **Files**: every `.svg`, `.html` and `.css` under `docs/` and `kit/docs/`, audited, except `EXEMPT`, each with its
   reason in the script: `docs/design/factory-v2/` (the 12-02 design brief, history), `docs/retro/` and
   `docs/research/` (dated records). The walk is `os.walk` with a skip list (`node_modules`, `.shots`, `.git`,
   `.claude`), since the docker copy has no `.git`.
4. **Generators**: `specter_style.py check`, `docs_diagrams.py check`, `gallery/build.py check`, each rc captured.
5. **Its own red case**: a temporary copy of one surface with `fill="#123456"` added must give a finding.
6. **Layout** (P8): with a Playwright Python found (`SPECTER_PLAYWRIGHT_PY`, `~/.specter-run/venv-playwright`, or an
   importable `playwright`), `tests/shots.py` runs on each rendered surface, `docs/design/gallery/index.html`,
   `docs/overview/factory.html` and `kit/docs/org-chart.html`, into a temporary folder; any non-zero rc is a FAIL. A
   planted 600 px block in a temporary copy is its red case. With none found: one `SKIP layout: no Playwright, <n>
   pages unchecked` line, still exit 0; `LOOK_REQUIRE_BROWSER=1` turns that skip into a FAIL. Visual tasks run the
   look check on the host with `LOOK_REQUIRE_BROWSER=1`.

G4 runs `python3 tests/look_check.py` after the second `org_check.py` call and before `v=$(cat VERSION)`. This folds in #507's "`specter_style.py check` runs in G4"
item; task 8 says so on #507.

## Overview refresh ([REQ-V240-10])

Task 9, the controller's, after the visuals land (the Slidev files are already gone in task 6): it exports `specter-overview.pdf` from the HTML with Playwright (`page.pdf` at 1920×1080, a small print
rule in the page). The terminal screenshots are redrawn from their `.txt` captures with
`docs/design/terminal_shot.py` (now in palette C; output unchanged, so no re-capture) and the spec report screenshot is
shot again from the re-skinned page. `docs/overview/README.md` gets the exact commands; `CHANGELOG.md` one entry for
the story.

## The theme picker ([REQ-V240-13])

One script, `kit/scripts/specter_style.py#THEME_JS`, served by `theme_script()` into every page's `<head>` (#829). It reads
`specterTheme` before the first paint, labels each `.specter-theme` button with the theme a click gives, and adds a
fixed top-right button only when the page has none: the gallery and the control room put theirs in the header. Clicks
are delegated and a MutationObserver relabels a button that arrives later, so the control room's swap of `.wrap` keeps
both the choice (on `<html>`, outside the swap) and the label. Pages with a CSP hash the exact text; `@media print`
hides the button. localStorage is per origin, so the file pages share one choice and the served control room keeps
its own. Generated pages get it from their generator (`docs_diagrams.py` fills `<!-- specter-theme -->`
markers and a `{{theme_script}}` token), so the generator checks keep it current. The operating model's template moves
from fixed dark hexes to the shared tokens (`{{css}}` and `var(--…)`), which gives it a light theme.

## Decisions

### M1 Which palette does everything visual on specter use?
Rendered side by side on the gallery's surfaces on 2026-12-11.
- a: Palette C, cream paper by day and plum night by dark — warm and pastel, the five fills; every surface changes once.
- b: Palette A, warm night — dark-first; its light set is pink-grey and reads less like paper.
- c: Palette B, warm paper — light-first; its dark set is closer to the old navy.
- d: Keep navy — no change; the look the maintainer asked to move away from.
- recommended: a
- decided: a 2026-12-11 maintainer (#539)

### M2 Which marks does every surface use?
- a: style.md's pen, star states and Hand font — one vocabulary; each renderer learns the module.
- b: Each surface keeps its own marks (Primer icons on the board) — no work; five looks, the problem #539 names.
- recommended: a
- decided: a 2026-12-11 maintainer (#539)

### M3 How are look variants shown?
- a: A switch inside the existing page — one page to compare; nothing to clean up afterwards.
- b: A new folder of HTML per variant — quick to make; it rots and splits the reference.
- recommended: a
- decided: a 2026-12-11 maintainer (#539)

### Q1 Which overview deck stays?
Two decks exist: `deck/slides.md` (Slidev, the apple-basic theme, Inter, its own PDF and copies of the pictures under `public/`) and `deck/specter-overview.html` (hand-built, the hand-drawn look you liked). The overview README says to change both on every release.
- a: Only the HTML deck; its PDF exported from it — one deck to keep in step, in the approved look; the Slidev source and copies are deleted (git keeps them).
- b: Both, with a Slidev theme built from the tokens — two formats; two decks per release, a theme to keep, npm and network to export.
- c: Both, Slidev left as it is — no work; the PDF people open keeps another look.
- recommended: a
- decided: a 2026-12-11 maintainer (#539)

### Q2 How far does the factory board change in this story?
The gallery board you approved draws the live run as a constellation with a cast panel. The real board is a run list, a grid of step cards with wires, a side panel and the queue pane, and `orchestrator/tests/sections/board.sh` pins its markup.
- a: Re-skin in place — tokens, Hand font, star glyphs, pen wires and the vocabulary in the same layout; board.sh stays; the constellation waits for board-v2 #216 (0.15.0).
- b: The gallery layout now — the run as a constellation and the cast; a new layout past the 400-line budget (a pin raise), board.sh rewritten (shell handover), overlapping #216.
- recommended: a
- decided: b 2026-12-11 maintainer (#539)
- discussion: the split into board_sky.py and board_style.py is expected to avoid the pin raise; board_view's pin is dropped, or set to the measured size (at most 440) with the reason in the task PR.

### P1 How many words may a state show?
- a: Seven states with one word each, plus named aliases in the one table — v230's ready and waiting and the spec statuses keep their words; the check pins every word.
- b: Only the seven words — strictest; renames shipped words and loses ready versus waiting on the spec page.
- c: Free words on chips, as the gallery draft had — flexible; the check can catch nothing.
- recommended: a
- decided: a 2026-12-11 planner

### P2 Where does the look check live?
- a: audit() in the kit module, tests/look_check.py renders and scans, one G4 line — installed projects can audit their own pages; the board renders where the orchestrator imports.
- b: Inside org_check.py — no new file; mixes the roster with colours, and the kit cannot render the orchestrator's board.
- c: A grep for hex in the G4 shell line — tiny; flags issue numbers like #343, cannot read chips, and every change is a shell edit.
- recommended: a
- decided: a 2026-12-11 planner

### P3 How do the hand-drawn SVGs and static pages reach palette C?
- a: Token-name templates and marked token blocks filled by docs_diagrams.py — one source; a token change reaches every file; check covers them; ends the logo loop.
- b: Redraw trust-layer and workflow in code — fully generated; about 300 lines of layout for two pictures whose content stays.
- c: A one-off replace of the navy hexes — minutes; the next token change needs it again, and the logo loop stays.
- recommended: a
- decided: a 2026-12-11 planner

### P4 What goes into docs/design/gallery/?
- a: build.py and the pages it writes, palette C only, with a check — opens from a fresh clone with no step; about 450 KB, the font embedded per page.
- b: build.py only, pages written on demand — smallest; a reader runs a script first.
- c: The local folder as it is — no work; 32 MB of screenshots, three retired palettes, a private name.
- recommended: a
- decided: a 2026-12-11 planner

### P5 Do the light now and bad tokens need new values?
The #539 comment measured deutan ΔE 1.9 on the navy light set. Palette C, measured 2026-12-11 with the dataviz validator: worst CVD ΔE 8.7 (light, protan) and 9.3 (dark, deutan).
- a: No: C clears ΔE 8 in both modes — no churn right after approval; the shapes and words separate them as well.
- b: Move light now further from bad — more margin; changes an approved value for a gap found on the retired palette.
- recommended: a
- decided: a 2026-12-11 planner

### P6 How does the board load the module?
- a: board_style.py loads kit/scripts/specter_style.py from beside the orchestrator, as scan.py loads the scanner — one source; the CSS leaves board_view.py, which drops under its budget.
- b: A copy of the tokens in the orchestrator — no cross-folder load; a second copy to drift, which the check must then watch.
- recommended: a
- decided: a 2026-12-11 planner

### P7 What proves a visual change?
Retro 5 (2026-12-11): a screenshot read by eye, not a test, caught a 390 px overflow.
- a: tests/shots.py shoots light and dark and fails on horizontal overflow — the same four shots on every visual PR and a hard overflow check; no new tool.
- b: Each task scripts its own browser run — free per task; every proof differs and overflow stays a read by eye.
- recommended: a
- decided: a 2026-12-11 planner

### P8 Where does the layout check run as a gate?
Retro 5 asked for layout to be checked, not eyed. G1 to G4 and G6 run in the python:3.12 image, which has no browser; the pre-push hook uses that image whenever Docker is up.
- a: A G4 sub-check that runs where a Playwright exists and skips loudly elsewhere; LOOK_REQUIRE_BROWSER=1 makes the skip fail — no new gate row; the v230 node pattern; the docker run always skips, so the hard check is the host run each visual task and the controller's re-run make.
- b: An optional G7 in the pinned Playwright container, like G5 — runs whenever Docker is up, one browser build everywhere; a new AGENTS.md gate row (the maintainer's edit), a first run that needs network, about a minute more per run.
- c: The per-task shots proof only — nothing new; a renderer change outside this story is never checked.
- recommended: a
- decided: a 2026-12-11 planner
- discussion: `shortcut:` the docker gate run skips layout; move to b when an overflow lands that a host run would have caught, or when the gate image is pinned with a browser.

## Trade-offs

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **One table and audit in the kit module, renderers on it, the generator owning static files, a G4 check** | One look on every surface; a token change is one edit plus `docs_diagrams.py`; drift fails a gate | A module change every renderer depends on; a check to keep | A finding names the file and the colour or word; rollback per task, since each surface lands alone | — |
| Do nothing | No work | Five looks, the #539 complaint; the logo stays navy with a green check | — | The story's reason |
| Re-skin each surface, no check | Smaller now | Drifts back, as the board and report did after #547 | Found by eye, late | Retro 5: checks, not eyes |
| A CSS framework or a shared stylesheet file loaded by URL | Familiar | Pages are self-contained under strict CSPs and `<img>` SVGs load nothing external | Breaks offline pages | Local-first, no CDN |

**Fit:** milestone 0.14.0 (#539 listed in #343's Roadmap); every page the factory makes for the maintainer reads the
same, which the R3 and real-repo proofs will show. Verdict: prio.

**Reversibility and future look:** two-way doors. Each surface lands in its own task PR and reverts alone. The table
is the hook for later surfaces (explainers, board-v2 #216), and the audit is the fitness function that guards them.

## Tests

- `tests/look_check.py` unit cases (task 2): every key's word; an escaped detail; an unknown key raises; `waiting` in
  `faint`; style.md lists every key; `audit()` finds a navy hex in `<style>`, in `fill=`, in `style=`, and a chip word
  outside the table; ignores `#343` in text and `href="#i-ok"`; a clean page gives none.
- `tests/look_check.py` surfaces (task 8): the rendered board, spec page and report; every file under the globs; the
  three generator checks; its own red case.
- Existing tests keep their assertions, except colour, glyph or word lines, each named in its task PR:
  `tests/spec_view_test.py` (the v230 one-look cases: `chip()` call shape, `waiting` colour), the citations and lint
  selftest sections (unchanged). The board section of `orchestrator/selftest.sh` is rewritten for the new markup
  (same behaviours) by the controller from task 4's ANCHOR blocks, and runs `orchestrator/tests/board_sky_test.py`.
- Visual: the shots proof above, per visual task; `LOOK_REQUIRE_BROWSER=1 python3 tests/look_check.py` on the host
  once task 8 lands; `tests/spec_view_proof.py` with no arguments on main (task 1); Python 3.8 and current for every
  changed script.
- Every task: `sh tests/gates.sh --docker` exits 0.

## Rollout / rollback

Projects get the table, `chip()`'s key guard, `audit` and the re-skinned spec report on the next release; a project
page that calls `chip()` with a free word fails loudly (only the kit's own pages call it today). No config, no
installer change. On specter, G4 runs the look check from task 8. Rollback: revert the task PR of the surface; the
check's G4 line is one `&& python3 tests/look_check.py` to drop.

## Spec and doc impact

`docs/design/style.md` (the table, the chip rule, the Evidence section, the gallery link), `docs/reference.md` (the
`audit` command), `docs/overview/README.md` (deck, screenshots and how to redo them), `CHANGELOG.md`, #507 (the
`specter_style.py check` item done here), #539 (a follow-up line for the HTML minimum text size and the Safari and
Firefox check). AGENTS.md's G4 row lists what G4 runs and will not name the look check: flagged on the story PR as the maintainer's
edit (its command, `sh tests/gates.sh --only G4`, stays).
