# Orchestrator slice 1 (offline, one task) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `specter-run`, a stdlib Python CLI outside the kit, that takes one task of an approved spec and runs it
through the existing review loop by itself (planner, generator, reviewer, gates, tier, readiness) in a sandbox clone,
counts fix rounds in code, escalates instead of guessing, and writes the PR text as a file. No platform calls yet.

**Architecture:** `orchestrator/specter_run.py` (one file at first, split only if it passes ~600 lines) with two
commands, `plan` and `task`. It never decides a verdict itself: gates come from `gates.py`, the label from `tiers.py`,
readiness from `ready.py`, the change sort from `sort_diff.py`, all run from a trusted worktree of the base sha. Agents
are started through configured runners (a command line, prompt on stdin, report file back). Every unexpected state ends
in an escalation file. A journal of JSON lines records every step.

**Tech Stack:** Python 3.8+ stdlib, git, Docker (the existing gate containers), `claude -p` as the runner in real runs,
POSIX sh selftest with fake runners.

**Spec:** `.specs/features/v090-orchestrator/` (requirements, design, "First slice") as amended by
`docs/superpowers/specs/2026-11-28-software-factory-design.md` (sections 1, 3 and "Decided by the maintainer").

## Global Constraints

- Lives in `orchestrator/` at the repo root; `install.sh` copies nothing from it (selftest asserts this).
- Python 3.8+ stdlib only; `sys.dont_write_bytecode = True`; no network calls; no `gh`; no platform token anywhere.
- Run configuration: JSON at `$HOME/.specter-run/config.json` (overridable with `--config`), outside any repo, read
  once at start. Journal: `$HOME/.specter-run/journal/<run-id>.jsonl`. Stop file: `$HOME/.specter-run/STOP`.
- Runners are argv lists, never through a shell. Model ids are full ids (`claude-opus-5-5`, `claude-sonnet-5-5`),
  never aliases.
- Claude only (design amendment to v090 O5): the reviewer must use a different `model` than the implementer, in a
  fresh process; the highest model and effort the config names (default `claude-opus-5-5`). Family is not checked.
- `runtime`: `host` only in this slice. `container` is accepted by the config parser only with
  `"container_allowed": "<YYYY-MM-DD> <who>"` present, and then still refused with "container runtime arrives in a
  later slice" (exit 2). Prompts-off flags are never passed on the host.
- Kit verdicts come from programs run in a trusted detached worktree of the base sha under
  `$HOME/.specter-run/work/<run-id>/base`; never from the task worktree's `.specs/kit/`.
- Fix rounds: one counter per task shared by gate and review failures. Round 1 = generator again with the full
  output; round 2 = planner with spec, diff and both outputs; a third failure = escalation. Max 6 dispatches per task.
- Per-dispatch timeout from config, default 2700 s; on timeout kill the recorded PID (never by pattern) and escalate.
- Stop file checked before every dispatch; present = stop, journal it, exit 3.
- Untrusted text (issue bodies, comments) never enters a prompt. Prompts are built only from the spec at the base, the
  kit's role briefs at the base, and `orchestrator/prompts/*.md`.
- Every gate and kit-script exit code is read and journaled; an unknown exit code escalates.
- Conventional commits, at most 72 characters, ending `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Specter gates green before each commit: `sh tests/gates.sh --docker` (Parser G1, Showcase G2, Gauntlet G3,
  Mirror G4), plus the new orchestrator selftest once Task 2 adds it.

## Review Focus

- A worker that commits, pushes or edits outside its worktree: the orchestrator must detect it (HEAD moved, a new
  ref, a file outside the task's worktree changed) and escalate. Test in Task 5.
- A reviewer that edits code (worktree not clean after it exits): review void, escalate. Test in Task 6.
- A report file that is missing, empty or has no verdict table: escalate, never "no findings = pass". Test in Task 6.
- A diff touching a trust-layer path (profile, installed kit, agent files, Gates table, `lessons.md`, the
  orchestrator itself): stop before gates, escalate, no PR. Test in Task 5.
- A runner that hangs or forks a child that outlives it: timeout kills the process group recorded in the journal.
  Test in Task 4.

---

### Task 1: Record the decisions in the v090 spec

**Files:**
- Modify: `.specs/features/v090-orchestrator/design.md` (Decisions table: dated rows), `requirements.md` (Status),
  `tasks.md` (task 1 and task 3 lines, Resume block)

**Interfaces:**
- Produces: the decided O1 to O8 rows later tasks rely on: O1 (a) `orchestrator/` in this repo; O2 (a) one PR per
  task; O3 (a) one tick PR per batch; O4 (a) own identity, done (GitHub App 5970452 on the sandbox repo; a Gitea bot user
  for work repos); O5 amended: Claude only, reviewer a different model in a fresh process; O6 (a) human starts it;
  O7 the stage-table numbers; O8 (a) baseline first (E2 and E6 runs count as the hand baseline).

- [ ] **Step 1:** Add dated (2026-11-29) Decisions rows as above. Tick task 1 **only if the maintainer's approval of
  the proposal is recorded in the ledger or PR text**; otherwise leave it unticked and say so in the report. Add the
  design-doc amendments (runtime flag, pass list, Behaviour/Where to look blocks in the PR text) to task 3's line.
  Status `In progress`.
- [ ] **Step 2:** `sh tests/gates.sh --docker --only G4`. Expected: rc 0.
- [ ] **Step 3:** Commit `docs(specs): v090 decisions and slice 1 scope`.

### Task 2: Skeleton: config, journal, stop file, selftest harness

**Files:**
- Create: `orchestrator/specter_run.py`, `orchestrator/selftest.sh`, `orchestrator/README.md` (one screen: what it
  is, that it is not installed, how to run the selftest)
- Modify: `tests/gates.sh` and `AGENTS.md` Gates table and `.specs/steering/spec-rules.md` (new row G6, name left
  for the maintainer, command `sh orchestrator/selftest.sh`), `tests/selftest.sh` (one assertion: an install copies no
  `orchestrator/` file)

**Interfaces:**
- Produces:
  - `load_config(path: Path) -> dict`: validates and returns `{"runtime", "container_allowed", "timeout_s",
    "max_dispatches", "runners": {"planner": R, "generator": R, "reviewer": R}, "gate_image"}` where `R = {"cmd":
    [str], "model": str, "report": "file"}`. Exit 2 with `config: <key>: <reason>` on: missing file, bad JSON, missing
    runner, `cmd` not a non-empty list of strings, `model` not matching `^claude-[a-z]+-\d+-\d+$`, reviewer `model`
    equal to generator `model`, `timeout_s` not an int in 60..14400, `runtime` not `host`/`container`.
  - `class Journal: __init__(run_id: str, root: Path)`, `write(event: str, **fields) -> None` (one JSON object per
    line, `ts` UTC ISO, flushed and fsynced).
  - `stop_requested(root: Path) -> bool`.
  - CLI: `specter_run.py [--config P] plan <feature>` and `task <feature> <n> --sandbox <dir>`; `--help`.
  - Exit codes: 0 done, 1 escalated, 2 bad input/config, 3 stopped.
- Selftest structure: copies `tests/selftest.sh`'s `sect`/`fail` helpers; sections `o1`, `o2`, ...; works in a
  `mktemp -d`, sets `HOME` to a temp dir, leaves the tree clean.

- [ ] **Step 1: Write failing section o1:** each bad-config case above exits 2 with its key in the message; a good
  config loads; reviewer model equal to generator model exits 2 with `config: runners.reviewer.model`; `runtime:
  container` without `container_allowed` exits 2; with it, exits 2 with `container runtime arrives in a later slice`;
  a journal write produces one parseable JSON line with `event` and `ts`; `STOP` present makes `stop_requested` true.
- [ ] **Step 2:** `sh orchestrator/selftest.sh`. Expected: FAIL (no script).
- [ ] **Step 3:** Implement the interfaces above.
- [ ] **Step 4:** Add the G6 row to `tests/gates.sh` (so `--only G6` and `--docker` work) and to the AGENTS.md and
  spec-rules.md Gates tables; add the install assertion to `tests/selftest.sh`.
- [ ] **Step 5:** `sh tests/gates.sh --docker`. Expected: G1 to G4 and G6 rc 0.
- [ ] **Step 6:** Commit `feat(orchestrator): config, journal, stop file and selftest`.

### Task 3: `plan`: preconditions and the ready set

**Files:**
- Modify: `orchestrator/specter_run.py`, `orchestrator/selftest.sh` (section `o2`)

**Interfaces:**
- Consumes: Task 2's CLI and `load_config`.
- Produces:
  - `preconditions(repo: Path, feature: str) -> list[str]` (empty = ok): the feature folder exists at `HEAD` (offline
    slice: the sandbox's HEAD is the tip); `Status: In progress`; no unticked task containing `DECISION`;
    `python3 .specs/kit/scripts/spec_lint.py --specs .specs` exits 0 from the trusted base worktree.
  - `ready_tasks(tasks_md: str) -> list[int]`: unticked task numbers whose `after:`/prerequisite tasks (as the kit's
    tasks template writes them) are ticked; a task with an unparseable prerequisite is not ready.
  - `plan` prints the preconditions verdict, the ready tasks, and for each its `**Touches:**` set from design.md or
    `touches: none declared (runs alone)`. Exit 0 when preconditions pass, 1 otherwise. Writes nothing (selftest checks
    the tree and `$HOME/.specter-run/` are unchanged).

- [ ] **Step 1: Failing section o2** with a fixture spec: Status Proposed → exit 1 naming Status; an unticked DECISION
  → exit 1 naming it; a lint failure → exit 1; a good spec with tasks 1 (ticked), 2 (after 1), 3 (after 2) → ready
  `[2]`; no writes.
- [ ] **Step 2:** run section o2; expect FAIL.
- [ ] **Step 3:** implement.
- [ ] **Step 4:** `sh tests/gates.sh --docker`; expect rc 0.
- [ ] **Step 5:** commit `feat(orchestrator): plan prints preconditions and ready tasks`.

### Task 4: Runners: dispatch, environment, timeout

**Files:**
- Modify: `orchestrator/specter_run.py`, `orchestrator/selftest.sh` (section `o3`)
- Create: `orchestrator/fakes/` (POSIX sh fake runners: `edit.sh`, `fail.sh`, `hang.sh`, `fork-and-hang.sh`,
  `no-report.sh`, `commit.sh`, `escape.sh`)

**Interfaces:**
- Produces:
  - `run_role(role: str, runner: dict, prompt: Path, cwd: Path, report: Path, timeout_s: int, journal: Journal) ->
    dict` returning `{"rc": int, "seconds": float, "pid": int, "timed_out": bool, "report_exists": bool}`.
  - The child gets an environment built from an allowlist only: `PATH`, `HOME`, `LANG`, `TERM`,
    `PYTHONDONTWRITEBYTECODE=1`, `TMPDIR` (a fresh `mktemp -d` per dispatch), plus the names in the runner's
    optional `"env_pass": [str]` (for the model credential). Nothing else is inherited.
  - Started with `start_new_session=True`; the process group id is journaled before waiting; on timeout `os.killpg`
    SIGTERM, 10 s, SIGKILL.
  - The prompt goes on stdin; stdout and stderr go to files next to the report, never parsed.

- [ ] **Step 1: Failing section o3:** `edit.sh` writes its report, rc 0, report_exists; `hang.sh` with timeout 2 →
  timed_out, process gone; `fork-and-hang.sh` → its child is gone too after the timeout; an env var set in the parent
  and not allowlisted is absent in the child (the fake writes `env` to a file).
- [ ] **Step 2:** run o3; expect FAIL. **Step 3:** implement. **Step 4:** gates rc 0. **Step 5:** commit
  `feat(orchestrator): runners with allowlisted env and timeouts`.

### Task 5: `task`, part 1: worktree, pass list, generator rounds, gates

**Files:**
- Modify: `orchestrator/specter_run.py`, `orchestrator/selftest.sh` (section `o4`)
- Create: `orchestrator/prompts/passlist.md`, `generator.md`, `planner-fix.md` (templates with `{task}`, `{spec}`,
  `{report}`, `{passlist}`, `{outputs}` placeholders; they wrap the kit's role briefs read at the base)

**Interfaces:**
- Consumes: Tasks 2 to 4.
- Produces: `run_task(cfg, repo: Path, feature: str, n: int, sandbox: Path, journal) -> int` (exit code per Task 2),
  steps in this order:
  1. Base sha = `git rev-parse HEAD` of the sandbox. Trusted base worktree (detached) and task worktree (detached at
     base, branch `orch/<feature>/task-<n>` created at the end) under `$HOME/.specter-run/work/<run-id>/`; check
     `HEAD == base` in both, else escalate.
  2. Round 0, pass list: the **reviewer** runner gets `passlist.md` with the task line and the feature's three spec
     files read by `git show <base>:...`; it must write `done.md` (a numbered list) into its report path. Missing or
     empty → escalate `vague acceptance`. The orchestrator copies it into the task worktree and commits it as round 0.
  3. Generator dispatch with `generator.md` (task line, spec files, `done.md`, report path, rules: no commit, no push,
     touch only this worktree).
  4. After the runner exits: escalate if HEAD moved, if any ref changed (`git for-each-ref` before/after), or if
     anything outside the task worktree changed under the sandbox (`git -C <sandbox> status --porcelain` empty before
     and after). Then the orchestrator commits the worktree as `round <r>`.
  5. Trust-path check on `git diff --name-only <base>..HEAD`: escalate on any path that `tiers.py --json` from the base
     worktree reports as guarded, or on `.specs/steering/spec-rules.md`, `.specs/steering/lessons.md`, `orchestrator/*`.
  6. Gates: `python3 <base>/.specs/kit/scripts/gates.py` run in the task worktree, output to a file, rc read. Red:
     next round per the Global Constraints counter (round 1 generator with the full output, round 2 planner with spec,
     diff and both outputs, then escalate with both outputs).
- Escalation output: `$HOME/.specter-run/work/<run-id>/escalation.md` with the reason, the round, and the paths of the
  outputs; exit 1.

- [ ] **Step 1: Failing section o4** using a tiny fixture repo with an installed kit (as `tests/selftest.sh` builds
  one) and a one-row Gates table running `sh check.sh`: `edit.sh` generator + green gate → reaches "gates green";
  `fail.sh`-style generator making the gate red three times → escalation after round 2 with two outputs listed, 3
  generator-side dispatches (gen, gen, planner); `commit.sh` → escalate `worker committed`; `escape.sh` (writes outside
  its worktree) → escalate; a generator touching `.specs/steering/autonomy.md` → escalate `trust path`, gates never
  run; empty `done.md` → escalate `vague acceptance`; STOP file present before the generator → exit 3.
- [ ] **Step 2:** run o4; expect FAIL. **Step 3:** implement. **Step 4:** gates rc 0. **Step 5:** commit
  `feat(orchestrator): task loop through gates with counted rounds`.

### Task 6: `task`, part 2: tier, review, readiness, PR text

**Files:**
- Modify: `orchestrator/specter_run.py`, `orchestrator/selftest.sh` (section `o5`)
- Create: `orchestrator/prompts/reviewer.md`

**Interfaces:**
- Consumes: Task 5's `run_task` (continues after green gates, in the same round counter).
- Produces, in order:
  1. Tier: `python3 <base>/.specs/kit/scripts/tiers.py --specs .specs --range <base>...<head> --json` from the task
     worktree; rc and JSON journaled.
  2. Review: the reviewer runner in a fresh process, in a separate detached worktree of the head, with `reviewer.md`
     (the diff file, the spec files and rules read by `git show <base>:`, `done.md`). After it exits its worktree must
     be clean (`git status --porcelain` empty), else escalate `reviewer edited code`. Parse the report's table with
     header `| Severity | Location | Evidence | Trigger | Consequence | Fix |`: no table, no report, or an unknown
     severity → escalate. A row with severity `blocker` whose `Location`, `Evidence` and `Fix` are non-empty is a
     complete blocker → next fix round; `advisory` rows are written to `advisories.md`.
  3. Readiness: write `pr.md` with blocks in this order: `### Behaviour` (from the generator's report section of that
     name; missing → `- Visible change: unknown` and escalate after the PR text is written), `### Where to look`
     (`python3 <base>/.specs/kit/scripts/sort_diff.py --specs .specs --range <base>...<head>`, absent at the base →
     the line `sort_diff.py not at base`), `### Gates` (the gates.py block), `### Risk tier`, `### Review` (both model
     ids, `rules: <base sha>`, `- rounds: <counter>`, the verdict table), then
     `python3 <base>/.specs/kit/scripts/ready.py --range <base>...<head> --pr pr.md` and append its `### Readiness`.
     `ready` → create the branch and push it to the sandbox's local bare remote (`<sandbox>.git`, created by `task`
     if absent); `not ready` → no push, escalate with the reason.
- [ ] **Step 1: Failing section o5:** a fake reviewer with a clean table → `pr.md` has the six blocks in order and
  the branch is in the bare remote; a reviewer with one complete blocker then a clean table → `rounds: 1`; a reviewer
  that edits a file → escalate; a reviewer with no table → escalate; a reviewer whose report is missing → escalate;
  ready.py `not ready` (e.g. a fake making rounds exceed 2) → no push, escalate.
- [ ] **Step 2:** run o5; expect FAIL. **Step 3:** implement. **Step 4:** gates rc 0. **Step 5:** commit
  `feat(orchestrator): review, readiness and PR text`.

### Task 7: First real run (R1 shadow) on the eval set

**Files:**
- Create: `orchestrator/config.example.json` (real runners: planner and reviewer
  `["claude", "-p", "--model", "claude-opus-5-5"]`, generator `["claude", "-p", "--model", "claude-sonnet-5-5"]`, with
  `env_pass` for the credential the CLI needs on this machine), `docs/evals/<date>-acme-orchestrator.md`
- Modify: `.specs/features/v090-orchestrator/tasks.md` (ticks, Resume block)

**Interfaces:**
- Consumes: everything above; the eval sandbox (`sh examples/acme-shop/eval/sandbox.sh <dir>`) and a feature spec for
  the E2 goal written by the maintainer's session beforehand (the orchestrator does not write specs).

- [ ] **Step 1:** Probe the installed `claude` CLI headless mode once by hand: flags for non-interactive print mode,
  model selection, and whether it reports token usage. Record the facts in `orchestrator/README.md` (the design marks
  them UNKNOWN until this probe). In print mode a tool that needs permission is denied, not prompted, so the generator
  needs `--permission-mode acceptEdits` plus an `--allowedTools` list covering the Gates commands; record which
  denials still happen. No permission-bypass flags on the host.
- [ ] **Step 2:** Run `specter_run.py task` on the E2 goal's spec in a fresh eval sandbox with `ACME_NETWORK=none`.
  Record: delivered or escalated (and why), rounds, gates rc, tier, ready verdict, wall time, tokens if reported, and
  every permission prompt that interrupted the run.
- [ ] **Step 3:** Write the eval report and the v090 board. Compare with the hand-run E2 baseline.
- [ ] **Step 4:** gates rc 0; commit `docs(evals): first orchestrator shadow run on E2`.

## Not in this plan

Platform calls (claims, PRs, labels, plan comment), the bot identity in use, batches of more than one task, resume from
a dead run, the evidence pause, the tick PR, the container runtime, hidden scenarios, the `feature` command. Those are
v090 slices 2 and 3 and the factory design's sections 1, 4 and 7.
