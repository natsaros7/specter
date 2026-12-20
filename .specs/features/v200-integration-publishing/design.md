# v200 Integration-branch publishing — Design

Trust-layer work. Tasks 1 to 4 change what the factory pushes, where its PRs go, which guarded edit it may make, what its
PR body claims to the merge bar, and when a prerequisite counts as merged. All four touch `orchestrator/*`, which is
guarded (`orchestrator/workspace.py` `GUARD_EXTRA`). **The factory cannot deliver them.** Each one is built by hand on
`story/integration-publishing/task-<n>`, as a PR into `story/integration-publishing/integration`.

| Task | Layer | Build tier | Review |
|---|---|---|---|
| 1 PRs into `orch/<feature>/integration` | **trust layer** | deep | deep, adversarial |
| 2 The task PR ticks its own line | **trust layer** (a guarded-path exception) | deep | deep, adversarial |
| 3 A body the bar accepts | **trust layer** (the claim the bar merges on) | deep | deep, adversarial |
| 4 #407: a tick with no open PR counts | **trust layer** (resume's check) | deep | deep, adversarial |
| 5 #376: the auto-merge job skips integration heads | **trust layer** (kit auto-merge job) | standard | deep |
| 6 Slice 3 amendment | spec | session | standard |
| 7 Docs | kit and docs | standard | standard |
| 8 Live proof | docs (eval note) | session | standard |

**`.sh` files.** The G6 sections (`orchestrator/tests/sections/*.sh`), `orchestrator/tests/sections.order`'s neighbours
and G3's `tests/sections/ready.sh` are shell files, and the account's managed rule refuses agents' `.sh` edits. Every step
that edits one is marked **controller edits by hand (a managed rule)**. The session writes those red tests first, and the
builder never opens a `.sh` file. No task changes the fake `gh`: it already records `base` on `pr create`.

Merge split (#343, decision A): the session merges each task PR into the story branch at the bar (gates at head, a clean
review at head, `kit/scripts/merge_bar.py`). The maintainer merges the story PR to `main`.

## Approach ([REQ-V200-01] to [REQ-V200-10]; [REQ-V200-10]: everything else unchanged, every gate green)

| Where | What |
|---|---|
| `orchestrator/prepare.py#precheck`, `orchestrator/publish.py` (`push_platform`, `open_pr`), `orchestrator/task.py` | The integration branch: the base check, its creation, the PR base ([REQ-V200-01] [REQ-V200-02]) |
| `orchestrator/build.py` (`build`, `trust_check`), `orchestrator/prompts/builder.md`, `orchestrator/prompts/inspector.md` | The tick: written by the orchestrator, accepted by the trust check only as exactly that flip ([REQ-V200-03]) |
| `orchestrator/assemble.py#pr` | The summary-first parts, Evidence, the Review region's verdict and gates lines, and the `pr_body.py check` before the push ([REQ-V200-04]) |
| `orchestrator/resume.py#unmerged` | #407 ([REQ-V200-05]) |
| `kit/templates/github/specter-auto-merge.yml`, `kit/docs/review-loop.md` | #376 ([REQ-V200-06]) |
| `.specs/features/v090-orchestrator/design.md`, `.specs/features/v090-orchestrator/tasks.md` | The slice 3 amendment ([REQ-V200-07]) |
| `orchestrator/README.md`, `README.md`, `docs/how-it-works.md`, `kit/docs/review-loop.md`, `kit/playbooks/final-pr.md`, `tests/live/factory/README.md`, `CHANGELOG.md` | Say what the code does ([REQ-V200-08]) |
| `docs/evals/` (new note) | The live proof ([REQ-V200-09]) |

`kit/scripts/merge_bar.py` does not change: it already refuses a PR into the default branch, merges into any other base
with a merge commit, retargets stacked PRs and deletes the merged task branch.

### The flow after this story

```
driver (today the session; later the organizer, #331)
  │
  ├─ fetch the sandbox; check out origin/orch/<f>/integration if it exists, else origin/main
  ├─ specter_run.py task <f> <n> --sandbox <src> --plan <issue>
  │     precheck: HEAD == tip of orch/<f>/integration (or of main, when the branch is absent)
  │     rounds: before each commit the orchestrator ticks task n in tasks.md (platform mode)
  │     trust check: tasks.md passes only as exactly that tick
  │     assemble: summary-first body + Evidence + Review (VERDICT: CLEAN, gates at <head>) → pr_body.py check
  │     push: orch/<f>/integration created at the base when absent; then orch/<f>/task-<n>
  │     PR: --base orch/<f>/integration (a draft when not ready or the body check found something)
  │  exit 0
  ├─ python3 .specs/kit/scripts/merge_bar.py <pr> --repo <repo>   (from a clone of the base, the driver's login)
  │     provenance + pr_body.check → merge commit into orch/<f>/integration → task branch deleted → audit
  ├─ next task: its after: line now reads a ticked prerequisite on the integration tip
  └─ story done: the final PR orch/<f>/integration → main, written from final-pr.md; the maintainer merges it
```

### Calls I made (within policy; each logged here and on #368)

| Call | Why |
|---|---|
| The story's integration branch is `orch/<feature>/integration`: one spec folder is one story | specter specs one story per feature folder (new-feature.md); the factory already keys everything by feature; a second name would need a mapping no spec holds |
| The driver runs the bar between tasks with its own login; `orchestrator/` keeps no merge code | v090's human-touchpoints requirement ("the factory never merges") and G6 o13's grep stay as they are; design §7 row 3 says "a script, never an agent", and the bot's ruleset scope does not grow. The organizer (#331) takes over the driver's step |
| #407: option (a) adapted, "a tick with no open PR counts" ([REQ-V200-05]) | It keeps #157's case (a hand tick while the PR is still open) and drops the one the port creates (a closed PR whose change arrived by another reviewed merge). (b) needs more admin merges, (c) a maintainer label step per port |
| #376 is fixed in the job's `if:`, not in `ready.py` | `ready.py --pr` reads a text file and knows no head ref; the job has the ref. A skipped job approves nothing, and its revoke path never runs for a PR it never approved |
| The integration branch is created by the bot at the run's base, at push time | `precheck` creates nothing (its contract); the push is the first write that needs the base, and the base was checked against `main` there. Q3 asks whether to protect it |
| Platform mode only: offline runs keep their local bare-remote publishing and do not tick | Offline runs have no PR and no bar; [REQ-V200-10] keeps them unchanged |
| The bot's body passes `pr_body.check` on its own before the push; a finding opens a draft | A ready PR the bar then refuses is a stuck PR with no escalation; a draft escalates `decision` with the finding, as `not ready` does today |

## Tasks

Touches per task, in the orchestrator's `- **Touches:**` form. Each code task is test first: the named G6 or G3 case is
red on the base and green after. No task changes `orchestrator/specter_run.py` (448 lines, pinned) or
`orchestrator/board_view.py` (pinned). New lines stay at or under 160 characters. New trust lines carry a
`# guard: ORCH_SELFTEST_ONLY=<id>` comment, so `guards.py` reruns their case when they change. G6 ids o24 and o25 are this
story's (v180 holds o22 and o23; the organizer spec starts at o26).

### Task 1: PRs into the integration branch (trust layer)

- **Touches:** `orchestrator/prepare.py` (`precheck`), `orchestrator/publish.py` (`push_platform`, `open_pr`),
  `orchestrator/task.py` (`TaskRun.__init__`: `self.integration`), `orchestrator/tests/sections/publish.sh` (o24:
  controller edits by hand (a managed rule)), `orchestrator/tests/sections.order` (o24 after o19).
- **Base check:** `precheck` reads `refs/heads/orch/<feature>/integration` with `Platform.remote_sha`; the sandbox's HEAD
  must equal it, or `main`'s tip when it is absent. Exit 2 otherwise: `the sandbox's HEAD is not <branch> (<sha>): fetch
  the sandbox and check it out`. Still no write.
- **Creation:** `push_platform`, after the tripwire scan and before the task branch, when `remote_sha` of the integration
  ref is None: `git branch <integration> <base>` in the sandbox, then `plat.push(sandbox, integration)` (the same no-force
  one-refspec push), journaled `integration_created` (branch, head). A local `orch/<feature>/integration` left in the
  sandbox by an earlier run is reset with `git branch -f` only because the remote has none, as the task branch already
  is. A push GitHub refuses because the branch appeared meanwhile is the usual `infra` halt; the next run's base check
  sorts it out. The creation code carries Q3's line, so `sdlc-audit --debt` lists it: `shortcut: integration branches are
  as open as orch/**; add a ruleset that allows updates only through a merged PR before the factory's first repo beyond
  specter, or when a direct push to one is found`.
- **PR base:** `open_pr` passes `--base <integration>`; the `shortcut:` about `main` goes. A row-3 recovery opens its PR
  against the integration branch too; one pushed before this story, with no integration branch, fails `gh pr create`
  as any PR create does (exit 1, `pushed` journaled).
- **Test first, G6 o24 (controller edits by hand (a managed rule)):**
  - a ready run on a remote with no integration branch: `git ls-remote` shows `orch/f/integration` at the run's base,
    one `integration_created` line, the PR's recorded `base` is `orch/f/integration`;
  - a not-ready run (the draft path): its PR's base is `orch/f/integration`;
  - a remote whose integration branch is one commit ahead of `main`, the sandbox at that commit: the run dispatches; the
    sandbox at `main` instead: exit 2 naming `orch/f/integration`, no dispatch, `gh.log` holds no write;
  - existing o13 to o17 cases are checked on purpose: they now see one more push line on a fresh remote, and each is
    edited only where it counts pushes or reads the PR base. Red on the base.

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **The bot creates the branch at the run's base, at push time** | No extra step per story; the first task starts the story | One more write in the bot's existing `orch/` scope | `integration_created` in the journal; revert the PR to undo | — |
| The driver creates it before the first task | The bot pushes only task branches | A manual step per story, forgotten once per story | A run fails exit 2 until someone pushes | Production stops for a step a script can take |
| `precheck` creates it | Earliest | Breaks precheck's "before anything is created" contract, and writes before the claim | A write with no run behind it | Fails the resume table's assumptions |

**Fit:** "done when" of #368 · verdict: must. **Reversibility:** two-way; revert and PRs target `main` again.

### Task 2: the task PR ticks its own line (trust layer, Q1)

- **Touches:** `orchestrator/build.py` (`build`, `trust_check`, a new `tick(text, n)`), `orchestrator/workspace.py` (the
  `GUARD_EXTRA` comment only), `orchestrator/prompts/builder.md` (the "Don't tick" line), `orchestrator/prompts/inspector.md`
  (one line: the tick of this task is the orchestrator's), `orchestrator/tests/sections/gates.sh` (o25: controller edits by
  hand (a managed rule)), `orchestrator/tests/sections.order` (o25 after o20).
- **`tick(text, n)`:** the text with `[ ]` turned to `[x]` on the one line `task_items` reads as task n's checkbox line,
  and nothing else; None when that line is missing or already ticked. In `build.py`, not in the pinned `specter_run.py`.
- **Write:** in `build`, after the dispatch and before `self.commit`, in platform mode only: when the task worktree's
  `tasks.md` bytes equal the base's, the orchestrator writes `tick(base, n)`. A worker's own edit is never overwritten: it
  stays in the worktree and the trust check judges it.
- **Accept:** in `trust_check`, beside the D7 ratchet: when the feature's `tasks.md` is in the hits, platform mode is on,
  and its content at the head equals `tick(base, n)` byte for byte, it leaves the hits (`# guard: ORCH_SELFTEST_ONLY=o25`),
  journaled `tick` (verdict `ok`, or why not). Any other content stays a hit and halts as today (`tripwire`, or
  `guarded-task` when the Touches declare it).
- **Prompts:** agent-facing text; the maintainer runs `/writing-for-agents` on both lines once, with task 7's docs (a
  planned touch).
- **Test first, G6 o25 (controller edits by hand (a managed rule)):**
  - a ready platform run: `git show orch/f/task-1:.specs/features/f/tasks.md` differs from the base only in task 1's
    checkbox, and the journal has `tick` ok;
  - a builder fake that ticks task 2 instead, and one that changes a word in `tasks.md`: each halts `tripwire`;
  - an offline run: its diff names no `tasks.md`;
  - o20 unedited. Red on the base.

**Trade-offs:** Q1 below. **Fit:** without it no `after:` dependant ever runs on an integration branch · verdict: must.
**Reversibility:** two-way; revert and ticks come by hand again.

### Task 3: a body the bar accepts (trust layer, Q2)

- **Touches:** `orchestrator/assemble.py` (`pr`, and a helper for the summary block), `orchestrator/publish.py`
  (`push_platform`, `open_pr`: the posted text built once, checked, then posted), `orchestrator/tests/sections/publish.sh`
  (o19 cases: controller edits by hand (a managed rule)), `orchestrator/tests/sections/review.sh` (o5, checked; controller
  edits by hand (a managed rule) if a case reads the old order).
- **The summary block,** first in the body, from facts the orchestrator holds (no agent prose beyond today's screened
  Behaviour bullets):
  - `**In one line:**` the task's own words (already screened for the title) and `(task <n> of <feature>)`;
  - `- **For you:**` nothing to do now: it merges into `orch/<feature>/integration` at the bar, and the maintainer reviews
    the story's final PR;
  - a before and after table with one row: task n, open on the integration branch → built, gated and reviewed at the head;
  - `**See it in action:**` the Gates block below, each Gates-table command run in the gate container at the head;
  - `**Not in this PR:**` the advisories, in the follow-up issue, when `advisories.md` exists; else `None`.
- **Evidence:** an `### Evidence` block: the gate verdict line and the head, the review rounds and the count of findings.
- **Block order** (so a ready body holds one verdict): the summary block, What and why, Behaviour, Where to look,
  Evidence, Risk tier; then the line `<!-- pr_body:fill -->`, the Gates block, the Review block, the line
  `<!-- /pr_body:fill -->`; then ready.py's Readiness block. `pr_body.check` reads the Review scope only up to the closing
  marker, so Readiness's `- verdict: ready` is no second verdict, and `pr_body.py fill` can still rewrite the region if Q2
  (b) is picked later. `pr_text` withholds HTML comments, so code adds the two marker lines after the screen, as the
  adapter adds the bot marker; `ready.py` reads through them (comments count for nothing there).
- **Review region** (Q2 (a)): the `### Review` block gains `VERDICT: CLEAN` as its first line and ends with
  `- gates at <head>: rc 0 (run by specter-run)`. Both are written only on the ready path; a draft's Review carries neither,
  so the bar refuses it twice (a draft, no verdict). The line that writes the verdict carries Q2's limit:
  `shortcut: the factory inspector's CLEAN clears the bar for task PRs into an integration branch (bounded by o5's tier
  halt and the final PR's review); move to a driver review (Q2 (b)) when a final review finds a defect a task's inspector
  passed, or before the factory's first repo beyond specter`.
- **Self-check, on the exact posted text with the head:** `push_platform`, before the push, builds the text `open_pr`
  will post (`self.body(...)` of pr.md, so cut at `BODY_MAX`, plus the marker line) and calls the base's
  `pr_body.check(body, head)` in an isolated child, as `Workspace.guarded` runs the base's `tiers.py` (`-I -B`, cwd the
  base's `.specs/kit/scripts`, `ENV_ALLOW` only). `open_pr` posts that same text. A finding: `self.stop` is a `decision`
  Halt `not ready: pr_body: <first finding>`, so the PR opens as a draft and escalates, as `not ready` does. A child that
  fails or a missing `pr_body.py`: the same, with the reason. This fails closed on purpose: an inspector row whose first
  cell is `blocker` and that `ready.py` downgraded (fields missing) makes a ready verdict a draft, as does a body cut at
  `BODY_MAX` through its region.
- **Test first (G6 o19, controller edits by hand (a managed rule)):** a ready run's body passes `pr_body.check(body, head)`
  (the kit module, imported with the head); a spec whose cited REQ cell holds `<the limit here>` opens a draft whose body
  starts `**Not ready:** pr_body:`. o5 and o19 cases that read the old block order are checked and edited on purpose.
  Red on the base.

**Trade-offs:** Q2 below. **Fit:** without it the bar refuses every factory PR · verdict: must.
**Reversibility:** two-way. `shortcut: a spec whose quoted REQ cell holds a <...> placeholder makes every task PR of the
feature a draft; quote REQ cells in code spans when a run hits it.`

### Task 4: #407, a tick with no open PR counts (trust layer)

- **Touches:** `orchestrator/resume.py` (`unmerged`), `orchestrator/prepare.py` (the refusal's message), `orchestrator/tests/sections/reconcile.sh`
  (o17j: controller edits by hand (a managed rule)).
- `unmerged` lists a ticked prerequisite only when its `orch/` PRs include an open one and no merged one. The docstring
  says why: under the integration branch a tick reaches the base only with its task PR's merge (task 2) or through another
  reviewed merge (a port); a still-open PR means its change may land later, which is #157's case. The message names the
  open PR.
- **Test first, G6 o17j (controller edits by hand (a managed rule)):** the `for st in OPEN CLOSED` loop splits: OPEN still
  exits 2 naming task 1; CLOSED now dispatches (red on the base). MERGED and the DECISION case unedited.

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **(a) adapted: only an open PR blocks** | Fixes #407 with one condition; keeps #157 | A PR closed unmerged and then hand-ticked counts: the maintainer's tick is the record | The refusal names the open PR | — |
| (b) Admin-merge every scratch-copy PR before the port | No code | An admin bypass per task, which D1 kept for in-run dependants only | More bypass writes on the scratch copy | Widens the bypass for bookkeeping |
| (c) A maintainer label on the ported PR, read by `unmerged` | Explicit | A maintainer step per port, a new label, a new read | One more hold-like state | A human step for what git already shows |

**Fit:** #407's "decide in a spec" · verdict: must (R3 run 3 and later runs hit it). **Reversibility:** two-way.

### Task 5: #376, the auto-merge job skips integration heads

- **Touches:** `kit/templates/github/specter-auto-merge.yml` (the job's `if:` and the header comment),
  `kit/docs/review-loop.md` (step 5, the `none` list), `tests/sections/ready.sh` (14b: controller edits by hand (a managed rule)).
- The job's `if:` gains `!endsWith(github.event.pull_request.head.ref, '/integration')`. review-loop.md's `none` item 3
  says the job never runs for a PR whose head is `<prefix>/<story>/integration`: that is a final story PR, merged by the
  maintainer with a merge commit (`final-pr.md`).
- **Test first, G3 14b (controller edits by hand (a managed rule)):** the job's `if:` line names `head.ref` and
  `/integration`. Red on the base.

**Fit:** #376's "done when" · verdict: must (a squashed final PR loses the task history). **Reversibility:** two-way.

### Task 6: the slice 3 amendment (spec only)

- **Touches:** `.specs/features/v090-orchestrator/design.md` (an amendment block at the top of "Slice 3"),
  `.specs/features/v090-orchestrator/tasks.md` (one line on tasks 17, 18, 19 and 21).
- The block, dated, citing this spec and design §7 row 4:
  - **Base and tip.** Every "main tip" in slice 3 reads "the integration branch's tip" (`orch/<feature>/integration`); the
    tip gate gates that tip.
  - **Queue (O15, O20).** At most one ready bot PR per integration branch; every other a draft until gated on that tip. The
    bar refuses drafts, so the order holds; the driver runs the bar, never the maintainer per task.
  - **Lock (O19).** One batch per integration branch (`locks/integration-<owner>-<name>-<feature>.lock`); `task --plan`
    refuses while a bot PR into the same integration branch, other than a labelled draft, is open.
  - **Ticks (O3, O13).** Each member's PR ticks its own line (this spec, task 2). Task 19's tick PR is dropped, and O13
    becomes "the next batch forms when every member is merged or escalated". The formation rule adds one overlap: two tasks
    whose checkbox lines are adjacent in `tasks.md` (git conflicts on adjacent changed lines).
  - **Task 21** reads "merged at the bar by the driver, one at a time, with `batch` run after each".
- **Test:** G4 (spec_lint, citations).

### Task 7: docs

- **Touches:** `orchestrator/README.md` (line 8's "Today" sentence, the no-merge note, "Push and PR", the #157 paragraph),
  `README.md` (the "Today" sentence), `docs/how-it-works.md` ("The merge"), `kit/docs/review-loop.md` (the "Today the
  orchestrator still opens every PR" sentence), `kit/playbooks/final-pr.md` (a factory story's head is
  `orch/<feature>/integration`; step 7: delete it after the merge), `tests/live/factory/README.md` (sections 4 and 5),
  `CHANGELOG.md`.
- Recipe section 1: before the push of `HEAD:main`, delete every `orch/*/integration` branch on the scratch copy from the
  maintainer's login (`git ls-remote origin 'refs/heads/orch/*/integration'`, then one `git push origin --delete <ref>`
  each), so no run builds on an earlier run's integration tree that lacks specter's later changes and ticks.
- Recipe section 4: the driver checks out `origin/orch/<feature>/integration` when it exists, else `origin/main`, and
  after each exit 0 runs `merge_bar.py <pr> --repo <scratch copy> --skip-track` from a clone of the base, then fetches.
- Recipe section 5: D1's step 4 (admin-merge for an in-run dependant) goes, since the bar merges task PRs into the
  integration branch. The port is per story and has a named base: the scratch copy's integration diff lands as one task PR
  into a specter story branch `story/<slug>/integration` (cut from specter's `main`), merged there at the bar; the
  maintainer then merges that story's final PR to specter's `main` (`merge_bar.py` refuses a PR into `main`). The scratch copy's
  final PR is closed unmerged. Of the #407 trap paragraph one line stays: close a ported scratch-copy task PR, since an open one
  blocks its dependants (#157).
- `orchestrator/README.md` names who ticks a DECISION task on an integration branch: it has no PR, so the maintainer
  ticks it by a commit or PR into `orch/<feature>/integration` (that branch has no ruleset, Q3), and dependants wait
  until then.
- **Test:** G4 and the `git grep` of [REQ-V200-08].

### Task 8: live proof (no code)

- **Touches:** `docs/evals/2026-12-<dd>-v200-integration-live.md` (new), a comment on #368.
- On a scratch copy of specter, the container runtime up only for the run, the real bot:
  1. A throwaway fixture feature on the scratch copy's `main` (added by the run's admin push, recipe section 1), two one-line
     doc tasks, task 2 `after: 1`, no integration branch yet.
  2. `task <fixture> 1 --plan`: expected `integration_created`, a PR into `orch/<fixture>/integration`, exit 0.
  3. `merge_bar.py <pr> --repo <scratch copy> --skip-track`: exit 0, a merge commit on the integration branch,
     the task branch deleted.
  4. Fetch, check out the integration tip; `plan <fixture>` reads task 2 as ready (the merged tick). Run it; bar it.
  5. The final PR from `orch/<fixture>/integration` into `main`, written from `final-pr.md`, with a final review at the
     head; `pr_body.py check --pr <n>` exit 0. The maintainer may merge or close it (a scratch copy).
- Task 8 is done only with step 3's exit 0 on a factory-written body. If the bar refuses, the note records the refusal,
  the cause is fixed in a task PR, and the run repeats on a fresh fixture.

### Task 9: the story PR

The final PR to `main`, summary first. The maintainer merges it. Under "Where to look": `orchestrator/build.py`'s tick
acceptance (task 2), the Review region the bot now writes (task 3), and `unmerged` (task 4).

## Trade-offs

Per task above, and Q1 to Q3 below. For the story:

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Integration branch per feature, the bar run by the driver, the bot's body bar-shaped** | Meets "done when" with no new merge code in `orchestrator/` and no bar change; one final PR per story | The driver runs one bar command per task until the organizer exists | `integration_created`, `tick`, the bar's own output and audit; one revert per task | — |
| specter-run calls `merge_bar.py` itself after the push | No driver step | The bot's token merges: v090's no-merge requirement, G6 o13 and the Guardrails row change, a rule change on your reserved list | Merge failures inside a task run, exit 3 semantics mixed with escalations | A rule change this story does not need; the organizer can drive the bar |
| Keep PRs on `main`, tick and merge by hand | No work | Every task PR is yours to merge, the model the operating model rejected | — | Rejected by the maintainer on 2026-12-04 |

**Fit:** #368 is next story 2 of design §8, and R3 run 3 needs #407 · verdict: must (1 to 5), prio (6, 7, 8).
**Reversibility and future look:** two-way doors. The organizer (#331) replaces the driver's bar step and writes the
final PR; slice 3 (#332) builds on the amended base, queue and lock.

## Trust analysis

- **What the bot can now write.** One more ref, `orch/<feature>/integration`, created once at a base the run checked
  against `main`, through the same no-force push. It never pushes to it again: later changes reach it only through a PR the
  bar merges. Q3 asks whether a ruleset should make that a platform rule.
- **What decides a merge.** The bar, unchanged: provenance (the gates block and `reviewed at` agree with git at the head)
  and `pr_body.check`. The bot's body now carries `VERDICT: CLEAN` and the gates line, written by orchestrator code from
  the inspector's verdict and the gate run, never from agent prose. As `provenance.py` says, "whoever writes the body
  writes the SHAs": the bar trusts the factory's inspector and gate container, which is Q2. Its bounds: the bar refuses a
  PR into the default branch, so this CLEAN never reaches `main`; o5's halt (`review.py`) stops a run whose inspector tier
  is below the reviewer the risk label asks for; trust-layer tasks halt `guarded-task` and never come through the factory;
  and the final PR gets a fresh deep review at its head before the maintainer merges. Task 3 logs it as a `shortcut:`.
- **The guarded-path exception.** The tick passes the trust check only as one exact text, computed from the base by the
  orchestrator; a worker's edit to `tasks.md`, even of another checkbox, still trips. It is the D7 ratchet's pattern.
- **#407.** A ticked prerequisite with a closed PR now counts. A tick on an integration branch comes only from a merged
  task PR (task 2) or a writer of that branch; on `main` only the maintainer writes (O9). The case #157 guards, an open
  PR, still blocks.
- **The final PR.** Every task's diff reaches `main` only through the maintainer's merge of the final PR, after a final
  review at its head; the auto-merge job can no longer take that merge (#376).
- **Unchanged.** No merge, approve, close or delete call in `orchestrator/` (G6 o13), `Platform.api`'s routes, resume's
  rows, and the bar's code.

## Proof

| Claim | Fake run (gate) | Live run |
|---|---|---|
| A task PR targets the integration branch, created when absent | G6 o24 | Task 8 steps 2, 4 |
| A merged task makes its dependant ready | G6 o25 (the tick) | Task 8 step 4 |
| A factory body passes the bar | G6 o19 (`pr_body.check` with the head) | Task 8 step 3 (`merge_bar.py` exit 0) |
| A ported prerequisite no longer blocks | G6 o17j | — (R3 run 3's ports) |
| A final story PR is never auto-merged | G3 14b | — (no Actions in specter) |
| A final story PR follows `final-pr.md` | — | Task 8 step 5 |

## Tests

- Task 1: G6 o24. Task 2: G6 o25, o20 unedited. Task 3: G6 o19, o5 checked. Task 4: G6 o17j. Task 5: G3 14b.
  Tasks 6 and 7: G4. Task 8: the live run, by hand, not a gate.
- Every task: `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured). One section first:
  `ORCH_SELFTEST_ONLY=o24 sh orchestrator/selftest.sh`.

## Rollout / rollback

Specter-run changes for every platform run after the merge; projects get the auto-merge template fix and the doc text on
upgrade (`kit/docs/upgrading.md` already says a template is re-copied by hand). The first production use is the next R3
run: its plan names the integration branch and the bar step per task. Rollback: revert the story merge; PRs target `main`
again and ticks come by hand.

## Spec and doc impact

- v090 design "Slice 3" and tasks 17, 18, 19 and 21 (task 6).
- The operating-model design's inventory rows 2 and 4 ("code: next story", "spec amendment: next story") are history and are
  not edited; the story PR links them.
- `sections.order` is edited by v180 too (o22, o23): a one-line merge conflict, resolved by keeping both.

## Open questions

| # | Question | Options | Recommendation | Why |
|---|---|---|---|---|
| Q1 | How does a merged task get ticked on the integration branch? | (a) the task PR ticks its own line: the orchestrator writes the flip, the trust check accepts exactly that text (task 2); (b) the ready set counts a task whose `orch/` PR merged into the integration branch as done, and the final PR ticks every line in one commit; (c) slice 3's tick PR, one per task or batch, merged at the bar | (a) | (a) ships the tick with the code it records, so `tasks.md` on every branch tells the truth and `ready_tasks` does not change; it replaces O3's tick PR (a decision of 2026-12-03, so yours). (b) adds a platform read to the ready set (and `plan` offline cannot see it) and leaves the branch's `tasks.md` stale until the end. (c) needs a review per tick PR for the bar (`VERDICT: CLEAN`) and one more merge per task |
| Q2 | Whose review clears the bar on a factory task PR? | (a) the factory's own inspector: the bot writes `VERDICT: CLEAN` and the gates line from its ready verdict and gate run (task 3); (b) a fresh-context review by the driver at the head, written in with `pr_body.py fill`, the bot writing the summary block only; (c) (a), plus the driver's re-gate in Docker before each bar run (the R3 recipe's step 5.1) | (a), as `shortcut:` with a trigger (task 3: move to (b) when a final review finds a defect a task's inspector passed, or before the factory's first repo beyond specter) | The approved model makes the inspector the inspection station and the final PR's deep review the second look; (a) is what lets a story run without a session per task. (b) costs a review per task PR (about the inspector's cost again) and a session step the organizer would have to drive. (c) keeps a host re-gate that measures the gate container, not the change: keep it in R3 as a measurement, not as a merge input |
| Q3 | Who creates the integration branch, and is it protected? | (a) the bot creates it at the run's base (task 1); `orch/**` stays as open as today, and the final review reads every commit; (b) as (a), plus a ruleset on `refs/heads/orch/*/integration` that allows updates only through a merged PR (one repo setting, yours; a live probe that the bot can still create the branch); (c) the driver creates it per story, with (b)'s ruleset, and the bot never creates it | (a) now, `shortcut: integration branches are as open as orch/**; add (b)'s ruleset before the factory's first repo beyond specter, or when a direct push to one is found` | (a) needs no setting and matches today's hand-run `story/*/integration` branches, which are unprotected too. (b) makes "only the bar moves it" a platform rule instead of a code habit, for one setting and one probe. (c) adds a manual step per story for the same protection |
