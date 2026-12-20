# Factory operating model: design (2026-12-04)

Issue [#343](https://github.com/natsaros7/specter/issues/343) is the north star. The picture is in
[`docs/design/factory-operating-model.html`](../../design/factory-operating-model.html): the org chart, the line, the
escalation ladder and the gap table. This doc replaces no earlier design. It sits above
[`2026-11-28-software-factory-design.md`](2026-11-28-software-factory-design.md), which still defines the runtime, review
scaling and the trust layer.

## Intent

Nikos wants the factory to run like a small, well-organised company. In his words, it should be "the best startup like
software factory there is", "customer obsessed, goal driven". He takes part at the two ends of a story and nowhere in
between unless it matters:

1. **At the start**, he and the planner brainstorm the goal and the end state, with the trade-offs, until the feature is
   clear. The feature can be small or an epic.
2. **At the end**, he reviews one final PR for the whole story and merges it: "i come in the last moment to inspect the
   end product".

Between those two points the factory carries the work on its own. It writes the tickets as one coherent story, orders
them into waves, builds, inspects, verifies and records everything. Problems climb a ladder (station manager → board →
Nikos) and stop only the item that is stuck, never the line. After each wave a retro turns what went wrong into scripted
gates. Every so often an inspection checks that those gates still help more than they slow.

Why now: the engine works (R3 run 1, 4 of 20 tasks), but the management layer is missing. Every problem halts the run
and goes to Nikos. The tickets are scattered: 96 open issues in specter, 3 in a scratch copy of specter and 17 in the sandbox, with no
parent story that ties them together. The roles have drifted into three name sets. He asked for the structure to be
"well defined and documented ... so we dont deviate from the setup", and put into the kit before the factory goes
fully automatic.

## Goals

- G1. One documented company: an org chart, a role card per role, decision rights, and a playbook per process, all in
  `kit/`. These files are the one source of truth for names.
- G2. Nikos is touched by a story at three points at most: the goal brainstorm, rare escalations that come with up to
  3 options, and the final merge.
- G3. Production does not stop: a stuck item waits on its own ladder while the rest of the wave goes on.
- G4. One story per goal in the tracker. Anyone can follow the breadcrumbs from the goal to every task, decision and PR.
- G5. Learning is enforced: a retro per wave is a gate, a recurring problem becomes a scripted check, and a periodic
  inspection keeps the rulebook lean.
- G6. The existing kit is refactored, so no file contradicts the new model. A check fails when drift comes back.

## Non-goals

- Building the missing seats in code within this feature: the organizer, the station managers, the on-demand board
  and integration-branch publishing. This feature defines them and documents them. Their code is the next stories,
  ordered by the organizer (see Rollout).
- A VPS or scale-out (#210). Multi-agent per feature stays slice 3 (#332).
- Changing the trust layer's guarantees, the gates G1–G6, the evidence bar or provenance.

## Anti-goals (a failure even if it works)

- **Bureaucracy.** A company of meetings and forms that ships less than today. The test: Nikos's touches per story go
  down, and wall time per story does not go up.
- **Rule bloat.** A gate for every incident until the line seizes up. Every gate has to earn its keep at inspection.
- **Theatre.** Role cards that nothing reads and a drift check that checks file names only. The cards are what the
  agents are briefed with, and the check compares the code against the cards.
- **Autonomy creep on the trust layer.** A manager or the board "deciding" a tripwire or a guarded-path change. Those
  stay hard stops for that task and go to Nikos.
- **Lost history.** Renames that break installed projects or make old issues unreadable.

## Constraints

Every rule already in force still stands. Nikos: "every other rule we have defined for the roles still stands.
evidence, gates, PRs and so on". In particular:
- **Gates, evidence and review:** gates at the head SHA, an Evidence block per PR, a fresh-context review that is clean
  at the head, deep and adversarial for the trust layer, and provenance. The PR body carries `### Gates` and
  `### Review` blocks with `- reviewed at: <sha>`.
- **The trust layer:** guarded paths, tripwires, the ratchet, and "the factory never delivers its own trust layer"
  (the `guarded-task` kind).
- **Local only:** local containers only (corporate OK, Colima, up only for our runs). No GitHub Actions. The token goes
  from Keychain into an env var only. The employer and private projects are never named in public files. The org
  policy limits are never worked around.
- **GitHub API:** the GraphQL budget (5,000/hr) is shared by every agent, so writes and bulk work use REST. The
  factory bot may write only `orch/*` branches in the sandbox ruleset, and cannot approve or merge its own PR into a
  protected branch.
- **Slice 3 (O19–O21):** batches per feature, one batch per repo, one ready bot PR per repo. Parallel work across
  features on one repo stays out unless O21 is amended.
- **The maintainer's reserved list:** releases, tags, settings, AGENTS.md (edited through `/writing-for-agents`), and
  changes to rules and gates.

## Principles from the best workplaces

Each practice below is borrowed for a reason, and each shows up somewhere we can check. "Motivating the staff" means,
for agents, a brief that gives them purpose, authority and safety. Those measurably change what they produce.

| Practice | From | In the factory | Lives in |
|---|---|---|---|
| Customer obsession, working backwards | Amazon (PR/FAQ) | The brainstorm writes the final PR's "what it does for the customer" first. That draft is the definition of done. | goal playbook, final-PR template |
| One-way vs two-way doors | Amazon | A manager decides reversible choices inside the design alone. Irreversible ones, or ones that change the design, go to the board. | decision-rights table |
| Disagree and commit | Amazon, Intel | The board returns one call. A lens that disagrees records why and the line goes on. | board playbook |
| Context, not control; highly aligned, loosely coupled | Netflix | Every brief opens with the goal, the customer and the role's authority, not a script of steps. | role cards, brief template |
| Psychological safety, clarity, meaning | Google (Project Aristotle) | Raising a problem early is the job. A builder that flags an under-specified task is credited in the retro, not penalised. | charter, retro playbook |
| Directly responsible individual (DRI) | Apple | Every ticket and every open decision has exactly one owning role. | ticket template, `org_check` |
| Jidoka and the andon cord | Toyota | Any station can stop its own item and call its manager. The rest of the line keeps running. | escalation playbook |
| Poka-yoke (mistake-proofing) | Toyota | A recurring mistake becomes a scripted, deterministic gate, not a reminder. | rule-to-gate playbook (#337, #251) |
| Kaizen, blameless postmortems | Toyota, Google SRE | A retro per wave, blameless, with one owner per action item. | retro playbook, retro gate (#330) |
| Error budgets | Google SRE | Every gate has a cost (wall time, false positives) and a value (real catches). Inspection keeps, loosens, merges or retires it. | gate-inspection playbook |
| Appetite and betting table | Basecamp (Shape Up) | The brainstorm sets a budget for the story. Going over the budget is a board matter, not a silent overrun. | goal playbook, decision rights |
| Writing culture | Amazon, Stripe | Decisions are written on the ticket: who decided, why, and what was weighed. | escalation playbook, audit |
| Two-pizza teams | Amazon | A feature team is at most 3 builders and 1 inspector under the station managers. | roster |
| Flow metrics (DORA) | DORA research | The scoreboard tracks lead time from goal to final PR, Nikos's touches per story, escalations by rung, rework rounds and cost per story. | organizer, #338 |

## Approaches considered

**How to hold the structure so nobody deviates:**

| | A: one big handbook | B: role cards + playbooks + charter + drift check (picked) | C: encode it in orchestrator code first |
|---|---|---|---|
| Single source of truth | yes, but agents get briefed with excerpts that drift | each card **is** the brief for its role | the code, but humans and other agents can't read it |
| Enforced | no | `org_check` compares the code and config against the cards | yes, but only for the seats that exist in code |
| Fits the kit | partly | matches `kit/roles/` and `kit/playbooks/` today | no: the kit is installed into projects that don't run the orchestrator |
| Cost | low | medium | high, and it blocks testing the factory soon |

B is picked: it extends what the kit already has (three role cards and six playbooks), works for any agent, and the
check makes it binding. C follows seat by seat, as the next stories.

**How work reaches main (Nikos decided):** each task PR goes into an integration branch for the story, and one final
PR goes to main. The alternative, one PR per task straight into main, was rejected. It puts Nikos (or a no-human merge
rule) on every task, which is what the structure exists to avoid.

## Design

### 1. The company

The org chart is in the picture. One name set, used everywhere:

| Role | Tier | Reports to | Owns | Never | Seat today |
|---|---|---|---|---|---|
| Maintainer (Nikos) | human | — | the goal, the last rung, the final merge, the reserved list | gets called for something a manager or the board could settle | filled |
| Planner | deep | maintainer | the goal brainstorm with trade-offs, the design, the epic and its linked tickets; heads the spec station | builds what it designed | by hand |
| Organizer | deep | maintainer | order across stories, waves, keeping the line fed, the wave retro, the gate inspection, the scoreboard | edits code; changes the goal | empty (#331) |
| Board | deep, one agent per lens | convened by any manager or the organizer | weighing a trade-off through lenses; returns one call, or up to 3 options for the maintainer | meets without a written question | retros only |
| Build manager | deep, on a decision | organizer | assigning tasks to builders, unblocking them, build decisions against the goal | writes code | empty |
| Inspection manager | deep, on a decision | organizer | review depth per task (deep on the trust layer), disputed verdicts, whether a task PR meets the bar (a script does the merge) | reviews its own station's output | empty |
| Operations manager | deep, on a decision | organizer | boxes, Colima, cost caps, tracker hygiene, infrastructure faults | relaxes a gate | empty |
| Builder (several) | light | build manager | one well-defined task, test first, its own section gate run, an Evidence block | commits outside its task branch, approves, decides what the spec left open | filled (on standard today) |
| Inspector | standard; deep on the trust layer | inspection manager | a fresh-context review of each task PR against the spec and the evidence | edits code | filled |
| Gates & tools | script | operations manager | G1–G6, the ratchet, tripwires, provenance, track | uses AI | filled |

Each role has a **role card** in `kit/roles/<role>.md` with the same sections:
- Purpose, and the customer it serves
- Tier
- Reports to
- Owns
- Decides alone
- Escalates when
- Never
- Inputs and outputs
- Rules that bind it, with links to the existing rules: gates, evidence and review
- What "good" looks like

The card is the brief: a dispatcher hands an agent its card plus the task, not a paraphrase. Builder tier: a builder
works on the light tier when its task passes the "well-defined" check (Touches, acceptance criteria and a gate command
are all present). A task that fails its gate twice goes to the existing deep fix round (`planner-fix`), and the retro records it as
under-specified. A standard retry step before the deep round can come later. Trust-layer tasks build on deep from
round 1 (ledger rule 3).

### 2. Decision rights

| Decision | Who decides | Escalates to |
|---|---|---|
| Inside the approved design and reversible (a two-way door) | the station manager | — |
| Changes the design, goes over the story budget, or touches the trust layer | the board | the maintainer, if the board is split |
| Changes the goal or end state; on the reserved list; the board is split | the maintainer | — |
| A tripwire or a `guarded-task` | never a manager or the board: a hard stop for that task | the maintainer |
| A task PR into the integration branch | the merge-at-bar script, once gates at the head, a clean review at the head, Evidence and provenance hold; the inspection manager settles a disputed verdict | the board |
| The final story PR into main | the maintainer | — |
| Tightening a gate | the board, via the retro or the inspection | — |
| Loosening or retiring a gate | the board proposes it; it lands only in a story PR that the maintainer merges | the maintainer |

Every decision is written on the ticket: who decided, the question, the options weighed, the call, and why. An
escalation that reaches the maintainer carries context, what was considered, and up to 3 proposals with a
recommendation.

### 3. The processes (playbooks)

Each playbook has an `Owner:` line naming one role.

| Playbook | Owner | What it fixes |
|---|---|---|
| `goal.md` (new) | planner | Working backwards: draft the final PR's customer section first, then the brainstorm with trade-offs (architecture-deciding where it applies), the end state, the budget. Ends with the maintainer's approval. |
| `new-feature.md` (update) | planner | Spec as today, plus the epic issue, child task issues as sub-issues, waves, and the integration branch. |
| `organize.md` (new) | organizer | Order and waves across stories; what runs in parallel within the slice 3 limits; the scoreboard. |
| `next-task.md` (update) | build manager | Assign, build, inspect; task PR into the integration branch. |
| `escalate.md` (new) | any manager | The ladder, the board meeting (question, lenses, call or up to 3 options), the decision record. |
| `final-pr.md` (new) | organizer | The final PR template (below). |
| `retro.md` (new; folds in `docs/retro/board-brief.md`) | organizer | A wave retro (short) and a story retro (the full five-lens board); actions filed as issues; the retro gate. |
| `rule-to-gate.md` (new) | organizer | When a problem recurs, turn it into a scripted check with its incident, cost and value recorded. |
| `gate-inspection.md` (new) | organizer | Periodic. Keep, loosen, merge or retire each gate against its budget. |
| `parallel.md`, `refresh.md`, `setup.md`, `sync.md` | (owners assigned) | Updated for the new names and branch model. |

**The final PR** is written for the customer first:
1. What it does and for whom (the working-backwards draft, updated)
2. The goal and end state, each with its evidence
3. What changed, wave by wave, with links to the task PRs
4. Decisions taken along the way, with links to the decision records
5. **Where to look:** the top 3 places that most deserve the maintainer's attention, and why
6. Risks and known limits (`shortcut:` lines)
7. `### Gates` and `### Review` blocks at the head
8. Cost and wall time

### 4. Memory and audit

- **One home per story.** The epic (or feature) issue lives in the target repo's tracker: its goal, end state, design
  link, a waves table and its child issues. Task issues are linked as sub-issues where the tracker supports it (GitHub
  sub-issues, Jira epics), and always also as text (`Part of #N · wave W · depends on #M`). Issues raised in the
  scratch copy or the sandbox link back to the home ticket.
- **Follow-ups.** One that fits the story's scope goes into a later wave, scheduled by the organizer. One outside the
  scope becomes a candidate on a list the planner brings to the next goal brainstorm. A new story never starts without
  the maintainer.
- **Audit.** Every merge, decision, escalation and retro action is a comment or a link on a ticket. `track.py --audit`
  keeps the board in sync, and the scoreboard reads from the tracker.

### 5. The charter

`kit/CHARTER.md` (new): one page every brief links to. It holds:
- the mission ("customer obsessed, goal driven")
- the principles table above, short form
- what the company owes its staff:
  - context in every brief
  - authority matching the role
  - blameless retros
  - credit for raising problems early
- what the staff owe the company:
  - the bar
  - evidence
  - honesty about failure

### 6. How the kit holds it and how drift is caught

- `kit/roles/README.md`: the roster and org chart, one table, the source of names.
- `kit/roles/*.md`: one card per role.
- `kit/playbooks/*.md`: one per process, each with an `Owner:` line.
- `kit/CHARTER.md`.
- `kit/docs/org-chart.html`: the picture, generated from or checked against the roster.
- **`kit/scripts/org_check.py`, run in G4.** It fails when:
  - a role in the roster has no card, or a card has no row in the roster;
  - a card lacks a required section;
  - a playbook lacks an `Owner:` naming a roster role;
  - a retired name is used outside its alias line;
  - in specter, the orchestrator's config or prompts name a role, or pin a model tier, that disagrees with its card.

### 7. Coherence refactor

The read-only inventory
([`2026-12-04-factory-operating-model-inventory.md`](2026-12-04-factory-operating-model-inventory.md), taken at
`42ea740`) found about 120 statements across the kit, the orchestrator, the specs, the root docs, the retro docs and the
pictures. The rule for this feature: every statement either matches the operating model, or says plainly
"today the code still does X (#issue)". A statement must never contradict the model silently. The main contradictions,
and how each is resolved:

| # | Contradiction (where) | Resolution | In this feature? |
|---|---|---|---|
| 1 | Every halt goes to the human (`halt.py`, `escalation.py` KINDS, `escalate.py`); only a listed maintainer may release an escalation (`resume.py`, v090 Decision 7) | Docs and cards describe the ladder. `escalation.KINDS` gains a documented rung per kind (manager, board, maintainer), with tripwire and `guarded-task` fixed at maintainer. Routing and release by rung happen in code later | docs: yes; code: next story |
| 2 | Task PRs target `main`, and the base must be main's tip (`publish.py:78`, `prepare.py:37-41`) | Integration branch per story. The bot's integration branch is `orch/<story>/integration` (a sibling of `orch/<story>/task-<n>`, because git refuses a branch that is also a directory prefix), and it stays inside the `orch/**` ruleset. Hand work uses `story/<slug>/integration` and `story/<slug>/task-<n>` | docs: yes; code: next story |
| 3 | "The factory never merges", enforced by G6 o13, REQ-V090-06 and the kit Guardrails row "Agent credentials cannot approve or merge" | **A script merges task PRs into the integration branch, never an agent**: the kit's merge-at-bar script (#335) checks gates at the head, a clean review at the head and provenance, then merges with `--match-head-commit`. `orchestrator/` keeps its no-merge grep. The Guardrails row is scoped to the default branch. **This is a rule change, so it is on the maintainer's reserved list** (see "For the maintainer") | rule text: yes; script: #335 |
| 4 | Slice 3's queue keeps one ready bot PR on main's tip (v090 design O15/O19/O20, tasks 17-19) | The queue moves onto the integration branch. O19's lock becomes one per integration branch. The slice 3 tasks get amended before task 14 | spec amendment: next story |
| 5 | The reviewer is always deep (v090 Decision 13; both configs pin Opus); `review.py:66-70` halts when the single reviewer runner sits below the label's tier | The inspector runs on standard, and a second, deep inspector runner is used for trust-tier tasks. Until that code lands, the configs keep Opus for the reviewer and the card says so | card: yes; runner split: next story |
| 6 | The generator is standard tier (cards, adapter, `model-routing.md`, `next-task.md`, configs, README) | The builder is light by default. Trust-layer tasks stay on deep from round 1 (ledger rule 3). The fix rounds stay `builder, builder, planner-fix` (deep), and a standard retry step can come later. The configs move the builder to Haiku | yes |
| 7 | The fix-round cap hands the task to the human (`generator.md`, `review-loop.md`, `pipeline.md`, `next-task.md`, REQ-V090-03) | Hand it to the build manager, who decides or calls the board. Until the seat exists in code, the controller session acts as build manager | docs: yes |
| 8 | Merge authority per PR (`ledger.md:135`, `spec-rules.md:32` "the maintainer decides, in PR review") | Superseded by the decision-rights table: the maintainer decides goals, the reserved list and board splits, and merges the final PR | yes |
| 9 | Trust-layer paths go to a human (`escalation.py:23-25`, `parallel.md:50`, `review-loop.md:202`) | Decided A (see "Trust-layer sign-off"): split unplanned trust-layer changes (a tripwire, a hard stop to the maintainer) from planned ones (in the approved design: built on deep by hand, never by the factory, inspected deep and adversarially, and named first in the final PR's "Where to look") | yes |
| 10 | Three name sets (planner/generator/reviewer; Architect/Builder/Inspector/Foreman; the retro lenses); "controller" in docs | One roster. `generator` becomes `builder`, `reviewer` becomes `inspector`, Architect becomes Planner, Foreman means "Gates & tools" (the scripted line) and the operations lens. "Controller" becomes "the session acting in an empty seat". Old names stay accepted as aliases for one release (orchestrator config keys, installed `.claude/agents/`) | yes |
| 11 | Evidence assumes one squash per PR on `merged_ref` (`tiers.py:37`, `sync.md:42`) | Final PRs merge `--no-ff` (already the profile's branching rule), so task commits survive. How evidence labels count a two-level merge is left to the builder, as a task with its own tests | yes, as a task |
| 12 | The retro board on Sonnet (`board-brief.md:10`) vs "the board is deep" | Two uses of the same lenses. A **decision meeting** runs on deep. **Retro analysis** runs on standard, and the organizer (deep) synthesises. Both are written in the board card | yes |

### 8. Scope and rollout

**This feature ("operating model in the kit") delivers:**
- the roster, the cards, the charter and the playbooks;
- `org_check.py` in G4;
- the renames, with aliases;
- the prose and picture refactor of every statement in the inventory;
- the config tier changes;
- the documented rung per escalation kind;
- the scoped Guardrails rule text.

**Next stories, in an order the organizer refines:**
1. merge-at-bar into the kit, with the integration-branch merge (#335)
2. integration-branch publishing, and the slice 3 amendment
3. escalation routing and release by rung
4. the inspector runner split
5. the retro gate (#330)
6. the organizer (#331)
7. the on-demand board
8. sub-issue tracking in `track.py` (#339)
9. gate inspection

**Rollout:**
0. **Re-homing the scattered issues is not in this feature.** It is the organizer's first backlog item, done by the
   session acting as organizer right after this feature lands: put the 96 open specter issues under epics (close the
   stale ones, merge the duplicates), and link the scratch copy's and the sandbox's issues back to their home tickets. The sandbox
   issues stay open (the maintainer's rule of 2026-12-03). Writes go through REST.
1. **This feature runs the model on itself by hand.** It runs on `story/operating-model/integration`, its task PRs merge
   into it at the bar, and the final PR goes to Nikos.
2. **The first production run is R3 run 2 (#329), on today's code, under the documented roles.** It does not wait for
   next stories 1–3. The scratch copy is isolated, so bot PRs into its `main` are fine for a test. The playbooks carry
   a short "until the code lands" note, and the session fills the empty seats (it answers each halt as the right
   manager would) and logs every step-in. The builder runs on Haiku in this run as the cheap-labour experiment. That is
   low risk: the fix round 3 is deep, and trust-layer tasks halt as `guarded-task` and are delivered by hand on deep.
3. **The seats get built in the order of that log**, most-used first.

## Decided by the maintainer (2026-12-04)

- **Approved: this design, its calls and its rule changes. Trust-layer sign-off: A.** "A, approved. go ahead with the plan"

- The roster as drawn, "like a mini company", with an org chart.
- Builders outnumber inspectors. Tiers: cheap labour, better inspection, the best model for planning and decisions.
- The planner owns the trade-off analysis.
- The integration-branch merge model, and Nikos merges the final PR.
- The escalation thresholds in Decision rights.
- Design doc → approval → plan → build into the kit. Refactor the kit so nothing contradicts.

## Calls I made (check these)

- **The organizer runs the retro and the gate inspection.** There is no separate retro role, which keeps the roster
  small.
- **Managers are deep tier but called only at decision points, not on every step.**
- **3 builders to 1 inspector per feature**, set in config.
- **A wave retro is short; a story retro is the full five-lens board.** Lenses stay standard tier for analysis, and
  the organizer (deep) synthesises.
- **Loosening or retiring a gate lands only in a PR Nikos merges.**
- **New names:**
  - kit `generator` becomes `builder` and `reviewer` becomes `inspector`;
  - the display names Architect and Foreman become Planner and Operations manager;
  - the old names stay as aliases for one release.
- **Sub-issues as the native link, with text links as a fallback.**
- **This feature runs the integration branch on itself** (`story/operating-model/integration`).
- **A script, not an agent, merges task PRs into the integration branch.** The orchestrator keeps its no-merge guarantee.
- **Builder fallback:** trust-layer tasks build on deep from round 1 (ledger rule 3). The fix rounds stay `builder, builder, planner-fix`.

## Trust-layer sign-off (decided 2026-12-04: A)

**When does Nikos sign off a trust-layer change?** He picked A.

**The question:** Today each trust-layer PR goes to him one by one (ledger line 135).
The final-PR model would move his sign-off to the end of the story.

| | A: split by planned vs unplanned (recommended) | B: every trust-layer task PR waits for him, as today |
|---|---|---|
| Unplanned (a tripwire: a guarded path changed that no task planned) | hard stop for that task, to Nikos at once | same |
| Planned (the approved design names the trust-layer change) | built on deep by hand (never by the factory), inspected deep and adversarially, recorded by the board, merged into the integration branch at the bar; the final PR lists it first under "Where to look" | waits for Nikos's merge, one PR at a time |
| His touches | the final PR, plus tripwires | one per trust-layer task, plus the final PR |
| Guarantee | no trust-layer change reaches main without his merge; an unplanned one stops at once | the same, earlier and per change |

## For the maintainer: rule changes in this design

These touch rules, so they are on Nikos's reserved list, and approving this doc approves them:

1. The kit Guardrails row "Agent credentials cannot approve or merge" becomes "... into the default branch". A script (never
   an agent) may merge a task PR into a story's integration branch once the bar holds.
2. `docs/retro/ledger.md` line 135 (the per-PR merge authority of 2026-11-30) and `spec-rules.md` §4 are replaced by
   the decision-rights table.
3. `org_check.py` becomes part of G4, and the AGENTS.md G4 row is updated to say so.
4. `.specs/steering/autonomy.md`: `Human: required` (the kit and trust tiers) is evaluated on the final story PR, not
   on each task PR into the integration branch (trust-layer sign-off per decision A).
5. Working rule 5 (rebase stacked PRs onto main) applies to the integration branch. Rule 6 (Gates block and provenance
   before merge) applies at both merge levels.

## Settled after the builder check (my calls)

- **Agent-facing text goes through `/writing-for-agents` in one batch.** That covers the role cards, the adapter
  agents, the orchestrator prompts, `SKILL.md` and the AGENTS.md G4 row. The plan groups them into one task, and Nikos
  runs `/writing-for-agents` on it once, mid-story: one extra touch, planned in advance.
- **What an installed project gets:** all role cards, the charter, the playbooks and the org chart page; Claude
  sub-agents for the seats a single session uses (planner, builder, inspector); and `org_check.py` as a kit script that
  checks roster ↔ cards ↔ playbooks anywhere. The orchestrator-config part runs only where a config exists.
- **Release:** the final PR does not release. Nikos decides the release after the merge. The old-name aliases are
  removed in the release after the one that ships this, and that removal is filed as an issue.

## Left to the builder

- The exact layout of the role-card sections and the wording of the playbooks, within the section list above.
- The `org_check.py` implementation and how it reads the orchestrator config.
- How `kit/docs/org-chart.html` is kept in sync: generated, or checked against the roster.
- The installer's handling of renamed adapter agents.
