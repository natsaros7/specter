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
- **Gates.** Tasks 1 to 4: `python3 tests/spec_view_test.py` first, then `sh tests/gates.sh --docker` (G1 to G4 and
  G6, each rc captured, output under `$TMPDIR`). Task 5: `sh tests/gates.sh --docker`. Task 6:
  `sh tests/gates.sh --only G4`, then `sh tests/gates.sh --docker`.

- [ ] 1 **Leads, decisions parser, lint findings.** `spec_format.py` and five `spec_lint` lines, test first — [REQ-V230-01] [REQ-V230-02] [REQ-V230-03] [REQ-V230-14]
  Touches: `kit/scripts/spec_format.py`, `kit/scripts/spec_lint.py`, `.specs/spec-kit.json` (the pin, per Q1),
  `tests/spec_view_test.py`, `tests/spec_view/decisions.md`, `tests/sections/lint.sh` (section 13f), `tests/sections.order`.
  Goal: leads and decisions entries parse as pure functions, and the lint FAILs malformed entries only
  Read: design.md Summaries, The decisions block, Lint findings; `kit/scripts/spec_lint.py#lint_feature`
  Do: save the FAIL lines of both lints first; freeze this design's block as `tests/spec_view/decisions.md`; write the
  cases red (every FAIL rule, the WARNs, the frozen block's ids and keys, an id-like heading with prose); then the code
  Gate: `python3 tests/spec_view_test.py` exits 0, the saved FAIL lines are unchanged, then `sh tests/gates.sh --docker` exits 0
- [ ] 2 **The page, without the graph.** Header, picture, cards and copy line, requirements, escaping and CSP, remembered picks and Discuss notes, `--out`, `--all` · after: 1 — [REQ-V230-04] [REQ-V230-05] [REQ-V230-06] [REQ-V230-07] [REQ-V230-09] [REQ-V230-11] [REQ-V230-13] [REQ-V230-15]
  Touches: `kit/scripts/spec_view.py`, `tests/spec_view_test.py`.
  Goal: `spec_view.py <feature>` writes the spike's page, every word from the spec files, safe for hostile text
  Read: design.md The page, Decision cards (Remembered picks); `kit/scripts/spec_report.py` (CSS, progress, status); the spike's page
  Do: cases red (byte-identical reruns, no subprocess or webbrowser, hostile text, old feature, the line rules, every
  Remembered picks and discuss hook, the JSON round trip, superseded entries, symlinks, `../x`), then the script
  Gate: `python3 tests/spec_view_test.py` exits 0, then `sh tests/gates.sh --docker` exits 0
- [ ] 3 **The task graph.** Edges, reduction, layers, bend points, orthogonal routes, states, legend, tip · after: 2 — [REQ-V230-08]
  Touches: `kit/scripts/spec_view.py`, `tests/spec_view_test.py`.
  Goal: the tasks section draws the real order from `after:` with no edge across a node
  Read: design.md Task graph; `orchestrator/specter_run.py#ready_tasks`
  Do: cases red (v200's shape, a chain, unknown id, self edge, unreadable `after:`, `11.1`, cycle, the geometry check,
  legend classes), then the layout; past 450 lines in `spec_view.py`, move it to `kit/scripts/spec_graph.py`
  Gate: `python3 tests/spec_view_test.py` exits 0, then `sh tests/gates.sh --docker` exits 0
- [ ] 4 **ADR stubs.** `--adr` prints one Markdown stub per decided entry · after: 2 — [REQ-V230-10]
  Touches: `kit/scripts/spec_view.py`, `tests/spec_view_test.py`.
  Goal: decided entries become ADR stubs with no hand typing
  Read: design.md ADR export (Q3 a: Markdown on stdout)
  Do: cases red (decided, reversing, open, none decided), then the output
  Gate: `python3 tests/spec_view_test.py` exits 0, then `sh tests/gates.sh --docker` exits 0
- [ ] 5 **A gate renders every page.** G2 and G4 run `spec_view.py --all` into a temporary folder; `report.html` ignored · after: 3, 4 — [REQ-V230-13] [REQ-V230-14]
  Touches: `tests/gates.sh` (the G2 and G4 lines: reserved list, the maintainer merges), `.gitignore`,
  `tests/spec_view_test.py`.
  Goal: every feature's page renders on every push, and nothing is opened or left behind
  Read: design.md Approach (the gate row); `tests/gates.sh` G2 and G4
  Do: red first: a case that the G2 and G4 lines of `tests/gates.sh` contain `spec_view.py` and `--all`; then add
  `d=$(mktemp -d) && trap 'rm -rf "$d"' EXIT && python3 kit/scripts/spec_view.py --specs <specs> --all --out-dir "$d"`
  to both lines (the trap removes the folder on failure too)
  Gate: `python3 tests/spec_view_test.py` exits 0, then `sh tests/gates.sh --docker` exits 0
- [ ] 6 **The flow produces the page.** Playbook, planner card, feature templates, reference, changelog · after: 2 — [REQ-V230-11] [REQ-V230-12]
  Touches: `kit/playbooks/new-feature.md` (§3 the block and leads, §6 the page, the Evidence screenshot, the recording
  rule), `kit/roles/planner.md`, `kit/templates/feature/{requirements,design,tasks}.md`, `docs/reference.md`, `CHANGELOG.md`,
  `.specs/steering/spec-rules.md` §4 (rule text: the maintainer's edit), `tests/spec_view_test.py`.
  Goal: every spec PR, on any repo with the kit, comes with the page and a screenshot of it
  Read: REQ-V230-11 and 12; design.md Decision cards (recording)
  Do: red first: cases that `new-feature.md` and `planner.md` contain `spec_view.py` and the template contains
  `## Decisions` and `- recommended:`; then extend each named file in place; add no new playbook
  Gate: `python3 tests/spec_view_test.py` exits 0, `sh tests/gates.sh --only G4` exits 0, then `sh tests/gates.sh --docker` exits 0
- [ ] 7 **Proof on real specs.** Render v230 and v200, screenshots in the story PR's Evidence, a click and a reload in a real browser · after: 5, 6 — [REQ-V230-11] [REQ-V230-12] [REQ-V230-15]
  Touches: this feature's design.md (the recorded picks), the story PR body, the orphan `evidence` branch.
  Goal: the pages render real specs, a pick survives a reload, and a pasted line lands in design.md
  Read: design.md Decision cards; `sh tests/shots.sh` usage
  Do: render both pages, shoot them at 1280 and 390 px; in Playwright (when present) click Pick on one card, check the
  badge and `✓ Picked`, type a note, check the copied block, reload, check pick and note are still there, press Reset;
  record a pasted line, render again. No red-first test: this is a proof run on real specs in a real browser, and its
  transcript and screenshots are the Evidence; the hooks it clicks are already tested in task 2
  Gate: `sh tests/gates.sh --docker` exits 0
