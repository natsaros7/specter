# v090 Orchestrator (stage 5) — Tasks

Task 1 (the decision gate) is ticked; tasks 2, 4 and 11 to 13 are sketches, to be specified in full (one issue each, Touches
lines, red rows) as each comes up.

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
  dead or now names another process (the journal keeps the process start time, compared with `ps -o lstart=`); a state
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
  breach or `demote:` line, the tick PR per batch (O3) — [REQ-V090-05] [REQ-V090-06]
- [ ] 12 Later, each its own proposal: the triage stage (a planner drafts a spec PR from a goal, a human approves it);
  a CI trigger for the same command, only with Nikos's OK (O6); R3 on a real repository — [REQ-V090-02] [REQ-V090-08]
- [ ] 13 Close-out: README stage-5 row, roadmap and deck, CHANGELOG, `docs/reference.md` decisions — [REQ-V090-01]
