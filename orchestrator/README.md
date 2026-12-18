# orchestrator

A diagram and plain-language walk-through of the whole line is in [`docs/how-it-works.md`](../docs/how-it-works.md).

`specter_run.py` runs a spec's tasks through planner, builder and inspector agents (Claude only, inspector on a
different model than the builder). It is not installed: `install.sh` copies nothing from this directory.
The approved operating model is in [`kit/roles/README.md`](../kit/roles/README.md) (#343). The shipped configs run the builder on Haiku. Today the
code still runs the inspector on Opus for every task (#370) and, outside platform runs in the container runtime, stops every halt for a human (manager seats answer there since 0.13.0, #369). With `--plan` every task PR targets the
story's integration branch `orch/<feature>/integration`, where the driver merges it with `kit/scripts/merge_bar.py` (v200, #368).

Layout: `specter_run.py` is the CLI only; `core.py` is the library under it (config, journal, agent runner, git, `child_env`, the spec reading), and
`kitload.py` loads the sibling kit's parsers (task lines, `after:`, Status, Gates rows, fill markers) so there is one copy of each. `TaskRun` (`task.py`) is
one object whose stations are mixins sharing `self`, not separate objects with handoffs: each file owns the attributes it sets, and `task.py`'s docstring
lists the reads across stations.

Config is JSON at `~/.specter-run/config.json` (or `--config`), journal in `~/.specter-run/journal/`, and a file
`~/.specter-run/STOP` halts the run before the next dispatch. `max_dispatches` (default 7, range 1 to 7) caps agent runs per
task: the pass list, three builder or planner rounds and three reviews. Retries do not count against it, only in the run's dispatches and cost:
the pass list's one citation retry, and the one rerun, after 20 s and also at the cap, of a dispatch that dies on a network error (EAI_AGAIN,
ECONNRESET, ETIMEDOUT, DNS, an API 5xx or 429). A step the cap refuses halts `budget-build` (a builder or planner; build manager) or
`budget-review` (the inspector; inspection manager), category AI-run budget spent, cause correct stop. Exit codes: 0 done, 1 escalated, 2 bad input, 3 stopped.
`plan` works. `task <feature> <n> --sandbox <dir>` (code in `task.py`) runs the pass list, builder rounds and gates in
worktrees under `~/.specter-run/work/<run-id>/`, then the tier label, a review by the inspector runner in a separate
detached worktree of the head, readiness (`ready.py`) and the PR text (a passing gate's quoted last line that
`scan_text.py` flags reads `(agent-directed text withheld)`, and so does every line of the whole text that it flags,
with no allow-list, or that holds a token; the journal's `pr` event counts them as `withheld`). Gate failures and review blockers spend the same
fix-round counter (builder, builder, planner); gates run again before every re-review. Two red rounds in a row with the same
failure (`escalation.fingerprint`: the error lines with folders, line numbers, timings and hashes masked) halt as `gates-repeat`
instead of reaching the planner, unless the red gate is a spec check. A report in the wrong shape (a review's verdict
table; a writer's `### Behaviour` bullets, checked after the trust check, before the gates) gets one `reformat` dispatch, a retry, in its
outbox; a second slip halts `review-shape` or `unexpected`, and so does a reformatted table with fewer complete blockers than the report
held. A blocker row with an empty Location, Evidence, Trigger or Consequence is an advisory, with a journal warning. A fix prompt carries the
last gate output's last 64 000 bytes, and the planner's also the diff from the base, cut at 200 000 bytes. When `ready.py` says ready,
the branch `orch/<feature>/task-<n>` is pushed to `<sandbox>.git` (a local bare remote, created if absent) and nothing
else is: exit 0, `pr.md`, `advisories.md`, `dispatch/` and the journal stay in `~/.specter-run/runs/<run-id>/`, the worktrees and work
dir go. On escalation (exit 1) everything is kept and `escalation.md` is written in the work dir. `escalation.md` reads
top down: `## What happened` (category, round, dispatches, cost so far or "unknown", the reason), `## Do this` (one fixed next action
and what a rerun does; gates red after the cap whose last red gate is a spec-lint or citation check, by its row name in the `GATE FAILED` line only (output lines never
pick the advice), say "edit the spec" and quote its first FAIL line as inline code), `## Evidence` (the first error lines of
the last gate output, for gate-related reasons), for gates red after the cap `## Proposed fix (the agents' proposal,
unverified)` (that section of the last builder or planner report, which both prompts ask for: 30 lines, fenced and
stripped, each line `kit/scripts/scan_text.py` flags shown as a mask; "None given" without one; withheld whole when the scanner
does not load or flags more than 5 lines), for a `decision` whose writer or pass-list report has a `## Decision needed` section
(a halt of its own: after the round's commit and trust check, before any gate; for the pass list, before round 0 is
written or committed) `## Decision needed (the agents' question, unverified)`
quoted the same way, then the paths.
Categories: infra fault, decision needed, gates red after the cap, gates red the same way twice, AI-run budget spent, review
blockers, trust or security tripwire, unexpected state;
every `Halt(1, ...)` in the orchestrator's modules passes a `kind` that `escalation.py` maps to a category and action (the selftest fails if one doesn't). Agent- and gate-derived text sits in
fenced blocks, stripped of control characters and capped. The journal's `escalated` line carries `category` and `action` for the board.
Each kind also names the rung of the escalation ladder that should decide it, and the brief lists `- rung: <rung>` in `## What happened`
(for any rung but `maintainer`, with ` (until the seat exists: the session acting in it)`). The journal's `escalated` line also carries `kind` and `rung`.
`escalation.screened()` masks gate evidence in every `escalation.md`, routed or not: a line that `kit/scripts/scan_text.py` flags reads as the
mask, and the whole block is withheld when that scanner does not load.

### Routing by rung (v180, `route.py`; story holds and factory defects v280)

A seat answers a halt of the three manager rungs (build, inspection, operations), and only when all of these hold: a specter-run with the
platform on and the container runtime, the task is claimed, the worktrees are set up, nothing was pushed in this run, and the cause is not
`factory defect`. Every other halt keeps today's behaviour: held, labelled, released only by a listed maintainer. That covers `decision`
(board), `tripwire` and `guarded-task` (maintainer, no seat ever reads them), a halt before the claim, a halt after a push, a run with no
platform and every offline run. Everywhere else the session still acts in the seat by its card. Every stop names its cause
(`escalation.CAUSES`: factory defect, environment, spec, correct stop, impossible task), read from the code path that stopped, never from
agent text: the kind's default in the table below, or the one a `decision` site names.

- **One dispatch.** The seat (`build-manager`, `inspection-manager` or `operations-manager`, its card is the brief) runs once on
  `runners.planner`, which must be a deep model, outside `max_dispatches`, with its cost and journal lines. It gets the escalation brief
  without the Paths section and the box mounts only the base (read-only) and its outbox. Any failure (tier, timeout, exit, no report, network,
  STOP, an exception in the consult) holds the item at its own rung and journals `manager_failed`. A change in the base, the task worktree or the
  sandbox holds it at `maintainer`. `escalation.md` and the `escalated` line exist before the dispatch.
- **The answer.** The report needs exactly one `## Call` (`release`, `board` or `maintainer`) and a `## Decision record` with every field of the
  escalate playbook's template except `Decided by`, which the orchestrator writes. Only the parsed tokens decide; the record is quoted
  masked, capped and marked unverified. An invalid report holds the item with a fixed note and no agent words.
- **`release`** needs `Door: two-way` and a record that is not masked, withheld or cut. It posts the escalation (no Paths) and the record as one
  plan-issue comment with no `specter:escalated` label and no new issue, sets the plan row to `released by <rung> (<category>)`, journals
  `released` and a `reset` row `release`. The next run starts fresh. If the post fails, the item is posted held.
- **Once per task.** A task is released at most once since its last reset whose row is not `release`. A later manager-rung halt goes to the Board
  with no dispatch (journal `manager_skipped`, `released once`). A maintainer clearing the label lifts the bound.
- **`board` and `maintainer`** post held at that rung. A `maintainer` call also quotes the seat's proposals (one to three, with a recommendation) and
  the reason, `goal change` or `reserved item`.
- The board leaves a run with `escalated` then `released` out of "Waiting on you".
- **A factory defect** reaches no seat: no seat can fix the factory. With no task PR its held issue is titled `factory defect: <feature> task <n>`;
  with one, the PR is labelled and commented as above and the defect is also filed as a bot issue under its own `defect` marker, labelled
  `specter:follow-up`. Resume, the holds comment and the repost read only the `escalation` marker, so that filing never holds the task.
- **Story holds** (`organize.py`). A story hold at a manager rung, with the platform and the container runtime, not a dry run and not a
  factory defect, asks that rung's seat once (`spec_station.StorySeat`): the spec station's box in its own work dir `<run>-seat`, the story brief
  written there before the dispatch, the feature's spec at the integration tip after the spec stage. Any failure of the seat, setup included,
  holds the story at its rung (`manager_failed`). A `release` posts the record as one bot comment on the story issue, journals `story_released`
  (repo, issue, stage), sets no label and exits 0, so the next run reruns the stage; a second hold of that stage goes to the Board with no
  dispatch, and no reset lifts that bound. `board`, `maintainer` and an invalid answer hold the story at the rung the answer names. A red tip or
  one that conflicts with the default branch asks no seat: a rerun meets the same cached result. A story's factory defect asks no seat and is
  filed as its own issue, `factory defect: story #<n> (<stage>)`, labelled `specter:follow-up`; the story issue's label holds the story.

| Kinds | Rung | Default cause |
|---|---|---|
| `infra`, `docker`, `preflight` | operations manager | environment |
| `unexpected` | operations manager | factory defect |
| `gates` | build manager | correct stop (spec when the last red gate is a spec check) |
| `gates-repeat` | build manager | correct stop |
| `gate-limit` | build manager | environment |
| `budget-build` | build manager | correct stop |
| `review` | inspection manager | correct stop |
| `budget-review` | inspection manager | correct stop |
| `review-shape` | inspection manager | factory defect |
| `decision` | board | none: each site names it |
| `tripwire` | maintainer | correct stop |
| `guarded-task` | maintainer | impossible task |

A kept worktree may
hold files an agent planted (a nested repo with its own config, a FIFO, symlinks): read it with plain file tools, or inside a
container, never with git, a build or an IDE that runs repo config. Every kit script
(tiers, sort_diff, ready) runs from the base worktree as an isolated child.

Fake runners in `fakes/` are POSIX sh: they read the prompt on stdin and take the report path from its
`REPORT: <path>` line. Runner stdout/stderr land beside the report as `<report>.stdout` and `<report>.stderr`.

Runners are killed by process group (also when the orchestrator is interrupted); a descendant that calls `setsid`
escapes (host mode; the container runtime kills by container name). `env_pass` lists the variable names a runner may inherit.
The gates child (and `preflight`) also inherits `DOCKER_HOST`, `DOCKER_CONTEXT` and `DOCKER_CONFIG` when set; agents and the
tier and ready children do not. This split is hygiene, not isolation: agent-written gate code reaches the host daemon until the
container runtime (#103). A gate that fails with a known container or runtime fault ("Cannot connect to the Docker
daemon" and similar) escalates at once as `environment (gate output, quoted): '<line>' (gate-N.out)`, with no fix round. The optional `preflight` (a command as a
list, e.g. `["docker", "info"]`) runs once with the gates environment before the first dispatch; a non-zero exit escalates
`environment: preflight failed`. After each dispatch the journal gets a `usage` event (tokens and `total_cost_usd`, read from
the runner's JSON stdout when present); `escalation.md` shows the run's cost so far.

## What a run records

Enough to say, from the journal and `~/.specter-run/runs/<run-id>/` alone, the mode, the models, the cost and whether the
Builder ran its test red, then green.

- `run_setup` (the first event): `runtime`, each runner's `model`, `cmd` and `env_pass` names (never a value; an argument
  holding the box token, and the value of a `NAME=value` argument, are redacted), `box_image`, `gate_image`, `config` (the
  path), `config_sha256` and `specter` (this repo's commit, `-dirty` when the tree has changes). The board takes each run's
  models from it, and from `config.json` only for older journals.
- `tools`, one per dispatch (`dispatch` names it): `source` is `stream-json`, `json` or `none`; `counts` per tool name (null
  unless `stream-json`; 64 names, the rest under `other`); `bash`, each command (whitespace collapsed, control characters
  stripped, 200 characters, at most 200 entries, `bash_dropped` counts the rest) with `ok` (null when no result came back,
  as on a timeout) and, on a failure, the `rc` from the CLI's `Exit code N` (a `denied` flag when the call was refused).
  `ok` is the Bash tool's success, not the inner command's exit status: `./mvnw test | tail` that fails reads ok, so a command
  with a pipe outside quotes (`|`, `|&`; not `||`; `#` starts no comment) also carries `piped: true`;
  `denials` from the result's `permission_denials`; `stream_ok` says the final line was the CLI's result object. A stdout over
  32 MB skips the tool parsing (`truncated`, `counts` null) but still reads its last line. Tool calls need
  `--output-format stream-json --verbose` (the example configs use it); with `json` only the denials are there.
  `tools` is reported by the box: a process in it can write to the CLI's stdout, so it is evidence for a reader and never
  an input to a verdict, as with all agent output. The orchestrator's own gate runs decide.
- `usage`, one per dispatch, only from the final non-empty line of stdout (the CLI writes its result there last).
- `runs/<run-id>/dispatch/`: on every outcome (on an escalation after `escalation.md` is written, and a failing copy never
  changes the outcome), each dispatch's prompt, `.stdout`, `.stderr`, its report as `<dispatch>.report.md`, and the
  `gate-N.out` and `preflight.out` files, each capped at 2 MB: a `.stdout` keeps its last 2 MB (a `[specter-run: cut, kept
  the last ...]` line first), any other file its first 2 MB (a `[specter-run: cut at ...]` line last). Only regular files
  are copied, never through a symlink. Nothing prunes `runs/`.

## Factory board

`python3 orchestrator/specter_run.py board [--open]` writes `~/.specter-run/board.html` from the journals, each escalated run's
`escalation.md`, the `gate-N.out` files and each run's models (its `run_setup` event; `config.json` for older journals). It is laid out like a GitHub Actions run page:

- **Runs** (left): the newest 50 runs, running ones first, each with its status, feature, task and duration. The newest
  running run is selected (otherwise the newest run); the selection lives in the URL hash, so it survives the reload.
- **The selected run**: feature, task, run id, status, elapsed time and total cost, then its pipeline as a graph: Pass list,
  Build, Verify, Gates, Review, then PR or Escalated. A red Gates (or a review with blockers) loops into a new row for the
  next fix round (Build r1, Verify r1, Gates r1); the last fix round is a deep (planner) fix. Each node shows its status, name and
  duration; the running one has a pulsing ring, and the steps still to come are dashed.
- **Side panel**: click a node for the agent (Planner, Builder, Inspector, or Gates & tools for the
  orchestrator's own checks) and model, duration, tokens, cost, outcome, the gates by name (from `gate-N.out`; only the exit
  code when it can't be parsed), the report and gate file paths, and the raw journal lines. Esc closes it. Without
  JavaScript the same details sit under the graph.
- **Waiting on you** (top bar): escalations with reason, category, the one next action and work dir, and open PRs when `~/.specter-run/prs.json` exists (the
  output of `gh pr list --json number,title,url,author`, which you refresh yourself: the board never runs `gh` or uses the
  network).
- **Queue** (left rail, when config.json has `"queue": {"owner": "<login>", "project": <number>}`): the GitHub Project's
  items grouped by status (In progress, In review, Waiting on Nikos, Blocked, Backlog, then any other status), each with its
  number, title, milestone and a linked-PR marker; Done shows only a count. The board reads `~/.specter-run/queue.json` and
  never the network: `specter_run.py board --refresh-queue` runs `gh project item-list` once (read-only), keeps the items
  without their bodies (at most 500; a larger project gets a warning and a note on the pane), writes the file
  atomically and then the page. Only https://github.com/ links are kept, and a title
  `kit/scripts/scan_text.py` flags is shown escaped with a "flagged" marker.

`Journal.write` rewrites the page on each event that starts a run or an agent step (`task_start`, `dispatch`) or closes a step
(`dispatched`, `dispatch_failed`, `gate`, `review`, `pr` and the end events), and escalation does once `escalation.md` exists.
The page reads the newest 50 journals only, so an older escalation that still waits and today's totals past 50 runs are left
off it (a shortcut until a day runs more than 50 tasks). A failure there is
swallowed, and a journal the board cannot read shows as one unreadable run without hiding the others. The page refreshes
itself every 5 seconds while a run is unfinished (15 when idle, so a run started later shows up) and keeps the open
panel and scroll position; a live run's Elapsed and running-step times count up each second in the browser; a run with no final event
for 4 hours reads as stale. Every journal, report and gate value is HTML-escaped, only http(s) links are kept, and a CSP
blocks any script but the page's own. `board --demo` writes `board-demo.html` from synthetic runs, to review the design
without a real run; it reads no state and writes nothing else. `board.py` writes the page, `board_model.py` turns journals
into runs and steps, `board_view.py` renders them.

Selftest (gate G6): `sh orchestrator/selftest.sh`; `ORCH_SELFTEST_ONLY=o1` runs one section (an id not in
`tests/sections.order` fails the run). Its section `lint` runs
`srclint.py` (a broad except keeps `Stop` and `Halt`, no child env from `os.environ`, `write=False` only in platform_gh's read
helpers), and it ends with a sweep of every recorded argv, run output and journal for the fake secret values (#251).

## Headless `claude` CLI (probed 2026-11-29, claude 2.1.332)

- Print mode: `claude -p` reads the prompt on stdin. `--model <full id>`, `--permission-mode acceptEdits`,
  `--allowedTools Read Edit Write Glob Grep` (variadic, so keep it last), `--output-format stream-json --verbose` (without
  `--verbose` print mode refuses stream-json; probed 2026-11-30 in `specter-box:0.2`). Its last line is the same result object
  `json` prints; the lines before it carry every tool call and result.
- Lean runners (v263, #664): the examples add `--tools <the --allowedTools list, comma-separated>`, `--disable-slash-commands`
  and `--strict-mcp-config`, so a dispatch is offered only its tools (no WebSearch, WebFetch, ScheduleWakeup or Monitor), no
  skills and no MCP servers. Without them each first turn wrote about 6k more tokens, and builders could sleep. Add the
  three flags to an existing config by hand; a runner that needs a new tool names it in both lists.
- The runner's `model` key must equal the `--model` (or `--model=`) in its `cmd`, when `cmd` names one: the PR's
  `reviewer:` line and the inspector-differs-from-builder check read `model`.
- Auth: the CLI reads its login from the macOS keychain, found through `HOME` plus **`USER`**. With only the default
  allowlist (no `USER`) it prints `Not logged in`; `LOGNAME` alone does not help. So `config.example.json` sets
  `env_pass: ["USER"]`. No API key or token variable is needed or passed. Never print or log a credential.
- Print mode denies, it does not prompt: `Bash` (even `ls`) is denied under that allowlist and listed in
  `permission_denials` of the JSON result. The agents get file tools only; the orchestrator runs the gates.
- The result object reports tokens (`usage.input_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`,
  `output_tokens`) and `total_cost_usd`; it lands in `<report>.stdout`. A stderr line about enterprise-blocked claude.ai
  MCP servers is harmless noise in `<report>.stderr`.
- Probed 2026-11-29: under that allowlist the agent can Read and Write files outside its cwd, both under `/private/tmp` and
  under `~/.specter-run/`. No `--add-dir` is needed for the report path or `{basewt}`.
- Known limit: the headless agent loads the operator's user-scope `~/.claude/CLAUDE.md` and settings (it addressed the
  user by name), so factory agents inherit personal instructions. shortcut: agents load the operator's user-scope CLAUDE.md
  and settings; the container runtime (clean HOME) removes it.
- No `--dangerously-skip-permissions` or other bypass flag anywhere.

## Container runtime (trial)

Principle: freedom inside the box, strict at the exit. With `"runtime": "container"` each agent dispatch runs in a throwaway
`docker run --rm` and may use Bash and run the tests itself. Everything that decides trust stays on the host in the orchestrator:
the invariants (`verify`), the trust-file check, review parsing, the push guard. The gates run in a gate container (item 7).
`config.container.example.json` is the config; it needs `container_allowed` (a date and who approved it).

1. Build the image (once, and after a version bump): `docker build -t specter-box:0.2 orchestrator/container`. It holds a
   glibc JDK 21, git, python3 and the Claude Code CLI pinned in the Dockerfile (`CLAUDE_VERSION`), on Ubuntu 24.04 (python 3.12, git 2.43; 0.1 had python 3.10 and `board_view.py` did not parse). After moving from 0.1, rebuild and re-seed the box m2 volume (step 2). No docker CLI, no socket,
   a clean `HOME` (`/home/agent`, so no operator CLAUDE.md or settings).
2. Seed the box's Maven cache once, by copying the gates' cache into the box's own volume. The box never mounts
   `specter-acme-m2` (an agent could plant a jar that the trusted gates would later run), only `specter-box-m2`:
   `docker run --rm -v specter-acme-m2:/from:ro -v specter-box-m2:/to specter-box:0.2 sh -c 'cp -a /from/. /to/'`
   (the volume is created on first use; if it is root-owned, add `--user 0`). Re-seed it when the dependencies change.
3. Set the token in your shell only, from Keychain, never in a file: `export CLAUDE_CODE_OAUTH_TOKEN=$(security
   find-generic-password -s specter-factory-claude -w)`. The orchestrator passes it as `-e CLAUDE_CODE_OAUTH_TOKEN` (name only,
   Docker reads the value from its own environment), so it is not on argv, in the config or in the journal. `load_config`
   exits 2 when it is unset.
4. Config keys: `runtime`, `container_allowed`, `box_image` (default `specter-box:0.2`), `box_memory` (default `4g`),
   `box_cpus` (default `2`), `gate_cpus` (the gate containers' CPUs, task and story tip, default: `box_cpus`; the example sets 6, because
   `tests/gates.sh` shards G3 and G6 only at 4 or more, a third of the CPUs to G3 and the rest to G6; more than the VM has makes `docker run` fail), `gate_image` (default: `box_image`). The runner `cmd` stays agent-neutral; the orchestrator prepends the docker prefix:
   `docker run --rm -i --init --name specter-<run>-<role>-<n> --user <uid>:<gid> --memory .. --cpus .. --pids-limit 1024
   --network specter-<run>-net --sysctl net.ipv6.conf.all.disable_ipv6=1 --sysctl net.ipv6.conf.default.disable_ipv6=1
   --cap-drop ALL --security-opt no-new-privileges -e CLAUDE_CODE_OAUTH_TOKEN -e PYTHONDONTWRITEBYTECODE=1
   -e HTTPS_PROXY=http://specter-<run>-egress:3128 -e HTTP_PROXY=.. -e CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1
   -e CLAUDE_CODE_PROMPT_CACHE_TTL=5m <mounts> -w <cwd>
   -v specter-box-m2:/home/agent/.m2 <image> timeout -k 10 <timeout_s+30> <cmd>`. `env_pass` reaches only the docker client,
   never the box (the token goes in by name). The 5-minute cache TTL (v263): a dispatch rereads its cache within minutes and
   another dispatch almost never does, and a 1-hour write costs 2x the input price against 1.25x (cache writes were 61% of
   spend, #663).
   Mounts, each at the same absolute path, nothing else from the host: `base/` read-only; the `task/` worktree read-write for
   the builder and planner; `review/` and `inputs/` (the review patch and a copy of the
   last builder or planner report, each line `scan_text.py` flags masked and journaled as `masked`, or past 5 such lines replaced by a one-line note and journaled as `withheld`; the base's `.specs/steering/scan-allow.txt` applies, and the text it clears reads `[known library notice: jqwik]`) read-only for the inspector; and one fresh, empty
   `outbox/<dispatch>/` read-write, where the report goes (the prompt's `REPORT:` path). Masking removes flagged phrases only: an instruction no phrase matches still reaches the inspector, and the
   defence there is that the inspector treats reports as data and the orchestrator parses its verdict. The orchestrator's own files (prompts,
   stdout and stderr, gate outputs, `escalation.md`) are in `reports/` and never mounted. The orchestrator reads the report with
   `O_NOFOLLOW`, as a regular file of at most 1 MB, and halts when the outbox already exists. The passlist dispatch runs in its outbox.
5. Runner flags for the box (see the example): planner, builder and inspector use `--permission-mode acceptEdits`; planner and
   builder add `Bash` to `--allowedTools Read Edit Write Glob Grep Bash`. The config does not ask for `bypassPermissions`:
   the box fetches the account's managed settings from `api.anthropic.com`, and where they disable bypass the CLI runs
   `default` instead (run 1: #307), so the config would claim a mode that never runs. Each dispatch's `init` event reports its
   mode, which the journal's `tools` event keeps as `permissionMode`; a `warning` event follows when it differs from the cmd's.
   `sh tests/live/box/permissions.sh` replays run 2's refusal: an `Edit` of a `.sh`, a `.py` and a `.md`, in a git worktree
   and in a plain dir, and once with `Edit` left out of `--allowedTools`. Probe of 2026-12-04 (`specter-box:0.2`, #307):
   exit (ii). `acceptEdits` refused every `.sh` `Edit`, in either dir and with or without `Edit` allowed; every `.py` and
   `.md` edit went through. The cause is the account's managed `ask` rule on `.sh` edits, which a headless run turns
   into a refusal. The writers honor it: a refused edit becomes a `## Decision needed` section and the run halts as
   `decision`. The 2026-12-03 probe (#313) found no refusal on non-ASCII text.
   A host-mode config with `Bash`, `bypassPermissions` or `--dangerously-skip-permissions` anywhere in a runner arg
   (`--allowedTools=Bash`, `Read,Bash` too) is refused.
6. Deadline and kill: `timeout` inside the box ends the agent at `timeout_s + 30` even if the orchestrator is gone. On a timeout,
   SIGTERM or Ctrl-C the orchestrator runs `docker kill <name>`, then `docker container inspect` must say the box is gone, else the
   task escalates (`still running`) before anything else runs. STOP is only checked between dispatches, so it waits for the
   current one to end. A SIGKILLed orchestrator cannot kill the box; the in-box `timeout` is what stops it.
7. Gates: before each round's commit the orchestrator halts on any nested `.git` in the task worktree (git would run that repo's
   own config); after it, it runs `git clean -ffdx` and halts if the committed diff adds or changes a symlink or gitlink
   (both runtimes). Its own git calls never recurse into submodules (`diff.ignoreSubmodules=all`) and time out after 10
   minutes. Then it exports exactly the head's tracked files (a fresh `gates/<n>/`, with a
   `.git` so `gates.py` names the commit `ready.py` checks; it holds the head's commits since the task base, plus the base, and `origin/main` names the task
   base, so a gate that diffs against `origin/main` sees the task's own change) and runs the base's `gates.py` and Gates table on it in
   a throwaway container: `docker run --rm --init --name specter-<run>-gates-<n> --user <uid>:<gid> --memory .. --cpus ..
   --pids-limit 1024 --network none --cap-drop ALL --security-opt no-new-privileges -e HOME=/tmp -v <base>:<base>:ro
   -v <export>:<export>:ro [-v specter-acme-m2:/m2ro:ro] -w <export> <gate_image> timeout -k 10 <timeout_s+30> ...`. No HOME, no
   socket, no network, no writable mount: PREP copies the export into the container (the bind mount is 1.4x slower,
   #656) and the rows run on that copy, so what a row writes goes with the container. The gates' Maven cache is mounted read-only and copied into the
   container per run, only when a Gates row of the base names `mvn` or `mvnw` (`gatebox.runs_maven`, v263; when the rules
   can't be read it is mounted), so a row like `./mvnw -o -B verify` runs offline in it and a plugin cannot poison the next run. The
   orchestrator reads only the container's output (capped at 10 MB; a green run must end in exactly one `### Gates` block, so pull or
   build the gate image first: a docker hint printed after the output fails the run safe), and kills and confirms it gone like a box. Rows run directly:
   a row that needs docker (acme's `sh scripts/mvnw-docker.sh ...`) is refused before the first dispatch, so build the acme
   sandbox with `sh examples/acme-shop/eval/sandbox.sh <dir> --container`, which makes the Maven rows `./mvnw -o ...`.
   An export that grows past 4 GB halts the task (checked after the run). A box's `target/` does not reach the gates (the clean removes it), so a red G3's `target/build.log` stays in the export;
   the agent reruns the tests itself. `scripts/*`, `mvnw`, `mvnw.cmd` and `.mvn/*` stay guarded: an edit could still fake a
   green gate.

   Scoped rounds (v265): every gate run of a task passes `--scope <run base>` (the sandbox's HEAD at setup) to `gates.py`, in
   the gate container and on the host, so a round runs only the rows the task's diff can affect (a row with no `Runs on`
   globs always runs); the others print `skipped (out of scope)` and the board shows them grey, as not run. `assemble` then
   runs the base's `ready.py --scoped`. Both need the base's kit to know the flags (`gatebox.takes_scope`); an older kit, or
   a Gates table without the column, runs every row, as before; no config key. The story tip's gate (v260) passes no scope
   and runs every row. The bar checks a task PR's scoped block against the scope under its base's table at merge time: if
   that table changes after the round (another task merged into the story widens a glob), a row the round skipped can become
   needed, so the bar refuses and the task is gated again.

Isolated: the host filesystem (only the mounts above), the
operator's HOME, config and keychain, the docker socket, the gates' Maven cache, Linux capabilities, memory and CPU. Not
isolated: egress to the `egress_allow` names on port 443, through the relay below (so the agent can still send what it reads
to those hosts), and the token lives in its environment.
Also not isolated: `specter-box-m2` is shared and writable across runs, so one run can poison the box cache of later runs
(boxes only, never the gates). shortcut: shared box cache, re-seed it per run when that matters. The sandbox repo is not mounted,
so `git` inside the box finds no repository; agents are told not to use it anyway.

### Egress relay (v120)

`container/egress_relay.py` is the CONNECT-only allowlist relay, the box's only way out: it tunnels `CONNECT <name>:443`
byte for byte for the names in the config key `egress_allow` (default `["api.anthropic.com"]`, 1 to 10 lowercase DNS names, validated by
`egress.allow`; exit 2 otherwise) and refuses the rest, only ever to global addresses, and logs one JSON line per decision.
After 1000 deny lines it writes one `log capped` line and logs no more denies. G6 section `egress` runs it in process.

Every container-runtime task, before any platform write (`egress.start`): `docker network create --internal -o
com.docker.network.bridge.inhibit_ipv4=true --label specter-run=<run> specter-<run>-net` (no route out and no gateway address
on it, so a box cannot reach the VM or the Mac), then the relay `specter-<run>-egress` on it from `box_image`, running the
orchestrator's own copy of the relay mounted read-only (`--read-only --cap-drop ALL --security-opt no-new-privileges --memory 128m
--cpus 0.5 --pids-limit 128 --sysctl net.ipv4.ip_forward=0`), then `docker network connect bridge` for the relay alone. The
task waits up to `SPECTER_EGRESS_WAIT_S` (10 s) for the relay's `ready` line. Any failure removes what was made and halts
`infra` (`egress proxy did not start`). Before every dispatch the orchestrator checks that the relay runs (else `egress proxy down`,
no dispatch spent). After every dispatch, failed ones too, it reads the relay's new log lines (`reports/egress/egress.jsonl`,
`O_NOFOLLOW`, at most 1 MB per read) into one `egress` journal event: the allowed count and at most 20 refused host and reason
pairs, a host or reason that fails the relay's own rule shown as `(invalid)`. At the end it kills the relay, confirms it gone
and removes the network; a failure there is a journal `warning` with the commands to run by hand. To list leftovers after a
SIGKILLed orchestrator: `docker ps -a --filter label=specter-run` and `docker network ls --filter label=specter-run`; remove one run's
by its id, never by pattern: `docker rm -f specter-<run>-egress; docker network rm specter-<run>-net`.

## Platform mode (slice 2, task 5)

`task <feature> <n> --sandbox <dir> --plan <issue>` turns platform mode on; without `--plan` a run stays offline. It needs a
`platform` section (`repo`, `token_cmd`, `bot`, `maintainers`, optional `remote`, optional `bot_user_id`; see `config.container.example.json`) and
`"runtime": "container"`. `bot_user_id` (a positive integer, the bot's GitHub user id) makes every commit of a platform run
`<bot>[bot] <bot_user_id+<bot>[bot]@users.noreply.github.com>`, which GitHub links to the bot (a ruleset that requires extra
approval for unattributed changes otherwise blocks its PRs); without it commits stay `specter-run@localhost` and the journal
records a `warning`. Offline runs always commit as `specter-run@localhost`. The host runtime and a runner whose `env_pass` names `GH_TOKEN`, `GITHUB_TOKEN` or their enterprise
forms exit 2. `token_cmd` (a list, no shell, 30 s, run from an empty directory, so give an absolute path to the script) prints one installation token; `app-token.sh` is the GitHub App example (key
from the keychain through `openssl`, header to `curl` on stdin; its ids are arguments in your config, never in the repo). The
token lives in `platform_gh.Platform`'s memory only, is minted again after 50 minutes, and reaches a `gh` or `git` child in
that child's environment (`ENV_ALLOW`, `GH_TOKEN`, an empty `GH_CONFIG_DIR`, `GIT_TERMINAL_PROMPT=0`). A `token_cmd` failure
reports its exit code and line count, never its output. Every `gh` call has `--repo` and an empty working directory; every
platform `git` call resets credential helpers before the bot's own, which answers the platform host only (`github.com`, or the host of `platform.remote`). A write is the default for `gh` and `git` calls; reads opt out. A write checks the STOP file and the plan issue's
`specter:stop` label first (exit 3 on the label) and is journaled as a `platform` event before and after.
No code in `orchestrator/` approves, merges (the grep stays; the driver merges task PRs into the integration branch with `kit/scripts/merge_bar.py`), closes a PR, deletes a branch or
removes `specter:escalated` (G6 greps for it).

### Push and PR (task 7)

With `--plan` the sandbox's HEAD must be the tip of the story's integration branch `orch/<feature>/integration` when the remote has it, else
the remote's `main` tip (else exit 2, naming the branch: fetch the sandbox and check out that tip detached). Before any dispatch the task
looks up `orch/<feature>/task-<n>` and its PRs: an open bot PR whose head and marker (`<!-- specter:bot obj=pr task=<feature>/<n>
head=<sha> -->`) match exits 0 with no write; any other branch or PR escalates `unexpected`, no write. After the gates and review, and
before the push, the orchestrator scans every pushed commit's patch, `git log -p --format= --text --no-ext-diff --no-textconv <base>..<head>` (a secret a later
round removed is still in the history; a `* -diff` line hides nothing), and escalates as a `tripwire`, pushing nothing, when it holds the
box token's value, the platform token's value, a runner's `env_pass` value, a token or private key shape or `$HOME` (exact values and a few
shapes: an encoded or split secret passes). Then one refspec
is pushed, never forced, from an orchestrator-owned bare clone to the explicit remote URL, the token only in the child's environment.
When the remote has no integration branch, the run first creates it at its base the same way (one more refspec, journaled
`integration_created`). Every PR, ready or draft, has the integration branch as its base.
Before each round's commit the orchestrator ticks task n's own line in the feature's `tasks.md` when the worktree's file is the base's
byte for byte; the trust check accepts a changed `tasks.md` only when it is exactly that tick, mode unchanged, and journals `tick` with its
verdict. Offline runs do not tick.
`pr.md` opens with the summary-first parts the merge bar reads (In one line, For you, a before and after table, See it in action, Not in
this PR), then What and why, Behaviour, Where to look, an Evidence block and the Risk tier; Gates and Review sit between the
`<!-- pr_body:fill -->` marker lines, and ready.py's Readiness block comes after them. On the ready path the Review carries `VERDICT:
CLEAN` and `- gates at <head>: rc 0 (run by specter-run)`. Before the push the base's `pr_body.check` runs, in an isolated child, on the
exact text the PR will carry, with the head: a finding, or a check that cannot run, makes the PR a draft whose body starts
`**Not ready:** pr_body: <finding>`. `not ready` (or no Behaviour section) pushes and opens a draft whose body starts with the reason,
then escalates as before; a draft carries neither the verdict nor the gates line. Every posted body reads `$HOME` as `~`. A PR create
that fails after a good push exits 1 with `pushed` in the journal. The driver merges a ready PR into the integration branch with
`python3 .specs/kit/scripts/merge_bar.py <pr> --repo <owner/name>`.

### Escalations, follow-ups and the plan comment (task 8)

Every body posted (PR, escalation, follow-up, plan comment) goes through `task.pr_text`, then reads `$HOME` as `~`, is cut under 65,000
characters, and only then gets its marker line `<!-- specter:bot obj=<obj> <key> -->` (the kind is `bot` until v100 names the kinds; a
lookup matches any kind, on the bot's own items). Finds use list endpoints, never search, so a rerun never posts twice; `Platform.api`
pins `repos/<repo>/` and opens only GET, POST and PATCH on issue lists, issue comments and the label list (no DELETE, PUT or PATCH of an issue). Before any dispatch the labels `specter:escalated`, `specter:follow-up` and `specter:stop` must exist, else exit 2
with the `gh label create` lines. The plan comment (one per feature on the `--plan` issue, `obj=plan task=<feature>`, a row per task) is
the claim: written before the first dispatch, edited in place at the PR, at an escalation and at the end; the issue's body is never edited.
`advisories.md` becomes one `specter:follow-up` issue per PR (`obj=follow-up task=<feature>/<n> head=<sha>`), linked by a PR comment. An
escalation labels the draft PR `specter:escalated` and comments there (What happened, Do this, Evidence, each gate run's first error lines,
never Paths), or, with no PR, opens a bot issue so labelled (`obj=escalation task=<feature>/<n> run=<run id>`). An escalation before the
claim (a start check, `unexpected`) writes nothing. If posting fails the exit stays 1 and `escalation.md` stands; a rerun posts it (task 9).
The label holds the next run's task: list and clear holds
before a run as [`tests/live/dogfood/README.md`](../tests/live/dogfood/README.md) says.

### Resume (task 9)

Before any dispatch `task --plan` reconciles the task against design.md "Slice 2" (`orchestrator/resume.py`): STOP (exit 3), an item labelled
`specter:escalated` (open or closed; exit 1), then the PR and branch rows (3 to 10), then the journal rows (11 to 15), and a last row that
escalates `unexpected` for anything else, with no write (that last row is a safety net no journal state reaches today). The journal is read from every earlier run's file that names this feature, task and
repo, since the last `reset` line; `task_start` records the PID and its `ps -o lstart=` time, so a reused PID reads as dead. A close, a branch
delete or a label removal clears a task (a `reset` line, then a fresh run) only when the newest such event, over every page of
`issues/<n>/events`, is by a login in `platform.maintainers` that is not the bot; a missing actor escalates. An item left half posted (the label
without its comment, or no item at all) is completed from the kept `escalation.md`, exit 1. A run whose process is gone with no push (row 12) escalates `unexpected`:
check that nothing was pushed, then delete that run's journal file (`journal/<run>.jsonl` in the state directory) and rerun.
A ticked prerequisite refuses the run (exit 2, #157) only while one of its `orch/` PRs is open and none is merged; the refusal names the
open PR. Looked up by head, one call each. A PR closed unmerged (a ported mirror PR, #407) or no `orch/` PR at all counts. A DECISION
task has no PR, so on an integration branch the maintainer ticks it by a commit or PR into `orch/<feature>/integration` (that branch has
no ruleset yet, Q3 of the v200 design), and its dependants wait until then. shortcut: stop-label removal is not actor-checked, upgrade when a scheduled run exists (O6).

## Organizer (v210)

`organize.py` carries one card the maintainer labelled `specter:pick` (oldest first, one story at a time unless one is held) to a draft story PR. One call
reads the story's stage from the platform and the repo, prints `story #<n>: stage <s>; next: <step>`, takes that step and exits.
Its state is the bot's marker comment on the picked issue and its journal; there is no daemon. Stages: the spec station opens
`orch/<feature>/spec` as a PR (a `Spec:` line in a maintainer's issue skips it); the maintainer merges it; `task_loop.py` runs one
`specter_run.py task` child at a time at the integration tip, within `organize.story_usd` (default 15) and before each step the
STOP file and the stop label; `story_pr.py` opens the draft story PR once `orch/<feature>/integration` is ahead of the default
branch, fills sections 3, 4, 6 and 8 once every task but the story-PR task is merged, and posts one retro input comment.
Exit: 0 waiting on a person or nothing picked, 1 held, 2 bad input, 3 stopped, 4 a task PR waits for the bar.
`--dry-run` writes nothing to the platform or the remote.

Story end (v260, `operations.py`): after the fill, and at stage `review` until it is done once per integration tip (the marker's
`cleaned: <sha>`), the operations seat removes what this story's ended runs left: their `specter-<run id>-*` containers and
networks, their work dirs under `~/.specter-run/work/`, the sandbox's local `orch/<feature>/*` branches but `integration`, and
stale worktree registrations. A run id is the stem of a journal that names the feature or the story and this platform repo
(a journal naming no repo counts for no story, so it is kept); a run whose pid still runs keeps everything. While a run holds the
sandbox lock the local branches are kept and named in the digest: `cleaned` is set anyway, so they are not retried at this tip. The journals stay; remote branches are listed, not deleted. Then
it posts one digest comment: the orchestrator's own `kit/scripts/track.py --status --since <pick time>` and `--stale 45m` with the
bot's token, the cleanup counts and the final-review ask. It goes on `organize.status_issue` (an issue number, optional) when the
config sets it, else on the picked card. A failed removal or a failed `track.py` is a line in that comment, never a hold.

`organize.py` merges nothing. `tests/live/dogfood/line.py` runs it, and on exit 4 runs the unchanged `merge_bar.py` on the task PR
as the caller's gh login, from a clean `--clone`. A hold (`specter:escalated` on the picked issue or a task PR) stays until a
maintainer removes the label. Manual: the pick, the spec PR merge, starting `line.py` at each wait point, clearing holds, marking
the story PR ready and merging it; also the waves table, follow-ups, retros, gate inspection and the scoreboard.

## Threat model (host runtime)

Containment on the host detects a buggy or over-eager agent. It is not a guarantee against a deliberate adversary
running as the same user. After every dispatch and gate run, and before every commit and trust check, `task` compares
the shared repository's config, hooks and `info/`, every ref, the sandbox tree, a sha256 manifest of the whole trusted
base worktree, both worktrees' HEAD and the task worktree's `.git` file with what it recorded at setup. Its own git
calls ignore hooks, fsmonitor, global and system git config, start no background maintenance, and use an explicit git dir per
worktree. Any difference
escalates.

Ratchet exception (D7, #223): `.specs/spec-kit.json` is a trust file, but the trust check lets an edit through when it changes
only `hygiene.pins`, `hygiene.long_lines` and `hygiene.functions` and every change tightens: a pin is lowered, removed, or added
for a new file (in the head git tree, not the base's) that no `budgets` glob covers, so the pin is an exact size where there was
no limit; a `long_lines` count is lowered or removed (its default is 0); a `functions` entry is removed
(`orchestrator/ratchet.py`, journaled as a `ratchet` event). Hygiene (G1) fails a file the tighter limit no longer fits. A pin may
be removed when its file is gone or a budget glob covers it: nothing loosens, and the ratchet never reads sizes, so hygiene (G1)
fails a budgeted file that is still over budget once unpinned. A raised pin, a `long_lines` entry added or raised, a `functions`
entry added, a pin removed for a file still present under no budget (and no diff that both removes and adds a pin: no rename
carry-over), a pin for an existing file or one under a budget, a `budgets` change, any other key, malformed JSON, a duplicate key
or a type change still halts with `trust path touched`. Every other trust path is unchanged.

Gates in host mode run on the host, so a row may only be `sh|bash|python3 <guarded script> ...` or `mkdir -p <dir>`
(redirections allowed); `./mvnw`, `make`, `npm`, `env`, `timeout`, `.`, `sh -c`, `python3 -m` and an unguarded script are
refused before the first dispatch. shortcut: detection only for build tools: a guarded script that runs a build tool on the
host still runs worker files (pom.xml plugins, Makefiles); use the container runtime, whose gate container runs any row.

Knowingly left to the container runtime (above) in host mode: a descendant that calls `setsid`, network access and
`git push` with keychain credentials, writes anywhere outside the sandbox and the run dir, tampering with the journal and
reports, object-store tampering, interference with other same-user processes. The gate run has a timeout (`timeout_s`);
the gates child honours the user's global and system git config, so a gate is worker-influenced code that `verify` only
checks afterwards.
