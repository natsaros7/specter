# v290 Docs truth — Design

Three moves. **Code pointers become symbols, and the lint reads them**: `spec_lint --cites` also reads a list of docs
outside `.specs/`, refuses line numbers there and resolves module constants. **One table of every step and check**
(`docs/lifecycle.md`) feeds two generated views and a page; every count, model, kind, rung, tier and seat in a picture is
read from that table, the code, the example config or the roster at generation time, so `docs_diagrams.py check` (G4)
goes red when the code moves. **One path to read**: README → glossary → a short how-it-works; the orchestrator README
becomes an operator guide, its config keys a reference that `tests/docs_check.py` compares with `orchestrator/core.py`.

Trust: tasks 1 to 3 touch `kit/scripts/*`, `tests/*`, `.specs/spec-kit.json`, `.specs/steering/*`, `AGENTS.md` (the trust
row and guarded paths) or `orchestrator/*` (guarded): **built by hand on deep, reviewed deep**. Task 4 is docs and kit
tiers only: the factory may build it (light builder, standard review); if its run halts, the controller builds it by
hand. Task 5 is the release step, by hand. The spec_lint pin, `cite_docs`, the G4 globs and AGENTS.md are on the
maintainer's reserved list (`kit/roles/README.md`, note 5): they ship in the story PR he merges.

## Depends on (by name, not re-specified)

| From | What this story calls | Used by |
|---|---|---|
| `kit/scripts/spec_lint.py#cites` and `#definitions` | The citation resolver; gains checked docs, the line rule and constants | task 1 |
| `kit/scripts/spec_lint.py#load_config` | Config defaults; gains `cite_docs: []` | task 1 |
| `tests/org_check.py#parse_readme` and `#table` | The roster and a Markdown table reader, reused by the generator | task 2 |
| `tests/org_check.py#check_aliases` | The retired-name scan; its file list gains `docs/*.md` | task 2 |
| `docs/design/docs_diagrams.py#fill` and `#blocked` | Templates and token blocks, unchanged; `FILES` gains the views | task 2 |
| `orchestrator/core.py#load_config` and `#warn_unknown` | Config defaults and the known-key lists the docs check reads | task 3 |
| `kit/scripts/readme_check.py#broken_links` | The relative-link check, reused for every checked doc | task 3 |
| v280 (its requirements 01, 02 and 08) | The rung map with a cause per kind; its README, escalate.md and seats-sentence text | tasks 2, 3, 4 |
| v266 (#682) | The Workspace object moves code the lifecycle table cites | task 2 (traced after it when it lands first; else its PR edits the table) |
| v265 (`Runs on`) | G4's globs already claim `orchestrator/*`, `kit/*`, `examples/*`, `tests/*`: no table edit here | tasks 2, 3 |

## Approach

| Piece | Where | REQs |
|---|---|---|
| Checked docs | `spec_lint.py` (`cite_docs`, the line rule, constants); `.specs/spec-kit.json`; `kit/spec-kit.json` | [REQ-V290-01] |
| guardrails.md by symbol | every `file:line` and `file:symbol` cell becomes `path#symbol` | [REQ-V290-01] [REQ-V290-07] |
| The lifecycle table | new `docs/lifecycle.md` | [REQ-V290-02] |
| The views | new `docs/design/lifecycle_views.py`; `docs_diagrams.py` `FILES` | [REQ-V290-03] |
| Fact labels from data | `org_chart`, `ladder`, `lint_demo`, the trust-layer template in `docs_diagrams.py` | [REQ-V290-03] |
| One picture per subject | deletions, embeds | [REQ-V290-04] |
| Operator guide, config reference, docs check | `orchestrator/README.md`, `docs/factory-config.md`, `docs/guardrails.md`, `tests/docs_check.py`, `tests/gates.sh` | [REQ-V290-05] [REQ-V290-08] |
| Newcomer path | `README.md`, `docs/glossary.md`, `docs/how-it-works.md`, `kit/docs/pipeline.md` gone | [REQ-V290-06] |
| Claims | the table below | [REQ-V290-07] |

### Checked docs ([REQ-V290-01], Q1 a)

`cite_docs` is a list of fnmatch globs on root-relative paths (default `[]`), read by `load_config`. `cites()` walks the
`.md` files under `.specs/` as today, then the files that match a `cite_docs` glob, each once. A checked doc goes through
the same `resolve()` with a path relative to `.specs/` (`../docs/guardrails.md`), so the features, domains and kit rules
never fire for it. In a checked doc a resolved line citation is a FAIL, not a WARN: a line pointer outside a spec has no
Status that ends it. `definitions()` for `.py` also matches `^NAME\s*(:[^=]+)?=` at column 0 (a module constant;
class attributes and locals are indented and stay out). Specter's list is explicit, not `docs/*.md`: `docs/reference.md`
and the dated folders hold forms the rule would refuse for no gain.

### The lifecycle table ([REQ-V290-02], Q2 a)

`docs/lifecycle.md` opens with three lines (what it is, traced at which commit, how to regenerate), then:

```
## Phases
| Phase | Name | Steps |
## Steps
| Id | Phase | Station | Step | Actor | Role | Where | Checks | On failure |
## Checks
| Id | Check | Verifies | Actor | Where |
```

Actor is `script`, `agent` or `human`; Role is a `runners` key (`builder`, `inspector`, `planner`) or empty; Station
groups the task-run steps into the stations the task-run view draws (setup, pass list, build, gates, review, assemble,
publish) and is empty outside phase T; On failure holds the halt kinds in backticks plus plain words (`fix round`,
`exit 2`). Seeded from `~/.specter-run/audit-2026-12-18/task-lifecycle.json` (97 steps, 76 checks, traced at `d4bca0a`),
then traced again at the story base: every Where becomes a `path#symbol` (a method by its own name when unique in the
file, else its class), every kind checked against the rung map after v280.

### The views ([REQ-V290-03], Q3 a, Q4 a)

`docs/design/lifecycle_views.py` is `build_task_flow.py` from the audit moved beside `docs_diagrams.py`: it reads the table
with `org_check.table`, and `docs_diagrams.FILES` gains `docs/img/story-journey.svg` (the eight phases),
`docs/img/task-run.svg` (stations, every check, red exits by kind and rung) and `docs/overview/task-flow.html` (both, the
rung table, every step). The audit's problem list does not move (Q4). Where each fact label comes from:

| Label | Source, read at generation time |
|---|---|
| step and check counts, station checks, on-failure kinds | `docs/lifecycle.md` |
| kinds, categories, rungs, causes; "N halt kinds" | the rung map in `orchestrator/escalation.py` (v280's, with causes) |
| who builds each round ("Builder rounds 0-1, Planner round 2") | the round list in `orchestrator/dispatch.py` |
| a role's model ("Haiku", "Opus") | `orchestrator/config.example.json` `runners.<role>.model` |
| the AI-run cap, the dispatch timeout | `orchestrator/core.py#load_config` on a minimal config |
| roles, tiers, reporting lines, seat today (`org-chart.svg`, `ladder.svg`, and the roster block of `kit/docs/org-chart.html` between new `<!-- roster:start -->` / `<!-- roster:end -->` markers) | `tests/org_check.py#parse_readme` over `kit/roles/README.md` |
| rung names on the ladder | the rung map |
| human values on the trust-layer picture | the human tuple in `kit/scripts/tiers.py` (`fill()` gains one token); "at 0.8.0" goes |
| the lint demo's spec lines and output | `examples/cite-demo/` and a run of `spec_lint.py --cites` on it |

The generator raises, so `check` exits 1, when a backticked kind is not a key of the rung map, a check id is used but not
defined, or a script step's Where has no `path#symbol`. The orchestrator modules are imported with `orchestrator/` on
`sys.path` (as `tests/look_check.py#surfaces` does for `board`); a module whose import has side effects is read with
`ast.literal_eval` of the constant instead.

### One picture per subject ([REQ-V290-04])

| Subject | Keep | Delete or merge |
|---|---|---|
| One task / one story | `story-journey.svg`, `task-run.svg`, `task-flow.html` | `factory-line.svg`, `factory-flow.svg` and their code; `factory-appendix.html`; the UI brief's state diagram becomes a link |
| The company | `org-chart.svg` and its gated HTML twin | `factory-cast.svg` (the same roster again) and its code; its gate names go to the glossary |
| The ladder | `ladder.svg` | nothing |
| Old looks | the gallery, `diagram-template.svg`; `docs/ui/img/` (the UI brief's board pictures, input to board v2) | `docs/design/factory-v2/` (and the UI brief copy in it); `tests/look_check.py`'s exemption for factory-v2 goes |
| Factory story page | `docs/overview/factory.html`, with `task-run.svg` where its trial-timeline SVG was | `factory-appendix.html`: its stage table is `docs/lifecycle.md`; its pain table and direction check are dropped (dated 12-04, before the operating model); its links go |
| Kit loop | `kit/docs/review-loop.md`'s Mermaid (installed; projects get no `docs/`) | nothing |

### Operator guide, config reference, docs check ([REQ-V290-05], Q6 a, Q7 a)

`orchestrator/README.md` keeps, in this order: what it is (5 lines), run it, the board, container runtime, platform mode,
routing by rung (v280's text, as is), what a run records, resume, organizer; each with a link out for the long form. Config
keys go to `docs/factory-config.md` (`| Key | Default | Range | What |`), the threat model to `docs/guardrails.md`'s
threat summary, the probe history ("probed 2026-11-29") and slice notes to links into `.specs/features/v090-orchestrator/`.

`tests/docs_check.py` (one stdlib process, called from G4's command in `tests/gates.sh`):

1. Keys: every string in the tuples passed to `warn_unknown` in `orchestrator/*.py` (an AST walk), with the call's prefix
   argument (`runners.<role>.`, `platform.`), needs a row in `docs/factory-config.md`.
   Also every string a `org.get("<key>")` call names in `orchestrator/*.py` (`organize.story_usd`, `organize.status_issue`),
   and `ROLES` resolved for `warn_unknown(rs, ROLES, "runners.")`.
2. Defaults: for each top-level key (not `runners`, which is required) and each `organize.*` key, the row's Default code
   span equals `json.dumps` of what `core.load_config` returns for the minimal valid config without that key (`-` for
   none; `gate_cpus` reads `= box_cpus`).
   `shortcut: nested platform.* defaults are checked for presence only; upgrade when one gains a default.`
3. Ranges: a Range cell `a..b` is checked by loading `a` and `b` (accepted) and a value just outside each (refused);
   other Range cells are text. `shortcut: enum ranges such as runtime are text, since container needs an env token; upgrade if one drifts.`
4. Links: `readme_check.broken_links` over each checked doc that exists.

### Newcomer path ([REQ-V290-06], Q5 a)

README's Docs section leads with three links (glossary, how-it-works, lifecycle), and its factory section gains three
lines on what the factory is. `docs/glossary.md`: one `| Term | Meaning | Owner doc |` table, alphabetical, one line each.
`docs/how-it-works.md`, top to bottom: summary (≤ 5 lines); the story-journey picture; where you act (approve the spec,
release or decide an escalation, merge the story PR, STOP); the task-run picture with one line per station; when a run
stops (exit codes and the rung table link); the company (org chart, ladder, learning loop, one line each); links to
`docs/lifecycle.md`, the task-flow page, `docs/guardrails.md`, `docs/factory-config.md`. `kit/docs/pipeline.md`'s stage
table and "when the human enters" fold into those sections; every mention found by `git grep -n 'pipeline\.md'` goes:
`kit/docs/review-loop.md` (line 5, a bare `pipeline.md` link) and `kit/roles/builder.md` to `review-loop.md` and the roles
README; `README.md`, `docs/reference.md` and `docs/ui/SPECTER_UI_BRIEF.md` to how-it-works; `docs_diagrams.py`'s comment
in task 2. Kept: `tests/sections/upgrade.sh` (removes it from a simulated old kit) and `examples/acme-shop/eval/README.md`.

### Claims fixed ([REQ-V290-07])

Numbers are the audit's (`audit-prose.md`, "Wrong or contradictory claims"). Not here, because v280 fixes them: the
seats sentence of how-it-works (Wrong 4), README routing and budget, `kit/playbooks/escalate.md`.

| # | File | Today | Fix | Task |
|---|---|---|---|---|
| 1 | `docs/guardrails.md` | ratchet row: "pins alone", `included,,` | the three ratcheted keys (pins, long_lines, functions) | 1 |
| 2 | `docs/guardrails.md` | 60 `file:line`, 81 `file:symbol` cells | `path#symbol` | 1 |
| 6 | `docs/guardrails.md` | "the Organizer's seat re-runs the gates" | the maintainer's session rule; in a factory run, Gates & tools | 1 |
| 13 | `docs/guardrails.md` | "gen, gen, planner" | Builder, Builder, Planner | 1 |
| 14 | `docs/guardrails.md` | `#256` placeholder row | traced, or deleted with a line in the PR | 1 |
| 15 | `docs/guardrails.md` | "approved ... today the orchestrator still merges nothing" | the merge bar and who drives it | 1 |
| 10 | `orchestrator/README.md` | fragment "`plan` works." | what `plan` prints | 3 |
| 11 | `orchestrator/README.md` | "Slice 2", "Q3 of the v200 design", "O6" with no path | links to the design files | 3 |
| top | `orchestrator/README.md` | "three builder or planner rounds", "the fix-round counter" | one build and two fix rounds | 3 |
| 16 | `orchestrator/escalation.py` docstring | "no routing yet" (#538 item 1) | removed, if v280 left it | 3 |
| map | `AGENTS.md` | adapters row names Claude and Cursor; no gate display names (#507) | claude, copilot, cursor, gemini; the names in the gates prose | 3 |
| 3 | `kit/docs/model-routing.md`, `kit/docs/review-loop.md`, `docs/how-it-works.md` | "Today the orchestrator still stops every halt for the human" | the condition: a manager seat answers a routed halt on a platform run in the container runtime | 4 |
| 5 | `kit/roles/builder.md`, `kit/playbooks/next-task.md`, `kit/docs/review-loop.md` | the Builder runs the Gates and `handover.py` | a line: in a factory run the orchestrator runs the gates and its own publish, not `handover.py` | 4, 6 |
| 6 | `kit/roles/inspector.md`, `kit/docs/review-loop.md` | "the Organizer's gates line" | the gates line of whoever ran `gates.py` (`run by specter-run` in a factory run) | 4 |
| 7 | `kit/roles/README.md`, `kit/roles/inspector.md`, `docs/reference.md`, `kit/docs/model-routing.md` | Inspector standard, no caveat (#538 item 2) | standard; the shipped configs run it on deep until #370 | 4 |
| 8 | `docs/how-it-works.md` | Build "Sonnet", E2 times | rewritten around the views | 4 |
| 9 | `GO.md` | "4-8 questions" vs `kit/playbooks/setup.md` "5-10" | one range, setup.md's | 4 |
| 12 | `docs/overview/README.md` | operations manager "next, in 0.15.0"; trust-layer "drawn at 0.8.0" | on main; regenerated | 4 |
| org | `kit/playbooks/organize.md` | "slice 3" undefined; "depends on" | the limit in plain words; `after:` | 4 |
| #550 | `CHANGELOG.md` | v200 upgrade line lacks "re-copy the template" | added | 5 |

## What each step costs and saves

| Step | Adds | Saves (Removes:) |
|---|---|---|
| `cite_docs` in `--cites` | six docs read, under 1 s | the 17-of-22 pointer drift the audit found by hand |
| Views from data | three imports and one table parse per `check`, under 1 s | a picture that says Sonnet while the config says Haiku, green |
| `tests/docs_check.py` | about 25 `load_config` calls and one AST walk, under 1 s | a config default nobody wrote down; a dangling link after a delete |
| Fewer pictures | none | five places to update per change to one task's path |

## Decisions

### Q1 How are citations in docs outside `.specs/` checked?
- a: A `cite_docs` glob list in `spec-kit.json`, read by `spec_lint --cites`; a line citation there FAILs; constants resolve — one checker for specs and docs, any project can use it; `spec_lint.py`'s pin rises by the lines added (reserved list).
- b: A specter-only test that copies the resolver's rules — no kit change; a second checker to keep in step with the first.
- c: Run `spec_lint --specs docs --cites` — no code; reads every dated record too: 273 FAIL of 766 today.
- recommended: a
- decided: a 2026-12-18 planner (maintainer's delegation, #686)

### Q2 Where does the lifecycle data live?
- a: `docs/lifecycle.md`, Markdown tables — readable on GitHub as the every-step reference, a checked doc, parsed with `org_check.table`.
- b: JSON beside the generator, as the audit wrote it — exact types; `--cites` reads no JSON and 4,682 lines get no review.
- c: Derived from the code by AST — no hand table; steps and checks are a reading of the code, not a structure in it.
- recommended: a
- decided: a 2026-12-18 planner (maintainer's delegation, #686)

### Q3 Which labels must come from data?
- a: Fact labels (counts, models, rounds, kinds, categories, rungs, causes, tiers, seats) in the views and in every other picture that draws one; captions stay typed — each fact has one source a gate reads.
- b: Every word — captions in a data file too; no fact gained, a harder generator.
- c: Only the new views — org-chart and ladder keep their hand copies of the roster, the drift the audit found.
- recommended: a
- decided: a 2026-12-18 planner (maintainer's delegation, #686)

### Q4 What moves of the audit's task-flow page?
- a: The page, generated, without the problems list — the problems are issues now, and v280 fixes most.
- b: The page with the problems — stale the day v280 lands, and no source a gate reads.
- c: No page, the SVGs and `docs/lifecycle.md` only — leaner; the maintainer asked for the page he saw.
- recommended: a
- decided: a 2026-12-18 planner (maintainer's delegation, #686)

### Q5 How do `kit/docs/pipeline.md` and `docs/how-it-works.md` become one?
- a: Merge pipeline.md into how-it-works and delete it; kit links go to `review-loop.md` and the roles README; an upgrade removes the installed copy (the installer swaps `.specs/kit/` whole) — one page, as asked; installed projects keep the stages in review-loop.md and the playbooks.
- b: Keep pipeline.md as the installed stages page, cut the overlap from how-it-works — two pages again.
- recommended: a
- decided: a 2026-12-18 planner (maintainer's delegation, #686)

### Q6 Where do the three parts of the orchestrator README go?
- a: The operator guide stays `orchestrator/README.md`; the config reference is `docs/factory-config.md`; the threat model joins `docs/guardrails.md`'s threat summary — the folder still opens on a guide; reference prose leaves the guarded path, so a fix there is a docs task; one threat page.
- b: Three files under `orchestrator/` — next to the code; every fix stays guarded and by hand.
- c: Everything into `docs/reference.md` — one reference page; it documents every project's `spec-kit.json`, and the factory is specter-only.
- recommended: a
- decided: a 2026-12-18 planner (maintainer's delegation, #686)

### Q7 How is the config reference kept true?
- a: A hand table checked by `tests/docs_check.py`: keys from the `warn_unknown` calls (AST), defaults from `load_config` on a minimal config — the code stays as it is; the check reads what the code does.
- b: Generate the table from the code — no drift in keys; descriptions move into Python, and `load_config`'s inline defaults would need a data structure first.
- c: No check — drifts like the README did.
- recommended: a
- decided: a 2026-12-18 planner (maintainer's delegation, #686)

## Choices made here

| Choice | Why |
|---|---|
| Keep `org-chart.svg`, delete `factory-cast.svg` | The org chart is embedded in README, the deck and the overview and has a gated HTML twin; the cast drew the same roster again |
| Explicit `cite_docs` list, not `docs/*.md` | `docs/reference.md` and the dated folders hold forms the line rule would refuse for no gain |
| `docs/*.md` in `org_check`'s retired-name scan | New top-level docs are scanned without another edit |
| Leave `examples/acme-shop/eval/README.md` | A record of past eval runs; an edit outside `.specs/` there makes G5 mandatory |
| Glossary as one table | One line per term, sortable, cheap to link from anywhere |
| G4's command, not a new gate row | AGENTS.md's G-codes stay; a new row resets every gated head |

## Trade-offs

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Checked docs, one data table, views from code, one path** | A rename or a changed default turns G4 red; one picture per subject; one page to read first | ~15 lines in `spec_lint.py`; one test file; every orchestrator rename must also edit `docs/lifecycle.md` (97 steps, 76 checks), or G4 goes red: the check working, paid on each refactor (v266, #620) | `stale:` and `FAIL cite` lines name the file; revert per task PR | — |
| Do nothing | No work | 16 wrong claims, 6 disagreeing pictures; the maintainer reads essays | — | The v1 epic (#686) asks for accurate docs everywhere |
| Fix the prose once, no checks | Cheaper now | The same audit again in a month: the audit found 20 days of drift | — | The pointers drifted because nothing read them |
| Generate all docs from code | No drift | Prose cannot be generated; a large tool | — | Out of proportion |

**Fit:** v1 (#686) item 5. Verdict: must (the maintainer, 2026-12-18: "correctly and accurately documented. in all docs,
diagrams, svg everything").

**Reversibility and future look:** two-way doors. Without `cite_docs` the lint is today's; the views are files a revert
restores. A later story can add the story state machine and the artifact flow to `docs/lifecycle.md` and the views.

## Tests

- `tests/sections/citations.sh` (G3): the checked-doc cases of REQ-V290-01, constants included.
- `docs_diagrams.py check` (G4, via `tests/look_check.py`): the views and every picture that reads data; the generator's
  own raises for a bad kind, an undefined check id, a script step with no symbol.
- `tests/docs_check.py` (G4): keys, defaults, links; its own self-check runs the three on a planted bad table in memory.
- `tests/org_check.py` (G4): retired names over `docs/*.md`.
- `tests/readme_check.py` (G4): README links after the deletions.

## Rollout / rollback

Projects get `cite_docs` (default `[]`, nothing changes) and lose `.specs/kit/docs/pipeline.md` on upgrade; one line in
`kit/docs/upgrading.md`. Specter's docs change in place. Rollback: revert the task PR; deleting `cite_docs` alone returns
the lint to specs only.

## Spec and doc impact

Every doc this story names. `kit/docs/upgrading.md` and `docs/reference.md` (`cite_docs`, one line each), `CHANGELOG.md`.
AGENTS.md: the adapters row, the gates prose and G4's cell (task 3). No `domains/` file.

## Tasks

Order: 1; then 2 and 3 in parallel (disjoint files); then 4; then 5. The full task text is in tasks.md.

### Task 1
- **Touches:** `kit/scripts/spec_lint.py` (`DEFAULTS`, `definitions`, `cites`, the docstring), `kit/spec-kit.json`,
  `.specs/spec-kit.json` (`cite_docs`, the spec_lint pin), `tests/sections/citations.sh`, `docs/guardrails.md`,
  `docs/reference.md` (one line), `kit/docs/upgrading.md` (one line).

### Task 2
- **Touches:** new `docs/lifecycle.md`, new `docs/design/lifecycle_views.py`, `docs/design/docs_diagrams.py` (`FILES`,
  `org_chart`, `ladder`, `lint_demo`; `factory_line`, `factory_flow`, `factory_cast` and their tables removed),
  `docs/design/src/trust-layer.svg`, `kit/docs/org-chart.html` (the roster block), new `docs/img/story-journey.svg`, new `docs/img/task-run.svg`, new
  `docs/overview/task-flow.html`, the regenerated `docs/img/*.svg`, `docs/overview/*.svg`, `docs/assets/lint-demo.svg`;
  deleted `docs/img/factory-line.svg`, `docs/overview/factory-flow.svg`, `docs/overview/factory-cast.svg`,
  `docs/overview/factory-appendix.html`, `docs/design/factory-v2/`; `docs/overview/factory.html`,
  `docs/overview/README.md` (embeds), `docs/ui/SPECTER_UI_BRIEF.md` (the state diagram), `docs/design/style.md` (the
  factory-v2 lines), `README.md` and `docs/how-it-works.md` (embeds only), `tests/look_check.py` (`EXEMPT`),
  `tests/org_check.py` (`SCAN`).

### Task 3
- **Touches:** `orchestrator/README.md`, `orchestrator/escalation.py` (the docstring line, if v280 left it), new
  `docs/factory-config.md`, `docs/guardrails.md` (the threat summary), new `tests/docs_check.py`, `tests/gates.sh` (G4's
  command), `AGENTS.md` (adapters row, gates prose, G4's description cell; the command cell stays, `tests/agents_gates.py`); the
  line citations into the files this task rewrites, turned into the pinned form at `840a001`:
  `.specs/features/v241-dogfood-box-image-step/requirements.md`, `.specs/features/v241-dogfood-box-image-step/design.md`,
  `.specs/features/v241-dogfood-box-image-step/done-1.md` (`orchestrator/README.md`, lines 190 and 337),
  `.specs/features/v255-recalibrate/design.md`, `.specs/features/v255-recalibrate/tasks.md` (`AGENTS.md`, line 47).

### Task 4
- **Touches:** new `docs/glossary.md`, `docs/how-it-works.md`, `README.md` (factory section, Docs), deleted
  `kit/docs/pipeline.md`, `kit/docs/review-loop.md`, `kit/docs/model-routing.md`, `kit/roles/README.md`,
  `kit/roles/builder.md`, `kit/roles/inspector.md`, `kit/playbooks/next-task.md`, `kit/playbooks/organize.md`, `GO.md`,
  `docs/reference.md`, `docs/overview/README.md`, `docs/ui/SPECTER_UI_BRIEF.md` (its two `pipeline.md` mentions); the
  line citations into the files this task rewrites, turned into the pinned form at `840a001`:
  `.specs/features/v060-staged-autonomy/requirements.md`, `.specs/features/v060-staged-autonomy/design.md`
  (`kit/docs/model-routing.md`, `kit/playbooks/next-task.md`, `kit/roles/inspector.md`),
  `.specs/features/v100-memory/requirements.md` (`kit/playbooks/next-task.md`),
  `.specs/features/v065-acme-java/requirements.md`, `.specs/features/v065-acme-java/design.md` (`README.md`, lines 29-30).

### Task 5
- **Touches:** `CHANGELOG.md`.
