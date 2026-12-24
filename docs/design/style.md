# The specter look

Specter uses one look everywhere: the board, the quest map, diagrams, and any SVG or picture in the docs. It is hand-inked stars on warm paper by day and a plum night by dark. The quest map started it.
This page sets the rules. The values live in two files, both in the kit so an installed project's pages can use them:

| File | Holds |
|---|---|
| [`tokens.json`](../../kit/scripts/tokens.json) | Colours (dark and light), font stacks, panel radius, pen passes. The one source. |
| [`specter_style.py`](../../kit/scripts/specter_style.py) (re-exported by `docs/design/specter_style.py`) | Stdlib helpers for Python string templates: `css()`, `font_face()`, `pen()`, `ink_line/ring/sparkle()`, `star()` (`css=True` paints with `var(--token)`), `glyph()`, `chip(key, detail)` and the `STATES` table, plus `audit FILE...`, which lists off-token colours and chip words outside the table. It also generates the diagram template. |

[`gallery/`](gallery/index.html) is what good looks like: one page per surface, built from the tokens by `gallery/build.py` (`build.py check` fails when a page is stale).

<img src="diagram-template.svg" width="960" alt="The diagram template: a night-sky panel with a task's path drawn as a constellation. Plan, Build and Gates in round 0, the gates fell, then Fix and Gates in round 1, Review live with the ghost, and the PR as a four-point star.">

## Tokens

Palette C (maintainer, 2026-12-11): cream paper by day, plum night by dark. Dark is the default. A page switches to light when the reader prefers it (`prefers-color-scheme`), and `data-theme`
forces either one. `css()` prints that block. A diagram for GitHub always uses the dark set on its own panel.

| Token | Dark | Light | Use |
|---|---|---|---|
| `sky` / `sky-2` / `sky-3` | `#1d1519` / `#271c22` / `#32252c` | `#f3ebdd` / `#fbf6ec` / `#efe6d6` | page, panels, raised |
| `line` | `#4a3840` | `#d9cab1` | borders, rules |
| `ink` / `muted` / `faint` / `dim` | `#f4eae3` / `#d4c3ba` / `#b09d94` / `#6f5c58` | `#2a221b` / `#58493d` / `#6b5c4f` / `#bcab93` | text, from primary to decorative |
| `pen` | `#e6d6cb` | `#2e251e` | the sketch pen's ink |
| `done` | `#99d4b0` | `#0c715c` | step ok, pushed, merged |
| `review` | `#bab4fb` | `#4b54a5` | waiting for a human |
| `now` | `#fbb460` | `#935a0f` | live step, "Waiting on you", primary action, focus ring |
| `bad` | `#e08792` | `#900e23` | gates red, escalated ("failed") |
| `ghost` / `glow` | `#fff3e8` / `#f6d2b2` | `#7d6d8a` / `#a2917d` | the ghost on the live step, its halo |
| `fill-done` / `fill-now` / `fill-review` / `fill-bad` / `fill-neutral` | `#2c3a2f` / `#47321f` / `#352f4c` / `#4a2830` / `#3a2c33` | `#dbe8d3` / `#f9e5cf` / `#dfdff2` / `#f4d2cd` / `#ebe1cf` | pastel card fills behind text: decided, picked or live, recommended, failed, neutral |

Use `dim` for decoration only: it is too faint for text.

## Type

| Role | Family | Use |
|---|---|---|
| Display | serif: Iowan Old Style, Palatino, Georgia | page titles, big numbers (26 to 48 px) |
| Hand | Architects Daughter, as the family `"Hand"` | names of stars, cast and steps; short notes on a diagram (15 to 22 px) |
| Body | system sans | prose, legends, buttons (13 to 16 px) |
| Mono | `ui-monospace`, Menlo, Consolas | ids, paths, durations, costs, counts (12 to 13 px) |

The hand font ships as [`fonts/architects-daughter.woff2`](../../kit/scripts/fonts/) (13 KB, Latin), under the SIL Open Font License 1.1
([`fonts/OFL.txt`](../../kit/scripts/fonts/OFL.txt), © 2010 Kimberly Geswein). Always embed it with `font_face()` as a base64 `@font-face`.
Never load it by URL: the board's CSP blocks external fonts, and an SVG shown through `<img>` loads nothing external.
The OFL allows embedding the font in a document. Don't rename or modify the font file.

## The sketch pen

Lines between stars, rings and the destination's sparkle are drawn by hand: each path is drawn twice.

1. Pass one: 2 px at opacity 0.75, round caps and joins.
2. Pass two: the same path, 1 px at opacity 0.35, offset by 1 px.

`pen(d, colour)` does both passes. To get a wobble, make the path with `ink_line`, `ink_ring` or `ink_sparkle`. They are
seeded, so the same seed draws the same line on every render and the diffs stay quiet. Use the pen on drawn lines only.
Text, panel borders and rules stay crisp: 1 px in `line`.

Panels: `sky-2` fill, a 1 px `line` border and a 16 px radius. No drop shadows. The only glow is on the `now` star (and on
the ghost), and `prefers-reduced-motion` stops its pulse.

## Stars and states

One vocabulary for every view. `star(state, x, y)` draws each one, and `STATES` in `specter_style.py` is the one table
(key, star state, word, colour) that `chip(key, detail=None)` and `specter_style.py audit` read. A surface never types a
state word: it passes a key. A key outside the table raises `ValueError`.

| Key | State | Word | Drawn as | Colour |
|---|---|---|---|---|
| `done` | done (step `ok`) | done | filled disc with an inked ring | `done` |
| `bad` | failed (step `bad`, run `escalated`) | failed | disc with a ✕; for a run: "failed · at Gates, round 1" | `bad` |
| `now` | now (step `live`) | now | disc, inked ring and soft glow, the ghost above it (glow and ghost only on the one focal star) | `now`, `ghost` |
| `todo` | to do (step `todo`) | to do | dashed ring; projected rounds are drawn faint | `faint` |
| `dest` | delivered (run `PR pushed`) | delivered | four-point sparkle, inked | `ink` |
| `review` | waiting for a human | waiting for a human | ring with a dot | `review` |
| `stopped` | stopped | stopped | solid ring with a slash, so it never reads as to do | `faint` |

Aliases keep a word readers already know, each on one of the seven marks:

| Key | Mark | Word | Colour | Where |
|---|---|---|---|---|
| `ready` | to do | ready | `ink` | spec page task: open, every prerequisite done |
| `waiting` | to do | waiting | `faint` | spec page task: open, a prerequisite open |
| `stale`, `unreadable` | stopped | stale, unreadable | `faint` | board run: quiet for a while, or a journal it cannot read |
| `proposed` | waiting for a human | proposed | `review` | spec report status |
| `in-progress` | now (no glow) | in progress | `now` | spec report status |
| `blocked` | failed | blocked | `bad` | spec report status |
| `dropped` | stopped | dropped | `faint` | spec report status |
| `live`, `built`, `paper` | done, to do, to do | live, built, paper | `done`, `ink`, `faint` | maturity on the org page |
| `held`, `queued`, `guarded` | failed, to do, waiting for a human | held, queued, guarded | `bad`, `faint`, `review` | board Up next: why a pick waits |

A chip is the mark and the table's word, with ` · detail` after it when given (the detail is escaped).

The path between stars is solid (pen) where it was walked, dashed `4 8` in `faint` where it lies ahead, and dashed
`6 6` in `bad` where a run fell back.

## Do and don't

| Do | Don't |
|---|---|
| Take every colour from `tokens.json`, through `css()` or `TOKENS` | Hard-code a hex value that is not in the tokens |
| Use `now` on one or two things per view: what is live, or what needs the reader | Paint every important thing gold |
| Write hand labels short: a name or two to four words | Set paragraphs, ids or numbers in the hand font |
| Embed the font, and keep a system fallback in every stack | Link Google Fonts or any CDN |
| Give every picture a `<title>`, a `<desc>` (or `alt`) and real text | Put words into paths or images |
| Use the pen for drawn lines | Wobble text, or use the pen for panel borders |
| Keep light mode for HTML pages | Ship a GitHub diagram that only works on one theme |

## A diagram that renders on GitHub

GitHub shows an SVG in Markdown through `<img>`, so the SVG must stand alone. That means no scripts, no external
fonts and no links, and it is shown on both a white and a near-black page.

1. Start from [`diagram-template.svg`](diagram-template.svg). Either copy it and edit the nodes, or call the helpers
   from a short script (as `template()` does) and commit the generated SVG with the script that made it.
2. Keep its night-sky panel (`sky`, 16 px radius, `line` border). It then reads the same in GitHub's light and dark mode.
3. Keep the `<style>` with `font_face()` and the font classes. Serif, sans and mono fall back to system fonts, which an
   `<img>` SVG may use.
4. Keep `role="img"` and `aria-labelledby` pointing at a `<title>` (first child) and a `<desc>`, with ids prefixed by
   the diagram's name. Give the `<img>` in Markdown its own `alt`.
5. Lay it out on a 960 px wide viewBox, with text at 12 px or more. A phone shows it at about 40 %.
6. Keep each file under about 60 KB. The embedded font is about 17.5 KB of that.
7. Check it with the evidence tool below at both widths before you open the PR.

`python3 docs/design/specter_style.py check` fails when `diagram-template.svg` no longer matches its generator, or when the
font grows past 16 KB.

## Evidence screenshots

`tests/shots.sh` takes PNGs at 1280 px and 390 px wide, each in the light and the dark theme
(`<stem>-<w>.png` and `<stem>-dark-<w>.png`), and exits 1 when the page scrolls sideways at any of the four (its
`scrollWidth` is wider than the viewport) or an image did not load. Read the PNGs for overlaps too. It runs Playwright in a pinned container
(`mcr.microsoft.com/playwright/python:v1.52.0-noble`, plus the matching Python package, built once as
`specter-shots:v1.52.0`). The repo is mounted read-only and the container has no network. Don't install Playwright on the
host for this. The one exception is a host Playwright that was set up on purpose: `SPECTER_PLAYWRIGHT_PY=<python>`, or
`~/.specter-run/venv-playwright`, runs the same script there. `--docker` forces the container.

```sh
# an SVG (shown through <img>) or an .html page
sh tests/shots.sh docs/design/diagram-template.svg ~/.specter-run/shots/my-pr
# Markdown, as GitHub renders it
sh tests/shots.sh --md docs/design/style.md ~/.specter-run/shots/my-pr
```

`--md` sends the file to GitHub's own renderer on the host (`gh api -X POST markdown -f mode=markdown`). This is file
mode, as github.com shows a `.md` file. `mode=gfm` is comment mode, where every newline becomes a line break. It then wraps the HTML in a minimal page whose `<base>` is the Markdown's folder, so relative images
load. The tool exits 1 when an image on the page did not load, and 2 when Docker is missing. Put OUTDIR under `$HOME`:
Colima and Docker Desktop share only some host folders with the container.

To attach the PNGs to a PR, put them on the orphan `evidence` branch (the controller's worktree is
`../specter-wt-evidence`) and link the raw files:

```sh
cd ../specter-wt-evidence && mkdir -p <dir> && cp ~/.specter-run/shots/<dir>/*.png <dir>/
git add <dir> && git commit -m "evidence: <dir>" && git push origin evidence
```

Link: `https://raw.githubusercontent.com/natsaros7/specter/evidence/<dir>/<file>.png`
