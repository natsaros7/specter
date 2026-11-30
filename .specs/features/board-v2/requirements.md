# board-v2 Factory board in the quest map's language — Requirements

Status: Proposed (draft, awaiting the maintainer's approval; open questions O1 to O8 below). Implementation parked until after R3 (D5, #110); the spec is approved separately.
Tracker: #216. Branch `spec/board-v2`. Size M: 8 small PRs, all in `orchestrator/` board code, its demo and G6.
Input: [`docs/design/factory-v2/README.md`](../../../docs/design/factory-v2/README.md) and its four mockups, committed with
this spec. They were made from the UI brief at `5fe273c`; the reviewed brief on main is `docs/ui/SPECTER_UI_BRIEF.md`
(`26e5401`). design.md § Brief drift lists what differs.

## Why

The maintainer, 2026-11-30: "Write a spec feature .specs/features/board-v2/ (requirements, design, tasks) that brings
orchestrator/board_view.py to this design. Do not write code yet. Follow the README's constraints and scope exactly."
Then: "and any other view needed".

Verified on `main` 2026-11-30 (`a59121b`):

- The board is one self-contained page laid out like a GitHub Actions run page: a top bar (`orchestrator/board_view.py#topbar`),
  a left rail of runs (`orchestrator/board_view.py#rail_item`), one section per run with a grid graph of steps
  (`orchestrator/board_view.py#graph`, `orchestrator/board_view.py#run_section`), a side panel per step
  (`orchestrator/board_view.py#step_panel`) and a "Waiting on you" list (`orchestrator/board_view.py#waiting`). Its palette is
  GitHub-like neutrals with light as the default; it shares no token, state word or type face with the quest map (brief
  § 7.3, C1 to C4).
- The page sets `default-src 'none'; style-src 'unsafe-inline'; script-src <two hashes>` and escapes every journal value
  (`orchestrator/board_view.py#render`, `orchestrator/board_view.py#esc`). Section o8 of `orchestrator/selftest.sh` checks
  the hashes, the escaping, the refresh rates (5 s live, 15 s idle), the demo and the queue pane.
- `python3 orchestrator/specter_run.py board --demo` writes `~/.specter-run/board-demo.html` from three synthetic runs and
  touches nothing else (`orchestrator/board.py#demo`, `orchestrator/specter_run.py#main`). Checked: it exits 0 at `a59121b`.
- Every datum the mockups need either exists in `orchestrator/board_model.py#build_run` and `orchestrator/board_model.py#collect`,
  exists in a file the board can read (the `tier` and `run_setup` events, `escalation.md`, `config.json`), or does not
  exist. design.md § Mockup to data maps each element.
- G1 runs `kit/scripts/hygiene.py`: `orchestrator/board_view.py` is pinned at exactly 423 lines and
  `orchestrator/selftest.sh` at exactly 1349, new `orchestrator/*.py` files get 400 lines, no function may pass 80 lines
  and a new file may have no line over 160 characters (`.specs/spec-kit.json`, `hygiene`). The board cannot grow in place.

## User story

As the operator, I want the factory board to read like the quest map (one sky, one set of stars and words) and to show the
factory floor, a run's constellation, a fallen star and the house rules, so that I see at a glance what runs, what fell and
what waits on me, from data specter already records.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-BV2-01] | The board shall take its colours, type stacks and radii from one token module that holds the quest map's token names and values (dark by default, the map's light values under `prefers-color-scheme: light`) and imports nothing, so `questmap.py` can import it later. Every `var(--x)` the board and the queue pane use shall be defined there or in the board's own small alias block. `prefers-reduced-motion` shall stop every glow, pulse and ghost animation. | G6: the page holds `--sky:#0e1430` and the light block; a check lists every `var(--…)` in the board's CSS strings and finds each defined; a reduced-motion rule names each animated class. The demo renders. |
| [REQ-BV2-02] | The page shall have the mockups' shell: a header with the brand, a breadcrumb, a nav whose current entry carries `aria-current="page"`, and "Live" or "Idle" with "as of" the render time; the sky background; the factory floor as the default view; every other view reached by URL hash, with and without JavaScript. The left rail goes; every run it listed stays reachable. | G6: the default view is the floor; `#run-<id>`, `#queue` and (from task 6) `#rules` select their view; without the script the `:target` rules show the same view; every shown run has a link on the floor. |
| [REQ-BV2-03] | A run's pipeline shall be drawn as an inline SVG constellation in the README's state vocabulary: one track per fix round; a done step a filled mint star with a ring; a bad step a coral star with a cross; the live step a gold star with a glow, the ghost above it and the label "now"; a todo step a dashed ring; the PR a four-point star (filled once pushed); an escalation a falling star; a stopped, stale or unreadable end a faint ring with its word. A red Gates or a blocking Review shall loop, dashed, into the next round's first step, labelled with the red gate count of the total (or the blocker count) and the next round's agent. A live run shall also show its possible next fix round, faint. Each star links to its step details. At 640 px and below the constellation shall turn vertical. | G6: the o8 node contract holds (`class="node <state>"`, `data-kind`, one `aria-current="step"` per variant, `class="loop" data-loop="gates r0 to build r1"`); the ghost sits on the live star; labels from journal text are escaped; a wide and a tall variant exist and CSS swaps them at 640 px. |
| [REQ-BV2-04] | The factory floor shall show: a headline sentence built from the live, escalated-and-waiting and branch counts; today's run count and cost; the cast (Foreman, Architect, Builder, Inspector) with what each is doing in the live runs, else idle or waiting; one card per live run with its compact constellation, elapsed time, cost and agent runs used of the cap; "Waiting on you" with each escalation (the step it fell at, its round, its category and "Do this") and the branches that need a human (O3); today's runs as one mark and one row per run, with the older shown runs under "Earlier". | G6 on the demo and on o8's journals: the headline counts, the live Builder in the cast, the card's `N of M agent runs`, the escalation row's "fell at" step and round and its `<p class="todo">` line, the branch row with its `human` tier, every shown run linked once. |
| [REQ-BV2-05] | An escalated run's view shall be the "star fell" layout: the run id, agent runs of the cap, duration and cost; "<feature> fell at <step>, round N."; the category and the journal reason; "Do this" from `escalation.md`'s `## Do this` section, else the journal `action`; the trail, one column per round with its agent, its step note and its gate marks; `## Evidence` from `escalation.md`; the paths to look at. `escalation.md` is untrusted text: read capped, escaped, never linked. | G6: a real gates escalation (o8's red task) shows its `## Do this` text, three trail columns' gate marks and its evidence lines; a hostile `escalation.md` stays inert; a missing or oversize one falls back to the journal fields; the demo shows a gates escalation with category and action. |
| [REQ-BV2-06] | The house rules view shall show the factory's limits from `~/.specter-run/config.json` (agent runs per task, fix rounds, timeout per agent and gate run, box memory and CPUs, "Inspector's model differs from the Builder's: enforced"), each falling back to the loader's default, and never raise on a bad config; and the gate names from the newest gate output on the board. Tiers and evals follow O5 and O6. | G6: values from a planted config, defaults for missing or ill-typed keys, a non-JSON config still renders; a check pins the board's defaults equal to `orchestrator/specter_run.py#load_config`'s; gate names come escaped from `gate-N.out`. |
| [REQ-BV2-07] | A run's own view shall show: the run id and runtime; "<feature>, task N"; one sentence on where the run stands; elapsed (ticking while live), cost so far and agent runs of the cap; the full constellation; a step panel titled with the agent and round, giving model, review depth (from the `tier` event), running time of the dispatch's timeout, tokens and cost (or "counted when the agent ends"), outcome, gates, file paths and raw journal lines; and the gates by round as a table. | G6: the runtime from `run_setup`, `N of M`, the panel's `Depth` and `of a 45m timeout` from the journal, the `Agent` row (`Builder (generator)`), the run's own model (o10), the gates table's per-round marks; the `rh-stats` Elapsed `data-start` tick kept. |
| [REQ-BV2-08] | If O7 keeps it, the queue pane shall live under the new shell as a view with a nav entry, in the shared tokens, with its data, links and escaping unchanged. | G6: o8's queue checks pass unchanged except the rail-to-nav entry. |
| [REQ-BV2-09] | The board shall render no item the README puts out of scope (repo name, who started a run, GitHub PR link and state, budgets and spend caps, retry lineage, shared rules with `.specter/` overrides), no "#210" note, no placeholder, and load no external font, script or stylesheet. `board --demo` shall show every view from synthetic data and write only `board-demo.html`. | G6: the demo page has no `#210`, no `http` resource URL outside escaped data, no `[` placeholder; o8's "writes only board-demo.html" check passes; each task's demo markers render. |
| [REQ-BV2-10] | Behaviour outside the page is unchanged: the journal, `RENDER_ON`, `MAX_RUNS`, `STALE_S`, the queue refresh, the escaping and http(s)-only links, the CSP's shape (two hashed inline scripts) and the refresh rates. | G6 passes after every task; o8's escaping, CSP, refresh, render-count and 60-journal checks pass unchanged. |

## Behaviour deltas — sign-off

| Delta | Impact | Decision |
|---|---|---|
| Dark is the default; light only under `prefers-color-scheme: light` | The page looks different in a light OS theme until it asks for light | README, "dark default"; the maintainer signs by approving |
| The left rail and the top bar's Waiting button go; the floor is the default view | A bookmark of the bare page lands on the floor, not on the newest run | README screens; approving signs it |
| "Do this" may come from `escalation.md` instead of the journal | Longer text (it adds the rerun line) where the file exists | REQ-BV2-05 |

## Out of scope

- Everything the README lists: repo name, who started a run, GitHub PR link and state, budgets and spend caps, retry
  lineage, shared rules with `.specter/` overrides. Not stubbed, not noted on the page.
- Live agent output, machine-readable eval results, a theme toggle (`data-theme`), and any new journal field: no backend
  change. Data that would need one is an open question.
- `~/.specter-run/questmap.py` itself. The token module is importable; moving the map onto it is the map's own change.
- Any new dependency, framework, build step or external resource. Stdlib only.

## Open decisions

- O1 The hand font. DECISION: no embedded font and the CSP as it is (default), or embed Architects Daughter as woff2 and add `font-src data:` to the CSP — the maintainer.
- O2 The quest map's nav entries. DECISION: leave Map, Game and Side quests out (default), or link the sibling `quest-map.html` views without counts — the maintainer.
- O3 Which pushed branches wait on you. DECISION: pushed runs started today plus `prs.json` rows (default), every pushed run on the board, or `prs.json` rows only — the maintainer.
- O4 The action buttons. DECISION: no buttons; the rerun line shown as text from `escalation.md` (default), or a copy button in the existing script plus the STOP file shown as text — the maintainer.
- O5 House rules "Who merges". DECISION: leave the tiers panel out (default), show the kit's fixed text for the three human levels, or journal the repo path in a later backend change so the board reads `autonomy.md` — the maintainer.
- O6 The proving ground. DECISION: leave evals out (default), or name the newest `docs/evals/*.md` with no pass state — the maintainer.
- O7 The queue pane, which the mockups do not show. DECISION: keep it as a view with a nav entry (default, task 8), or drop it — the maintainer.
- O8 Where the code and checks go under the hygiene pins. DECISION: start after v110 task 9 (#178) splits `orchestrator/selftest.sh`, and put new code in sibling modules (default), or raise the pins in each PR — the maintainer.
