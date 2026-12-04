# v151 Operating-model docs and pictures — Requirements

Status: Done 2026-12-04 (story PR #382 to main; spec approved by the maintainer 2026-12-04)
Tracker: #381 (under #343). Story branch `story/docs-operating-model/integration`: task PRs merge into it at the bar,
and the maintainer merges the final PR to `main`. Size M: 7 tasks.

## Why

Verified on `main` 2026-12-04 (`89a953a`), right after v150 landed:

- `README.md` "How the factory works" shows the line (`docs/img/factory-line.svg`) but not the company, the ladder or
  the two merge levels that v150 wrote into the kit.
- `PHILOSOPHY.md` has 12 principles and none on the company: customer first, pay for judgement and not typing,
  problems climb a ladder, recurring problems become gates.
- `CHANGELOG.md` `[Unreleased]` has no v150 entry.
- `kit/docs/org-chart.html`, installed into every project, is plain HTML, not the specter look
  (`docs/design/style.md`).
- `docs/overview/` predates the ladder and the roster:
  - the `factory.html` chapters;
  - `factory-cast.svg` and `factory-flow.svg`;
  - `roadmap.svg` (drawn at 0.12.0);
  - the deck;
  - the overview README.
- `docs/design/factory-operating-model.html` is still marked as a proposal.

## User story

As specter's maintainer, I want the README, the philosophy, the docs and every overview picture to show the operating
model in the specter look, so that a reader understands the company, the ladder and the merge model without reading
the kit, and the pictures match what runs.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V151-01] | `docs/design/docs_diagrams.py` SHALL generate three pictures in the specter look (dark tokens from `tokens.json`, the hand font embedded with `font_face()`, drawn lines with `pen()`): `docs/img/org-chart.svg` (the ten roster roles with tier and reporting lines, filled and empty seats told apart); `docs/img/ladder.svg` (a stuck station, its manager, the Board, the Maintainer; the tripwire as a hard stop straight to the Maintainer; the two merge levels: a task PR into the integration branch at the bar by a script, the story PR into the default branch by the Maintainer); `docs/img/learning-loop.svg` (wave retro, story retro, rule-to-gate, gate inspection, back into the gates). | `python3 docs/design/docs_diagrams.py` regenerates every picture with no diff; each SVG parses as XML; `org-chart.svg` contains every roster role name. |
| [REQ-V151-02] | `kit/docs/org-chart.html` SHALL use the specter look and stay self-contained: tokens inline, the hand font embedded as base64, no external URL, dark by default and light under `prefers-color-scheme: light`. It SHALL show every roster role, its tier, its reporting line and whether its seat is filled. | `org_check.py` passes with both configs; `grep -E 'src=.http|href=.http|url\(.http'` finds nothing; a headless-Chrome screenshot in the PR's Evidence. |
| [REQ-V151-03] | `README.md` SHALL show the company under "How the factory works": the org chart and the ladder pictures and a few lines on the two merge levels and decision A. `PHILOSOPHY.md` SHALL add the operating model's principles. `docs/how-it-works.md` SHALL add a section on the company. `CHANGELOG.md` `[Unreleased]` SHALL record v150. The README Docs list SHALL name the roster, the charter and the org chart. | G4 green (README check, specs); every linked path exists; the prose passes a humanizer read. |
| [REQ-V151-04] | `docs/overview/` SHALL match the operating model: the `factory.html` chapters on being stuck, learning, where it stands and what is next; `factory-cast.svg` (the ten roles) and `factory-flow.svg` (one task, with the ladder as its exit), redrawn in the look; `roadmap.svg` with v150 on `main` and the next stories; the deck's `slides.md` with an operating-model slide and its HTML and PDF rebuilt (in a container); the overview README. `docs/design/factory-operating-model.html` SHALL say it is approved and landed in v150, with links to the kit. | Each SVG parses; the deck export exits 0 in a container; screenshots of the changed chapters in the PR's Evidence. |
| [REQ-V151-06] | Every user-facing doc SHALL be checked against `main` for stale statements: `README.md`, `PHILOSOPHY.md`, `GO.md`, `docs/*.md`, `docs/overview/README.md`, `kit/docs/*.md`, `kit/README.md` (if present) and the example READMEs. Each statement that no longer holds SHALL be fixed, or say "today ..." with its issue. | An audit list (file:line, the stale text, what is true, the fix) on #381; each row closed by a task PR or filed as a follow-up with a reason. |
| [REQ-V151-05] | Nothing outside the docs, the pictures and `kit/docs/org-chart.html` changes. | G1 to G4 and G6 green. |

## Out of scope

- New behaviour in the kit or the orchestrator.
- The terminal screenshots in `docs/overview/screenshots/`: no CLI output they show has changed.
