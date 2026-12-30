# v290 Docs truth — Tasks

Deploy impact: kit and docs. Projects get `cite_docs` in `spec-kit.json` (default `[]`: nothing changes) and constants
as citation targets, and lose `.specs/kit/docs/pipeline.md` on upgrade. Specter's docs, pictures and orchestrator README
change in place. No installer change, no config key for the factory, no new gate row.

## ▶ Resume here (2026-12-18)

- **Goal.** #679 under v1 (#686): one newcomer path; every picture drawn from code-derived data; every code pointer in a
  doc checked; every wrong claim the audit found fixed; a cheap drift check in G4 for each.
- **How.** Story branch `story/docs-truth/integration` from `main` once v280 is there (and v266, if it lands first: the
  lifecycle table is traced after both; if v266 lands later, its PR edits `docs/lifecycle.md`). Task branches `story/docs-truth/task-<n>`. Tasks 1 to 3 touch the trust row or
  guarded paths: built by hand on deep, reviewed deep. Task 4 is docs and kit tiers: the factory may build it. Waves: 1;
  then 2 and 3 in parallel; then 4; then 5.
- **Decisions.** Q1 to Q7 in design.md, decided 2026-12-18 by the planner on the maintainer's delegation (#686).
- **Gates.** Every task: its own check below, then `python3 kit/scripts/gates.py --specs .specs --head <sha> --base
  origin/story/docs-truth/integration`, rc captured, output under `$TMPDIR`; the PR handed over with `handover.py`.

- [x] 1 **Docs cite code by symbol, checked.** `cite_docs`, the line rule, constants; guardrails.md by symbol — [REQ-V290-01] [REQ-V290-07] [REQ-V290-08]
  Goal: a renamed function or constant turns G4 red in every doc that cites it, and no doc cites a line number
  Read: design.md Checked docs, Claims fixed (task 1 rows), Q1; `kit/scripts/spec_lint.py#cites`;
  `kit/scripts/spec_lint.py#definitions`; `tests/sections/citations.sh`
  Do: red first: the new citations.sh cases fail (no `cite_docs`, a constant unresolved); then the code, the two
  `spec-kit.json` files and the docs line. Then `docs/guardrails.md`: every `file:line` and `file:symbol` cell becomes
  `path#symbol` (a method by its own name when unique in its file, else its class; a file with no one symbol keeps a
  plain path, no line), plus claims 1, 6, 13, 14 and 15. `spec_lint.py` stays Python 3.8 clean; its pin rises by the
  lines added, at most 15, named in the PR as a reserved-list item. `kit/scripts/spec_report.py` calls `cites()` too:
  its Citations card now lists doc citations; say so in the PR. Use `os.path.relpath` where `cites` calls
  `md.relative_to(specs)` (it raises for a doc outside `.specs/`). Trust layer: built by hand on deep; deep review
  Verify: `sh tests/gates.sh --docker --only G3` exits 0 with the new citations cases; `python3 kit/scripts/spec_lint.py
  --specs .specs --cites` exits 0 and its count grows by guardrails.md's citations; `sh tests/gates.sh --docker --only G1`
  and `--only G4` exit 0; then the full gates through `gates.py --head`
- [x] 2 **Every picture from code-derived data.** `docs/lifecycle.md`, the views, fact labels read, duplicates out · after: 1 — [REQ-V290-02] [REQ-V290-03] [REQ-V290-04]
  Goal: the maintainer's task-flow page lives in the repo, and a change to the code, the config or the roster makes the
  pictures that draw it stale in G4
  Read: design.md The lifecycle table, The views, One picture per subject, Q2 to Q4;
  `~/.specter-run/audit-2026-12-18/task-lifecycle.json`, `gen_lifecycle.py`, `build_task_flow.py` (the seed);
  `docs/design/docs_diagrams.py#org_chart`; `docs/design/docs_diagrams.py#ladder`; `docs/design/docs_diagrams.py#lint_demo`;
  `tests/org_check.py#parse_readme`; `docs/design/style.md`
  Do: red first: `docs_diagrams.py check` fails on the new `FILES` entries (no file yet) and on a planted unknown kind in
  `docs/lifecycle.md`; then trace the table at the story base, port the views, switch the fact labels to their sources,
  delete what design.md's picture table deletes (not `docs/ui/img/`) and repoint every embed; the roster block of
  `kit/docs/org-chart.html` is generated between its new markers; `docs_diagrams.py`'s `pipeline.md` comment goes.
  Split `build_task_flow.py`'s `task_run` (103 lines) under hygiene's function budget. In the PR: the transcript of three planted
  changes (a rung, a runner model, a roster seat) each printing `stale:`, then reverted; a screenshot of
  `task-flow.html` (light and dark). Built by hand on deep (tests/); deep review
  Verify: `python3 docs/design/docs_diagrams.py check` exits 0; `python3 kit/scripts/spec_lint.py --specs .specs --cites`
  exits 0; `python3 tests/look_check.py` and `python3 tests/org_check.py --root . --config orchestrator/config.example.json`
  exit 0; `git grep` of each deleted name outside dated records prints nothing; then the full gates through `gates.py
  --head`
- [x] 3 **Operator guide, config reference, check.** README split, `docs/factory-config.md`, `tests/docs_check.py` in G4 · after: 1 — [REQ-V290-05] [REQ-V290-07] [REQ-V290-08]
  Goal: the operator reads a short guide; every config key and default is written down, and G4 fails when the code and
  the page disagree
  Read: design.md Operator guide, config reference, docs check, Claims fixed (task 3 rows), Q6, Q7;
  `orchestrator/config.py#load_config`; `orchestrator/core.py#warn_unknown`; `kit/scripts/readme_check.py#broken_links`;
  v280 requirement 08 (its README text moves as is)
  Do: red first: `tests/docs_check.py` fails on today's tree (no `docs/factory-config.md`; `timeout_s` undocumented); then
  the page, the README split (claims 10, 11, the round wording, the docstring), the threat model into
  `docs/guardrails.md`, AGENTS.md's rows, one `&& python3 tests/docs_check.py` in G4's command (v265's `Runs on` already
  claims what it reads: no table edit), and the line citations design.md's Task 3 Touches lists turned into the pinned
  form at `840a001` before the README shrinks. In the PR: the transcript of `timeout_s`'s default changed in a scratch copy (exit 1, key
  and both values), and G4's host wall time before and after. Guarded and trust layer: built by hand on deep; deep review
  Verify: `python3 tests/docs_check.py` exits 0; `wc -l orchestrator/README.md` ≤ 200; `python3 kit/scripts/spec_lint.py --specs .specs --cites` exits 0 (no
  citation past the shorter README); `sh tests/gates.sh --docker --only G4` and `--only G6` exit 0; then the full gates through `gates.py --head`
- [x] 4 **One newcomer path, short pages first.** Glossary, how-it-works rewritten, pipeline.md merged, kit claims fixed · after: 2, 3 — [REQ-V290-06] [REQ-V290-07]
  Goal: a newcomer reads README, the glossary and a 120-line how-it-works and knows what runs, who acts and where to
  look next
  Read: design.md Newcomer path, Claims fixed (task 4 rows), Q5; `docs/lifecycle.md`; `docs/overview/task-flow.html`;
  `kit/roles/README.md`; `kit/docs/pipeline.md` (merged here); `audit-prose.md` "Undefined or inconsistently used terms"
  Do: red first: `python3 tests/readme_check.py` fails once `docs/glossary.md` is in README's Docs list and not yet written;
  first the line citations design.md's Task 4 Touches lists turned into the pinned form at `840a001`;
  then the glossary (every term REQ-V290-06 names), how-it-works top to bottom as design.md orders it (v280's seats
  sentence kept as written), pipeline.md merged and deleted with its kit links repointed, and claims 3, 5, 6, 7, 8, 9, 12
  and the organize row. Plain words, the important part first in every section, no paragraph over 5 lines. Docs and
  kit tiers: the factory may build it; standard review
  Verify: `python3 tests/docs_check.py`, `python3 tests/readme_check.py` and `python3 tests/org_check.py --root .
  --config orchestrator/config.example.json` exit 0; `wc -l docs/how-it-works.md` ≤ 120; `git grep -n 'pipeline\.md'` outside dated
  records, `tests/sections/upgrade.sh` and `examples/acme-shop/eval/README.md` prints nothing; `spec_lint --cites` exits 0; `sh tests/gates.sh --docker --only G3` exits 0 (the upgrade cases);
  then the full gates through `gates.py --head`
- [x] 5 **Story PR, proof, release notes.** CHANGELOG and the full gate at the story tip · after: 1, 2, 3, 4 — [REQ-V290-07] [REQ-V290-08]
  Goal: the maintainer merges one story PR whose docs match the code, with the drift checks shown going red and green
  Read: the task PRs' transcripts; `docs/overview/README.md` (the release refresh rule)
  Do: CHANGELOG (the story; `cite_docs` and the deleted `pipeline.md` under "Kit, installed on upgrade"; the #550 line);
  open the story PR to `main`, summary first: before → after, the claims table
  ticked, the three planted-drift transcripts, G4's wall time, the reserved-list items (the spec_lint pin, `cite_docs`,
  G4's command, AGENTS.md, the pinned citations in Done specs) for the maintainer's merge. The maintainer merges it
  Verify: `sh tests/gates.sh --docker` exits 0 at the story tip through `gates.py --head`; the story PR's claims table has
  every row ticked
- [x] 6 **The v290 review follow-ups (#711).** Found in the task 1 review · after: 5 — [REQ-V290-09]
  Do: `kit/scripts/spec_lint.py#load_config` checks both keys with `denylist_sha256` in one loop (the file is pinned at its
  size); the no-op `dict.fromkeys` on the checked docs goes; G3 5m(p), 5m(q), 5m(r); the `cite_docs` row in `docs/reference.md`
  Verify: `sh tests/gates.sh --docker --only G3` exits 0; then the full gates through `gates.py --head`
