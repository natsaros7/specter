# v290 Docs truth: one newcomer path, pictures drawn from the code, a drift check for each — Requirements

Status: Done 2026-12-20 (story PR #716 to main; Q1 to Q7 decided by the planner on the maintainer's delegation, #686; see design.md Decisions)
Tracker: #679 (docs and diagrams audit; folds #91, #507, #538, #550). Part of v1 (#686), its item 5 "lean the docs".
Branch `spec/v290-docs-truth`; story branch `story/docs-truth/integration`, cut from `main` once v280 (#691) is there.
Size M: one kit rule, one data table, one generator module, one docs check; the rest is prose.

## In short

| | Today (`840a001`) | After v290 |
|---|---|---|
| Newcomer path | README, then a 77-line how-it-works page that predates the organizer, no glossary | README → `docs/glossary.md` → a short `docs/how-it-works.md` built around two generated pictures |
| Pictures of one task | 6, disagreeing (models, stations, rungs) | 2 views drawn from `docs/lifecycle.md` and the code; the rest deleted or linked |
| Label truth | typed into `docs/design/docs_diagrams.py`; the gate only compares the file with the script | counts, models, rounds, kinds, rungs, tiers and seats read from the code, the example config and the roster |
| Code pointers in docs | 60 `file:line` in `docs/guardrails.md`, 17 of 22 checked point elsewhere; 81 `file:symbol` cells no lint reads | `path#symbol`, checked by `spec_lint --cites` in G4; a line pointer in a checked doc fails |
| Orchestrator README | 430 lines: operations, config, journal, threat model, history | a short operator guide; a config reference checked against `orchestrator/core.py`; the threat model in `docs/guardrails.md` |

## Why

Read at `840a001` (main, 2026-12-18) with the audits `~/.specter-run/audit-2026-12-18/audit-prose.md` and
`audit-visuals.md` (16 wrong claims, 25 undefined terms, 6 duplicate pictures), each item below checked again in this tree.

- **The pictures lie and the gate cannot see it.** `docs/img/factory-line.svg` says the Builder runs on Sonnet; both
  example configs run it on `claude-haiku-5-5`. The label is typed in `docs/design/docs_diagrams.py` (its `STATIONS`
  and `ROSTER` lists, lines 116-222 at `840a001`), and the G4 check (`tests/look_check.py#should_pass_every_generator_check`)
  proves only that the file equals the script's output. Six pictures of one task disagree on models, stations and rungs.
- **Code pointers drift.** `docs/guardrails.md` holds 60 line citations (counted with spec_lint's citation pattern);
  17 of the 22 the audit opened point at other code. Its Where column writes `file:symbol` (81 cells), a form
  `kit/scripts/spec_lint.py#cites` does not read, and the lint reads only `.md` files under `.specs/`. A run over
  `docs/` (`spec_lint.py --specs docs --cites`) gives 273 FAIL of 766, nearly all in dated records.
- **A constant cannot be cited.** `kit/scripts/spec_lint.py#definitions` finds a Python `def` or `class` only, so the
  rung map and the round list (module constants in `orchestrator/escalation.py` and `orchestrator/dispatch.py`) have no
  checkable citation.
- **No glossary, no newcomer path.** "the bar", "rung", "seat", "station", "story" and 20 more terms are used without a
  definition; `docs/how-it-works.md` never mentions `organize.py`; `kit/docs/pipeline.md` repeats it with a stale
  "Today the orchestrator still stops every halt for the human" (line 28 at `840a001`).
- **The operator README is a reference, a guide, a design record and a threat model in one.** `orchestrator/README.md`
  is 430 lines; its config keys are spread over nine places, and the `timeout_s` default (2700, in
  `orchestrator/config.py#load_config`) is in no prose. Every fix there is a guarded, by-hand edit.

## User story

As the maintainer (and the next person to read specter), I want one short path through the docs whose pictures and code
pointers are drawn or checked from the code, so that I read the important parts first and a gate turns red when a doc
stops matching the code.

## Requirements

Terms: **a checked doc** is a `.md` file matched by the `cite_docs` globs of `.specs/spec-kit.json`. **The views** are
`docs/img/story-journey.svg`, `docs/img/task-run.svg` and `docs/overview/task-flow.html`. **A fact label** is a count, a
model, a round's role, a halt kind, a category, a rung, a cause, a role's tier or a seat's state drawn in a picture.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V290-01] | **Docs outside `.specs/` cite code by symbol, and G4 checks them.** `spec_lint.py --cites` SHALL also read every checked doc and resolve its citations as it does a spec's. A line citation (`path:N`, `path#LN`) in a checked doc SHALL FAIL (`line citation in a checked doc: cite a symbol`); the pinned form stays allowed. A `path#NAME` into a `.py` file SHALL also resolve to a column-0 assignment (`NAME =`, `NAME: T =`). A project without `cite_docs` gets today's result. Specter lists `docs/guardrails.md`, `docs/glossary.md`, `docs/how-it-works.md`, `docs/lifecycle.md`, `docs/factory-config.md` and `orchestrator/README.md`. | `tests/sections/citations.sh` (G3): a checked doc with a good symbol passes; a renamed symbol FAILs; a line citation FAILs; a constant resolves; a doc outside the globs is not read; without the key the count is unchanged. `python3 kit/scripts/spec_lint.py --specs .specs --cites` exits 0 with `docs/guardrails.md`'s citations counted. |
| [REQ-V290-02] | **One lifecycle table, traced from the code.** `docs/lifecycle.md` SHALL hold the phases, every step (id, name, actor, where, checks, halt kinds on failure) and every check (id, what it verifies, where) of a story and a task run, traced at the story branch's base (after v280; v266 too when it is on `main` first, else v266's PR edits the table). Every script step's and check's Where SHALL hold a `path#symbol`; a human or platform step says `GitHub`. | It is a checked doc: `spec_lint --cites` exits 0. `python3 docs/design/docs_diagrams.py check` exits 1 naming the row for a halt kind that is not a key of the rung map, a check id used but not defined, or a script step with no `path#symbol`. |
| [REQ-V290-03] | **The pictures are drawn from that table and the code.** `docs/design/lifecycle_views.py`, called from `docs_diagrams.py`, SHALL write the views. Every fact label in the views, `docs/img/org-chart.svg`, `docs/img/ladder.svg`, `docs/overview/trust-layer.svg` and `docs/assets/lint-demo.svg` SHALL come from `docs/lifecycle.md`, the rung map and round list in the orchestrator, `orchestrator/config.example.json`'s runners, `orchestrator/config.py#load_config`'s defaults, the roster in `kit/roles/README.md` (`tests/org_check.py#parse_readme`), the human values in `kit/scripts/tiers.py`, or a run of `spec_lint --cites` on `examples/cite-demo`. | `docs_diagrams.py check` exits 0 (G4, through `tests/look_check.py`). In the PR transcript, each planted change prints `stale:` for the pictures that draw it: a rung in the map, a runner model in the example config, a roster seat. The reviewer finds no model id, kind, rung or tier literal in the generator outside those reads. |
| [REQ-V290-04] | **One picture per subject.** `factory-line.svg`, `factory-flow.svg` and `factory-cast.svg` and their generator code, `docs/design/factory-v2/` and `docs/overview/factory-appendix.html` SHALL be deleted (the appendix's pain table and direction check are dropped, its stage table is `docs/lifecycle.md`); `docs/ui/img/` stays (the UI brief embeds it for board v2); `docs/ui/SPECTER_UI_BRIEF.md`'s state diagram SHALL become a link to the task-flow page; `docs/overview/factory.html`'s trial-timeline SVG SHALL give way to `task-run.svg`. Every embed and link SHALL point at what remains. | `git grep` of each deleted name outside dated records (`.specs/features/`, `docs/retro/`, `docs/evals/`, `docs/reviews/`, `docs/research/`, `docs/superpowers/`, `tests/pr_bodies/`, `CHANGELOG.md`) prints nothing; `python3 tests/readme_check.py` and `python3 tests/docs_check.py` exit 0. |
| [REQ-V290-05] | **An operator guide, a checked config reference, one threat model.** `orchestrator/README.md` SHALL be an operator guide (run, board, container, platform, routing by rung, what a run records, resume, organizer) of at most 200 lines. `docs/factory-config.md` SHALL list every config key with its default and range. The README's threat model SHALL move into `docs/guardrails.md`'s threat section. `tests/docs_check.py`, run in G4, SHALL fail on a key a `warn_unknown` call in `orchestrator/` names that has no row, on an `organize.*` key read through `org.get(...)` in `orchestrator/` that has no row, on a documented default that differs from what `load_config` returns for a config without the key, on a numeric range `a..b` whose bounds `load_config` does not accept or whose outside values it does not refuse, and on a broken relative link in a checked doc. | `python3 tests/docs_check.py` exits 0; with `timeout_s`'s default changed in a scratch copy it prints the key and both values and exits 1 (PR transcript); `sh tests/gates.sh --docker --only G4` exits 0; `wc -l orchestrator/README.md` ≤ 200. |
| [REQ-V290-06] | **One newcomer path, important parts first.** README's Docs section SHALL lead with README → `docs/glossary.md` → `docs/how-it-works.md`. The glossary SHALL define each term below in one line with a link to its owner doc. `docs/how-it-works.md` SHALL open with a summary of at most 5 lines and the story-journey picture, then where a human acts, then the task-run picture and links to `docs/lifecycle.md` and the task-flow page; at most 120 lines. `kit/docs/pipeline.md` SHALL be merged into it and deleted, its kit links repointed. Terms: the bar (and the merge bar), rung, seat, station, story, epic, card, plan issue, integration branch, pass list, round and fix round, halt, held, escalation, cause, tripwire (its three kinds), trust layer, guarded path, `guarded-task`, tier (risk tier and model tier), Maintainer, reviewer and Inspector, the factory, the orchestrator, `specter-run`, the driver, Evidence (block, branch, per tier), R0 to R3, a vNNN id, design ids (D7, O9, Q3), decision A, the gate names (G1 Yoda to MAGI). | `tests/docs_check.py` (links) and `tests/org_check.py` (retired names, now over `docs/*.md`) exit 0; the reviewer ticks every term; `wc -l docs/how-it-works.md` ≤ 120; `git grep -n 'pipeline\.md'` outside dated records, `tests/sections/upgrade.sh` and `examples/acme-shop/eval/README.md` prints nothing. |
| [REQ-V290-07] | **Every wrong or stale claim the audit found is fixed, except v280's.** Each item of design.md's claims table SHALL be fixed in the file it names. v280's doc edits (its requirement 08: `orchestrator/README.md` routing and budget text, `kit/playbooks/escalate.md`, the seats sentence of `docs/how-it-works.md`, `CHANGELOG.md`) are kept as v280 wrote them and moved, never rewritten. | The PR of each task lists the rows it fixed; the story PR ticks every row with its file; `sh tests/gates.sh --docker` exits 0 at the story tip. |
| [REQ-V290-08] | **The drift checks stay cheap.** The checks of REQ-V290-01 to 06 SHALL run inside G4's existing command plus one `tests/docs_check.py` call; no new gate row, no network, no dependency; kit scripts stay Python 3.8 clean and `spec_lint.py`'s pin rises by no more than the lines it adds (at most 15). | G4's wall time on the host before and after, in the story PR (target: under 5 s added); `sh tests/gates.sh --docker --only G1` exits 0. |
| [REQ-V290-09] | **The v290 review follow-ups** (#711). `spec_lint.py` SHALL refuse a `cite_docs` or `cite_ignore_globs` that is not a list of strings (exit 1, naming the key): a string would be read a character at a time, and its `*` would match every file. A doc that two `cite_docs` globs match, or that `--cites` reads anyway as a spec, SHALL be read once, and a column-0 `X == 1` SHALL define nothing. `docs/reference.md` SHALL say that a column-0 `NAME =` inside a triple-quoted string counts as a definition. | G3 5m(p): four overlapping globs give the 6 citations of 5m(l); 5m(q): a citation of EQ, whose only line is `EQ == 1`, is symbol not found; 5m(r): each key as a string exits 1 naming it. Each goes red when its line in `spec_lint.py` is removed. |

## Out of scope

- **New features, restyling, a new gate row.** The look (palette C, `docs/design/style.md`) and the gate table stay.
- **v280's doc edits** (its requirement 08). This story moves that text, never rewrites it.
- **Gate display names in the Gates table or `tests/gates.sh` output** (#91). A label change resets every gated head
  (`ready.py` reads the table); the names go in the glossary and AGENTS.md's prose.
- **`examples/acme-shop/eval/README.md`'s mention of `pipeline.md`.** It records the protocol of past eval runs, and an
  edit outside `.specs/` there makes G5 mandatory.
- **The method and brand pictures** (`learning-loop`, `workflow`, `go-flow`, `daily-loop`, `logo`, `social-preview`):
  they state no fact label; `roadmap.svg` stays a release-time picture, checked by G4's release line.
- **Code fixes the audit found** (`orchestrator/board_view.py` on Python 3.8, #550 item 2; the observations v280 does not
  take). Only the stale docstring in `orchestrator/escalation.py` (#538 item 1) is fixed, if v280 left it.
- **The deck (HTML and PDF).** Refreshed at the next release, as AGENTS.md's release rule says; v290 is not a release.
- **`docs/ui/img/`.** Kept: `docs/ui/SPECTER_UI_BRIEF.md` embeds it and board v2 (milestone `next`) builds on that brief.

## Open decisions

None. Q1 to Q7 in design.md were decided on the maintainer's delegation (#686).
