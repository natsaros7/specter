<!-- Read-only inventory taken 2026-12-04 at main 42ea740, for the coherence refactor of #343. -->

# Inventory: roles, tiers, merge flow, escalation and retro across specter, checked against the new company model

I changed nothing. I read every file listed in the request. I left these out as history: docs/evals/, docs/reviews/, docs/retro/sprint-*/, CHANGELOG.md, docs/superpowers/ and the specs of finished features (v110 and v120 are noted where they set a precedent). `docs/design/factory-operating-model.html` is untracked. It is the source of the new model and it agrees with your roster.

## 1. Role names and definitions

| path:line | Quote / paraphrase | Verdict | Reason |
|---|---|---|---|
| kit/roles/README.md:1,6-10 | "Roles: planner, generator, reviewer"; a table with tier, does, never does | UPDATE | Three roles, while the new roster has 9 seats. It is still the kit-level split for any agent |
| kit/roles/planner.md:5-9 | plans, diagnoses, runs setup/refresh/new-feature, "escalations: when a generator's gate failed twice" | UPDATE | Escalations now go to the managers and the board. The planner keeps the goal brainstorm, design and epic |
| kit/roles/generator.md:5-10 | implements one task; "Never commit. A human (or the lead session) commits after review" | UPDATE | It becomes the Builder. Commits and merges now land on the integration branch |
| kit/roles/reviewer.md:8-22 | fresh context, base rules, verdict table | KEEP | This is the Inspector's brief |
| kit/adapters/claude/agents/{planner,generator,reviewer}.md:2-3 | `name: planner/generator/reviewer`; descriptions | UPDATE | Sub-agent names and descriptions. reviewer.md:3 says "Security-sensitive diffs go to planner" (new model: a deep Inspector) |
| kit/adapters/cursor/spec-first.mdc:1-4 | front matter only | KEEP | No roles in it |
| kit/AGENT_RULES.md | no role names | KEEP | — |
| kit/skill/spec-first/SKILL.md:24-25 | "planner for setup, refresh and specs; generator for tasks; reviewer for diffs" | UPDATE | Role names |
| kit/docs/model-routing.md:36-39 | Claude Code wiring: `planner` (deep), `generator` (standard), `reviewer` | UPDATE | Names and tiers |
| kit/docs/pipeline.md:19-21 | stages done by planner / generator / reviewer | UPDATE | Names |
| kit/scripts/install.py:12,14,471-484,614-618 | copies `roles/` and every `kit/adapters/claude/agents/*.md` into `.claude/agents/`; uninstall removes them | UPDATE | Any rename or new agent file changes what gets installed and the MANIFEST |
| install.sh:2-10 | passes through to install.py | KEEP | — |
| orchestrator/specter_run.py:72-75 | runners must be exactly `planner`,`generator`,`reviewer`; reviewer model ≠ generator model | UPDATE | Config schema. New seats (organizer, board, managers) would trigger the unknown-key warning |
| orchestrator/dispatch.py:32,57 | `ROUNDS = (generator, generator, planner-fix)`; brief = `.specs/kit/roles/{role}.md` at base | UPDATE | Role keys are tied to kit file names |
| orchestrator/board_view.py:13 | `AGENT = {"planner": "Architect", "generator": "Builder", "reviewer": "Inspector", None: "Foreman"}` | UPDATE | Display names. "Architect" and "Foreman" are not in the new roster |
| orchestrator/board_model.py:12-16 | `ROLE_OF`, `LABEL "fix": "Architect fix"`, `FIX_ROLE {2: "planner"}` | UPDATE | Display names; o6 pins these against task.ROUNDS |
| orchestrator/passlist.py:14 | the pass list is dispatched as `reviewer` | KEEP | The Inspector writes the pass list |
| orchestrator/assemble.py:97 | `implementer:` is always `runners['generator']['model']` | UPDATE | It is wrong when the round-2 fix was the planner's. A new tier map makes this matter |
| orchestrator/{escalation.py:1,egress.py:24,gatebox.py:2,23,134,scan.py:1,task.py:45,review.py:77,build.py:17,specter_run.py:161} | "the Foreman …" in docstrings and comments | UPDATE | "Foreman" means the scripted line. In the new model scripts are "Gates & tools", and the "foreman" retro lens maps to Operations |
| orchestrator/prompts/generator.md:22-23, planner-fix.md:22-23 | "change nothing else in that file: the Foreman halts the run on it" | UPDATE | Name |
| orchestrator/prompts/reviewer.md:21-22 | "The pass list … is the Foreman's, committed in round 0" | UPDATE | Name |
| orchestrator/prompts/planner-fix.md:5 | "The generator's gate failed twice. You diagnose and fix" | UPDATE | Role name |
| orchestrator/README.md:5-6,16-17,25,84,86 | "planner, generator and reviewer agents"; "(Architect = planner, Builder = generator, Inspector = reviewer, Foreman = …)" | UPDATE | Names |
| orchestrator/board.py:55-66,93 | demo journals use the generator/reviewer roles | UPDATE | Demo data |
| README.md:79-80 | "Each task runs as a planner → generator → reviewer loop" | UPDATE | Roster |
| PHILOSOPHY.md:58-61 | "One task, one gate, one fresh reviewer" | KEEP | Generic |
| GO.md / AGENTS.md / CLAUDE.md | no role definitions; AGENTS.md:7-9 points sessions at the ledger's Working rules | KEEP | — |
| docs/reference.md:41-56 | "The helpers: three roles" table, same as kit/roles | UPDATE | Mirrors kit/roles |
| docs/how-it-works.md:7 | "the Foreman, Architect, Builder and Inspector" | UPDATE | Display names |
| docs/overview/factory-cast.svg:1,43-58,112-125 | maintainer lane, "Foreman (orchestrator)", "Architect (planner) Opus", "Builder (generator) Sonnet", "Inspector (reviewer) Opus" | UPDATE | The cast picture |
| docs/overview/factory-flow.svg:1,41-94 | Foreman / Inspector / Builder / Architect lanes | UPDATE | Same |
| docs/overview/factory.html:12 (one long line) | "three AI agents (the Architect, the Builder and the Inspector)"; "Display names … land in the docs with #91" | UPDATE | Same |
| docs/overview/factory-appendix.html:12 | "Builder, Builder again, then Architect, then escalate" | UPDATE | Same |
| docs/design/docs_diagrams.py:113-123,166,226-250 | generates factory-line.svg: planner/generator/reviewer, "a person merges" | UPDATE | Regenerate docs/img/factory-line.svg |
| docs/overview/deck/slides.md:67 | "`roles/` planner (deep), generator (standard), reviewer" | UPDATE | Rebuild specter-overview.html/pdf from it |
| docs/ui/SPECTER_UI_BRIEF.md:12,34-39; docs/design/factory-v2/SPECTER_UI_BRIEF.md:36-38,283-284,365; factory-v2/*.dc.html | role enum, display names, "Controller (a Claude session …) exists by convention, not in code" | UPDATE | UI briefs and mocks. Left on purpose: design-time mocks, not product docs (v150 review) |
| docs/guardrails.md:69 | "The controller re-runs the gates at the PR head after any subagent returns" (policy only) | UPDATE | "Controller" is not a seat in the new roster |
| docs/retro/board-brief.md:3 | "The facilitator (the controller session) runs the board" | UPDATE | The new model gives this to the Organizer |
| docs/retro/board-brief.md:15-21 | lenses architect / builder / inspector / foreman / maintainer | UPDATE | Lens names should map to the new seats |
| docs/retro/ledger.md:3-5,28,49 | the agent writes entries and the maintainer reads; "agent the controller dispatches"; "re-run by the controller" | UPDATE | Controller → Organizer or a manager |
| kit/scripts/provenance.py:44-45 | shortcut comment: "a commit status the controller posts" | UPDATE | Wording only |
| kit/scripts/track.py:35 | label `status: waiting on maintainer` | UPDATE | Under the ladder, waiting can be on a manager or the board |
| tests/sections/install.sh:20,27-28; uninstall.sh:7,12,20,33,37,67,73; orchestrator/tests/sections/board.sh:24,97,114 | assert `.claude/agents/{planner,reviewer,generator}.md`, "Builder (generator)", "Architect node" | UPDATE | These break on any rename |

## 2. Model tiers per role

| path:line | Quote / paraphrase | Verdict | Reason |
|---|---|---|---|
| kit/roles/README.md:8-10 | planner deep; generator standard; reviewer standard, deep for security | CONTRADICTS | Builders are light now |
| kit/roles/generator.md:3 | "Tier: standard (mid-tier model)" | CONTRADICTS | Builders are light (Haiku) |
| kit/roles/planner.md:3 | deep | KEEP | — |
| kit/roles/reviewer.md:3-6 | the tier comes from `tiers.py`; with no profile, deep if security, else standard | KEEP | Matches "standard, deep on trust" |
| kit/adapters/claude/agents/generator.md:4-5 | `model: claude-sonnet-5-5`, `effort: medium` | CONTRADICTS | Should pin Haiku |
| kit/adapters/claude/agents/reviewer.md:5-6 | Sonnet, effort high | KEEP | Standard Inspector. There is no deep-Inspector agent yet |
| kit/adapters/claude/agents/planner.md:4-5 | Opus, high | KEEP | — |
| kit/docs/model-routing.md:11-13 | light = "extraction, formatting"; standard = "implementation against a clear spec"; deep = "… escalations" | CONTRADICTS | Implementation moves to light |
| kit/docs/model-routing.md:21 | "Generate: one task … standard" | CONTRADICTS | Should be light |
| kit/docs/model-routing.md:22 | review at the tier `tiers.py` gives | KEEP | — |
| kit/playbooks/next-task.md:3 | "a mid-tier model is enough when the spec is clear" | CONTRADICTS | Should be light |
| kit/playbooks/refresh.md:3; GO.md:19 | strongest model for refresh and setup | KEEP | Planner work |
| docs/reference.md:46-50,55 | same tier table; "map deep and standard to two profiles" | CONTRADICTS | Needs three tiers |
| orchestrator/config.example.json:34,47 / config.container.example.json:56,70 | generator `claude-sonnet-5-5` | CONTRADICTS | Builder should be Haiku |
| orchestrator/config.example.json:58,71 / config.container.example.json:79,92 | reviewer `claude-opus-5-5` | CONTRADICTS | Inspector is standard, deep only on trust |
| config.example.json:10,23 / config.container.example.json:33,47 | planner Opus | KEEP | — |
| orchestrator/review.py:66-70 | halts as `decision` when the reviewer runner's tier is below the label's | UPDATE | With one standard reviewer runner, every trust-tier task halts. It needs a deep-Inspector runner or a per-tier choice |
| orchestrator/dispatch.py:18-21 | `FAMILY_TIER {opus: deep, sonnet: standard, haiku: light}`; shortcut "add runners.<role>.tier" | KEEP | Haiku is already mapped |
| orchestrator/specter_run.py:74-75 | reviewer model must differ from generator model | KEEP | Haiku and Sonnet differ |
| orchestrator/board.py:93 | demo `{planner: opus, generator: sonnet, reviewer: opus}` | UPDATE | Demo |
| .specs/features/v090-orchestrator/design.md:335 | Decision 13: "The reviewer is a different Claude model … at the highest model and effort" | CONTRADICTS | Says the reviewer is always deep |
| README.md:26-27 | "pass list (Opus), a build (Sonnet …) … review (Opus)" | CONTRADICTS | Tiers |
| docs/how-it-works.md:20-23 | Pass list Opus; Build Sonnet ("last fix round … Opus"); Review Opus | CONTRADICTS | Tiers |
| docs/design/docs_diagrams.py:113-116; factory-cast.svg:113,119,125; factory-appendix.html:12 | "INSPECTOR · OPUS 5.5", "BUILDER · SONNET 5.5" | UPDATE | Pictures |
| docs/retro/ledger.md:45 | Rule 3: "Containment and trust-layer fixes are implemented on the deep tier from the first round" | UPDATE | Conflicts with light builders. The new model sends trust-layer work to the board |
| docs/retro/board-brief.md:10 | lens agents "standard tier, e.g. Sonnet" | CONTRADICTS | The Board is deep |
| .specs/steering/autonomy.md:9-11; kit/templates/steering/autonomy.md:16-20 | Reviewer column: standard / standard / deep (trust or critical) | KEEP | Matches the Inspector rule |
| docs/guardrails.md:109 | trust tier "needs a deep reviewer and a human" | KEEP | — |

## 3. Merge flow and PR rules

| path:line | Quote / paraphrase | Verdict | Reason |
|---|---|---|---|
| orchestrator/publish.py:76-78 | "shortcut: the PR base … are both `main`"; `gh pr create … --base main` | CONTRADICTS | Task PRs must target the integration branch |
| orchestrator/prepare.py:37-41 | with `--plan`, the sandbox HEAD must equal the platform's `refs/heads/main` | CONTRADICTS | Task bases should be the integration tip |
| orchestrator/prepare.py:49-53 | a ticked prerequisite whose PR is not merged refuses the run | KEEP | It works if "merged" means merged into the integration branch |
| orchestrator/task.py:43; publish.py:31 | branch `orch/<feature>/task-<n>` | KEEP | Note: `orch/<feature>` cannot also be a branch, because git refuses a ref that is a prefix directory. Name the integration branch `orch/<feature>/integration` or similar. The ruleset allows only `orch/**` (docs/guardrails.md:133) |
| orchestrator/resume.py:199-207 | prerequisite PR looked up by head; "a tick on main can only come from a maintainer (O9)" | UPDATE | Ticks land on the integration branch |
| orchestrator/platform_gh.py:3 | "No call here approves, merges, closes or deletes" | UPDATE | Applies if a manager or the bot merges task PRs into the integration branch |
| docs/guardrails.md:139; orchestrator/README.md:249-250 | o13 source grep: no merge or approve anywhere in `orchestrator/` | CONTRADICTS | Same condition. This is a G6 gate |
| docs/guardrails.md:30-33,132 | "never approves or merges"; bot cannot merge (ruleset O9, main) | UPDATE | Scope the rules to main and decide who merges the integration branch |
| kit/templates/steering/autonomy.md:35-36 | Guardrails: "Every PR needs an approval … a human gives it"; "Agent credentials cannot approve or merge" | CONTRADICTS | Agent merges into the integration branch break these rows unless they are scoped to the default branch |
| .specs/features/v090-orchestrator/requirements.md:114-116 | REQ-V090-06: "SHALL never merge, approve, enable auto-merge…" | CONTRADICTS | Same condition |
| …/requirements.md:83-86 | REQ-V090-04: "Each finished task SHALL produce one PR" with Gates, Risk tier, Review, Verification and Readiness blocks | KEEP | The PR base still has to change |
| …/design.md:332 | Decision 10 (O2): "one PR per task" | KEEP | Add the integration branch as the base |
| …/design.md:333; tasks.md:315 | Decision 11 (O3), task 19: one tick PR per batch | UPDATE | Its target branch |
| …/design.md:591,755-763 | Slice 3 "keeps main green between merges"; "The factory never merges … the maintainer does"; "at most one bot PR is ready … merged onto the current main tip" | CONTRADICTS | The queue moves to the integration branch, and main gets only the final PR |
| …/design.md:348,353,909,914; tasks.md:274 | O15 (e) and O20 (b): task-number merge order, one ready PR, the others drafts (task 18) | UPDATE | Re-base onto the integration branch |
| …/design.md:352,913 | O19: one lock per repository; `task --plan` refuses while another bot PR is open | UPDATE | Lock per integration branch? |
| …/design.md:354,915 | O21: "the controller adds one eval fixture spec" | UPDATE | Wording |
| kit/docs/review-loop.md:16-17 | mermaid: "Human check + commit"; `ready.py --auto-merge` | UPDATE | The human now checks once, at the final PR |
| kit/docs/review-loop.md:51-56,141-147 | Human value per PR; "At the merge, the human adds `Human-Findings: <n>`" | UPDATE | Per-task human checks become one final PR. Trailer semantics change |
| kit/docs/review-loop.md:114-131,166-191 | the blocks `### Behaviour`, `### Where to look`, `### Gates`, `### Risk tier`, `### Review` (`reviewed at:`, `rounds:`), `### Verification`, `### Readiness` | KEEP | Per task PR. The final PR needs its own rule |
| kit/docs/pipeline.md:22 | Merge: `provenance.py`, then "a human approval, or … none" | UPDATE | Two-level merge |
| kit/docs/pipeline.md:34 | "An edit to a guarded path. The human reviews and merges it" | UPDATE | Board decides, human merges at the final PR |
| kit/docs/pipeline.md:40-42,58-59 | block order; "nothing in it merges" | KEEP | — |
| kit/playbooks/parallel.md:29 | "Land each worker's commit on the feature branch with `git cherry-pick`" | KEEP | Already an integration-branch model |
| kit/playbooks/sync.md:32-42; docs/reference.md:223; kit/scripts/tiers.py:37 | evidence counts first-parent commits on `merged_ref`, assumes squash; a `--range` label is `spot` when its base is not the `merged_ref` tip | UPDATE | Task PRs onto the integration branch always read `spot`. A squashed final PR folds N tasks into one evidence row |
| kit/templates/github/specter-auto-merge.yml:18 | `branches: [main]` | KEEP | Kit users' default branch |
| .specs/steering/project-profile.md:11 | "short `feat/`/`fix/` branches merged `--no-ff` into `main`" | UPDATE | Add the integration branch |
| .specs/steering/autonomy.md:10-11 | kit and trust tiers: Human `required` | UPDATE | `ready.py` asks for a human on every task PR. Decide whether it is evaluated on the final PR only |
| docs/retro/ledger.md:12 | "Each PR carries an `### Evidence` block (#122)" | KEEP | — |
| docs/retro/ledger.md:47-48 | Rule 5: "Rebase a stacked PR onto main before merging its base" | UPDATE | Stacking onto the integration branch |
| docs/retro/ledger.md:49-52; docs/guardrails.md:97 | Rule 6: `### Gates` re-run "by the controller"; merge only after `provenance.py`, then `gh pr merge --match-head-commit` | UPDATE | Who runs it, and at which merge level |
| docs/retro/ledger.md:135 | decided 2026-11-30: "the controller merges orchestrator and board PRs when … The trust layer, kit scripts, rules, releases and settings stay with the maintainer" | CONTRADICTS | The current merge authority. Trust-layer decisions now go to the board, and the maintainer merges only the final PR |
| .specs/features/v110-quality/requirements.md:79,82; v120-box-egress/design.md:330 | D1/D4 and O6: the controller merges at the bar | KEEP | Precedent in finished features |
| README.md:28 | "A human merges, only a listed maintainer releases an escalation" | CONTRADICTS | One final PR, and the escalation ladder |
| README.md:124,165-166; docs/how-it-works.md:47 | orchestrator "never merges"; "A person reads the PR … and merges" | UPDATE | Two-level merge |
| docs/overview/factory-cast.svg:45 | maintainer "approves and merges required and spot PRs" | CONTRADICTS | One final PR |
| orchestrator/tests/sections/publish.sh:12 | asserts `p["base"]=="main"` | UPDATE | Test |

## 4. Escalation

| path:line | Quote / paraphrase | Verdict | Reason |
|---|---|---|---|
| orchestrator/halt.py:1,8 | "code 1 escalates to a human (worktrees kept as evidence)" | CONTRADICTS | Every halt goes to the human. The ladder needs manager and board rungs |
| orchestrator/escalation.py:7-8 | 6 categories: infra fault, decision needed, gates red after the cap, review blockers, trust or security tripwire, unexpected state | UPDATE | Add a rung per category |
| orchestrator/escalation.py:14-28 | `KINDS`, 11 kinds (infra, docker, preflight, gates, gate-limit, review, review-shape, tripwire, guarded-task, decision, unexpected), each with one action for the human. Halt uses: infra 31, decision 21, tripwire 16, review-shape 6 … | UPDATE | Needs a routing column (manager / board / maintainer) |
| orchestrator/escalation.py:23-25 | guarded-task: "the factory never delivers its own trust layer. Deliver it by hand … or move those paths into a task a human delivers" | CONTRADICTS | Trust-layer cases go to the board |
| orchestrator/escalation.py:26 | decision: "decide what the task or the sandbox needs (spec wording, a raised limit, another sandbox path)" | CONTRADICTS | A manager decides when it is inside the design and reversible. Over budget goes to the board |
| orchestrator/escalation.py:10-12,151-167 | the brief: `# Escalation`, What happened (category, round, dispatches, cost, reason), Do this (one fixed action), rerun text, Evidence (up to 15 error lines plus the last GATE FAILED), Proposed fix (gates category only, 30 lines, scanned), Paths, Gate outputs; post_text adds "First gate errors by round" (180-187) | UPDATE | It has no options (≤3), no recommendation, no rung and no decision record |
| orchestrator/escalate.py:15-40,64-73 | writes the journal, `escalation.md`, the label `specter:escalated` and a comment (or a bot issue); keeps the work dir; exit 1 | UPDATE | Escalation is label-only, for humans |
| orchestrator/task.py:80-81 | after round 2: `Halt(1, …, kind="gates"/"review")` | UPDATE | A Build manager decision point |
| orchestrator/dispatch.py:53-54; specter_run.py:109-111 | `max_dispatches` (≤7) reached → `decision` (since v280: `budget-build` / `budget-review`, at the build or inspection manager seat) | UPDATE | Over budget goes to the board |
| orchestrator/review.py:69-70 | reviewer under the label's tier → `decision` | UPDATE | An Inspection manager call |
| orchestrator/resume.py:1-4,99-102,171-175,191-192 | only a login in `platform.maintainers` may release an escalation (label removal, close plus delete) | CONTRADICTS | Managers and the board must be able to clear their own rungs |
| orchestrator/platform_gh.py:37-47; config.container.example.json:19-21 | `platform.maintainers` list | KEEP | Still needed for the reserved list |
| orchestrator/board_view.py:196,223-224 | "Waiting on you" | UPDATE | Show which rung it waits on |
| orchestrator/prompts/passlist.md:17 | "write an empty report: the run then stops for a human" | CONTRADICTS | Ladder |
| orchestrator/prompts/generator.md:39; planner-fix.md:42 | "add a `## Proposed fix` … the exact edit, for a human" | UPDATE | It goes to a manager or the board first |
| orchestrator/README.md:10,20-29,90,266-277,286 | exit 1 escalated; the escalation.md layout; labelled PR or issue; a maintainer clears it | UPDATE | Mirrors the code |
| kit/roles/generator.md:8 | "Two fix rounds per task, then stop and hand both outputs to the human" | CONTRADICTS | Ladder |
| kit/docs/model-routing.md:28-30 | "A failed deep round goes to the human with both outputs" | CONTRADICTS | Ladder |
| kit/docs/review-loop.md:18-19,42-48 | mermaid "Human, with both outputs"; "the task goes to the human … no agent retries it until the human acts"; "A disputed finding goes to the planner" | CONTRADICTS | Ladder |
| kit/docs/review-loop.md:220-221 | "Ask the human only what is theirs. Product, risk, client and budget calls … with the options and the recommended one" | KEEP | Already matches the maintainer rung |
| kit/docs/pipeline.md:13-14,25-36 | "When the human enters": fix-round cap, "if it stays disputed, it is the human's call", guarded path, demote | CONTRADICTS | Ladder |
| kit/playbooks/next-task.md:16-17 | "Two fix rounds per task, then stop and hand both outputs to the human" | CONTRADICTS | Ladder |
| kit/playbooks/parallel.md:37-38,50 | worktree kept "while a human still needs it"; trust-layer files: "an agent proposes the change, a human approves it" | UPDATE | Board, or the reserved list |
| PHILOSOPHY.md:61 | "after that, escalate" | KEEP | Generic |
| README.md:80,114 | "capped at two before a human decides"; stage 5 "humans approve specs and handle escalations" | CONTRADICTS | Ladder |
| docs/reference.md:58-59 | "two reds escalate to the planner" | UPDATE | Rung name |
| docs/how-it-works.md:27,48 | after two rounds the task escalates; "A maintainer … releases it by removing the label" | UPDATE | Ladder |
| .specs/features/v090-orchestrator/requirements.md:72-75 | REQ-V090-03: "escalate and no agent SHALL retry it until a human acts" | CONTRADICTS | Ladder |
| …/requirements.md:105 | REQ-V090-05: an interrupted run waits "until a human acts" | UPDATE | Ladder |
| …/requirements.md:120-124 | REQ-V090-06: a breach pause is lifted by a maintainer; "Deploy impact, a disputed finding, and a red tip SHALL each escalate" | CONTRADICTS | Name the rung for each |
| …/design.md:329 | Decision 7: "it clears only when a maintainer removes the label" | CONTRADICTS | Ladder |
| …/design.md:347,349 | O14, O16: a maintainer removes the evidence or tripwire record | UPDATE | Board or reserved list |
| .specs/features/v100-memory/requirements.md:238 | a scanner hit in an agent report "escalates to the maintainer" | UPDATE | Ladder |
| .specs/steering/spec-rules.md:32 | "Decision authority: The maintainer decides, in PR review" | CONTRADICTS | Manager or board decides inside the ladder |

## 5. Retro process, working rules and rule-to-gate

| path:line | Quote / paraphrase | Verdict | Reason |
|---|---|---|---|
| docs/retro/ledger.md:7-15 | cycle: Plan / Build / Review / Retro ("facilitator drafts … retro board of five agents, one lens each") / Check | UPDATE | The Organizer runs the retro at each wave's end. The board is deep |
| docs/retro/ledger.md:20-37 | entry recipe; actions get 3 homes (a `retro` issue, a check or tool, a working rule); "A lesson that repeats across two retros moves from a working rule to a check or tool" | KEEP | This is the rule-to-gate mechanism. It is still prose and nothing enforces it |
| docs/retro/ledger.md:39-40 | the factory files its own `learn:` issues (O4) | KEEP | — |
| docs/retro/ledger.md:43-69 | Rules: 1 smoke-test with fakes; 2 two UI captures; 3 trust fixes on deep from round 1; 4 work while waiting; 5 rebase stacked PRs onto main; 6 Gates block + provenance before merge; 7 run ends with an eval report; 8 maintainer sees a UI preview; 9 briefs ask for `### Retro notes`; 10 open the PR early; 11 only PASS/FAIL to the maintainer before review; 12 "known facts" block; 13 every maintainer idea gets an issue, and rules become code or a gate; 14 check a fix round's premise; 15 UI reading budget; 16 liveness check at landing; 17 retro draft before the board; 18 Colima only while needed | UPDATE (3,5,6); KEEP (rest) | Rules 8, 11 and 13 name the maintainer, which is still right for the human seat |
| docs/retro/ledger.md:293-294,298 | #330 retro gate (`retro.py --due`), retro notes unchecked, merge bar outside the repo | UPDATE | Not built: there is no `retro.py` in the repo, and `merge-at-bar.sh` lives in `~/.specter-run/` |
| orchestrator/prompts/generator.md:41-47 (and the other prompts) | reports end with `### Behaviour` only | UPDATE | No prompt asks for `### Retro notes`, so rule 9 is not enforced |
| docs/retro/ledger.md:342-348 | Sprint 4 carry: "The organizer and the intake (#331, #333) … on the deep tier" | KEEP | This restructure |
| docs/retro/board-brief.md:10,15-21,64-71 | five lenses on Sonnet; facilitating steps | CONTRADICTS (tier); UPDATE (lenses, facilitator) | — |
| docs/retro/lessons.md:3-9 | strongest layer first: scripted check, then checklist line, then this ledger | KEEP | Rule-to-gate for review findings |
| kit/docs/review-loop.md:199-203 | "Retro after a merge … the agent proposes the line and the check; a human approves them" | UPDATE | The Organizer or board approves, unless it is on the reserved list |
| orchestrator/ratchet.py:1-8 | the spec-kit.json ratchet (tighten only) | KEEP | An existing rule-to-gate example |

## 6. The 10 most important contradictions

1. **Every halt goes to the human.** `orchestrator/halt.py:8`, `escalation.py:14-28` (all 11 kinds) and `escalate.py:15-40`. No manager or board rung exists in the code.
2. **Only listed maintainers can release an escalation.** `resume.py:99-102,171-192`, design.md:329 (Decision 7), README.md:28.
3. **Every task PR targets `main` and the base must be main's tip.** `publish.py:78`, `prepare.py:37-41`, test `publish.sh:12`.
4. **The factory may never merge, and a gate checks that.** REQ-V090-06 (requirements.md:114), G6 o13 grep (guardrails.md:139), and the kit Guardrails row "Agent credentials cannot approve or merge" (kit/templates/steering/autonomy.md:36). This conflicts with agents merging task PRs into the integration branch.
5. **Slice 3's queue keeps one ready bot PR on the main tip.** design.md:591,755-763, O15/O20/O19 (348,353,352) and tasks 17-19.
6. **The reviewer is always deep.** Decision 13 (design.md:335) and the config examples pin the reviewer to Opus (config.example.json:58,71; config.container.example.json:79,92). The new model wants a standard Inspector that goes deep on trust, but `review.py:66-70` halts when a single reviewer runner is under the label's tier.
7. **The generator or builder is standard tier.** kit/roles/generator.md:3, adapters/claude/agents/generator.md:4, model-routing.md:12,21, next-task.md:3, both configs (Sonnet), README.md:26-27, how-it-works.md:21.
8. **The fix-round cap hands the task to the human.** generator.md:8, model-routing.md:29, review-loop.md:45-47, pipeline.md:25-31, next-task.md:17, REQ-V090-03 (requirements.md:74), README.md:80.
9. **The current merge authority.** ledger.md:135 keeps the trust layer, kit scripts and rules with the maintainer per PR, and spec-rules.md:32 says "The maintainer decides, in PR review". Both conflict with the board deciding trust and design questions and the maintainer merging one final PR.
10. **The trust-layer paths go to the human.** `escalation.py:23-25` (guarded-task: "deliver it by hand") and parallel.md:50 / review-loop.md:202 ("a human approves"). The new model sends trust-layer cases to the board. The board brief also puts lenses on Sonnet (board-brief.md:10), but the Board is deep.

Two technical points to settle in the design:
- **Integration branch name.** `orch/<feature>` cannot coexist with `orch/<feature>/task-<n>` in git. The bot ruleset only allows `orch/**`.
- **Evidence and labels.** `tiers.py` and `ready.py` evidence assumes one squash per PR on `merged_ref` (sync.md:42, tiers.py:37). Task PRs onto the integration branch will always label `spot`, and a squashed final PR merges N tasks into one evidence row.

## Files that would need to change

- **Kit:** kit/roles/README.md, kit/roles/planner.md, kit/roles/generator.md (and maybe new role briefs). kit/adapters/claude/agents/generator.md, planner.md, reviewer.md. kit/docs/model-routing.md, review-loop.md, pipeline.md. kit/playbooks/next-task.md, parallel.md, sync.md. kit/skill/spec-first/SKILL.md. kit/templates/steering/autonomy.md (Guardrails rows). kit/scripts/install.py, track.py, provenance.py (comment).
- **Orchestrator:** halt.py, escalation.py, escalate.py, resume.py, publish.py, prepare.py, task.py, dispatch.py, review.py, assemble.py, specter_run.py, board_model.py, board_view.py, board.py, platform_gh.py (docstring), plus Foreman comments in egress.py, gatebox.py, scan.py and build.py. prompts/generator.md, planner-fix.md, passlist.md, reviewer.md. config.example.json, config.container.example.json, orchestrator/README.md. tests/sections/publish.sh, board.sh, review.sh, config.sh and selftest o13 (merge grep).
- **Specs and steering:** .specs/features/v090-orchestrator/requirements.md (REQ-03, 05, 06), design.md (decisions 7, 11, 13, O14-O21, Slice 3), tasks.md (14-21). .specs/steering/spec-rules.md (§4), project-profile.md (Branching), autonomy.md (Human per tier, if final-PR-only).
- **Root docs:** README.md, docs/reference.md, docs/how-it-works.md, docs/guardrails.md.
- **Retro:** docs/retro/ledger.md (cycle, rules 3/5/6, the line 135 decision), docs/retro/board-brief.md.
- **Pictures and decks:** docs/design/docs_diagrams.py (then regenerate docs/img/factory-line.svg), docs/overview/factory-cast.svg, factory-flow.svg, factory.html, factory-appendix.html, deck/slides.md (then rebuild the html/pdf), docs/ui/SPECTER_UI_BRIEF.md, docs/design/factory-v2/SPECTER_UI_BRIEF.md and *.dc.html.
- **Tests:** tests/sections/install.sh and uninstall.sh, if agent files are renamed.
- **No change needed:** AGENTS.md, GO.md, CLAUDE.md, PHILOSOPHY.md, install.sh, kit/AGENT_RULES.md, kit/adapters/cursor/spec-first.mdc, docs/retro/lessons.md.
