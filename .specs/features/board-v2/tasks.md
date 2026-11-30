# board-v2 Factory board in the quest map's language — Tasks

Deploy impact: none outside the page. `~/.specter-run/board.html` and `board-demo.html` look different after each task;
no journal field, exit code, network call, config key or dependency changes. A bookmark to `#run-<id>` keeps working.

## ▶ Resume here (2026-11-30)

- **Goal.** Bring the factory board to the factory-v2 design (#216), from data specter records today.
- **Branch.** Spec on `spec/board-v2` (draft PR). Status Proposed: no code until the maintainer approves and answers
  O1 to O8 (requirements.md § Open decisions; design.md § Open questions has the options).
- **Parked.** Implementation parked until after R3 (D5, #110); the spec is approved separately.
- **Order.** Tasks 1 to 6 as the maintainer listed them, then 7 (run view) and 8 (queue view, if O7 keeps it). By O8's
  default, task 1 starts after v110 task 9 (#178).
- **Gate, every task.** G6 passes, and `python3 orchestrator/specter_run.py board --demo` renders: it exits 0, prints the
  path of `~/.specter-run/board-demo.html`, and that page carries the task's demo markers below. Run G6 as
  `sh tests/gates.sh --docker --only G6`, or one section with `ORCH_SELFTEST_ONLY=o8 sh orchestrator/selftest.sh`; before
  the push, `sh tests/gates.sh --docker` with each rc captured (G1's hygiene check sees the new files and pins).
- **Evidence.** Each PR carries a dark and a light screenshot of the demo at desktop and 390 px width.

- [ ] 1 Add `orchestrator/theme.py` with the quest map's tokens (dark default, light under `prefers-color-scheme: light`)
  and move `board_view` and `board_queue` CSS onto them, with the small alias block; reduced motion stops every
  animation. Characterise first: o8 green on the unchanged code; add the checks that every `var(--…)` the board's CSS
  strings use is defined and that a reduced-motion rule covers each animated class, red first against a planted
  undefined name. o8 cases rewritten: none. Demo markers: `--sky:#0e1430`, `prefers-color-scheme:light`. Proves it:
  G6, and `python3 orchestrator/specter_run.py board --demo` renders — [REQ-BV2-01] [REQ-BV2-10]
- [ ] 2 Replace the top bar and left rail with the mockups' header (ghost, "Specter", breadcrumb, nav with
  `aria-current="page"`, Live or Idle and "as of"), the sky background and the floor section as the default view holding
  the moved run list and Waiting on you; the queue's rail entry becomes a nav entry; drop the stale "models come from
  config.json" footer. Characterise first: o8's hash-selection, no-JS `:target`, CSP-hash and refresh checks green
  unchanged. o8 cases rewritten: "the live run is selected by default" becomes "the floor is default and links the live
  run"; the rail's `aria-current="page"` becomes the nav's. Demo markers: `id="floor"`, `aria-current="page"`, one
  `href="#run-…"` per demo run. Proves it: G6, and `python3 orchestrator/specter_run.py board --demo` renders
  · after: 1 — [REQ-BV2-02] [REQ-BV2-09] [REQ-BV2-10]
- [ ] 3 Add `constellation` in `orchestrator/board_svg.py`: the pipeline as an SVG constellation in the README's state
  vocabulary, one track per round, the dashed fix loop with its label, the ghost on the live star, the PR destination
  star, the faint possible next round, a tall variant at 640 px; it replaces `graph` in the run section. Characterise
  first: o8's node contract (`class="node <state>" data-kind`, `aria-current="step"`, `class="loop" data-loop`, the
  `data-kind` order) kept green as the acceptance. o8 cases rewritten: "exactly one `aria-current="step"`" becomes one
  per variant. Adds: ghost on the live star, tall variant present, a hostile label escaped inside the SVG, a gates step
  with no rows. Demo markers: `class="ghost"`, `data-variant="tall"`. Proves it: G6, and
  `python3 orchestrator/specter_run.py board --demo` renders · after: 1 — [REQ-BV2-03] [REQ-BV2-10]
- [ ] 4 Build the factory floor in `orchestrator/board_floor.py`: headline from the counts, today's runs and cost, the
  cast with each role's live activity, one card per live run with its compact constellation and agent runs of the cap,
  Waiting on you (escalations with "fell at <step>, round N", category and Do this; branches per O3; `prs.json` rows),
  today's runs as marks and rows, the rest under Earlier; add `load_limits` and the run's `tier` to `board_model`.
  Characterise first: o8's real-escalation `<p class="todo">` line and hostile `prs.json` check green unchanged; a
  pre-#125 journal and two live runs as new cases. o8 cases rewritten: `grep -qF 'Escalations'` becomes the floor's
  "fell at Gates" row. Demo markers: "Builder" busy in the cast, `of 7 agent runs`, a branch row with `human required`.
  Proves it: G6, and `python3 orchestrator/specter_run.py board --demo` renders · after: 2, 3 — [REQ-BV2-04] [REQ-BV2-09]
- [ ] 5 Build the escalation view in `orchestrator/board_escalation.py`: an escalated run's section shows the run line,
  "<feature> fell at <step>, round N.", category and reason, Do this from `escalation.md` (else the journal action), the
  trail by round, Evidence and the paths; `load` reads `escalation.md` capped, as untrusted text. Characterise first: the
  escalated run's `data-outcome`, `data-rounds` and `data-cost` checks green unchanged. o8 cases rewritten: none. Adds:
  o8's real red task shows its `## Do this` text and three trail columns; a hostile `escalation.md` (`<img onerror>`,
  a `javascript:` line) stays inert; oversize and missing files fall back to the journal. Demo markers: a gates
  escalation with "fell at Gates, round 2" and the category "gates red after the cap". Proves it: G6, and
  `python3 orchestrator/specter_run.py board --demo` renders · after: 2, 4 — [REQ-BV2-05] [REQ-BV2-09]
- [ ] 6 Build the house rules view in `orchestrator/board_rules.py` and add "House rules" to the nav: the limits from
  `config.json` with the loader's defaults, "Inspector's model differs from the Builder's: enforced", and the gate names
  from the newest gate output; tiers and evals as O5 and O6 decide. Characterise first: o10's "the run's own model"
  check green unchanged (the config is read, never trusted over the journal). o8 cases rewritten: none. Adds: planted
  values, ill-typed and non-JSON configs, the defaults pinned equal to `load_config`'s, an escaped gate name. Demo
  markers: `id="rules"`, `45 min`, `4g · 2`. Proves it: G6, and `python3 orchestrator/specter_run.py board --demo`
  renders · after: 2, 4 — [REQ-BV2-06] [REQ-BV2-09]
- [ ] 7 Rebuild a run's own view: run id and runtime, title, the one-sentence state, elapsed, cost and agent runs of the
  cap, the full constellation, the step panel (agent and round, model, depth from the `tier` event, running time of the
  dispatch's timeout, tokens and cost or "counted when the agent ends") and the gates by round; add `runtime` to
  `build_run`. Characterise first: `Builder (generator)`, `Inspector (reviewer)`, the `rh-stats` Elapsed `data-start`
  markup, the step-panel `class="pc"` and o10's model check green unchanged. o8 cases rewritten: none. Demo markers:
  `runtime container`, `Depth`, `of a 45m timeout`, the gates table. Proves it: G6, and
  `python3 orchestrator/specter_run.py board --demo` renders · after: 3, 4 — [REQ-BV2-07] [REQ-BV2-10]
- [ ] 8 Restyle the queue pane as a view under the new shell, keeping its data, links, flag marker and escaping, and
  refresh the UI brief's § 7.1 and its screenshots from the demo. Characterise first: every o8 queue check green
  unchanged. o8 cases rewritten: none. Demo markers: `id="queue"`, `data-status="In progress"`. Proves it: G6, and
  `python3 orchestrator/specter_run.py board --demo` renders · after: 2 — [REQ-BV2-08] [REQ-BV2-10]
