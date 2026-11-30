# board-v2 Factory board in the quest map's language — Design

Risk: the page renders untrusted journal, gate and `escalation.md` text. Every task keeps the escaping, the http(s)-only
links and the CSP; a task that touches them goes to a deep review. No backend change: the journal, `task.py` and
`escalation.py` are not touched.

## Constraints (every task; [REQ-BV2-09] [REQ-BV2-10])

From the design README (`docs/design/factory-v2/README.md`), the code and specter's rules:

| Rule | Source |
|---|---|
| Python string templates; no framework, no build step; works without JS | README § Constraints |
| CSP and escaping as they are; no external fonts or scripts; one self-contained page | README; `orchestrator/board_view.py#render` |
| One shared token set `questmap.py` can import later (closes brief C1 to C4) | README |
| `prefers-reduced-motion` stops the live glow and pulse; a light mode with the map's light tokens | README |
| At phone width the constellation turns vertical, at 640 px | README |
| Mockups are references: rebuild layout, copy, tokens and states; never copy `support.js`, the Google Font link or `[PLACEHOLDERS]` | README |
| Out of scope: repo name, who started a run, GitHub PR link and state, budgets and spend caps, retry lineage, `.specter/` overrides. Leave out, don't stub; no "#210" notes | README § Not in scope |
| Stdlib only; `orchestrator/*.py` at most 400 lines; functions at most 80 lines; no line over 160 characters in a new file; `board_view.py` (423) and `selftest.sh` (1349) pinned exactly | `kit/scripts/hygiene.py`, `.specs/spec-kit.json` |
| No new journal field or backend feature; missing data is out of scope or an open question | the maintainer's brief for this spec |

## Approach

The board keeps its shape (`board.py` composes, `board_model.py` reads, `board_view.py` renders) and follows the
pattern `board_queue.py` set: a view lives in its own module that exports its CSS and its HTML, `board.py` hands the
strings to `board_view.render`, and the module imports its helpers (`esc`, `dur`, `money`, `clock`, `icon`, `dom_id`)
from `board_view`. That keeps `board_view.py` under its pin (it shrinks as its CSS and graph move out) and every new
file under 400 lines. O8 records that the README said `board_view.py`.

| File | Task | What |
|---|---|---|
| `orchestrator/theme.py` (new) | 1 | `CSS`: the token block only. Imports nothing. |
| `orchestrator/board_view.py` | 1, 2, 3, 7 | Shell (`render`, header, nav, view switching, `SCRIPT`), the run view (`run_section`, `step_panel`); loses `graph`, `connectors`, `layout`, `topbar`, `rail_item` and most of `CSS` |
| `orchestrator/board_svg.py` (new) | 3 | `constellation(steps, refs, compact=False) -> str` and its `CSS`; imports `board_model` constants only |
| `orchestrator/board_floor.py` (new) | 4 | `section(b) -> str`, `CSS` |
| `orchestrator/board_escalation.py` (new) | 5 | `load(runs) -> {run_id: {"do": str, "evidence": str}}`, `section(r, brief, limits) -> str`, `CSS` |
| `orchestrator/board_rules.py` (new) | 6 | `section(b) -> str`, `CSS` |
| `orchestrator/board_model.py` | 4, 7 | `load_limits(state)`; `build_run` adds `tier` (task 4) and `runtime` (task 7) |
| `orchestrator/board_queue.py` | 1, 2, 8 | Token names, nav entry instead of rail entry, panel styling |
| `orchestrator/board.py` | 2 to 7 | Composes the new parts; `_demo_runs` gains the events each view needs |

### Views and hashes ([REQ-BV2-02])

One page, as today. Each view is a `<section class="run …">`, so the existing selection code (`SCRIPT`'s `select`, the
`:target` rules for no-JS) keeps working; only the default moves from the newest run to the floor.

| View | Hash | Default | Mockup |
|---|---|---|---|
| Factory floor | `#floor` (its "Waiting on you" is `#waiting`) | yes | `Main.dc.html` |
| A run | `#run-<run_id>`; a step's details `#d-<run_id>-<i>` | | `Run.dc.html` |
| A fallen star | `#run-<run_id>` of an escalated run | | `Escalation.dc.html` |
| House rules | `#rules` | | `Rules.dc.html` |
| Queue (O7) | `#queue` | when there are no runs | none |

Nav: Factory, House rules (from task 6), Queue (when configured; O7). The current entry carries `aria-current="page"`.
Map, Game and Side quests wait for O2. Breadcrumb: "Factory / <view>". Brand: the ghost and "Specter" (the mockups say
"Specter quest map", which the board is not while O2 is open).

## Trade-offs

**Proposed:** eight small PRs on today's page skeleton, one view module each (the `board_queue.py` pattern), from data
the board can read today.

**Considered:**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| A. Keep today's board, restyle tokens only (task 1 alone) | One PR; closes brief C1 and C4; no markup or test churn | The run-page layout, rail and grid graph stay; no floor, fallen-star or rules view; C2 and C3 stay open | None new: same markup, same o8 checks; revert is one commit | It does not answer "what fell and what do I do" any faster, and the README asks for the four screens |
| B. Full rewrite to the mockups (one PR, new renderer) | Matches the mockups closest; no transition states | One large diff over trust-relevant rendering (escaping, CSP, links); every o8 board check rewritten at once; blows the 400-line and pinned budgets in one go | Hard to debug a regression in one diff; rollback drops every view at once; review cannot see which change broke the escaping | Too big to review on the trust surface; breaks the characterise-first rule |
| C. Proposed: tokens, shell, renderer, then one view per PR | Each PR small, characterised first, revertible alone; the `escalation.md` reader and the SVG get their own review | Eight PRs; several human tier for the pin edits; waits for #178 (O8); some transition states (task 2's floor holds the old list until task 4) | Each view isolated in its own module; a bad view reverts without touching the others; o8 checks markup, not CSS | (chosen) |

**Fit:** against the goal (an R3 factory that runs and is supervised), board-v2 is **later**. Today's board already
shows what is live, what fell and what waits; most of board-v2 is coherence and look. Parked until after R3 (D5, #110).
The one task that earns an earlier slot is task 5, the escalation view (**prio** if R2 runs escalate often): `## Do
this` with the real rerun line, the trail by round and the evidence on the page instead of in `escalation.md`. It can
land alone on today's shell and tokens, showing agent runs without the cap, so it needs neither task 2 nor task 4.

**Reversibility and future look:** a two-way door. The page is regenerated on every render, nothing is stored and no
journal field changes, so any task reverts with one commit. It enables later: one token module the quest map can import
(C1 to C4), view modules a #210 team dashboard can reuse over a state store, and a state vocabulary shared by both
pages (C2). The step that is harder to undo is journaling a new field (O5's repo path: journals keep it forever); this spec leaves
that out.

## Tokens ([REQ-BV2-01])

`theme.CSS` holds the quest map's names and values as the brief lists them (§ 7.2, from `questmap.py`'s template),
dark in `:root`, light in `@media (prefers-color-scheme:light){:root{…}}`: `--sky --sky-2 --sky-3 --line --ink --muted
--move --dim --bad --done --review --now --build --trust --todo --faint --ghost --glow --focus --sel`, and `--serif --hand
--sans --mono`. `--hand` is `"Bradley Hand","Segoe Print",cursive` until O1 says otherwise. The map's
`:root[data-theme]` override is left out: the board has no toggle, and the map adds it when it imports the module.

The board's own alias block (in `board_view`'s CSS) maps what the old names meant: `--knock: var(--sky)` (icon knockout),
`--panel-r: 16px`, and nothing else. Every other old name (`--canvas`, `--subtle`, `--inset`, `--line-muted`, `--fg`,
`--ok`, `--live`, `--live-text`, `--skip`) is replaced at its use: `--canvas`→`--sky`, `--subtle`→`--sky-2`,
`--inset`→`--sky-3`, `--line-muted`→`--line`, `--fg`→`--ink`, `--ok`→`--done`, `--live` and `--live-text`→`--now`,
`--skip`→`--faint`. `board_queue.CSS` gets the same renames.

## State vocabulary ([REQ-BV2-03])

The README's table, mapped to the model's fields (`orchestrator/board_model.py#build_run`):

| Model | Star | CSS class |
|---|---|---|
| step `ok` | filled `--done` circle, ring at 0.55 opacity | `node ok` |
| step `bad` | `--bad` circle with a `--sky` cross | `node bad` |
| step `live` | `--now` circle, glow ring, the ghost 54 px above, label "now · <agent>" | `node live` |
| step `todo` | dashed `--faint` ring; the possible next fix round at 0.5 opacity | `node todo` |
| `pr` step | four-point star outline; filled `--done` when the PR step is `ok` | `node <state>` `data-kind="pr"` |
| run `escalated` (its end step) | falling star: dashed `--bad` trail into a `--bad` star | `node bad` `data-kind="escalated"` |
| run `stopped`, `stale`, `unreadable` | faint ring with the word | `node todo` plus the word |

## Mockup to data

"Exists" means a field `board_model` builds today; "file" a file the board already reads or may read; "derived" a value
computed at render from those; "out" the README's out-of-scope list; O*n* an open question.

### Main.dc.html: the factory floor ([REQ-BV2-04])

| Element | Source | Status |
|---|---|---|
| Headline "One live run, two stars fell tonight, one branch waits" | `len(b["live"])`, `len(b["escalations"])`, the branch rows (O3); numbers spelled one to ten; "today", not "tonight" | derived |
| Intro paragraph on the four | fixed copy from the mockup | copy |
| "4 runs today", "$3.42 spent" | `b["runs_today"]`, `b["cost_today"]` (`orchestrator/board_model.py#summarize`) | exists |
| "· no cap set" | budgets | out |
| Cast cards: name, role line | `AGENT` in `orchestrator/board_view.py`; role lines are mockup copy | exists |
| Cast status ("reviewing pay-204, round 1") | each live run's live step: `role` picks the card (None = Foreman), `kind` the verb (passlist "writing the pass list", build "building", fix "replanning", verify "checking the diff", gates "running the gates", review "reviewing", pr "pushing the branch"), then feature and round; no live step for a role: "waiting" (agents) or "idle between steps" (Foreman); no live run: "idle" | derived |
| Live card: feature, task | `r["feature"]`, `r["n"]` | exists |
| "6m 38s · $0.91" | `r["wall"]` (ticking via `data-start`), `r["cost"]` | exists |
| "5 of 7 agent runs" | `r["dispatches"]` of `max_dispatches` from `config.json` (`load_limits`, default 7). Not journaled: a run started under another cap shows today's cap, as the models footer once did (brief § 8 item 2) | exists / file |
| Compact constellation | `constellation(r["steps"], {}, compact=True)`; the card links to `#run-<id>` | derived |
| Waiting: escalation row | `b["escalations"]`: feature, n; "fell at <step>" = the label of the last `bad` step before the end step, round from it; "Do this" = `todo(r)` (`r["category"]`, `r["action"]`; journals before #125 have neither and show the reason) | exists |
| Waiting: branch row ("reached its star · human required") | runs with outcome `PR pushed`, which runs per O3; `r["tier"]["human"]` from the run's last `tier` event; the branch from the `pushed` step's note | file (journal) / O3 |
| "local branch, no GitHub PR yet (#210)" | GitHub PR state | out |
| Open PRs (not in the mockup) | `b["prs"]` from `prs.json`, kept as rows (O3) | exists |
| Tonight's runs: marks, legend, rows | `b["runs_today"]` by `outcome`: live `--now` filled, pushed `--done` filled, escalated `--bad` outline, others `--faint` outline; each row links `#run-<id>` | exists |
| "Earlier" (not in the mockup) | the other shown runs (up to `MAX_RUNS`), in a `<details>`, so the rail's reach stays | exists |
| "who started each run … #210" | who, repo | out |
| Header "live · as of 22:24 UTC" | `b["live"]`, `b["now"]`; local time as today | exists |

### Run.dc.html: a run ([REQ-BV2-03] [REQ-BV2-07])

| Element | Source | Status |
|---|---|---|
| "20261130T201700-4412 · runtime container" | `r["id"]`; `r["runtime"]` from `run_setup.runtime` (new field, task 7; absent in old journals: omitted) | exists / file |
| Title, task | `r["feature"]`, `r["n"]` | exists |
| Sentence "Gates fell in round 0. The Builder fixed it; the Inspector is reading the work now." | derived from steps: the first `bad` gates or review step ("Gates fell in round N."), the live step ("The <agent> is <verb> now."), or the outcome word when the run ended. No judgement words | derived |
| elapsed, so far, agent runs | `r["wall"]`, `run_cost(r)`, `r["dispatches"]` / cap | exists |
| Tracks "round 0/1/2", stars, labels | `r["steps"]` by `round` (pass list on round 0's track); labels from `LABEL` in `board_model`, a round-1 Build reads "Build fix" | exists |
| Under-labels "Inspector · 29s", "5 of 5 green" | `AGENT[role]`, `dur(seconds)`; gates: count of `ok` rows of all rows | exists |
| Loop "2 of 5 gates red · back to the Builder" | the red gates step's rows; the next step's role. A review loop: "N blockers · back to the <agent>" from its note | derived |
| Ghost on the live step, "now · Inspector" | the step with `state == "live"` | exists |
| "round 2 · only if review blocks", faint Architect fix | `board_model._next_round` on the live round; drawn only while live and below the last round | derived |
| PR "the destination" | the projected `pr` step (`orchestrator/board_model.py#project`) | exists |
| Panel title "The Inspector, round 1", "reading the work…" | the selected step's role and round; the cast verb | derived |
| Model | `r["models"][role]` (o10 checks the run's own model) | exists |
| Depth "deep, because the tier is human required" | `r["tier"]["reviewer"]` and `["human"]` (the `tier` event is written before the review); absent: row omitted | file (journal) |
| "Running for 1m 12s of a 45m timeout" | the live step's `seconds`; `timeout_s` from its `dispatch` event | exists (in `events`) |
| "Tokens and cost: counted when the agent ends" | `tokens`, `cost`; None while live or when the CLI reported none | exists |
| Prompt, Agent output, Raw journal links | file paths shown as text (`step_panel`'s Files, as today: links stay http(s) only); raw journal lines as today | exists |
| Gates by round table | each gates step's `gates` rows, columns per round, rows by gate name | exists |
| Stop after this agent, Kill run | a static page cannot act; O4 | O4 |

### Escalation.dc.html: a fallen star ([REQ-BV2-05])

| Element | Source | Status |
|---|---|---|
| "20261130T190200-3121 · 7 of 7 agent runs · 31m 05s · $1.12" | `r["id"]`, dispatches of cap, `r["wall"]`, `r["cost"]` | exists |
| "pay-205-vat-export fell at Gates, round 2." | feature; the last `bad` step before the end; its round | derived |
| Category, reason | `r["category"]` (journal), `r["reason"]`; the mockup's extra prose is not data | exists |
| Falling star | decorative SVG, `aria-hidden` | copy |
| Do this | `escalation.md` `## Do this` section (the fixed action plus the rerun line with the real sandbox, `orchestrator/escalation.py#brief`), else `r["action"]` | file |
| Rerun command and Copy button | the rerun line is inside the Do this text; a button: O4 | file / O4 |
| "a rerun … won't remember this one (retry lineage, #210)" | retry lineage | out |
| The trail: "Round 0 · Builder", "built it; 2 gates red", marks | per round: the agent of its build or fix step, the gates step's note (`red: G3, G4` / `green`) or the review's, the gates rows as marks | exists |
| "gates: unit · integration · lint · spec sync" | the gate names of the last gates step | exists |
| Evidence | `escalation.md` `## Evidence` section (fenced output lines) | file |
| Where to look | `<work>/escalation.md`, each gates step's `paths`, `<work>/reports/` | exists |

`board_escalation.load` reads `<work>/escalation.md` only for escalated runs, at most its first 64 000 bytes (the
size `GATE_TAIL` already uses), `errors="replace"`, splits on `## ` headings and keeps two sections, each cut at 4 000
characters. Odd, missing or unreadable: no entry, and the view uses the journal fields. The demo passes its own dict.

### Rules.dc.html: house rules ([REQ-BV2-06])

| Element | Source | Status |
|---|---|---|
| Headline, "Every rule below is a file. Changing one is always a human-tier PR." | copy; true for `.specs/steering/*` and `.specs/kit/*` (`kit/scripts/tiers.py`, `GUARDED`) | copy |
| Who merges: three tier cards | per-repo `autonomy.md`; the board knows no repo path | O5 |
| Limits: agent runs per task | `max_dispatches` (default 7) | file |
| Fix rounds | `ROUNDS - 1` from `board_model` (pinned to `task.ROUNDS` by o8) | exists |
| Timeout per agent and gate run | `timeout_s` (default 2700, shown as minutes) | file |
| Box memory · CPUs | `box_memory` ("4g"), `box_cpus` (2) | file |
| "Inspector's model ≠ Builder's: enforced" | `orchestrator/specter_run.py#load_config` refuses equal models | copy (true by code) |
| Spend cap | budgets | out |
| "~/.specter-run/config.json · one per operator" | the path the board reads | exists |
| The gates: names | the newest gates step with rows on the board (names only) | exists |
| The gates: commands | `spec-rules.md` per repo; the board knows no repo path | out (needs a repo path) |
| "shared rules … .specter/ overrides · #210" | out | out |
| The proving ground, E1 to E5 | hand-written markdown in `docs/evals/` | O6 |

`load_limits(state)` reads `config.json` the way `load_models` does: never raises; a key of the wrong type or out of the
loader's range takes the default. The defaults are a copy of `load_config`'s, marked `shortcut:` and pinned equal by a
G6 check that loads a minimal config through `load_config`.

## Open questions for the maintainer

| # | Question | Options | Default in this spec |
|---|---|---|---|
| O1 | The README asks for Architects Daughter "embedded as woff2" and also "keep the CSP as it is". `default-src 'none'` blocks a `data:` font. | (a) no embed, the fallback hand stack, CSP unchanged; (b) add `font-src data:` and embed the woff2 (13 KB): commit it with its OFL licence, or read the map's copy from `~/.specter-run/` when present (untracked, untested) | (a) |
| O2 | The mockups' nav has Map, Game and Side quests with counts; those are the quest map's views, built outside the repo from live `gh` (brief § 7.2, C7). | (a) leave them out; (b) plain links to the sibling `quest-map.html#map`, `#game`, `#side`, no counts (a dead link where the map is absent) | (a) |
| O3 | Nothing records whether a pushed branch was merged, so "a branch waits for your hand" has no end. | (a) pushed runs started today, plus the `prs.json` rows; (b) every pushed run on the board (up to 50); (c) `prs.json` rows only | (a) |
| O4 | Copy rerun command, Stop after this agent, Kill run. The page is a static file; stop is the `~/.specter-run/STOP` file (it stops later runs too until deleted), kill is Ctrl-C. | (a) no buttons; the rerun line shows as text inside Do this; (b) a copy button in the existing `SCRIPT` (CSP hash follows) and the STOP command as text; no kill | (a) |
| O5 | "Who merges" needs the repo's `autonomy.md`; the board renders from `~/.specter-run/` and the journal has no repo path. | (a) leave the panel out; (b) the kit's fixed text for the three human levels (`AUTONOMY` in `kit/scripts/tiers.py`), with no per-repo paths or size cap; (c) a later backend change journals the repo path | (a) |
| O6 | The proving ground: eval results are prose in `docs/evals/`, not machine-readable (brief § 5). | (a) leave it out; (b) name the newest `docs/evals/*.md` with no pass state | (a) |
| O7 | The queue pane is a view the board has and the mockups do not show. | (a) keep it under the new shell (task 8); (b) drop it and its refresh | (a) |
| O8 | Hygiene pins `orchestrator/selftest.sh` at exactly 1349 lines and `board_view.py` at 423, and the README says "rebuild them in `board_view.py`". Each task adds G6 checks. | (a) start after v110 task 9 (#178), which splits `selftest.sh` into `orchestrator/tests/*.sh` (400 lines each), and put new code in sibling modules (this design); (b) raise the pins in each PR (`.specs/spec-kit.json` is guarded, so every PR is human tier, and it works against the ratchet) | (a) |

## Brief drift

The design copy of the brief equals `docs/ui/SPECTER_UI_BRIEF.md` at `5fe273c` (checked with `cmp`), not the reviewed one
at `26e5401`; the design README says "built against `701a3ba`", the main commit the brief described. Where they differ and
it matters here, this spec follows main's brief:

| Copy (`5fe273c`) | Main (`26e5401`) | Effect here |
|---|---|---|
| The board is rebuilt after every journal event | Only on `RENDER_ON` events | [REQ-BV2-10] keeps `RENDER_ON` |
| `usage` lists all fields | Each field optional; the event absent when nothing was reported | "counted when the agent ends" and "not reported" cover both |
| Queue columns include Done | Done is shown only as a count | the queue view keeps the count |
| `MAX_RUNS` in `board_view` | in `board_model`; `collect` reads the newest 50 | the floor's "Earlier" list ends at 50 |
| no § 8 item 2 | the footer's "models come from config.json" is wrong since `run_setup` | task 2 drops that footer line |
| `pr.md` has `### Verification`; font sizes 12 to 20 | the orchestrator does not write it; sizes include 11 | none |

## Tests

G6 (section o8 of `orchestrator/selftest.sh`, or `orchestrator/tests/` after #178, O8) is the only test home. Every task:

1. **Characterise first**: run o8 on the unchanged code and add the checks the task must keep (they pass before the
   change), then change the code; the o8 lines the task rewrites are listed per task below and nothing else changes.
2. Assert on markup the page must carry (class, `data-*`, `aria-*`, ids, exact `todo()` lines), never on CSS text, so a
   restyle does not churn the checks.
3. Keep the trust checks green and unedited: escaping (`<script>`, `<img onerror>` in feature, reason, gate rows, queue
   titles), http(s)-only links, exactly two hashed inline scripts, 5 s / 15 s refresh, the 60-journal slice and the
   render count, demo writes only `board-demo.html`.

Review focus (inputs no task's acceptance names, most likely first; each owning task adds its check):

| Input | Expected | Task |
|---|---|---|
| A journal from before #125 or before `run_setup` (no category, action, runtime, tier) | rows and rows' labels omitted, no "None" on the page | 4, 5, 7 |
| Two runs live at once | one floor card each; a role busy in both lists both | 4 |
| A run with 0 steps, or only `task_start` | constellation says "No steps yet." as today; the floor counts it live | 3, 4 |
| A gate output with 0 parsed rows | "rc N", no division by zero in "N of M green" | 3, 5 |
| A feature name of 200 characters | wraps in the header and the card; SVG labels cut with "…" | 3, 4 |

## Rollout / rollback

No flag: the page is regenerated on every render, so each task's merge is the rollout and a revert is the rollback. No
stored state changes (`sessionStorage` keys stay `board:<path>`). A bookmark to `#run-<id>` keeps working.

## Spec and doc impact

- `orchestrator/README.md` § Factory board: each task rewrites the bullet for what it changes.
- `docs/ui/SPECTER_UI_BRIEF.md` § 7.1 (layout, views, tokens, screenshots from `board --demo`): the last task (8, or 7
  if O7 drops the queue).
- `docs/design/factory-v2/`: input, unchanged after this spec.
- `docs/overview/`: at the next release, per AGENTS.md.

## Tasks

Touches per task, in the orchestrator's `- **Touches:**` form. Every task: characterise first, then change; the gate is
G6 and the demo render. A task that edits `.specs/spec-kit.json` (a pin that must follow a shrink) is human tier
(`kit/scripts/tiers.py`, `GUARDED`). Under O8's default, `orchestrator/selftest.sh` (o8) below means the file v110
task 9 (#178) moves section o8 into; the task's PR updates its Touches line to that path.

### Task 1: shared tokens

- **Touches:** new `orchestrator/theme.py`, `orchestrator/board_view.py` (`CSS`, `render`), `orchestrator/board_queue.py`
  (`CSS`), `orchestrator/selftest.sh` (o8), `.specs/spec-kit.json` (`board_view.py` pin and long-line count follow).
- o8 changes: none rewritten; adds the token, every-`var()`-defined and reduced-motion checks.

### Task 2: page shell and nav

- **Touches:** `orchestrator/board_view.py` (`render`, `topbar`, `rail_item`, `waiting`, `SCRIPT`, `CSS`),
  `orchestrator/board_queue.py` (`rail_entry`, `parts`), `orchestrator/board.py` (`render`, `demo`),
  `orchestrator/selftest.sh` (o8), `orchestrator/README.md`, `.specs/spec-kit.json` (pins).
- The floor section holds what the page shows outside run sections today (the run list, moved from the rail, and
  Waiting on you); task 4 rebuilds its content. The header replaces the top bar; `SCRIPT` loses the Waiting button.
- o8 changes: "the live run is selected by default" becomes "the floor is the default and links the live run";
  `href="#run-…" aria-current="page"` becomes the nav's `aria-current="page"`; the queue's `href="#queue"` stays.

### Task 3: constellation SVG renderer for the pipeline

- **Touches:** new `orchestrator/board_svg.py`, `orchestrator/board_view.py` (`graph`, `connectors`, `layout`, `node`,
  `short_name`, `ROUNDED`, `COL`, `run_section`, `CSS`), `orchestrator/selftest.sh` (o8), `orchestrator/README.md`,
  `.specs/spec-kit.json` (pins).
- Layout: x by stage column (`COL` and `layout`, moved), y by round track with a fixed per-column offset table (no
  randomness); wide `viewBox` 1200 wide, tall 420 wide; both carry the node contract, the CSS shows one. Each
  `<svg>` has `data-variant="wide"` or `"tall"`, `role="img"` and an `aria-label` that lists the steps and states; the
  ghost is a `<g class="ghost">`. `board_svg` imports only `board_model` constants and `html.escape`, so `board_view`
  and `board_floor` can both import it without a cycle.
- o8 changes: "exactly one `aria-current="step"`" becomes one per variant; adds ghost, tall-variant and escaped-label checks.

### Task 4: factory floor view

- **Touches:** new `orchestrator/board_floor.py`, `orchestrator/board_model.py` (`build_run`: `tier`; `load_limits`,
  `collect`), `orchestrator/board.py` (`render`, `demo`, `_demo_runs`: a `tier` event on the pushed run, category and
  action on the escalated one), `orchestrator/board_view.py` (`render`), `orchestrator/selftest.sh` (o8),
  `orchestrator/README.md`.
- o8 changes: the real escalation's `grep -qF 'Escalations'` becomes the floor's "Waiting on you" row with "fell at
  Gates"; its exact `<p class="todo">` line stays.

### Task 5: escalation view

- **Touches:** new `orchestrator/board_escalation.py`, `orchestrator/board.py` (`render`, `demo`, `_demo_runs`,
  `DEMO_GATES`: a gates escalation through rounds 0 to 2), `orchestrator/board_view.py` (`run_section`),
  `orchestrator/selftest.sh` (o8), `orchestrator/README.md`.
- `board_escalation` imports from `board_view`, so `board_view` cannot call it: `board.py` builds
  `b["escalation_views"] = {run_id: html}` (as it hands over the queue's strings) and `run_section` uses the entry when
  there is one, keeping the section's `id`, `data-outcome`, `data-rounds` and `data-cost`.
- o8 changes: none rewritten; adds the `escalation.md` cases (real, hostile, oversize, missing).

### Task 6: house rules view

- **Touches:** new `orchestrator/board_rules.py`, `orchestrator/board.py` (`render`, `demo`), `orchestrator/board_view.py`
  (`render`, nav), `orchestrator/selftest.sh` (o8), `orchestrator/README.md`.
- o8 changes: none rewritten; adds the limits, bad-config, defaults-pin and gate-names checks.

### Task 7: run view

- **Touches:** `orchestrator/board_view.py` (`run_section`, `step_panel`, `CSS`), `orchestrator/board_model.py`
  (`build_run`: `runtime`), `orchestrator/board.py` (`_demo_runs`: `run_setup` with runtime and models, `timeout_s` on
  `dispatch`), `orchestrator/selftest.sh` (o8), `orchestrator/README.md`, `.specs/spec-kit.json` (pins).
- o8 changes: none rewritten (`Builder (generator)`, `Inspector (reviewer)`, the `rh-stats` Elapsed `data-start` markup
  and o10's model check are kept on purpose); adds runtime, `N of M`, Depth, timeout and gates-table checks.

### Task 8: queue view ([REQ-BV2-08])

- **Touches:** `orchestrator/board_queue.py` (`pane`, `CSS`), `orchestrator/board_view.py` (nav),
  `orchestrator/selftest.sh` (o8), `orchestrator/README.md`, `docs/ui/SPECTER_UI_BRIEF.md` (§ 7.1 and its screenshots).
- o8 changes: none beyond task 2's nav entry; the queue checks run unchanged.
