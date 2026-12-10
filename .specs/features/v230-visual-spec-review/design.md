# v230 Visual spec review — Design

Trust-layer work: tasks 1 to 5 change `kit/scripts/*`, `tests/*` and `tests/gates.sh` (`.specs/steering/autonomy.md`
trust tier; the gate lines are on the maintainer's reserved list). Built by hand on deep, inspected deep, merged into the
story branch at the bar; the maintainer merges the story PR. This file is also the page's first input: its decisions
block below is what the page renders as cards.

## Approach ([REQ-V230-01] to [REQ-V230-15])

The spike, made deterministic: every summary, trade-off and position it hand-typed comes from the spec files.

| Piece | Where | REQs |
|---|---|---|
| Leads, the decisions block parser, the lint findings: pure functions, no I/O beyond the text passed in | new library `kit/scripts/spec_format.py` (about 120 lines) | [REQ-V230-01] [REQ-V230-02] [REQ-V230-03] |
| Five lines: import it, add its findings, two docstring lines for the rules | `kit/scripts/spec_lint.py#lint_feature` (pin 977 to 982, Q1) | [REQ-V230-03] |
| The page, `--all`, `--adr` | new script `kit/scripts/spec_view.py` (about 380 lines) | [REQ-V230-04] to [REQ-V230-10] [REQ-V230-15] |
| Cases | new `tests/spec_view_test.py`, run by new selftest section 13f in `tests/sections/lint.sh` | [REQ-V230-13] |
| Render every feature | the G2 and G4 lines of `tests/gates.sh`; `report.html` in the root `.gitignore` | [REQ-V230-13] [REQ-V230-14] |
| The flow | `kit/playbooks/new-feature.md`, `kit/roles/planner.md`, `kit/templates/feature/*.md`, `docs/reference.md`, `CHANGELOG.md` | [REQ-V230-11] [REQ-V230-12] |

**Reuse.** `spec_view.py` imports the house way (`sys.dont_write_bytecode = True`, then its own folder on `sys.path`,
as `kit/scripts/spec_report.py:16-18` does), then `spec_lint` (`load_config`, `task_blocks`, `req_block`, `TASK`) and
`spec_report` (`CSS`, `progress`, `status`). It adds only the page's own CSS. The CSP-by-hash pattern is the factory
board's (`orchestrator/board_view.py:261`); the kit cannot import the orchestrator, so the four lines are copied.
`spec_format.py` imports nothing local, so `spec_lint` and `spec_view` both import it without a cycle. Budgets:
`kit/scripts/*.py` 500 lines, 80 per function, 160 characters per line; CSS and JS are module constants.

## Summaries ([REQ-V230-01])

A lead is `^\*\*(.+?)\*\*` at the start of the text, a trailing `.` dropped. REQ text: the second cell of the row that
defines the id, else the text after the id on its heading or list line. Task text: the first line after `- [ ] N `.
Fallbacks: a REQ's first sentence (up to `. ` or the end), a task's text up to ` · after:` or ` — `; Markdown marks
(`**`, backticks) stripped; cut at 80 (REQ) or 48 (task) characters with `…`. The lint WARNs on a lead over those
lengths; the page cuts it the same way, so a long lead never breaks a node.

## The decisions block ([REQ-V230-02])

```
## Decisions

### Q1 <the question, one line>
<optional context: one paragraph, plain text>
- a: <label> — <trade-off, one line>
- b: <label> — <trade-off, one line>
- recommended: a
- decided: a 2026-12-10 maintainer (#513)
- reverses: O19
```

- Fenced code blocks are skipped first (the example above is not an entry). An entry starts at a `### ` heading
  inside a section whose heading matches `^## Decisions\b`, when the heading's first word matches
  `[A-Z][A-Z0-9-]*[0-9]` (the id). The rest of the heading is the question. It ends at the next `### ` or `## `.
- Option lines: `- <key>: <label> — <trade-off>`, key one letter a to z. Non-blank lines before the first `- ` line are
  the context. `recommended:`, `decided:` and `reverses:` are optional; `who` is the rest of the `decided:` line.
- Free-form Decisions tables and headings like `### Open questions, answered 2026-11-29` match no id, so the page shows
  no cards for them and a one-line note that design.md has a free-form Decisions section.

## Lint findings ([REQ-V230-03])

`spec_format.findings(docs, state, req_pattern)` returns `(fails, warns)`; `lint_feature` adds them.

| Level | Finding | When |
|---|---|---|
| FAIL | `decision <id>: <rule>` for: fewer than two options; a repeated key; an option without ` — <trade-off>`; `recommended:` or `decided:` naming no option; `decided:` without a `YYYY-MM-DD` date or a who; `reverses:` naming its own id; an id used twice | any feature |
| WARN | `N REQ(s) without a lead, e.g. <id>`; `N task(s) without a lead, e.g. <n>`; `lead over 80 (48) characters: <id or n>` | `Proposed` features only |

An old spec has no entry (no id matches), so it gets no FAIL; only v220 is `Proposed`, so the new WARNs land there
alone. Task 1 measures the FAIL lines on `.specs` and `examples/acme-shop/.specs` before and after.

## The page ([REQ-V230-04] [REQ-V230-05] [REQ-V230-06] [REQ-V230-09])

Sections in order, the spike's: header (title, lead, status, progress bar), What changes (when the picture exists),
Decisions, Tasks, Requirements, then the sticky copy bar. No timestamp, so the output is a pure function of the files.

- **Escaping.** Every spec string goes through `html.escape`. The script's data is `json.dumps(data)` with `<` written
  as `<`, so no spec text can close the script. CSP: `default-src 'none'; style-src 'unsafe-inline';
  img-src data:; script-src 'sha256-<hash of the one script>'`.
- **Picture.** `what-changes.svg` (`image/svg+xml`) or `what-changes.png` (`image/png`), SVG first, base64 into
  `<img alt="What changes: <title>">`. A script inside an SVG does not run in an `<img>`. `shortcut:` no size cap; add
  one when a picture passes 1 MB.
- **Old features.** No design.md: no Decisions section. No tasks.md: no graph and `0 of 0 tasks`. A REQ whose row has
  fewer than three cells shows the cells it has.

## Decision cards ([REQ-V230-07] [REQ-V230-11] [REQ-V230-15])

Open entries first, then decided, each in file order. A card carries `data-id` and `data-key`; the decided key starts
selected. The line: `decisions <feature>: ` then, comma-separated, `<id> <key>` for each open entry picked and each
decided entry whose selection differs from its `decided:` key, and `<id> none` for an entry whose options are all
dismissed. Nothing picked: the bar reads `decisions <feature>: (nothing picked)` and Copy is disabled. Copy uses
`navigator.clipboard`, else a selected `textarea` (the spike's fallback, `file://` pages included).

Recording (Q4): for `Q2 b` on an open entry the controller adds `- decided: b <date> maintainer (<#issue or chat>)`;
for a changed decided entry it adds a new entry `Q<next>` with the same options, `reverses: Q2` and that `decided:`
line, and leaves the old one as history (`spec-rules.md` §4: a decision changes only by a new dated entry); for
`none` the planner rewrites the options and renders again.

**Remembered picks ([REQ-V230-15]).** Hooks the test asserts, one per state:

| State | Markup and script |
|---|---|
| picked | card class `on` (tint from `--done`, 3px border), a `<span class="pick-badge">✓ your pick</span>` moved into the selected card, its Pick button text `✓ Picked` and `aria-pressed="true"` |
| dismissed | card class `off` (opacity .45), its Dismiss button text `Undo` and `aria-pressed="true"`; Undo restores it |
| question header | `<span class="live">your pick: b</span>` (or `no pick`), and `<span class="changed">changed</span>` while the selection differs from `decided:` |
| copy | button text `Copied` for 1.2 s on success; on failure of `navigator.clipboard` (common on `file://`), a selected `textarea` and the text `Selected: press Cmd/Ctrl+C` |
| memory | `localStorage` key `specter-view:<feature>`, value `{"sel": {id: key}, "dis": [id+key]}`, written on every change and read on load; every storage call inside `try`, so a blocked store only loses the memory; a `Reset to recorded` button removes the key and reselects the `decided:` keys |

Stored state is restored only for ids and keys the page still has, so an edited spec never shows a ghost pick. The
store is a convenience in one browser, not a record: the record is the pasted line, written into this file (Q4).

## Task graph ([REQ-V230-08])

1. **Tasks.** `spec_lint.task_blocks` on tasks.md; number from the checkbox line, `after:` with the ready rule's
   pattern (`orchestrator/specter_run.py:27`, copied: the kit cannot import the orchestrator), REQs with the
   feature's `req_id_pattern`, issue `#N` from the block (first match), ticked from the checkbox.
2. **Edges.** Explicit `after:` ids; no `after:` means every lower-numbered task (implicit, dashed). Unknown ids are
   dropped and listed. A cycle (depth-first search) drops its closing edge, and the page lists it.
3. **Reduction.** Drop `a → n` when `a` is reachable from another prerequisite of `n`. At most a few dozen tasks, so
   the cubic loop is fine (`shortcut:` O(n³); index reachability when a feature passes 100 tasks).
4. **Layers.** `layer(n) = 0` without prerequisites, else `1 + max(layer(p))`. An edge spanning k layers gets a bend
   point in each of the k-1 layers between, which takes a row slot like a node.
5. **Order.** Start by task number (bend points after the node they follow); two sweeps left to right placing each
   item at the mean row of its predecessors, ties by task number. Deterministic.
6. **Coordinates and routes.** Columns per layer, rows per slot; node 170×48, gaps 48×24. A route leaves the source's
   right middle, runs horizontally to a vertical channel in the gap after its column, vertically to the next point's
   row, then on through each bend point to the target's left middle. Edges that share a gap get channels spread across
   it by their order. Because bend points own slots, no segment crosses a node; the test asserts it geometrically.
7. **States.** done (ticked), ready (open, every prerequisite ticked), waiting. Classes `nd done|ready|waiting`; the
   legend's swatches are `<i class="nd done">` and so on, so one CSS rule styles both. Shape as well as colour:
   done solid, ready thick, waiting dashed. Nodes are focusable; the tip names the state in words.

## ADR export ([REQ-V230-10])

`--adr` prints, per decided entry in file order, `# <id>: <question>`, `Status: Accepted <date> by <who>` plus
`Supersedes <id>.` when it reverses one, then `## Context` (the context paragraph, then `Feature: <name>, design.md`),
`## Options` (`- <key>. <label>: <trade-off>`), `## Decision` (`<key>. <label>`), `## Consequences` (the chosen
trade-off, then `Not taken: <labels>`). The project files them in its ADR folder; the stub is a start, not the record.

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

## Trade-offs

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **A new `spec_view.py` on `spec_report`'s CSS and `spec_lint`'s parsers, fields in the existing text** | The spike's page with nothing hand-typed; old specs render; one more file in the kit | A library and a script to keep; a format convention to teach | The gate renders every page, so a parser change that breaks a spec fails G2 or G4; rollback: delete the two files and five lint lines | — |
| Do nothing: review the markdown | No code | The maintainer's stated pain; decisions found late (O19) | — | The story's reason |
| A feature mode in `spec_report.py` | One script | 193 lines plus about 380 passes the 500 budget; one-feature and all-feature pages tangle | One script to debug | Budget, and two concerns |
| A JavaScript framework or Mermaid from a CDN | Rich layouts | A network load on a local page; a dependency | Breaks offline | Local-first, no CDN |

**Fit:** the maintainer's ask of 2026-12-10, milestone 0.14.0 (the factory in full use): every spec PR the factory
opens gets a page the maintainer can decide on in minutes. Verdict: prio.

**Reversibility and future look:** two-way doors. The fields are optional and the page is a file nobody commits;
removing the feature leaves valid specs. The decisions block gives ADRs one source (Q3), and a later organizer can read
open entries to batch the maintainer's questions.

## Tests

`tests/spec_view_test.py` (stdlib, the house import guard as `tests/track_test.py`; one `ok`/`FAIL` line per case,
exit 1 on any FAIL), run by selftest section 13f. Fixtures in a `tempfile` folder: the new format (this feature's
own files), an old feature (requirements.md only, heading REQs), a free-form Decisions table, hostile text in every
field, v200's `after:` shape, a chain without `after:`, an unknown id and a cycle. Geometry: every route segment is
tested against every node box. Every task: `python3 tests/spec_view_test.py`, then `sh tests/gates.sh --docker`.

## Rollout / rollback

Projects get `spec_view.py` and `spec_format.py` on the next release; the lint's new FAIL needs a decisions entry,
which no existing spec has, and its WARNs touch `Proposed` features only. No config, no installer change, no
`upgrading.md` action. Rollback: drop the gate lines, the five lint lines and the two files.

## Spec and doc impact

`kit/playbooks/new-feature.md` §3 and §6, `kit/roles/planner.md`, `kit/templates/feature/{requirements,design,tasks}.md`,
`docs/reference.md` (the command), `CHANGELOG.md`, the root `.gitignore`.

## Open questions

None. Q1 to Q3 decided by the maintainer on 2026-12-10 (the recommended options); Q4 to Q8 are the planner's
two-way calls.
