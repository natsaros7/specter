# v240 One look — Tasks

Deploy impact: kit. Projects get the state table, `chip()`'s key guard, `specter_style.py audit` and the re-skinned
spec report on upgrade; a page that passes `chip()` a free word now raises. No config, no installer change. On
specter, G4 runs `tests/look_check.py` from task 8.

## ▶ Resume here (2026-12-11)

- **Goal.** #539: the board, the spec report, the static pictures and pages, the deck and the gallery wear palette C,
  light and dark, with one state table; a G4 check keeps them there.
- **How.** Story branch `story/one-look/integration`; task branches `story/one-look/task-<n>`. Waves: 1 (small), then 2
  (the ready rule puts a task with no `after:` behind every lower one, and `after:` cannot say none); then 3, 5, 6
  and 7 in parallel (disjoint files; `.specs/spec-kit.json` rows of tasks 4 and 5 may meet, the controller resolves);
  then 4 (after 3); then 8 and 9. Tasks 1, 2, 5 and 8 are trust layer: built by hand on deep, inspected deep. Shell is
  the controller's: task 4's `board.sh` ANCHOR blocks and task 8's G4 line; task 9 is the controller's too.
- **Design system: read it before any visual task.** `docs/design/style.md` (tokens, type, pen, stars, do and
  don't), `kit/scripts/tokens.json`, and the gallery (`docs/design/gallery/` once task 7 lands; until then the local
  `~/.specter-run/status/style-gallery/`). Each surface is drawn to it from the first commit, not re-skinned later (v230
  added its look as a late task 8).
- **Decided.** Every entry is decided. The maintainer, 2026-12-11: Q1 a (the HTML deck only: task 6 deletes Slidev, task 9 exports the PDF) and Q2 b (the
  gallery's board layout now, tasks 3 and 4).
- **Gates.** Every task: its own check below, then `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured,
  output under `$TMPDIR`). Visual tasks also run the shots proof (design.md "Screenshots"): light and dark, 1280 and
  390 px, `tests/shots.sh` rc 0 (no horizontal overflow), PNGs read for overlaps and linked in the PR's Evidence.

- [x] 1 **Shots in both themes; overflow fails.** Each width shot light and dark; any overflow exits 1; the proof runs on main — [REQ-V240-09]
  Touches: `tests/shots.py`, `tests/spec_view_proof.py`, `.gitignore` (`.shots/`), new
  `tests/fixtures/shots/{clean,wide}.html` (committed, so a reviewer can replay the Verify).
  Goal: every visual proof in this story gets four shots and a hard overflow check from one command
  Read: design.md Screenshots; `tests/shots.sh` (unchanged: it deletes and checks `<stem>-1280.png`)
  Do: red first: `sh tests/shots.sh tests/fixtures/shots/wide.html ~/.specter-run/shots/v240-t1` on today's
  `shots.py` exits 0 (nothing measures overflow; keep the transcript); then per width, a light page writing `<stem>-<w>.png` and a dark page (`color_scheme="dark"`) writing
  `<stem>-dark-<w>.png`; `overflow(page)` (scrollWidth against clientWidth) after load, an overflow line per hit; exit
  1 on any overflow or broken image; docstring updated. In `spec_view_proof.py`: `--v200-ref` defaults to `HEAD`, and
  its v230 and v200 shots assert `overflow(page) == 0` at both widths and themes. The two fixtures: a clean page, and
  one with a 600 px wide block
  Verify: `sh tests/shots.sh tests/fixtures/shots/clean.html ~/.specter-run/shots/v240-t1` rc 0 with four PNGs;
  `sh tests/shots.sh tests/fixtures/shots/wide.html ~/.specter-run/shots/v240-t1` rc 1 printing `overflows at 390 px`;
  `~/.specter-run/venv-playwright/bin/python tests/spec_view_proof.py` with no arguments exits 0 on the branch; then
  `sh tests/gates.sh --docker` exits 0
- [x] 2 **One state table, chips and the audit.** The module's table, `chip(key, detail)`, `waiting` in faint, `audit()` and its CLI — [REQ-V240-01] [REQ-V240-02]
  Touches: `kit/scripts/specter_style.py`, `kit/scripts/spec_view.py` (its `chip()` calls), `tests/spec_view_test.py`
  (colour and call-shape lines only), new `tests/look_check.py` (unit cases), `docs/design/style.md` (the table, the
  chip rule, the Evidence section's light and dark and overflow), `docs/reference.md` (the `audit` command).
  Goal: one table says every state's word, glyph and colour, and a pure audit can find any surface that strays
  Read: the design system (Resume here); design.md One vocabulary, The audit; v230's requirement "The page wears the one specter look" in `.specs/features/v230-visual-spec-review/requirements.md`
  Do: red first in `tests/look_check.py` (every case design.md Tests lists for task 2); then `STATES`, `chip()` with
  the key guard and escaped detail, the `stopped` glyph (style.md's table follows), `waiting` in `faint` and `ready` in `ink`, `audit()` and
  `audit FILE...`; switch `spec_view.py` to `chip(key)`; no behaviour change on the spec page beyond the `waiting` and
  `ready` colours, which are intended (the #539 gallery call 3) and named in the PR with the test lines that change
  Verify: `python3 tests/look_check.py` exits 0; `SPEC_VIEW_REQUIRE_NODE=1 python3 tests/spec_view_test.py` exits 0 on
  Python 3.8 and current; `python3 kit/scripts/specter_style.py check` exits 0; shots proof of this feature's spec page
  (`python3 kit/scripts/spec_view.py --specs .specs v240-one-look --out .shots/spec.html`); then
  `sh tests/gates.sh --docker` exits 0
- [x] 3 **The constellation renderer** (retired in v380). board_sky.py drew a run as stars and paths, pure, with its test · after: 2 — [REQ-V240-04]
  Touches: new `orchestrator/board_sky.py`, new `orchestrator/tests/board_sky_test.py`.
  Goal: any run from `board_model` becomes the gallery's constellation, wide and vertical, escaped and deterministic
  Read: the design system (Resume here); design.md The board (`board_sky.py`); `run_svg()` and `run_vsvg()` in the local
  `~/.specter-run/status/style-gallery/build.py`; `orchestrator/board_view.py` `layout()` (copied here; task 4 deletes the old one)
  Do: red first in `board_sky_test.py` (positions per round, walked, ahead and fell-back paths, one `now` star, no label
  over a star or a label, hostile step labels escaped, the vertical variant, two renders byte-identical); then
  `sky(steps, refs, wide=True)` on `layout()` and the module's `star(css=True)`, `pen()` and `ink_line()`; each star an
  `<a class="node <state>">` to its panel ref. `board_view.py` is not touched here (task 4 switches it over)
  Verify: `python3 orchestrator/tests/board_sky_test.py` exits 0 on Python 3.8 and current; `python3
  kit/scripts/specter_style.py audit` on a rendered sample exits 0; then `sh tests/gates.sh --docker` exits 0
- [x] 4 **The board page in the gallery layout.** Header, rail, constellation, Waiting on you, cast; board.sh by ANCHOR · after: 1, 3 — [REQ-V240-04] [REQ-V240-11]
  Touches: new `orchestrator/board_style.py`, `orchestrator/board_view.py`, `orchestrator/board_queue.py`,
  `.specs/spec-kit.json` (the `board_view.py` pin and long-lines rows, and `board.sh`'s long-lines row, 18 today, if
  the rewrite moves it), and as ANCHOR blocks only
  `orchestrator/tests/sections/board.sh` (the controller applies them).
  Goal: the maintainer opens the board and sees the gallery's board page with his real runs, light and dark, phone and
  desktop, and every old behaviour still works
  Read: the design system (Resume here); design.md The board (the regions table, kept behaviours, the pin, the board.sh
  rewrite), One vocabulary (the board mappings); the local `~/.specter-run/status/style-gallery/board.html` and
  `board()` in its `build.py`; `orchestrator/scan.py#load`; `orchestrator/tests/sections/board.sh`
  Do: `board_style.py` (CSS from the module plus the gallery page's rules, the sprite from `glyph()`); `board_view.py`
  renders the regions with `board_sky.sky()`, `chip()` and the table's words, drops its CSS, sprite and grid graph, CSP
  adds `font-src data:`; the queue pane restyled. Builders cannot write `*.sh`: write the new `board.sh` section as
  ANCHOR blocks in the handover (each old line, its new line, why; plus the line that runs `board_sky_test.py`), same
  behaviours, new markup; keep `board.sh` lines 26-27 and 39 (the retired-name assertions); the page uses the current
  roster (Planner, Builder, Inspector, Gates & tools), not the gallery's labels; the controller applies them before the gate run. Measure `board_view.py`: drop its pin if it
  is at or under 400, else set it to the measured size, at most 440, and name the section that keeps it there; over
  440, stop and hand back (design.md The board)
  Verify: with the controller's `board.sh` in, `sh tests/gates.sh --only G6` exits 0; `python3
  kit/scripts/specter_style.py audit .shots/board-demo.html` exits 0; shots proof of the demo (`python3 -B -c "import
  sys; sys.path.insert(0, 'orchestrator'); import board; board.demo('.shots')"`, then `.shots/board-demo.html`): light
  and dark, 1280 and 390, rc 0, read against the gallery's board shots for overlaps; then `sh tests/gates.sh --docker`
  exits 0
- [x] 5 **The spec report in the specter look.** CSS and font from the module, statuses as chips · after: 1, 2 — [REQ-V240-05] [REQ-V240-11]
  Touches: `kit/scripts/spec_report.py`, `tests/look_check.py` (the status cases), `.specs/spec-kit.json` (its
  long-lines row, if it moves).
  Goal: every installed project's report opens in palette C, light and dark, with the same rows
  Read: the design system (Resume here); design.md The spec report; `tests/sections/citations.sh` and `tests/sections/lint.sh` (they grep the page)
  Do: red first in `tests/look_check.py`: a fixture `.specs` in a `tempfile` folder with one feature per status
  (Done, In progress, Proposed, Blocked, Dropped, Not started) rendered by today's `spec_report.py` fails the cases
  (no `c-proposed` chip); then replace the inline CSS with `css()`, `font_face()` and the rules on token names; the
  Status cell through `STATUS_KEY` and `chip()`; the bar in `--done`; still no script and no URL
  Verify: `python3 tests/look_check.py` exits 0 with the status cases (Proposed renders `c-proposed`, never `c-todo`);
  `sh tests/gates.sh --only G3` exits 0 with those sections unchanged but one grep (citations.sh's status check now
  looks for the `c-in-progress` chip, since the Status cell is a chip); `python3 kit/scripts/specter_style.py
  audit .shots/report.html` exits 0; shots proof (`python3 kit/scripts/spec_report.py --specs .specs --out
  .shots/report.html`); then `sh tests/gates.sh --docker` exits 0
- [x] 6 **Static pictures and pages from the tokens.** SVG templates, marked token blocks, the logo loop, the roadmap text · after: 1, 2 — [REQ-V240-06] [REQ-V240-07] [REQ-V240-10]
  Touches: `docs/design/docs_diagrams.py`, new `docs/design/src/` (trust-layer, workflow, specter-logo templates),
  `docs/overview/{trust-layer,workflow,roadmap}.svg`, `docs/assets/{specter-logo,social-preview}.svg`,
  `docs/overview/factory.css`, `docs/overview/deck/specter-overview.html` (the token block only),
  `kit/docs/org-chart.html`, `docs/design/factory-operating-model.html` (from its new template in `docs/design/src/`),
  `docs/overview/README.md` (the Slidev links only; task 9 edits other lines);
  deleted (Q1 a): `docs/overview/deck/{slides.md,package.json,.gitignore,public/}`.
  Goal: no static picture or page holds a navy colour, and one token edit plus one command updates them all
  Read: the design system (Resume here); design.md Static visuals; #343's Roadmap section; `docs/design/style.md` "A diagram that renders on GitHub"
  Do: convert the three SVGs and the operating-model page to templates (navy hex → navy token name → `{{name}}`; the
  page dark only); add `fill()`, the page-block rewrite with markers for the other three pages, the files to FILES,
  and `check` naming each stale file; `logo()` and `social()` read the filled template; the roadmap rows from #343 (no
  private name, `today (<VERSION>)` kept); delete the Slidev deck and the two `deck/public/` FILES entries (design.md
  "The Slidev deck goes here"); in the same commit as the deletion, repoint or drop the Slidev links in
  `docs/overview/README.md`. Checked: `kit/docs/org-chart.html` and `docs/img/org-chart.svg` carry no retired role names (the
  only hit is the font name "Architects Daughter"), so no relabel is needed there
  Verify: `python3 docs/design/docs_diagrams.py check` exits 0; `python3 kit/scripts/specter_style.py audit` on every
  file this task writes exits 0; in a scratch worktree, one token edited in place in `kit/scripts/tokens.json` makes
  `check` exit 1 naming every listed file, and `docs_diagrams.py` then rewrites them all; shots proof of all nine
  changed files: `roadmap.svg`, `trust-layer.svg`, `workflow.svg`, `specter-logo.svg`, `social-preview.svg`,
  `docs/overview/factory.html` (for `factory.css`), `deck/specter-overview.html`, `kit/docs/org-chart.html` and
  `docs/design/factory-operating-model.html`; every relative link in `docs/overview/README.md` resolves; then `sh tests/gates.sh --docker` exits 0
- [x] 7 **The gallery in the repo, palette C only.** `docs/design/gallery/` with build.py, pages and a check · after: 1, 2 — [REQ-V240-08]
  Touches: new `docs/design/gallery/` (`build.py`, the nine pages, `diagram.svg`, `data/`), `docs/design/style.md`
  (one line: the gallery is what good looks like).
  Goal: what good looks like ships with the repo and cannot drift from the tokens
  Read: the design system (Resume here); design.md The gallery; the local `~/.specter-run/status/style-gallery/build.py`
  Do: copy and slim per design.md (no palette switch, no validator, no thumbnails or "Not this" images, the module's
  helpers instead of copies, chips through `chip(key, detail)`, imports by relative path); fit G1's limits by
  splitting, never by a pin or exemption (as copied it fails 6 times: five functions over 80 lines, lines over 160
  characters); scrub the private project name, the maintainer's name and the `~/.specter-run` path in the org page; relabel any Foreman or
  Architect in the pages to the current roster (Planner, Builder, Inspector, Gates & tools);
  add `check`
  Verify: `python3 docs/design/gallery/build.py check` exits 0; `grep -rn 'data-palette\|/private/tmp' docs/design/gallery`
  finds nothing, `grep -rn "Architect\|Foreman" docs/design/gallery/` returns nothing, and neither does a grep for `.specter-run` or the private names listed in the task issue;
  `python3 kit/scripts/hygiene.py --specs .specs` gives no FAIL for the folder; `python3
  kit/scripts/specter_style.py audit docs/design/gallery/*.html` exits 0; shots proof of `index.html`, `board.html` and
  `spec.html`; then `sh tests/gates.sh --docker` exits 0
- [x] 8 **The look check in G4.** Colours, words and layout of every surface; one G4 line · after: 4, 5, 6, 7 — [REQ-V240-03] [REQ-V240-12]
  Touches: `tests/look_check.py` (rendered surfaces, the file scan with `EXEMPT`, the generator checks, the layout
  sub-check with its loud skip and `LOOK_REQUIRE_BROWSER`, its red cases), `tests/gates.sh` (the G4 line: shell ANCHOR
  handover to the controller).
  Goal: a renderer that uses a colour outside the tokens or a word outside the table fails G4
  Read: design.md The look check; `tests/gates.sh` G4
  Do: red first (the planted `fill="#123456"` copy and a planted 600 px block must fail); then the surfaces, the scan,
  the layout sub-check (design.md The look check, step 6; P8) and the three checks, each
  rc captured; hand the controller the exact `&& python3 tests/look_check.py` to append after the second
  `org_check.py` call, before `v=$(cat VERSION)`; flag AGENTS.md's G4 row on the story PR (the maintainer's edit); note on
  #507 that its `specter_style.py check` item is done here
  Verify: `LOOK_REQUIRE_BROWSER=1 python3 tests/look_check.py` exits 0 on the host and lists every surface and file it
  read; without Playwright it prints the SKIP line and exits 0, and exits 1 with `LOOK_REQUIRE_BROWSER=1`; with the G4 line in,
  `sh tests/gates.sh --only G4` exits 0; then `sh tests/gates.sh --docker` exits 0
- [x] 9 **Overview refresh in the look.** One HTML deck (Q1 a), its PDF, the screenshots redrawn, README and changelog · after: 5, 6 — [REQ-V240-10]
  Touches: `docs/overview/deck/specter-overview.html` (a print rule), `docs/overview/deck/specter-overview.pdf`,
  `docs/overview/screenshots/*.png`, `docs/overview/README.md` (after task 6's edit of the Slidev links; this task edits the
  Deck, Screenshots and commands lines, not those), `CHANGELOG.md`.
  Goal: the overview a new reader opens is one deck and one set of pictures, all in palette C
  Read: the design system (Resume here); design.md Overview refresh; `docs/overview/README.md` Deck and Screenshots
  Do: redraw each terminal PNG from its `.txt` with `docs/design/terminal_shot.py` at its current size and shoot
  it with Playwright (transparent background); shoot the re-skinned spec report for `07-spec-report.png`; export the
  PDF from the HTML; write the exact commands into the README; one CHANGELOG entry for the story
  Verify: `python3 docs/design/docs_diagrams.py check` exits 0; every PNG keeps its size and is read for overlaps;
  shots proof of `specter-overview.html`; the G4 overview line passes; then `sh tests/gates.sh --docker` exits 0

- [x] 10 **One theme picker on every page (#829).** The maintainer's 12-24 ask, after the story closed · after: 9 — [REQ-V240-13]
  Do: `kit/scripts/specter_style.py#theme_script` and `THEME_JS`; every page in REQ-V240-13 carries it in its `<head>` (the control
  room and the spec page hash it into their CSP); the operating model moves onto the shared tokens so it has a light
  theme; the gallery drops its own copy
  Verify: `python3 tests/look_check.py` exits 0 with a browser; `tests/theme_proof.py` with the Playwright venv exits 0
