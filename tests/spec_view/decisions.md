## Decisions

### Q1 Where does the lint check of the new fields run?
spec_lint.py is pinned at 977 lines, over the 500-line budget, and a pin change is the maintainer's call.
- a: spec_lint calls spec_format.py, pin 977 to 982 — one lint wherever it already runs (pre-commit, G2, G4); five more lines in a pinned file.
- b: A separate spec_view.py --check — no pin change; every hook, playbook and gate gains a second lint command.
- recommended: a
- decided: a 2026-12-10 Nikos

### Q2 How is a one-line summary written?
- a: A bold lead in the existing text — no table change, old specs untouched, bold on GitHub; length is a WARN only.
- b: A Summary column and a summary: line per task — explicit fields; every REQ table changes shape and text repeats.
- recommended: a
- decided: a 2026-12-10 Nikos

### Q3 What form do the ADR stubs take?
Asked for on #513: the decided entries export as ADR stubs with context, options, decision and consequences.
- a: Markdown on stdout from --adr — goes straight into the ADR folder and diffs in review; not shown on the page.
- b: A section on the page — seen while reviewing; copied out of HTML by hand into a file.
- c: Both — two renderings of one block to keep in step.
- recommended: a
- decided: a 2026-12-10 Nikos

### Q4 How does a pick persist?
- a: The pasted line, recorded in design.md by the controller — no new code and no GitHub read; the lint checks every key.
- b: spec_view.py --record writes the lines — no hand edit; a writer into specs with its own tests, for a three-line edit.
- c: A script reads the story issue's comments — nothing pasted; network, a token and a parser for free text.
- recommended: a
- decided: a 2026-12-10 planner

### Q5 Where does a task's state come from?
Since v200 a task PR ticks its own line on the story's integration branch, so the ticks there are current.
- a: Ticks in tasks.md, offline — the gate can render it; on main the ticks lag until the story PR merges.
- b: --live reads GitHub issue state — current on any branch; network, a token, and a mode no gate can run.
- recommended: a
- decided: a 2026-12-10 planner

### Q6 How is the "what changes" picture made and embedded?
- a: An optional what-changes.svg or .png, embedded as an image — any tool makes it; its scripts never run; not gated.
- b: Inline SVG in the page — themed by the page's tokens; agent-made markup would run inside the page.
- c: Drawn from a Mermaid block — text in the spec; needs a JavaScript renderer from a CDN or vendored.
- recommended: a
- decided: a 2026-12-10 planner

### Q7 How is the task graph laid out?
- a: Longest-path layers, bend points, orthogonal routes — automatic and deterministic; about 80 lines.
- b: Positions written by hand, as in the spike — exact; typed per feature and wrong once tasks change.
- c: Graphviz — mature layouts; a dependency on every machine that renders.
- recommended: a
- decided: a 2026-12-10 planner

### Q8 Where is the page written?
The installer adds report.html to .specs/.gitignore, and a pattern without a slash matches in every folder below it.
- a: report.html in the feature folder — already ignored in installed projects; no installer change.
- b: The system temp folder — never in the tree; hard to find again.
- c: A .specs/views/ folder — one place for all pages; a new ignore line in install.py, a pinned file.
- recommended: a
- decided: a 2026-12-10 planner

