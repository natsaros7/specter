# The specter look

Specter uses one look everywhere: the board, the quest map, diagrams, and any SVG or picture in the docs. It is a night
sky with hand-inked stars. The quest map started it, and [`factory-v2/`](factory-v2/README.md) applies it to the board.
This page sets the rules. The values live in two files:

| File | Holds |
|---|---|
| [`tokens.json`](tokens.json) | Colours (dark and light), font stacks, panel radius, pen passes. The one source. |
| [`specter_style.py`](specter_style.py) | Stdlib helpers for Python string templates: `css()`, `font_face()`, `pen()`, `ink_line/ring/sparkle()`, `star()`. It also generates the diagram template. |

Where `factory-v2/` and this page disagree, this page and `tokens.json` win.

<img src="diagram-template.svg" width="960" alt="The diagram template: a night-sky panel with a task's path drawn as a constellation. Plan, Build and Gates in round 0, the gates fell, then Fix and Gates in round 1, Review live with the ghost, and the PR as a four-point star.">

## Tokens

Dark is the default. A page switches to light when the reader prefers it (`prefers-color-scheme`), and `data-theme`
forces either one. `css()` prints that block. A diagram for GitHub always uses the dark set on its own panel.

| Token | Dark | Light | Use |
|---|---|---|---|
| `sky` / `sky-2` / `sky-3` | `#0e1430` / `#141b3c` / `#1b2450` | `#eef2fb` / `#fbfcff` / `#e2e8f7` | page, panels, raised |
| `line` | `#2b3767` | `#c9d1ea` | borders, rules |
| `ink` / `muted` / `faint` / `dim` | `#e8ebf8` / `#aab2d4` / `#8892bd` / `#56608c` | `#161e48` / `#454f80` / `#5d6795` / `#a2abcb` | text, from primary to decorative |
| `pen` | `#c9d1ea` | `#2b3767` | the sketch pen's ink |
| `done` | `#7fdcae` | `#157a55` | step ok, pushed, merged |
| `review` | `#93b6ff` | `#2a55c4` | waiting for a human |
| `now` | `#ffc75e` | `#9a5800` | live step, "Waiting on you", primary action, focus ring |
| `bad` | `#ff9a8a` | `#b3392b` | gates red, escalated ("fell") |
| `ghost` / `glow` | `#e6f2ff` / `#bcd6ff` | `#6a7fc4` / `#7d95d8` | the ghost on the live step, its halo |

Use `dim` for decoration only: it is too faint for text.

## Type

| Role | Family | Use |
|---|---|---|
| Display | serif: Iowan Old Style, Palatino, Georgia | page titles, big numbers (26 to 48 px) |
| Hand | Architects Daughter, as the family `"Hand"` | names of stars, cast and steps; short notes on a diagram (15 to 22 px) |
| Body | system sans | prose, legends, buttons (13 to 16 px) |
| Mono | `ui-monospace`, Menlo, Consolas | ids, paths, durations, costs, counts (12 to 13 px) |

The hand font ships as [`fonts/architects-daughter.woff2`](fonts/) (13 KB, Latin), under the SIL Open Font License 1.1
([`fonts/OFL.txt`](fonts/OFL.txt), © 2010 Kimberly Geswein). Always embed it with `font_face()` as a base64 `@font-face`.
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

One vocabulary for every view. `star(state, x, y)` draws each one.

| State | Drawn as | Colour |
|---|---|---|
| done (step `ok`) | filled disc with an inked ring | `done` |
| fell (step `bad`, run `escalated`) | disc with a ✕; for a run: "fell at Gates, round 1" | `bad` |
| now (step `live`) | disc, inked ring and soft glow, the ghost above it, the label "now" | `now`, `ghost` |
| to do (step `todo`) | dashed ring; projected rounds are drawn faint | `faint` |
| reached its star (run `PR pushed`) | four-point sparkle, inked | `ink` |
| waiting for a human | the `review` colour on the label or the ring | `review` |
| stopped / stale | the to-do ring plus a label | `faint` |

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

`tests/shots.sh` takes PNGs at 1280 px and 390 px wide. It runs Playwright in a pinned container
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
