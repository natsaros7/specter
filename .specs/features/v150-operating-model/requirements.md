# v150 Operating model in the kit — Requirements

Status: Done 2026-12-04 (story PR #359 to main)
Tracker: #343 (the north star; design approved 2026-12-04). Design:
[`docs/superpowers/specs/2026-12-04-factory-operating-model-design.md`](../../../docs/superpowers/specs/2026-12-04-factory-operating-model-design.md),
inventory of conflicting statements:
[`2026-12-04-factory-operating-model-inventory.md`](../../../docs/superpowers/specs/2026-12-04-factory-operating-model-inventory.md).
Story branch `story/operating-model/integration`: task PRs merge into it at the bar, and the maintainer merges the final
PR to `main`. Size L: 13 tasks.

## Why

Verified on `main` 2026-12-04 (`42ea740`):

- **Every halt goes to the human.** `orchestrator/halt.py` ("code 1 escalates to a human") and all 11
  `orchestrator/escalation.py` `KINDS` give one action to a human, so the line stops for each problem. The approved
  model puts a station manager and a board in front of the maintainer (design §2).
- **Three name sets for the same people.** The kit roles are `planner`, `generator` and `reviewer`
  (`kit/roles/README.md`); the board shows Architect, Builder, Inspector and Foreman (`orchestrator/board_view.py`
  `AGENT`); the retro lenses are architect, builder, inspector, foreman and maintainer (`docs/retro/board-brief.md`).
  Nothing fails when they drift.
- **The kit contradicts the approved model in about 120 places** (the inventory). The main ones:
  - the generator is standard tier;
  - the fix-round cap hands the task to the human;
  - "agent credentials cannot approve or merge" applies to every branch;
  - the per-PR merge authority of 2026-11-30 (`docs/retro/ledger.md`);
  - "the maintainer decides, in PR review" (`.specs/steering/spec-rules.md`).
- **No role, process or seat beyond three exists in writing.** There is no organizer, no station manager, no on-demand
  board, no charter and no org chart. The retro, the rule-to-gate step and gate inspection have no playbook, so they
  rely on memory.

## User story

As specter's maintainer, I want the factory's company structure written into the kit as role cards, playbooks, a
charter and an org chart, every existing statement made consistent with it, and a check that fails when drift comes
back, so that the factory keeps to the setup we agreed and I am touched only at the goal, real trade-offs and the final
merge.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V150-01] | `kit/roles/README.md` SHALL hold the roster: one table (Role, Card, Tier, Also runs on, Reports to, Owns, Never, Seat today) with the ten roles of design §1, and an Aliases table (Old name, New name, Pattern). Every roster role SHALL have a card `kit/roles/<card>.md` with the sections Purpose, Tier, Reports to, Owns, Decides alone, Escalates when, Never, Inputs and outputs, Rules that bind, What good looks like. `kit/CHARTER.md` SHALL hold the mission, the principles and the mutual obligations of design §5. `kit/docs/org-chart.html` SHALL show every roster role. | `python3 kit/scripts/org_check.py` exits 0 on the repo (after task 2); the review checks each card against design §1 and §2. |
| [REQ-V150-02] | `kit/scripts/org_check.py` SHALL exit 1 and print one `org: <file>[:<line>]: <finding>` line per finding when: a roster role has no card, or a card has no roster row and is not a retired name in the Aliases table; a card lacks a required section; a playbook in `kit/playbooks/` has no `Owner:` line naming a roster role (an alias gets "use <new name>"); a scanned file matches an alias Pattern outside the Aliases table; `kit/docs/org-chart.html` lacks a roster role's name; with `--config <json>`, a `runners` key maps (directly or by alias) to no roster role, or its model's tier (opus deep, sonnet standard, haiku light) is outside the card's Tier and Also runs on. It SHALL exit 0 with `org: ok (<n> roles, <m> playbooks)` otherwise, and 2 on bad input. G4 SHALL run it, with `--config` for both orchestrator config examples. | G3 section `org`: one fixture tree per finding (red on the base, since the script does not exist), a clean tree prints `org: ok`; "a fresh reviewer" in a scanned file is not a finding; an `Owner: controller` playbook prints "use organizer". G4 green with the check wired in. |
| [REQ-V150-03] | `kit/playbooks/` SHALL hold `goal.md`, `organize.md`, `escalate.md`, `final-pr.md`, `retro.md`, `rule-to-gate.md` and `gate-inspection.md`, each with an `Owner:` line and the content design §3 assigns to it. The existing six playbooks SHALL carry an `Owner:` line, the roster names, the integration-branch model, and a short "until the code lands" note where the orchestrator does not yet do what they describe. | `org_check.py` passes (every playbook owned); the review checks each playbook against design §3, and `final-pr.md` against the eight-part template. |
| [REQ-V150-04] | The orchestrator SHALL accept the runner keys `builder` and `inspector`. It SHALL keep accepting `generator` and `reviewer` as aliases, printing `config: warning: runners.<old> is a retired name: use runners.<new>`, and SHALL refuse (exit 2) a config that sets both a name and its alias. A dispatch SHALL brief from `.specs/kit/roles/builder.md` and `inspector.md`, falling back to the retired card when the base has only that one. The prompts SHALL be `prompts/builder.md` and `prompts/inspector.md`. The board SHALL show Planner, Builder, Inspector and "Gates & tools". Both config examples SHALL use the new keys, with the builder on `claude-haiku-5-5` (probed live first). | G6: a new config case (new keys run; old keys run with the warning; both keys exit 2); the o4 render case reads `builder.md`, and with only `generator.md` at the base it falls back to it; the board cases show "Planner fix" and "Gates & tools". `routing-check --live` output for `claude-haiku-5-5` is on the task's issue. |
| [REQ-V150-05] | The installer SHALL install the ten cards, `CHARTER.md` and the playbooks, and the Claude sub-agents `planner`, `builder` and `inspector`. On upgrade it SHALL remove an installed `generator.md` or `reviewer.md` (role card or sub-agent) that matches its MANIFEST hash, and keep a modified one with `install: kept <path>: edited since install; the role is now <new>`. Uninstall SHALL remove every file it installed. | G3 `install`, `upgrade` and `uninstall` sections: a fresh install lists the new files; an upgrade from a tree with unmodified old agents removes them; one with an edited `generator.md` keeps it and prints the warning; uninstall leaves no kit file behind. |
| [REQ-V150-06] | Every `escalation.KINDS` entry SHALL name its rung: build manager, inspection manager, operations manager, board or maintainer. `tripwire` and `guarded-task` SHALL be maintainer. The brief SHALL print `Rung: <rung>`, and for a rung other than maintainer add "(until the seat exists: the session acting in it)". | G6: a case asserts every kind has a rung, from that set, with `tripwire` and `guarded-task` at maintainer; the o7 brief shows `Rung: build manager` for `gates` and `Rung: maintainer` for `guarded-task`. |
| [REQ-V150-07] | Every statement the inventory lists SHALL match the operating model or say "today the code still <does X> (#<issue>)". The approved rule texts SHALL read as follows. The kit Guardrails row: agent credentials cannot approve or merge into the default branch; a script may merge a task PR into a story's integration branch at the bar. `.specs/steering/autonomy.md`: `Human: required` is evaluated on the final story PR. `spec-rules.md` §4: points at the decision rights. `docs/retro/ledger.md`: line 135 superseded; rules 5 and 6 apply at both merge levels. `project-profile.md`: names the integration branch. | `org_check.py` passes; the final review walks the inventory's ten main contradictions and every UPDATE/CONTRADICTS row of the files the task touched. |
| [REQ-V150-08] | The pictures and the deck source SHALL show the roster names and tiers: `docs/img/factory-line.svg` (regenerated by `docs/design/docs_diagrams.py`), `docs/overview/factory-cast.svg`, `factory-flow.svg`, `factory.html`, `factory-appendix.html`, `deck/slides.md`, and the UI briefs. The deck's HTML and PDF are rebuilt at the next release (the release rule). | `python3 docs/design/docs_diagrams.py` regenerates `factory-line.svg` with no diff; `org_check.py` passes over them. |
| [REQ-V150-09] | The maintainer SHALL run `/writing-for-agents` once over the agent-facing text: the role cards, the Claude sub-agents, the orchestrator prompts, `kit/skill/spec-first/SKILL.md` and the AGENTS.md G4 row. | A commit on the story branch records the pass; the AGENTS.md G4 row names the org check. |
| [REQ-V150-10] | The final story PR SHALL follow `kit/playbooks/final-pr.md`. The next stories of design §8 SHALL be filed as sub-issues of #343, each on the board. | The PR body has the eight parts; `track.py --audit` reports 0 mismatches. |
| [REQ-V150-11] | Behaviour outside these changes is unchanged. | G1 to G4 and G6 green; existing cases pass unedited except where a task names the case. |

## Out of scope

- The seats in code: escalation routing and release by rung, the organizer (#331), the on-demand board,
  integration-branch publishing with the slice 3 amendment, the inspector runner split, the retro gate (#330),
  merge-at-bar in the kit (#335), sub-issues in `track.py` (#339) and gate inspection. These are the next stories,
  filed in task 13.
- Re-homing the scattered open issues (design §8, rollout step 0): the organizer's first backlog item.
- Removing the old-name aliases: the release after the one that ships this.
- Rebuilding the deck's HTML and PDF: the next release.
