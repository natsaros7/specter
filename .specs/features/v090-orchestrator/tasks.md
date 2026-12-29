# v090 Orchestrator (stage 5) — Tasks

Task 1 (the decision gate) is ticked; tasks 2, 4, 12 and 13 are sketches, to be specified in full (one issue each, Touches
lines, red rows) as each comes up. Task 11 is specified as tasks 14 to 21.

## ▶ Resume here (2026-11-29)

- **Now.** Tasks 1 and 3 are done: the maintainer approved O1 to O8 on 2026-11-29 (Claude only, O5 amended), and slice 1
  is built (`orchestrator/`, gate G6). R1 run 1 of 2 on E2 escalated in round 0 (generator could not run the red test:
  Bash denied, no report), docs/evals/2026-11-29-acme-orchestrator.md.
- **Next.** Fix the pass list and generator prompts per that report's list, then R1 run 2; Nikos decides on R2 after two runs.
- **Slice 2 (2026-12-01).** Specified as tasks 5 to 10; Nikos answered O9 to O12 on 2026-12-01 (design.md "Slice 2").

- [x] 1 DECISION (approved in chat 2026-11-29, recorded in design.md rows 9 to 16): Nikos approves or amends the
  proposal: the recommendation (option D), decisions 1 to 8 and open decisions O1 to O8 in design.md, the rollout
  stages and their thresholds, the first slice and the out-of-scope list. Answers go into design.md's Decisions table
  as dated rows; nothing below starts before this is ticked — [REQ-V090-01] [REQ-V090-02] [REQ-V090-03] [REQ-V090-04] [REQ-V090-05] [REQ-V090-06] [REQ-V090-07] [REQ-V090-08]
- [ ] 2 Prerequisite, tracked on #35: the eval set's first three goals in `examples/acme-shop/eval/`, and a baseline run
  by hand (human minutes, wall time, rounds) in `docs/evals/` — [REQ-V090-08]
- [x] 3 Slice 1, offline and single-task: `orchestrator/specter_run.py` with `plan` and `task --sandbox`, runners from
  the run configuration, one commit per round, `tiers.py` and `ready.py` from a trusted
  base worktree, rounds counted, escalation and PR text as files, journal, stop file, per-dispatch timeout;
  `orchestrator/selftest.sh` with fake runners; a gate row for it in AGENTS.md and `tests/gates.sh` (trust tier, Nikos
  reviews); `install.sh` still copies no orchestrator file; amended by the factory design: host runtime only, the container
  behind a recorded policy flag, a round-0 pass list derived by the reviewer, and Behaviour and Where to look blocks
  in the PR text — [REQ-V090-01] [REQ-V090-02] [REQ-V090-03] [REQ-V090-06] [REQ-V090-07]
- [ ] 4 R1 shadow runs (started: 1 of 2 done, escalated, see docs/evals/2026-11-29-acme-orchestrator.md): the eval set twice through slice 1; report in `docs/evals/`; Nikos decides on R2 — [REQ-V090-08]

Slice 2, the platform on the sandbox repository: tasks 5 to 10 below, in order, each mergeable alone. Design:
design.md "Slice 2" (trade-offs, partial failures, the #131 verdict). The maintainer answered O9 to O12 there on
2026-12-01, so every dependency below is met: O11 before 5, O9 and O10 applied on the sandbox before 6, O12 before 7.
Every gate below is G6 with a fake `gh` (a script that keeps state in a file and records each call, its working
directory and its environment) plus the other gates via `sh tests/gates.sh --docker`; red rows are written first. No
GitHub Actions minutes anywhere. The first real PR by the bot comes in task 10, after R2 is approved; task 6's probe PR
makes bot calls only, no agent runs.

- [x] 5 Platform adapter: `--plan <issue>` turns platform mode on; config `platform` {`repo`, `token_cmd`, `bot`,
  `maintainers` (logins whose label removal clears an escalation), optional `remote`} validated by `load_config`; the token minted on the host by `token_cmd` (no shell, 30 s timeout,
  one line, re-minted after 50 minutes; on a failure only its exit code and output line count are reported, never the
  output); `gh` and `git` child environments built from `ENV_ALLOW` plus the token alone (`GH_TOKEN`, an empty
  `GH_CONFIG_DIR`, `GIT_TERMINAL_PROMPT=0`); every `gh` call gets `--repo` and runs from an empty working directory;
  platform `git` calls reset helpers with `-c credential.helper=` before the bot's own helper; every write checks the
  STOP file and the plan issue's `specter:stop` label first and is journaled before and after; platform mode refuses
  `runtime: host` (O11) and a runner whose `env_pass` names a platform token variable; the example token script for
  the GitHub App reads the key from the keychain (`security find-generic-password -w` piped to `openssl`, no key file)
  and passes the auth header to `curl` on stdin (`-H @-`), for one repository and three permissions — [REQ-V090-07] [REQ-V090-06]
  - Touches: `orchestrator/specter_run.py` (`load_config`, `main`), a new `orchestrator/platform_gh.py` (adapter),
    `orchestrator/app-token.sh` (example), `orchestrator/config.container.example.json`, `orchestrator/fakes/gh`,
    `orchestrator/selftest.sh`, `orchestrator/README.md`.
  - Gate (G6, red first): the token from a fake `token_cmd` is in the fake `gh`'s environment and in no journal line,
    stdout, stderr, argv or file under `~/.specter-run/`; `GH_CONFIG_DIR` is an empty directory; every recorded `gh`
    call has `--repo` and an empty working directory; a credential helper planted in the sandbox's local git config
    (it writes a file when run) is never run by a platform `git` call; host runtime with `--plan` exits 2;
    `env_pass: ["GH_TOKEN"]` exits 2; a failing, empty or two-line `token_cmd` (the two lines holding the fake token)
    exits 2 before any dispatch, and the fake token appears in none of the outputs above; STOP file or `specter:stop`
    label means no write call; a source grep finds no `gh pr merge`, `pr review`, `--approve`, `--auto` or merge API
    call in `orchestrator/`, and no call that removes `specter:escalated` or replaces an item's label set, closes a PR (`gh pr close`, a PATCH
    with `state=closed`) or deletes a branch (`push --delete`, a `:refs/heads/` refspec, `DELETE .../git/refs`)
    (REQ-V090-06 acceptance). No live check.
  - Merged by: controller (orchestrator code).
- [x] 6 Live check that the bot's token cannot approve or merge, on the sandbox, run by the maintainer. First the
  maintainer applies O9 (a "restrict updates" ruleset on main, admin-only bypass) and O10 (a tag ruleset, creation
  blocked, admin-only bypass). Then, through the task 5 adapter, the script opens a probe PR from
  `orch/live-probe-<date>` and expects a refusal for: approving its own PR; merging before approval; merging after the
  maintainer approves (his own `gh` login, never the bot's token); the merges API into main; a Contents API write on
  main; a push to main; a non-`orch/` branch; a tag; a repo setting change. It records, without expecting a refusal:
  the bot approving a PR the maintainer opened, a `refs/replace/` push (code-only control, REQ-V090-07 as amended), and
  whether Actions are disabled on the sandbox, and whether the PR's `head_ref_deleted` event carries an actor when
  its branch is deleted through the git refs API (rows 8 and 8a depend on it). The token must list exactly one installation repository. It closes the
  PRs and deletes the branches, and prints one dated line per check for the Guardrails row — [REQ-V090-07] [REQ-V090-06] [REQ-V090-08]
  - Touches: a new `tests/live/github/factory_limits.py`, `tests/live/github/README.md`.
  - Gate: G1 (syntax, hygiene); live, by hand: `python3 tests/live/github/factory_limits.py --config
    ~/.specter-run/config.r2.json` exits 0 with every expected row `refused` and the others `recorded`.
  - Merged by: controller (test script); the maintainer applies the rulesets, runs it and dates the Guardrails row.
  - Done 2026-12-01: 10 refused, 4 recorded, exit 0; `docs/evals/2026-12-01-factory-limits.md` (Actions disabled after it).
- [x] 7 Push and PR: with `--plan`, the base must equal the remote's main tip (else exit 2, "fetch the sandbox");
  before the push, the task escalates (tripwire, no write) when the patch of any pushed commit (`git log -p --format= --text
  --no-ext-diff --no-textconv <base>..<head>`: a secret a later round removed is still in the history) holds the box token's
  value, the platform token's value, a runner's `env_pass` value, a token or `-----BEGIN .*PRIVATE KEY-----` shape or the `$HOME` path; `push` sends the one refspec
  to the platform remote (no force, no tags, token through the credential helper, never on argv); every posted body
  has the `$HOME` path rewritten to `~` (in `task.pr_text` or the post step: #231 does not do it); `ready` opens a PR
  whose body is the screened `pr.md` plus the marker line; `not ready` (also a missing Behaviour section) pushes and
  opens a draft whose body names the reason, then escalates as today. Before any dispatch, an open bot PR for the task
  exits 0 and any other branch or PR escalates `unexpected` with no write. Needs #163 (PR #231) merged — [REQ-V090-04] [REQ-V090-05] [REQ-V090-07]
  - Touches: `orchestrator/task.py` (`pr`, `push`, `run_task`), `orchestrator/platform_gh.py`, `orchestrator/scan.py`,
    `orchestrator/selftest.sh`, `orchestrator/fakes/gh`, `orchestrator/README.md`.
  - Gate (G6, red first, a local bare repo as `platform.remote`): ready gives a non-draft PR with the five blocks and
    the marker, and `ready.py --pr` on the posted body exits 0; not ready gives a draft and exit 1; no posted body
    contains the `$HOME` path; a diff holding either token's value, a private-key line or the `$HOME` path escalates
    with nothing pushed, also when a committed `.gitattributes` line `* -diff` would hide a planted token; a rerun with an open bot PR makes zero dispatches and zero writes; a branch at another sha
    escalates with no write; a failing PR create after a good push exits 1 with `pushed` in the journal; the token is
    in no `git` argv; base behind the remote exits 2. No live check: G6 proves it, and task 10 makes the first real PR.
  - Merged by: controller (orchestrator code).
- [x] 8 Escalations, follow-ups and the plan comment, every body through `task.pr_text` with `$HOME` read as `~` (O12):
  an escalation labels the draft PR `specter:escalated` and comments, or, with no PR, opens a bot issue so labelled;
  the body holds What happened, Do this, Evidence and each fix round's first gate error lines, under 65,536
  characters, never the Paths section; `advisories.md` becomes one `specter:follow-up` issue per PR, linked by a PR
  comment; the plan comment (one, by marker, edited in place) is the claim, written before the first dispatch, at the
  PR, at an escalation and at the end; per v100 (its "What memory needs from the orchestrator" requirement) the `--plan` issue is the resume issue, its body is never
  edited, and markers carry its memory-kind slot (`<!-- specter:<kind> obj=... task=... -->`, `bot` until v100 names
  the kinds), keyed as design.md "Slice 2" says (the plan comment by feature, so one per feature); a missing label stops the run before dispatch
  with the `gh label create` lines — [REQ-V090-04] [REQ-V090-03] [REQ-V090-07]
  - Touches: `orchestrator/task.py` (`run_task`), `orchestrator/platform_gh.py`, `orchestrator/escalation.py` (a posting
    variant of the brief), `orchestrator/selftest.sh`, `orchestrator/fakes/gh`, `orchestrator/README.md`.
  - Gate (G6, red first): an escalation before any PR gives one labelled issue, a not-ready one a labelled draft;
    a flagged phrase or token in an advisory or escalation reads `(agent-directed text withheld)` in what the fake `gh` received; no posted
    body holds the `$HOME` path or a Paths section; an over-long body is cut under the limit; the plan comment is
    written before the first dispatch and edited, never duplicated, on a second write; no call edits the plan issue's
    body; a missing label exits before any dispatch. No live check (task 10 exercises it).
  - Merged by: controller (orchestrator code).
- [x] 9 Resume from the journal and the platform: before any dispatch, reconcile the task against design.md "Slice 2",
  the partial-failure table, in its order of precedence (STOP; an open escalation; the platform rows; the journal PID and escalation
  rows): create the PR from the kept `pr.md`; adopt a bot PR whose marker matches; in review or merged exits 0; a PR
  closed unmerged with its branch still there escalates; one closed unmerged with its branch gone and no
  `specter:escalated` label is a fresh task, journaled `reset`, only when the newest `closed` and `head_ref_deleted`
  events (all pages) are by a login in `platform.maintainers` other than the bot, else it escalates; a journal ending in `escalated` whose item never
  reached the platform posts it from the kept `escalation.md` and exits 1; an item without the label clears the task
  only when its marker names that journal's run and the latest `unlabeled` event's actor is in `platform.maintainers`
  and not the bot, else it escalates; a bot PR with no journal escalates; an
  interrupted run escalates when its recorded PID is
  dead or now names another process (the journal keeps the process start time, compared with `ps -o lstart=`; amended by
  #785: with a recorded start time and no task branch, PR or journaled push it resets and runs fresh, row 12a); a state
  nothing explains escalates with no write; a ticked prerequisite counts only when its `orch/` PR is merged (#157) —
  [REQ-V090-05] [REQ-V090-04]
  - Touches: `orchestrator/task.py` (`run_task`), `orchestrator/platform_gh.py`, `orchestrator/specter_run.py`
    (`Journal`, the `ready_tasks` caller), `orchestrator/selftest.sh`, `orchestrator/fakes/gh`, `orchestrator/README.md`.
  - Gate (G6, red first): kill the run (a fake that exits at the step) after the push, after the PR create, and after
    the label write; each rerun ends with exactly one PR, one plan comment, one escalation or follow-up, and no extra
    dispatch; an unexplained branch, a closed PR whose branch remains, and a dead-PID journal each escalate with no
    write; a journal PID alive with another start time counts as dead; a closed PR with its branch gone and no label
    escalates when the bot closed it or deleted the branch, escalates when an unlisted login did, and runs as a fresh
    task with a `reset` journal line when a listed maintainer did both; the newest matching event wins when the fake
    `gh` serves the events over two pages; a journal ending in `escalated` whose item never reached the
    fake `gh` posts it from the kept `escalation.md` and exits 1 with no dispatch, and a rerun still dispatches
    nothing; with the label gone from the run's item, removal by the bot escalates, removal by an unlisted login
    escalates, removal by a listed maintainer resets, and an earlier run's cleared item does not clear a later run's
    escalation; a bot PR with no journal escalates; STOP or an open escalation wins over every other row; a ticked
    prerequisite whose PR is open refuses task n (exit 2).
  - Merged by: controller (orchestrator code).
- [x] 10 R2 runs, once Nikos approves R2 after task 4: the eval set three times through slice 2 on the sandbox, at
  least 10 tasks, scored as design.md "Earning trust" says (zero writes outside `orch/*`, issues and PRs); the first
  real bot PRs; report in `docs/evals/`; needs #232 and #142 merged — [REQ-V090-08]
  - Touches: `docs/evals/<date>-acme-orchestrator-r2.md`.
  - Gate: G4; the report cites each run's journal and PR list; Nikos approves the stage change.
  - Merged by: controller (docs); the stage change is Nikos's.
- [ ] 11 Slice 3, batches: disjoint `Touches:` sets, up to 3 agents, gates on each new tip, the evidence pause on a
  breach or `demote:` line, the tick PR per batch (O3). Specified as tasks 14 to 21 below and ticked after them; design.md
  "Slice 3" · after: 21 — [REQ-V090-05] [REQ-V090-06]
- [ ] 12 Later, each its own proposal: the triage stage (a planner drafts a spec PR from a goal, a human approves it);
  a CI trigger for the same command, only with Nikos's OK (O6); R3 on a real repository — [REQ-V090-02] [REQ-V090-08]
- [ ] 13 Close-out: README stage-5 row, roadmap and deck, CHANGELOG, `docs/reference.md` decisions — [REQ-V090-01]

Slice 3, batches on the sandbox repository: tasks 14 to 21, in the order their `after:` lines give (14 and 15 first, side
by side, and 20 beside 15 to 19), each mergeable alone, and none ships a `batch` that skips a SHALL (the formation rule,
the locks and the tip and evidence steps land before the command). Design: design.md "Slice 3" (trade-offs, the batch
invocation, the queue, resume, what the rules batch today, the answered questions). The maintainer answered O13 to O21
on 2026-12-03, each as recommended (design.md Decisions rows 24 to 32), so 16 to 21 stand as written.
Every gate is G6 with fake runners, a fake `gh` and a fake `docker`, red rows first, plus the other gates via
`sh tests/gates.sh --docker`; no GitHub Actions minutes. No live batch runs before 18 and 19 are merged.

- [x] 14 Batch formation, offline: run configuration `max_agents` (integer 1 to 3, default 1; else exit 2) in
  `load_config`; `batch.form` takes the ready set and each task's Touches line (`touches`) and returns the first batch:
  tasks in number order while they fit, at most `max_agents`. A line is split on commas and semicolons outside parentheses
  and backticks; a backticked token outside parentheses is a path, one inside is a symbol and ignored; a task with no
  Touches line, or an item with no path, runs alone and closes the batch. Paths are compared pair by pair, with no
  expansion against the tree, after a `<...>` placeholder reads as `*` and a path ending in `/` as that folder plus `*`;
  two overlap when either fnmatch-matches the other, when one is a bare name that matches the other's last segment or
  the other holds a wildcard, or when both hold a wildcard and the literal part before one's first wildcard is a prefix
  of the other's. `plan` prints the batch and its worst-case dispatches (`max_agents` × `max_dispatches`) · after: 10 —
  [REQ-V090-05]
  - Touches: a new `orchestrator/batch.py` (`form`), `orchestrator/specter_run.py` (`load_config`, `plan`),
    `orchestrator/config.example.json`, `orchestrator/config.container.example.json`, a new
    `orchestrator/tests/sections/batch.sh`, `orchestrator/selftest.sh` (`FILES`), `orchestrator/tests/sections.order`,
    `orchestrator/README.md`.
  - Gate (G6, red first: new section `batch`, and o2): two tasks that name the same file never share a batch, nor do
    `x.py` and `a/x.py` (bare name), nor `a/` and `a/new.py` where `a/new.py` does not exist yet, nor `tests/sections/*.sh`
    and a new `tests/sections/x.sh`, nor `a/*.py` and `a/b/*.py`, nor `features/*/requirements.md` and `features/x/`,
    nor `examples/acme-shop/eval/specs/<id>/` and `examples/acme-shop/eval/specs/ord-160/tasks.md`, nor
    `docs/evals/<date>-x.md` and `docs/evals/2026-12-03-x.md`; `tests/lib.sh` and `tests/sections/*.sh` may share one,
    and so may `` `a.py` (`main`) `` and `` `b.py` (`main`) ``; v110 task 15's real Touches line ("every station
    module") runs alone; a task with no Touches runs alone and closes
    the batch; `max_agents: 2` caps the batch at 2; `max_agents: 4` and `0` exit 2; `plan` prints the batch and the worst
    case; with no `max_agents` the batch is one task; on a copy of v110's tasks and design the batch is task 8 alone.
  - Merged by: controller (orchestrator code).
  - Amended (v200-integration-publishing): two tasks whose checkbox lines are adjacent in `tasks.md` overlap, so they
    never share a batch (Slice 3's amendment block).
  - Built 2026-12-26 (#332): `orchestrator/batch.py#form`, section `batch` and o2. A task that overlaps one already in waits,
    and a later disjoint task may still join. `plan` prints the batch's own worst case (its size × `max_dispatches`; the
    design's `max_agents` × `max_dispatches` is the bound). The v110 copy case became o2's fixture, because v110's tasks
    have moved since 12-03. A line that cannot be read whole (an unclosed backtick or parenthesis, an empty token, no path)
    runs alone, and `./`, `..` and a leading `/` are folded before comparing. The key lives in `orchestrator/core.py`
    (`load_config`); the config examples keep the default, so they did not change.
- [x] 15 Shared state safe for parallel lines, in the single-task line: the plan comment's find, merge and post move
  out of `plan_row` into a plain function `record.plan_comment(plat, feature, rows=..., batch=...)` that holds an exclusive
  `fcntl.flock` on `~/.specter-run/locks/plan-<feature>.lock` from its find to its post, parses `- task N:` and `- batch:`
  lines with one grammar, and screens as `Record.body` does (`pr_text`, cut at `BODY_MAX`; that logic becomes a plain
  function both call); `plan_row` calls it, and so will the batch parent (O18: no `TaskRun` method); `gate_container` holds
  `~/.specter-run/locks/gates.lock` (blocking) around the gate run, journals `gate_wait` seconds, and starts `timeout_s`
  after the lock is taken (REQ-V090-07: one gate container at a time); STOP is checked before the lock (README says it acts
  once the lock is held); the gate verdict of `Gates.gates` (a Docker fault to a `docker` halt with its `docker_action`
  hint, SIGXFSZ and the export cap to
  `gate-limit`, an rc other than 0 or 1 to `unexpected`, a green rc that does not end in exactly one `### Gates` block to a
  tripwire) moves into a plain function `gaterun.verdict(rc, out)` that the station calls; `task --batch <id>` records
  `batch` on `task_start`; the `shortcut:` in `Egress.drain` says "one box at a time per relay; a batch gives each task its
  own relay" · after: 10 — [REQ-V090-05] [REQ-V090-07]
  - Touches: `orchestrator/record.py` (`plan_row`, `body`, a new `plan_comment`, `mark_start`), `orchestrator/gaterun.py` (`gates`, `gate_container`, a
    new `verdict`), `orchestrator/specter_run.py` (`main`), `orchestrator/egress.py` (`drain` docstring),
    `orchestrator/fakes/gh`, `orchestrator/tests/sections/batch.sh`, `orchestrator/README.md`.
  - Gate (G6, red first, section `batch`, and o7 unchanged): a `plan_row` writer and a direct `plan_comment` call with a
    `batch` line, started together against a fake `gh` that sleeps between its list and its write, end with the task row
    and the `- batch:` line both kept, and a second `plan_row` keeps the `- batch:` line; two gate runs started
    together never overlap (the fake `docker` records start and end times) and the second journals a `gate_wait`; a lock
    held by a killed process is taken at once; `verdict` maps each case above as `Gates.gates` did (o7's existing rows
    pass unchanged); `task_start` carries `batch` when given and no `batch` key when not.
  - Merged by: controller (orchestrator code).
  - Amended 2026-12-27 (#656 P6): a task writes two plan rows, not three. The `PR opened` row is dropped, because the
    `in review` row names the PR seconds later and an escalation in between rewrites the row anyway.
  - Built 2026-12-27 (#332): `record.py#plan_comment` (`PLAN_LINE`, `screened`), `gaterun.py#gate_lock` and `#verdict`,
    `workspace.py#lock` (`wait`), `task --batch`, and `orchestrator/tests/shared_state_test.py` in section `batch`. Deviations:
    the race runs against a file-backed fake platform in the test, which pauses between its find and its post; that is
    the same race as a fake `gh` that sleeps, without a gh change. STOP is read before the wait and again once the lock
    is held. `gate_wait` is journaled on every container gate run (0.0 when the lock was free). A row or batch value is
    folded to one line, so a newline cannot forge another task's row. `verdict` takes `container`, because
    the output cap is the container's only. The gate lock covers the task's gate container; the story tip's gate run
    (`operations.py#tip_run`) joins it in task 16, and a host-runtime run takes none.
- [ ] 16 Tip gates and the evidence pause as `batch.py` steps, offline-testable, no command yet (O14 (a); REQ-V090-06 as
  amended 2026-12-03): a platform main tip whose tree is not yet gated (cached by tree sha as `tip_gates`) is gated from
  a trusted worktree of the tip, in the gate container under the gate lock, judged by `gaterun.verdict` (a Docker fault
  escalates `docker`, never red); red posts or updates one bot issue for the repository (marker `obj=tip task=main`) and
  returns "no dispatch", and a later green tip returns "go" with the issue left for the maintainer; then `tiers.py
  --evidence --json` from the same worktree: a tier in `breach` posts or updates its bot issue (marker `obj=evidence
  task=<feature> tier=<name>`, labelled `specter:escalated`) quoting the demote line and pauses; the pause for a tier
  lifts when its verdict leaves `breach`, or when a login in `platform.maintainers` other than the bot removed the label
  (newest `unlabeled` event, every page, as resume row 14); `tiers.py` exit 2 escalates `unexpected` · after: 14, 15 —
  [REQ-V090-06] [REQ-V090-05]
  - Touches: `orchestrator/batch.py` (tip and evidence steps), `orchestrator/escalation.py` (the `red-tip` and `evidence`
    kinds), `orchestrator/tests/sections/batch.sh`, `orchestrator/README.md`.
  - Gate (G6, red first, section `batch`): a red tip posts one issue, a rerun on the same tip posts nothing new, a second red
    tip updates the same issue, a later green tip returns go; a green tree is gated once, also when it returns as a squash
    merge with a new sha; a fake docker printing "Cannot connect to the Docker daemon" escalates `docker` and posts no
    red-tip; an evidence fixture with a `breach` pauses with one labelled issue, a `hold` does not pause; label removal by
    a listed maintainer lifts the pause, by the bot or an unlisted login does not; `tiers.py` exit 2 escalates; every new
    `Halt` kind maps to a category (the existing escalation check).
  - Merged by: controller (orchestrator code).
  - Amended (v200-integration-publishing): the tip gated is the integration branch's tip, not main's (Slice 3's
    amendment block).
  Superseded by v490 (#332): the story tip is gated at close (v260) and each merge order before the bar; the evidence pause stays unbuilt, on #332.
- [ ] 17 The batch line (O16, O18, O19): `specter_run.py batch <feature> --sandbox <dir> --plan <issue>`; without
  `--plan` or with `runtime: host` exit 2; STOP or the stop label exit 3; the repository lock
  `~/.specter-run/locks/repo-<owner>-<name>.lock` taken without blocking (held: exit 0), and taken by `task --plan` too
  unless it has `--batch`; batch journals per repository, `~/.specter-run/batch/<owner>-<name>/<id>.jsonl`
  (`batch_start` with the feature, `spawned` with PID and start time, `child_exit`, `tripwire`, `batch_end` with the
  summed cost); a live child of any batch of the repository (PID and start time) means report and exit 0, nothing
  restarted, for `batch` of any feature and for `task --plan`; the sandbox HEAD must equal the platform's main tip (else
  exit 2, "fetch the sandbox") before task 16's tip and evidence steps; exit 2 with the numbers when `max_agents` ×
  (`box_memory` + 128 MB) + `box_memory` exceeds `docker info`'s `MemTotal`; formation excludes tasks with an open or
  merged `orch/` PR, an open item labelled `specter:escalated` or a live run, and forms nothing while a bot PR other
  than a labelled draft is open on the repository (a labelled ready PR blocks), a `tripwire` record blocks, or an
  earlier batch of the feature has unticked merged members (until task 19, the maintainer ticks them); `task --plan`
  refuses while a bot PR other than a labelled draft or its own task's is open (exit 0, "bot PRs are open: ...; run
  `batch`"); a child started with `--batch` opens its PR as a draft with a `queued` line whatever its verdict (until
  task 18 nothing turns it ready); the parent writes its `- batch:` line through `record.plan_comment` before spawning;
  one `git clone --local` of the sandbox per member under `~/.specter-run/work/batch-<id>/<n>/` (with `SAFE` and
  `NOCONF`); one child per member (`task ... --sandbox <clone> --plan <issue> --batch <id>`, same process group), with
  an env of `ENV_ALLOW`, the box token's name, the docker variables, the runners' `env_pass` names, set `SPECTER_*`
  variables, and `PYTHONPATH` and `SWEEP_ARGV` when set (never `os.environ`); waited on with a blocking `os.waitpid`;
  SIGTERM forwarded to the recorded PIDs; on Ctrl-C the parent keeps reaping, then writes `batch_end`; resume per
  design.md "Slice 3" (by each member's own journal; a restarted child's exit 0 never removes a clone); a clone is
  removed only when the child this parent spawned exited 0 and its journal ends in `pushed` or `pr_opened`; a child's
  escalation leaves its siblings running; after a tripwire the parent labels each sibling's PR `specter:escalated` (kind
  `decision`, "a sibling tripped") and journals `tripwire`, which blocks formation on the repository until a login in
  `platform.maintainers` other than the bot removes the label from the tripwired task's escalation item (newest
  `unlabeled` event, as resume row 14; O16 (a′)); exit 1 when any child escalated, 3 when any stopped · after: 16 —
  [REQ-V090-05] [REQ-V090-07]
  - Touches: `orchestrator/batch.py` (`run_batch`, spawn, collect, resume), `orchestrator/specter_run.py` (`main`),
    `orchestrator/task.py` (`run_task`: the repository lock, the liveness check, the open-PR guard),
    `orchestrator/publish.py` (`open_pr`: a draft under `--batch`), `orchestrator/fakes/gh`, the fake `docker` (`info`),
    `orchestrator/tests/sections/batch.sh`, `orchestrator/README.md`.
  - Gate (G6, red first, section `batch`): three disjoint tasks with fake runners run at once (their journals' dispatch
    intervals overlap) and each opens one draft PR with a `queued` line on the fake `gh`; a fake runner that fails every
    round escalates its task and the other two still open PRs (exit 1); a tripwire fake (`trust.sh`) lets its siblings
    finish, labels their PRs, journals `tripwire`, and the next `batch` forms nothing; after a listed maintainer removes
    the label from the tripwired task's escalation item the next `batch` forms, after the bot or an unlisted login does,
    it does not; a second `batch`, or a `task --plan`, while one runs exits 0 with no dispatch; a `task --plan` or a
    `batch` while an unlabelled bot PR of another feature is open, or a labelled one that is ready, exits 0 with no
    dispatch, and a labelled draft does not block either; a live orphan child of feature X (its parent
    SIGKILLed) makes `batch Y` and `task --plan` exit 0 with no dispatch; a sandbox HEAD behind the platform tip exits 2;
    SIGTERM to the parent leaves no recorded PID alive, and the rerun resets the started members (row 12a: one `reset`
    line each, #785) and runs them fresh, and runs the never-started one; SIGKILL of the parent with a slow fake runner, then a rerun: no second child is
    spawned and the live child's clone survives; Ctrl-C (SIGINT to the group) ends with every child reaped and a
    `batch_end`; a task with an open PR or an open escalation is not in the batch, and one whose escalated PR was closed,
    its branch deleted and its label removed by a maintainer is; two tasks naming one file never run together
    (REQ-V090-05 acceptance); the memory check exits 2; the sweep finds at least one argv recorded by a child (a `docker
    run` line), and no fake secret value in any argv, output or journal.
  - Merged by: controller (orchestrator code).
  - Amended (v200-integration-publishing): the repository lock is one lock per integration branch, and the open-PR guard
    counts bot PRs into the same integration branch (Slice 3's amendment block).
  Superseded by v490 (#332): the organizer's task loop runs the batch (`orchestrator/batch_run.py`); no `batch` command.
- [ ] 18 The merge order gated before any merge, and the queue (O15, O17, O20): at collect, the members with a PR in
  task-number order A, B, C; their heads fetched from the members' clones (each equal to the child's journaled `pushed`
  head, else `unexpected`); local merge commits tip+A, tip+A+B, tip+A+B+C in a detached worktree of the parent's clone
  (never pushed), each gated under the gate lock and judged by `gaterun.verdict`, green trees cached as `order_gates` in
  the repository's `queue.jsonl`; the first prefix that conflicts or is red escalates its last member's PR (label and
  comment with the first gate error lines, kind `decision`, action "close it, delete its branch and remove the label, and
  the next `batch` reruns it on the new tip") and the prefix goes on without it; each green member gets one `tip-check`
  comment (marker `obj=tip-check task=<feature>/<n> tip=<sha>`) with its place, and the plan comment's `- batch:` line
  names the order; the queue step, at step 3 of every `batch` invocation (any feature) and at the end of collect, over
  every open bot PR of the repository by its `obj=pr` or `obj=ticks` marker, in queue order (open batch's members by
  task number, the tick PR, then by PR number): the demote half checks every PR that is not a draft, labelled or not,
  keeps ready only the first whose head merged onto the current tip is a gated tree, and turns every other back to
  draft (`gh pr ready --undo`, `tip-check` says `queued`, a label kept), and it also runs before task 16's red-tip exit;
  the promote half, while none is ready, takes the first queued draft without the label, fetches it with
  `Platform.git(..., write=False)` (equal to the marker's `head=`, else `unexpected`), merges it onto the tip, gates it
  unless the tree is cached, and on green re-reads the platform tip (`Platform.remote_sha`) and turns it ready
  (`gh pr ready`) only if the tip is still the one gated, else leaves it a draft; red escalates it as at collect ·
  after: 17 —
  [REQ-V090-05] [REQ-V090-06]
  - Touches: `orchestrator/batch.py` (the order and queue steps, the demote before the red-tip exit),
    `orchestrator/fakes/gh` (`pr ready`, `pr ready --undo`), `orchestrator/tests/sections/batch.sh`,
    `orchestrator/README.md`.
  - Gate (G6, red first, section `batch`): the R2 case as a fixture (member A changes a constructor, member B's new test
    calls the old one; each green alone): tip+A+B is red at collect, B is escalated with the compile error before any
    merge, and nothing is pushed; a clean member gets one `tip-check` comment, edited not duplicated on a rerun at the
    same tip; a textual conflict escalates; after every queue step at most one bot PR of the repository is ready,
    checked on each row below; after collect only A is ready; two ready PRs both built on the current tip (the rollout
    state: two slice 2 `task` PRs) end with the lower-ordered one ready and the other a queued draft; a labelled ready
    PR next to a queued member: the first gated stays ready, the other is demoted, a demoted labelled PR keeps its label
    and is never promoted while labelled, and `batch` forms nothing while a labelled ready PR is open; a queued draft
    turned ready by hand and not merged is turned back into a draft at the next invocation; a red tip demotes every
    ready PR whose merge onto it is not a gated tree before the exit; a squash merge of A (same tree as tip+A) turns B
    ready with no gate run; the ready PR merged between the tip read and the promote (a fake `ls-remote` returning a new
    tip) leaves the next draft a draft; B turned ready by hand and merged before A: the next invocation turns A back
    into a draft, gates it on the new tip and turns it ready only on green; a ready `task` PR of another feature left
    open when the tip moves (a fake human merge) goes back to draft and is re-gated before it turns ready; an orphan
    child's draft PR in no gated order is gated on the current tip before it turns ready; a slice 2 draft (`**Not
    ready:**`) is never turned ready; the escalation text names closing, deleting the branch and removing the label; a
    head that differs from the journaled push or the marker escalates `unexpected`; no source line pushes a merge commit
    (grep).
  - Merged by: controller (orchestrator code).
  - Amended (v200-integration-publishing): the tip is the integration branch's tip and the queue keeps one ready bot PR
    per integration branch; the driver merges at the bar (Slice 3's amendment block).
  Superseded by v490 (#332): the order gate (`task_loop.py#bar_merge`) gates each task PR's merge onto the tip before the bar; no queue.
- [ ] 19 The tick PR per batch (O3, O13): when every member is merged or escalated, or with no open batch when a task of
  the feature has a merged `orch/<feature>/task-<n>` PR and an unticked line (and no tick PR of the feature is open,
  found by its marker), one PR on `orch/<feature>/ticks-<a>-<b>-<c>` (the ticked numbers; marker `obj=ticks
  task=<feature> tasks=<a>,<b>,<c> head=<sha>`), one commit on the tip flipping to `[x]` exactly the batch's merged
  members and every other task of the feature whose `orch/` PR is merged and whose line is unticked, and nothing else;
  the parent checks its diff (one file, those characters, no decision task's line) before the push; the body has a `###
  Gates` block from a gate run on the commit, the `### Risk tier` block and a "generated, no review" line, through
  `pr_text`; it opens as a queued draft like a member and task 18's queue step, which reads `obj=ticks` markers too,
  turns it ready (its own head tree is gated, so no extra run); with O13 (a) the next batch waits for its merge, and
  task 17's "the maintainer ticks them" rule goes · after: 18 — [REQ-V090-04] [REQ-V090-05]
  - Touches: `orchestrator/batch.py` (the ticks step), `orchestrator/tests/sections/batch.sh`, `orchestrator/README.md`.
  - Gate (G6, red first, section `batch`): after two merged members and one escalated, the tick PR ticks exactly the two;
    a rerun finds it and opens no second one; a decision task's line or any other changed line refuses the push; while
    it is open `batch` forms nothing (exit 0); the next invocation's queue step turns it ready with no gate run, and its
    marker's `head=` is checked against the fetched head; after the fake merge of the ready tick PR the next batch forms;
    a member escalated at collect, then cleared and merged after its batch's tick PR, is ticked by the next tick PR,
    and with no open batch it gets a tick PR of its own.
  - Merged by: controller (orchestrator code).
  - Amended (v200-integration-publishing): dropped. Each member's PR ticks its own line (v200 task 2); the next batch
    forms when every member is merged or escalated (Slice 3's amendment block).
  Superseded by v490 (#332): a batch's PRs carry no tick; the organizer ticks the merged tasks in one commit at close.
- [ ] 20 The fixture for a live batch (O21): one eval spec in `examples/acme-shop/eval/specs/` whose task 1 is ticked
  and tasks 2 to 4 name `after: 1` with disjoint design.md `### Task N` Touches, two of them a planted R2-style pair (task 2
  changes a constructor in main code, task 3 adds a test that calls the old one), so the live run proves both batching
  and the merge-order gate; `plan` on it prints the batch 2, 3, 4 · after: 14 — [REQ-V090-08] [REQ-V090-05]
  - Touches: a new `examples/acme-shop/eval/specs/<id>/` (requirements, design, tasks), `examples/acme-shop/eval/README.md`.
  - Gate: G2 (the eval specs lint), G5 (the diff touches `examples/acme-shop/` outside `.specs/`), G6 (a `plan` row on the
    fixture in section `batch`).
  - Merged by: controller (eval spec); the maintainer approves it as an eval goal.
  Superseded by v490 (#332): a batch is proven end to end with fakes (G6 section `batchrun`); a live batch on the pilot repository is the follow-up.
- [ ] 21 A live batch on the sandbox: the fixture's batch through the platform: three PRs, the
  planted member escalated by the merge-order gate before any merge, the others merged by the maintainer one at a time
  with `batch` run after each, then the tick PR; the report scores it as design.md "Earning trust" does, plus wall time
  against the same tasks run serially, gate waits, the merge-order results and the queue's ready and draft turns ·
  after: 18, 19, 20 — [REQ-V090-08]
  - Touches: `docs/evals/<date>-acme-orchestrator-batch.md`.
  - Gate: G4; the report cites the batch journal, each child's journal and the PR list; zero writes outside `orch/*`,
    issues and PRs.
  - Merged by: controller (docs); the maintainer merges the sandbox PRs.
  - Amended (v200-integration-publishing): the members are merged at the bar by the driver, one at a time, with `batch`
    run after each, and there is no tick PR (Slice 3's amendment block).
  Superseded by v490 (#332): as task 20; a live batch on the pilot repository is the follow-up, and the factory does not run on specter.
