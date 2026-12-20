# v190 R3 run 3 workload — Tasks

Deploy impact: installed projects get, on upgrade, an installer that keeps a final lone CR byte through install and
uninstall (task 3), a corrected retired-card note in `upgrading.md` (task 7) and the ONBOARDING template's base-copy line
and Gates step (task 8). Tasks 2, 4, 5 and 6 change specter's own specs, example and docs only.

## ▶ Resume here (2026-12-07)

- **Goal.** The workload of R3 run 3 (#329), run by specter-run on a scratch copy of specter, one task per call,
  after v180 (#369) lands.
- **Run.** Order, cost, the count toward 20 and the holds checklist: design.md "Run plan". With task 1 ticked,
  `plan v190-r3-run3` lists 2 to 8.
- **After.** The controller ticks each task here when its scratch-copy PR is ported to specter (recipe section 5).
- **Gates.** `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured).

- [x] 1 DECISION: the maintainer approves this workload (#221, #206, #195, #393, #387, #95) or swaps tasks — [REQ-V190-08]
- [x] 2 Add `## Trade-offs` to the v090-orchestrator and v095-review-scaling design.md from text already in the repo
  (#221). Docs, spot · after: 1 — [REQ-V190-01] [REQ-V190-08]
- [x] 3 Make `install.put_block`/`drop_block` round-trip a final lone CR, test first by removing property 2's skip
  (#206). Trust, required; the maintainer merges · after: 1 — [REQ-V190-02] [REQ-V190-08]
- [x] 4 Cite v090's design.md in the pinned form in v100's design.md (#195, the design half). Docs, spot · after: 1
  — [REQ-V190-03] [REQ-V190-08]
- [x] 5 Add `## Trade-offs` to the example's ord-142 design.md; its task 1 keeps the losing option (#221). Docs, spot
  · after: 1 — [REQ-V190-04] [REQ-V190-08]
- [x] 6 Draw `today (<VERSION>)` on the generated roadmap and add the deck copies to `docs_diagrams.py` `FILES` (#393
  items 1 and 7). Docs, spot · after: 1 — [REQ-V190-05] [REQ-V190-08]
- [x] 7 Say in `upgrading.md` when a retired card is removed (#387, the docs half). Kit, required · after: 1
  — [REQ-V190-06] [REQ-V190-08]
- [x] 8 Say in the ONBOARDING template where `/tmp/specter-base` comes from; Gates becomes its own step (#95). Kit,
  required · after: 1 — [REQ-V190-07] [REQ-V190-08]
