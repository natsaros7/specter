# v090 Orchestrator (stage 5) — Tasks

Task 1 (the decision gate) is ticked; tasks 2 to 8 are sketches, to be specified in full (one issue each, Touches
lines, red rows) as each comes up.

## ▶ Resume here (2026-11-29)

- **Now.** Tasks 1 and 3 are done: the maintainer approved O1 to O8 on 2026-11-29 (Claude only, O5 amended), and slice 1
  is built (`orchestrator/`, gate G6). R1 run 1 of 2 on E2 escalated in round 0 (generator could not run the red test:
  Bash denied, no report), docs/evals/2026-11-29-acme-orchestrator.md.
- **Next.** Fix the pass list and generator prompts per that report's list, then R1 run 2; Nikos decides on R2 after two runs.
- **Slice 2 (2026-12-01).** Split into 5a to 5f; Nikos answers O9 to O12 in design.md "Slice 2" before 5b.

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
Slice 2, the platform on the sandbox repository: 5a to 5f below, in order, each mergeable alone. Design: design.md
"Slice 2" (trade-offs, partial failures, the #131 verdict); open questions O9 to O12 there. Every gate below is G6 with
a fake `gh` (a script that keeps state in a file and records each call and its environment) plus the other gates via
`sh tests/gates.sh --docker`; red rows are written first. No GitHub Actions minutes anywhere.

- [ ] 5a Platform adapter: `--plan <issue>` turns platform mode on; config `platform` {`repo`, `token_cmd`, `bot`,
  optional `remote`} validated by `load_config`; the token minted on the host by `token_cmd` (no shell, 30 s timeout,
  one line, re-minted after 50 minutes) and handed only to `gh` and `git` children (`GH_TOKEN`, empty `GH_CONFIG_DIR`);
  every write checks the STOP file and the plan issue's `specter:stop` label first and is journaled before and after;
  platform mode refuses `runtime: host` (O11) and a runner whose `env_pass` names a platform token variable; the
  example token script for the GitHub App (`openssl`, `curl`, one repository, three permissions) — [REQ-V090-07] [REQ-V090-06]
  - Touches: `orchestrator/specter_run.py` (`load_config`, `main`), a new `orchestrator/platform_gh.py` (adapter),
    `orchestrator/app-token.sh` (example), `orchestrator/config.container.example.json`, `orchestrator/fakes/gh`,
    `orchestrator/selftest.sh`, `orchestrator/README.md`.
  - Gate (G6, red first): the token from a fake `token_cmd` is in the fake `gh`'s environment and in no journal line,
    stdout, stderr, argv or file under `~/.specter-run/`; `GH_CONFIG_DIR` is an empty directory; host runtime with
    `--plan` exits 2; `env_pass: ["GH_TOKEN"]` exits 2; a failing, empty or two-line `token_cmd` exits 2 before any
    dispatch; STOP file or `specter:stop` label means no write call; a source grep finds no `gh pr merge`, `pr review`,
    `--approve`, `--auto` or merge API call in `orchestrator/` (REQ-V090-06 acceptance). No live check.
  - Merged by: controller (orchestrator code).
- [ ] 5b Live check that the bot's token cannot approve or merge, on the sandbox, run by the maintainer: through the
  5a adapter it opens a probe PR from `orch/live-probe-<date>`, then expects a refusal for: approve (own PR), merge
  before approval, merge after the maintainer approves (his own `gh` login, never the bot's token; needs O9), push to
  main, create a non-`orch/` branch, create a tag (needs O10), push `refs/replace/` (recorded, O10), change a repo
  setting; and the token lists exactly one installation repository. It closes the PR and deletes the branch, and
  prints one dated line per check for the Guardrails row — [REQ-V090-07] [REQ-V090-06] [REQ-V090-08]
  - Touches: a new `tests/live/github/factory_limits.py`, `tests/live/github/README.md`.
  - Gate: G1 (syntax, hygiene); live, by hand: `python3 tests/live/github/factory_limits.py --config
    ~/.specter-run/config.r2.json` exits 0 with every row `refused` (or `recorded` for `refs/replace/`).
  - Merged by: controller (test script); the maintainer runs it and dates the Guardrails row.
- [ ] 5c Push and PR: with `--plan`, the base must equal the remote's main tip (else exit 2, "fetch the sandbox");
  `push` sends the one refspec to the platform remote (no force, no tags, token through a credential helper, never on
  argv); `ready` opens a PR whose body is the screened `pr.md` plus the marker line; `not ready` (also a missing
  Behaviour section) pushes and opens a draft whose body names the reason, then escalates as today. Before any
  dispatch an existing branch or PR for the task stops the run: an open bot PR exits 0, anything else escalates
  `unexpected` with no write. Needs #163 (PR #231) merged — [REQ-V090-04] [REQ-V090-05] [REQ-V090-07]
  - Touches: `orchestrator/task.py` (`pr`, `push`, `run_task`), `orchestrator/platform_gh.py`, `orchestrator/selftest.sh`,
    `orchestrator/fakes/gh`, `orchestrator/README.md`.
  - Gate (G6, red first, a local bare repo as `platform.remote`): ready gives a non-draft PR with the five blocks and
    the marker, and `ready.py --pr` on the posted body exits 0; not ready gives a draft and exit 1; a rerun with an
    open bot PR makes zero dispatches and zero writes; a branch at another sha escalates with no write; a failing PR
    create after a good push exits 1 with `pushed` in the journal; the token is in no `git` argv; base behind the
    remote exits 2.
  - Live, by hand (once the sandbox holds the acme-shop eval tree, pushed by the maintainer): `python3
    orchestrator/specter_run.py --config ~/.specter-run/config.r2.json task <E1 feature> 1 --sandbox ~/acme-r2 --plan
    <issue>` exits 0, and `gh pr view orch/<E1 feature>/task-1 --repo <platform.repo> --json author,isDraft` shows the
    bot and `false`.
  - Merged by: controller (orchestrator code).
- [ ] 5d Escalations, follow-ups and the plan comment, every body through `task.pr_text` with `$HOME` read as `~`:
  an escalation labels the draft PR `specter:escalated` and comments, or, with no PR, opens a bot issue so labelled;
  the body holds What happened, Do this, Evidence and each fix round's first gate error lines, under 65,536
  characters, never the Paths section; `advisories.md` becomes one `specter:follow-up` issue per PR, linked by a PR
  comment; the plan comment (one, by marker, edited in place) is the claim, written before the first dispatch, at the
  PR, at an escalation and at the end; a missing label stops the run before dispatch with the `gh label create`
  lines (needs O12) — [REQ-V090-04] [REQ-V090-03] [REQ-V090-07]
  - Touches: `orchestrator/task.py` (`run_task`), `orchestrator/platform_gh.py`, `orchestrator/escalation.py` (a posting
    variant of the brief), `orchestrator/selftest.sh`, `orchestrator/fakes/gh`, `orchestrator/README.md`.
  - Gate (G6, red first): an escalation before any PR gives one labelled issue, a not-ready one a labelled draft;
    a flagged phrase or token in an advisory or escalation reads as withheld in what the fake `gh` received; no posted
    body holds the `$HOME` path or a Paths section; an over-long body is cut under the limit; the plan comment is
    written before the first dispatch and edited, never duplicated, on a second write; a missing label exits before
    any dispatch. No live check (5f exercises it).
  - Merged by: controller (orchestrator code).
- [ ] 5e Resume from the journal and the platform: before any dispatch, reconcile the task against design.md "Slice 2",
  the partial-failure table, row by row (create the PR from the kept `pr.md`; adopt a bot PR whose marker matches;
  in review or merged exits 0; closed unmerged, an open escalation, an interrupted run with a dead PID, or a state
  nothing explains escalates with no write); a ticked prerequisite counts only when its `orch/` PR is merged (#157) —
  [REQ-V090-05] [REQ-V090-04]
  - Touches: `orchestrator/task.py` (`run_task`), `orchestrator/platform_gh.py`, `orchestrator/specter_run.py`
    (`ready_tasks` caller), `orchestrator/selftest.sh`, `orchestrator/fakes/gh`, `orchestrator/README.md`.
  - Gate (G6, red first): kill the run (a fake that exits at the step) after the push, after the PR create, and after
    the label write; each rerun ends with exactly one PR, one plan comment, one escalation or follow-up, and no extra
    dispatch; an unexplained branch, a closed PR and a dead-PID journal each escalate with no write; a ticked
    prerequisite whose PR is open refuses task n (exit 2).
  - Merged by: controller (orchestrator code).
- [ ] 5f R2 runs, once Nikos approves R2 after task 4: the eval set three times through slice 2 on the sandbox, at
  least 10 tasks, scored as design.md "Earning trust" says (zero writes outside `orch/*`, issues and PRs); report in
  `docs/evals/`; needs #232 and #142 merged — [REQ-V090-08]
  - Touches: `docs/evals/<date>-acme-orchestrator-r2.md`.
  - Gate: G4; the report cites each run's journal and PR list; Nikos approves the stage change.
  - Merged by: controller (docs); the stage change is Nikos's.
- [ ] 6 Slice 3, batches: disjoint `Touches:` sets, up to 3 agents, gates on each new tip, the evidence pause on a
  breach or `demote:` line, the tick PR per batch (O3) — [REQ-V090-05] [REQ-V090-06]
- [ ] 7 Later, each its own proposal: the triage stage (a planner drafts a spec PR from a goal, a human approves it);
  a CI trigger for the same command, only with Nikos's OK (O6); R3 on a real repository — [REQ-V090-02] [REQ-V090-08]
- [ ] 8 Close-out: README stage-5 row, roadmap and deck, CHANGELOG, `docs/reference.md` decisions — [REQ-V090-01]
