# v160 R3 run 2 fixes — Requirements

Status: Done 2026-12-07 (story PR #402 to main; 8 task PRs merged at the bar; D1 (c), D2 (a))
Tracker: #329 (R3; run 2 report `docs/evals/2026-12-04-specter-r3-run2.md`, "Findings" and "What to fix next"), #395,
#307, #396, #397, #398, #399. Story branch `story/run2-fixes/integration`: task PRs merge into it at the bar, and the
maintainer merges the final PR to `main`. Size M: 8 tasks and the story PR, most in `orchestrator/*`, all delivered by hand.

## Why

Verified on `main` 2026-12-04 (`94ac80e`), against run 2's journals, stream files and kept work dirs:

- **Agents have no way to stop with `decision` (finding 1, #395).** `orchestrator/prompts/builder.md` and
  `planner-fix.md` say "record an open question in your report and stop", but nothing in the orchestrator reads a
  report for a stop: `orchestrator/build.py#build` commits whatever the round left and the line runs the gates, the fix rounds and,
  at the cap, `kind="gates"`. Every `kind="decision"` halt today comes from the orchestrator itself (`passlist.py`,
  `review.py`, `assemble.py`, `prepare.py`, `workspace.py`, `resume.py`). So in v100 3 the Builder raised the
  spec-vs-code conflict as an open question, kept going, and four dispatches (1.48 USD) ended in red gates. The change
  also dropped `kit/scripts/gates.py`'s exec bit (100755 to 100644), and no step flags a mode change.
- **The one place the agents explained the conflict was withheld (finding 12, #399).** `escalation.py#section` (named `proposal` on the base)
  withholds the whole `## Proposed fix` when `scan_text.py` flags any line. In the v100 3 escalation issue it flagged one line of twenty (the
  phrase "AI Agent" inside a quoted `grep` command), so the Planner's diagnosis never reached the issue.
  `review.py#screened` already masks flagged lines one by one (`MASK`, `MASK_MAX`).
- **`Edit` is refused on `.sh` files under `acceptEdits` (finding 9, #307).** In the stream files every denied `Edit`
  (task 1 builder-1: 7, task 2 builder-0 and builder-1: 3, task 4 builder-0: 1) targets a `.sh` file under
  `tests/sections/` or `orchestrator/tests/sections/`, all in `permissionMode: acceptEdits`, while every `Edit` of a
  `.py` or `.md` file in the same worktrees succeeded (`gates.py` 4, `upgrading.md` 1, `specter_run.py` 3,
  `orchestrator/README.md` 1). The 2026-12-03 probe (`tests/live/box/permissions.sh`) edited only `.png`-named text
  files in a plain directory, so it could not see this. The cause (a managed `ask` rule, a CLI check on shell scripts,
  or the worktree) is not visible in the repo. The builder prompt does not say what to do on a refusal: task 2's
  builder stopped and never wrote section 29b.
- **Git fails in the box (finding 2, #396).** `dispatch.py#box` mounts the task worktree read-write and nothing of the
  sandbox's `.git`; the worktree's `.git` file points to `<sandbox>/.git/worktrees/task`, which is not in the
  container. `SHELL_BOX` says "git is unavailable here", but a gate that runs git inside the tree fails anyway: G3
  section 6 runs `git hash-object` in the kit folder and dies with `fatal: not a git repository`. The Builder reported
  G3 red, and the Inspector raised it in task 1 round 1. The same Builder later ran G3 green on a copy without `.git`.
- **Held escalations from earlier runs (finding 5, #397) and the scratch copy's merge path (finding 6, #398).** Run 1's
  `specter:escalated` labels held run 2's tasks (`resume.py` row 2, as designed); the plan, kept outside the repo under
  `~/.specter-run/`, did not list them. A task PR needed `gh pr merge --admin` under the scratch copy's O9 ruleset; run 1 ported
  its PRs to specter instead. specter has no committed run recipe: the harness folder under `tests/live/` holds only `sandbox.sh`.
- **Text (findings 3, 8, 11; #399).** `orchestrator/escalation.py` (line 175 at `94ac80e`) prints "From the last generator or planner report" (retired
  names, `kit/roles/README.md` Aliases). The Inspector's "the Foreman's gate record" in the follow-up issue came from the spec it
  reviewed: `.specs/features/v110-quality/` says "the Foreman" nine times (and `v090-orchestrator` once); no prompt or
  card has it. `RUNG = "Rung: {}{}"` (`orchestrator/escalation.py` (line 10 at `94ac80e`)) renders without a list bullet under `- category:`.
  `orchestrator/assemble.py#Assemble.pr` names `runners[ROUNDS[self.round][0]]`, so the v110 8 PR says `claude-opus-5-5` (the round 2 Planner)
  although the Haiku builder wrote rounds 0 and 1.
- **Spec vs code in v100 3 (finding 1).** v100's injection-scanner requirement and the v100 design ("a gate whose only line is flagged gets
  'exit 0'") disagree with `kit/scripts/gates.py#evidence` (it returns the last flagged line, relying on the PR-text
  screen) and with G6 o11 (`orchestrator/tests/sections/screen.sh` (lines 73-80 at `94ac80e`), which pins that line as withheld). Which
  side is stale is decision D2.

## User story

As specter's maintainer, I want run 2's misses fixed before run 3, so that an agent that finds the spec contradicting
the code stops cheaply with a decision, builders are not blocked by tool refusals or a missing git dir, and every
escalation and PR text says what really happened.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V160-01] | When a builder, planner or pass-list report holds a `## Decision needed` section, the orchestrator SHALL halt with kind `decision` after the round's commit and trust check and before any gate runs, with a fixed reason naming the role; the brief SHALL quote that section. A section that answers only none (its text starts with `None`, `N/A` or `No decision` and holds no question mark) asks nothing and SHALL NOT halt; an empty section still halts. (Amended by #453, 2026-12-08: a live pass list ended `None.` under the heading and the run stopped before its gate.) The builder, planner-fix and pass-list prompts SHALL say to write it, and change nothing, when the spec contradicts shipped code or a test that pins it. (Amended by #477, 2026-12-09: before round 0 the pass list SHALL pass the base's `spec_lint --cites`; a FAIL naming it that no build can cure (an ambiguous path or symbol, an unknown repo prefix) SHALL get one more inspector dispatch with the FAIL lines quoted, and a second SHALL halt with kind `review-shape` before any builder; a FAIL the task's build may cure (no such file, symbol not found, past end of file, a blank line) is left to the gates.) | G6 o11: a fake builder whose report has the section escalates rc 1 as "decision needed", the brief quotes the section, `gate-0.out` does not exist and dispatches is 2; a pass-list report with the section halts before round 0 is committed. Red on the base. A pass list and a builder report whose section reads `None.` with a reason reach the gates (red on 8483820). A planted guarded path in the same round still escalates as a tripwire. A pass list with a failing cite is asked once more and the clean one reaches the builder; one citing a file the build creates costs one dispatch and reaches the builder (`pcn`); failing twice halts with no builder dispatch; a clean one costs one dispatch. |
| [REQ-V160-02] | An agent section quoted in a brief (`## Proposed fix`, `## Decision needed`) SHALL show each line `scan_text.py` flags as the mask and the other lines as written; it SHALL be withheld whole only when the scanner does not load or more than `MASK_MAX` lines are flagged. | G6 o11: the `inject` proposal shows the mask line and the clean lines, never "ignore previous"; the no-scanner case still reads "Withheld". |
| [REQ-V160-03] | The box permission probe SHALL reproduce run 2's refusal pattern: `Edit` on a `.sh` file under `tests/sections/`, a `.sh` at the root, a `.py` under `tests/sections/` and a `.md`, each in a git worktree whose `.git` does not resolve in the box and in a plain directory, plus one case without `Edit` in `--allowedTools`; per case it SHALL print the init mode, the tool_use names with counts, the edit's outcome and the denials. Its output SHALL be recorded on #307 with one of design.md's three exits. | The probe's output on #307 and the exit taken; G1 for its syntax. |
| [REQ-V160-04] | The builder and planner-fix prompts SHALL say: when `Edit` or `Write` is refused, do not work around it (the refusal can be the account's managed rule): change nothing more on that file, write a `## Decision needed` section naming it, and stop; and keep every file's mode. (Amended by task 10, maintainer 2026-12-07: task 3's Bash fallback worked around a managed `ask` rule.) The inspector prompt SHALL make a file mode change the task does not ask for a blocker. | G6 o4: `builder-0.prompt.md` and `planner-fix-2.prompt.md` hold the refused-edit rule and the mode rule, and no fallback. G6 o5: the inspector prompt holds the mode rule, and a fake builder's `chmod -x` shows as `new mode` in the patch the inspector gets. |
| [REQ-V160-05] | In container mode the writer prompts SHALL say that git does not work inside the worktree and how to run a gate that needs it (on a copy without `.git`); the inspector prompt SHALL say the orchestrator's gates, not a builder's own box runs, decide. | G6 o6: the container `builder-0.prompt.md` holds "without `.git`"; the host prompt does not; the inspector prompt holds the line. |
| [REQ-V160-06] | The brief SHALL name the Builder and the Planner, never a retired name; its rung line SHALL be a list item (`- rung: ...`). The PR's Review block SHALL name each distinct model that wrote a round, the latest round's first, as one `- implementer:` line. | G6 o7, o9 and o11: the rung assertions read `- rung: ...`; no brief holds "generator". G6 o5: a run that reaches round 2 reads `- implementer: <planner model> (round 2), <builder model> (rounds 0-1)`; a round 0 run keeps one model; `ready.py` parses both (G3 section 11c unedited). |
| [REQ-V160-07] | The specs still in progress SHALL use the roster's names: no `Foreman` in `.specs/features/v090-orchestrator/` or `v110-quality/`. | `git grep -n Foreman -- .specs/features/v090-orchestrator .specs/features/v110-quality` finds nothing; G2 and G4 green. |
| [REQ-V160-08] | `tests/live/factory/README.md` SHALL be the R3 run recipe: before a run, list every open item labelled `specter:escalated` on the scratch copy with its owner and who clears it; after a delivered PR, the merge path decided in D1. | The README holds the `gh` listing command and the D1 path; G4 green. |
| [REQ-V160-09] | v100 3's spec, `kit/scripts/gates.py#evidence` and G6 o11 SHALL agree on what an all-flagged passing gate reports, on the side D2 keeps. | Under D2 (a): o11 expects `pass (exit 0)`, G3 and G6 green. Under D2 (b): v100's injection-scanner requirement and v100 design.md "Tests" name the last line, G2 and G4 green. |
| [REQ-V160-10] | Behaviour outside these changes is unchanged. | G1 to G4 and G6 green; existing G6 cases pass unedited except where a task names the case. |

## Out of scope

- The board row "? · Task ?" for a run held before it starts (finding 4): #219.
- Finding 10 ("What and why still opens with the feature's first Why bullet"): not reproduced. The v110 8 PR's (on the scratch copy)
  `runs/20261204T125711-22914/pr.md` opens with the requirement row its task cites (v110's moves-and-splits row), as v140 task 5 built;
  v110's Why starts with the maintainer's quote. No change; the run 3 report rechecks it.
- Finding 7 (category "trust or security tripwire" on a guarded-task brief): by design (v140 task 4).
- `ready.py`'s family check reads only the first `- implementer:` model, so an earlier round's model family is not
  checked (true today too). A follow-up if a config ever mixes families across rounds.
- Rerunning v100 3 and v100 4 in the factory: R3 run 3's work, after task 8.
- Making git work in the box by mounting the sandbox's `.git` (design.md, task 4 Trade-offs).

## Decisions

| # | Question | Options | Recommendation | Why | Status |
|---|---|---|---|---|---|
| D1 | #398: how does a delivered scratch-copy PR land? | (a) admin merge on the scratch copy only; (b) port to specter only, as run 1 did (#309, #310); (c) admin merge on the scratch copy only when a later task in the same run builds on it, and always port to specter as a PR at the bar | (c) | Each run rebuilds the scratch copy from specter (`sandbox.sh`, then a `-s ours` merge over the old scratch copy's `main`), so a merge on the scratch copy only is lost at the next refresh, and specter's tasks stay unticked (v110 8 is still `- [ ]` on specter `main` after its task PR merged on the scratch copy). The admin merge is needed only for in-run dependants (v100 4 on v100 3). | DECIDED 2026-12-04 by the maintainer: (c) |
| D2 | #395: in v100 3, which side is stale? | (a) G6 o11 and `gates.py`'s fallback: an all-flagged passing gate reports `exit 0`, as v100's injection-scanner requirement and the design say (the Planner's view); (b) the v100 spec: it reports the last line, which the PR-text screen withholds, as o11 pins (the Build manager's view) | (a) | v100's injection-scanner requirement is a requirement row, not only a design line, and both say "exit 0". `gates.py` also runs outside the orchestrator (a session, the pre-push hook), where no PR-text screen withholds the flagged line; the fallback hands agent-directed text to whoever reads the summary. Cost: one guarded line in o11 and one token in `gates.py`, and an all-flagged summary says less. | DECIDED 2026-12-04 by the maintainer: (a) |
