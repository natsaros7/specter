# v230 Visual spec review — Tasks

Deploy impact: kit. Projects get `spec_view.py` and `spec_format.py` on upgrade; `spec_lint` FAILs a malformed
decisions entry (no existing spec has one) and WARNs on missing leads in `Proposed` features. No config, no installer
change. On specter, G2 and G4 render every feature's page.

## ▶ Resume here (2026-12-10)

- **Goal.** #513: one local page per feature (what changes, decisions to pick, task graph, requirements), generated
  from the spec files with no AI; picks persist in design.md and export as ADR stubs.
- **How.** Story branch `story/visual-spec-review/integration`; task branches `story/visual-spec-review/task-<n>`.
  Tasks 1 to 5 are trust layer (design.md, first paragraph): built by hand on deep, inspected deep. Task 7 is the
  controller's. Q1 to Q3 decided 2026-12-10 (all a): the spec_lint pin moves 977 to 982 in task 1.
- **Gates.** Tasks 1 to 6: `SPEC_VIEW_REQUIRE_NODE=1 python3 tests/spec_view_test.py` on the host first (`node`
  required there), then `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured, output under `$TMPDIR`);
  task 6 also `sh tests/gates.sh --only G4`. Task 7: the Playwright proof, then `sh tests/gates.sh --docker`.

- [x] 1 **Leads, decisions parser, lint findings.** `spec_format.py` and five `spec_lint` lines, test first — [REQ-V230-01] [REQ-V230-02] [REQ-V230-03] [REQ-V230-14]
  Touches: `kit/scripts/spec_format.py`, `kit/scripts/spec_lint.py`, `.specs/spec-kit.json` (the pin, per Q1),
  `tests/spec_view_test.py`, `tests/spec_view/decisions.md`, `tests/sections/lint.sh` (section 13f), `tests/sections.order`.
  Goal: leads and decisions entries parse as pure functions, and the lint FAILs malformed entries only
  Read: design.md Summaries, The decisions block, Lint findings; `kit/scripts/spec_lint.py#lint_feature`
  Do: save the FAIL lines of both lints first; freeze this design's block as `tests/spec_view/decisions.md`; write the
  cases red (every FAIL rule, the WARNs, the frozen block's ids and keys, an id-like heading with prose); then the code
  Gate: `SPEC_VIEW_REQUIRE_NODE=1 python3 tests/spec_view_test.py` exits 0, the saved FAIL lines are unchanged, then `sh tests/gates.sh --docker` exits 0
- [x] 2 **The page, without the graph.** Header, picture, cards and copy line, requirements, escaping and CSP, remembered picks and Discuss notes, `--out`, `--all` · after: 1 — [REQ-V230-04] [REQ-V230-05] [REQ-V230-06] [REQ-V230-07] [REQ-V230-09] [REQ-V230-11] [REQ-V230-13] [REQ-V230-15]
  Touches: `kit/scripts/spec_view.py`, `tests/spec_view_test.py`.
  Goal: `spec_view.py <feature>` writes the spike's page, every word from the spec files, safe for hostile text
  Read: design.md The page, Decision cards (The logic script, Remembered picks); `kit/scripts/spec_report.py` (CSS, progress, status); the spike's page
  Do: cases red (byte-identical reruns, no subprocess or webbrowser, hostile text, old feature, the line rules, every
  Remembered picks and discuss hook, the JSON round trip, superseded entries, symlinks, `../x`, and the `node`
  cases on the logic script: `copyText`, `restore`, `recorded`, `storageKey`, `clean`), then the script
  Gate: `SPEC_VIEW_REQUIRE_NODE=1 python3 tests/spec_view_test.py` exits 0 on the host (no SKIP), then `sh tests/gates.sh --docker` exits 0
- [x] 3 **The task graph.** Edges, reduction, layers, bend points, orthogonal routes, states, legend, tip · after: 2 — [REQ-V230-08]
  Touches: `kit/scripts/spec_view.py`, `tests/spec_view_test.py`.
  Goal: the tasks section draws the real order from `after:` with no edge across a node
  Read: design.md Task graph; `orchestrator/specter_run.py#ready_tasks`
  Do: cases red (v200's shape, a chain, unknown id, self edge, unreadable `after:`, `11.1`, cycle, the geometry check,
  legend classes), then the layout; past 450 lines in `spec_view.py`, move it to `kit/scripts/spec_graph.py`
  Gate: `SPEC_VIEW_REQUIRE_NODE=1 python3 tests/spec_view_test.py` exits 0, then `sh tests/gates.sh --docker` exits 0
- [x] 4 **ADR stubs.** `--adr` prints one Markdown stub per decided entry · after: 2 — [REQ-V230-10]
  Touches: `kit/scripts/spec_view.py`, `tests/spec_view_test.py`.
  Goal: decided entries become ADR stubs with no hand typing
  Read: design.md ADR export (Q3 a: Markdown on stdout)
  Do: cases red (decided, reversing, open, none decided), then the output
  Gate: `SPEC_VIEW_REQUIRE_NODE=1 python3 tests/spec_view_test.py` exits 0, then `sh tests/gates.sh --docker` exits 0
- [x] 5 **A gate renders every page.** G2 and G4 run `spec_view.py --all` into a temporary folder; `report.html` ignored · after: 3, 4 — [REQ-V230-13] [REQ-V230-14]
  Touches: `tests/gates.sh` (the G2 and G4 lines: reserved list, the maintainer merges), `.gitignore`,
  `tests/spec_view_test.py`.
  Goal: every feature's page renders on every push, and nothing is opened or left behind
  Read: design.md Approach (the gate row); `tests/gates.sh` G2 and G4
  Do: red first: a case that the G2 and G4 lines of `tests/gates.sh` contain `spec_view.py` and `--all`; then add
  `d=$(mktemp -d) && trap 'rm -rf "$d"' EXIT && python3 kit/scripts/spec_view.py --specs <specs> --all --out-dir "$d"`
  to both lines (the trap removes the folder on failure too)
  Gate: `SPEC_VIEW_REQUIRE_NODE=1 python3 tests/spec_view_test.py` exits 0, then `sh tests/gates.sh --docker` exits 0
- [x] 6 **The flow produces the page.** Playbook, planner card, feature templates, reference, changelog · after: 2 — [REQ-V230-11] [REQ-V230-12]
  Touches: `kit/playbooks/new-feature.md` (§3 the block and leads, §6 the page, the Evidence screenshot, the recording
  rule), `kit/roles/planner.md`, `kit/templates/feature/{requirements,design,tasks}.md`, `docs/reference.md`, `CHANGELOG.md`,
  `.specs/steering/spec-rules.md` §4 (rule text: the maintainer's edit), `tests/spec_view_test.py`.
  Goal: every spec PR, on any repo with the kit, comes with the page and a screenshot of it
  Read: REQ-V230-11 and 12; design.md Decision cards (recording)
  Do: red first: cases that `new-feature.md` and `planner.md` contain `spec_view.py` and the template contains
  `## Decisions` and `- recommended:`; then extend each named file in place; add no new playbook
  Gate: `SPEC_VIEW_REQUIRE_NODE=1 python3 tests/spec_view_test.py` exits 0, `sh tests/gates.sh --only G4` exits 0, then `sh tests/gates.sh --docker` exits 0
- [x] 7 **Proof on real specs.** Render v230 and v200, screenshots in the story PR's Evidence, the required browser proof · after: 5, 6 — [REQ-V230-11] [REQ-V230-12] [REQ-V230-15]
  Touches: `tests/spec_view_proof.py` (new, run by hand: Playwright drives Chromium on the page), this feature's
  design.md (the recorded picks), the story PR body, the orphan `evidence` branch.
  Goal: the pages render real specs, a pick survives a reload, and a pasted line lands in design.md
  Read: design.md Decision cards; `sh tests/shots.sh` usage
  Do: on the controller's machine, before the final story PR: render both pages, shoot them at 1280 and 390 px; write
  `tests/spec_view_proof.py` (the Playwright Python that `tests/shots.sh` finds: `SPECTER_PLAYWRIGHT_PY` or
  `~/.specter-run/venv-playwright`): click Pick on a card, check the badge and `✓ Picked`, type a note, check the
  copied block, reload, check pick and note survive, re-render with a changed `decided:` and check that entry reset,
  press Reset and check the recorded picks; record a pasted line, render again. Required, not skippable: no
  Playwright means the task is blocked, not done
  Gate: `<playwright python> tests/spec_view_proof.py` exits 0 (transcript in the story PR's Evidence), then `sh tests/gates.sh --docker` exits 0
- [x] 8 **The page wears the one specter look.** The kit gets the style module; `spec_view.py` draws with it · after: 2, 3 — [REQ-V230-16]
  Touches: `kit/scripts/specter_style.py`, `kit/scripts/tokens.json`, `kit/scripts/fonts/` (moved from `docs/design/`),
  `docs/design/specter_style.py` (now a re-export), `docs/design/diagram-template.svg`, `kit/scripts/spec_view.py`,
  `tests/spec_view_test.py`, `docs/design/style.md`, `CHANGELOG.md`.
  Goal: the page opens in cream paper or plum night with pen edges, stars and pastel cards, offline
  Read: REQ-V230-16; `docs/design/style.md`
  Do: red first: the cases named in REQ-V230-16; move the module, the tokens (palette C) and the font into the kit; add
  `star(css=True)`, `glyph()` and `chip()`; swap the page's CSS, graph nodes, edges and progress row; no behaviour change
  Gate: `SPEC_VIEW_REQUIRE_NODE=1 python3 tests/spec_view_test.py` exits 0 on 3.8 and current, `python3 docs/design/specter_style.py check` exits 0, `sh tests/gates.sh --docker` exits 0
