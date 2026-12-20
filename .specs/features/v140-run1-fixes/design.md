# v140 R3 run 1 fixes — Design

Trust-layer work: tasks 1 and 3 change what crosses the trust boundary (the builder's instructions about the ratchet,
the box's permission mode), so review them on the deep tier. Every task changes `orchestrator/*`, a guarded path
(`orchestrator/workspace.py` `GUARD_EXTRA`): **the factory cannot deliver any of them.** A human (or the controller's
own builder outside the factory) delivers each one on a branch and PR from specter `main`.

Merge split (#299 D6, merge authority): orchestrator code is merged by the controller at the bar (gates at head, a clean
deep review at head). Tasks 1 and 3 change trust-layer behaviour and are merged by the maintainer. Tasks 2, 4 and 5 by
the controller.

## Approach ([REQ-V140-01] [REQ-V140-02] [REQ-V140-03] [REQ-V140-04] [REQ-V140-05] [REQ-V140-06])

| Where | What |
|---|---|
| `orchestrator/dispatch.py`, `prompts/generator.md`, `prompts/planner-fix.md` | A `{hygiene}` block: the base's counts for the task's Touches and the ratchet's rule ([REQ-V140-01]) |
| `orchestrator/build.py#trust_check`, `orchestrator/ratchet.py#check` | The verdict in the halt reason; every raised `long_lines` entry in it ([REQ-V140-02]) |
| `tests/live/box/permissions.sh` (new), `config.container.example.json`, `README.md`, `stream.py`, `dispatch.py#usage` | Probe, the mode that applies, the mode journaled ([REQ-V140-03]) |
| `orchestrator/build.py#trust_check`, `orchestrator/escalation.py` `KINDS` | A `guarded-task` kind with its own "Do this" ([REQ-V140-04]) |
| `orchestrator/assemble.py`, `orchestrator/review.py`, `prompts/reviewer.md` | What and why from the task's REQ rows, the tier's reviewer in the label, the pass list exempt ([REQ-V140-05]) |

Order: in code, tasks 1, 2 and 5 are independent. Task 3 runs after 1 (both edit `dispatch.py`), task 4 after 1 and 2
(tasks 2 and 4 edit `orchestrator/build.py#trust_check`; task 4 also uses task 1's `touched_paths()`, and `plan` already holds 2
until 1 is ticked). `plan` lists task 1 alone (a task without `after:` waits for every lower open task), which
suits delivery by hand in rank order. No task changes `specter_run.py` (at its 450-line pin) or `kit/`.

## Tasks

Touches per task, in the orchestrator's `- **Touches:**` form. Each task is test first: the named G6 case is red on the
base, green after. New lines stay at or under 160 characters; no `long_lines` count or pin in `.specs/spec-kit.json`
changes unless the task says so.

### Task 1: the builder knows the hygiene counts (finding 1)

- **Touches:** `orchestrator/dispatch.py` (`dispatch_once`, two new methods), `orchestrator/prompts/generator.md`,
  `orchestrator/prompts/planner-fix.md`, `orchestrator/tests/sections/line.sh` (o4), `.specs/spec-kit.json`
  (`hygiene.long_lines` of `orchestrator/dispatch.py` 2 -> 1: the `values = {...}` line this task edits is 162
  characters today and is wrapped).
- Three `Dispatch` methods (mixed into `TaskRun`, so task 4 reuses the first): `touched_paths()`, the backtick-quoted
  tokens of the task's Touches at the base (`specter_run.touches`), `hygiene_cfg()` (the `hygiene` object, shared by `hygiene_note()` and
  `line_chars`; None when missing, unreadable or not a dict of dicts), and `hygiene_note()`. `dispatch_once` adds
  `hygiene` (the note) and `line_chars` to its `values`. The note lists every `hygiene.long_lines` and `hygiene.pins` key
  equal to a token or matching one with `fnmatch(key, token)` (keys are literal paths, a token may be a glob), with `L` the file's `line_chars` (default 160):
  ``- `tests/lib.sh`: 3 lines over L characters`` and ``- `orchestrator/specter_run.py`: pinned at 450 lines``. Then
  one line: "Any other file: its count in `.specs/spec-kit.json` (default 0), and within its budget." Precedence: a missing
  or unreadable file, or one without a `hygiene` object, renders "No hygiene settings at the base."; else no Touches
  renders "The task declares no Touches; the counts are `hygiene` in `.specs/spec-kit.json` at the base." Reading the
  file never halts.
- Both writer prompts: the do-not-edit list says `.specs/spec-kit.json` "(except as Hygiene says below)", and a new
  block, the same in both, placed with the rules before `Task:` (never inside the diff that o4's `part()` slices):
  ```
  Hygiene at the base (the project's `hygiene.py`, in `.specs/kit/scripts/` when installed and `kit/scripts/` in specter
  itself, where you run it with `--specs .specs`; it checks every count exactly, both ways; in a box you may run it):
  {hygiene}
  - A line you add or change stays at or under {line_chars} characters: wrap it. A count that went up is yours to bring
    back down.
  - When hygiene asks for a tighter entry, make exactly that edit in `.specs/spec-kit.json`: lower a count or pin to the
    exact value hygiene prints, or remove the entry when it says "drop its pin" or "take it off" (a file shrunk to or
    under its budget, a deleted file, a function split under the limit). Never raise or add a count, pin or
    `functions` entry, and change nothing else in that file: the Foreman halts the run on it. Do not rename a file
    that has a count or pin: put the rename in a `## Proposed fix`.
  ```
  Decision (a) taken (maintainer, 2026-12-03, #316); (b), the blanket ban, would have replaced the second bullet.
- Test first, G6 o4 (`line.sh`): a fixture whose design.md has `### Task 1` with ``- **Touches:** `a.sh` `` and whose
  `spec-kit.json` has `long_lines` `{"a.sh": 3}`: `reports/generator-0.prompt.md` holds ``- `a.sh`: 3 lines over 160
  characters``, "lower a count or pin" and "drop its pin". The plain `fx` fixture (its design.md has no `### Task 1`, its
  `spec-kit.json` no `hygiene`) renders "No hygiene settings at the base."; the same with a `hygiene` object renders the
  no-Touches line. Red on the base: the prompt has no Hygiene block.

**Trade-offs (task 1):**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **A + C: counts in the prompt; the prompt allows the lowering or removal hygiene asks for (decision a)** | The builder knows the numbers before it edits; the prompt allows exactly the edits hygiene demands ("lower its pin", "drop its pin", "take it off"), all of which the ratchet accepts; v110 8 can deliver its two lowered counts | The builder edits `spec-kit.json` on purpose; a slip still escalates, as today | The ratchet verdict (task 2) names any slip; revert the PR to undo | — |
| Do nothing: rely on the ratchet | No code | Every task that moves a count costs a run (v110 8: 1.03 USD and the run paused) | Same | Leaves v110 8 undeliverable |
| A only: counts in the prompt, blanket ban kept (decision b) | The prompt rule stays the strictest | A refactor that removes a long line, shrinks a pinned file under its budget or splits a listed function cannot pass hygiene: three fix rounds, then a gates escalation with a Proposed fix | One more escalation kind per run | Fights the ratchet the maintainer accepted (D7, #303) |
| B: feed a red hygiene gate back as "reflow these lines" | Targets the exact lines | Run 1's edit came in round 0, before any gate ran, and the trust check halts first; hygiene's own FAIL line already says "shorten them" | Fix-round prompts grow | Misses the case it is for |
| D: the Foreman tightens `spec-kit.json` itself after the build | The builder never touches the file | New write path into a guarded file by the Foreman; runs hygiene on agent-written files on the host; more code than a prompt | A new commit kind to debug | More trust-layer code for the same result |

**Fit:** R3 run 2 delivers v110 task 8 · verdict: must.
**Reversibility:** two-way door: two prompt files and one helper. Fitness function: the R3 runs' count of escalations
`trust path touched: .specs/spec-kit.json` with a raise in the verdict.

### Task 2: the escalation quotes the ratchet verdict (finding 2)

- **Touches:** `orchestrator/build.py` (`trust_check`, `ratchet_ok`), `orchestrator/ratchet.py` (`check`),
  `orchestrator/tests/sections/gates.sh` (o20).
- `ratchet_ok` keeps the verdict (`self.ratchet_why`); `trust_check`, when it halts with `.specs/spec-kit.json` among the
  hits and a verdict that is not `ok`, appends ` (ratchet: <verdict>)` to the reason. escalation.md and the posted text
  both put the reason in their reason fence (`escalation.brief`, cut at `REASON_CAP`), so nothing in `escalation.py`
  changes. The journal's `ratchet` event is unchanged.
- `ratchet.check`: the `long_lines` loop collects every raised or added entry and returns
  `long_lines added or raised: a 3 -> 6, b 7 -> 8` (sorted, as today), instead of returning at the first. The raise
  test keeps its `# guard: ORCH_SELFTEST_ONLY=o20` marker, so `guards.py` still bites.
- Test first, G6 o20 (`gates.sh`): the `raised` case also checks that `$esc` holds `ratchet: pin raised: old.py 500 ->
  501`; one direct `python3 -c` call of `ratchet.check` with two raised `long_lines` counts asserts both names (no task
  run, in line with #304's speed note). Every other o20 case passes unedited.
- Only one sensible way: the verdict already exists and the reason is what both outputs print. Doing nothing leaves a
  human reading the journal to learn why.

### Task 3: the box permission mode (#307, finding 3)

- **Touches:** `tests/live/box/permissions.sh` (new), `tests/live/box/README.md` (new),
  `orchestrator/config.container.example.json`, `orchestrator/README.md` ("Container runtime" step 5),
  `orchestrator/stream.py` (`read_stdout`), `orchestrator/dispatch.py` (`usage`), `orchestrator/fakes/stream.sh` (only
  if o10 needs the field there), `orchestrator/tests/sections/container.sh` (o6), `orchestrator/tests/sections/record.sh` (o10).
- What the code shows: the box gets the token by name (`specter_run.box_cmd`, `-e CLAUDE_CODE_OAUTH_TOKEN`), runs as the
  host's uid (not root, so the CLI's root refusal of bypass does not apply), and has a clean `HOME` with no settings
  file (`container/Dockerfile`). Its egress allows `api.anthropic.com`, where the CLI fetches the account's managed
  settings. The operator's account disables bypass mode there (the `disableBypassPermissionsMode` setting), and run 1's
  pattern fits it exactly: `bypassPermissions` became `default`, `acceptEdits` stayed `acceptEdits`. The non-ASCII
  `Edit` refusal in `default` mode is not explained by the code.
- Step 1, the probe (the controller runs it; needs Docker, the box image and the token, like `tests/live/egress/probe.sh`):
  `sh tests/live/box/permissions.sh [image]` runs the box with the generator's flags in four cases, `--permission-mode`
  `default` and `acceptEdits` (never a mode the policy disables), each asked to `Edit` one ASCII and one non-ASCII line (`docs/αβγ-é.png`) in a
  scratch dir under `~/.specter-run/`. Per case it prints one line: the `init` event's `permissionMode`, the edit's
  outcome (file changed or not) and the result's `permission_denials` tool names. No token value is printed. The output
  goes on the task's issue before step 2. Should a box ever report bypass applying, that is a policy gap to report to
  the account admin, never a mode to adopt.
- Step 2, the setting (decided: maintainer, 2026-12-03, #316): the box generator and planner run `--permission-mode acceptEdits` with
  `--allowedTools Read Edit Write Glob Grep Bash`, the README's documented fallback. Step 5 of the README says what the
  probe found: bypass is refused where the account's managed settings disable it, and `acceptEdits` is what applies. If
  the probe shows `acceptEdits` still refuses the non-ASCII edit, the README says so and the builder's Bash route stays
  the workaround (round 1 of v130 3 used it).
- Step 3, the record: `read_stdout` returns the `permissionMode` of the stream's first event when that event is
  `system`/`init` (cleaned, at most 40 characters; a later line never counts), else none, in its tools dict. `usage`
  journals it in the existing `tools` event and writes a `warning` event when it differs from the cmd's mode: the value
  after `--permission-mode` or of `--permission-mode=X`, `default` when the cmd has neither. A stream that reports no
  mode (the fakes, `--output-format json`) writes no warning. The run goes on.
- Test first: G6 o6 (`container.sh`): the example config holds no `bypassPermissions`. G6 o10 (`record.sh`): a fake
  stream whose `init` says `"permissionMode": "default"` under a cmd asking `acceptEdits` journals a `warning` naming both
  modes; the `--permission-mode=acceptEdits` form gives the same; a matching mode, and a stream with no mode, write
  none. o14 (`publish.sh`, its `warns14` counts) passes unedited.

**Trade-offs (task 3):**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **acceptEdits + Bash in the allowlist, the mode journaled** | The config says what runs; edits need no prompt in the worktree; a later policy change shows as a `warning` | A probe run by hand; managed `ask` rules still apply | One field in `tools`, one warning event | — |
| Do nothing: keep asking for bypass | No change | The config claims a mode that never runs; the next drift is found by reading stream files | None | #307 stays true |
| Ask the account admin to allow bypass | The box's "freedom inside" principle in full | An org policy change outside this repo; may be refused | None in the code | Not ours to change; the box is fine without it |
| `--dangerously-skip-permissions` | — | The same managed setting disables it; README forbids it in host mode | — | Refused by the same policy |

**Fit:** honest config before run 2; one fix round less per non-ASCII edit if the probe confirms · verdict: prio.
**Reversibility:** two-way door: the config is per operator; the probe and the warning stay useful either way.

### Task 4: actionable text for a guarded task (finding 5)

- **Touches:** `orchestrator/build.py` (`trust_check`), `orchestrator/escalation.py` (`KINDS`),
  `orchestrator/tests/sections/gates.sh` (o7, o20), `orchestrator/tests/sections/escalate.sh` (o9),
  `docs/ui/SPECTER_UI_BRIEF.md` (the kinds table).
- `trust_check` takes the declared paths from `self.touched_paths()` (task 1). It halts with `kind="guarded-task"` when
  the hits, leaving out `.specs/spec-kit.json` (`ratchet.CFG`) and the pass list, are not empty and each equals a
  declared token exactly (no globs: a broad `orchestrator/*` declares nothing), and when `ratchet.CFG` and the pass list
  are not among the hits at all. Else `kind="tripwire"` as today. So a refused `spec-kit.json` edit is never relabelled
  and keeps task 2's verdict under the tripwire's "Do this". The reason keeps its `trust path touched:` prefix.
- `KINDS["guarded-task"]` = (`TRIP`, "this task edits the factory's own code: its Touches name the guarded paths in the
  reason, and the factory never delivers its own trust layer. Deliver it by hand on a branch and PR of your own, or move
  those paths into a task a human delivers", `None`). Same category, so the board and the label stay.
- o9's containment check today requires `kinds(c) == ["tripwire"]` for a reason starting `trust path touched`. It changes
  to: every kind the call can take is in `KINDS` with category `TRIP`. That keeps its meaning (a containment reason is
  always a tripwire category) and lets `trust_check`'s `IfExp` over both kinds pass. Chosen over a new reason prefix: a
  prefix outside `CONTAINMENT` would drop the halt from o9's check altogether, and o7's, the board's and the run reports'
  greps on `trust path touched` stay valid.
- Test first, G6 o7 (`gates.sh`): a fixture whose task declares ``- **Touches:** `orchestrator/x` `` and whose fake
  generator writes `orchestrator/x` escalates with `briefed "trust or security tripwire" "deliver it by hand"`; the
  existing undeclared case keeps "do not rerun until you know who put the path". G6 o20: a task whose Touches declares
  `.specs/spec-kit.json` and whose edit raises a pin escalates with the tripwire's "do not rerun" text and the ratchet
  verdict, never "deliver it by hand". o9 with the edit above stays green, and a `Halt(1, "trust path touched: ...",
  kind="decision")` planted in a scratch copy would still fail it.

**Trade-offs (task 4):**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **A `guarded-task` kind chosen at the halt** | Actionable text; the tripwire still runs and is still proven each R3 run | One more use of task 1's `touched_paths()` | Same category on the board | — |
| Do nothing | — | A human must work out alone that the task can never be delivered | — | Fails the brief's "escalated with actionable text" |
| Refuse the task at precheck when its Touches name a guarded path | Saves the dispatches (v130 4: 0.47 USD, 9 min) | Touches are prose a spec author writes; a refusal on them is a new gate on spec text, and the planted guarded task would no longer exercise the tripwire | A new exit-1 path before any dispatch | Bigger change; later, if guarded tasks recur |

**Fit:** R3 bar "escalated with actionable text" · verdict: must.

### Task 5: PR text from the task (findings 4, 6, 7)

- **Touches:** `orchestrator/assemble.py` (`what_and_why`, `pr`), `orchestrator/review.py` (the tier step that reads
  `tiers.py --json`), `orchestrator/prompts/reviewer.md`, `orchestrator/tests/sections/publish.sh` (o19),
  `orchestrator/tests/sections/review.sh` (o5).
- What and why: the REQ ids at the end of the task line (`[REQ-…]`) pick their rows of the requirements.md table
  (`| [REQ-X] | requirement | acceptance |`); the block quotes each row's Requirement cell, one per line, cut as
  `problem()` cuts (600 characters). No row found (a list, no table, no ids): `problem()` as today. The `Task N:` and
  `Spec:` lines stay.
- Review label: the tier step keeps the tier's reviewer (`data["reviewer"]`, `self.tier_reviewer`); `pr` writes
  `- reviewer: <model> (<model tier>; tier asks <tier reviewer>)` when the two differ, `(<model tier>)` as today when
  they match or the tier gives none.
- `prompts/reviewer.md`: the O3 line also says "the pass list `.specs/features/<feature>/done-<n>.md` is the Foreman's,
  committed in round 0; never a finding, also not a scope one".
- Test first: G6 o19 (`publish.sh`), new case `h`: a fixture whose Why says one thing and whose task's REQ row says
  another; the body holds the row's text and not the Why. Cases a to g pass unedited (their fixtures have no REQ table,
  so they take the `problem()` path). G6 o5 (`review.sh`): a fixture whose `tiers.py --json` gives reviewer `standard`
  under an Opus reviewer reads `(deep; tier asks standard)`; the clean case keeps `- reviewer: claude-opus-5-5`.
- Only one sensible way each: the data is already in hand (task line, tiers.py's JSON); doing nothing keeps every PR
  opening with an unrelated paragraph and a reviewer label that contradicts the Risk tier block.

## Trade-offs

Per task above (tasks 1, 3 and 4 had real alternatives; 2 and 5 have one sensible way each). For the feature:

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Five tasks, one per fix, delivered by hand** | Each PR small and reverted alone; trust-layer ones merged by the maintainer | Five PRs | One revert per fix | — |
| Do nothing before run 2 | No work | v110 8 escalates again; issues stay unactionable | — | Run 2 would repeat run 1's misses |
| One PR for all | One review | Mixes maintainer-merged trust changes with controller-merged polish | One revert undoes all | Breaks the merge split |
| Run them through the factory | On itself | Every task touches `orchestrator/*`: each one escalates by design | — | Impossible by the guard |

**Fit:** R3 run 2 readiness · verdict: must (tasks 1, 2, 4), prio (3), nice (5).

**Reversibility and future look:** two-way doors. Fitness function: R3 run 2's report: v110 8 delivered or stopped with
a Proposed fix and no `spec-kit.json` raise; every escalation issue readable alone; `tools` events show the configured mode.

## Tests

- Task 1: G6 o4, the Hygiene block with and without Touches and settings; G1 for the lowered `dispatch.py` count.
- Task 2: G6 o20, the verdict in the reason; a unit call with two raises.
- Task 3: the live probe (by hand, not a gate); G6 o6 and o10; o14 unedited.
- Task 4: G6 o7, declared vs undeclared guarded paths; o20, a declared `spec-kit.json` raise stays a tripwire; o9 edited.
- Task 5: G6 o19 case h and o5; o19 a to g unedited.
- Every task: G1 (hygiene, shell syntax), G4, G6 (`sh tests/gates.sh --docker`, each rc captured).

## Rollout / rollback

Nothing is installed into projects: `orchestrator/` stays in specter. Operators with their own container config
change `--permission-mode` by hand (task 3's README step). Revert a task's PR to undo it.

## Spec and doc impact

- `orchestrator/README.md` "Container runtime" step 5 (task 3).
- `tests/live/box/README.md` (new, task 3), like `tests/live/egress/README.md`.
- `docs/ui/SPECTER_UI_BRIEF.md`: the kinds table lists `guarded-task` under `TRIP` beside `tripwire` (task 4).
- `docs/evals/`: run 2's report checks the fitness functions above.
