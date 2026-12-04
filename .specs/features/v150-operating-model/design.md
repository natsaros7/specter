# v150 Operating model in the kit — Design

The why, the roster, the decision rights, the playbooks and the 12 main contradictions are in the approved design,
[`docs/superpowers/specs/2026-12-04-factory-operating-model-design.md`](../../../docs/superpowers/specs/2026-12-04-factory-operating-model-design.md).
This file fixes what each task changes and how it is proven. When the two disagree, the approved design wins and this
file gets fixed.

How it is delivered, the model dogfooding itself:
- Every task is a PR from `story/operating-model/task-<n>` into `story/operating-model/integration`. It merges at the
  bar through `~/.specter-run/merge-at-bar.sh`: gates at the head, a clean review at the head, `provenance.py` PASS.
  `provenance.py` reads the PR's own base (`baseRefName`), so today's tool works for a story branch.
- Tasks 6 and 8 touch `orchestrator/*`, a guarded path: they are delivered by hand, never by the factory.
- Tasks 2, 6, 7 and 8 change code the trust tier covers, so they get a deep (Opus) review. The rest get a standard
  review.
- The final PR to `main` is the maintainer's to merge (task 13).

## Approach ([REQ-V150-01] [REQ-V150-02] [REQ-V150-03] [REQ-V150-04] [REQ-V150-05] [REQ-V150-06] [REQ-V150-07] [REQ-V150-08] [REQ-V150-09] [REQ-V150-10] [REQ-V150-11])

| Where | What |
|---|---|
| `kit/roles/`, `kit/CHARTER.md`, `kit/docs/org-chart.html` | The roster, ten cards, the charter, the org chart ([REQ-V150-01]) |
| `kit/scripts/org_check.py`, `tests/sections/org.sh`, `tests/gates.sh` G4 | The drift check and its wiring ([REQ-V150-02]) |
| `kit/playbooks/` | Seven new playbooks, six updated ([REQ-V150-03]) |
| `orchestrator/specter_run.py`, `dispatch.py`, `prompts/`, `board_view.py`, `board_model.py`, config examples | New names with aliases, the builder on Haiku ([REQ-V150-04]) |
| `kit/scripts/install.py`, `kit/adapters/claude/agents/` | Install the new files, retire the old ones safely ([REQ-V150-05]) |
| `orchestrator/escalation.py` | A rung per kind, printed in the brief ([REQ-V150-06]) |
| kit docs, steering, root docs, retro docs, v090 spec | Every inventory statement made consistent, the approved rule texts ([REQ-V150-07]) |
| `docs/design/docs_diagrams.py`, `docs/overview/`, UI briefs | The pictures ([REQ-V150-08]) |
| agent-facing text | One `/writing-for-agents` pass by the maintainer ([REQ-V150-09]) |
| the final PR, the next-story issues | Delivery ([REQ-V150-10]) |

**Order.**
1. Task 1 comes first: every later task names the roster.
2. Tasks 2 to 8 and 10 then run on disjoint files, up to three builders at a time (the WIP limit). Task 7 runs after 6,
   because both settle the retired names.
3. Task 9 follows 3 to 5, since the prose cites the playbooks.
4. Task 11 wires `org_check` into G4 once the prose and the pictures are clean.
5. Task 12, the maintainer's agent-text pass, runs on final text, then task 13.

## Tasks

Each code task is test first: the named case is red on the base and green after. New lines stay at or under 160
characters, and no `.specs/spec-kit.json` count or pin changes unless the task says so.

### Task 1: the roster, the cards, the charter, the org chart

- **Touches:** `kit/roles/README.md`, `kit/roles/maintainer.md`, `kit/roles/planner.md`, `kit/roles/organizer.md`,
  `kit/roles/board.md`, `kit/roles/build-manager.md`, `kit/roles/inspection-manager.md`,
  `kit/roles/operations-manager.md`, `kit/roles/builder.md`, `kit/roles/inspector.md`, `kit/roles/gates-and-tools.md`,
  `kit/CHARTER.md`, `kit/docs/org-chart.html`.
- **The roster table** has the columns of [REQ-V150-01]. Card file names are the slugs above, and the Tier values come
  from design §1:
  - builder: `light`, also runs on `deep` (trust-layer tasks, ledger rule 3)
  - inspector: `standard`, also runs on `deep` (the trust layer)
  - the managers, the organizer, the planner and the board: `deep`
  - gates and tools: `script`
  - the maintainer: `human`
- **The Aliases table** has these rows (Old name, New name, Pattern, a Python regex):
  - `generator` → builder, `` `generator` ``
  - `reviewer` → inspector, `` `reviewer` ``
  - Architect → planner, `\bArchitect\b`
  - Foreman → gates and tools, `\bForeman\b`
  - controller → organizer, `\bcontroller\b`

  The backticked patterns target identifiers only, so "a fresh reviewer" stays legal.
- **The cards.** `builder.md` carries `generator.md`'s rules, and `inspector.md` carries `reviewer.md`'s verdict table
  unchanged. `generator.md` and `reviewer.md` stay until task 7 removes them, because installed bases still brief from
  them.
- **The board card** says a decision meeting runs on deep, and retro analysis runs on standard with the organizer
  synthesising (design §7 row 12).
- **The decision-rights table** (design §2) goes in `kit/roles/README.md`. The cards link it rather than copy it.
- **The org chart page** is the "company" diagram from `docs/design/factory-operating-model.html`, standalone, with
  every roster role's name in its SVG text.

### Task 2: `org_check.py`

- **Touches:** `kit/scripts/org_check.py` (new), `tests/sections/org.sh` (new), `tests/sections.order`,
  `tests/selftest.sh` (`FILES`).
- `main(argv) -> int`. Options: `--root <dir>` (default: the repo root above the script's `kit/`), and `--config <json>`,
  which can be given more than once.
- **The scanned set for alias patterns:**
  - `kit/roles/*.md` (except the Aliases table rows), `kit/playbooks/*.md`, `kit/docs/*.md`, `kit/CHARTER.md`,
    `kit/adapters/**`, `kit/skill/**`
  - `orchestrator/prompts/*.md`
  - `README.md`, `docs/reference.md`, `docs/how-it-works.md`, `docs/guardrails.md`
  - A line holding `alias` or `retired` (any case) is exempt.
  - History is never scanned: `docs/retro/sprint-*`, `docs/evals`, `docs/reviews`, `docs/superpowers`, `CHANGELOG.md`.
- **Tiers.** A config's runner model maps to a tier by family: `opus` deep, `sonnet` standard, `haiku` light (the same
  map as `orchestrator/dispatch.py` `FAMILY_TIER`, copied, because the kit cannot import the orchestrator). An unknown
  family is a finding.
- **Tests.** The G3 section `org` builds one fixture tree per finding of [REQ-V150-02], plus a clean tree. Red on the
  base, because the script is missing.

### Task 3: the playbooks for the line

- **Touches:** `kit/playbooks/goal.md`, `kit/playbooks/organize.md`, `kit/playbooks/escalate.md`,
  `kit/playbooks/final-pr.md` (all new).
- Content per design §3:
  - `goal.md`: working backwards (the final PR's customer section drafted first), the brainstorm with trade-offs, the
    end state, the budget, the maintainer's approval.
  - `organize.md`: order and waves within the slice 3 limits, and the scoreboard (lead time, maintainer touches, an
    escalation count per rung, rework rounds, cost). Follow-ups: one inside the story's scope goes into a later wave;
    one outside it goes on the candidate list the planner brings to the next goal brainstorm (design §4).
  - `escalate.md`: the ladder, the board meeting (a written question, the lenses, one call or up to 3 options with a
    recommendation), and the decision record on the ticket.
  - `final-pr.md`: the eight-part template.
- Each playbook carries an "until the code lands" note naming the next story that automates it.

### Task 4: the playbooks for learning

- **Touches:** `kit/playbooks/retro.md`, `kit/playbooks/rule-to-gate.md`, `kit/playbooks/gate-inspection.md` (all new),
  `docs/retro/board-brief.md`, `docs/retro/ledger.md` (the cycle section, rules 3, 5 and 6, and line 135).
- **`retro.md`** folds in the board brief: a wave retro is short, and a story retro is the full five-lens board on
  standard, synthesised by the organizer. The lenses map to planner, build, inspection, operations and maintainer.
  `board-brief.md` keeps only the lens prompt and points at `retro.md`.
- **`rule-to-gate.md`** records each gate's incident, cost and value. **`gate-inspection.md`** gives the verdicts keep,
  loosen, merge and retire, and says a loosening lands only in a maintainer-merged PR.
- **The ledger:** line 135 gets "superseded 2026-12-04 by the decision rights (#343)". Rules 5 and 6 apply at both merge
  levels, and rule 3 names the builder's deep tier for trust-layer tasks.

### Task 5: the existing playbooks

- **Touches:** `kit/playbooks/new-feature.md`, `next-task.md`, `parallel.md`, `refresh.md`, `setup.md`, `sync.md`.
- **Every playbook** gets an `Owner:` line:
  - new-feature, refresh, setup: planner
  - next-task, parallel: build manager
  - sync: organizer
- **The names change,** and so do these rules:
  - the builder runs on light;
  - two fix rounds go to the build manager, not the human;
  - task PRs target the story's integration branch;
  - `new-feature.md` adds the epic issue, task issues as sub-issues with text links, and the waves table.
- **`sync.md` evidence for the two-level merge:** the final PR merges with a merge commit, so `main`'s first-parent
  chain holds one commit per story. The `Human-Findings` trailer goes on that merge, at the maintainer's check. Task
  merges on the integration branch never reach the chain. Today's `tiers.py` already counts it that way, so no code
  changes.

### Task 6: the new names in the orchestrator

- **Touches:** `orchestrator/specter_run.py` (config keys, the 450-line pin holds), `orchestrator/dispatch.py`
  (`ROUNDS`, the card path with fallback), `orchestrator/prompts/generator.md` → `builder.md`,
  `orchestrator/prompts/reviewer.md` → `inspector.md`, `orchestrator/prompts/planner-fix.md`,
  `orchestrator/prompts/passlist.md`, `orchestrator/board_view.py` (`AGENT`), `orchestrator/board_model.py`
  (`ROLE_OF`, `LABEL`, `FIX_ROLE`), `orchestrator/board.py` (demo), `orchestrator/assemble.py` (the `implementer:` line
  names the runner that made the last fix), the "Foreman" docstrings and comments (`escalation.py`, `egress.py`,
  `gatebox.py`, `scan.py`, `task.py`, `review.py`, `build.py`), `orchestrator/config.example.json`,
  `orchestrator/config.container.example.json`, `orchestrator/tests/sections/` (config, line o4, board).
- **Alias map:** `ALIASES = {"generator": "builder", "reviewer": "inspector"}` in `specter_run.py`, used by the config
  loader. The runner keys inside the code become `builder` and `inspector`.
- **Card path:** `.specs/kit/roles/<new>.md` at the base, falling back to `<old>.md` when only the old file exists.
- **Probe before pinning Haiku:** `routing-check --live claude-haiku-5-5`, with the output posted on the issue. If the
  probe fails, the task stops and escalates (a decision for the board: keep standard).

### Task 7: the installer

- **Touches:** `kit/scripts/install.py`, `kit/adapters/claude/agents/builder.md` and `inspector.md` (new, from
  `generator.md` and `reviewer.md`, which are removed), `kit/adapters/claude/agents/planner.md` (description),
  `kit/roles/generator.md` and `kit/roles/reviewer.md` (removed), `tests/sections/install.sh`, `upgrade.sh`,
  `uninstall.sh`.
- **The retired list:** `RETIRED = ("roles/generator.md", "roles/reviewer.md", ".claude/agents/generator.md",
  ".claude/agents/reviewer.md")`, checked against the MANIFEST hashes on upgrade.

### Task 8: a rung per escalation kind

- **Touches:** `orchestrator/escalation.py` (`KINDS` gains a fourth field, `rung`, and `brief()` prints it),
  `orchestrator/README.md` (the escalation section), `orchestrator/tests/sections/` (o7, plus a new KINDS case).
- **Rungs:**
  - `infra`, `docker`, `preflight`, `unexpected`: operations manager
  - `gates`, `gate-limit`: build manager
  - `review`, `review-shape`: inspection manager
  - `decision`: board (it covers spec wording and raised limits, which are design and budget questions)
  - `tripwire`, `guarded-task`: maintainer

### Task 9: the rules and the prose

- **Touches:** `kit/docs/model-routing.md`, `kit/docs/review-loop.md`, `kit/docs/pipeline.md`,
  `kit/templates/steering/autonomy.md` (the Guardrails row), `.specs/steering/autonomy.md`,
  `.specs/steering/spec-rules.md` (§4), `.specs/steering/project-profile.md` (Branching), `README.md`,
  `docs/reference.md`, `docs/how-it-works.md`, `docs/guardrails.md`, `orchestrator/README.md` (everything outside the
  escalation section), `.specs/features/v090-orchestrator/requirements.md` and `design.md` (a "superseded in part by
  v150 (#343)" note on v090 requirements 03, 05 and 06, decisions 7, 11 and 13, and O15 to O21),
  `kit/scripts/provenance.py` (the `controller` comment).
- **Every UPDATE or CONTRADICTS row** of these files in the inventory is resolved, or marked "today the code still ..."
  with its next-story issue.

### Task 10: the pictures

- **Touches:** `docs/design/docs_diagrams.py`, `docs/img/factory-line.svg` (regenerated),
  `docs/overview/factory-cast.svg`, `docs/overview/factory-flow.svg`, `docs/overview/factory.html`,
  `docs/overview/factory-appendix.html`, `docs/overview/deck/slides.md`, `docs/ui/SPECTER_UI_BRIEF.md`,
  `docs/design/factory-v2/SPECTER_UI_BRIEF.md`.

### Task 11: `org_check` in G4

- **Touches:** `tests/gates.sh` (G4 appends `&& python3 kit/scripts/org_check.py --config
  orchestrator/config.example.json --config orchestrator/config.container.example.json`), `AGENTS.md` (the G4 row:
  "Specter's own specs, README, the org (roles, playbooks, names), and these rows"), plus whatever the check reports.

### Task 12: the maintainer's agent-text pass

- **Touches:** whatever `/writing-for-agents` changes in `kit/roles/*.md`, `kit/adapters/claude/agents/*.md`,
  `orchestrator/prompts/*.md`, `kit/skill/spec-first/SKILL.md` and `AGENTS.md`.
- **Before the pass:** `SKILL.md`'s role names are updated (line 24-25), and that change ships with this task.
- **The maintainer runs the pass.** The session commits the result.

### Task 13: the final PR and the next stories

- The final PR from `story/operating-model/integration` to `main`, written to `kit/playbooks/final-pr.md`.
- **The next stories,** each a sub-issue of #343 (REST) put on the board:
  - integration-branch publishing and the slice 3 amendment
  - escalation routing and release by rung
  - the inspector runner split
  - the on-demand board
  - gate inspection
  - re-homing the scattered issues
  - removing the aliases
- **Linked as sub-issues of #343:** #330, #331, #335 and #339.

## Review focus

These inputs no task above exercises on its own, each with the test that pins it:
1. **An installed project whose user edited `generator.md`.** The upgrade keeps the edits and warns, never deletes.
   (Task 7: the G3 `upgrade` case with an edited agent.)
2. **The dogfood mirror's real config still uses `generator` and `reviewer`.** It must run with a warning, and a config
   naming both `generator` and `builder` must exit 2. (Task 6: the config case.)
3. **A target repo whose installed kit predates `builder.md`.** The dispatch falls back to `generator.md`. (Task 6: the
   o4 fallback case.)
4. **Common nouns.** "a fresh reviewer" or "the planner reviewed it" must not trip the alias scan. (Task 2: a clean
   fixture holding these phrases.)
5. **A playbook owned by a retired name** (`Owner: controller`) fails with "use organizer". (Task 2: a fixture.)

## Trade-offs

- **Renaming against display names.** Renaming `generator`/`reviewer` costs an alias layer for one release and a
  careful upgrade. Keeping the old file names under new display names is what produced three name sets, so it is
  rejected.
- **Wiring the check last (task 11) against first.** Wired first, every task would have to make the whole repo clean
  at once. The script lands in task 2, tested on fixtures, and G4 enforces it once the prose is clean.
- **Rungs as data now, routing later.** A rung in `KINDS` with today's halt behaviour lets briefs and playbooks name the
  right seat now. The routing code follows as a next story, so this feature stays reviewable.
- **No evidence code change.** The two-level merge is already counted per story on `main` (task 5). The alternative, a
  per-task evidence row on the integration branch, has no consumer.

## Tests

- **G3:** the new section `org` (task 2), and the `install`, `upgrade` and `uninstall` cases (task 7).
- **G6:** a config case for the name aliases (task 6), o4 for the card path and its fallback (task 6), the board cases
  for the display names (task 6), and o7 plus a KINDS case for the rungs (task 8).
- **G4:** `org_check.py` from task 11.
- **Live:** the Haiku probe (task 6), recorded on the issue.

## Rollout / rollback

- **Rollout:** task PRs land in the story branch at the bar, and the maintainer merges the final PR. R3 run 2 (#329)
  runs after that, on today's code, under the documented roles.
- **Rollback:** revert the final PR's merge commit. Installed projects keep working through the aliases, because the
  old runner keys and card names are still accepted for one release.

## Spec and doc impact

- **The kit's public surface changes:**
  - role names
  - three tiers instead of two
  - new playbooks
  - the charter
  - a new kit script
- The CHANGELOG entry and the deck's HTML and PDF come with the release the maintainer cuts.
