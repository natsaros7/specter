# v190 R3 run 3 workload — Requirements

Status: Done 2026-12-09 (run 3 complete, 7 of 7 delivered; report `docs/evals/2026-12-09-specter-r3-run3.md`)
Tracker: #329 (R3); the tasks' own issues are #221, #206, #195, #393, #387 and #95. Branch `spec/r3-run3`. Size S: seven
single-PR tasks, run by specter-run on a scratch copy of specter, one task per invocation, after v180 (#369) lands.

## Why

Verified on `main` 2026-12-07 (`dd61260`):

- R3's exit needs 20 factory tasks; runs 1 and 2 ran 7 (`docs/evals/2026-12-04-specter-r3-run2.md`, "R3 count"). Run 3
  starts once v180 (#437) lands, with its manager seats live: a gates, review or infra halt then reaches a seat, not a
  person.
- A factory task here may not touch a guarded path (`orchestrator/workspace.py` `GUARD_EXTRA`, `kit/scripts/tiers.py`
  `GUARDED`): that halts as `guarded-task`. It may not edit a `.sh` file: the account's managed rule refuses it, and a
  refused edit halts as `decision` (v160 task 10). So every task below writes `.md`, `.py` or `.svg` only, and none touches
  a file that the v171, v172 or v180 stories change (`CHANGELOG.md` aside, see design.md).
- #221: "spec_lint WARNs on live features without a `## Trade-offs` section: v090-orchestrator, v095-review-scaling,
  [...] plus the acme example ord-142 (whose tasks.md:5 still says "delete the unused option")." `spec_lint --specs .specs`
  still WARNs for v090 and v095; `--specs examples/acme-shop/.specs` for ord-142.
- #206: "`install.drop_block(put_block(x)) != x` when `x` ends in a lone `\r` with no `\n` [...] Fix: make
  put_block/drop_block round-trip exactly, then remove the skip in property 2." `tests/prop.py` property 2 still skips
  that shape (`lone_cr`, marked "RED today, #206").
- #195: "v100-memory [...] cites `.specs/features/v090-orchestrator/*` with `path:line` [...] pin those citations to a
  sha or a symbol". `spec_lint --cites` prints 12 such WARNs: 3 in v100's design.md, 9 in its requirements.md. The
  design.md lines 245-248 they name no longer hold the quoted text (it moved); at `17293f3`, the commit that wrote the
  citations, they do.
- #387: "kit/docs/upgrading.md (line 31) could say an unedited file is removed only when the MANIFEST or a v<old> tag records
  its blob." `kit/scripts/install.py#install` removes a retired card only when the old kit's record (`c.up["rec"]`)
  holds its blob; with no record it keeps the file and prints "edited since install".
- #393 item 1: "`tests/gates.sh:67` greps the roadmap for `today ($v)` when VERSION changes; the generated roadmap
  (`docs/design/docs_diagrams.py` `roadmap()`) no longer contains `today (`. Fix the check or the picture before the next
  release PR." Item 7: "`docs_diagrams.py` FILES omits the deck copies in `docs/overview/deck/public/diagrams/`, so
  `check` cannot catch drift." The hand-drawn roadmap before `f351bf4` said `today (0.12.0)`.
- #95: "ONBOARDING: explain where `/tmp/specter-base` comes from; step 5 runs into Gates." `kit/templates/ONBOARDING.md`
  step 5 still uses the path unexplained and ends with "Then **Gates.**".

## User story

As specter's maintainer, I want run 3 to carry seven small tasks across the docs, kit and trust tiers, so that R3 counts
real factory work and the new manager seats meet real halts.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V190-01] | The v090-orchestrator and v095-review-scaling design.md SHALL each have a `## Trade-offs` section built only from text already in the repo, with no decision changed. | `spec_lint --specs .specs` prints no Trade-offs WARN for either feature; no line number of v090's design.md moves; G4 green. |
| [REQ-V190-02] | `install.put_block` and `install.drop_block` SHALL round-trip a file that ends in a lone CR byte for byte, and property 2 SHALL no longer skip that shape. | `tests/prop.py` without the `lone_cr` skip passes (G3 section 35), and fails on the base with the skip removed; `kit/scripts/install.py` stays at its 675-line pin; G1 and G3 green. |
| [REQ-V190-03] | v100-memory's design.md SHALL cite v090's design.md in the pinned form, at the commit where the cited lines hold the cited text. | `spec_lint --specs .specs --cites` prints no WARN for `features/v100-memory/design.md` and counts 3 more pinned citations; G4 green. |
| [REQ-V190-04] | The acme example's ord-142 design.md SHALL have a `## Trade-offs` section from its own options, and its task 1 SHALL keep the losing option as a Trade-offs row instead of deleting it. | `spec_lint --specs examples/acme-shop/.specs` prints no Trade-offs WARN; G2 green. |
| [REQ-V190-05] | The generated roadmap SHALL say `today (<VERSION>)`, read from `VERSION`, and `docs_diagrams.py check` SHALL cover the deck's copies of the generated pictures. | `python3 docs/design/docs_diagrams.py check` exits 0; both roadmap copies hold `today (0.12.0)`; `BASE_VERSION=0.11.0 sh tests/gates.sh --only G4` exits 0 (1 on the base). |
| [REQ-V190-06] | `kit/docs/upgrading.md` SHALL say when the installer removes a retired card or agent: only when the old kit's MANIFEST or its `v<old>` tag records the file unchanged. | The sentence matches `kit/scripts/install.py#install`; G3 section 15b and G4 green. |
| [REQ-V190-07] | `kit/templates/ONBOARDING.md` SHALL say where `/tmp/specter-base` comes from, and Gates SHALL be its own step. | The template names the command that makes the base copy and the review-loop step that runs it; Gates is a numbered step; G3 and G4 green. |
| [REQ-V190-08] | In R3 run 3, each task's outcome SHALL be recorded against the expected outcome in the run's plan, with the seat that answered each halt. | The run 3 report (`docs/evals/<date>-specter-r3-run3.md`) has a row per task: outcome, expected, seat, release or not, cost. |

## Out of scope

- The 9 v090 citations in v100's requirements.md (#195): requirements.md is guarded. A hand follow-up on #195.
- #387's `install.py` message (lines 518 and 523): `install.py` is also task 3's file and at its pin; a hand follow-up.
- The rest of #393: the deck (items 2 and 4) is refreshed at the next release; item 3 edits the approved #343 model page;
  item 5 is an alias nit; item 6 collides with v172 and v180; item 8 edits a guarded tasks.md.
- Close-out: the controller ticks each task here when its scratch-copy PR is ported to specter.

## Open decisions

Task 1: the maintainer approves this workload, or swaps tasks. The run's own questions (cost cap, a rerun after a seat's
release, how escalated tasks count) are in design.md, "Run plan". The expected outcome per task is kept outside the repo
in the run's plan, as in runs 1 and 2: the builder reads this spec.
