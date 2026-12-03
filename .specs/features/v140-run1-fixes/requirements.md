# v140 R3 run 1 fixes — Requirements

Status: In progress
Tracker: #299 (R3; run 1 report `docs/evals/2026-12-03-specter-r3-run1.md`, "Findings" and "What to fix next"), #307. Task issues: #311 to #315.
Branch `spec/v140-run1-fixes`. Size M: five single-PR tasks, all in `orchestrator/*`, all delivered by hand.

## Why

Verified on `main` 2026-12-03 (`4efc8e5`):

- **The builder edits `.specs/spec-kit.json` when hygiene goes red (finding 1).** In v110 task 8 it set five
  `long_lines` counts, three of them raises (`tests/lib.sh` 3 -> 6, `tests/sections/citations.sh` 7 -> 8,
  `tests/sections/lint.sh` 28 -> 29), and the run escalated. Two causes in the code:
  `orchestrator/prompts/generator.md` bans every `spec-kit.json` edit, while `kit/scripts/hygiene.py` FAILs a lowered
  count with "lower its pin" (counts are exact both ways), a pin a file no longer needs with "drop its pin", and a stale
  `functions` entry with "take it off"; `orchestrator/ratchet.py#check` accepts each of those tightenings (D7, #303). So
  a refactor that removes a long line can only pass by breaking the prompt rule. And the
  prompt never says what the counts are: the builder only meets them in a red hygiene run, after it has changed the files.
- **The escalation does not say why the ratchet refused (finding 2).** `orchestrator/build.py#trust_check` halts with
  `trust path touched: .specs/spec-kit.json`; the verdict goes to the journal's `ratchet` event only
  (`orchestrator/build.py#ratchet_ok`). Mirror issue #6 read "No command output for this reason". And
  `orchestrator/ratchet.py#check` returns at the first raise, so the verdict named one of the three.
- **The generator never runs in the configured `bypassPermissions` (#307, finding 3).** In run 1 every generator
  dispatch reported `permissionMode: default` in its stream-json `init` event; the reviewer runner, configured with
  `acceptEdits`, ran in `acceptEdits`. The operator's account carries managed settings that disable bypass mode
  (`permissions.disableBypassPermissionsMode`, a documented Claude Code managed setting), and a box authenticates with
  the same account (`CLAUDE_CODE_OAUTH_TOKEN`), so the CLI falls back to `default`. `orchestrator/README.md` "Container
  runtime" step 5 still says "The trial shows which one works". What stays open: why `Edit` was refused twice on an edit
  holding a non-ASCII path in `default` mode with `Edit` in `--allowedTools` (a managed `ask` rule or hook, or a CLI
  check). Nothing in the repo can show it; a live probe can.
- **A guarded task gets the surprise text (finding 5).** v130 task 4 declared `orchestrator/*` paths in its own
  `- **Touches:**` and escalated with `escalation.py` `KINDS["tripwire"]`: "do not rerun until you know who put the path
  named in the reason there". The actionable text is "deliver it by hand".
- **PR text (findings 4, 6, 7).** `orchestrator/assemble.py#what_and_why` quotes `problem()` of the feature's
  requirements.md, so both run 1 PRs opened with the same paragraph about the orchestrator's preconditions.
  `orchestrator/assemble.py#Assemble.pr` labels the reviewer with the model family's tier (`claude-opus-5-5 (deep)`) on a
  docs-tier PR whose tier asks for `standard`. The reviewer flagged `done-3.md` as outside the task's Touches, but every
  task's pass list is committed by the Foreman in round 0 (`orchestrator/passlist.py`).

## User story

As specter's maintainer, I want run 1's misses fixed in the factory before run 2, so that v110 task 8 can deliver, every
escalation tells a human what to do from the issue alone, and the config says what really runs.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V140-01] | The generator and planner prompts SHALL carry the base's exact hygiene counts (`long_lines`, `pins`) for every path the task's Touches names, and a `spec-kit.json` rule that allows only the tightenings hygiene asks for, each of which the ratchet accepts: a lowering to the new exact value, or a removal hygiene asks for ("drop its pin", "take it off"); never a raise, an add or any other edit. | A G6 o4 case: a fixture whose task declares `a.sh` (base `long_lines` 3) renders `generator-0.prompt.md` with the line ``- `a.sh`: 3 lines over 160 characters``, "lower a count or pin" and "drop its pin"; a fixture with settings and no Touches renders the no-Touches line, one without settings "No hygiene settings at the base." Red on the base. |
| [REQ-V140-02] | A refused `spec-kit.json` edit SHALL halt with the ratchet's verdict in the reason, and the verdict SHALL name every raised or added `long_lines` entry. | G6 o20: the `raised` case's escalation.md reason holds `ratchet: pin raised: old.py 500 -> 501`; a direct `ratchet.check` call with two raised counts names both. The posted text carries the same reason. |
| [REQ-V140-03] | The container example config SHALL ask for the permission mode the box really runs in, the README SHALL say why, and each dispatch SHALL journal the mode the CLI reports and warn when it differs from the one asked for (`--permission-mode X` or `=X`), never when the stream reports none. | A live probe (`tests/live/box/permissions.sh`) recorded on the task's issue; G6 o6: `config.container.example.json` holds no `bypassPermissions`; G6 o10: a fake stream whose `init` says `default` under a cmd asking `acceptEdits` journals a `warning` naming both, the `=X` form too; a stream with no mode writes none, and o14 passes unedited. |
| [REQ-V140-04] | When every guarded path a trust halt names is declared exactly in the task's own Touches, and neither `.specs/spec-kit.json` nor the pass list is among them, the escalation SHALL say the task edits the factory's own code and is delivered by hand; any other trust halt keeps today's text. | G6 o7: a task declaring `orchestrator/x` that edits it escalates with "deliver it by hand" in "Do this"; an undeclared guarded edit keeps "do not rerun until you know who put the path". G6 o20: a refused `spec-kit.json` raise in a task that declares that file stays a tripwire with the ratchet verdict. o9, its containment check widened to any `TRIP`-category kind, green. |
| [REQ-V140-05] | The PR's What and why SHALL quote the task's own requirement rows; the Review block SHALL name the tier's reviewer when it differs from the model's; the reviewer prompt SHALL exempt the pass list from scope findings. | G6 o19: a fixture whose Why differs from its task's REQ row shows the row's text, not the Why; o19 a to g pass unedited. G6 o5: a docs-tier PR reads `(deep; tier asks standard)`. `prompts/reviewer.md` names `done-<n>.md` as the Foreman's. |
| [REQ-V140-06] | Behaviour outside these changes is unchanged. | G1, G4 and G6 green; existing G6 cases pass unedited except where a task names the case. |

## Out of scope

- #304, the ratchet follow-ups from the #303 review (I2, I3, N1, N2, o20 speed). Task 2 touches `ratchet.py` and o20,
  so the two may need a rebase; neither depends on the other.
- A precheck that refuses a task whose Touches names a guarded path before any dispatch (design.md, task 4 Trade-offs).
- The run report's evidence follow-up (board screenshots) and human minutes per PR: run work, not factory code.

## Open decisions

- DECISION (maintainer, settled at this spec's PR review): task 1's `spec-kit.json` rule. (a) Recommended: the prompt
  allows the tightenings hygiene asks for (a lowering to the new exact value; a removal on "drop its pin" or "take it
  off"), all of which the ratchet already accepts, and bans every other edit. (b) Strict: the
  prompt keeps the blanket ban; a count that must drop ends in a `## Proposed fix` and an escalation. design.md "Task 1"
  holds the trade-off table; the tasks are written for (a), and (b) changes one prompt bullet. Under (b) a pin that
  must be dropped also ends in a `## Proposed fix`.
- DECISION (maintainer, settled at this spec's PR review): task 3's mode. Recommended: `acceptEdits` with `Bash` in
  `--allowedTools` for the box generator and planner, the README's documented fallback, unless the probe shows it also
  refuses the non-ASCII edit (then the issue records it and the mode stays `acceptEdits`, the best the policy allows).
