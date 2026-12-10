# v230 Visual spec review: one local page per feature to pick options and check tasks — Requirements

Status: Proposed 2026-12-10 (spec only; no code yet; Q1 to Q3 decided by the maintainer 2026-12-10, design.md "Decisions")
Tracker: #513 (story), part of #343 (goal); task issues filed on approval (`track.py file --kind task`). Branch
`spec/v230-visual-spec-review`; story branch `story/visual-spec-review/integration`. Size M: one library, one script, a
few lint lines, its test, two gate lines, the playbook, the planner card and the templates.

## Why

The maintainer, 2026-12-10, on #513: "a real pain has been the creation of specs and plans and working together to
create them... a huge .md reading does not help me much. i am more of a visual guy." On the spike: "i like it . we can
give it a go", and on ADRs: "it will be easier to create the ADRs from that as well in the future".

Measured on `main` at `1308bab`, 2026-12-10:

- v200's Q1 to Q3 sat at the end of a 355-line design.md, and its O19 reversal was found only by a reviewer (#513).
- The spike (local, `~/.specter-run/spike-513/spike_view.py`, 236 lines) rendered v200 as one page: header with
  progress, a before/after picture, decisions as option cards with a copy line, a task graph, requirements behind
  `<details>`. Hand-typed in it: every one-line summary, every option trade-off, the node positions and the picture.
  Its graph needed a transitive reduction (task 9 lists all eight tasks in `after:`) and routed task 5 to 7 so it read
  as 5 to 4; its legend swatches had no colour.
- `kit/scripts/spec_report.py` (193 lines, stdlib) already writes one self-contained page over all features with the
  specter tokens: `CSS` at `kit/scripts/spec_report.py:20`, tick counts in `kit/scripts/spec_report.py#progress`,
  the status rule in `kit/scripts/spec_report.py#status`.
- `kit/scripts/spec_lint.py` is pinned at 977 lines (`.specs/spec-kit.json:17`) over the 500-line budget; a pin
  change is the maintainer's call. It lints 27 features with 0 FAIL today.
- REQs are defined as table rows in some features and as headings or list items in ten others (v020 to v090); nine
  design.md files have a free-form `## Decisions` table. Only v220 is `Proposed`.
- The ready rule for tasks: `after:` per `orchestrator/specter_run.py:27`; a task without `after:` waits for every
  lower-numbered open task (`orchestrator/specter_run.py#ready_tasks`).

## User story

As the maintainer reviewing a spec, I want one local page per feature that shows what changes, lets me pick or dismiss
each open option and copy one line back, and draws the task order as a graph, so that I review a spec by looking and
clicking instead of reading a long markdown file, and every decision ends up in the spec and as an ADR stub.

## Requirements

Terms: **the page** is the HTML file `spec_view.py` writes for one feature. **A lead** is a bold span `**...**` that
opens a REQ's requirement text or a task's first line. **An entry** is one decision in design.md's decisions block
(design.md "The decisions block"). **Open** means an entry with no `decided:` line.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V230-01] | **Summaries live in the text that is already there.** A REQ's requirement text (the second table cell, or the text after the id in a heading or list definition) and a task's first line, after its number, MAY open with a lead. The page SHALL show the lead; without one, the first sentence cut at 80 characters (a task: its text before ` · after:` or ` — `, cut at 48), with an ellipsis when cut. | `tests/spec_view_test.py`: a lead, no lead, an over-long lead, and a REQ defined in a table row, a heading and a list item each give the summary design.md "Summaries" lists. |
| [REQ-V230-02] | **A decisions block in design.md.** Entries SHALL be written as design.md "The decisions block" says: a `### <id> <question>` heading inside a `## Decisions` section, an optional context paragraph, two or more `- <key>: <label> — <trade-off>` lines, and optional `recommended:`, `decided: <key> <YYYY-MM-DD> <who>` and `reverses: <id>` lines. Anything else in a `## Decisions` section SHALL be ignored by the page. | test: this feature's own design.md parses to 8 entries, all decided; v090's `### Open questions, answered 2026-11-29` and every free-form Decisions table parse to no entry. |
| [REQ-V230-03] | **spec_lint checks the new fields; old specs stay valid.** Through the pure library `kit/scripts/spec_format.py`, the lint SHALL FAIL a malformed entry in any feature (the rules in design.md "Lint findings") and SHALL WARN on a missing or over-long lead only in a `Proposed` feature. A missing field SHALL never FAIL. | test: one fixture per FAIL rule and per WARN; `spec_lint --specs .specs` and `--specs examples/acme-shop/.specs` give the same FAIL lines before and after; a `Done` feature with no leads gets no new WARN. |
| [REQ-V230-04] | **One command writes one local page and opens nothing.** `spec_view.py [--specs DIR] FEATURE [--out FILE]` SHALL write the page (default `report.html` in the feature folder) and print its path; `--all --out-dir D` SHALL write `D/<feature>.html` for every feature. Stdlib only; no network, no `subprocess`, no `webbrowser`; no clock in the output. Exit 0 written, 1 when any feature failed to render (each named, the rest still written), 2 on bad arguments or no such feature. | test: two runs over one input give byte-identical pages; the script's source imports neither `subprocess` nor `webbrowser`; a feature that raises is named on stderr with exit 1 and the others are written; an unknown feature exits 2. |
| [REQ-V230-05] | **Header with progress, requirements behind details.** The page SHALL open with the feature title (its H1), the user story's first paragraph as the lead (none when absent), the status (`spec_report.status`), `<done> of <total> tasks done` and a bar from the ticks (`spec_report.progress`). Each defined REQ SHALL be a `<details>` whose summary is its id and summary, and whose body is its requirement and acceptance (a table row) or its definition block (any other form). | test: a fixture's header text and counts; a REQ in each definition form renders its body. |
| [REQ-V230-06] | **An optional "what changes" picture.** When the feature folder holds `what-changes.svg` or `what-changes.png` (agent-made, any tool), the page SHALL embed it as an `<img>` with a data URI and alt text under a "What changes" heading; with neither, the section is left out. Nothing checks its content. | test: an SVG fixture holding a `<script>` is embedded only inside an `img` data URI; no file, no section. |
| [REQ-V230-07] | **Decisions as option cards.** Each entry SHALL render as side-by-side cards (key, label, trade-off), the recommended one tagged, the decided one tagged with its date and who, the context above, and a reversal flag naming the reversed id (a link when it is an entry of the same design). Open entries come first. Pick and Dismiss buttons (`aria-pressed`) SHALL build the line `decisions <feature>: <id> <key>, ...` from open entries picked, decided entries whose pick changed, and `<id> none` for an entry with every option dismissed; a sticky bar SHALL show it with a Copy button. Without JavaScript the cards and tags SHALL still read. | test: the fixture's cards, tags, flag and link are in the page; the line builder's rules hold in the script's data (design.md "Decision cards"); the page with the script removed still shows every card. |
| [REQ-V230-15] | **A pick is unmistakable and remembered.** The maintainer, 2026-12-10: "i would like to have the option to do this. and remembers my options". The picked card SHALL get a filled tint, a thick border and a `✓ your pick` badge that moves with the selection, and its Pick button SHALL read `✓ Picked`; a dismissed card SHALL fade and its Dismiss button read `Undo`. Each question header SHALL show the live pick (`your pick: b`, or `no pick`) and a `changed` badge when it differs from the `decided:` key. Copy SHALL confirm (`Copied`), and when the clipboard is unavailable (a `file://` page) fall back to a selected text field and say so. Picks and dismissals SHALL persist across reloads in `localStorage` under `specter-view:<feature>`, and a `Reset to recorded` control SHALL clear them back to the `decided:` keys. Storage SHALL only remember picks in this browser: the record stays the pasted line in design.md ([REQ-V230-11]). Without storage (blocked, private mode) the page SHALL still work, unremembered. | test: the generated markup and script carry each hook (design.md "Remembered picks": the classes, the badge, both button texts, the `changed` badge, the storage key with the feature's name, the reset control, the clipboard fallback, storage calls inside `try`); task 7: in a real browser (Playwright when present), a click on Pick shows the badge and `✓ Picked`, and after a reload the pick is still there; Reset restores the recorded picks. |
| [REQ-V230-08] | **The task graph.** One node per task (number and summary). Edges SHALL come from `after:`, and a task without `after:` SHALL depend on every lower-numbered task (the ready rule); then a transitive reduction. Layout and routing SHALL follow design.md "Task graph": longest-path layers left to right, a bend point in every layer a long edge crosses, barycenter order, orthogonal routes; no edge segment SHALL cross a node box. States from ticks: done, ready (open, all prerequisites ticked), waiting. Legend swatches SHALL use the node classes; implicit edges are dashed in graph and legend. Unknown ids and cycles SHALL be dropped and listed under the graph. A click, hover or focus shows the task's summary, state, `after:`, REQs and issue number. | test: v200's shape (9 after 1 to 8) reduces to the expected edges; a chain without `after:` gives n-1 to n edges; every segment misses every node box on four fixtures; each legend swatch's class equals its state's node class; an unknown id and a cycle are listed, never raised. |
| [REQ-V230-09] | **Spec text never runs in the page.** Every string from a spec SHALL be HTML-escaped; the JSON in the script SHALL escape `<`; a Content-Security-Policy SHALL allow no script but the page's own (by hash), inline styles and `data:` images only; the picture enters only through `<img>`. | test: `<script>`, `</script>` and `" onload=` in a title, REQ, task, label and context appear escaped; the page holds exactly one `<script>` element and its hash is in the CSP. |
| [REQ-V230-10] | **ADR stubs from decided entries.** `spec_view.py FEATURE --adr` SHALL print Markdown to stdout, one stub per decided entry in file order: `# <id>: <question>`, a status line (accepted, date, who, and `Supersedes <id>` when it reverses one), then Context (the context paragraph and the feature), Options (key, label, trade-off), Decision (key and label) and Consequences (the chosen trade-off, and the options not taken). No decided entry: no output, exit 0. | test: a fixture with one decided, one reversing and one open entry prints two stubs with these sections; none decided prints nothing. |
| [REQ-V230-11] | **Picks persist in design.md.** The maintainer pastes the copied line into the story issue or the chat; the controller SHALL record it in design.md in the same spec PR: a `decided:` line on each open entry picked, and for a decided entry whose pick changed a new entry with `reverses: <old id>`. The lint checks every recorded key. | `kit/playbooks/new-feature.md` contains `decisions <feature>:` and the recording rule; test: a design with a recorded `decided:` line renders that card decided and preselected. |
| [REQ-V230-12] | **The spec flow produces the page.** The new-feature playbook SHALL say to write the decisions block and the leads, run `spec_view.py <feature>` on every spec PR and put a screenshot of the page in the PR's Evidence; the planner card SHALL list the page among its outputs; the feature templates SHALL show the block and the leads. | G4 green; `new-feature.md` and `kit/roles/planner.md` contain `spec_view.py`; `kit/templates/feature/design.md` contains `## Decisions` and `- recommended:`. |
| [REQ-V230-13] | **A gate renders every feature's page.** G2 SHALL render every acme-shop feature and G4 every specter feature with `--all` into a temporary folder it removes; a new selftest section SHALL run `tests/spec_view_test.py`. Very old features (no design.md or tasks.md, heading or list REQs, free-form Decisions tables) SHALL render. | `sh tests/gates.sh --docker` exits 0; a fixture with only requirements.md renders. |
| [REQ-V230-14] | **Everything else stays as it is.** `spec_report.py`'s page, the lint results of existing specs (no new FAIL; new WARNs only on `Proposed` features), the other gates; no new dependency and nothing loaded from a CDN. | `sh tests/gates.sh --docker` exits 0; the citations and lint selftest sections pass unchanged. |

## Out of scope

- **`--live` task state from GitHub** (design.md Q5): ticks on the story's integration branch are current since v200.
- **A hosted page**: the page is a local file (the local-first rule); nothing uploads it.
- **Writing the picture**: agents make `what-changes.svg` with any tool (diagram-design, a sketch); the kit only embeds it.
- **A recorder script** for the copied line (design.md Q4): the controller edits three lines and the lint checks them.
- **Rewriting old specs** to the new format: they render with the fallbacks.
- **Checking that a `reverses:` id exists**: it may live in another feature or in `steering/decisions.md`.
