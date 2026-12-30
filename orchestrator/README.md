# orchestrator

The operator guide to specter's factory. `specter_run.py` runs one task of a spec through the Planner, Builder and Inspector
agents (Claude only, the Inspector on a different model than the Builder) and ends at a pushed branch with a PR, or at a halt
with a brief. `organize.py` carries one picked story through its tasks to a draft story PR. Neither is installed: `install.sh`
copies nothing from this folder. It needs Python 3.9 or newer (the kit runs on 3.8; the gates run this folder on 3.12).
Roles: [`kit/roles/README.md`](../kit/roles/README.md); walk-through:
[`docs/how-it-works.md`](../docs/how-it-works.md); every config key: [`docs/factory-config.md`](../docs/factory-config.md);
the threat model and every guardrail: [`docs/guardrails.md`](../docs/guardrails.md#threat-summary).

## Run it

```
python3 orchestrator/specter_run.py [--config FILE] plan <feature>
python3 orchestrator/specter_run.py [--config FILE] task <feature> <n> --sandbox <dir> [--plan <issue>]
python3 orchestrator/specter_run.py board [--open] [--demo] [--refresh-queue]
python3 orchestrator/specter_run.py serve [--port 8765] [--repo owner/name] [--detach | --stop]
python3 orchestrator/specter_run.py settle <run-id> --note <why>
```

Config is `~/.specter-run/config.json` unless `--config` names another file; start from `config.example.json` (host) or
`config.container.example.json` (container and platform). The journal is in `~/.specter-run/journal/`, and a file
`~/.specter-run/STOP` halts the run before the next dispatch (and in the container runtime before a gate container). Exit codes: 0 done, 1 escalated, 2 bad input, 3 stopped.

- **`plan <feature>`**, in the spec's repo, checks the preconditions at `HEAD` (`Status: In progress`, no unticked DECISION,
  the spec lints) and prints `preconditions: ok`, `ready: <task numbers>` and each ready task's design Touches (`none declared
  (runs alone)` without them), then `batch: <task numbers> (max_agents N; worst case M dispatches)` (`batch.py#form`, v090 task 14:
  ready tasks in number order whose Touches paths do not overlap, at most `max_agents`; adjacent checkbox lines may share one,
  since a batch's PRs carry no tick (v490); the organizer's task loop runs it, below), then a `warning:` line for each ready task whose Touches or own text names a path the trust
  check guards: a by-hand task (#754), or in the container runtime a held path whose PR waits for the maintainer (v450); a failed precondition prints `preconditions: FAIL`, one line each, and exits 1.
- **`task <feature> <n> --sandbox <dir>`** (`task.py`) runs the pass list, the build round and the gates in worktrees under
  `~/.specter-run/work/<run-id>/`, then the tier label, a review by the Inspector in a separate detached worktree of the head,
  readiness (`ready.py`) and the PR text. The label picks the review's model: `runners.inspector`'s when it reaches the
  label's tier, else the inspector's command on `runners.planner.model` (its `--model` swapped; a command with none halts), else a
  `decision` halt (journal `review_depth`). A deep label caused only by pom.xml files whose diff changes nothing but
  dependency versions gets a standard review, the label and its Human column unchanged (`review.py#version_only`, #656). A
  re-review after blockers reads `review-<round>.fix.patch`, the fix since the last review, with those blockers quoted; one it
  neither lists again nor closes is kept as an unconfirmed advisory, and an advisory already in `advisories.md` is not
  written again. Gate failures and review blockers share the fix rounds after the build
  (`orchestrator/dispatch.py#ROUNDS`: Builder, Builder, Planner); gates run again before every re-review. The Planner's round
  takes review blockers only: gates still red after the Builder's fix round halt as `gates` (as `gates-repeat` when the failure
  is the same twice, `escalation.fingerprint`), unless the red gate is a spec check. A report in the wrong shape gets one `reformat` dispatch, a retry; a second slip halts `review-shape`
  or `unexpected`, and so does a reformatted table with fewer complete blockers than the report held.
  In the container runtime one task's gate container runs at a time on the host, however many lines run: a run holds
  `~/.specter-run/locks/gates.lock` around it (`gaterun.py#gate_lock`, v090 task 15), journals `gate_wait` (seconds waited),
  and its `timeout_s` counts from when the lock is held. The story tip's and the order gate's runs (`operations.py#tip_run`, v490)
  take the same lock. STOP is read before the wait and again once the lock is held, so a STOP set during the wait starts no gate. `gaterun.verdict` reads the finished run: a Docker fault, a capped output, an rc other than 0 or 1 and a
  green run without exactly one Gates block each halt. `task ... --batch <id>` records the batch on `task_start`.

`max_dispatches` (default 7, range 1 to 7) caps agent runs per task: the pass list, one build and two fix rounds, and three
reviews. Retries do not count against it, only in the run's dispatches and cost: the pass list's one citation retry, and the
one rerun, after 20 s and also at the cap, of a dispatch that dies on a network error (EAI_AGAIN, ECONNRESET, ETIMEDOUT, DNS,
an API 5xx or 429). A step the cap refuses halts `budget-build` (a builder or planner; build manager) or
`budget-review` (the inspector; inspection manager), category AI-run budget spent, cause correct stop.

When `ready.py` says ready, `orch/<feature>/task-<n>` is pushed to `<sandbox>.git` (a local bare remote) and nothing else is;
`pr.md`, `advisories.md`, `dispatch/` and the journal stay in `~/.specter-run/runs/<run-id>/`. An escalation (exit 1) keeps
everything and writes `escalation.md`: what happened (category, round, cost, reason, rung), one next action, the first error
lines of the last gate output, the agents' proposed fix or question (quoted, masked, unverified), the paths.
Categories: infra fault, decision needed, gates red after the cap, gates red the same way twice, AI-run budget spent, review
blockers, trust or security tripwire, unexpected state; every `Halt(1, ...)` names a kind that `orchestrator/escalation.py#KINDS`
maps to a category, an action, a rung and a default cause (the table below). A kept worktree may hold files an agent planted
(a nested repo, a FIFO, symlinks): git, a build or an IDE there runs its repo config, which is agent code; use plain file tools or a container.

Runners: `claude -p`, flags, login and limits in [Runner notes](../docs/factory-config.md#runner-notes) (probe of 2026-11-29):
on the host its agents read and write outside their worktree and load the operator's user-scope CLAUDE.md and settings; the
container runtime removes both. Selftest (G6): `sh orchestrator/selftest.sh`; `ORCH_SELFTEST_ONLY=o1` runs one section.

## Factory board

`specter_run.py board [--open]` writes `~/.specter-run/board.html` from the newest 50 journals, the escalation briefs, the
gate outputs and each run's models. It opens on the stories ([REQ-V470-02]), in three sections: **Waiting on you**, **Working
now** and **Finished today**. A story is one issue; its journals (one per organizer pass, one per task run) are joined, and it
shows five stations, each with who works it, how long it took and what it cost ([REQ-V470-01]):

| Station | Organizer stages | Its time |
|---|---|---|
| Spec | `spec`, `spec-revise` | the Planner's dispatch |
| Your OK | `spec-review` | from the question to the spec PR's merge when a refresh knows it, else to the organizer's next pass |
| Build | `tasks`, `bar-merge`, `decision` | from the first task run's start to the last one's end |
| Final checks | `close` | the gates on all tasks together |
| Your merge | `review`, then done | the merge time, when a refresh knows it |

A story waits on you at `spec-review`, `decision` and `review`, when it is held, when one of its tasks escalated, or when a
task's PR needs a human. A dry pass counts for nothing, and a time no journal holds is left out. The static page then follows
one task through the factory ([REQ-V380-05]): the live run, else the newest. The floor draws its twelve stations in three zones (the story: Pick, Spec, Approval; the run: Preflight, Pass list,
Build, Verify, Gates, Review, PR; into the story: Merge at the bar, Close), each with who ran it, how long and its cost; a
ghost sits on the open station and a red check's loop back to Build counts the fix rounds. Under it the trace puts each
run station on the run's time axis with a tick per tool call; drag the playhead, play or step to replay the run, and the
station under it opens with its tool calls, gate rows and report lines ([REQ-V380-06]). **Waiting on you** also lists what
belongs to no story (escalations with their next action, and the PRs that wait for a human, [REQ-V400-01]: a delivered run's own PR at a
human tier straight from its journal, and the lists `board --refresh-prs` writes into `~/.specter-run/prs.json`, from the open
PRs of the config's `platform.repo`; a second read-only `gh pr list`, made only when a story's spec or story PR left the open ones, keeps
whether and when it merged, [REQ-V470-06]; the pane says how old they are and greys a list over a day old). An escalation leaves it when a later run of its task exists, or when a seat's release (`reset`) or `settle <run-id> --note <why>`
(`settled`, for a task the maintainer finished by hand; resume never reads it) follows its `escalated` line (#808).
With a `queue` in the config a fold shows the GitHub Project from `~/.specter-run/queue.json`, which
`board --refresh-queue` fetches read-only. The page never runs `gh`, escapes every value, keeps only http(s) links, blocks any
script but its own and refreshes every 5 s while a run is live. `board --demo` writes `board-demo.html` from synthetic runs.

The floor, the task-run picture and the lifecycle name one task's stages at three zooms ([`docs/lifecycle.md`](../docs/lifecycle.md)):

| Floor zone | Floor stations | Task-run picture (`docs/img/task-run.svg`) | Lifecycle phases |
|---|---|---|---|
| the story | Pick, Spec, Approval | before the run (`docs/img/story-journey.svg`) | O, S |
| this task's run | Preflight, Pass list, Build, Verify, Gates, Review, PR | Setup, Pass list, Build (Verify is its trust check, T16), Gates, Review, Assemble and Publish (PR) | T |
| into the story | Merge at the bar, Close | after the run (`docs/img/story-journey.svg`) | B, C |

A run reads live only while its process runs (the pid at the end of its run id, started by the id's time); a run with no end
event whose process is gone reads `interrupted`. The organizer's journals are not task runs: they make the
stories, whose spend is shown against `organize.story_usd` and counts in today's cost. A rerun of a task
settles its earlier escalation. A fold holds **Up next** ([REQ-V390-03]): the organizer's own pick order as its newest
pass journaled it (`up_next`), the story it carries next and each waiting one with its reason (held, stopped, done, guarded,
queued) and pick time; `organize.py --survey` journals one when the organizer is idle. A step whose agent stream is over the
read cap or unreadable says so in its opened station, and the rest of the run still draws ([REQ-V390-04]).

### Control room (`serve`)

`specter_run.py serve --detach` serves the board at `http://127.0.0.1:8765/` from its own session (pid in
`~/.specter-run/serve.pid`, log in `serve.log`; a second `--detach` prints the URL, `--stop` ends it). Each request renders
the journals afresh; the page polls `/v` every 2 s and swaps itself in place, keeping scroll, the playhead and the open
station. It has three levels:

1. `/`, the stories, with **Up next**, the runs that belong to no story, the older stories and **Line health** folded under them.
2. `/?story=<issue>&repo=<owner/name>`, one story ([REQ-V470-03]): click a station to open it. Build lists the tasks, each with
   its steps as bars on its own clock, a red check and its fix round included. Both values are only compared with the
   stories the journals name.
3. `/?run=<id>`, one run ([REQ-V380-07]), opened by a task's **Tool calls and replay**: the floor and the trace, with a link back
   to its story. While the run is live the playhead follows it until you move it, and **Back to live** returns to it.

The top line names the page's story or task, today's cost, Docker and its containers, STOP and what waits on you; **Line health** folds the details (the docker its environment names, so start it with the runs'
`DOCKER_HOST`). A running agent shows its input and cache tokens and its tool calls so far (targets relative to the run's
work dir, never results); its dollar cost lands when it ends. **Stop the line** writes
`~/.specter-run/STOP`; **Clear STOP** removes it. Both need the page's per-start token, a loopback `Host` and a same-origin
`Origin`; GET changes nothing. It binds 127.0.0.1 only.

`serve --repo owner/name` shows that repository only ([REQ-V530-05]): its stories, runs, pull requests and costs. Another repository's
story or run answers 404, a run that names no repository is left out, and so are the project queue and the containers' names. It has its
own pid file and log, so it runs beside the page of them all, on a port of its own.

[`orchestrator/remote/`](remote/README.md) puts the control room at a web address, behind a GitHub sign-in and to look at only
([REQ-V530-01] to [REQ-V530-08]). `web.sh` runs on a web server, `factory.sh` on the factory host, both from one env file that
`orchestrator/remote/settings.py#load` checks and never sources. The steps: [watch from any browser](../docs/run-the-factory.md#watch-from-any-browser).
After a change there, run `tests/live/remote/run.sh` by hand.

Next: the [roadmap](../docs/roadmap.md), then [the overview](../docs/overview/README.md), whose Demo section shows the
factory to an audience with this page.

## Container runtime (trial)

Freedom inside the box, strict at the exit: with `"runtime": "container"` each agent dispatch runs in a throwaway
`docker run --rm` box and may use Bash and run the tests itself; everything that decides trust stays on the host, and the gates
run in a second, network-less container (with `gate_docker` on, the gate reaches the network). What is isolated: [guardrails, layer 1](../docs/guardrails.md#1-agent-box-and-gate-container).

1. Build the image (once, after a version bump, and when the CHANGELOG says to rebuild): `docker build -t specter-box:0.2 orchestrator/container`. It holds a
   glibc JDK 21, git, python3 and the Claude Code CLI pinned in the Dockerfile (`CLAUDE_VERSION`), on Ubuntu 24.04, with a
   clean `HOME` and no docker CLI or socket. After moving from 0.1, rebuild and re-seed the box m2 volume (step 2). For a repo
   that pins its JDK in a root `.sdkmanrc`, or with `gate_docker`, also build the toolchain and gate images, after the box:
   `docker build -f orchestrator/container/gate.Dockerfile --target toolchain -t specter-toolchain:0.2 orchestrator/container`
   and `docker build -f orchestrator/container/gate.Dockerfile --target gate -t specter-gate:0.2 orchestrator/container`, then set
   `"gate_image": "specter-gate:0.2"`. The run installs the pinned JDK once into the `specter-jdk` volume (one install at a
   time: the toolchain lock); with `gate_docker`,
   stack gates (compose) run against the gate run's own daemon, whose fixed ports live in its sidecar's network namespace, so
   two runs never clash.
2. Fill the project's gate cache (`gate_cache`, v420) from the default branch: `python3 <specter>/orchestrator/specter_run.py
   --config <run>/config.json cache` in the source checkout (`--ref <sha>` for a commit you trust). Then seed the box's Maven
   cache once from its `m2/` into the box's own volume (the box never mounts the gate cache):
   `docker run --rm -v <gate_cache>:/from:ro -v specter-box-m2:/to specter-box:0.2 sh -c 'cp -a /from/m2/. /to/'` (add
   `--user 0` if the volume is root-owned); both again when the dependencies change. shortcut: shared box cache, re-seed it per
   run when that matters.
3. The agent sets the token for the run's command only, never printed: on macOS from the Keychain,
   `CLAUDE_CODE_OAUTH_TOKEN=$(security find-generic-password -s specter-factory-claude -w) python3 ...`; on Linux from a file
   only the factory's user reads, `CLAUDE_CODE_OAUTH_TOKEN=$(cat ~/.specter-keys/claude-token) python3 ...`. It reaches the box by
   name only; `load_config` exits 2 when it is unset, except for `organize.py --survey` and `--dry-run`, which dispatch no
   agent.
4. Use `config.container.example.json`: `container_allowed`, box and gate sizes, `egress_allow`, and runners with
   `--permission-mode acceptEdits` (writers add `Bash`), not `bypassPermissions`: the box reads the account's managed settings,
   which turn bypass into `default`, so the config would claim a mode that never runs (#307). Where those settings ask before
   `.sh` edits, a headless writer is refused them (probe of 2026-12-04) and halts as `decision`.

A box reaches the network only through a per-run CONNECT-only relay to the `egress_allow` names (`orchestrator/egress.py#start`).
A timeout, SIGTERM or Ctrl-C kills the box by name and confirms it gone. Leftovers after a SIGKILLed orchestrator:
`docker ps -a --filter label=specter-run` and `docker network ls --filter label=specter-run`; remove one run's by its id,
never by pattern: `docker rm -f specter-<run>-egress; docker network rm specter-<run>-net`; a gate sidecar's (`docker volume ls
--filter label=specter-run` too): `docker rm -fv specter-<run>-gates-<n>-docker; docker volume rm specter-<run>-gates-<n>-tree;
docker network rm specter-<run>-gates-<n>-net`. A story's end removes them for its ended runs, and for a dead run whose
journal is gone (#820). With no run up, `docker volume rm specter-jdk` clears the JDK cache. Build the acme sandbox for this
runtime with `sh examples/acme-shop/eval/sandbox.sh <dir> --container`. A task round's gates run only the rows its diff can
affect (`--scope`, v265); the story tip's gate runs every row.

## Platform mode

`task ... --plan <issue>` turns platform mode on; without it a run stays offline. It needs a `platform` section and
`"runtime": "container"`. `token_cmd` prints one installation token (`app-token.sh` is the GitHub App example; give an
absolute path); the token lives in `platform_gh.Platform`'s memory only and reaches a `gh` or `git` child in its environment.
Every write checks STOP and the plan issue's `specter:stop` label first (exit 3) and is journaled. The labels
`specter:escalated`, `specter:follow-up` and `specter:stop` must exist, else exit 2 with the `gh label create` lines.

- **Base.** The sandbox's HEAD must be the tip of `orch/<feature>/integration` when the remote has it, else the remote's `main`
  tip (else exit 2). Every task PR targets that integration branch; the run creates it at its base when absent.
- **Push.** Every pushed commit's patch is scanned first for the tokens' and `env_pass` values, key shapes and `$HOME`; a hit
  halts as `tripwire` and pushes nothing. One refspec, never forced, from an orchestrator-owned clone.
- **PR.** `pr.md` opens summary first (the parts the merge bar reads); the base's `pr_body.check` runs on the exact text, and a
  finding makes the PR a draft that says why. The task ticks its own line in `tasks.md`, unless the run has `--batch` (every run
  when `max_agents` is above 1, v490): then its PR carries no tick, a merged task counts as done, and the organizer's story close
  ticks every merged task still unticked in one commit on the integration tip, pushed with no force. The driver merges a ready PR with
  `python3 .specs/kit/scripts/merge_bar.py <pr> --repo <owner/name>`; no code in `orchestrator/` approves, merges, closes a PR,
  deletes a branch or removes `specter:escalated` (G6 greps for it).
- **Plan comment.** One comment per feature on the `--plan` issue: a `- task <n>:` row per task (`claimed`, then `in review:
  <PR>`; an escalation or a release rewrites it) and an optional `- batch:` line, written by `record.py#plan_comment` under
  `~/.specter-run/locks/plan-<feature>.lock` from its read to its write, so two runs of one feature keep both their rows.
- **Escalation.** The draft PR is labelled `specter:escalated` and commented, or a bot issue is opened; the plan comment on the
  `--plan` issue is the claim. A task run files no follow-up issue: `advisories.md` stays in the PR's Review table, and the story
  files one issue at close (below). The label holds the task until a
  maintainer clears it, as [`docs/run-the-factory.md`](../docs/run-the-factory.md#after-a-run) says.

### Onboard a repo (`onboard.py`)

`python3 orchestrator/onboard.py <owner/repo> --config <config.json> [--dry-run]` sets a repo up for the factory in one
idempotent command, with the maintainer's own `gh` login (an admin of the repo):

1. The config's `token_cmd` mints a token that can read the repo; the token is never printed. If the App is missing, it
   prints the install link and changes nothing.
2. It reads the repo's Actions settings and stops, creating nothing, when CI could hand a pushed `orch/*` branch a secret or a
   write token. It passes when Actions are off, or when the workflow token is read-only, Actions may not approve pull requests,
   Actions can read no repository or organization secret, and every environment that holds secrets names its branches one by
   one (no pattern, none under `orch/`; "protected branches only" does not count, since rulesets alone protect the repo).
   The `FAIL actions` line names each setting to change. A `look actions` line names any workflow that gives its own job a
   write or id-token permission: that is not refused, so check it never runs on `orch/*` pushes or pull requests. The settings
   are read at onboarding only, not before each run.
3. It creates any missing label: `organize.pick_label` (`specter:pick`), `specter:escalated`, `specter:follow-up`, `specter:stop`, `specter:more-budget`.
4. It creates any of the four rulesets in `orchestrator/rulesets/` that the repo lacks, matched by name. A ruleset with the
   same name is left alone, whatever its rules, and nothing is edited or deleted.

It prints one line per object: `ok` (already there), `done` (created) or `would create` (`--dry-run`). On a repo that has
everything, that is 10 `ok` lines. Exit 0 all there, 1 a check or `gh` call failed, 2 bad input (the config's
`platform.repo` must be the repo named).

### Routing by rung (v180, `route.py`; story holds and factory defects v280)

A seat answers a halt of the three manager rungs (build, inspection, operations), and only when all of these hold: a specter-run with the
platform on and the container runtime, the task is claimed, the worktrees are set up, nothing was pushed in this run, and the cause is not
`factory defect`. Every other halt keeps today's behaviour: held, labelled, released only by a listed maintainer. That covers a story's
`decision` and a task's from environment or an impossible task (board), `tripwire`, `guarded-task` and `maintainer-review` (maintainer,
no seat ever reads them), a halt before the claim, a halt after a push, a run with no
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
  `released` and a `reset` row `release`. The next run starts fresh, except after the build manager's release (v520): its quoted record and
  `Decided by` line go first to `release-call.md` in the kept work dir, the reset row holds the run and the file's sha256, and the next run
  carries the record into the builder, fix, pass-list and inspector prompts under its own label, as for the Board's call below; a missing
  or edited file halts it as a tripwire before any dispatch. A withheld record writes no file. If the file or the post fails, the item is
  posted held.
- **Once per task.** A task is released at most once since its last reset whose row is not `release`. A later manager-rung halt goes to the Board
  with no dispatch (journal `manager_skipped`, `released once`). A maintainer clearing the label lifts the bound.
- **`board` and `maintainer`** post held at that rung, except a task run's `board` call with a question, which convenes the Board (next
  bullet). A `maintainer` call also quotes the seat's proposals (one to three, with a recommendation) and
  the reason, `goal change` or `reserved item`.
- **The Board** (v480, `meeting.py`). A task run's `board` call with a `## Question for the Board` convenes the five lenses: `convene.py
  brief` (the orchestrator's own `kit/scripts/convene.py`, an isolated child with no token, the base's `board.md` as the card), then one
  read-only dispatch per lens on `runners.planner`, one after another, outside `max_dispatches`, then `convene.py call --json`. The post
  (the release comment, or the held item) carries the record or the escalation, quoted masked, and `- cost: <usd> USD, <s> s`; the journal
  gets `board_convened` (votes, invalid count, call, USD, seconds). A 4-of-5 call that is not a hand-off, with a record that is not masked,
  withheld or cut, is released as a seat's is (else, or if the release does not go out, it holds at the Board), under the `board` marker:
  the record goes to `board-call.md` in the run's kept work dir and the `reset` row `board` carries the run id and its sha256. The next run
  checks that digest after the claim, before any dispatch (a missing file or a mismatch is a tripwire), journals `board_carried` and gives
  the record to the builder, planner-fix, pass-list and inspector prompts as `{board_call}`; a halt in that run goes to the maintainer with
  no seat and no Board, unless it is already the maintainer's. A split, a `maintainer` vote or a `(maintainer)` option holds at the
  maintainer. A meeting that does not finish (a lens with no answer, a child exit or timeout, a card with no Lenses table, a question not in
  the question-file shape, a planner runner that is not deep) journals `board_failed` and holds at the Board with a fixed note; a lens that
  changes something outside its outbox holds at the maintainer. One meeting per task until a maintainer reset (`board_skipped`). Worst case
  per run: one seat and five lenses, six times `timeout_s`.
- The board leaves a run with `escalated` then `released` out of "Waiting on you".
- **A factory defect** reaches no seat: no seat can fix the factory. With no task PR its held issue is titled `factory defect: <feature> task <n>`;
  with one, the PR is labelled and commented as above and the defect is also filed as a bot issue under its own `defect` marker, labelled
  `specter:follow-up`. Resume, the holds comment and the repost read only the `escalation` marker, so that filing never holds the task.
- **Story holds** (`organize.py`). A story hold at a manager rung, with the platform and the container runtime, not a dry run and not a
  factory defect, asks that rung's seat once (`spec_station.StorySeat`): the spec station's box in its own work dir `<run>-seat`, the story brief
  written there before the dispatch (quoting the tip gate output a hold names, which the box cannot read), the feature's spec at the
  integration tip after the spec stage. Any failure of the seat, setup included,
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
| `decision` | board (a task's: build manager, unless environment, impossible task or factory defect; v480) | none: each site names it |
| `tripwire` | maintainer | correct stop |
| `guarded-task` | maintainer | impossible task |
| `maintainer-review` | maintainer | correct stop |
| `box-path` | maintainer | impossible task |

## What a run records

From the journal and `~/.specter-run/runs/<run-id>/` alone: the mode, models, cost, and whether the Builder went red, then green.

- `run_setup` (first): `runtime`, each runner's `model`, `cmd` and `env_pass` names (never a value), the images, the config
  path and `config_sha256`, and `specter` (this repo's commit, `-dirty` when the tree has changes).
- `tools` and `usage`, per dispatch: tool counts, each Bash command's `ok`, `rc` and `piped`, `denials`, `permissionMode`
  (a `warning` event when it differs from the cmd's), tokens, `total_cost_usd`. Box-reported: evidence, never a verdict input; a
  denied write under `BOX_REFUSES` only turns a writer's decision halt into `box-path` (#830).
- `egress`, after each container dispatch: the relay's allowed count and up to 20 refused host and reason pairs.
- `runs/<run-id>/dispatch/`, on every outcome: each dispatch's prompt, output and report, and the gate and preflight
  outputs, each capped at 2 MB. Nothing prunes `runs/`.

## Resume

Before any dispatch `task --plan` reconciles the task with the platform and the journal (`orchestrator/resume.py#resume`;
the rows are in the v090 design, [Slice 2](../.specs/features/v090-orchestrator/design.md#slice-2)): STOP (exit 3), an item
labelled `specter:escalated` (exit 1), the PR and branch rows, the journal rows, and a last row that escalates `unexpected`
with no write. A close, a branch delete or a label removal clears a task (a `reset` line, then a fresh run) only when the
newest such event is by a login in `platform.maintainers` that is not the bot. A run whose process is provably gone (its
recorded start time no longer matches `ps`) and that pushed no task branch starts fresh after one `reset` line (row 12a,
#785), and its plan row names the dead run. With no recorded start time, or no answer from `ps`, it escalates `unexpected`:
check that nothing was pushed, then delete that run's `journal/<run>.jsonl` and rerun. A prerequisite whose task PR merged
into the integration branch counts as done, ticked or not (v490). A ticked
prerequisite refuses the run (exit 2) only while one of its `orch/` PRs is open and none is merged. A DECISION task has no
PR: the maintainer ticks it by a commit or PR into `orch/<feature>/integration`, which has no ruleset yet
([Q3 of the v200 design](../.specs/features/v200-integration-publishing/design.md#open-questions)), and its dependants wait.
shortcut: stop-label removal is not actor-checked, upgrade when a scheduled run exists
([O6 of the v090 design](../.specs/features/v090-orchestrator/design.md#open-questions-answered-2026-11-29)).

## Limits and the factory's switch

`dispatch.py` asks `spend.py` before every agent run whether the story's budget, the host's day or month limit or the Claude allowance is used
up; each is a wait (exit 3), never a hold. `control.py --config <file>` is one pass for a timer: it reads `specter:stop` on
`organize.control_issue`, ends the running organizer when it is set and keeps the status comment there. Exit: 0 may run, 1 GitHub not
readable, 2 bad config, 3 stopped. Use: [An unattended factory](../docs/run-the-factory.md#an-unattended-factory).

## Organizer

`organize.py --sandbox <dir> [--dry-run]` carries one card the maintainer labelled `specter:pick` (`organize.pick_label`; oldest first, one story at
a time unless one is held) to a draft story PR. One call reads the story's stage, prints `story #<n>: stage <s>; next:
<step>`, takes that step and exits; its state is the bot's marker comment and its journal, with no daemon. Each pass journals
its pick order as `up_next` (each pick with its verdict from `pick_order.py`, one named by `--past` `waiting`, those after the carried one `queued`) at no extra
platform call; `--survey` journals every pick's verdict and takes no step (a dry run, exit 0). A story only the maintainer can move
(spec approval, a decision task, the story PR's review, a closed spec PR) ends its pass with a last line `next-pick: --past <issues>`;
`line.py` then starts the organizer again with `--past`, which passes those stories by and carries the next pick. Each story keeps
its own pass and journal. The spec station
opens `orch/<feature>/spec` as a PR; the maintainer merges it; `task_loop.py` runs one `specter_run.py task` child at a time
within `organize.story_usd`, or above `max_agents: 1` the pass's batch at once (`batch_run.py`, v490: `plan`'s batch, cut to what the Docker
VM's memory holds, each member a child on its own clone of the sandbox at the tip under `<state>/work/batch-<id>/`; every exit is
collected before the loop acts on any, and a clone whose child failed stays for the maintainer until story end); `story_pr.py` opens and fills the draft story PR, and its retro input lists the tasks whose runs needed the Planner's fix round
(under-specified, v520). At close, after the tip is gated, `follow_up.py`
runs the orchestrator's own `kit/scripts/inspection.py follow-up` as a child and files the story's one follow-up issue
(`specter:follow-up`, marker `follow-up story=<feature>`; a rerun edits one bot comment on it in place) from the merged task PRs'
advisories and the requirements' Out of scope; section 6 names it, and a failure is a line there with the command, never a
hold. At story end `operations.py` removes the ended
runs' containers, networks, work dirs and kept batch clones, the sandbox's local `orch/<feature>/*` branches but `integration`, and stale worktree
registrations; a live run keeps everything, journals stay, remote branches are listed, never deleted, and a failure is a line
in the one digest it posts (on `organize.status_issue` when set), never a hold. Exit: 0 waiting on a person or nothing picked, 1 held,
2 bad input, 3 stopped, 4 a task PR waits for the bar. Exit 4 comes from the order gate (`task_loop.py#bar_merge`, v490): a PR
built on the integration tip passes as it is; one over a moved tip passes once its merge, a local commit never pushed, is green
in the gate container; a conflict or red labels the PR with one escalation comment at the build manager's rung (v520: a rerun on
the new tip is its two-way door; a person, from a listed maintainer's login, closes it, deletes its branch and removes the
label, and the task reruns on the new tip). It merges nothing: `tests/live/factory/line.py` runs it and, on exit 4,
runs `merge_bar.py`. Every stage and what stays manual: [`kit/playbooks/organize.md`](../kit/playbooks/organize.md).
