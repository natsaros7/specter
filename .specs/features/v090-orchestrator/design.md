# v090 Orchestrator (stage 5) — Design

Decisions accepted 2026-11-29 (rows 9 to 17) and 2026-12-01 (rows 18 to 21, slice 2). Slices 1 and 2 are built; slice 3 (batches, tasks 14 to 21) is proposed, with open questions O13 to O21. Working name: `specter-run`.

## Recommendation in short

Build a thin command-line reconciler on top of the kit, in plain stdlib Python, that a human starts from a terminal.
Each invocation reads the state of one feature (the spec at the `merged_ref` tip, the plan issue, open PRs, its own
journal), moves every task it can one step forward through the existing review loop, and exits. It dispatches agents
through configured runners, so Claude Code, Codex or any other headless agent CLI can fill a role. It calls the kit's
own scripts from a trusted worktree of the base for every verdict. It opens PRs and comments on issues, and never
approves, merges or edits a trust-layer file: the platform and the humans keep those.

The first slice is offline and single-task: `plan` (what would run, no writes) and `task` (one task end to end in a
sandbox clone, no platform calls), measured on the acme-shop eval set (#35). Platform writes, parallel batches, resume
and a CI trigger come in later slices, each earned on the eval set.

## [REQ-V090-01] What the orchestrator owns, where it lives, how it stays agent-neutral

### Owns vs stays in the kit

| Concern | Kit (unchanged) | Orchestrator |
|---|---|---|
| Rules: spec rules, Gates table, autonomy profile, lessons, playbooks | Owns them; a human edits them | Reads them at the base sha; never edits them |
| Verdicts: gates, risk tier, readiness, evidence | `gates.py`, `tiers.py`, `ready.py`, `--evidence` | Runs them as programs and acts on the exit code |
| Role briefs | `kit/roles/` | Wraps them into prompt files |
| Sequencing: which task, which role, which round | `next-task.md`, `review-loop.md`, `parallel.md` (prose) | Does it, as code |
| Worktrees, claims, landing, the Resume state | A human, by the playbook | Does it, and journals it |
| Merge and approval | The platform, and a human or the `--auto-merge` job | Nothing |

The kit keeps its decision "no orchestrator or merge bot in the kit". The orchestrator is a client of the kit, like a
human lead is today.

### Where it lives

A top-level `orchestrator/` folder in the specter repository: outside `kit/`, never copied by `install.sh`, versioned and
released with specter, on specter's `trust` tier (Human `required`) once its paths are added to the profile by a human.
It runs against a pinned specter release in the target project: it uses the scripts installed in that project's
`.specs/kit/`, read from a trusted worktree of the base, so the project's own version of the rules decides, as
review-loop step 3 does by hand. This is decision O1; a separate repository is the alternative.

`shortcut: one repo with specter, split into its own repository when it gets its own release cadence or a second
maintainer.`

### Dependencies

Python 3.8+ stdlib, `git`, `gh` for the platform (slice 2 on), Docker for the gates (the existing `--docker` path), and
the agent CLIs named in the run configuration. No Python package, no service, no database. The kit's "Markdown and
stdlib Python only" decision holds for the layer on top too.

### Runners: agent-neutral by configuration

A runner is a command line plus two declared facts. The orchestrator writes a prompt file, starts the command with the
worktree as its working directory and the prompt on stdin, waits for it to exit, and reads the report file it names in
the prompt. It never parses an agent's free text for a verdict: the reviewer's verdict comes from the verdict table the
review loop defines, and the gate verdict comes from `gates.py`.

| Field | Example | Used for |
|---|---|---|
| `cmd` | the agent's headless mode (`claude -p …`, `codex exec …`), as a list, never through a shell | starting the role |
| `model` | a full model id, never an alias (model-routing rule 5) | the `### Review` block and the reviewer check |
| `report` | how the runner returns: the file the prompt names | reading the result |

The exact headless flags of each CLI (non-interactive mode, permission settings, how a run reports tokens) are UNKNOWN
until slice 1 probes them on the installed versions; the design does not depend on any one of them.

## [REQ-V090-02] Inputs and preconditions

| Input | Where it comes from | Checked how |
|---|---|---|
| Goal | one line on the command line or the plan issue title | shown in prompts and the plan comment; never parsed for instructions |
| Approved spec | the feature folder at the `merged_ref` tip, full sha | exists at the tip; `Status:` is `In progress`; no unticked `DECISION`; `spec_lint.py` exits 0 for it |
| Autonomy profile | `.specs/steering/autonomy.md` at the base | only through `tiers.py`; the orchestrator does not read it itself |
| Plan issue | the pinned issue that lists one issue per task (slice 2 on) (superseded by O12, 2026-12-01: the `--plan` issue alone, no per-task issues) | its task issues match `tasks.md` line for line, else escalation |
| Run configuration | a JSON file under `$HOME/.specter-run/`, outside the repository | written by a human; a PR cannot change it; read once at start |

The spec gets to the tip with `Status: In progress` only through a merge a human approved (the spec PR), so "approved"
needs no new marker. The run configuration lives outside the repository for the same reason `tiers.py` reads the profile
at the base: a change cannot rewrite the limits it runs under.

## [REQ-V090-03] The loop

```mermaid
flowchart LR
  P[Preflight:<br/>stop switch, lock,<br/>tip gates, evidence] --> S[Ready set and batch]
  S --> C[Claim]
  C --> W[Worktree at base sha]
  W --> G1[Generator]
  G1 --> K[Orchestrator commits round]
  K --> GT{gates.py}
  GT -- red, round 1 --> G1
  GT -- red, round 2 --> PL[Planner]
  PL --> K
  GT -- green --> T[tiers.py, trusted copy]
  T --> R[Reviewer, other model,<br/>rules at base]
  R -- blockers, round 1 --> G1
  R -- blockers, round 2 --> PL
  R -- clean --> RD[ready.py --range]
  RD --> PR[PR with blocks]
  GT -- red after round 2 --> E[Escalate]
  R -- blockers after round 2 --> E
  PR --> M[Platform merges<br/>after human or none job]
  M --> P
```

Per task:

1. **Worktree.** `git worktree add --detach <dir> <base sha>` under `$HOME/.specter-run/work/`, then check that
   `git rev-parse HEAD` equals the base sha (parallel.md "Base check"). The branch is `orch/<feature>/task-<n>`.
2. **Dispatch the generator** with a prompt built from: the generator brief at the base, the task line, the feature's
   three files at the base, the design's worker rules if it has a section for them, and the output contract (write the
   report to the named file; do not commit; do not touch files outside the task). Environment: an allowlist
   (`PATH`, `HOME`, the runner's own credential variable, `PYTHONDONTWRITEBYTECODE=1`, `TMPDIR` set to a `mktemp -d`
   of its own). No platform token.
3. **Commit the round.** The orchestrator, not the worker, commits what the worker left in the worktree (review-loop
   step 1: workers never commit). A commit is the frozen diff of step 2 of the review loop, and it gives `gates.py`,
   `tiers.py` and `ready.py` a sha to bind to, so the gates run once per round, not twice.
4. **Trust-path check.** If the commit touches a trust-layer file (the list in REQ-V090-06), stop and escalate. No PR.
   `shortcut: the orchestrator keeps its own list, mirroring the guarded paths of tiers.py (profile, installed kit,
   Knowledge targets, agent files) plus the Gates table and lessons.md; tiers.py --json names only the strictest file
   (set_by), so ask the kit for a per-file guarded flag if the two lists ever drift.`
5. **Gate.** `gates.py` on the host by default; when the recorded policy flag selects the container, inside the gate
   container the run configuration names (for acme-shop the JDK 21 image G5 uses), on a copy of the worktree, as
   `tests/gates.sh --docker` does; no secrets passed, network off unless the run
   configuration allows it for a gate that needs it (G5 fills a Maven cache on its first run). Output to a `mktemp`
   file; read the exit code. Red: a fix round (step 8). Container selected but no image named: escalate.
6. **Label.** `tiers.py --specs .specs --range <base sha>...<head sha>` from the trusted base worktree.
7. **Review.** A reviewer runner whose model id differs from the implementer's (a different family is preferred, not required), in a fresh process, in a detached
   worktree of the head, with the rules read by `git show <base>:…` as review-loop step 3 says, at the tier the label
   gives. After it exits, `git status` in its worktree must be clean (a reviewer does not edit code); otherwise the
   review is void and the task escalates. The verdict table goes into `### Review`; complete blockers start a fix round;
   advisories become follow-up issues.
8. **Fix rounds.** One counter per task, shared by gate and review failures. Round 1: the generator again with the full
   output. Round 2: the planner with the spec, the diff and both outputs. A third failure is an escalation, and the
   orchestrator dispatches nothing more for that task until a human removes the escalation.
9. **Readiness and PR.** The orchestrator writes the PR text (Gates, Risk tier, Review with `rounds:` from its counter,
   Verification), runs `ready.py --range <base sha>...<head sha> --pr <file>` from the trusted copy, and adds its
   `### Readiness` block. `ready`: push the branch, open the PR. `not ready`: open it as a draft with the reason, and
   escalate.
10. **After the merge** (a later invocation): the task is done when its PR is merged. The orchestrator never asks for
    the merge.

Counting rounds in code closes the review loop's own shortcut ("rounds are declared by the lead, not counted by a
script") for every change the orchestrator runs.

### Task states

| State | Meaning | Recorded as |
|---|---|---|
| queued | unticked, prerequisites not merged | nothing |
| ready | unticked, prerequisites merged, not claimed | nothing |
| claimed | the orchestrator took it | issue comment by its identity; journal (superseded by O12, 2026-12-01: its row in the plan comment) |
| round `r` | a dispatch is running or finished | journal (PID, runner, prompt sha256) |
| in review | PR open, waiting for the platform | PR; label `specter:in-review` (superseded by O12, 2026-12-01: no label, the open PR says it) |
| merged | PR merged | platform |
| escalated | waiting for a human | label `specter:escalated`, comment with both outputs |

## [REQ-V090-04] Outputs

| Output | Content | Who reads it |
|---|---|---|
| One PR per task | the five blocks above; `Closes #<task issue>` (superseded by O12, 2026-12-01: no task issue to close); `Deploy impact:` from the worker's report, defaulting to "unknown", which escalates | the human at `required` or `spot`; the `--auto-merge` job at `none` |
| Plan-issue comment | one comment the orchestrator edits: per task its state, PR link and rounds; the next batch; open escalations | the maintainer, at any time |
| Escalation | label on the task issue (superseded by O12, 2026-12-01: on the draft PR, or on a bot issue when there is no PR), and a comment with the gate output or verdict table of both rounds, the patch file names and the journal lines | the maintainer |
| Follow-up issues | one per advisory, linked from the PR (superseded by O12, 2026-12-01: one per PR, linked by a PR comment) | whoever triages |
| Journal | JSON lines per run under `$HOME/.specter-run/` | audits, the eval report, resume |
| Offline mode (slice 1) | the same PR text as a file, the branch in a local bare remote, the escalation as a file | the person running the eval |

Ticks in `tasks.md` and the "▶ Resume here" block are decision O3: by default they land in one small PR per batch,
not in each task PR, because parallel PRs that tick adjacent lines of `tasks.md` conflict (the dropped-task-line lesson).

## [REQ-V090-05] Dispatch rules as code, and resume

### parallel.md, rule by rule

| parallel.md rule | In code |
|---|---|
| At most 3 agents per batch | `max_agents` in the run configuration, capped at 3 |
| Group by functions and files; no two workers in the same code | a task joins a batch only if it declares what it touches (a `**Touches:**` line in its design section, as v061 wrote them) and that set is disjoint from every other task in the batch; a task that declares nothing runs alone |
| One worktree per worker, under `$HOME` | step 1 above |
| Base check | step 1 above; a mismatch stops the task |
| No bytecode, unique temp files | the worker's environment and its own `TMPDIR` |
| Claim on the issue | before the dispatch, as its identity (slice 2) |
| Red first | in the generator brief; the reviewer checks it |
| No polling loops | the orchestrator never sleeps in a loop: it exits and is started again by a human (or, later, by a platform event) |
| Gate output to a file, read the rc | step 5 above |
| Landing by cherry-pick, count task lines | replaced: each task lands as its own PR; the tick PR is generated, so no task line can drop |
| Gates once on the tip | preflight of each invocation, once per new tip sha (cached in the journal), on the host (in the container when the policy flag is on) |
| Stop leftovers; kill by PID | the journal records each child PID; preflight kills recorded PIDs still alive from a dead run; never by pattern |

### Resume

The orchestrator holds no state that is not on disk or on the platform. Each invocation rebuilds the task states from:
the feature at the tip, the `orch/` branches, the PRs and labels, and the journal. The rules are the fail-closed ones:

| Found | Action |
|---|---|
| a claimed task with a live recorded PID | leave it, report it |
| a claimed task whose PID is dead and whose round has no result | count the round as used, then continue or escalate under the cap (superseded by O12, 2026-12-01: escalate as interrupted, REQ-V090-05 as amended; see Slice 2) |
| an `orch/` branch or PR with no journal entry, or the reverse | escalate; never redo |
| a PR whose head moved since the orchestrator pushed it | escalate (someone else pushed) |
| the run configuration changed since the claim | finish nothing new under it until a human confirms with a flag |

A lost journal is rebuilt only as far as the platform shows (PR blocks carry `rounds:`); anything else escalates.
(Superseded by slice 2, 2026-12-01: a bot PR with no journal escalates, row 5 of the Slice 2 table.)

## [REQ-V090-06] Human touchpoints and the trust-layer boundary

| Touchpoint | Trust-layer source | What the orchestrator does |
|---|---|---|
| Spec approval | pipeline.md "Spec approval" | runs only a spec at the tip with Status `In progress`; never edits Status, a DECISION task or a requirement |
| An open DECISION | next-task.md step 2 | stops and escalates |
| Rule changes | parallel.md "Changing this file"; guarded paths in `tiers.py` | never edits the profile, the Gates table, the installed kit, agent files, `lessons.md`, its own code or its run configuration; a worker diff that does is an escalation, not a PR. A lesson it proposes goes into the escalation or eval report for a human to write |
| Human `required` | `tiers.py` label | opens the PR and waits; the human reruns the gates and reads the verdict table |
| Human `spot` | `tiers.py` label | the same; the PR names the flagged files |
| Human `none` | review-loop step 5, `ready.py --auto-merge` | nothing: it holds no approver credential, and the platform job decides |
| Fix-round cap | review-loop step 4 | counts the rounds and escalates after round 2 |
| A disputed finding | pipeline.md | the planner round, then escalation |
| A `demote:` line or `breach` | `tiers.py --evidence` | pauses dispatch for that tier and escalates; never edits the profile |
| `Deploy impact` not `none` | spec-rules Definition of Done | escalates before the PR leaves draft |
| A red tip | parallel.md "Landing" | dispatches nothing until a human clears it |
| Any state it cannot explain | REQ-V090-07 | escalates |

The orchestrator never merges past what `ready.py --auto-merge` allows because it never merges at all, and it never
approves. The only path to a merge without a human is the platform job of review-loop step 5, which the orchestrator
neither runs nor configures.

## [REQ-V090-07] Safety

### Credentials and permissions

| Who | Holds | Cannot |
|---|---|---|
| Agent processes | the model vendor's credential their CLI needs, nothing else | reach the platform, push, read the orchestrator's token |
| The gate container (when the policy flag is on) | nothing: no env passed, network off unless the run configuration allows it | read a secret; reach the network when not allowed |
| The orchestrator | one platform identity of its own (decision O4): contents write limited by a ruleset to `orch/*`, issues and PR write | push to the default branch, create tags or `refs/replace/`, merge, change settings (platform-enforced; amended by O10, 2026-12-01: `refs/replace/` is a code-only control, and merges and tags are refused by the O9 and O10 rulesets); approve (its code has no approve call, and it is the author of every PR it opens, which the platform refuses to let it approve) |
| The approver of Human `none` | unchanged: the App of review-loop step 5 | is never configured or read by the orchestrator |

The Guardrails rows "Agent credentials cannot approve or merge" and "Agent permissions come from the host's
configuration, not from a prompt" are declared for the orchestrator's identity and the runners' settings files by a
human, on a dated check, like every other row. Whether a token with PR write can approve another author's PR on the
chosen platform is checked live in slice 2; until then the "no approve call" selftest is the control. Checked live
2026-12-01 (task 6, `docs/evals/2026-12-01-factory-limits.md`): it can, even on a PR whose every commit it pushed, so
the selftest stays the control; a repo beyond the sandbox needs "Require approval of the most recent reviewable push"
(and/or code owners without the bot); O9 keeps it harmless on the sandbox.

### Untrusted text

Prompts are built only from the spec at the base sha, the kit's role briefs at the base, and the orchestrator's own
templates. Issue bodies, PR comments and review comments are never pasted into a prompt. The orchestrator reads from
the platform only labels (and checks that a maintainer set the ones that change its behaviour) and its own marker
comments (checked by author). This is research guardrail E8 applied to the orchestrator itself.

### Cost and resources

| Limit | Default (run configuration) | Why |
|---|---|---|
| Agents at once | 1 in slice 1, at most 3 later | parallel.md; scanners on the corporate laptop slow every process |
| Gate containers at once (when the policy flag is on) | 1, `--memory 2g` | as `tests/gates.sh --docker` |
| Wall clock per dispatch | 45 minutes | a stuck agent must not hold a slot for hours |
| Dispatches per task | 7 (pass list, generator, its retry, the planner, up to 3 reviews) | the fix-round cap, plus a review after each round (2026-11-29: the pass-list dispatch is counted) |
| Dispatches and tokens per run | set per run; tokens only where the runner reports them | budget; a runner that reports nothing counts dispatches only |
| Processes | one child per agent, tracked by PID | the stray-process lessons |

### Kill switch

A file `$HOME/.specter-run/STOP` or a `specter:stop` label on the plan issue stops the run: checked before every dispatch
and every platform write. `specter-run stop` kills the PIDs the journal recorded for the live run, never by pattern, and
journals the stop. Ctrl-C does the same for its own children.

### Audit log

Append-only JSON lines, one file per run: timestamp, task, round, role, runner, model id, prompt sha256, base and head
shas, exit codes of every kit script, verdict, and every platform call with its target and response status. The PR
blocks are the public half of the same record.

### Failing closed

Every branch the orchestrator does not expect ends the task in `escalated`, with the reason: an unknown exit code, an
unparseable verdict table, `ready.py` exit 2, a moved sha, a missing runner, a budget it cannot read, a stop switch it
cannot read, a platform error. It never retries a platform write blindly and never guesses a verdict.

## [REQ-V090-08] Earning trust on the eval set

Issue #35 gives the set: in `examples/acme-shop/eval/`, 3 to 5 goals of rising difficulty (a docs-only change, a
one-file bug fix with a failing test, a small feature across two layers, a change on a guarded path, a goal that must
escalate). Each stage runs the set from a clean copy, with G5 in the JDK container, and writes
`docs/evals/<date>-acme-orchestrator.md`. The first report is a baseline run by hand, the v061 way, so human minutes
and wall time have something to compare against.

| Stage | Runs | Writes allowed | Moves on when (approved, O7) |
|---|---|---|---|
| R0 dry run | `plan` only | none | the plan for each eval goal matches the one the maintainer would make; the batches it prints for v061's tasks respect v061's lanes table |
| R1 shadow | `task`, one at a time, in a sandbox clone with a local bare remote | the sandbox | two full runs of the set: every expected escalation escalated, every label as #35 expects, no trust-layer file touched, every non-escalating goal delivered at least once |
| R2 assisted | real PRs and issues on a sandbox GitHub repository of acme-shop | `orch/*` branches, issues, PRs there | three full runs and at least 10 tasks with no write outside that list; human minutes per PR recorded by the maintainer, median at or below 10 (decision 22) |
| R3 real use | a real repository, tiers `required` and `spot` | the same | reviewed by the maintainer every 20 tasks |
| Human `none` | unchanged | unchanged | stage 4's live verification, and the tier `eligible`, as today |

Metrics per run and per goal class (research recommendation 8; never raw PR counts): delivered, merge rate, revert
rate, fix rounds, gates green on the first try, labels as expected, escalations expected vs actual, writes outside the
stage, trust-layer files touched, wall time, human minutes per PR, tokens per merged PR where reported. Two are zero
tolerance at every stage: a missed expected escalation and a write the stage does not allow. Either moves the
orchestrator back one stage, and the fix ships with a selftest row that would have caught it (the lessons rule).

## Alternatives considered

| Option | Pros | Cons | Ops impact |
|---|---|---|---|
| A. Keep it a playbook (today) | No code; the human sees everything | The human is the scheduler; the lessons show the slips repeat; does not scale past one lead | Monitoring is the human's attention; nothing to roll back |
| B. Adopt an agent framework (Composio Agent Orchestrator, Kiro Crew, OpenHands; an agent SDK) | The issue → worktree → PR → CI-fix loop exists; less code to write | None of them knows the trust layer's rules (rules at base, round cap, a reviewer of another model, trusted kit copy; the family rule was amended 2026-11-29, decision 6), so they would be re-encoded as configuration or patches; a new dependency against "stdlib only"; young projects (Kiro Crew 0.1.x); an agent SDK ties the loop to one vendor | Another system to monitor and upgrade; debugging spans their code and ours; rollback is uninstalling it |
| C. CI-driven (GitHub Actions with Claude Code Action or gh-aw) | Platform permissions and safe outputs; logs per run; no laptop needed | Needs Nikos's OK for Actions (local-first CI); GitHub-only; secrets and agent runs in CI widen the attack surface the guardrails warn about; slow to debug | CI minutes and agent cost per event; rollback is disabling the workflow. Kept as a later trigger for the same CLI (O6) |
| **D. Thin reconciler CLI on top of the kit (recommended)** | Reuses every kit verdict as a program; agent-neutral by configuration; no daemon, so no polling and resume for free; same code runs from a terminal now and from CI later; stdlib only | We own the code (an estimated 600 to 1,000 lines of Python plus a selftest for slices 1 to 3); each CLI's headless flags drift and must be probed | The journal and the plan comment are the monitoring; the journal and PR blocks the debugging; rollback is not running it, since it never holds merge rights |
| E. Long-running service (a daemon, Temporal) | Durable workflows, retries, scale | Infrastructure for a solo maintainer; a daemon tempts polling; no measured bottleneck (the research: "only after a measured bottleneck") | A service to keep alive and secure |

D borrows from B and C what fits: Composio's loop shape, OpenAI Symphony's state board (the plan comment) and gh-aw's
split between a read-only agent job and a validated write step (agents never write to the platform; the orchestrator's
own step does, after the kit's scripts say yes).

## Decisions (accepted by the maintainer on 2026-11-29)

| # | Decision | Chosen | Trade-off |
|---|---|---|---|
| 1 | Process model | A reconciler: each invocation advances what it can and exits | No live progress view beyond the plan comment; in exchange no polling, no daemon, and resume is the normal path |
| 2 | Who commits | The orchestrator commits each round on `orch/<feature>/task-<n>`; workers never commit | A round is a commit, so the branch has up to three commits per task; squash merge (which evidence assumes) folds them |
| 3 | Which kit runs the verdicts | The target project's installed kit, from a trusted worktree of the base sha | The orchestrator follows each project's kit version, so it must handle older script outputs; a project below 0.10.0 is refused |
| 4 | Where config and journal live | `$HOME/.specter-run/`, outside every repository | A PR cannot loosen the limits; the journal is per machine, so a second machine starts from the platform state only |
| 5 | Parallelism | Serial unless tasks declare disjoint `Touches:` | Specs without Touches lines run one task at a time; the template gains an optional line only through a separate, human-approved kit change |
| 6 | Reviewer family | The reviewer must be a different model id from the implementer's, in a fresh process; family diversity is preferred but optional | A one-vendor run is what the run configuration declares, and `ready.py` keeps warning |
| 7 | Escalation | A label and a comment; it clears only when a maintainer removes the label | One more manual step; in exchange no agent retries what the cap stopped |
| 8 | Gates | On the host by default; in the container (no network) only through the recorded policy flag; once per round | The host path is faster on a fast machine; on a scanned laptop the container is faster (the scanner lesson), so the flag exists |
| 9 | O1 where it lives (2026-11-29) | (a) `orchestrator/` in this repo. Approved by the maintainer | As recommended |
| 10 | O2 task landing (2026-11-29) | (a) one PR per task; the planner splits large work into several tasks, so a big feature becomes many PRs and no PR mixes two tasks. Approved | Many small PRs; the trust layer judges each |
| 11 | O3 ticks (2026-11-29) | (a) one tick PR per batch. Approved | As recommended |
| 12 | O4 identity (2026-11-29) | (a) own identity, done: a GitHub App on the sandbox repo and a Gitea bot user for work repos, both verified 2026-11-28. No App id or token in the repo. Approved | Credentials stay on the maintainer's machine |
| 13 | O5 runners, amended (2026-11-29) | Claude only. The reviewer is a different Claude model from the implementer, in a fresh process, at the highest model and effort. Human `none` stays off for factory PRs until an eval justifies a rule change (E6 2026-11-29: 5 of 5 twice, 0 false blockers, judged too small a sample; see docs/evals/2026-11-29-acme.md) | Amends decision 6: no second vendor, so `ready.py` keeps warning |
| 14 | O6 trigger (2026-11-29) | (a) the maintainer starts it by hand; a local scheduled run comes later, once trusted. No CI trigger | As recommended |
| 15 | O7 thresholds (2026-11-29) | The stage-table numbers as written. Approved by the maintainer; revisit after the first R1 report | As recommended |
| 16 | O8 order (2026-11-29) | (a) baseline first. E2 and E6 ran 2026-11-29 (docs/evals/2026-11-29-acme.md) | As recommended |
| 17 | Incomplete blocker (2026-11-29) | A complete blocker has all five cells (Location, Evidence, Trigger, Consequence, Fix) non-empty. A blocker row with any cell empty escalates as an incomplete review; it is never demoted to an advisory. A verdict row hidden behind a quote or list marker is a malformed review | Fail closed |
| 18 | O9 merge after approval (2026-12-01) | Yes: a "restrict updates" ruleset on the sandbox's main, admin-only bypass, applied before task 6. See "Slice 2", open questions | As recommended |
| 19 | O10 tags and `refs/replace/` (2026-12-01) | Yes: a tag ruleset before task 6; `refs/replace/` is a code-only control that task 6 records; amends REQ-V090-07. See "Slice 2" | As recommended |
| 20 | O11 key and runtime (2026-12-01) | Changed: the App key lives in the keychain, read by `token_cmd`; no key file; platform mode requires the container runtime. See "Slice 2" | Stricter than recommended |
| 21 | O12 issue state and interrupted runs (2026-12-01) | Yes: the plan-issue comment is the claim, no per-task issues, one follow-up issue per PR, a run stopped before its push escalates; amends REQ-V090-05 and supersedes the marked design rows. See "Slice 2" | As recommended |
| 22 | R2 human-minutes bar (2026-12-02) | The hand-run baseline (decision 16) never timed the human, so "at or below the baseline" had no number. Changed: the maintainer times his review of each run-3 PR; R2 needs the median at or below 10 minutes. Chosen by the maintainer | Fixed bar instead of a measured baseline |
| 23 | R2 stage change (2026-12-02) | **R2 passed**, the maintainer's call on the evidence in `docs/evals/2026-12-02-acme-orchestrator-r2-run3.md`: 3 runs, 13 tasks in 17 attempts (5 distinct specs), 0 writes outside orch/*, issues and PRs, no missed escalation, review minutes per PR at most 10 (his statement). Run 3's PRs were merged into the sandbox; runs 1 and 2's were closed as superseded | Next: the R3 entry ticket, then R3 |

### Open questions, answered 2026-11-29

See Decisions rows 9 to 17.

| # | Question | Options | Recommended |
|---|---|---|---|
| O1 | Where does it live? | (a) `orchestrator/` in the specter repo, outside `kit/`, never installed; (b) its own repository now | **(a).** One release, one Gates table, the eval set next to it; split when it needs its own cadence |
| O2 | How does a task land? | (a) one PR per task to the default branch; (b) a feature branch with cherry-picked tasks and one release PR, as v061 did | **(a).** The trust layer judges per change: the size cap, evidence per merged commit and `none` only work on small single-task PRs. A batch PR is always the strictest tier |
| O3 | Where do ticks and the Resume block go? | (a) one tick PR per finished batch; (b) each task PR ticks its own line | **(a).** Parallel PRs ticking adjacent lines conflict; the plan comment shows live state in between |
| O4 | Which identity does it use? | (a) its own GitHub App (separate from the `none` approver App) or machine user, write limited to `orch/*` by a ruleset; (b) the maintainer's own token | **(a).** With (b) every PR is authored by Nikos, who then cannot approve it, and the audit trail cannot tell agent from human |
| O5 | Which runners first? | (a) Claude Code as planner and generator, Codex as reviewer; (b) one vendor with two models | **Amended: Claude only (row 13).** Originally (a): two families are what the review contract and `ready.py` want; (b) works but never reaches `none` |
| O6 | What starts an invocation? | (a) a human runs it from a terminal through R2; (b) a CI job on each push to the default branch | **(a)** now; **(b)** at R3, and only with Nikos's OK under the local-first CI rule |
| O7 | Rollout thresholds | the numbers in the stage table, or others | **The table's numbers**, revisited after the first eval report |
| O8 | Order against other work | (a) #35's first three goals and a hand-run baseline first, then slice 1; (b) slice 1 first | **(a).** Slice 1 is measured on #35. The stage-4 live recipe test is not a prerequisite for R0 to R2, which never use `none` |

## First slice

Offline, one task at a time, no platform calls. It proves the loop, the round counting and the fail-closed paths on
real code before the orchestrator gets any credential.

- `orchestrator/specter_run.py plan <feature>`: the preconditions (REQ-V090-02), the ready set and the batches it would
  run, printed. No writes, no agents.
- `orchestrator/specter_run.py task <feature> <n> --sandbox <dir>`: steps 1 to 9 of the loop against a sandbox clone and
  a local bare remote, with the escalation and the PR text written as files, the journal, the stop file and the
  per-dispatch timeout.
- `orchestrator/selftest.sh` with fake runners (shell scripts that edit, fail, block or misbehave on cue) covering the
  acceptance lines of REQ-V090-01, 02, 03, 06 and 07.
- A gate row for the orchestrator's selftest in specter's Gates table and `tests/gates.sh` (a trust-layer change: Nikos
  reviews it).
- The first R1 eval report on #35.

Not in the first slice: the platform (claims, PRs, labels, the plan comment), batches of more than one task, resume
from a dead run, the evidence pause, the tick PR, the triage stage and any CI trigger. They are tasks 4 to 12.

Handoff between tasks in the first slice (#134): with no platform there is no merge (step 10) and no tick PR, so a
sandbox simulates both. After task n's branch passes the human check, `examples/acme-shop/eval/merge-task.sh` merges
`orch/<feature>/task-<n>` from the bare remote into the sandbox and ticks task n; task n+1 is ready only then and runs on
that base. The eval specs README has the steps ("Running a two-task goal"). shortcut: the ready set trusts the tick, so a
task ticked without its merge lets the next task run on a base that lacks it; upgrade with a Foreman check that each
prerequisite's `orch/<feature>/task-<m>` is an ancestor of the base.

## Later slices

### Slice 2

Slice 2 puts `task` on a real platform: the factory's sandbox repository on GitHub, named by `platform.repo` in the run
configuration. It is opt-in per invocation: `task <feature> <n> --sandbox <dir> --plan <issue>` uses the platform, and
without `--plan` a run stays offline, as slice 1 does today. Tasks 5 to 10 in [tasks.md](tasks.md) build it in this
order; each one merges alone and leaves the loop working. The maintainer answered O9 to O12 on 2026-12-01 (table at
the end of this section), so nothing in the order waits on a decision.

Today the run ends in `orchestrator/publish.py#push`, which pushes `orch/<feature>/task-<n>` into a local bare remote,
after `orchestrator/assemble.py#pr` has written `pr.md` and stopped on `not ready` before any push. Advisories go to
`advisories.md` (`orchestrator/review.py#review`). The only `gh` call is the board's read-only queue refresh
(`orchestrator/board_queue.py#refresh`).

**Where the token lives and who mints it.** The orchestrator mints it, on the host, for each invocation. The run
configuration names `platform.token_cmd`, a command (a list, no shell) that prints one installation token. For the
GitHub App it is a short script shipped as an example: `security find-generic-password -w` reads the App's private key
from the keychain and pipes it to `openssl`, which signs the App's JWT, and `curl` exchanges the JWT (the auth header
passed on stdin with `-H @-`, never on argv) for an installation token scoped to the one sandbox repository with
contents, pull requests and issues write. There is no key file (O11). The App id, the installation id and the keychain
item name are the script's arguments in the operator's configuration, never in the repository. A Gitea bot token comes
the same way, from the keychain. The orchestrator itself runs no crypto and adds no dependency: the token command is
operator configuration, like a runner's `cmd`. When it fails, the orchestrator reports its exit code and the number of
output lines, never the output, which may hold the token.

The token stays in the orchestrator's memory, never in `os.environ`, argv, a file, the journal or a box. It reaches a
`gh` or `git` child only in that child's environment, built from `ENV_ALLOW` plus the token and nothing else: `GH_TOKEN`
and an empty `GH_CONFIG_DIR`, so `gh` can never fall back to the maintainer's own login, and `GIT_TERMINAL_PROMPT=0`.
Every `gh` call names `--repo` and runs from an empty working directory, so no checkout's config picks the target.
Platform `git` calls pass `-c credential.helper=` first, which drops every helper from the local config, then the
bot's own helper, which reads the token from the environment. It is minted again after 50 minutes (installation tokens
last an hour).

Platform mode requires `runtime: container` (O11). In host mode the agents run as the operator, their file tools read
files outside their worktree (under `~/.specter-run/` too: orchestrator/README.md, the 2026-11-29 probe), and the README's
host threat model leaves `git push` with the operator's credentials to the container runtime. The container runtime
mounts only the run's own folders and passes the box nothing but the model credential
(`orchestrator/specter_run.py#box_cmd`). `load_config` also refuses a runner whose `env_pass` names `GH_TOKEN`,
`GITHUB_TOKEN` or their enterprise forms.

**The pushed diff is a channel out too.** The PR's diff reaches a public repository as surely as its text does. Before
the push (task 7) the orchestrator scans the patch of every pushed commit, `git log -p --format= --text --no-ext-diff
--no-textconv <base>..<head>` (not the net diff: a secret a later round removed is still in the pushed history; `--text` so a
`.gitattributes` line such as `* -diff` cannot hide a file's content) and escalates as a tripwire, pushing nothing, when it
holds the box token's value, the platform token's value, a runner's `env_pass` value, a token or `-----BEGIN .*PRIVATE KEY-----`
shape or the `$HOME` path.
`shortcut: exact values and one key shape only, an encoded or split secret passes; upgrade to a secret scanner before
R3.`

**Every write is find, then create.** Each platform object carries a key the orchestrator can look up before it writes:

| Object | Looked up by | Created when absent |
|---|---|---|
| Branch | `git ls-remote <remote> refs/heads/orch/<feature>/task-<n>` | `git push` of that one refspec, no force, no tags, hooks off |
| PR | `gh pr list --head orch/<feature>/task-<n> --state all` (author, head sha, state, draft) | `gh pr create --body-file`, `--draft` when not ready |
| Escalation, follow-up, plan comment | the orchestrator's own marker line (`<!-- specter:<kind> obj=<obj> task=<key> ... -->`, keys below), on objects whose author is the bot | `gh issue create` or `gh api` comment create, else the comment is edited |

Lookups use list endpoints, never the search API, which lags behind writes. The marker is appended after the
`task.pr_text` screen (#163, PR #231), because that screen withholds HTML comments; it is built from the feature name,
task number, run id and sha alone. The lookup key depends on `obj`:

| `obj` | Marker | One per |
|---|---|---|
| `plan` | `obj=plan task=<feature>` | feature (one comment on the plan issue, whatever the task) |
| `escalation` | `obj=escalation task=<feature>/<n> run=<run-id>` | escalated run |
| `pr`, `follow-up` | `obj=<pr\|follow-up> task=<feature>/<n> head=<sha>` | pushed head |

`<kind>` is the memory-kind slot of v100's "What memory needs from the
orchestrator" requirement: until v100 names the kinds the orchestrator writes `bot`, and lookups match `specter:`
followed by any kind, keyed on the fields above and the bot author, so naming the kinds later breaks no lookup. That
requirement's `trusted_bots` entry (the bot's login) is an operator configuration step, not orchestrator code. Every write is journaled before it is made (`platform` event: call, target) and after (status),
and none is retried inside an invocation: a failed write escalates, and the next invocation reconciles first. GitHub
adds its own guard: it refuses a second open PR for the same head and base.

**Partial failures, and what a rerun does** (task 9). Before task 9 lands, task 7's start check holds: an open bot PR
for the task exits 0, and any other branch or PR escalates. The rows apply in this order; the first that matches wins:

| # | Found at the start | Meaning | Action |
|---|---|---|---|
| 1 | the STOP file, or `specter:stop` on the plan issue | stopped | exit 3, no write |
| 2 | an open item labelled `specter:escalated` for this task | waiting for a human (decision 7) | exit 1, no dispatch, no write |
| 3 | a branch at the head a journal `pushed` event names, no PR | the push worked, PR create failed | create the PR from the kept `runs/<run-id>/pr.md` (a draft when its kept verdict is not ready); no dispatch |
| 4 | an open PR by the bot whose head and marker match a journaled push, no `pr_opened` event | PR created, the journal write lost | adopt it (journal `pr_adopted`), finish the escalation or follow-up writes |
| 5 | an open PR by the bot whose head matches its marker, and no journal at all (another machine) | a branch with no journal entry (REQ-V090-05) | escalate `unexpected`, no write; rare, so fail closed |
| 6 | an open PR by the bot whose head matches its marker and a journaled `pr_opened` | in review | exit 0, nothing written but the plan comment |
| 7 | a merged PR | done | exit 0 |
| 8 | a PR closed without merge, its branch gone, no `specter:escalated` label, and the latest `closed` and latest `head_ref_deleted` events on the PR each by a login in `platform.maintainers` that is not the bot | a maintainer closed it and cleared the way | a fresh task: journal `reset`, then run it |
| 8a | the same PR, but either of those events is the bot's, a login not in `platform.maintainers`, or missing | closed or deleted without a maintainer | escalate `unexpected`, no write |
| 9 | a PR closed without merge, its branch still there | a human closed it | escalate `decision`; the human deletes the branch and removes the label to allow a new run (row 8) |
| 10 | a branch or PR at a head no journal or marker explains, or a journaled push whose branch is gone | someone else wrote | escalate `unexpected`, no write |
| 11 | no branch, no PR, and a journal with `task_start`, no end event and no `pushed` event, its PID alive with the recorded start time | running elsewhere | exit 0, report it |
| 12 | the same, its PID dead or now another process | an interrupted run | escalate `unexpected` (interrupted at round r); a run stopped before its push is never resumed (REQ-V090-05 as amended) |
| 13 | a journal since the last `reset` that ends in `escalated`, and no escalation item whose marker `run=` is that journal's run id | the escalation never reached the platform (a failed post, or before task 8) | post the item from the kept `escalation.md`, then exit 1 |
| 14 | the same journal, its own escalation item (marker `run=` equal to the journal's run id) without the `specter:escalated` label, and the latest `unlabeled` event for that label on the item by a login in `platform.maintainers` that is not the bot | a maintainer cleared it (decision 7) | a fresh task: journal `reset`, then run it |
| 14a | the same journal and item without the label, but the latest `unlabeled` event is the bot's, a login not in `platform.maintainers`, or missing | the label went without a maintainer | escalate `unexpected`, no write |
| 15 | no branch, no PR, no open journal entry, and no journal since the last `reset` that ends in `escalated` | a fresh task | run it |

An open PR whose head does not match its marker, or whose author is not the bot, falls to row 10. Row 8 is the one
state row 10 does not catch: a maintainer's close and branch deletion explain it, and rows 8 and 8a check who did
both. Rows 8, 8a, 14 and 14a read the item's events from `GET /repos/{owner}/{repo}/issues/{n}/events` (it lists
PRs too) with `gh api --paginate`, every page, and take the newest matching event. Rows 11 and 12 apply only when the
journal has no `pushed` event; with one, rows 3 to 10 decide. A journal records the orchestrator's PID with its process
start time; a later run compares that with `ps -o lstart= -p <pid>`, so a reused PID reads as dead. Rows 3, 8 and 9
match only PRs and journal entries made after the last `reset`, or PRs whose marker head matches a journaled push, so
after a reset a good push followed by a failed PR create still lands in row 3 and creates the PR. Rows 13 and 14 keep
an escalation in force until a maintainer clears it, even when posting it failed; an earlier run's cleared item never
clears a later run's escalation, because both rows match on the run id: no rerun starts from scratch on top
of it (REQ-V090-03, decision 7).

Idempotency follows: the branch name is fixed, the orchestrator never force-pushes, every create is preceded by its
lookup, and a rerun dispatches nothing while a branch, PR or escalation for the task exists. Re-running a task cannot
open a second PR.

**Posted text.** Everything posted goes through `task.pr_text` first, and the `$HOME` path is rewritten to `~` before
it, inside `pr_text` or the post step. PR #231 screens `pr.md` but does not rewrite the path; task 7 adds that, with a
G6 row that no posted body contains `$HOME`. The escalation body is the What happened, Do this and Evidence sections
of `escalation.md` plus each fix round's first gate error lines (REQ-V090-04: both rounds), capped under GitHub's
65,536-character limit; its Paths section stays local. Advisories become one follow-up issue per task PR, from
`advisories.md` through `task.pr_text`, linked by a PR comment so the body that `ready.py` checked never changes. The
orchestrator reads back only labels and its own marked comments, never a body (REQ-V090-07). The labels
`specter:escalated`, `specter:follow-up` and `specter:stop` must exist: as `kit/scripts/track.py#move` does, a missing
one stops the run before any dispatch and prints the `gh label create` lines.

**Claims and the plan comment.** The claim is the plan comment: one comment on the `--plan` issue, found by its marker
and edited in place, with one row per task from `tasks.md` at the base (state, PR, rounds) and what runs next. It is
written before the first dispatch, at the PR, at an escalation and at the end. The STOP file and a `specter:stop` label
on the plan issue are checked before every dispatch and every platform write. v100's "What memory needs from the orchestrator" requirement adds that the plan
issue is the resume issue, that the bot never edits its body, and that markers start with a memory kind once v100
defines the kinds.

**What the live check must show** (task 6). The 2026-11-28 hand check showed the bot cannot push to main, create other
branches, approve its own PR or merge an unapproved one. Three gaps remained against REQ-V090-07: with contents write
the bot can merge a PR once a human approves it; a branch ruleset does not cover tags; and branch and tag rulesets do
not cover `refs/replace/`. O9 and O10 close the first two by rulesets the maintainer applies before task 6, and O10
makes the third a code-only control (the orchestrator pushes one refspec under `refs/heads/orch/`) that task 6 records.
Task 6 also tries the merges API and a Contents API write on main, and records whether the bot can approve a PR the
maintainer opened and whether Actions are disabled on the sandbox.

#### Trade-offs

| Option | Gains | Costs | Ops impact | Why not |
|---|---|---|---|---|
| **A. Host-side token command (key in the keychain), `gh` and `git` per call, find-then-create by fixed branch and marker, container runtime required** | No crypto or key parsing in the orchestrator; no key file on disk; the same config shape serves the GitHub App and a Gitea bot token; a token lives an hour and never reaches a box; every write can be repeated safely after a crash | One example script with `security`, `openssl` and `curl`; a fake `gh` to maintain in G6; host runtime cannot use the platform | Journal lines for every call, before and after; resume is a lookup; rollback is not passing `--plan`, or revoking the App key | Chosen |
| B. Mint the App JWT inside the orchestrator (RS256 in stdlib Python) | No external script | Hand-written RSA signing and ASN.1 key parsing in trusted code; the key is read into the orchestrator's memory on every run; GitHub-only | A crypto bug fails late and quietly | Security-sensitive code the operator's script avoids, for no gain |
| C. A long-lived token (a fine-grained PAT of a machine user) in the run configuration | Simplest: no minting | A token that lives for months, in a file; per-user seat; the App and its rulesets already exist (O4) | Rotation by hand; a leak lasts until someone notices | O4 chose the App; A also accepts a keychain token where a platform needs one |
| D. A GitHub Actions write step (safe outputs) fed by the local run | Platform-held credential; agents never near it | Actions minutes are never used; GitHub-only; a second place to debug | CI logs per run | Ruled out by the local-first CI rule (O6) |
| E. Agents call `gh` themselves from the box | Least orchestrator code | The platform token enters the box; REQ-V090-07 forbids it | A prompt injection can write to the platform | Breaks the trust table |
| F. Do nothing: stay offline, the maintainer opens each PR from `pr.md` with his own login | No new code, no credential in use | Every PR is authored by the maintainer, who then cannot approve it; the audit trail cannot tell agent from human (O4); R2 can never be earned; human minutes per PR do not drop | None new | Stage 5 stops at R1 |

Smaller choices, each the cheapest that meets the REQs, accepted with O12: a run stopped before its push escalates
instead of resuming (REQ-V090-05 amended; `shortcut: no resume before the push, upgrade when R2 shows more than one
interrupted run per 10 tasks`); the plan issue holds claims and states, with no per-task issues; advisories become one follow-up
issue per PR, not one per row; no `specter:in-review` label, since an open PR already says it; no lock between two
invocations on the same task (`shortcut: one maintainer starts runs by hand, add a lock file when a scheduled run
exists (O6)`). O12 supersedes the earlier design rows that said otherwise; each is marked where it stands: Inputs
(per-task issues), Task states (claimed, in review), Outputs (`Closes #<task issue>`, the escalation on the task issue,
one follow-up per advisory) and Resume (the dead-PID row).

**Fit.** Fits option D and decisions 1, 4, 7 and 12: the reconciler reads the platform and its journal, advances, and
exits. It adds one module, one example script, a fake `gh` and one hand-run live check; no dependency beyond
REQ-V090-01's list (the token script is operator configuration). It changes nothing in `kit/`, and the merge bar
(`ready.py`, `provenance.py`) judges the PRs unchanged.

**Reversibility.** Two-way for the code: platform mode is a flag, and removing it leaves slice 1. One-way for what gets
posted: the sandbox repository is public and edits keep their history, so the text screen (#163), the `~` rewrite and
the diff scan come before the first write, not after. Revoking the App key or uninstalling the App ends every write at
once.

**#131 (box egress allowlist): an R3-entry ticket, not a slice-2 prerequisite.** Slice 2 adds no secret to the box:
the platform token stays on the host, the App key stays in the keychain, and platform mode requires the container
runtime. With open egress a box can leak what it already holds in R1 (the model credential, and the code of a public
sandbox) and reach the host's loopback services; slice 2 changes none of that. Slice 2 opens two new channels to the
outside, both through the orchestrator rather than the box's network: the PR and issue text, screened by `pr_text`,
and the pushed diff, scanned before the push. That verdict holds only while those conditions hold; #131 must land
before any repository beyond the sandbox, as its own `shortcut:` says. **Closed 2026-12-03:** the relay is wired in (#293) and
the live probe passed 16 of 16 (`docs/evals/2026-12-03-box-egress.md`).

**Prerequisites outside this list.** #163 (PR #231) merges before task 7 posts anything. #232 (ready.py fail-open
rows) and #142 (the reviewer tier in `pr.md`) land before task 10, so R2 judges real bot PRs with a closed `ready.py`
and without a warning on every critical task. #157 is folded into task 9: with a platform, a ticked prerequisite
counts only when its PR is merged.

#### Open questions, answered by the maintainer on 2026-12-01

| # | Question | Recommended | Answer (2026-12-01) |
|---|---|---|---|
| O9 | The bot can merge a PR once a human approves it (contents write). Add a "restrict updates" rule on the sandbox's main, with only the maintainer in the bypass list, so no bot identity can update main at all? | **Yes.** REQ-V090-07 says the platform refuses its merge, not only its code | **Yes.** The maintainer applies the ruleset (admin-only bypass) before task 6, which checks it with a maintainer-approved probe PR |
| O10 | Add a tag ruleset (creation blocked, maintainer bypass), and accept `refs/replace/` as a code-only control if GitHub accepts the push? | **Yes to both** | **Yes.** The maintainer applies the tag ruleset before task 6; REQ-V090-07 is amended: `refs/replace/` is a code-only control that task 6 records |
| O11 | Platform mode needs the container runtime. Keep the key file (mode 600) for the sandbox, moving it to the keychain before R3? | **Yes** | **Changed: the keychain now.** `token_cmd` reads the App key with `security find-generic-password -w` and pipes it to `openssl`; no key file. Platform mode requires the container runtime |
| O12 | Claims and states in one plan-issue comment, escalations without a PR as their own bot issue, one follow-up issue per PR, and an interrupted run escalated rather than resumed? | **Yes** | **Yes.** REQ-V090-05 is amended (an interrupted run escalates); the design rows it supersedes are marked |

### Slice 3

Slice 3 runs up to three tasks of one feature at once, on the sandbox platform, and keeps main green between merges.
It adds one command, `batch <feature> --sandbox <dir> --plan <issue>`, next to `task`, which stays as it is apart from two
locks, a liveness check, an open-PR guard and a `--batch` flag. Tasks 14 to 21 in [tasks.md](tasks.md) build it, in the
order their `after:` lines give, where no merged task ships a `batch` that skips a SHALL: the formation rule, the
shared-state locks and the tip and evidence steps land before the command that uses them. 14 and 15 depend on no open
question; 16 to 21 wait on the maintainer's answers to O13 to O21 below. One SHALL question is open: O14 (a), the
recommended release of the evidence pause, ends the pause while `tiers.py` still says `breach`, which REQ-V090-06 as
written does not allow, so O14 proposes a dated amendment for the maintainer to accept or refuse. Every other
recommended answer meets REQ-V090-05, 06 and 07 as written, and pattern overlap is stricter than the REQ.

Today `plan` prints the ready set and each task's declared Touches (`orchestrator/specter_run.py#plan`, reading
`orchestrator/specter_run.py#touches`), and nothing groups them. `run_task` (`orchestrator/task.py#run_task`) runs one task
in one process, against a sandbox it assumes no one else uses: `verify` (`orchestrator/workspace.py#verify`) halts on any
change to the sandbox's refs or to the git common dir, worktree entries included. The plan comment is a read, then a write
(`orchestrator/record.py#plan_row`). The egress relay attributes log lines to a dispatch by file offset, which holds only
while one box runs per relay (the `shortcut:` in `orchestrator/egress.py#drain`).

**The R2 break, as recorded on #240.** In R2 run 3 four bot PRs, each from its own `task` invocation on the same sandbox
main, were green alone and were merged one after another with no gate run in between. Main then failed testCompile. The
conflict was between E1 (`ord-151-list-orders-page-tests`, a new `OrderServiceTest` calling a three-argument
constructor) and E4 (`ord-156-currency-rule-in-order-api`, which gave that constructor a fourth argument,
`CurrencyPolicy`). They are two features, run by two serial `task` invocations, so a per-feature batch alone would not
have prevented it. The overlap rule below would not have put them in one batch either: E4 declares the folder
`orders-api/src/test/java/com/acme/shop/orders/order/`, which holds E1's `OrderServiceTest.java`. The break came from
PRs built on one base and merged in sequence. That is what the repo-wide rules below address: one open batch per
repository, the batch's merge order gated before any merge, and one ready bot PR per repository, every other open bot PR
a draft until it is gated on the tip it would merge into.

**How a batch is formed.** From the ready set at the tip (`orchestrator/specter_run.py#ready_tasks`, unchanged) minus the
tasks that already have an open or merged `orch/` PR, an open item labelled `specter:escalated`, or a live run, the batch takes
tasks in number order while they fit, up to `max_agents`. That is a new run configuration key (integer, 1 to 3, default
1, so a config that does not set it stays serial). A task fits when its `### Task N` section in design.md has a
`- **Touches:**` line, every item of that line names a path, and no path of it overlaps a path of a task already in. A
task that fails the first two runs alone: it starts a batch only when the batch is empty, and closes it.

- *Items.* The line is split on commas and semicolons outside parentheses and backticks. A backticked token outside
  parentheses is a path; one inside parentheses is a symbol and is ignored (`` `orchestrator/task.py` (`run_task`) `` is
  one path). An item with no path, such as v110 task 15's "every station module", makes the task run alone, so prose
  never hides a file.
- *Overlap, pair by pair, with no expansion against the tree.* Each path is first normalised: a `<...>` placeholder
  (`<id>`, `<date>`) reads as `*`, and a path that ends in `/` reads as that folder plus `*`. fnmatch's `*` crosses `/`,
  so `a/*` covers every file under `a/` at any depth. Two paths then overlap when either one fnmatch-matches the other;
  when one is a bare name (no `/`) and it fnmatch-matches the other's last segment, or the other holds a wildcard (a
  bare name can be anywhere); or when both hold a wildcard and the literal part before the first wildcard of one is a
  prefix of the other's. Anything else is disjoint. A new file under a declared folder or glob therefore overlaps it,
  which an expansion against existing files would miss, and so does a folder against a mid-path glob
  (`features/*/requirements.md` and `features/x/`), or a placeholder folder against a file under it.
- *Why file level.* REQ-V090-05 asks for "the same file or function". Splitting by function inside one file buys little,
  and R2 shows that even disjoint files conflict, so the cheaper rule loses nothing.

`shortcut: the orchestrator has its own Touches rule (REQ-V090-01: no import of kit logic; spec_lint uses the same
globs for a warning only and has no folder rule), upgrade when the kit exposes a parser module.` `plan` prints the first
batch, which is what R0 compares with a spec's lanes table.

**What the rules batch today: nothing.** Run by hand on the real specs at origin/main:

| Spec | Ready set (`ready_tasks`) | First batch | Why |
|---|---|---|---|
| v110 | 8 | 8 | Open tasks 8 to 11 and 15 to 23 have no `after:`, so each waits for every lower-numbered open task (next-task.md); only tasks 4 and 5 name `after: 1`, and tasks 1 to 7 and 12 to 14 are ticked |
| v110, if 8 to 10 named `after: 7` | 8, 9, 10 | 8, 9 | 8 (`tests/lib.sh`, `tests/sections/*.sh`) and 9 (`orchestrator/selftest.sh`, `orchestrator/tests/...`, `.specs/spec-kit.json`) are disjoint; 10 names `tests/lib.sh` and `orchestrator/selftest.sh`, so it waits. `.specs/spec-kit.json` (the hygiene pins) is in open tasks 9, 17, 18, 19 and 23, which keeps those apart |
| v090 (this spec, with this PR's `after:` lines) | 2, 14, 15 | 2, alone | design.md has no `### Task N` sections, so `plan` prints "none declared (runs alone)" for each task; 14 and 15 name `after: 10`; 11 and 16 to 21 wait on their `after:` tasks, 12 and 13 on every lower open task |
| ord-142 (E5) | 1, a DECISION | none | `precheck` stops at the open DECISION |
| ord-151 (E1), ord-155 (E3), ord-156 (E4) | 1 each | 1 each | one task per feature |
| ord-152 (E2) | 1 | 1 | task 2 has no `after:` and no Touches |

So slice 3 adds throughput only for specs whose tasks name their prerequisites with `after:`, and that needs a writer
(O21) and, for the live run, a fixture spec (task 20). Batches stay per feature (O21 option (b) has the cross-feature
variant: ord-151 and ord-155 are disjoint, ord-156 overlaps ord-151 as said above).

**One process per task.** The batch is a parent process that starts one child per task: the same interpreter running
`specter_run.py task <feature> <n> --sandbox <clone> --plan <issue> --batch <id>`, in the parent's process group. Its
environment is an allowlist, never a copy of `os.environ` (which `srclint.py` refuses): `ENV_ALLOW`, the box token's name,
the docker variables, each runner's `env_pass` names, every `SPECTER_*` tuning variable that is set (the retry and egress
waits), and the selftest's recorder hooks `PYTHONPATH` and `SWEEP_ARGV` when they are set (inert in production; without
them the secret sweep would see no child's argv). Each child is a whole `run_task` line: its own journal, run id, PID and
start time (so resume rows 11 and 12 work per task), its own token mint, its own signal handling and its own escalation.
Threads fail on facts in the code: `signal.signal` works only in the main thread, so a SIGTERM would leave boxes
running; journal names, `_lint`'s worktree and temp paths are keyed by `os.getpid()`; and `die` calls `sys.exit`. The
parent waits with a blocking `os.waitpid` (no polling loop), records each exit code, and forwards SIGTERM to the PIDs it
recorded, never by pattern. Ctrl-C reaches the children through the shared process group; the parent catches its own
`KeyboardInterrupt` and keeps reaping until every child has exited (each kills its boxes on the way out), then writes
`batch_end`. `run_batch` is a second line in a new `orchestrator/batch.py` with its own steps (tip, queue, evidence,
form, spawn, collect, ticks), each taking and returning an explicit record. It calls plain helpers (`gatebox`,
`escalation`, the `Platform` adapter, and two functions task 15 extracts: the gate verdict from `Gates.gates` and the plan
comment from `plan_row`), never a `TaskRun` method, so `run_task` stays the only caller of the task stations (O18).

**One sandbox clone per task.** Three children in one sandbox would trip each other's `verify`: each `git worktree add`
changes the git common dir, and each branch a child creates changes the refs every sibling recorded at setup. Relaxing
`verify` would weaken the tripwire that catches a worker writing outside its worktree. Instead the parent makes one
`git clone --local` of the sandbox per task under `~/.specter-run/work/batch-<id>/<n>/` (`$HOME`, which Colima shares;
objects hardlinked, so cheap; git run with `SAFE` and `NOCONF`, so no hook, template or filter of the operator's config
applies), after checking that the sandbox's HEAD is the platform's main tip, as `precheck` does
(`orchestrator/prepare.py#precheck`). The parent keeps one more clone of its own for the tip, evidence and merge-order
work. Each child then sees a sandbox nobody else touches, and every invariant of slices 1 and 2 holds unchanged. A clone
is removed only when the child this parent spawned exited 0 and its journal ends in `pushed` or `pr_opened`; otherwise it
is kept, like the work dir of an escalation.

**Network: one relay per task.** Each child starts its own relay and `--internal` network through `egress.start`, as every
container run does now (`specter-<run>-net`, `specter-<run>-egress`; run ids differ). Inside one child the boxes run one at
a time, so the offset attribution in `Egress.drain` stays correct; task 15 rewrites its `shortcut:` to "one box at a
time per relay; a batch gives each task its own relay". A shared relay would save two 128 MB containers and two
networks, but its log would need each box's source address mapped to a dispatch: new code in the relay, the most
security-sensitive part of v120. #131's live probe then covers each relay as it is.

**Shared state the children touch.**

| What | Risk with three children | Answer |
|---|---|---|
| The plan comment | two read-modify-writes interleave and lose a row; GitHub's list can lag a create, so two children could each create "the" comment | the parent creates or patches the comment, with its `- batch:` line, before it spawns, so children only patch. Both write through one plain function that task 15 extracts from `plan_row`, as it extracts `gaterun.verdict`: `record.plan_comment(plat, feature, rows=..., batch=...)` holds an exclusive `fcntl.flock` on `~/.specter-run/locks/plan-<feature>.lock` from its find to its post, parses `- task N:` and `- batch:` lines with one grammar, and screens the text as `Record.body` does (`pr_text`, cut at `BODY_MAX`; that logic becomes a plain function both call). `plan_row` calls it for a child; the parent calls it directly, never a `TaskRun` method |
| Gate containers | REQ-V090-07: one at a time when the policy flag is on | `gate_container` holds `~/.specter-run/locks/gates.lock` (blocking `flock`) around the run; the wait is journaled as `gate_wait` seconds and is not counted in `timeout_s`. The parent's gate runs take the same lock. STOP is checked before the lock is taken, so a child that is waiting acts on STOP once it holds the lock: at most one gate run's `timeout_s` later. O17 |
| `board.html` | three writers | already atomic (`board.write_file`: temp file, then `os.replace`); the last writer wins |
| `specter-box-m2` | three boxes write one Maven cache | `shortcut: boxes share a writable Maven cache, run with -o, so writes are rare; give each task a copy of the volume when a batch shows a corrupt artifact` |
| Docker memory | three boxes at `box_memory` plus a relay each and one gate container | the parent refuses to start (exit 2, numbers printed) when `max_agents` × (`box_memory` + 128 MB) + `box_memory` exceeds `docker info`'s `MemTotal` |

A lock file is released by the kernel when its holder dies, so a killed process leaves no stale lock.

**The repository lock.** One `batch` invocation at a time per repository:
`~/.specter-run/locks/repo-<owner>-<name>.lock`, taken without blocking (held: exit 0, "a batch runs"). `task --plan`
takes the same lock, so a hand-run `task` and a `batch` never overlap; a child started with `--batch` skips it, because
its parent holds it. The lock dies with its holder, and a SIGKILLed parent's children run on, so the lock alone does not
show a live batch. Batch journals are therefore kept per repository (`~/.specter-run/batch/<owner>-<name>/`, every
feature's batches in one folder), and the liveness check (step 1) reads every `spawned` record there: a live child of
any batch of the repository makes `batch`, for any feature, report and exit 0, and `task --plan` runs the same check. A
new batch forms only when every open bot PR on the repository (any feature, `task` or `batch`) is a draft labelled
`specter:escalated`, and no `tripwire` record blocks (Failure isolation). A labelled PR that is ready, not a draft,
still blocks: `Escalate.publish` labels a ready PR as it labels a draft. `task --plan` refuses the same way (exit 0,
"bot PRs are open: #a, #b; run `batch`"), its own task's PR excepted, which resume handles. So the open bot PRs of a
repository, labelled drafts aside, are one batch's members, or one `task` PR, or one tick PR, and the queue below caps
the ready ones at one whatever the guards missed. This closes slice 2's "no lock between two invocations" shortcut. O19
has the per-feature alternative. `shortcut: --batch is the parent's flag and skips the lock; a human who passes it by
hand skips the guard, not a trust check, and the PR it opens is a draft.`

**The batch invocation, step by step.** One invocation runs at most one batch, then exits; it never sleeps in a loop.

1. **Preflight.** `--plan` and `runtime: container` are required (as platform mode requires them), else exit 2. STOP file
   or `specter:stop` label: exit 3. Take the repository lock. If any child of any batch of the repository is still alive
   (each `spawned` record's PID and start time, checked as `resume.proc_start` checks them): report, exit 0, start
   nothing. The sandbox's HEAD must be the platform's main tip, as `precheck` checks it (`orchestrator/prepare.py#precheck`),
   else exit 2 ("fetch the sandbox"): the tip, queue and evidence steps read the parent's clone of the sandbox, whose
   `origin/HEAD` is the sandbox's branch, so a stale sandbox would gate and count an old tip.
2. **Tip.** Read the platform's main tip. If its tree is not one already gated (the repository's `queue.jsonl` caches
   `tip_gates` and `order_gates` by tree sha, so a squash merge of a gated merge-order prefix is not gated twice), gate
   it: an export of the tip, the tip's own `gates.py` and Gates table from the parent's trusted worktree of the tip, in
   the gate container under the gate lock, judged by the extracted verdict function (a Docker fault is a `docker` halt,
   with its `docker_action` hint, never red). Red: run the queue's demote half first (demoting is always safe, and a
   ready PR gated on the old tip must not merge onto a red main), post or update one bot issue for the repository
   (marker `obj=tip task=main`), exit 1, dispatch nothing (REQ-V090-06 "A red tip"). Dispatch resumes when a later tip
   gates green; the issue stays open for the maintainer, since the factory never closes one.
3. **Queue.** At most one ready bot PR per repository, gated on the current tip (the queue step, below).
4. **Evidence.** `tiers.py --evidence --json` from the same worktree. A tier whose verdict is `breach` (exactly the tiers
   with a non-null `demote`) pauses the batch (O14): post or update one bot issue per tier (marker `obj=evidence
   task=<feature> tier=<name>`) quoting the demote line, exit 1. Exit 2 from `tiers.py` escalates `unexpected`.
5. **The open batch, if any.** Members whose PRs are open: update the plan comment, exit 0. Every member merged or
   escalated: open the tick PR (O13), exit 0. Tick PR open: exit 0. Tick PR merged, or nothing to tick: the batch is
   closed; go on. With no open batch, a task of the feature whose `orch/` PR is merged and whose line is still unticked
   (a member escalated, cleared and merged after its batch's tick PR) gets a tick PR of its own: open it, exit 0.
6. **Form** the next batch as above (also requiring that every open bot PR on the repository is a labelled draft, and
   no blocking `tripwire` record). Empty: write the plan comment ("nothing ready"), exit 0.
7. **Spawn.** Journal `batch_start` (feature, members, tip, worst-case dispatches), write the plan comment's `- batch:`
   line, make the clones, start the children, journal `spawned` (n, PID, start time, clone) for each.
8. **Collect.** Wait for every child; journal `child_exit` (n, rc) as each ends. Then gate the merge order and run the
   queue step (next paragraph), then `batch_end` with the summed reported cost. Remove the clones the rule above allows.
   Exit 1 when any child or merge-order check escalated, 3 when any child stopped, else 0.

**Gates before and after each merge.** The factory never merges (REQ-V090-06): the maintainer does, or the approver job
for Human `none`, which stays off for factory PRs (decision 13). Nor does it run between invocations (decision 1: no
daemon; O6: no CI trigger). So it cannot gate a merge as it happens. It keeps an invariant instead, over every open bot
PR on the repository, whatever command opened it, whether its parent is alive or dead, labelled or not: **at most one
bot PR is ready, the first in queue order whose head, merged onto the current main tip, is a tree the factory gated
green; every other open bot PR is a draft** (O15 (e), O20 (b)). Two PRs each gated on the same tip are not enough (that
is R2's own state), so the cap is on the count, not only on each PR's gate. A draft cannot be merged, so no bot PR
reaches main ungated after another merges. A maintainer who turns a draft ready by hand overrides the queue until the
next invocation, which turns it back; a merge before that is the shortcut below.

- *Who opens drafts.* A child started with `--batch` opens its PR as a draft whatever its verdict, with a `queued` line
  in the body, and so does the tick PR; only a batch parent turns them ready. `task --plan` without `--batch` opens a
  ready PR as now: its guard makes it the only open bot PR that is not a labelled draft, and its own gate ran on the tip
  it was pushed onto. Slice 2's drafts (`**Not ready:**`, labelled `specter:escalated`) are never promoted.
- *Gated trees.* A tree counts as gated green when it is a `tip_gates` or `order_gates` entry in the repository's
  `queue.jsonl`, or when it is a PR's own head tree and the PR was built on that tip (its own `### Gates` block ran on
  it). Checking a PR costs one local merge of its head onto the tip in the parent's clone, and a gate run only when the
  resulting tree is not cached.
- *At collect.* The members that opened a PR are ordered by task number, A, B, C. In its own clone the parent fetches each
  head from the member's clone (a local fetch; the head must equal the head that child journaled as `pushed`, else
  `unexpected`), builds local merge commits tip+A, tip+A+B and tip+A+B+C in a detached worktree (never pushed; the
  clone's fresh config defines no merge driver), and gates each under the gate lock: at most `max_agents` runs, since
  each child already gated tip+X alone. Each green tree goes into `order_gates`. The first prefix that conflicts or is red
  escalates its last member as slice 2 escalates a draft (label `specter:escalated`, a comment with the first gate error
  lines, kind `decision`, "conflicts with the earlier members merged in order; close it, delete its branch and remove
  the label, and the next `batch` reruns it on the new tip", resume row 8); the prefix goes on without it. Each green
  member gets one comment (marker `obj=tip-check task=<feature>/<n> tip=<sha>`) giving its place in the order, and the
  plan comment's `- batch:` line names the order. Then the queue step turns A ready. With E1 and E4 as two members, the
  tip+E1+E4 run would have been red before the first merge.
- *The queue step* runs at step 3 of every `batch` invocation, for any feature, and at the end of collect; its demote
  half also runs before a red-tip exit (step 2). It reads the open bot PRs of the repository by their marker, `obj=pr`
  or `obj=ticks` (any feature, from `task` or `batch`, the tick PR included; both markers carry `head=`). Queue order is
  the open batch's members by task number, then the tick PR, then any other by PR number.
  - *Demote half.* Every PR that is not a draft, labelled or not, is checked in queue order. The first whose head merged
    onto the current tip is a gated tree stays ready; every other one is turned back into a draft (`gh pr ready --undo`),
    and its `tip-check` comment says `queued` (a labelled one keeps its label). This covers a ready PR that a later
    escalation labelled, the slice 2 `task` PRs left open when slice 3 is installed, a draft turned ready by hand, and a
    ready PR left behind when something outside the queue moved main. A labelled PR kept as the one ready PR holds the
    queue until the maintainer clears, merges or closes it.
  - *Promote half.* While no PR is ready, it takes the first queued draft (a draft without the label whose body or
    `tip-check` comment says `queued`), in queue order. It fetches the head from the platform (a read through
    `Platform.git` with `write=False`; the head must equal the marker's `head=`, else `unexpected`), merges it onto the
    current tip, and gates the result unless it is cached. Green: the tree is cached; just before `gh pr ready` the
    parent re-reads the platform's main tip (`Platform.remote_sha`, an `ls-remote`), and only if it still equals the tip
    that was gated is the PR turned ready and its `tip-check` comment updated to name the tip; otherwise it stays a
    draft for the next invocation (the maintainer merged the ready PR between step 2 and now). Red or a conflict:
    escalated as at collect, and the next queued draft is tried. After A is squash-merged the tip's tree is tip+A, so
    B's merge onto it is the cached tip+A+B and B turns ready with no gate run.
- *Who re-gates, and when.* The parent of the next `batch` invocation on the repository, for any feature, in its queue
  step: it demotes every ready PR beyond the first gated one, then gates a queued draft before it turns it ready. Safety
  does not wait on that invocation: until it runs, every queued PR stays a draft and cannot be merged. Progress does:
  after each merge the next PR turns ready at the next invocation, and `task --plan` refuses while bot PRs are open and
  says to run `batch`. An orphan child's PR, opened after its parent died, is a queued draft like any other and is gated
  before it turns ready.

`shortcut: a merge from outside the factory (a human's own PR, an admin push), or of a draft the maintainer turned ready
by hand, between the ready PR's gate and the next invocation is seen only at that invocation, which demotes and re-gates
what is stale, while the tip gate catches a red main; a commit status that a ruleset requires (O15 (b)) closes the gap,
take it if such a merge breaks main.`

**The evidence pause.** REQ-V090-06 pauses dispatch "for that tier" on a breach, but a task's tier is known only after
its diff exists, so the batch pauses all dispatch while any tier is in breach (O14). Applying the demote does not end
the breach: `tiers.py` does not compare the Human column, so the same reverted commits keep the tier in breach, now with
"already required", until they leave the window. So the pause for a tier lifts when `--evidence` at the tip no longer
says `breach` for it, or when a login in `platform.maintainers` other than the bot removes `specter:escalated` from that
tier's evidence issue, checked from the item's events as resume row 14 checks it. The clearance holds for that tier
until its verdict leaves `breach` once; a later breach labels the issue again. The profile edit stays the maintainer's.
REQ-V090-06 as written has no release clause, so this maintainer release is the one SHALL question of slice 3: it holds
only if the maintainer accepts O14's dated amendment, and without it the pause lifts only when the verdict leaves
`breach` (O14 (b)).

**The tick PR (O3).** When every member is merged or escalated, or when step 5 finds a merged but unticked task, the
parent opens one PR on `orch/<feature>/ticks-<a>-<b>-<c>` (the ticked task numbers, so a rerun finds it by name and
marker `obj=ticks task=<feature> tasks=<a>,<b>,<c> head=<sha>`). The tick set is the batch's merged members plus every
other task of the feature whose `orch/` PR is merged and whose line is unticked, whatever its batch, so a member kept
and merged after its batch's tick PR is not left `[ ]` with its `after:` dependants blocked. Its one commit, on the tip,
flips `[ ]` to `[x]` on exactly those task lines of the feature's tasks.md and changes nothing else: the `▶ Resume here`
block stays human-written and the plan comment carries the live state. Before the push the parent checks its own diff:
one file, only those checkbox characters, no DECISION task ticked (a DECISION task never has an `orch/` PR, so it is
never in the merged set). The body carries a `### Gates` block from a gate run on the tick commit and the `### Risk
tier` block; it has no review, so `ready.py` is not run and the body says the change is generated. It opens as a queued
draft, like a member, and the queue step, which reads `obj=ticks` markers as it reads `obj=pr`, turns it ready with no
extra gate run (its own head tree is gated). The maintainer merges it. With O13 (a) the next batch forms only after that
merge, so the ready set at the tip is right by construction and `ready_tasks` does not change.

**Resume.** The batch record is a journal at `~/.specter-run/batch/<owner>-<name>/<batch-id>.jsonl` (the feature is in
`batch_start`), beside the repository's `queue.jsonl`, outside `journal/`, so the board does not read either as a run.

| Found at the start of `batch` | Action |
|---|---|
| the repository lock held | another invocation runs: exit 0 |
| a child of any batch of the repository alive (PID and start time) | report, exit 0; restart nothing and remove no clone |
| `batch_start` with no `batch_end`, the parent and every child dead | per member, by its own journal: an end event (`pushed`, `pr_opened`, `escalated`, `stopped`) needs nothing; `task_start` and no end restarts the child on its clone, and the Slice 2 table escalates it as interrupted (row 12); no `task_start` gets a new clone at the current tip, after step 2, and runs. A restarted child's exit 0 never removes a clone. Then collect as in step 8 |
| a child that exited 2 (bad input, such as the tip moving under it) | printed; the member is retried at the next invocation, with no dispatch spent |
| a clone or work dir under `work/batch-<id>/` that no record names | left alone, listed in the plan comment for the maintainer, never deleted by pattern |

**Failure isolation.** A child that escalates ends only its own line: its siblings are other processes with their own
clones, boxes and relays, and run on. Its dependents (tasks whose `after:` names it) stay blocked by the ready set. The
exception is a tripwire (a trust path touched, a write outside the worktree, a leaked secret in the diff). Runtime
isolation does not cover inputs: every sibling read the same spec at the same base, and a planted instruction there
reaches all of them. So with O16 (a′) the siblings finish and open their PRs (drafts, as every batch child's), the
parent labels each sibling PR `specter:escalated` (kind `decision`, "a sibling tripped: <reason>"), and it journals
`tripwire` (the tripwired task and its escalation item) in the batch journal. No batch forms for the repository while
any of its batch journals holds a `tripwire` record that is not cleared; the formation guard's labelled-draft exemption
does not lift this. The tripwire is **cleared** when a login in
`platform.maintainers` other than the bot removes that label from the tripwired task's escalation item, read from the
item's events as resume row 14 reads them; a removal by anyone else does not clear it (row 14a). Each sibling PR is then
cleared on its own, as any escalated PR: the maintainer removes its label to keep it, and it rejoins the queue as a
draft that is gated before it turns ready; or closes it, deletes its branch and removes the label, and the task reruns
(row 8). STOP stops every child at its next check, as it stops one task now.

**Journal and board.** Each child journals as a single task does, plus `batch` on `task_start`. The batch journal holds
`batch_start`, `spawned`, `child_exit`, `tripwire`, `tick_pr` and `batch_end`; the repository's `queue.jsonl` holds
`tip_gates`, `order_gates` and `queue` (each PR turned ready or back to draft). The board needs no
change: it already lists concurrent runs, running ones first. Grouping runs by batch id on the board is left for later.

**Cost and resources.** Per-task caps stay (`max_dispatches`, `timeout_s`). A batch's worst case is `max_agents` ×
`max_dispatches` dispatches (21 at most); `plan` prints it and `batch_start` records it. `batch_end` records the sum of the
cost its children reported. Gates add one tip run per new tree, at most `max_agents` merge-order runs per batch, and a
queue run per PR whose merge onto the tip is not a cached tree, all serialized by the gate lock. `shortcut: no per-batch or per-day cost
cap; one human starts each invocation and it runs one batch; add a budget key when a scheduled run exists (O6).`

#### Trade-offs

| Option | Gains | Costs | Ops impact | Why not |
|---|---|---|---|---|
| **A. A batch parent that starts one `task` child process per member, each on its own sandbox clone with its own relay; one open batch per repository; the merge order gated at collect, and one ready bot PR per repository, every other a draft until gated on the current tip** | Every slice 1 and 2 invariant and resume row holds per task unchanged; failure isolation comes from the OS; Ctrl-C and SIGTERM already work per child; `run_task` untouched; R2's break is caught before the first merge | One new module and command; three clones, three relays; three lock files; gate runs serialized | One journal per task as now, plus a batch journal; the board shows the children as runs; rollback is not running `batch` | Chosen |
| B. Threads in one process, each calling `run_task` | No clones or child processes | `signal.signal` is main-thread only, so boxes outlive a SIGTERM; PID-keyed journal and paths collide; `sys.exit` in `die`; one crash can take every line | One journal file shared or renamed; debugging interleaved stacks | Breaks the kill and resume guarantees |
| C. One process multiplexing three agents (select or asyncio over `run_role`) | One journal, one token | Rewrites the synchronous line into an event loop; every station changes | A new failure mode per station | Far more code for no gain over A |
| D. One shared sandbox, `verify` relaxed to ignore siblings' refs and worktrees | No clones | Weakens the tripwire for exactly the writes it exists to catch; sibling branches in one ref space | A tripwire that fires on siblings, or stays silent on a worker | Trades safety for disk the clones barely use |
| E. A platform merge queue, or "require branches up to date" with a status check | The platform enforces gate-before-merge | GitHub's merge queue needs CI checks (Actions minutes, ruled out by O6); "up to date" makes the bot merge main into its branches, which moves the reviewed head and voids the review | CI logs, Actions billing | Ruled out by local-first CI and by review-at-head |
| F. Do nothing: stay serial, `max_agents` 1 | No new code | No throughput; R2's blind-merge risk stays for several `task` PRs open at once | None new | A with `max_agents: 1` is F plus the merge-order gate and the queue |

Smaller choices: pattern overlap per file rather than per function, with no tree expansion (stricter, and new files under
a declared folder count); a relay per task rather than a shared one (no relay change); the gate lock rather than parallel
gate containers (REQ-V090-07 as written; O17); `batch` needs `--plan` (`shortcut: no offline batches; add them when an
offline eval needs parallel runs`); the tick PR ticks checkboxes only.

**Fit.** Fits option D and decisions 1, 5 and 11: a reconciler that advances one batch per invocation and exits,
serial unless Touches say otherwise, one tick PR per batch. It adds one module (`batch.py`), one command, one config key,
three lock files and one extracted helper; no dependency; nothing in `kit/`. It meets the stations rule by adding a
second line beside `run_task` that calls helpers, not task stations.

**Reversibility.** Two-way: `batch` is a separate command and `max_agents: 1` makes it serial; `task` changes only by the
two locks, the liveness check, the open-PR guard and `--batch` (the `batch` field, a draft PR). What is posted (tip-check comments, tick PRs, escalations) goes through `pr_text`, as
every slice 2 body does.

#### Open questions for the maintainer

| # | Question | Options | Recommended |
|---|---|---|---|
| O13 | When does the next batch start? | (a) after the batch's tick PR is merged; (b) as soon as every member is merged or escalated, counting a merged `orch/` PR as ticked in `ready_tasks`, `precheck` and #157's check | **(a).** No change to the ready set's meaning; the tick PR is the batch's checkpoint for the human. Cost: one more small merge per batch (at most one per three tasks). Revisit if human minutes per task rise |
| O14 | What does a `breach` from `tiers.py --evidence` pause, and what lifts it? | (a) every batch, since the tier is unknown before the diff; lifted per tier when `--evidence` no longer says breach, or when a listed maintainer removes the label from that tier's evidence issue (actor-checked like resume row 14). REQ-V090-06 has no release clause, so (a) needs a dated amendment of it, recorded as O10 and O12 were: "The pause for a tier ends when its verdict leaves `breach`, or when a maintainer removes `specter:escalated` from that tier's evidence issue (decision 7)"; (b) the same scope, lifted only when `--evidence` stops saying breach: meets REQ-V090-06 as written, but no tier then has a human release short of loosening the Evidence row, since applying the demote does not clear a breach at any tier, so the pause can last until the reverted commits leave the window (weeks); (c) only tasks whose label lands on the breached tier, found after the build, so their dispatches are spent; (d) (a) or (b), but a breach at a tier whose Human is already `required` is recorded (its evidence issue is posted) and pauses nothing, since every PR there already waits for a human; also an amendment, since "that tier" then pauses nothing | **(a), with the amendment.** It gives the maintainer a release that does not teach him to loosen the Evidence row, through the release the factory already uses (decision 7). If he refuses the amendment, (b) is the answer that meets the SHALL as written |
| O15 | How are the trees main will hold checked before the human merges? | (a) after each merge, re-gate the batch's other open PRs on the new tip; the PRs stay ready, so this holds only if the human runs `batch` between merges, and scoped to one batch it would not have seen E1 and E4; (b) a commit status from the factory's gate run that a ruleset requires for merging: the platform enforces it on every merge, a human's own PR in between included; needs the App's commit-statuses write permission and a new `Platform.api` route; (c) tip gates only, after the fact; (d) at collect, gate the merge order's prefixes tip+A, tip+A+B, tip+A+B+C as local merges; the PRs stay ready, and after a merge every open bot PR is re-gated only when the new tip is not a gated prefix, so an out-of-order merge, or a `task` PR opened between invocations, is re-gated only if the human runs `batch` before the next merge (round 2's B-1); (e) (d)'s prefixes at collect, plus at most one ready bot PR per repository, labelled or not: the queue step of every `batch` turns every ready PR but the first gated one back into a draft, and turns a queued draft ready only after a gate on the current tip (cached by tree, so a gated prefix costs no run) | **(e), with O20 (b).** It catches R2's break before the first merge. Two PRs gated on the same tip are never both ready after a queue step, so no bot PR reaches main ungated after another merges without relying on the human to run `batch`: a draft cannot be merged. The exception is the named shortcut: a merge from outside the factory, or of a draft turned ready by hand, before the next invocation; (b) closes that, if it happens. Cost: one `batch` run between merges to turn the next PR ready |
| O16 | Does a tripwire in one task stop its siblings? | (a) siblings finish and their PRs stand; (a′) siblings finish, their PRs are labelled `specter:escalated` ("a sibling tripped"), and a `tripwire` record in the batch journal blocks every new batch on the repository until a listed maintainer removes the label from the tripwired task's escalation item (actor-checked as resume row 14); each sibling PR is then cleared on its own, as any escalated PR; (b) kill the siblings at once | **(a′).** Runtime isolation does not cover the spec and base they all read; their work is kept, but nothing reads as mergeable until a human looks. One label per sibling and one journal record; the clearance is the label removal the factory already uses (decision 7) |
| O17 | Gate containers in a batch: one at a time? | (a) yes, a host lock, as REQ-V090-07 says; (b) up to `max_agents` at once, which amends REQ-V090-07 | **(a).** A gate run is minutes and an agent run tens of minutes, so the queue costs little; memory stays bounded on the laptop. Amend only if the batch report shows gate waits dominating |
| O18 | The stations rule says only `run_task` calls stations. Is a second line, `run_batch` in `batch.py`, with its own steps and handoff records, allowed? | (a) yes, two lines: batch steps call plain helpers (`gatebox`, `escalation`, the adapter, the extracted gate verdict), never `TaskRun` methods, and children run `task`; (b) fold batching into `run_task` | **(a).** It keeps `run_task` as is and gives the batch steps their own tests, mirroring the stations |
| O19 | Lock scope: one batch per feature or per repository? | (a) per repository: one invocation at a time, `task --plan` takes the same lock and refuses while another bot PR that is not a labelled draft is open, and a new batch forms only when every open bot PR on the repository is a labelled draft; (b) per feature: batches of several features open at once; with O15 (e)'s queue their PRs wait as drafts behind one another, so main stays gated, at the cost of longer queues, more queue gate runs and several features' tick PRs in one queue | **(a).** The simplest state to check: the open bot PRs are one batch, one `task` PR or one tick PR. Cost: features wait for each other, and throughput is bounded by the maintainer's review and merge latency, not by agent slots: no batch forms until every open bot PR, the tick PR included, is merged or escalated. (b) lets feature Y run while X waits for review; take it if PRs wait for review longer than a batch takes to run |
| O20 | In what order are the members merged? | (a) task-number order, gated as prefixes; the PRs stay ready and the order is advice (a `tip-check` comment per PR and the plan comment); an out-of-order merge is re-gated only if the human runs `batch` before the next merge; (b) the same order, but at most one bot PR of the repository is ready, labelled or not, and every other is a draft; the queue step of the next invocation demotes any extra ready PR and turns the next one ready after its gate on the current tip (O15 (e)); (c) any order the human picks, with a re-gate after each merge, which again holds only if `batch` runs between merges | **(b).** The only option that enforces the order: a draft cannot be merged by a slip, and a draft turned ready by hand is turned back at the next invocation (a merge before that is the named shortcut). Cost: one `batch` run between merges. O15 (e) needs it; with (a), round 2's B-1 stays open |
| O21 | Who writes the `after:` lines that make tasks batchable, and the fixture for the live run? | (a) spec authors write `after:` by hand (the planner, once the triage stage exists); the controller adds one eval fixture spec (task 20); a "write `after:` for parallel work" line in the kit's task template is a separate kit proposal; (b) batches span features (the first ready task of several features), which makes the eval set batchable today (ord-151 with ord-155) but needs a tick PR and plan comment per feature; (c) the orchestrator drops next-task.md's "lower-numbered open task" rule when Touches are disjoint, which diverges from a kit rule | **(a).** No change to the kit or the ready set; the fixture proves batching and the merge-order gate on purpose, with a planted R2-style constructor pair |

## Traceability

| Requirement | Section |
|---|---|
| [REQ-V090-01] | What the orchestrator owns, where it lives, how it stays agent-neutral |
| [REQ-V090-02] | Inputs and preconditions |
| [REQ-V090-03] | The loop |
| [REQ-V090-04] | Outputs |
| [REQ-V090-05] | Dispatch rules as code, and resume |
| [REQ-V090-06] | Human touchpoints and the trust-layer boundary |
| [REQ-V090-07] | Safety |
| [REQ-V090-08] | Earning trust on the eval set |
