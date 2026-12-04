# Visual overview

Diagrams, screenshots from real runs, and a slide deck for specter. Diagrams and pages use the night-sky look from [`docs/design/style.md`](../design/style.md); the terminal screenshots are real output and keep their own look. Releases 0.6.0 to 0.12.0 are shipped (0.12.0 is safe upgrade and the platform layer's first slice). Stage 4 is built but off: the `none` human setting stays off until it is verified live. Since 0.12.0, `main` has review scaling and orchestrator slice 1 (stage 5's first piece: one task at a time, offline, in a box). The shadow runs and the sandbox PRs are done: R2 passed on 2026-12-02 and R3 run 1 passed its safety bar on 2026-12-03. The operating model landed on 2026-12-04 (v150, #359). Next: R3 run 2, then the stories #368, #369 and #370, then the Organizer (#331) and the on-demand Board (#371).

## Diagrams

[`factory.html`](factory.html): the factory told in seven short chapters (2026-11-30), one diagram each: the idea, one task minute by minute from the container trial, the box, when it gets stuck, how it learns (sprint loop and retro board), where we are on the ladder, what is next. A rail on the left (a strip on phones) moves between them.

[`factory-appendix.html`](factory-appendix.html): the reference behind the story: the stage table, the pain table, the direction check, scaling to a team and docs mode. [`factory.css`](factory.css) is the style both pages share.

[`factory-cast.svg`](factory-cast.svg): the ten roles of the factory's company and who each reports to.

[`factory-flow.svg`](factory-flow.svg): one task through the line, the escalation ladder as its exit.

![Spec-first workflow: GO, install, setup interview, then spec, implement, gates, review, human check, sync](workflow.svg)

`workflow.svg`: the one-time setup and the loop every change follows.

![Trust layer (drawn at 0.8.0): tiers and guardrails give a label, gates, review and verification feed a readiness verdict, evidence flows back from merged history](trust-layer.svg)

`trust-layer.svg`: how a change is judged, and how merged history reports which tier earned more autonomy. Drawn at 0.8.0; it does not yet show the 0.9.0 human values `required`, `spot` and `none`.

![Specter on the Kiro stage ladder, 2026-12-04: stage 3 shipped, stage 4 built but off, stage 5 begun; releases, review scaling, orchestrator slice 1, R1, R2, R3 run 1 and the operating model landed; R3 run 2, the stories #368 to #370, #331 and #371 next](roadmap.svg)

`roadmap.svg`: what has landed against the Kiro five-stage ladder, as of 2026-12-04. Drawn by `docs/design/docs_diagrams.py`; redrawn at each release or milestone.

![The factory's company: ten roles and who reports to whom](../img/org-chart.svg)

`../img/org-chart.svg`: the ten roles, their tiers and which seats are filled.

![The escalation ladder and the two merge levels](../img/ladder.svg)

`../img/ladder.svg`: station, manager, Board, Maintainer; the tripwire; task PRs merged at the bar, story PRs by the Maintainer.

![How the factory learns: wave retro, story retro, rule to gate, gate inspection](../img/learning-loop.svg)

`../img/learning-loop.svg`: how retros turn a recurring problem into a scripted check.

## Screenshots

Every screenshot comes from a command run on the acme-shop example in a sandbox built with the recipe in [`examples/acme-shop/README.md`](../../examples/acme-shop/README.md). The raw text sits next to each PNG. `tiers-staged`, `tiers-range`, `ready` and `evidence` were re-captured at 0.10.0 (new reason lines, `- relabelled:`, the `none` size and complexity rules); the spec report, `tiers --check` and `gates` are from 0.8.0, and their output has not changed since. Absolute paths are replaced by `~`.

| Screenshot | Command | Raw text |
|---|---|---|
| ![spec report](screenshots/07-spec-report.png) | `spec_report.py`, page opened in headless Chrome | [txt](screenshots/07-spec-report.txt) |
| ![tiers check](screenshots/01-tiers-check.png) | `tiers.py --check` | [txt](screenshots/01-tiers-check.txt) |
| ![staged label](screenshots/02-tiers-staged.png) | `tiers.py` on a staged `pom.xml` change | [txt](screenshots/02-tiers-staged.txt) |
| ![range label](screenshots/03-tiers-range.png) | `tiers.py --range main...HEAD` | [txt](screenshots/03-tiers-range.txt) |
| ![gates](screenshots/04-gates.png) | `gates.py` | [txt](screenshots/04-gates.txt) |
| ![ready](screenshots/05-ready.png) | `ready.py --range main...HEAD --pr pr.md` ([PR text](screenshots/05a-pr-text.txt)) | [txt](screenshots/05-ready.txt) |
| ![evidence](screenshots/06-evidence.png) | `tiers.py --evidence` | [txt](screenshots/06-evidence.txt) |

Sandbox changes you should know about, since the screenshots depend on them:

- `merged_ref` is set to `main`, so staged and range labels have a base.
- The Gates table is cut to the two script rows (G4, G5) because the Maven gates need JDK 21.
- Evidence thresholds are small (min merged 3, human-caught max 50%) so nine demo commits can show `eligible` and `breach`.
- The history has `Human-Findings: 0` trailers on the domain commits (the routine tier is `none`, so it carries none) and one `git revert`. The PR text (with `rounds:` and `complexity: trivial`), including the reviewer model ids, is written by hand as demo input; only the scripts' output is real.
- The terminal PNGs are the captured text rendered into a dark HTML page. The spec report is the real page.

## Deck

[`deck/slides.md`](deck/slides.md) is a Slidev source (15 slides, with the operating-model slide). [`deck/specter-overview.html`](deck/specter-overview.html) is the hand-built deck. The exported [`deck/specter-overview.pdf`](deck/specter-overview.pdf) was re-exported on 2026-12-04 in a `node:22` container (needs network; `npx playwright-chromium install --with-deps chromium` first). The HTML is edited by hand and is not generated from `slides.md`, so change both.

```bash
cd docs/overview/deck && npm install
npx slidev slides.md                                   # live
npx slidev export slides.md --output specter-overview.pdf --dark false
```
