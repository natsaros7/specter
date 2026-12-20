# v160 R3 run 2 fixes — Design

Trust-layer work. Tasks 1 to 5 and 10 change `orchestrator/*` (prompts included), task 7 adds a file under `tests/*` and task 8
touches `kit/scripts/*` or a v100 spec: all guarded (`orchestrator/workspace.py` `GUARD_EXTRA`, `tiers.py` `GUARDED`) or
trust tier (`.specs/steering/autonomy.md`). **The factory cannot deliver any of them.** The session's own builder
delivers each one by hand on `story/run2-fixes/task-<n>`, as a PR into `story/run2-fixes/integration`.

Merge split (#343, decision A): the session merges each task PR into the story branch at the bar (gates at head, a
clean deep review at head, `merge-at-bar.sh`); the maintainer merges the story PR to `main`, where `Human: required`
is evaluated. Review depth: deep and adversarial for tasks 1, 3, 4 and 10 (what crosses the trust boundary: the stop
channel, what reaches the brief, the writer's tool use, the box's instructions) and task 8 (a kit script or a REQ);
deep for tasks 2, 5 and 7 (trust tier, no new trust behaviour); standard for task 6 (spec prose only).

## Approach ([REQ-V160-01] to [REQ-V160-10])

| Where | What |
|---|---|
| `orchestrator/build.py#build`, `orchestrator/passlist.py`, `orchestrator/escalation.py`, the three writer prompts | A `## Decision needed` section halts as `decision`; agent sections are masked line by line ([REQ-V160-01] [REQ-V160-02]) |
| `tests/live/box/permissions.sh`, `tests/live/box/README.md`, `orchestrator/README.md` step 5 | The probe that reproduces run 2's `.sh` refusals, recorded on #307 ([REQ-V160-03]) |
| `orchestrator/prompts/builder.md`, `planner-fix.md`, `inspector.md` | A refused edit halts as `decision` (task 10); file modes kept and checked ([REQ-V160-04]) |
| `orchestrator/dispatch.py` `SHELL_BOX`, `orchestrator/prompts/inspector.md` | How to run a git-using gate in the box; whose gates decide ([REQ-V160-05]) |
| `orchestrator/escalation.py`, `orchestrator/assemble.py#pr` | Roster names and a bulleted rung in the brief; every round's model in the Review block ([REQ-V160-06]) |
| `.specs/features/v090-orchestrator/`, `v110-quality/` | `Foreman` replaced ([REQ-V160-07]) |
| `tests/live/factory/README.md` (new) | The run recipe: held escalations, the merge path ([REQ-V160-08]) |
| `kit/scripts/gates.py` and G6 o11, or the v100 spec | The side D2 keeps ([REQ-V160-09]) |

Order: tasks 1, 2 and 6 are independent. Task 3 runs after 1 (both edit `builder.md` and `planner-fix.md`), task 4
after 3 (both edit `inspector.md`), task 5 after 1 (both edit `escalation.py` and o11). Task 7 waits for D1, task 8
for D2. No task changes `specter_run.py` (at its 450-line pin). New lines stay at or under 160 characters; no
`long_lines` count or pin in `.specs/spec-kit.json` changes unless the task says so.

## Tasks

Touches per task, in the orchestrator's `- **Touches:**` form. Each code task is test first: the named G6 case is red
on the base, green after.

### Task 1: a `decision` stop the agents can take; sections masked, not withheld (#395, #399)

- **Touches:** `orchestrator/prompts/builder.md`, `orchestrator/prompts/planner-fix.md`, `orchestrator/prompts/passlist.md`,
  `orchestrator/build.py` (`build`), `orchestrator/passlist.py` (`pass_list`), `orchestrator/escalation.py` (`proposal`,
  `brief`), `orchestrator/fakes/decide.sh` (new), `orchestrator/tests/sections/screen.sh` (o11), `orchestrator/README.md`
  (the `escalation.md` paragraph), `kit/roles/builder.md` ("Escalates when"), `kit/roles/build-manager.md` (its "In" line).
- Prompts: the builder's and planner's "Where the spec is silent, record an open question in your report and stop"
  becomes: "Where the spec is silent, or contradicts the shipped code or a test that pins it, change nothing and write a
  `## Decision needed` section above the Behaviour block: both sides with `path:line`, which one you would keep and
  why. The run stops there for a human." The pass-list prompt gains the same rule for a conflict it sees while writing
  the checks (run 2's retro: a conflict caught there costs about 0.3 USD instead of 1.5).
- `build`: after `trust_check` (so a planted path still trips first), a report with a `#{1,6} Decision needed` heading
  raises `Halt(1, "the <role> asks for a decision (its report's Decision needed section)", kind="decision")`. The
  reason is fixed text: no agent words in it. `pass_list`: the same check on the pass list before it is written or
  committed, with `self.last_report` set to it so the brief can quote it.
- `escalation.py`: `proposal(report)` becomes `section(report, heading)` and serves both headings. Lines `scan_text.py`
  flags read `review.MASK`; the section is withheld whole only when the scanner does not load or more than
  `review.MASK_MAX` lines are flagged (the same rule `review.screened` applies to reports). `brief` adds
  `## Decision needed (the agents' question, unverified)` for the `DECISION` category when the report has one, fenced
  and capped like the Proposed fix.
- Test first, G6 o11 (`screen.sh`): `fakes/decide.sh` writes a report with the section and no change; the run exits 1
  with `briefed "decision needed"`, the brief quotes the section, no `gate-0.out` exists and the journal counts 2
  dispatches. The same fake as the pass-list runner halts before the round 0 commit. `decide.sh` plus a guarded write
  escalates as a tripwire. The existing `inject` case changes: the brief shows the mask line and `Point the cite at`,
  never "ignore previous". The no-scanner case (v110 task 3's) still reads "Withheld". Red on the base.

**Trade-offs (task 1):**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **A report section the orchestrator reads, halting as `decision`** | The agent's existing "stop" becomes a real stop; the brief carries both sides; fixed reason text | One regex per station; the agent may still not use it | One more `decision` reason in the journal; revert the PR to undo | — |
| Do nothing: prompt wording only | No code | Run 2 showed the prompt alone does not stop the line: there is no stop to take | — | The cause is the missing channel, not the wording |
| A pre-build "spec agrees with code" check by the Planner | Catches conflicts before any build | One more deep dispatch per task (about 1 USD), for a rare case | A new station | Cost on every task; the pass-list rule catches the same at 0.3 USD |

**Fit:** v100 3 reruns in run 3 and must stop cheaply if the spec is still off · verdict: must.
**Reversibility:** two-way door. Fitness function: run 3's count of `gates` escalations whose builder report names a
spec conflict (target 0).

### Task 2: the permission probe that reproduces run 2 (#307)

- **Touches:** `tests/live/box/permissions.sh`, `tests/live/box/README.md`, `orchestrator/README.md` ("Container runtime"
  step 5); on exit (i) only, also `orchestrator/config.container.example.json` and `orchestrator/tests/sections/container.sh` (o6).
- Step 1, the probe (the session runs it; needs Docker, the box image and the token, as today): the cases in
  [REQ-V160-03], `--permission-mode acceptEdits`, the builder's `--allowedTools` (one case without `Edit`). The git
  worktree case is a `git worktree add` in the scratch dir whose admin dir is not mounted, as in a real dispatch. Per
  case one line: init `permissionMode`, tool_use names with counts (#307's review note N4: a changed file alone does not
  prove `Edit` made the change), file changed or not, `permission_denials` tool names. No token value is printed. At most
  9 cases, one run, on Sonnet as today.
- Exit, recorded on #307 before anything else changes:
  - (i) A case reproduces and a flag removes it (an `--allowedTools` path rule, a different cwd): that flag goes into
    `config.container.example.json` and step 5, and o6 checks the example holds it. #307 closes.
  - (ii) It reproduces in every variant, `Edit` allowed or not: a managed `ask` rule or a CLI check. Step 5 says so,
    task 3's fallback is the workaround (superseded by task 10: a refused edit halts as `decision`), and #307 closes
    with the account admin as the owner of any change.
  - (iii) It does not reproduce: step 5 says so, task 3's fallback stays (superseded by task 10), #307 stays open.
- No gate case: a live probe, run by hand like `tests/live/egress/probe.sh`. G1 checks its syntax.
- Only one sensible way: the cause is outside the repo; a probe is the only way to see it.

### Task 3: the Bash fallback on a refusal; file modes kept (#307, #395)

- **Touches:** `orchestrator/prompts/builder.md`, `orchestrator/prompts/planner-fix.md`, `orchestrator/prompts/inspector.md`,
  `orchestrator/tests/sections/line.sh` (o4), `orchestrator/tests/sections/review.sh` (o5).
- Both writer prompts, with the rules: "If `Edit` or `Write` is refused on a path inside this directory, make the same
  change with Bash writing that path in place (for example `python3` reading and rewriting the same file); never stop
  on a refusal, and say in your report which files you wrote that way. Keep every file's mode: never replace a file
  with a new one moved or copied over it." In host mode the writer has no Bash (`SHELL_HOST`), so the line says "in a
  box".
- `inspector.md`: "A file mode change (`old mode` / `new mode` in the patch) that the task does not ask for is a blocker."
- Test first: G6 o4 (`line.sh`): `builder-0.prompt.md` and `planner-fix-2.prompt.md` hold "never stop on a refusal" and
  "Keep every file's mode". G6 o5 (`review.sh`): a fake builder that runs `chmod -x` on an executable fixture file; the
  patch handed to the inspector holds `new mode 100644` and the inspector prompt holds the rule.

**Trade-offs (task 3):**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Prompt fallback, mode rule, Inspector blocker** | Works whatever task 2 finds; the mode slip is caught in review | A slip costs a fix round | None new | — |
| A deterministic halt on any mode change (`trust_check` reads the modes from `--raw`) | No reliance on the Inspector | Ends the whole run for a one-command fix | One more halt kind | Too costly for a slip the fix round repairs |
| Wait for task 2 | No prompt change | Task 2's exits (ii) and (iii) leave the refusal in place | — | Run 3 would lose tests the same way |

**Fit:** run 2 lost task 2's and task 4's tests to refusals · verdict: must.

### Task 10: a refused edit halts as `decision`, never worked around (#402)

- **Why.** The final story review and a check of the account's managed settings showed run 2's `.sh` refusals come
  from a managed `ask` rule on `Edit(**/*.sh)` (also other script and lock files); a headless run turns an ask into a
  refusal. Task 3's Bash fallback would work around that control. The maintainer decided 2026-12-07 to honor it.
- **Touches:** `orchestrator/prompts/builder.md`, `orchestrator/prompts/planner-fix.md`, `orchestrator/tests/sections/line.sh`
  (o4), `orchestrator/README.md` (step 5), `CHANGELOG.md`.
- Both writer prompts: "If `Edit` or `Write` is refused, do not work around a refused edit with Bash or any other tool:
  the refusal can be the account's managed rule, which only a human may approve. Change nothing more on that file,
  write a `## Decision needed` section naming the file and the refusal, and stop." Task 1's halt then stops the run as
  `decision`. The mode rule stays as its own bullet.
- Test first: o4 holds "do not work around a refused edit" and "Keep every file's mode" in both prompts, and fails if
  "never stop on a refusal" is still there.
- Only one sensible way: the control is the account's; a task that edits a shell script now needs a human, as intended.

### Task 4: running git-using gates in the box (#396)

- **Touches:** `orchestrator/dispatch.py` (`SHELL_BOX`), `orchestrator/prompts/inspector.md`,
  `orchestrator/tests/sections/container.sh` (o6).
- `SHELL_BOX`'s "git is unavailable here" becomes: "git does not work inside this directory (its git dir is outside the
  box): a gate that runs git fails with `not a git repository`. Run such a gate on a copy without `.git` (for example
  `mkdir /tmp/c && tar -C . --exclude=.git -cf - . | tar -C /tmp/c -xf -`), or leave it to the orchestrator's run."
- `inspector.md`: "The gates are green at this head: the orchestrator ran them from a trusted copy. A red gate in the
  author's own box run is not a finding."
- Test first, G6 o6 (`container.sh`, next to its `MAY use Bash` checks): the container `builder-0.prompt.md` holds "copy
  without `.git`", the host prompt does not; the inspector prompt holds "not a finding".

**Trade-offs (task 4):**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Say how to run it, and whose gates decide** | No change to the box's mounts or containment | The builder copies the tree per gate run | None | — |
| Mount the sandbox's git common dir and `worktrees/task` read-only | Real git in the box (diff, status) | Exposes the sandbox's `.git/config`, which may hold credentials in remote URLs, to the agent; a new containment surface for the deep review | A changed `box()` and o6 | More trust surface than the finding is worth |
| `GIT_CEILING_DIRECTORIES` in the box env | No prompt change | Fails when the cwd is the worktree root itself; fixtures that make their own repos still need git | — | Does not cover the case |

**Fit:** the Inspector blocked a correct round on it · verdict: prio.

### Task 5: brief and PR text (#399)

- **Touches:** `orchestrator/escalation.py` (`brief`, `RUNG`), `orchestrator/assemble.py` (`pr`), `orchestrator/README.md`
  (the rung sentence), `orchestrator/tests/sections/gates.sh` (o7), `orchestrator/tests/sections/escalate.sh` (o9),
  `orchestrator/tests/sections/screen.sh` (o11), `orchestrator/tests/sections/review.sh` (o5).
- `escalation.py`: "From the last generator or planner report" becomes "From the last Builder or Planner report", the
  docstring too; `RUNG = "- rung: {}{}"`, so the rung renders as an item of the `## What happened` list.
- `assemble.py#pr`: the implementer line names each distinct model of rounds 0 to `self.round`, the latest round's first
  with its rounds: `- implementer: claude-opus-5-5 (round 2), claude-haiku-5-5 (rounds 0-1)`; one model reads as today.
  The first token stays the latest round's model, so `ready.py`'s family check reads what it reads today.
- Test first: G6 o7, o9 and o11 change their `Rung:` assertions to `- rung:`; o11 asserts no brief holds "generator".
  G6 o5: a run that reaches round 2 with different builder and planner models reads the two-model line; the clean
  round 0 case keeps `- implementer: claude-sonnet-5-5`.
- Only one sensible way each: the data is in hand (`ROUNDS`, the runners).

### Task 6: roster names in the specs still in progress (#399)

- **Touches:** `.specs/features/v110-quality/requirements.md`, `.specs/features/v110-quality/design.md`,
  `.specs/features/v110-quality/tasks.md`, `.specs/features/v090-orchestrator/design.md`.
- Each "the Foreman" becomes "the orchestrator", as the prompts say; no other wording changes. Done specs are history
  and stay as written.
- Test: `git grep -n Foreman` over the two folders finds nothing; G2 and G4.
- Alternative considered: an Inspector prompt line mapping old names. It leaves the source in place for every other
  reader.

### Task 7: the run recipe (#397, #398)

- **Touches:** `tests/live/factory/README.md` (new), `orchestrator/README.md` (one line pointing to it from the
  `specter:escalated` paragraph).
- Before a run: `gh issue list -R <scratch copy> --label specter:escalated --state open` and the same for PRs, each item in the
  plan's "Holds" table with its owner and who clears it (the Board seat, with a comment, unless it is a maintainer-rung
  hold). After a delivered PR: the merge path D1 decides. Waits for D1.
- Test: none (prose); G4 checks the links.

### Task 8: the v100 3 conflict, on the side D2 keeps (#395)

- **Touches**, under D2 (a): `kit/scripts/gates.py` (`evidence`: `(clean or ["exit 0"])[-1]`, docstring),
  `orchestrator/tests/sections/screen.sh` (o11: `pass (exit 0)` at line 78, its comment at 73), `CHANGELOG.md`.
  Under D2 (b): `.specs/features/v100-memory/requirements.md` (its injection-scanner requirement), `.specs/features/v100-memory/design.md`
  ("Tests", section 29b).
- Test first under (a): o11 red on the base with the new expectation, green after; G3 green. Under (b): G2 and G4.
- Deploy impact under (a): an installed project's all-flagged passing gate reads `pass (exit 0)`; exit codes unchanged.

## Trade-offs

Per task above. For the feature:

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **One story, a PR per task, delivered by hand** | Each PR small and reverted alone; one maintainer merge to `main` | Nine PRs into the story branch | One revert per task | — |
| Do nothing before run 3 | No work | v100 3 burns dispatches again; refusals cost tests again | — | Run 3 would repeat run 2 |
| One PR for all | One review | Mixes prompt behaviour, a probe and prose; one revert undoes all | — | Not reviewable as one change |
| Run them through the factory | On itself | Every code task touches a guarded path: each escalates by design | — | Impossible by the guard |

**Fit:** R3 run 3 readiness · verdict: must (1, 3, 8, 10), prio (2, 4, 7), nice (5, 6).

**Reversibility and future look:** two-way doors. Fitness functions for run 3's report: v100 3 delivered or stopped as
`decision` within one dispatch; every refused `Edit`/`Write` ends as a `decision` halt, 0 Bash writes to a refused
path; 0 builder gate runs red with
`not a git repository`; every brief readable alone.

## Tests

- Task 1: G6 o11, the decision stop from a builder and from the pass list, the tripwire first, masked sections.
- Task 2: the live probe (by hand, not a gate); G1; on exit (i), G6 o6.
- Task 3: G6 o4 (prompt lines), o5 (mode change in the patch, the inspector rule).
- Task 4: G6 o6, container vs host prompt, the inspector line.
- Task 5: G6 o5 (implementer line), o7, o9, o11 (rung bullet, no retired name).
- Task 6: the `git grep`; G2, G4. Task 7: G4. Task 8: G6 o11 and G3, or G2 and G4.
- Task 10: G6 o4 (the refused-edit rule and the mode rule in both writer prompts; no fallback phrase).
- Every task: G1 to G4 and G6 (`sh tests/gates.sh --docker`, each rc captured).

## Rollout / rollback

Orchestrator changes stay in specter. `kit/roles/builder.md` and `build-manager.md` (task 1) and, under D2 (a),
`kit/scripts/gates.py` (task 8) are installed into projects on upgrade. Revert a task's PR, or the story merge, to undo.

## Spec and doc impact

- `orchestrator/README.md`: the `escalation.md` paragraph (task 1), step 5 (task 2), the rung sentence (task 5), the
  recipe pointer (task 7), step 5's cause and the `decision` halt (task 10).
- `tests/live/box/README.md` (task 2); `tests/live/factory/README.md` (new, task 7).
- `kit/roles/builder.md`, `kit/roles/build-manager.md` (task 1).
- v100 spec under D2 (b) (task 8). `docs/evals/`: run 3's report checks the fitness functions above.
