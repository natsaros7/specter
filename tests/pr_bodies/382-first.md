**In one line:** the README, the philosophy, the docs and the overview pictures catch up with the operating model v150 put in the kit, all in the specter look. Stale statements across the docs get fixed along the way.

- **For you:** one PR to read. The pictures and pages show the company you approved: ten roles, the ladder, the two merge levels and the learning loop.
- **For users:** a new reader learns how the factory is organised from the README and the overview pages, without reading the kit. Every project that installs the kit gets the org chart in the specter look.

| Area | main today | After this PR |
|---|---|---|
| README "How the factory works" | the line only | *(filling)* the company: org chart, ladder, two merge levels, decision A |
| PHILOSOPHY.md | 12 principles, none on the company | *(filling)* |
| Pictures | none for the org chart, the ladder or the loop | *(filling)* `docs/img/org-chart.svg`, `ladder.svg`, `learning-loop.svg` |
| `kit/docs/org-chart.html` | plain HTML | *(filling)* the specter look, self-contained |
| `docs/overview/` | chapters, cast, flow, roadmap and deck from before v150 | *(filling)* |
| Stale statements | *(audit running)* | *(filling)* |

**See it in action:** *(filling)*

**Not in this PR:** behaviour changes in the kit or the orchestrator. The terminal screenshots stay as they are, because no CLI output they show has changed.

Draft: task PRs merge into this branch at the bar (spec `.specs/features/v151-operating-model-docs/`, #381). The full eight-part body comes with task 5.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
