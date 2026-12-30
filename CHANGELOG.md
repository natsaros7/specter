# Changelog

All notable changes to specter. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning: [SemVer](https://semver.org/).
The installed version is stamped into each project (`.specs/kit/VERSION`; a `spec-kit.json` the installer creates records the first-install version in `kit_version`, and is never rewritten).

## [Unreleased]

### Fixed, the box image builds a checksum-pinned Maven wrapper

- `specter-box` (and `specter-gate`, built on it) now has `unzip`. Without it `mvnw` fetched Maven's `.tar.gz` and a wrapper
  that pins the `.zip` checksum failed every Maven row. Rebuild both images; the eval sandbox's `.tar.gz` pin swap is gone,
  so refill the eval's gate cache once (its root commit changed: remove the volume and its stamp first).
- The example's S7 seed (ORD-156) is tier `critical`, as the first eval run confirmed; the seed table said `domain`.

### Fixed, the eval rerun's first live run

- The first run with real agents stopped every goal before an agent ran, and `scoreboard.py` would have recorded it as
  "not delivered". It now writes nothing when a task escalated on a host fault (Docker, the preflight, a cache miss, or no paid agent work at all).
- `sandbox.sh --container` drops the example's `.sdkmanrc` (its Temurin id is not installable on Linux, so the run's
  toolchain install failed) and pins Maven's `.tar.gz` (the images have no `unzip`, so `mvnw` fetches the `.tar.gz` and
  the wrapper's `.zip` checksum failed every Maven row). Its root commit is the build files alone at a fixed date, so one filled
  `gate_cache` serves every sandbox until a pom changes. The eval README lists what a host needs once: the images, the config keys, the cache fill.
- Open: a project that pins its Maven wrapper's `.zip` checksum cannot build in the box or the gate image (no `unzip`).

### Added, the eval rerun and its scoreboard

- `examples/acme-shop/eval/run.sh` reruns the eval goals E1 to E5 offline, a fresh sandbox per goal, and
  `scoreboard.py` adds one row per goal to `docs/evals/scoreboard.md` from the journals: delivered, expected tier and
  human line met, fix rounds, dispatches, cost, wall. It exits 1 when a goal is worse than its last row there
  (delivered then and not now, expectation met then and not now, cost more than doubled). The eval set existed since
  0.7.0 and was last run on 2026-12-02; nothing compared two runs. The release recipe in `AGENTS.md` now names the
  rerun. Not run live yet: the board has no row until the first run with real agents. `specs/README.md` said `task` exits
  1 at E5's DECISION; it exits 2.

## [0.18.0] - 2026-12-30

More of the factory in code: the seats, parallel builders and the limits an unattended factory needs. With `max_agents`
above 1 the organizer builds a story's ready tasks side by side, up to three, each in its own box (v490, #332). The Board
meets in the factory on a seat's written question, through the new kit script `convene.py` (v480, #371), and a release
the Build manager decides reaches the task's rerun (v520, #597). With `organize.final` the factory finishes a story
without a session: it waits for the named checks, proves the change on the running app, has the whole story reviewed and
marks the story PR ready; the maintainer still merges (v510). An unattended host has limits: the story budget is checked
before every agent run, a day and a month limit cover the whole host, and one `specter:stop` label stops it (v500). The
control room opens on the stories (v470) and can be watched from any browser behind a GitHub sign-in (v530). The queue no
longer stops behind a story that waits on the maintainer, and gates still red after the Builder's fix round halt at once:
the Planner's deep round is kept for review blockers. A task the box's account cannot write stops before it costs
anything (#894), a builder's shell can no longer add or edit a CI workflow, and onboarding refuses a repository whose CI
could leak to a factory branch. Specter's own gates now run on every pull request into `main`. Proven live so far: the Board
(`docs/evals/2026-12-28-v480-board-proof.md`). Not yet proven by a live run: parallel builders and the Build manager's
release on the pilot repository, the queue change and the fix-round change (selftests only). No config key was removed
and every new key is optional. Two keys a 0.17.0 config may already hold act differently: `max_agents` above 1 now
builds tasks at once (before, only `plan` read it), and at `organize.story_usd` a story waits and goes on by itself
instead of being held at the Board. The orchestrator is not installed into projects; an
upgrade brings the new kit (`kit/docs/upgrading.md`, 0.18.0).

### Changed, the box image's base is pinned by digest

- `orchestrator/container/Dockerfile` takes `eclipse-temurin:21.0.13_9-jdk-noble` by its digest, as `gate.Dockerfile` and the
  gate images already do, so two builds of `specter-box:0.2` start from the same base. The tag stays `0.2`: an image already
  built keeps running, and the pin takes effect at the next `docker build` of the box.

### Changed, the config file is read by its own module

- `load_config` and its runner checks moved from `orchestrator/core.py` to `orchestrator/config.py`, split into one function per
  group of keys (runners, limits, runtime, boxes) and written as plain `if` checks. `core.py` goes from 400 to 299 lines and
  no longer imports four of its own importers inside a function. Same keys, defaults, ranges and messages; `die` and
  `warn_unknown` stay in `core.py`, where the platform and spend checks already reach them.
- With two bad keys in one file, the one reported first can differ: the limits (`timeout_s`, `max_dispatches`, `max_agents`,
  `preflight`) are now checked before the runtime and box keys.
- Docs and specs that cite `orchestrator/core.py#load_config` now cite `orchestrator/config.py#load_config`; the task-run
  diagram and the task-flow page are regenerated.

### Added, the gates run on every pull request into main

- `.github/workflows/gates.yml` runs `sh tests/gates.sh --docker` on a pull request into `main`: a read-only token, no secrets,
  the checkout action pinned by commit. Until now only the local pre-push hook ran the gates, and `--no-verify` skipped it.
- `.specs/steering/autonomy.md` and `docs/guardrails.md` no longer say `main` has no branch protection and no CI: the two
  `main` rulesets and this check are listed, with the limit that an admin can bypass them.

### Fixed, the spec lint reads a table row one way

- `spec_lint.py` split a table row with three hand-written copies of the split; the drift table's copy left a NUL character in
  the id, severity and date cells of a row with an escaped pipe (`\|`), and unescaped only the Drift text. All three now call
  `gates.split_row`, the reader `gates.py`, `tiers.py`, `ready.py` and `pr_body.py` already share, so an escaped pipe is a pipe
  in every cell.

### Fixed, four small findings of the code review

- A gate sidecar whose teardown left something behind raised its `left over ...` error over the error the gate run itself had
  raised, so a halt reached the caller as a `RuntimeError`. The run's own error now wins and the leftovers go to stderr; with
  no error in flight the leftovers are still the error.
- G1 parses a file with a bash shebang with `bash -n` (`orchestrator/remote/*.sh`, `tests/live/remote/run.sh`); `sh -n`
  cannot read bash syntax.
- The `--docker` gate images (`python:3.12`, and `python:3.8` for G3 alone) are pinned by digest.
- `orchestrator/README.md` says the orchestrator needs Python 3.9 or newer.

### Removed, nine imports nothing used

- Unused imports in `board_home.py`, `gatebox.py`, `operations.py`, `proof.py`, `task_loop.py` and four test files. No behaviour
  changes. The names `task.py` imports for the selftest to read stay: they are re-exports, and its comment says so.

### Changed, orchestrator files no longer have a 400-line cap

- `orchestrator/*.py` is off the `hygiene` budgets in `.specs/spec-kit.json` (maintainer's call). Five modules sat at 384 to 400
  lines, and the cap was met by making code denser: control flow as `x or die(...)` expressions, test classes moved to another
  file "for the line budget", a 3-line fix that needed two unrelated lines removed to fit. A file's size is now a review
  question. The 80-line function budget and the 160-character line ratchet still apply to these files, and nothing changes
  for the kit scripts or the shell files.

### Added, G6 fails when a test file is run by no section

- A `*_test.py` runs only because a selftest section names it, or a test that one names imports it. A new test file that nobody
  named ran nowhere and every gate stayed green. The orchestrator's lint section now fails and prints the file's name. All 55 test
  files of today are named; this changes nothing for them.

### Changed, red gates no longer get the deep fix round

- Gates still red after the Builder's fix round now halt as `gates` at once. The Planner's deep round is kept for review
  blockers (and a red spec check, whose proposal is the maintainer's fix). In the run journals, all 7 deep rounds that started
  from red gates ended red; both that started from review blockers went green.

### Fixed, a spec lint that hangs no longer holds a run

- The preflight runs the project's own `spec_lint.py` from HEAD on the host. It was the one child process there with no time
  limit, so a lint that never answered held the run, and the lock it had taken, until someone killed it. It now gets 120 seconds
  (it answers in under one), and a run that hits the limit stops with `spec_lint: no answer in 120 s`, as any other lint failure does.

### Changed, the queue no longer stops behind a story that waits on you

- A picked story that only the maintainer can move (spec approval, a decision task, the story PR's review, a closed spec PR) no
  longer keeps every later pick queued. Its organizer pass ends with a last line `next-pick: --past <issues>`, and the driver
  (`tests/live/factory/line.py`) starts the organizer again with `--past`: that pass carries the next pick. Up next shows a
  passed-by story as `waiting`. After each merge the driver reads the waiting stories again, so an approval is picked up.
  That costs one more organizer start per waiting story after each merge (its preflight and pick reads, no agent).
- Run by hand without the driver, `organize.py` behaves as before, plus that last line.
- Mind the order of dependent stories: a later story is now specified and built from the default branch while an earlier one
  still waits for its merge, so it does not see the earlier story's code. Pick a story that builds on another after that one merged.

### Added, onboarding refuses a repo whose CI could leak to a factory branch

- `onboard.py` reads the repo's Actions settings before it creates anything. It passes when Actions are off, or when a CI run of
  a pushed `orch/*` branch gets a read-only token and no secret: the workflow token is read-only, Actions may not approve pull
  requests, Actions can read no repository or organization secret, and an environment that holds secrets names its branches one
  by one. Otherwise it stops with one `FAIL actions` line that names each setting to change. CI keeps working as a check.
- Not refused, only pointed at with a `look actions` line: a workflow that gives its own job a write or id-token permission.
  Check that none runs on `orch/*` pushes or on pull requests.
- A repo onboarded before this is not re-checked until `onboard.py` runs on it again.

### Fixed, a builder's shell cannot add or edit a CI workflow

- `.github/workflows/*` and `.github/actions/*` are guarded paths. The box already refused its Write and Edit tools there, but a
  file made or changed with a shell command went unseen, and the pushed task branch carried it. The trust check now stops the task
  before the push. A task that names such a file now shows as a by-hand task on the spec PR, and a spec whose tasks are all of
  that kind stops at the spec step.
- Not covered: a workflow the repository already has that runs on every push still runs the branch's own build files and tests.
  The onboarding check above makes sure such a run holds no secret and no write token.

### Fixed, a task the box's account cannot write stops before it costs anything (#894)

- `box_refuses` in the factory config lists the globs this account's box refuses to write (a managed rule that asks before `*.sh`
  edits, for example). A task whose Touches name one is called a by-hand task on the spec PR and by `plan`, and its run halts
  `box-path` before any agent starts. Empty by default. A CI workflow file, which every box refuses, gets the same line; a spec
  whose tasks all touch such files now stops at the spec step with no spec PR, where before each task halted in its run.
- A write the box refuses inside the task, at a path no glob lists yet, is filed as the box's refusal and not as a spec question.
  The message names the file and says to add a glob to `box_refuses`. Before, it went up the ladder as a decision about the spec.

### Added, the control room from any browser (v530)

- `orchestrator/remote/`: one env file and two scripts give the control room a web address, behind a GitHub sign-in for the logins you
  name and to look at only. `web.sh` runs on a web server, `factory.sh` on the factory host, which opens no port. Off until you set it up:
  `docs/run-the-factory.md`, "Watch from any browser". Linux hosts with systemd and Docker.
- `serve --repo owner/name` shows one repository only. Several addresses run side by side, each with its own logins.

### Fixed, the final step no longer blames the code too soon (v510, #942, #943)

- A proof's check that fails at the story's tip goes back to its author once, with its output, before a fix task is added: the check may be
  wrong and not the story. A replaced check is named in the proof, and the final review decides whether the first failure was real.
- A GitHub check that was skipped, cancelled or never started (no Actions budget left) is waited for like a missing one. Past
  `organize.final.checks_wait_min` the PR stays a draft with one message. No agent is started for it.

### Added, the build manager's seat (v520, #597)

- A release the build manager decides on a halted task now reaches the task's rerun. The record is kept as `release-call.md`,
  its sha256 goes in the reset row, and the next run checks both before the builder, fix, pass-list and inspector agents get it.
  It settles only the two-way door it names and cannot lower the bar. Another seat's release still lets the rerun start fresh.
- A task PR the order gate holds (a conflict or a red merge onto the current tip) names the build manager's rung, and the story's
  hold list shows it.
- The story's retro input lists the tasks that needed the Planner's fix round, as under-specified.
- The build manager's card, the roster, `parallel.md`, `next-task.md` and `escalate.md` say what runs in code and what a session
  still does by hand. The card's shell-blocks line is the coordinator's reading of the seat's bar, open to the maintainer's correction.
- Waits for the first live batch on the pilot repository: whether order-gate holds come often enough for the gate to retry by itself,
  whether the shared Maven volume or the memory cut costs fix rounds, and whether the under-specified list argues for a tier per task.

### Fixed, the App token can read checks (v510)

- `app-token.sh <app-id> <installation-id> <key-item> <repo-name> checks` also asks for Checks: read, which `organize.final.checks` needs.
  Without the last argument the token is as before.

### Added, parallel builders (v490, #332)

- With `max_agents` above 1 the organizer runs a story's ready tasks at once when their design Touches do not overlap, up to
  three, as many as the Docker VM's memory holds. Each runs on its own copy of the sandbox at the integration tip; the loop
  waits for all of them before it acts. At `max_agents: 1`, the default, tasks still run one at a time.
- `· after: none` on a task line says it needs no earlier task, so it is ready at once. A task whose PR merged counts as done
  before its line is ticked.
- **Changed:** above one agent a task PR carries no tick; the organizer ticks the merged tasks in one commit when the story closes.
- Before the bar, a task PR built on an older integration tip has its merge onto the current tip gated in the gate container;
  a conflict or a red gate labels that PR with one comment, and once a maintainer closes it, deletes its branch and removes the
  label, the task reruns on the new tip.
- Toolchain installs take a lock, one at a time, and story-end cleanup also removes the copies a failed task kept.

### Fixed, a review note that quotes a pattern (#931)

- A note such as "searched for `foo|bar` (advisory above)" no longer counts as a verdict row, which stopped a task after a clean review.
  A row outside the table still stops it, and the message now names the line, so the reviewer's second try can put it right.

### Added, the final step without a session (v510)

- With `organize.final` the factory finishes a story by itself: it waits for the named GitHub checks, proves the change on the running app
  before and after, has the whole story reviewed by another model than the builder's, marks the story PR ready and posts one
  comment on the card. The maintainer still merges. Without the key it stops at the filled draft, as before.
- A finding becomes a fix task on the story, at most two; then the PR stays a draft and the comment says why. A commit after ready makes
  the PR a draft again and starts the step over.
- The proof command is the host's own (`organize.final.proof`); it gets no GitHub and no Claude token.

### Added, limits for an unattended factory (v500)

- The story budget is checked before every agent run, not only between tasks, so it is passed by at most one run. A run that
  reported no cost counts at its `--max-budget-usd`.
- `organize.day_usd` and `organize.month_usd` limit the whole host. `specter:more-budget`, added by a maintainer, gives one story
  `organize.more_usd` more.
- **Changed:** at a limit the story waits (exit 3, one comment on its issue) and goes on by itself; it is no longer held at the Board.
- A used-up Claude allowance pauses the host for 30, 60, then 120 minutes instead of failing a story.
- `organize.pick_label` names the label a factory picks by; an issue with two pick labels is skipped.
- `organize.control_issue` and `orchestrator/control.py`: `specter:stop` on one issue ends the running agent and keeps the factory
  stopped until a maintainer removes it; a status comment there shows that it is alive and what it spent.

### Changed, the Board's seat on paper (v480 task 4, #371)

- The roster, the Board card, the escalate playbook, the org chart, the ladder, the roadmap and the orchestrator README
  say where the Board meets: on a manager seat's `board` call with a written question in a factory task run, and
  through `convene.py` in a session (the playbook's step 4 now runs it). They also say that the next run gets the call
  and sends its own halt to the maintainer, and that a task's `decision` halt starts at the build manager. Other
  Board-rung holds wait for a person; retros as before.

### Added, the Board in the factory (v480 tasks 2 and 3, #371)

- A seat that calls `board` with a `## Question for the Board` convenes the five lenses through `convene.py`, outside
  `max_dispatches`, once per task until a maintainer reset. A split, a maintainer vote or a hand-off goes to the
  maintainer with the ranked options; a lens or count failure holds at the Board and says why. Every meeting shows its
  USD (or `unknown`) and seconds.
- A counted call is released like a seat's release, on the plan issue under the `board` marker. The record is kept as
  `board-call.md`, with its sha256 in the reset row. The next run checks the digest before any dispatch (a mismatch is
  a tripwire) and gives the call to the builder, planner-fix, pass-list and inspector prompts. The call cannot lower the
  bar. A halt after it goes to the maintainer, with no seat and no Board.
- A task's `decision` halt that a seat can act on (not environment, impossible task or a factory defect) now starts at
  the build manager, which releases it, convenes the Board or sends it up. Story holds keep their rung.
- `convene.py call` cuts the record at a word with `...`, and a `maintainer` vote needs at least one listed reason.

### Added, `convene.py`: the Board's tool (v480 task 1, #371)

- `convene.py brief` writes one brief per lens (planner, build, inspection, operations, maintainer) from a question file
  with 2 or 3 options and the Board card's new Lenses table. `convene.py call` reads the five answers strictly and
  counts them: 4 of 5 for one option is the call, with the dissent written down; anything less, or one lens naming a
  goal change or a reserved item, prints the escalation to the maintainer with the options ranked by votes.

### Changed, the control room opens on the stories (v470, #908)

- `/` lists the stories: Waiting on you, Working now, Finished today. Each shows five stations (Spec, Your OK, Build, Final
  checks, Your merge) with their time and cost, and its spend against the cap.
- `/?story=<issue>&repo=<owner/name>` opens one story: its stations, and its tasks with their steps as bars on their own clock.
- `/?run=<id>` keeps the floor, the trace and the replay, now opened from its task, with a link back to its story. The rail is
  gone: Up next, the runs without a story and the older stories are folds under the stories.
- `board --refresh-prs` also keeps whether, and when, a story's spec PR and story PR merged: at most one more read-only call.

### Fixed, evidence images in a private repo

- `handover.py --shots` links each image through `github.com/<repo>/blob/evidence/...?raw=true`, so it also shows in a
  private repo's PR, to readers who are signed in and have access. The raw.githubusercontent.com links it wrote before don't.

### Fixed, the control room's counts and layout (#899, #900)

- A spec to approve and a story to merge count as waiting; today's cost includes the organizer's agents; the cache command
  no longer shows as a run with the Inspector at work; "No runs yet" needs no run and no story.
- A story's journals still count when more than 50 task runs are newer.
- A long state line wraps, and the lists' headings have their spacing back.

### Added, `follow-up --pr` and the v270 proof (v270 task 5, #650)

- `inspection.py follow-up --pr N,N` reads only the named PRs, for a story whose task PRs went straight to the default
  branch, with no integration branch. A named PR that is not merged into the branch exits 2.
- `docs/evals/2026-12-28-v270-inspection-proof.md`: the tool on its own story's PRs. Depth, scoped re-reviews, the
  gates line and the follow-up issue (#902) came from the tool on every PR reviewed after it landed; #762, built before
  it, was done by hand. Five hand steps remain, each named.
- The Inspection manager's card and the roster name the tool's outputs once, in the card's Inputs and outputs.

### Fixed, the docs said closing an escalation releases its hold (#893)

- Only a listed maintainer removing `specter:escalated` releases a hold; a closed escalation issue or PR still holds its
  task. `docs/factory-config.md` (`platform.maintainers`) and the v090 design's resume row 2 now say so, and the halt
  reason says "even when closed". The code is unchanged: the Board's call, 5 votes to 0.

### Fixed, `guards.py` hung on a stop (#907)

- A TERM, Ctrl-C or HUP the kernel handed to one of `guards.py`'s worker threads went unseen: Python runs the handler
  in the main thread only, and that thread sat in an untimed wait on the results, so the runs and the script stayed
  alive. With `GUARDS_JOBS` above 1 it hung about one stop in a hundred under load, and once held a gate run for 9
  minutes. The main thread now waits in 0.1 s steps, so the stop lands within 0.1 s.

### Fixed, the 0.17.0 follow-ups (#901)

- A task PR whose body check runs past its 60 s now says so; before, its journal line and the draft's "Not ready" reason
  quoted the check's command line, local paths included. `follow_up.py` already did this.
- The selftest's over-long review case (o16g) checks that the PR body is cut after a whole Review row, not after any `|`.
- The runbook says that on Linux only the gates have run: no task run has yet read its secrets from the key files or a
  systemd credential.
- Specter's release recipe puts the release text last in the release PR's body, below the empty fill pair of
  `pr_body.py skeleton`, so `main_bar.py` fills its Gates and Review block above it.

## [0.17.0] - 2026-12-28

The factory on more repositories. It runs on a repository whose default branch is not `main` (#839), and its host may be
Linux with plain Docker as well as a Mac: the runbook gives the Linux path, an SSH tunnel to the control room and a
systemd timer for the chores (#892; proven by a gate run on bare Linux, no task run there yet). A Maven or npm project's
gates read its own dependency cache offline, so a missing dependency fails a gate in seconds instead of hanging on the
network (#861). In the container runtime, a task that names one of the project's gate scripts or toolchain pins is now
built, and its draft PR waits for the maintainer's review; a script a Gates row runs stays a hard stop (#888). The gates
of record are faster: a docs-only change clears them in 12 s instead of 101 s, and `main_bar.py` runs the bar into the
default branch in one command (#656). A story's close files one follow-up issue from its merged task PRs, and
`inspection.py` gives a review its depth and brief from the risk label (v270). `plan` prints the first batch of tasks
that could run at once, and shared state is safe for parallel task lines (#332). The control room's Waiting on you lists
the PRs that really wait for you (#845, #852). One limit stays: on an account whose managed settings ask before an agent
edits a `.sh` file, the box can't write one, so such a task still lands by hand (#894). The orchestrator is not
installed into projects; an upgrade brings the new kit (`kit/docs/upgrading.md`, 0.17.0), which also lists the steps for
a project the factory runs on in the container runtime.

### Changed, one follow-up issue per story in the factory (v270 task 4, #650)

- At story close, after the tip is gated, the organizer files the story's one follow-up issue (`specter:follow-up`) from the
  merged task PRs' advisories and the requirements' Out of scope, with the orchestrator's own `inspection.py follow-up`.
  Section 6 of the story PR names it. A rerun edits one bot comment on it, never the issue. A failure is a line in section 6
  with the command to run by hand, never a hold.
- Task runs no longer file a follow-up issue per PR or post its link comment: advisories stay in the PR's Review table.
  Follow-up issues filed before this change stay as they are.
- The Inspection manager's card, the roster, `review-loop.md` and `final-pr.md` say what the seat does in code and in the tool.
- The factory's review patch and re-review fix patch are written with `--text --no-color`: a `-diff` attribute in the
  change no longer hides its code from the Inspector (#883).

### Added, the factory on a Linux host (#892)

- `orchestrator/app-token.sh` reads the GitHub App's key from `SPECTER_APP_KEY_FILE` (a PEM file), then a systemd
  credential (`$CREDENTIALS_DIRECTORY/<key item>`), then, on macOS only, the Keychain as before. The key file must be a
  regular file, the caller's, with no group or other permission and no ACL, and not a symlink (a credential: not a
  symlink, its mode left to systemd); else it exits 2 and names why. An existing
  `token_cmd` keeps working: its third argument is now the key's item name in any of these stores.
- `token_cmd` gets those two variables in its environment, and nothing else beyond the child allow-list.
- With no Docker answering, the run's preflight and `tests/gates.sh --docker` name `sudo systemctl start docker` off macOS,
  `colima start factory` on it.
- The run docs give the Linux path beside the macOS one: Docker as a system service, the Claude token and the App key in
  600 files (or systemd credentials), a systemd timer for the chores, and an SSH tunnel to a remote host's control room.

### Added, `inspection.py follow-up`: a story's follow-up issue assembled from its merged PRs (v270 task 2, #650)

- `inspection.py follow-up --repo R --integration BRANCH --feature F --requirements FILE [--json]` reads the PRs merged
  into the story's integration branch (one REST list, so an App token works), takes each review's open advisories once,
  tagged with their PR, and adds the requirements' Out of scope. It prints the issue's title and body; `track.py file`
  files it. Nothing to file prints `follow-up: none`. Every `<` outside a code span is written `&lt;`, so no raw HTML
  in a review's text can hide the items after it in the rendered issue.

### Changed, the factory builds a gate script or toolchain pin its task names, then waits for review (#888, #882)

- In the container runtime, a task that names one of the gate-runner and toolchain paths (`scripts/`, `mvnw`, `.mvn/`,
  `.sdkmanrc`, `.nvmrc`) in its Touches or its own `tasks.md` line now gets built. Before, the builder changed nothing and
  stopped with a decision. The run goes through the gates and the review as usual, then ends on a draft task PR that keeps
  its ready text and waits for the maintainer (`maintainer-review`, the maintainer rung, never a seat). Its reason says the
  gates ran the task's own copy of those paths, so the review starts with their diff. The maintainer marks it ready and
  merges it, or closes it.
- Hard stops stay as they were for the paths a run is judged by: the profile, steering, the kit, agent files, the
  orchestrator, specs' requirements and tasks, any script whose name or folder a Gates row's word ends in (whatever form
  the row runs it in), the ratchet and the pass list. An unnamed edit
  is still a tripwire, and host runtime holds nothing.
- `plan`, the spec PR and the card guard say which tasks are held for review and which are by-hand. A path inside a
  backticked command (`` `bash -n scripts/load.sh` ``) now counts as named when it is held (#882).

### Fixed, a red cache fill keeps its output (#885)

- `specter_run.py cache` removed its work folder on every exit, so a red proof, or a fill that did not finish, left only
  its `rc`. The failing step's `fill.out` or `proof.out` now moves to the run's folder (`~/.specter-run/runs/<run>/`), and
  the line that reports the failure prints that path. A green fill still leaves nothing behind.

### Added, `inspection.py`: a review's depth and brief from the label (v270 task 1, #650)

- `inspection.py brief` labels a range with the kit's own tier code and prints `depth: deep, adversarial` or `depth:
  standard`, with the files that set it. It writes `review.patch` and `brief.md` (the Inspector prompt, filled). With
  `--since PREV --prev FILE`, a re-review gets `fix.patch` and the old review's open blockers to close. `brief.md`
  ends with the Review block to fill (`- reviewed at:` and an `rc PENDING` gates line; `--who` names who gates).
- `inspection.py gates-line` sets the review's gates line to `rc 0` or `rc 1` from the gate file, only at the same sha.
- The Inspector card and the review prompt ask for three parts: blockers, advisories and notes.

### Changed, gates read a project's own dependency cache offline (#861)

- **Upgrade step (breaking for Maven projects under `runtime: container`):** the gate no longer mounts the fixed
  `specter-acme-m2` volume for a project with a `pom.xml`. Before the first run after upgrading, set `"gate_cache":
  "specter-<repo>-cache"` in the config, rebuild `specter-toolchain:0.2` (`orchestrator/container/gate.Dockerfile`), and run
  `cd <src> && python3 <specter>/orchestrator/specter_run.py --config <run>/config.json cache` from the default branch. Without
  the key, a run whose Gates rows run `mvn`, `mvnw` or `npm` halts `infra` at its start, naming the key.
- **Upgrade step (any project under `runtime: container` with a root `.nvmrc`):** the file must hold one exact version
  (`22.22.1` or `v22.22.1`). A range or alias (`22`, `lts/*`) halts every run at its start, and `.nvmrc` is now guarded, so
  only a maintainer's commit fixes it.
- `gate_cache` names the project's cache volume (`m2/` and `npm/`). Every gate mounts it read-only, copies it into HOME, and,
  without `gate_docker`, runs with `npm_config_offline=true` and `MAVEN_ARGS=--offline`, so a missing dependency fails in
  seconds with a line the run quotes (`gate cache miss`, an `infra` hold) instead of hanging on a dead network.
- `specter_run.py cache [--ref <sha>]` fills it: the default branch's tip (or the commit named), through the gate's own
  `docker run` with the network on, then a second, offline run of the same rows proves the cache before the host stamp
  (`~/.specter-run/caches/<volume>.json`) is written. It refuses while a container mounts the volume, or when the volume is stamped for another repository. With `gate_docker` the
  proof and the gates have network, so the cache only speeds them up: the fill says so and the stamp records
  `"offline": false`. No task-run path reaches the fill or its networked argv (`fill_reach_test.py`). A run halts `infra` when
  the volume or its stamp is missing or the stamp is another repository's (root commit), and journals `dep_cache` with
  `stale` when a lock file changed since.
- Gates and the fill set `MAVEN_OPTS` and `JAVA_TOOL_OPTIONS` to `-Duser.home=<HOME>`, so Maven's local repository is the
  gate's own under any uid, even when a row sets its own `MAVEN_OPTS` (under uid 1000 the JVM took the images' `/home/agent`
  from passwd). A failed cache copy (a refill swapping it) holds the run `infra` instead of reddening the round, and the fill
  refuses a shallow checkout.
- A root `.nvmrc` with one exact version gives the gate that Node, installed once into `specter-node`, checked against the
  release's SHASUMS256. `mvnw`, `.mvn/` and `.nvmrc` are guarded paths.
- `examples/acme-shop/eval/sandbox.sh --container` leaves the Maven rows as `./mvnw ...`; the gate adds `--offline`.

### Changed, shared state safe for parallel task lines (v090 task 15, #332)

- In the container runtime one task's gate container runs at a time on the host: a run waits for
  `~/.specter-run/locks/gates.lock`, journals `gate_wait`, and its `timeout_s` counts from when the lock is held. STOP is read
  before the wait and again once the lock is held. The story tip's gate run joins the lock in v090 task 16.
- The feature's plan comment is written under its own lock from read to write, so two runs of one feature keep both rows,
  and a `- batch:` line survives a row write. A task now writes two plan rows (claimed, in review), not three (#656 P6).
- `gaterun.verdict` reads a finished gate run in one place, and `task --batch <id>` records the batch on `task_start`.

### Added, `passlist_model`: the pass list's own model, for a trial (#656)

- An optional run-config key. Set, the pass list runs on the inspector's command with its `--model` swapped, and a
  command with no `--model` halts as a decision before the dispatch. Reviews keep `runners.inspector`. Unset, nothing
  changes. The pass list cost $0.05 to $0.40 a task on the deep model; a five-task trial on the standard model is kept
  only if rework does not rise from its baseline of 0 fix rounds in 5 tasks.

### Changed, a version-only dependency bump gets a standard review (#656)

- A pom.xml diff that changes nothing but the `<version>` of dependencies already there no longer makes the review deep.
  The label, its Human column and the Risk tier block stay as `tiers.py` gave them, and one line says why the review is
  lighter. A new dependency, a BOM import, a plugin, the parent, the project's own version, a property, a scope, a repository or a
  comment change still reviews deep, and so does any other file that asks for deep. On the factory's first real project
  a deep review cost $1.08 to $1.37 a task, and a standard one on the same model about $0.20.
- A `|` inside a code span of a review row no longer splits the cell, so it no longer costs a reformat dispatch, which
  one review in five spent. The PR's table carries it escaped.

### Added, `plan` prints the first batch of tasks that may run at once (#332)

- Run config `max_agents` (1 to 3, default 1). `plan` prints `batch: <tasks> (max_agents N; worst case M dispatches)`:
  ready tasks in number order whose Touches paths do not overlap (a folder or glob covers files not yet written; a bare
  name can be anywhere) and whose checkbox lines are not adjacent, because each task PR ticks its own line and git
  conflicts on adjacent lines. A task with no Touches, or with a Touches item that names no path, runs alone. Nothing
  runs a batch yet: this is v090 task 14, the offline formation rule.

### Added, the bar into the default branch in one command (#656)

- `main_bar.py PR --repo R --review FILE` runs the bar for a PR into the default branch. When the base has moved, it
  merges the base into the PR (a clean two-parent merge, pushed as a fast-forward, never a rebase). It gates that merge,
  fills and checks the body, and runs provenance, which carries the review across a clean merge and refuses a hand edit
  or a resolved conflict. It prints the merge line only while the base tip is still in the gated head, so a merge made
  right away lands the gated tree (the line pins the head, not the base); when the base moves during a round, it merges
  and gates again (`--rounds`, default 3). Before, every move of the base cost a rebase, a full gate run and a new review.

### Changed, a sharded G3 runs each section once (#656)

- Each G3 child added the sections its own sections need, so a needed one ran in every child that held a needer: 12
  sections ran in two or three children, 90 runs for 72 ids. `tests/shard.sh` takes the needer:needed pairs and puts
  a section and all it needs on one child. In the gate image with 3 shards: 72 runs, and G3 alone 57 s to 49 s on a
  busy VM.

### Fixed, the v290 review follow-ups and ignored files under a seat (#711, #859)

- `spec_lint.py` refuses a `cite_docs` or `cite_ignore_globs` that is not a list (exit 1, naming the key). A string was
  read a character at a time, so its `*` made every file a checked doc. The reference says that a column-0 `NAME =`
  inside a triple-quoted string counts as a definition.
- On the host runtime, an inspector, seat or reformat dispatch that creates or removes an ignored path in the task
  worktree (a new `__pycache__/`) now halts as a tripwire, as a write to a tracked path does. Git lists an ignored folder
  once, so a file added inside one that already exists is still not seen.

### Changed, a docs-only change skips the big suites (#656)

- With `gates_docs_rows` in `spec-kit.json` (specter's: G1 and G4), `gates.py --scope REF` runs only those rows when no
  changed path needs another row, and every row otherwise: a mix, an unclaimed path or a rules change runs them all. In
  `--head` mode a row counts as a docs row only when both the invoking checkout and the head list it, so a head cannot
  widen its own list. A specter docs head clears its gates in seconds instead of about 100 s. G3 now also claims every spec folder
  and the `.specs/kit` link, which it reads.
- A `--head --base B --scope B` run now writes the green marker when it ran every row or the docs rows, so the pre-push
  hook skips that tree. This replaces v265's "a scoped run never writes the marker" for those two cases; a run
  scoped per row, or at a ref other than its base, still writes none.
- `provenance.py` without `--scoped` (a PR into the default branch) takes a scoped block only when the base's
  `gates_docs_rows` holds every row the diff needs, computed from the base's table and spec-kit.json; any doubt needs
  every row, as before.

### Changed, one section helper for both selftests (#656)

- `tests/sect.sh` holds `sect`, `sect_end` and the checks of the section list that the two selftests each had a copy of.
  Both selftests use it, with no copy of their own, and an unknown `ORCH_SELFTEST_ONLY` id now exits 2 (bad input), as
  `SELFTEST_ONLY` does. The four section files at their 400-line budget split at a section boundary, with ids and run order unchanged.

### Changed, the slow G6 sections run as parts of 15 s or less (#656)

- G6's shards waited on one section: o4 ran 60 to 70 s alone while the rest of the lane was done. o4, o5, o6, o17 and o31
  now run as 18 parts (o4 to o4e, o5 to o5e, o6 and o6b, o17, o17e, o17j and o17t, o31 and o31l), each 5 to 16 s when run
  alone, with the same checks. Each part sets up its own fixtures, so any shard can run it on its own.
- A killed box's stop wait is `SPECTER_BOX_GONE_S` (default 5 s, as before); the selftest's lingering-box cases set 0.5,
  which takes 9 s off o6. The parsing it shares with `SPECTER_RETRY_WAIT_S` lives in `orchestrator/knobs.py`.

### Changed, the gates of record wait less on code changes (#656)

- `guards.py` runs up to `GUARDS_JOBS` guards at once, each in a scratch copy of its own. The default stays 1: set it
  higher only when no guards command shares state outside the copy (a port, a lock, a database). Every case still runs
  once with nothing removed first, and a case that is red that way kills its mutated runs. A stop kills every run and
  removes the copies. Specter's G6 sets it to the CPUs and runs the guards beside the orchestrator selftest.
- `gates.py` starts the `gates_parallel` lanes first and runs the other rows beside them, in table order. A red row
  outside the lanes still fails the run in seconds: it stops the lanes still going, which read `not run`. So a lane may
  share no writable path with any row now, not only with the other lanes.

### Fixed, the v280 review follow-ups (#701)

- A story seat deciding a tip hold (a timeout, an output cap, an exit 2) saw only the reason line: its box cannot read the
  gate output the reason names. The seat's brief now quotes that output under Evidence, or says the file is empty.
- The spec cause read the last `GATE FAILED` line of the gate output. An output line with no last newline swallows
  gates.py's own line, so a forged one could turn a red test into "edit the spec" advice and skip the repeat-round halt.
  The red gate now comes from the rows of the Gates block gates.py prints last, not from its scope line or a passing
  row's quoted output.
- A review table row marked `Non-blocker` counted as a blocker, so its clean reformat halted `review-shape`.
- `organize.py` and `prepare.py` spelled out the follow-up and stop labels; each now comes from its one constant.
- G6 o31q runs a story seat end to end: a spec hold asks the operations-manager seat on the spec station's box, its
  release is posted, and a rerun goes to the Board with no second dispatch.

### Fixed, a quiet live run stays inside its trace (#857)

- The served control room fetches its page again once a live run's time passes the span the trace was drawn with, so the
  trace rescales while the journal is quiet, instead of the running bar growing past its right edge.

### Fixed, the journal and the holds comment say where a hold sits (#701)

- A story hold's `organize_held` journal line gave the kind's own rung (say, build manager) even when the story seat sent
  the hold to the Board. It is now written after the seat's route and names the rung the hold's comment went to.
- The "Tasks held" comment on a story could read "task 1: no escalated item found (rung unknown)" for a task that had
  escalated seconds before: it looked the issue up with a GitHub list read, which in the v280 live run found nothing ten
  seconds after the issue was made. A task's post now journals the issue it made and its rung (`escalation_posted`), and
  the comment reads that line for a task held in the same pass.

### Fixed, a live run's trace keeps to the page's own clock (#853)

- The page carries its render time (`data-now`), and its script counts from there. A page rendered at a fixed clock (the
  demo `look_check` pins) or opened long after it was written no longer stretches a live run past its box.

### Fixed, a live run reads live when TZ differs from the system zone (#825)

- `ps` printed a run's start time in the system zone, and the control room parsed it in the process's `TZ`. So on a
  host whose `TZ` differs from its system zone, a run with no recorded start time (an organizer journal, an older run)
  read as not live, and seven control room tests failed under `TZ=UTC` on a Mac. `resume.proc_start` now runs `ps` in
  UTC (`TZ=UTC0`) and `board_proc.alive` parses it as UTC, so the start a run records and every later read agree
  whatever each process's `TZ`.
- Upgrade edge: on a host whose system zone is not UTC, a run still alive across this upgrade recorded its start in the
  system zone, so the board shows it as gone until it ends; resume stays covered by the task or sandbox lock.
- `control_room_view_test.py`'s outside-home case skips, with its reason, when `TMPDIR` is under a home folder: the page
  reads such a path as `~` by design, so the case's premise cannot hold there.

### Fixed, `organize.py --survey` and `--dry-run` run without the agents' token (#835)

- A runtime-container config made every `organize.py` pass ask for `CLAUDE_CODE_OAUTH_TOKEN`, so an operator who only
  wanted the board's Up next (`--survey`), or a dry run, had to put the agents' token in the environment. Neither
  dispatches an agent, so both now load the config without it; every other pass and every task run still refuse a
  container config with no token.

### Fixed, Waiting on you no longer lists old PRs from early run journals (#852)

- A run's own PR shows from its journal for 7 days after it opened. An older one shows only while a refreshed list
  (`board --refresh-prs`) holds it, so journals of a deleted or sandbox repository no longer fill the pane.

### Fixed, Waiting on you lists the PRs that really wait for you, and says how old the list is (#845)

- A PR the factory delivered at a human tier (`spot` or `required`) shows from its run's journal straight away.
- `specter_run.py board --refresh-prs` fetches, read-only, the open PRs of the config's repository that wait for a human:
  a factory PR whose Risk tier asks for one, a story PR, and a hand PR into a story's integration branch. Each repository
  keeps its own list in `~/.specter-run/prs.json`.
- The pane says how old the list is and how to refresh it, and greys a list over a day old. A newer refresh that no
  longer lists a run's PR (merged or closed) takes it off. The hand-made `prs.json` of before reads as a list of unknown
  age, greyed.

### Fixed, the theme button covers nothing on a phone, and the control room's time axis stays in its box (#834)

- On a page without a theme button of its own (the deck, task-flow, the org chart, factory.html, the operating model,
  the spec page) the picker added a fixed button at the top right. At 390 px it covered headings and the chapter links,
  and after a scroll it covered text. It now sits in a row of its own at the top of the page and scrolls away with it.
- A time label on the control room's axis was centred on its tick, so the last one could reach past the axis' right
  edge: at 390 px in 11 of 40 clock times. Each label now moves left by its own place on the axis (none at the start,
  all its width at the end), so it stays inside the axis at any width.
- look_check renders the board demo at a fixed clock that used to overflow, so its 390 px check no longer depends on the
  time of day, and it checks on every themed page that the button covers no text, link or image at 390 and 1280, at the
  top and after a scroll. `tests/theme_proof.py` runs the same check, the served control room included.

### Fixed, the factory runs on a repository whose default branch is not `main` (#839)

- The factory reads the default branch's name from the platform remote once per run (`git ls-remote --symref`), so a
  repository on `master` (or any other name) runs a story: the first task starts at that branch's tip, the draft story PR
  targets it, and a gate round's export names the task base `origin/<default branch>` with `origin/HEAD` pointing at it.
  A remote with no default branch (an empty repository) stops the first task with exit 2 and the cause, and opens no story PR.
- `guards.py` without `--base` diffs against `origin/HEAD` when that ref resolves, else `origin/main` as before.
- `specter-auto-merge.yml` runs for a PR into the default branch, whatever its name. A copy made before keeps working on a
  `main` repository; copy it again for another name.

## [0.16.0] - 2026-12-25

Watch the factory. The control room follows one task through the factory: a floor of twelve stations from the story's
pick to its close, who ran each, how long it took and what it cost, and under it a trace that puts every tool call of its
agents on the run's real time, live or replayed at `?run=<id>` (v380). Its rail opens with Up next, the organizer's own
pick order (v390). Every page specter ships has one dark/light theme picker, and the docs read as one path from the
README to a demo of the factory. Fixes: a task that must write a CI workflow stops before any spend (#830), a killed
run's containers no longer outlive its journal (#820), a brand-new repository installs as GO.md says (#541), a re-review
no longer asks about a blocker twice (#800), and a `Spec:` card's story PR passes the body check (#806). The orchestrator
is not installed into projects; an upgrade brings the new kit (`kit/docs/upgrading.md`, 0.16.0).

### Changed, the docs read as one path, from the README to a demo of the factory (#831, #840)

- The README gives one reading order (kit users stop after step 3), and GO.md, PHILOSOPHY.md, how-it-works,
  run-the-factory, the control room and the roadmap each end with the next stop. run-the-factory says how to create the
  factory's GitHub App, and opens the control room before the first run, with a picture of it.
- The overview has a run order for a demo (the kit live, then a past task replayed in the control room) and a deck slide
  of the control room. The glossary adds the roles and tells the Board, the control room and the project board apart.
- One set of words for a task's stages across the pictures and the docs; workflow.svg, which repeated two others, is gone;
  go-flow follows GO.md's steps; the style gallery's samples say what the kit does.

### Fixed, a task that must write a CI workflow stops before any dispatch, as the box guard (#830)

- The box's agent never writes under `.github/workflows/` (it asks for a grant a headless run never gets). A task whose
  design Touches name such a path now stops right after setup as `box-path`, at the maintainer, cause
  `impossible task`: "a human lands this file", for 0 USD. It used to dispatch the pass list and the Builder first.
- When a Builder still hits the refusal and asks a decision, the escalation is `box-path` too, read from the CLI's own
  denial list, not `decision` with cause `spec`; the brief quotes the Builder's question, and its next action says to land the drafted file by hand, settle
  the run and remove the `specter:escalated` label.
  The journal's `tools` line now names the file of each denied write.

### Added, one dark/light theme picker on every page specter ships (#829)

- The control room (served and static), the spec page, task-flow, the deck, the org chart, factory.html, the operating
  model and the style gallery carry one picker from `kit/scripts/specter_style.py` (`theme_script()`). With no choice a
  page follows the system setting; a click toggles light and dark, and the choice is saved under `specterTheme`, so it
  carries to the other pages opened the same way (the files share one store; the served control room keeps its own). The control room and the spec page hash it into their CSP, and the control room keeps it
  through its 2 s refresh. The operating model moved onto the shared colour tokens, so it has a light theme too.
- task-flow's tables scroll on a phone instead of widening the page by 58 px.
- `tests/look_check.py` checks every page carries the picker and, with a browser, that a click and a reload keep it;
  `tests/theme_proof.py` (by hand) walks every page in Chromium.

### Fixed, the control room's trace axis and outcome line (#836)

- A run under a few minutes showed each axis minute twice (`18:30 18:31 18:31`); ticks under a minute apart now show
  seconds.
- The outcome line under the floor (`failed · escalated`, `delivered · PR #66 pushed`) sat on the floor panels' bottom
  edge and was partly hidden; it now has its own row.

### Added, the control room shows what the factory picks next and why the other picks wait (#826)

- The rail opens with **Up next**: the story the organizer carries next, then each other picked story with a one-word
  reason (held, stopped, done, guarded, queued) and its pick time, as of the organizer's newest pass.
- The order is the organizer's own: `organize.py` decides each pick with one pure verdict (`pick_order.py`) and journals
  the result as `up_next` on every pass, at no extra GitHub call. The board reads journals only.
- `organize.py --survey` journals the pick order without carrying a story, for when the organizer is idle.
- Titles are escaped, and a title `scan_text.py` flags is marked, as on the project board.
- The style gallery's board page now shows the control room as it is: the floor, the trace with its playhead, and Up
  next, in place of the retired v240 constellation.

### Fixed, the v380 control room's review leftovers (#826)

- A URL path such as `/home/{id}` in a tool call no longer reads as `~`; only your own home, and a home with a path under
  it, fold. The work dir folds only where a path starts.
- A step whose agent stream is over the 32 MB read cap, or breaks, says so in its station; the rest of the run still
  draws, where a broken stream used to replace the whole run with "unreadable journal".
- The floor's escalation reason names your home as `~`, as the Waiting card does.
- A dispatch journaled twice no longer draws its tool calls twice.

### Fixed, a killed run's containers, network and volumes no longer outlive its deleted journal (#820)

- Resume row 12 has the maintainer delete a dead run's journal, and story-end cleanup found a run's leftovers only through
  the story's journals, so a url-shortener network stayed on the factory VM until it was removed by hand. Story-end cleanup
  now also removes a `specter-<run>-*` container, network or volume whose run has no journal left and whose process is gone.
  A live run's, or a reused pid's, are kept.

### Changed, `gates.py --head` lives in its own kit script (#804)

- `kit/scripts/gates.py` was at 493 of its 500-line budget. The `--head` run (the copy beside the clone, the reaping of
  copies a killed run left, the green marker) moved to `kit/scripts/gates_head.py`, which `gates.py` loads; the command
  and its output are unchanged. A change to the new file runs every Gates row, as one to `gates.py` does. On a folder
  without flock, the descriptor of the copy is now closed.

### Changed, the control room follows one task through the factory, live and replayed (#814)

- The page leads with the floor: the followed task's twelve stations from the story's pick to its close, who ran each
  (agent and model), how long and its cost, a ghost on the open station and the loop back to Build with its fix rounds.
  A story station says "not organizer-driven" when no story lane started the task, never a guess.
- Under it the trace: each station on the run's real time axis, a tick per tool call, a playhead to drag, play or step.
  The station under it opens with its tool calls, gate rows and report lines, also for a run whose work dir is gone.
  While a run is live the playhead follows it until you move it, the 2 s refresh keeps your place, and Back to live
  follows it again.
- The rail's runs and story tasks link to `?run=<id>`; the server takes only a run id with an existing journal.
- A running agent shows its input and cache tokens and its tool calls so far; its dollar cost lands when it ends.
- Only the followed run is rendered: the served page went from about 2.1 MB to about 150 KB on a day of runs.
- The constellation and the step drawer are gone from the page, and `board_sky.py` with them; its style loader lives in
  `board_style.py`.
- The Waiting card names its work dir with your home as `~`, so a screenshot of the page names no local folder.

### Fixed, a re-review that lists a blocker again with other backticks is no longer asked about it twice (#800)

- `orchestrator/review.py#verdict` compared a listed-again blocker's Location and Evidence as written, so a re-review
  whose row differed in backticks in both cells (`` `a.py:3` `` for `a.py:3`, and the same for its Evidence) added a
  duplicate unconfirmed advisory and asked about it again.
  Backticks are now dropped on both sides, as #763 did for `closed` lines, and a cell of backticks only stays as written.
  A bare `- closed:` no longer takes the next line as its Location: a next line that began with an open blocker's
  Location used to close it.

### Fixed, a brand-new repository installs and sets up as GO.md says (#541)

- An agent walked GO.md on a new empty repository and on a plain folder. Install, upgrade and uninstall worked and kept
  the user's text. Three gaps: `spec_lint.py` and `spec_view.py` refused a feature named by its folder's path
  (`.specs/features/x`, the form new-feature.md's gate showed) with "no such feature"; setup had no word for a repository
  with no code or no commit (Phase 0's `git rev-parse` fails there); and GO.md suggested `git init` only for a folder of
  several repos, though setup and its commit need git. Both scripts now take a name or a folder path, setup has a
  "repository with no code yet" section, and GO.md suggests `git init` for any folder that is not a repo.

### Fixed, a story named by a `Spec:` line gets a story PR the body check reads (#806)

- A card that names an existing spec with a `Spec:` line has no spec PR, so its draft story PR took the spec's User story
  as section 1, and `pr_body.py check` listed all five summary parts as missing until the final review rewrote it by hand.
  Section 1 is now `pr_body.py skeleton`'s five parts with the User story on the lines under For you; the check names only the slots
  the final review still fills.

### Fixed, the control room: the project board says what it is, and held starts are no failed runs (#811, #812)

- The rail's "Queue · Project board 106" now reads "Project board · open items 106", and when a queue is configured the
  How-to-read fold says what it counts and that the factory picks only `specter:pick` issues, never from that board.
- A journal from before its task started (resume held it, or the egress proxy failed first) showed in the rail as a failed
  "reconcile halt · task ?" or "? · task ?". It now waits on the maintainer under the task its escalation brief names,
  marked before the task started, and leaves the rail. A retry that only repeats an earlier escalation of the same task
  (a `specter:escalated` label still holds it) adds no second wait. One with no brief, or an empty file, leaves the
  board. A journal whose lines never parse still shows, as unreadable.

## [0.15.0] - 2026-12-22

The lean factory on a real repository. On url-shortener (Java 25, Spring Boot) the factory carried a whole card from the
pick to a merged story PR on 2026-12-22: three task PRs merged at the bar with no fix round, 2.05 USD and about 20
minutes of factory time. On the way: one-command onboarding (v340), every stop naming its cause and its seat (v280),
gates by impact (v265) with the project's own JDK and Docker (v320), review depth by risk (v270, v360), seamless kit
upgrades (v330), a spec PR the maintainer can send back (v350), and the control room, the factory live at a local
address (v370). The factory never runs on specter itself: the four bugs its first url-shortener runs found came back as
issues and are fixed; the ones found since are tracked in the v1 milestone. Human `none` stays off until it is verified
live. The orchestrator is not installed into projects; an upgrade brings the new kit (`kit/docs/upgrading.md`, 0.15.0).

### Added, `specter_run.py settle`: a task finished by hand leaves Waiting on you (#808)

- url-shortener's Redis task 1 escalated on 21 Dec, the maintainer landed it by hand, and the control room still listed it
  under Waiting on you a day later: the board settled an escalation only on a rerun of the task or a seat's release.
  `settle <run-id> --note <why>` appends one `settled` line to that run's journal, and the board reads a `reset` or
  `settled` after a run's end line as settled. Resume never reads `settled`, so a settle cannot skip its platform checks
  (a first draft wrote a `reset`, which would have). It refuses an id that is not a run id, a missing journal or a run that
  did not end escalated, and writes nothing twice. The run guide's Holds part tells the agent when to run it.
- The escalation's date on the board, and a finished run's duration, end at the run's end line, no longer at its last line,
  which a seat writing after the escalation made minutes late (review note on #803) and a settle would have made a day late.

### Fixed, the factory's Docker preflight points at the detached VM start (#805)

- When no Docker answers, `organize` refused with `fix: colima start factory`, and an agent that ran it plainly from its
  session could lose the VM in the next session restart (#782). The fix now names the same command followed by the run
  guide's detached start. `tests/gates.sh` keeps its own message: it runs specter's dev gates, never a factory run, and
  v250's requirement pins its wording.

### Fixed, the run guide keeps the VM up through a session restart and names a flaky re-gate (#782)

- An app restart killed the process tree of the session that had started Colima `factory`, and the VM went down in the
  middle of a task's review. `docs/run-the-factory.md` now has the agent start the VM in a new session whose parent exits
  at once (macOS has no `setsid`), with its output in a log, then wait at most 5 minutes for `colima status`.
- A re-gate on the Mac failed twice with `Connection refused` on Testcontainers' localhost ports while another gate run
  loaded the VM, and passed on a quiet VM. The guide's "When something goes wrong" says to rerun once on a quiet VM.
- The cleanup after a story PR merges fetches with `--prune` before its ancestor check; `kit/playbooks/final-pr.md` names
  the spec branch beside the integration branch; and the spec revise prompt points at the five section-1 parts its rules
  name, no longer at `goal.md`. With #795, #782 is done.

### Fixed, a killed `gates.py --head` run no longer leaves its copy in `.git` for good (#774)

- `gates.py --head` removes its copy on every exit but SIGKILL. After a `kill -9`, a power-off or a killed long run,
  the full checkout and every module's build output stayed under `<git common dir>/specter/heads/`, still registered as
  a worktree, so `merge_bar.py` could keep a merged branch detached at that head. Each `--head` run now holds a lock on
  its copy, which the OS frees on any exit, and first removes every copy no live run holds that is a minute old or
  more. The lock needs no `ps` call and cannot be fooled by a reused PID. Where a folder cannot be locked (NFS), the
  run goes on unlocked and nothing is removed there; a `gates-*` symlink is never followed. A copy made by an older
  kit holds no lock, so a run of this kit beside a running older one, on one clone, can remove it: that run goes red.

### Fixed, a re-review's `closed` line counts with or without backticks around its Location (#763)

- A re-review that closed a blocker as ``- closed: `a.py:3`: …`` while the last review's row held `a.py:3` (or the
  reverse) read as not answered, so the blocker went to the PR table and the follow-up as an unconfirmed advisory and was
  asked about again. `orchestrator/review.py#verdict` now drops backticks on both sides before it compares. The last of
  #763's three nits; #767 fixed the other two.

### Added, the control room: the factory live at a local address (#784)

- `specter_run.py serve --detach` serves the board at `http://127.0.0.1:8765/`, updating in place every 2 s with a **Line
  health** panel (docker, containers, each live run's process and last activity, its agent's latest tool calls) and a
  **Stop the line** button for the STOP file, behind a per-start token and loopback Host and Origin checks.
- The board tells the truth: a run is live only while its process runs (a dead one reads `interrupted`, not running for
  four hours); the organizer's journals are one story lane per issue instead of ghost live tasks; a rerun settles an
  earlier escalation; the cast names the models the newest run used. On the url-shortener card it showed 7 live runs and 3
  waiting escalations while nothing ran; it now shows the story's six stages done, merged, and one real escalation.
- The page reads at a glance (#801): a top line says in plain words what runs now ("v2-redis-cache, task 9 is at Gates"),
  **How to read this page** explains stories, tasks, runs, the steps and the marks, the live run and its agent's latest
  calls come first, and runs before today fold away. The shared state words are plain on every page: `fell` is now
  `failed` and `reached its star` is now `delivered` (`kit/scripts/specter_style.py`).

### Fixed, a `ps` that fails no longer reads as a dead run, and the docs say the task lock exists (#792)

- `orchestrator/resume.py#proc_start` read any `ps` run with empty output as "process gone", including a `ps` that
  errored or was killed, which could send a live run's task down row 12a (start fresh). It now says gone only on what a
  dead PID gives on macOS and Linux alike, exit 1 with nothing printed; anything else is "could not tell" (row 12, held).
- `docs/guardrails.md` and the v090 design said there is no lock between two runs of one task. There is one since v255:
  `run_task` locks the sandbox and the task before resume. The row is now `tested` (G6 o17 u), and the known-gaps row
  that named the missing lock gives way to the shortcut #790 added: no bound on how often one task restarts on row 12a.

### Fixed, the story PR's section 1 passes the kit's own check, and a done story names its cleanup (#782)

- The spec station's Planner wrote section 1 of the story PR in five parts of its own ("What it does", "For whom" …),
  and `pr_body.py check` reads five others, so on url-shortener#60 the session rewrote it at the final review. The spec
  rules (`orchestrator/prompts/spec.md`, which the revise prompt carries too) now give the exact labels the check reads:
  **In one line:**, **For you:**, a `| Area | Before | After |` table, **See it in action:** (a Gates row or a test in
  the diff) and **Not in this PR:**. A test reads the labels from `kit/scripts/pr_body.py`, so the two cannot drift. G6
  reaches `operations_seat_test.py` through `operations_test.py`, which imported three named classes, so #786's case never
  ran; it now loads every `*Test` class of that file.
- After a story PR merged, `organize` said "no story to carry" while the card stayed open and the integration and spec
  branches stayed on the remote. It now prints `story #<card>: done` with that cleanup, and `docs/run-the-factory.md` has
  the agent do it with the maintainer's login. The bot still never closes or deletes (the o13 source grep): letting it
  would widen the trust layer, which stays the maintainer's call.

### Fixed, the spec station asks only for acceptance the factory can produce (#786)

- In the url-shortener rehearsal a spec asked each task PR's Evidence for a jqwik run with a shifted oracle bound. The
  factory's Builder box has no Maven there, so no task PR could carry it, and the maintainer edited the spec before
  approving it. The spec rules (`orchestrator/prompts/spec.md`, which the revise prompt carries too) now say what the
  factory can produce: the Builder's box has no Docker and no package repository (the default egress) and builds only
  from its cache, the Gates table runs in a container and its rows are the only commands run on the change whose result
  the PR shows, and the reviewer reads the diff with no shell. Each acceptance names a Gates row or what a reviewer reads in the diff, never Evidence from a run outside the
  Gates; work only a person can do goes under Out of scope.

### Changed, a run interrupted before its push restarts by itself (#785)

- A task run killed before it pushed anything (an app restart, a closed terminal) used to hold its task (resume row 12)
  until a person checked that nothing was pushed and deleted the run's journal. The next run now makes that check itself
  (`orchestrator/resume.py#quiet_rows`): the recorded start time proves the process gone, and there is no branch, no PR
  and no journaled push. It writes one `reset` line naming the dead run (row 12a, cause `environment`), says so on the
  task's plan row, and starts fresh. A dead run that pushed resumes from its push (rows 3 and 4) or holds (row 10), and
  one with no recorded start time, or whose `ps` check gives no answer, still holds (row 12). An automatic reset never lifts a seat's release bound
  (`orchestrator/resume.py#history`). The shortcut's trigger was met in the url-shortener rehearsal: 1 interrupted run in 4 tasks.

### Fixed, a factory task's tier comes from what the worker changed (v360, #781)

- On url-shortener every task rated critical: the factory's own pass list (`.specs/features/<f>/done-<n>.md`) matched no
  row of the project's autonomy profile, so `tiers.py` gave it the last row, by design, and every review went deep on the
  planner's model. `Review.tier` now rates a local view commit: the head's tree with the pass list and the tasks.md tick
  put back as at the base, both already checked by the build in that round (`orchestrator/review.py#tier_view`). The base
  stays the task's base, so the `none` rule holds. No kit change: the merge bar and the story PR still rate the whole PR.

### Added, send a spec back (#778)

- A spec PR had two answers: merge it, or close it and start over. A "Request changes" review by a maintainer now sends the
  spec back: the factory revises the same spec on the same PR, adds one commit and one comment naming the changed files and
  what changed, and replaces the PR's section 1 when the planner rewrote it. A review made before the last revision waits
  for you to review again. The story allows two revisions; a third request holds the story at you, and you then edit the
  branch, merge as it is, or close the PR. A plain comment never sends a spec back (`orchestrator/spec_review.py`).

### Fixed, the spec station can pin citations without git (#779)

- The planner's box mounts only the spec worktree, whose `.git` file points into the platform's clone, so every git
  command there fails ("not a git repository"). The spec prompt now carries the commit the spec starts from
  (`orchestrator/spec_station.py#write`), and the planner pins citations to it without git. It also says git may not work
  where the planner runs. No new mount: the clone's git dir, and its config, stay out of the box.

### Fixed, a green gate run in the container reads as green (#773)

- The gate container merges `gates.py`'s own stderr into stdout before it starts (`orchestrator/gatebox.py#PREP`); its
  rows already share one pipe (`kit/scripts/gates.py#execute`). Docker keeps no order between a container's two streams,
  so with #770 a green run's kept output (stderr) could land after or inside its `### Gates` block, and the run halted as
  `tripwire`. On Colima with the real PREP, 11 of 12 runs broke before and 0 of 12 after (a first repro with 128 KB of
  kept output: 5 of 12 before). Mainly a kit with #770 was exposed (a big stderr just before the block); a red run's
  evidence could drop its failing output the same way.

### Fixed, a green factory gate run keeps what it ran (#770)

- `gates.py` prints each passing row's output, indented and cut to its last 200,000 characters, before the `### Gates` block
  when `GATES_PASS_OUTPUT` is set and the run is green. The factory's gate container sets it, so a run's kept
  `gate-<n>.out` shows the build's test counts. Before, a green run kept one line per gate (for Maven, `Finished at: ...`),
  and checking that url-shortener's Redis IT had really run meant re-running Maven by hand. A red run, a host run and the
  pre-push hook print what they did before.

### Fixed, `gates.py --head` gates a copy a Docker VM can see (#765)

- The `--head` worktree now sits under `<git common dir>/specter/heads/`, beside the clone, instead of under `$TMPDIR`.
  On macOS, `$TMPDIR` is `/private/var/folders/...`, which Colima and similar VMs don't share, so a gate row that
  bind-mounted a repository file (url-shortener's stack smoke mounts `edge/nginx.conf`) failed there and passed in place.

### Fixed, the box brief no longer promises a Maven cache it may not have (#759)

- The container builder's brief says the box has no Docker and reaches no package repository: a build runs only from what
  its cache holds, and where it can't the builder stops after one try, writes the code and says what it could not run.
  Before, it promised an offline Maven cache that only acme-shop has, and on a Java 25 repo the builder spent turns
  probing for Maven and then guessed classpath facts in its report.

### Fixed, the factory names a guarded task before it spends on it (#754)

- `specter_run.py plan` prints a `warning:` line for a ready task whose Touches or own text names a path the trust check
  guards, and the spec station's by-hand check reads the task text too. Before, a task that only said so in its text ran
  a paid build and then stopped as a tripwire.
- The builder and fix-round prompts list the base's guarded globs and say to stop with `## Decision needed` when a task
  asks for one. The new-feature playbook says such a task is delivered outside the factory.

### Changed, factory reviews at the label's depth, re-reviews of the fix (v270 task 3, #650, #370)

- The risk label picks the review's model: `runners.inspector` when it reaches the label's tier, else the inspector's
  command on `runners.planner.model`, deep and adversarial. Before, a deep label with a standard inspector halted as
  `decision`. The example configs move `runners.inspector` to Sonnet, so a standard-labelled task stops paying deep
  rates; a config that keeps Opus there reviews every task on Opus, as before.
- A re-review after blockers reads the fix since the last review (`review-<round>.fix.patch`) with those blockers quoted
  and the recorded advisories listed; a real defect outside the fix still blocks. A quoted blocker the re-review
  neither lists again nor closes is kept as an unconfirmed advisory. An advisory already in `advisories.md` is not
  written again.
- The PR's `- reviewer:` line, the journal's `dispatch` event and the board name the model a review actually ran.
- The Inspector card gains "On deep: adversarial", the one home of the deep checklist; the factory's deep review points
  to it (a card installed before that section gets the checklist inline). The card's hand-review file rules now point to `pr_body.py`, which enforces them.

### Added, one-command factory onboarding (v340, #753)

- `orchestrator/onboard.py <owner/repo> --config <file> [--dry-run]` checks that the App can read the repo, then creates any
  missing `specter:*` label and any of the four rulesets (`orchestrator/rulesets/`, specter's own) with the maintainer's `gh`
  login. It is idempotent and never edits or deletes; one `ok`, `done` or `would create` line per object.

### Fixed, the factory mounts no checkout (#752)

- The egress relay runs a copy of its script in the run's own folder under `~/.specter-run`, so the factory runs from a
  specter checkout anywhere. Before, a checkout the Docker VM did not share made the relay die at once, and the run halted
  with an unrelated "marked for removal" error.

### Changed, seamless kit upgrades (v330, #738)

- `VERSION` on `main` reads the next release with `-dev` (`0.15.0-dev`); a release drops `-dev`, is tagged, and the next
  commit opens the next dev label. G4's overview check and README check C5 skip a dev label.
- Kit, installed on upgrade: `.specs/kit/VERSION` names the source commit when `install.sh` runs from a git checkout
  (`0.15.0-dev+<12-char commit>`). An upgrade between two commits of `main` prints its `upgrade A -> B` line and file
  report, where it used to print "is current". A dev label reads as just below its release when it is yours and as its
  release when it is the new one, so the release's open `upgrading.md` block shows.
- Kit, installed on upgrade: no manual step from 0.15.0 on. A file a release removes stays at its old path as a stub that
  points at its replacement, for good: `docs/pipeline.md` (to `review-loop.md`, section "The stages of a change", with
  each old `##` heading) and `scripts/org_check.py` (prints that the org check is specter's own and exits 0). One list,
  `## Stubs` in `upgrading.md`, names every stub; G3 15b fails on a missing, unmarked or unlisted stub, a missing target or
  heading, and on a `- action:` line in a 0.15.0 or later block.
- Kit, installed on upgrade: `.specs/.gitignore` also gets `__pycache__/` (dropped on uninstall), so a kit script run leaves
  the tree clean. The closing line asks you to walk action lines only when the report printed some.
- G3 section 15r upgrades the real last release: it installs the last tag into a git fixture, edits it as a user would
  (Gates rows, a feature that links `pipeline.md`, a key, a playbook), upgrades it with HEAD's `install.sh` and gates it:
  no action line, the user's files byte for byte, the hook, a clean tree, and no file of the release's kit lost.
  `tests/gates.sh --docker` streams the release tree beside HEAD; a checkout without the tag prints `SKIP 15r`.
- Kit, installed on upgrade: `.specs/kit/CONTRACT` holds the kit contract, `2`. The orchestrator drives contracts 1
  (0.14.0, no file) and 2, and its preflight stops on any other: an older kit with `sh <specter>/install.sh <repo>`, a newer
  one with "update specter's checkout". `takes_scope` reads the contract instead of probing the scripts' text, and
  `KIT_SURFACE` in `orchestrator/kitload.py` lists every base-kit path the orchestrator and the line driver call (G6 fails
  on a missing one).

### Docs

- Audit of the docs, pictures and deck against the code (#788): the seat paragraph, the review-depth rows (#650), the
  Build and Inspection manager routing and the gate network note match the code; the operating-model page, the go-flow,
  daily-loop and task-run pictures, the factory page, the deck, two screenshots and the live READMEs are corrected;
  the orphan `docs/assets/report.png` is deleted. `docs/lifecycle.md` is re-read for review depth only.
- The roadmap has two pictures, both generated: a timeline read from `docs/roadmap.md` (releases, now, next, 1.0, the
  vision's eight points) and a burndown of open issues per milestone, drawn from a committed snapshot that
  `docs_diagrams.py snapshot` refreshes.
- Setup is agent steps too (#756): `docs/run-the-factory.md` says the agent starts the Docker VM, installs the App on a
  repository in the maintainer's browser with Claude in Chrome, and reads the Claude token from the Keychain into the run's
  command only. It names the three one-time steps that need the maintainer's own login: the Claude token, the App key and
  GitHub's password or 2FA prompt.
- `docs/run-the-factory.md`: how an agent runs the factory on a repository when told "onboard <repo>" or "run <story> on
  <repo>", end to end: the prerequisites, onboarding (`onboard.py`, a current kit, the config), a story, a run, the merges,
  holds and stops, and filing a factory bug; the maintainer sets the goal, approves the spec, decides escalations and merges
  the story PR. `tests/live/factory/README.md` now covers only the driver `line.py`; the factory no longer runs on specter.

### Added, the JDK from `.sdkmanrc` and Docker for gates (v320, #728)

- Container runtime reads the `java=` id of the base's root `.sdkmanrc`, installs that JDK once into the `specter-jdk`
  volume (a short `specter-toolchain:0.1` container, the only step with download egress) and mounts it read-only in the
  box and the gate with `JAVA_HOME` and its `bin` first on `PATH`. No file keeps the image's JDK; a malformed one halts. The
  workspace guard covers `.sdkmanrc`, so a JDK change is a by-hand change.
- `gate_docker` (default `false`): each gate run gets its own rootless Docker daemon in a sidecar (`docker:29.10.2-dind-rootless`,
  no `--privileged`), torn down with its storage, tree volume and network on every way out; the gate joins its network
  namespace with `DOCKER_HOST` set, and Gates rows may name `docker`. The story-end cleanup also removes an ended run's volumes.
  It needs `runtime: container` and a `gate_image`, else the config exits 2. The gate then reaches the internet and the
  Mac's loopback listeners (`docs/guardrails.md`), and every run starts with an empty build cache (spike:
  `docs/evals/2026-12-20-gate-docker-spike.md`).
- A second Dockerfile, `orchestrator/container/gate.Dockerfile`, builds `specter-toolchain:0.1` and `specter-gate:0.2` (the box
  plus the docker CLI, compose, buildx, `nc` and `jq`); the box's own Dockerfile is unchanged.

### Fixed

- `spec_lint.py` FAILs a Gates table in `steering/spec-rules.md` that `gates.py` would refuse, such as an unescaped `|`
  in a command, once setup is complete. Before, only the gate run found it (#747).

### Changed, specter's own kit is a link (v310, #727)

- Specter is installed in itself: a committed link `.specs/kit -> ../kit` gives its gates and tools a kit at specter's base,
  and the factory then ran on a plain clone of specter. On 2026-12-20 the maintainer decided the factory stops running on
  specter (see the roadmap); the link stays. The scratch copy, its build script and its porting steps are gone.
- The gate box runs specter's own rows: in container runtime it refuses a row in which a word that is not a flag names
  docker, so `--docker` passes, and `tests/gates.sh --docker` runs bare inside a container. The assemble station passes
  `--specs .specs` to `ready.py`, and the workspace guard also covers the link's target (`kit/*`).
- The workspace guard also covers the entry script of each Gates row at base (`tests/gates.sh` on specter), so a factory task
  cannot edit the harness that judges it; the tests that script runs stay editable, and host mode's row check still wants
  the script guarded on purpose (#742).
- One run recipe and driver, `tests/live/factory/README.md` and `line.py`: a plain clone, the App and ruleset checks, the
  labels, container runtime, the driver's second clone; task PRs merged into `orch/<feature>/integration` on specter and the
  story PR to `main` was the maintainer's (retired 2026-12-20: the factory runs only on other repositories).
- History reworded, not deleted: the specs `v130-r3-run1` and `v241-box-image-step` (renamed), the evals and the retros say
  "a scratch copy of specter"; numbers, outcomes and dates are unchanged. `tests/docs_check.py` (G4) fails on the old name.
- Kit, installed on upgrade: `tiers.py` `GUARDED` also holds `.specs/kit` itself, so a change that repoints the
  installed kit takes the last tier.

### Fixed, the pre-commit hook no longer blocks checkouts without the kit (#736)

- Kit, installed on upgrade: the spec-sync pre-commit hook exits 0 when the checkout has no
  `.specs/kit/scripts/spec_sync_check.py`, for example another worktree or a branch cut before the install. Every worktree
  shares `.git/hooks`, so it used to exit 2 there and block every commit. The line the installer prints for a pre-commit
  hook that isn't specter's has the same check.
- `install.sh --dry-run` lists `.specs/.gitignore` once, not twice. README's Security note now says that a fresh install
  adds the hook and that `--hook` is for adopt mode.

### Changed, the docs say what the code does, and G4 checks it (v290, #679)

- One path for a newcomer: README, then `docs/glossary.md` (34 terms, each linked to the doc that owns it), then
  `docs/how-it-works.md`, rewritten short around two generated pictures.
- `docs/lifecycle.md` lists every step and check a story and a task go through (102 steps, 79 checks), each with a checked
  `path#symbol`. `docs_diagrams.py` draws `docs/overview/task-flow.html`, `docs/img/story-journey.svg` and
  `docs/img/task-run.svg` from it and reads models, halt kinds, rungs, rounds and the roster from the code; when one of them
  changes, `docs_diagrams.py check` (G4) prints `stale:`. The factory-line, factory-flow and factory-cast pictures, the
  factory appendix and `docs/design/factory-v2/` are gone: one picture per subject.
- `orchestrator/README.md` is a 200-line operator guide. Every config key, its default and its range are in
  `docs/factory-config.md` (30 keys); `tests/docs_check.py`, now in G4, fails on a missing row, a wrong default or a bad
  range. The threat model moved to `docs/guardrails.md`, whose code pointers (159) now cite a symbol, never a line.
- The wrong or stale claims the audit found are fixed (v290 design.md, "Claims fixed"), among them "the orchestrator still
  stops every halt for the human", the Builder running the gates in a factory run, the Inspector's tier and GO's question
  count.
- Kit, installed on upgrade: `spec-kit.json` takes `cite_docs`, globs of docs outside `.specs/` whose citations
  `spec_lint --cites` checks (default `[]`: nothing changes until you list some). In a checked doc a line citation FAILs;
  the pinned form passes. A citation may name a module constant (`NAME =` at column 0 of a `.py` file with no def or
  class of that name). `.specs/kit/docs/pipeline.md` is gone: its stages table is in `review-loop.md`. The kit's roles and
  docs say who runs the gates and the publish in a factory run (not `handover.py`), and that the shipped configs run the
  Inspector on deep until #370.

### Changed, every stop names its cause and goes to the seat that owns it (v280, #686)

- Each escalation carries a cause (factory defect, environment, spec, correct stop, impossible task), next to its kind and rung, on the
  issue, in the journal's `escalated` and `organize_held` lines, and in the brief.
- A spent dispatch budget halts `budget-build` or `budget-review` and goes to the Build or Inspection manager seat.
  Before, it went to the Board as `decision`. Network and reformat retries no longer count against `max_dispatches`.
- A story-level hold on a manager rung (a tip gate that times out, an infra fault) asks its seat, like a task hold. A red tip or a conflict
  with the default branch holds with no seat, because a rerun would meet the same result.
- A factory defect (`review-shape`, `unexpected`) asks no seat. It is filed as its own issue, once per run.
- A review with no verdict table, or a writer report with no `### Behaviour`, gets one reformat dispatch before it halts.
  A reformat that drops a complete blocker halts. A blocker missing Location, Evidence, Trigger or Consequence is an advisory with a warning,
  as `ready.py` reads it.
- A Decision needed section that answers "None for <scope>." no longer halts as a question (seen in the v280 live run).
- The spec station refuses a spec in which a buildable task has no design Touches, or Touches that name only `tasks.md` (a gates-only task).
  It sends the spec back to the planner with the reason.

### Changed, a gate run runs what the change can break (v265, #653)

- `gates.py --scope REF` runs only the Gates rows whose `Runs on` globs (a new optional column of the Gates table) match a path
  changed since the merge base with REF, and prints the rest as `skipped (out of scope)`, one `- scope:` line and a verdict
  such as `ready (2 passed, 3 out of scope)`. A path no row claims, a change to the table or to `gates.py`, or a REF that does not
  resolve runs every row. No column, no change: every row runs, as before. A scoped run never writes the green marker.
- A factory task run gates its round with the scope of its base; the merge bar accepts a scoped block on a story branch when it
  covers the PR's diff (`provenance.py --scoped`). `main`, the story tip and the pre-push hook keep the full set: a scoped
  block fails every check that does not opt in.
- `spec_lint` no longer reads link syntax in inline code as a broken link (#681).
- Live proof (`docs/evals/2026-12-18-v265-gates-by-impact.md`): a docs-only task on a scratch copy of specter gated its round in 5 s on
  2 of 5 rows, against 104 to 126 s for the same 5 rows unscoped; the story tip still ran every row, green.

### Changed, fewer wasted fix rounds and shorter gate rounds (v264, #678)

- A task whose gates fail the same way twice in a row escalates as `gates-repeat` ("gates red the same way twice") after
  that round instead of spending the planner round on it (#133). Temp folders, line numbers, timings and hashes don't
  count as a difference; a red spec check keeps its planner round, which writes the proposed fix. In 52 journaled runs, no
  repeated failure was ever fixed by a later round. An upgrade brings the kit's pipeline and routing docs and the Builder,
  Planner and Build manager cards, which say so.
- G3 and G6 shard by measured section time (`tests/shard.sh`), and `tests/gates.sh` sizes the shard counts from the
  CPUs: G3 gets a third (2 to 4), G6 the rest (4 to 8). Before, G6 always took 4 round-robin shards and G3 ran in line.
  On the 10-CPU factory VM a full `sh tests/gates.sh --docker` went from 91-100 s to 62-63 s.

### Changed, the factory spends less per task and reports faults truthfully (v263, #664)

- The gate containers (task and story tip) get their own CPU quota, `gate_cpus` (default `box_cpus`). Set it to 4 or more (the container example
  sets 6): `tests/gates.sh` shards G6 only then, so a config with `box_cpus: 2` never got #662's speed-up. Agent boxes can
  go back to 2 CPUs.
- Agent boxes write 5-minute prompt-cache entries (`CLAUDE_CODE_PROMPT_CACHE_TTL=5m`) instead of 1-hour ones at twice the
  price. Cache writes were 61% of spend.
- The example runners add `--tools`, `--disable-slash-commands` and `--strict-mcp-config`: each dispatch is offered only
  its own tools, with no skills or MCP servers. Copy the three flags into your config.
- The gates' Maven cache is copied into the gate container only when a Gates row runs Maven.
- A runner whose `model` key differs from the `--model` in its `cmd` is refused at load.
- A network failure at the dispatch cap escalates as infra, not as "max_dispatches reached". A bad `SPECTER_RETRY_WAIT_S`
  falls back to the default wait.
- A platform call that times out or cannot run escalates as infra, not as an internal error.
- `ORCH_SELFTEST_ONLY` with an unknown id fails the G6 run.

The whole-code audit after 0.14.0 (#620) found four ways to lose data or pass a check that checked nothing, four ways
to waste a paid run and a gate run that cost about 15 minutes. v255 fixes them in seven task PRs (#630 to #636). An
upgrade brings the new `kit/scripts/_lib.py` and the changed kit scripts; `org_check.py` is no longer installed (it
moved to `tests/`); nothing to do by hand.

The operations manager (v260, #599) takes the floor work a session did by hand: a story starts only on a working
Docker with its images and a card it can build, and ends with its tip gated, the floor clean and one digest. To upgrade,
have the factory's Docker profile up before `organize` (it now refuses in one line when it is down); setting
`organize.status_issue` is optional.

### Added, the operations manager's story start (v260, #600, #618, #644)
- Every organize run that is not a dry run first checks the floor its runs get: `docker info` answers and
  `docker image inspect` finds `box_image`, and `gate_image` when set. A failure prints one line
  `preflight: <what failed>; fix: <exact command>` and exits 2 with nothing written. A missing default
  `specter-box:<v>` is built once from `orchestrator/container` first. Colima is never started or stopped.
- A card whose named paths are all guarded is refused at the pick: one bot comment names the paths and the next
  action, nothing is dispatched (0 USD), and the organizer goes on to the next pick. A bare file name counts as the
  guarded path the card also names, unless that file exists at the root (#644, found live on a scratch-copy card).
- A spec whose every buildable task touches a guarded path opens no spec PR: the story stops with one comment naming
  the tasks and paths. When only some do, the spec PR body carries one "a by-hand task" line for each.

### Added, stale work and a status digest from the tracker (v260, #554, #555, #601, #617)
- `track.py --stale DURATION` lists in-progress issues and ready PRs quiet for longer than DURATION, each with its next
  action (ping, re-brief or merge at the bar).
- `track.py --status [--since ISO]` prints what merged, what is in flight, what waits on the maintainer (with each
  item's `- next:` line from the newest bot comment that has one) and each open milestone's counts.
- Both read issues and PRs over REST only, so an App token works, and write nothing.

### Added, the story's tip gated at its exact head (v260, #603, #643)
- Before it fills the story PR, the organizer runs `git merge-tree` against the default branch's tip (a conflict posts
  one rebase line and holds), then the default branch's Gates on a fresh export of the integration tip in the gate
  container, and posts the `### Gates` block on the story PR keyed by the tip sha. A red block holds at the build
  manager rung; a rerun at the same tip runs nothing.

### Changed, a story's budget and retro count only this repo's runs (v260, #642)
- `~/.specter-run` is shared by every repo on the machine, so a story's budget, retro input and cleanup now read only
  journals whose events name its platform repo. A story in flight at the upgrade drops its earlier organizer runs
  (about 0.6 USD of spec dispatch) from its budget, and story end leaves their containers and work dirs.

### Added, the operations manager's story end (v260, #599, #602)
- At story end the organizer's operations seat removes what the story's ended runs left on the floor: their containers and
  networks, their work dirs, the sandbox's local `orch/<feature>/*` branches but `integration`, and stale worktree
  registrations. A live run keeps everything; the journals stay; remote branches are listed. Once per integration tip.
- Then one digest comment (`track.py --status` and `--stale 45m`, the cleanup counts, the final-review ask with its command)
  on the new optional `organize.status_issue`, else on the picked card.
- The Operations manager's seat reads "story start and story end in code, routed halts as before" in the roster, its card,
  the organize and escalate playbooks and the org chart.

### Changed, the factory stops repeating gate work (v262, #656)
Measured on #656: a docs-only factory task took 30 to 62 min, about 2 of them model time. The gate round ran every guard
(the export had no `origin/main`), ran G6 unsharded and read its tree over the Mac bind mount, so 2 or 6 box CPUs gave
the same 800 s; the builder ran the whole suite before handover too.
- The factory's builder runs its task's tests and checks and leaves the Gates to the orchestrator's round (#660).
- A task's gate round exports the task's commits with `origin/main` at the task base, so gates that diff against it see
  the task's own change; the rows run on a copy inside the container and the export is mounted read-only (#657).
- `gates.py` runs the rows outside `gates_parallel` first, so a cheap red row fails in seconds, and prints
  `<< <label>: exit <rc> in <n>s` on stderr per row (#658, #338). On upgrade; the block is unchanged. A project with
  `gates_parallel`: a row placed after a lane in the table now runs before it, so it may not read a lane's output.
- Specter's `tests/gates.sh` shards G6 inside a container with 4 or more CPUs when `GATES_PAR` is unset (#659).

### Fixed, the installer keeps user bytes (v255, #620, #208, #633)
- An `AGENTS.md` or `CLAUDE.md` with a broken marker (a lost end, or two complete blocks) is left byte for byte and
  named, on install and uninstall; it no longer appends or replaces the text between.
- An upgrade builds the new kit in `.specs/kit.bak-new/` and swaps it in with two renames. A failure before the swap
  leaves the old kit as it was; a run killed between the renames is repaired by the next one from the newest
  `kit.bak-old-*`. `kit.bak-*/` is gitignored.
- `--uninstall` removes kit files through the MANIFEST check: an edited playbook is kept and listed, and `.specs/kit/`
  is reported removed only when it is, with exit 1 on a failed delete.
- The project `SKILL.md` carries the repository URL, not the installer's clone path, so teammates write the same bytes
  (`--user` keeps the local path). A user-level `~/.claude/agents/<role>.md` no longer stops the project copy.

### Fixed, kit safety (v255, #620, #631)
- `guards.py` lists the same guards under `diff.mnemonicPrefix`, `diff.noprefix` and non-ASCII or spaced names (the
  guard gate printed `0 run, 0 FAIL`); `spec_sync_check.py` reads git's `-z` output, so a non-UTF-8 staged name no longer
  crashes the pre-commit hook; the merge bar exits 3 only for its own landing; `handover.py` pushes evidence to the
  upstream remote and links the PR's head repo.

### Fixed, orchestrator runs (v255, #620, #634)
- A run locks its sandbox and its task (a second one exits 2 naming the lock), reads a Latin-1 file as data, keeps
  `--plan` in the rerun hint, reports a failed precondition as exit 2 with its reason, and stops its child and removes
  its temp dirs on `kill -TERM`.

### Changed, gate speed and trust (v255, #620, #491, #281, #632)
- `gates.py --head` writes a green marker for a full default run, and the pre-push hook skips a tree that has one (no
  marker for a red run, `--file`, a set `gates_partial_env` variable or a run that changed the tree).
- G6 runs in four shards and prints a time per section; the G3 lane is Python 3.8 (the kit already claims it); the base
  version is read from the merge base with `origin/main`, so a release no longer fails task PRs (#491).
- `tiers.py` reads base attributes on git 2.39 (`check-attr --source` needs 2.40) through a temporary index.
- Two gate-table label mistakes (empty, repeated) exit 2 naming the table.

### Changed, shared plumbing and structure (v255, #620, #630, #635, #636)
- The kit's subprocess, git, `gh` and PR-read helpers live once in `kit/scripts/_lib.py`; `handover.py` and `pr_body.py`
  refuse a malformed PR read as the merge bar does (exit 2).
- `org_check.py` moved to `tests/` (G4 only); a kit paragraph naming `orchestrator/` or `tests/live/` must say it is not
  installed, and the check finds the ones that do not.
- `orchestrator/specter_run.py` is the CLI (77 lines) over `core.py` and `kitload.py`; the orchestrator reads the
  kit's own parsers, keeps one child-env allowlist and one bot-login rule, and validates its config once. About 60
  shell cases became unit tests, with every guard kept or re-pointed.

## [0.14.0] - 2026-12-14

Five stories take the factory from single tasks to whole stories. Task PRs now merge into a story's integration branch
at the bar and the maintainer merges one story PR (v200), and the organizer carries a card the maintainer picked from
spec to a filled draft story PR, one step per call (v210). Each feature gets a local review page (v230), every page and
picture wears one look (v240), and `gates.py --head` with `handover.py` aim a task PR at the bar's first try (v250's
own tasks 4 and 5 passed on the first call). R3 still stands at 14 of 20. The orchestrator is not installed into projects; an upgrade brings the new kit
scripts, playbooks, cards and templates, see `kit/docs/upgrading.md`.

### Added, first try (v250, #556, #557, #611)
- `gates.py --specs .specs --head SHA --base REF` gates an exact head in a detached copy (merge-tree check first, cleanup
  on every exit) and prints a `- started at:` line; `gates.sh --docker` streams `git archive HEAD` into the container
  and uses the factory socket.
- `pr_body.py skeleton` prints a body with the five summary parts; a list item `Blocker <id> (...): fixed` (or closed,
  resolved) counts as closed; the check reads only the form of `- reviewed at:`, and `provenance.py` binds it to the head.
- `handover.py` ticks and pushes the task, puts evidence on the `evidence` branch, runs hygiene and the body check.
- The builder and inspector cards, next-task, final-pr and review-loop call these commands; final-pr step 5 runs
  `provenance.py` on the story PR.
- The builder card finishes in one order: tick in the last commit, gate that head, then `handover.py`, done when it
  names the gated sha; the inspector card states its review-file rules as what to do (#616).

### Added, visual spec review (v230, #513, #537)
- `spec_view.py FEATURE` writes one local page per feature from its spec files, no AI: what changes (an optional
  `what-changes.svg` or `.png`), each open decision as option cards to pick, dismiss and discuss (picks are remembered in
  the browser and come back as one copied block), the task graph from `after:`, and the requirements. `--adr` prints an ADR
  stub per decided entry; `--all --out-dir D` writes every feature.
- design.md takes a `## Decisions` block (`### Q1 <question>`, `- a: <label> — <trade-off>`, `- recommended:`, `- decided:`,
  `- reverses:`, `- discussion:`), and a requirement or task may open with a bold lead. `spec_lint` FAILs a malformed entry
  and WARNs on a missing or over-long lead in a `Proposed` feature only; no existing spec gains a FAIL.
- The new-feature playbook, the planner card and the feature templates ask for the block, the leads, the page and a
  screenshot of it in the spec PR's Evidence.
- The page wears the one specter look (cream paper by day, plum night by dark): the style module, tokens and the Hand font move
  into `kit/scripts/` so installed projects get them; pen edges, task states as stars plus a word, pastel decision cards.

### Added, the organizer in code (v210, #331, #586)
- `orchestrator/organize.py` carries one card the maintainer labelled `specter:pick` (oldest first, one story at a time
  unless one is held) to a filled draft story PR. Each call reads the story's stage from the platform and the repo, prints
  `story #<n>: stage <s>; next: <step>`, takes that one step and exits. Its state is the bot's marker comment on the
  picked issue and its journal; there is no daemon.
- The spec station dispatches the planner, lints the spec and opens `orch/<feature>/spec` as a PR; the maintainer's merge
  approves it (a `Spec:` line in the issue skips the station). `task_loop.py` runs one `specter_run.py task` at a time at
  the integration tip, within `organize.story_usd` (default 15 USD), and holds an escalated task while the others go on.
  `story_pr.py` opens the draft story PR once the integration branch is ahead of the default branch, fills sections 3, 4,
  6 and 8 once every task but the story-PR task is merged, and posts one retro input comment on the card.
- Exit 0 waiting on a person or nothing picked, 1 held, 2 bad input, 3 stopped, 4 a task PR waits for the bar.
  `organize.py` merges nothing: `tests/live/factory/line.py` runs it and, on exit 4, runs `merge_bar.py` on the task PR.
  Manual still: the pick, the spec PR merge, starting `line.py` at each wait point, clearing holds, and marking the story
  PR ready and merging it.
- Kit, installed on upgrade: the organize, goal and final-pr playbooks, the organizer and planner cards, the roles README
  and the org chart say which steps the code runs and which stay manual.
- Live proof: `docs/evals/2026-12-11-v210-organizer-live.md` (#585), one card on a scratch copy of specter from pick to a filled
  draft story PR for 1.84 USD, with 5 step-ins (the pick and the spec merge among them, delegated to the session).

### Changed, one specter look (v240, #539, #579)
- The spec report, the roadmap, trust-layer and workflow pictures, the logo, the operating-model and org-chart pages, the
  board's constellation renderer (`board_sky.py`) and the overview deck and screenshots wear palette C, light and dark.
  `docs/design/docs_diagrams.py` draws the static pictures and pages from `kit/scripts/tokens.json`; `check` names each stale one.
- `specter_style.py` holds one state table: `chip(key, detail)` raises on a word outside it, and `specter_style.py audit FILE...`
  lists off-token colours and chip words. The spec report's Status cell is a chip (Proposed and Dropped no longer show the to-do grey).
- `tests/shots.sh` shoots each page light and dark at 1280 and 390 px and exits 1 on horizontal overflow.
- `tests/shots.py` writes no PNG and exits 1 when the page text or attributes hold a home folder, `/private/var/` or
  `.specter-run` (one line per marker); `--allow-local-paths` turns it off (#575).
- The factory board is redrawn: a header, a rail of tonight's runs, the live run as a constellation (wide, or tall on a phone),
  the cast of four roles, and "Waiting on you" cards with each round's gate trail. Its step panel uses the state table's words.
- G4 runs `tests/look_check.py`: colours and chip words on every surface, and layout at 390 and 1280 px where a browser is.
- The style gallery ships in `docs/design/gallery/` (palette C only), with `build.py check` against the tokens.
- The overview is one deck: the hand-built HTML (it now fits a phone) and its PDF, exported from it with Playwright. The Slidev
  deck is deleted. The terminal screenshots and the spec report picture are redrawn in the new look from the acme-shop example;
  `docs/overview/README.md` lists the commands.

### Changed, integration-branch publishing (v200, #368, #545)
- With `--plan`, every factory PR, ready or draft, targets the story's integration branch `orch/<feature>/integration`. The
  sandbox's HEAD must be that branch's tip when the remote has it, else `main`'s tip; the first task's run creates the branch
  at its base (one more no-force refspec, journaled `integration_created`). The driver merges each ready task PR there with
  `kit/scripts/merge_bar.py`, and the maintainer merges the story's one final PR into `main`. `orchestrator/` still merges nothing.
- A task PR ticks its own line: before each round's commit the orchestrator flips task n's checkbox in `tasks.md`, and the
  trust check accepts a changed `tasks.md` only as exactly that flip (journal `tick`). Offline runs do not tick.
- The PR body passes the merge bar's `pr_body.check` on its own: summary-first parts and an Evidence block, Gates and Review
  between the `pr_body:fill` markers (`VERDICT: CLEAN` and the gates line on the ready path only), Readiness after them. The
  base's check runs on the exact posted text before the push; a finding opens a draft whose body starts `**Not ready:** pr_body:`.
- A ticked prerequisite blocks a dependant only while one of its `orch/` PRs is open and none is merged, and the refusal names
  the open PR (#407): a ported task PR of the scratch copy, closed unmerged, no longer stalls later runs.
- Kit, installed on upgrade: the auto-merge template's job never runs for a head ending in `/integration`, so it cannot
  approve or squash a final story PR (#376); `review-loop.md` and `final-pr.md` say so. The installer refreshes only the
  kit's copy: a project that copied it into `.github/workflows/` re-copies the template (`kit/docs/upgrading.md`, #550).
- Spec: v090's Slice 3 is amended to queue, lock and gate per integration branch, with no tick PR. The R3 recipe deletes the scratch
  copy's `orch/*/integration` branches before each rebuild, merges task PRs at the bar on it, and ports each story
  as one PR into a specter `story/<slug>/integration` branch.

### Changed, docs and retro
- The README is rewritten in funnel order, with its stale claims fixed (#552).
- Retro 5 in `docs/retro/ledger.md` (#559) adds working rules 23 to 25: each ask to the maintainer carries a command and a
  default, one story at a time to its story PR, and every check names the stop it removes.
- Specs merged for v220 tracker structure (#499), v230 (#514), v240 (#553), v250 (#587) and v260 operations manager
  (#598). v220 and v260 are not built in this release.

### Fixed, the factory's driver (#582, #615)
- `tests/live/factory/line.py` passes its `--config` to the merge bar when the config has a `queue`, so the track audit reads that board, not the default one; no more exit 3 and a `specter:escalated` hold on a merged task PR.

### Known limits
- R3 is at 14 of 20 (#329 open); per #343 the rest comes from a story on a repo the maintainer knows, not more specter runs.
- The organizer has no schedule: someone starts `line.py` at each wait point, and the pick, the spec merge, holds and the
  story PR merge stay with the maintainer. Waves, retros, gate inspection and the scoreboard stay with the Organizer seat's session.
- Not built: v220 tracker structure (tasks 4, 5 and 5b are open PRs #530, #531, #533) and the operations manager seat
  (v260, milestone 0.15.0). The overview deck's PDF is the 0.13.0 export; the HTML deck is current.

## [0.13.0] - 2026-12-09

Review scaling (v095) and orchestrator slice 1 (v090), which add the container runtime and the factory board. The operating
model in the kit (v150 to v172): ten role cards, seven playbooks, a merge bar a script applies, and faster board tooling.
The manager seats (v180) now answer and release a halt their rung owns on platform runs in the container runtime, instead
of every halt waiting for a person. The orchestrator checks the pass list's citations before round 0. R3 stands at 14 of 20
(10 of 20 counting deliveries only) and the maintainer reviews it at 20; run 3 delivered 7 of 7 tasks on specter itself.
The orchestrator is not installed into projects; see `kit/docs/upgrading.md` for what an upgrade changes.

### Added, manager seats and release by rung (v180, #369, #437)
- In a specter-run with the platform on and the container runtime, after the claim and before any push, a halt whose rung is
  the build, inspection or operations manager dispatches that manager's seat once. Every other run holds the halt for a person. The seat's report
  needs one `## Call` (`release`, `board` or `maintainer`) and a `## Decision record`; anything else fails closed to the
  Maintainer. The record is quoted (masked, capped, fenced, marked unverified) and only the parsed tokens decide the next step.
- A `release` posts the escalation and the record as one comment on the plan issue, with no `specter:escalated` label, and
  the run goes on. A task is released this way once since its last reset; its next manager-rung halt goes to the Board rung.
- `tripwire` and `guarded-task` still hard-stop for the Maintainer, with no seat dispatched.
- The journal's `escalated` line carries `kind` and `rung`; the factory board leaves a released run out of "Waiting on you".
- A runner that exits 0 without writing a report file now has its final result taken as the report (journaled
  `report_from_result`, #458, #460). Under a real docker client, a gate that floods its output now halts as `gate-limit`,
  not as red `gates` (#455). Live evidence:
  `docs/evals/2026-12-09-v180-routing-live.md` (#459).

### Fixed, orchestrator (#477, #482)
- The pass list's citations are checked before round 0. A list with a citation that fails and that no build cures goes
  back to the Inspector once with the FAIL lines quoted, instead of failing the run later. A second bad list halts
  `review-shape` at the inspection manager before any builder runs.

### Added, R3 run 3 (v190, #329, #486)
- `docs/evals/2026-12-09-specter-r3-run3.md`: seven single tasks on specter with the v180 seats, 7 of 7 delivered for 7.36 USD
  of the 20 USD cap. Two first attempts hit factory defects (#458, #477); both were fixed and the reruns passed. R3 stands at
  14 of 20 (10 of 20 counting deliveries only); the maintainer reviews it at 20.

### Changed, retro
- Retro rule 22, durable handover, in `docs/retro/ledger.md` (#446).

### Changed, merge bar hardening (v171, #424, #436)
- `ready.visible`, and so provenance, reads a PR body by the document-order walk `pr_body.py` uses (now `ready.walk`,
  one copy): a comment opener in a fence or a code span, an empty `<!-->` and a U+2028 fake fence no longer hide the
  lines after them, so a body quoting a bare opener keeps its Gates block (#425's provenance refusal); a U+2028 forges
  no heading. Any other opener GitHub may hide behind (an unclosed `<!--` mid-line, behind `>`, a list marker or a tag;
  `<?`, `<!X`, CDATA; a fence in a run of tag lines) is ambiguous and fails closed: provenance counts nothing after it,
  and `pr_body.py check` reports it as one `html:` finding. Reword such a body: close the comment on its line or quote
  the opener in a code span.
- `merge_bar.py` checks that each PR GitHub's `head=` or `base=` list returns really is on the branch before it counts or
  retargets it; keeps the branch, remote and local, when its remote tip is not the merged head (a push after the merge);
  and exits 3, never 1 or 130, on an unexpected error or Ctrl-C at or after the merge call. #436 items 3, 5, 6 and 7 stay open.

### Changed, track.py speed (v172, #339)
- `track.py --audit` reads the board and every issue in 100-issue GraphQL pages and the blocked candidates 25 per call,
  then compares in memory: 262 issues cost about 6 GraphQL calls, not one `gh issue view` per blocked issue plus gh's own
  paging of the whole board. A status move costs one GraphQL read and one or two mutations; labels are read and edited over
  REST (once per run). Output lines and exit codes are unchanged; `--dry-run` now prints `gh api` commands.
- A move resolves pull request numbers as well as issues (`issueOrPullRequest`); the audit still covers issues only, as before:
  `gh issue list` never listed pull requests, so a PR on the board was never compared.
- `track.py` reads `gh api rate_limit` first and exits 2 when fewer than 100 GraphQL points are left.

### Added, track.py file (v172, #339)
- `track.py file --title T --body-file F [--label L] [STATUS]` creates the issue and boards it with its column and status
  label in one step; `--batch FILE.json` files many in one run (20 issues cost 3 GraphQL calls). A failure after an issue
  exists names it, so none is left silently off the board.
- `tests/track_test.py` (G3 section 32): the track cases against a fake `gh api`, counting calls.

### Added, the merge bar in the kit (v170, #335, #400, #416)
- `kit/scripts/pr_body.py`: `check` reads a PR body for the five summary-first parts, placeholders, evidence and a clean
  Review at the head (one `VERDICT: CLEAN` line, no named blocker, the reviewer's `- gates at <sha>: rc 0 (run by <who>)`
  line); `fill` writes the Gates block and the review file between two fill marker lines, refusing a review not at the head.
- `kit/scripts/merge_bar.py`: merges a task PR into its integration branch only when `provenance.py` passes and the body
  check is clean, on the head sha with REST; refuses drafts and PRs into the default branch; retargets stacked PRs and
  deletes the merged branch where that is safe; then audits the landing (`--audit` alone: board, worktrees at merged
  heads, `__pycache__` in the kit folder, gone local branches). Exit 3 means merged with something to clear: never retry.
  `--specs` defaults to `.specs` under the working directory's repo root (#421).
- The playbooks, cards and review loop name both scripts where they said "until the kit ships it"; the final-pr template
  holds the five parts, an Evidence section and the fill markers; the Review example carries the `VERDICT:` and gates
  lines (#379, #421).

### Changed, R3 run 2 fixes (v160, #329, #402)
- A writer that finds the spec and the shipped code disagreeing writes a `## Decision needed` section and changes nothing;
  the run halts as `decision` with fixed reason text and the brief quotes the section (#395). Flagged lines in a quoted
  section are masked one by one, scanned after cleaning, instead of withholding the whole section (#399).
- A refused `Edit` or `Write` is never worked around: the writer names the file in a `## Decision needed` section and
  the run halts as `decision`, because the refusal can be the account's managed `ask` rule (run 2's `.sh` refusals were;
  `tests/live/box/permissions.sh` replays them, #307). Writers keep file modes; the Inspector blocks an unasked mode
  change. The writer report no longer asks for open questions.
- The box shell text says how to run a git-using gate on a copy without `.git`, and the Inspector is told the
  orchestrator's gates at the head decide (#396).
- Briefs use the roster's names and list `- rung: <rung>` (was `Rung:`); a PR's implementer line names every round's
  model, latest first (#399).
- `tests/live/factory/README.md`: the R3 run recipe, with holds cleared before a run and a delivered scratch-copy PR ported to
  specter at the bar (D1 (c), #397, #398; the cross-run trap is #407).
- The v090 and v110 specs say "the orchestrator" where they said "the Foreman".

### Changed, docs for the operating model (v151, #381, #382)
- README, PHILOSOPHY.md (principles 13 to 16), `docs/how-it-works.md`, the factory explainer, the roadmap and the deck now show the ten-role company, the escalation ladder and the learning loop. `docs/design/docs_diagrams.py` draws the org chart, the ladder, the learning loop, the cast, the flow and the roadmap; `check` verifies them (not yet in a gate, #389). `kit/docs/org-chart.html` installs with the kit.
- A stale-docs pass fixed GO.md, `docs/guardrails.md` cites, `docs/reference.md` and `kit/docs/upgrading.md` against `main`.

### Added, operating model (v150, #343, #359)
- The factory as a small company of ten roles: `kit/roles/README.md` holds the roster (tier, reports to, owns, never, seat today), an Aliases table for the retired names and the decision rights. Each role has a card that is its agent's brief; `kit/CHARTER.md` holds the mission, the principles and the mutual obligations; `kit/docs/org-chart.html` draws it.
- Seven playbooks: `goal`, `organize`, `escalate`, `final-pr`, `retro`, `rule-to-gate` and `gate-inspection`. Every playbook, old and new, names an `Owner:` role.
- `kit/scripts/org_check.py`, run by G4 with both orchestrator config examples: it fails when a role has no card, a card lacks a section, a playbook has no owner, a retired name comes back, or a runner's model is outside its role's tier (G3 section 37).
- An escalation rung per kind (`orchestrator/escalation.py`): build, inspection or operations manager, Board or Maintainer, printed in every brief as `Rung:`. `tripwire` and `guarded-task` are the Maintainer's.
- The Claude sub-agents `builder` and `inspector`; the runner keys `builder` and `inspector`, with `generator` and `reviewer` accepted as aliases for one release (a warning; setting both exits 2).

### Changed, operating model (v150)
- The Builder runs on light (`claude-haiku-5-5`) in both shipped configs. The Inspector stays on Opus for every task until the runner split (#370).
- A story gets an integration branch: task PRs merge into it at the bar (gates and a clean review at the head, Evidence, provenance) through a script, never an agent, and the Maintainer merges one final story PR. Agent credentials still cannot approve or merge into the default branch. Today the orchestrator opens every PR against the default branch (#368).
- Two fix rounds, then the Build manager, the Board and the Maintainer in turn; until v180 (above in this release) the code stopped every halt for a human (#369). A planned trust-layer change is built by hand on deep and inspected deep and adversarially; an unplanned one is a tripwire.
- Upgrade: an unedited `generator.md` or `reviewer.md` (card or sub-agent) is removed, and an edited one is kept with `install: kept <path>: edited since install; the role is now <new>`.

### Changed, R3 run 1 fixes (v140, #316, #317, #319, #323, #324, #325, #326, #342)
- A new `guarded-task` halt kind: a task whose spec declares a trust path as its own escalates to the Maintainer (#342).
- The builder gets the hygiene counts (#319); `hygiene.py` is passed `--specs` in specter (#323); the trust halt quotes the
  ratchet verdict (#324); the PR text comes from the task's REQ rows (#317); the box asks for `acceptEdits` and the
  journal records the mode (#326); review follow-ups in #325.

### Added, eval reports
- R1 full runs 1 to 3 of E1 to E5: run 1 failed on an E4 spec defect, runs 2 and 3 passed, so R1 passes (#152, #155, #156).
- R2 runs 1 to 3 on the sandbox and the R2 scorecard (#276, #284); R3 run 1 and run 2 on specter itself (#308, #394).

### Added, orchestrator
- Container runtime trial (#103, #123, docs #140): `"runtime": "container"` runs the agents in boxes and the gates in
  a gate container.
- Factory board, a live local page of runs: `board.py`, `board_view.py` and `board_queue.py` (#114, #119, #121, #126),
  with the retro board brief (#138).
- `kit/scripts/scan_text.py` (#116, v100 task 2), a prompt-injection tripwire installed into projects.
- Escalation briefs with a category and a Do-this action (#148); the run-setup and tool-use journal (#149); agents read
  the repo's standards (#146).
- `report_table.py` builds a run report's numbers from the journals (#165).
- Egress allowlist wired in (v120 task 3, #131): every container-runtime task runs its boxes on a per-run `--internal` network with no gateway address and IPv6 off, reaching out only through the relay (`HTTPS_PROXY`); the relay is checked before each dispatch, its refusals journaled as `egress` events after each, and removed at the end. A relay that does not start or dies halts `infra`. The open default bridge is gone. The relay caps its deny log at 1000 lines.
- `orchestrator/container/egress_relay.py` and the `egress_allow` config key (v120 task 2, #131): the CONNECT-only egress allowlist relay and its validator `egress.allow`, tested in process (G6 `egress`, o1).
- Box image `specter-box:0.2` (#226): base `eclipse-temurin:21.0.13_9-jdk-noble` (Ubuntu 24.04, python 3.12, git 2.43) replaces the Ubuntu 22.04 base whose python 3.10 could not parse `board_view.py`; `PYTHONDONTWRITEBYTECODE=1` baked in. Rebuild the image and re-seed `specter-box-m2`.
- A sandbox script under `tests/live/` (#225; v310 replaced it with the `.specs/kit` link): a clone of specter with the kit installed as `.specs/kit`, native Gates rows and G1 pins, so the factory can run on specter itself; selftest section 36.
- Ratchet-aware trust check (#223, D7): an edit to `.specs/spec-kit.json` that only lowers a `hygiene.pins` entry, drops one for a deleted or budgeted file (hygiene fails it if still over budget) or pins a new file under no budget (new = in the head git tree, not the base's), lowers or drops a `hygiene.long_lines` entry, or drops a `hygiene.functions` entry (R3 P1, #299) no longer halts as `trust path touched`; adding or raising any entry, budgets and every other edit still do (`orchestrator/ratchet.py`).
- `platform.bot_user_id` (#240): in platform mode the factory commits as `<bot>[bot] <id+bot[bot]@users.noreply.github.com>`, so GitHub attributes them and "unattributed changes" rulesets stop blocking the bot's PRs. Without the key commits stay `specter-run@localhost` and the journal gets one `warning`; offline runs are unchanged.
- `tests/live/github/factory_limits.py` (v090 task 6): the live check, run by hand on the sandbox, that the factory bot's token cannot approve, merge (before or after a maintainer approval), use the merges or Contents API on main, push to main, a non-`orch/` branch or a tag, or change settings; it records `refs/replace/`, Actions, the bot approving a maintainer's PR and the `head_ref_deleted` actor. One dated `PASS`/`FAIL`/`RECORDED` line per row; cleanup uses the maintainer's own login. `tests/live_limits.sh` tests its logic offline in G6.
- `orchestrator/platform_gh.py` and `task --plan <issue>` (v090 task 5): the platform adapter. The bot token is minted on the host by `platform.token_cmd` and kept in memory; `gh` and `git` children get `ENV_ALLOW` plus the token, `--repo` and an empty working directory, and git resets credential helpers first. Platform mode refuses the host runtime and an `env_pass` that names a token variable; a write checks STOP and `specter:stop` and is journaled. `app-token.sh` is the GitHub App example.
- Platform push and PR (v090 task 7): with `--plan`, `task` checks the sandbox is at the remote's `main`, scans every pushed commit's patch for either token, a runner's `env_pass` value, a token or private key shape, or `$HOME` (a tripwire, nothing pushed), pushes one refspec from an orchestrator-owned clone, and opens a PR (a draft when not ready) whose body is the screened `pr.md` plus a marker, with `$HOME` read as `~`. An existing branch or PR stops the run before any dispatch.
- Escalations, follow-ups and the plan comment (v090 task 8): with `--plan`, an escalation labels the draft PR `specter:escalated` and comments there, or opens a labelled bot issue when no PR exists; `advisories.md` becomes one `specter:follow-up` issue per PR, linked by a PR comment; one plan comment per feature on the plan issue is the claim, written before the first dispatch and edited in place. Every body goes through `task.pr_text`, reads `$HOME` as `~` and is cut under 65,000 characters; finds are by marker on list endpoints; a missing label exits 2 with the `gh label create` lines. `Platform.api` pins `repos/<repo>/` in the path.
- Resume (v090 task 9, #239, #157): `task --plan` reconciles the journal and the platform before any dispatch (`orchestrator/resume.py`): STOP, an escalated item, then creates the PR from the kept `pr.md`, adopts a bot PR whose marker matches, posts an escalation that never arrived, treats a dead or reused PID as interrupted, and starts afresh (a `reset` line) only when a listed maintainer, never the bot, closed the PR and deleted its branch or cleared the label. Anything unexplained escalates `unexpected` with no write; a ticked prerequisite counts only once its PR is merged.
- Escalation text (R2 run 1, #240): a long reason keeps its head and its tail around a `…` (a refused push no longer starts at `thub.com` or ends mid-URL), an infra fault names its next action from the failing step (ruleset and branch for a refused push, the branch for a failing `git branch`, "network: rerun when online", read only from the orchestrator's own `git push of <branch> failed:`, `git branch <branch> failed:` and `gh ... failed` prefixes, so push and gh failures only), and when the escalation post fails the plan row reads `escalated (post failed: ...), rerun posts it` instead of `claimed`, as a soft write whose own failure is a journal line.
- PR text (R2 run 1, #240, #141): the PR body opens with `### What and why` (the spec's Why or intro, the task line, a link to the spec folder, all screened); the PR title is the task's own words plus `[<feature>/<n>]` (kept in `runs/<id>/pr-title.txt`; resume finds the PR by its body marker, never the title; a flagged task line keeps the old `orch: <feature> task <n>`); `gates.py` quotes the last meaningful line of a passing gate (no blanks, `[INFO] ----` or `====`, and not a line `scan_text.py` flags, such as jqwik's notice that the screen withheld); each task's pass list is `done-<n>.md`, no longer one `done.md` overwritten by every task.
- What and why cut (R2 run 2, #240, #275): the problem statement is cut at a sentence end under 600 characters, else at a word with `…`, no longer mid-sentence; a first paragraph over the cap is cut, no longer skipped for a later one or the "No problem statement" text.
- `orchestrator/`: `specter_run.py plan` and `task` run one spec task at a time, offline, in a sandbox clone: a pass list, then the generator, then gates from a trusted base copy, then fix rounds (generator, generator, planner, escalate; cap 7), then a fresh-context review parsed fail closed, then the PR text, and a push to a local bare remote only. Gate G6 runs its selftest. Host mode detects a buggy or over-eager agent; stopping a hostile one needs the container runtime.
- `docs/overview/factory.html`: a visual explainer of the factory.
- `kit/playbooks/parallel.md`: remove worktrees after landing.

### Added
- One specter look (#259): `docs/design/style.md` sets the night-sky tokens, the type (serif, Architects Daughter
  embedded as woff2 under the OFL, system sans, mono), the two-pass sketch pen and the star vocabulary;
  `docs/design/tokens.json` is the one token source and `specter_style.py` the stdlib helper that also generates
  `diagram-template.svg` for GitHub. `tests/shots.sh` takes 1280 px and 390 px evidence screenshots of a page, an SVG
  or GitHub-rendered Markdown, in a pinned Playwright container (or a host Playwright set up on purpose).
- Review findings become checks (#251): `kit/scripts/guards.py` removes each `# guard: NAME=value` protection in a scratch copy (an `if` becomes `False and (...)`, so its branch never runs) and fails when its named case stays green, on changed lines by default (G6 runs it); G6 sweeps every recorded argv, run output and journal for the fake secret values; `orchestrator/srclint.py` flags a broad except that can swallow Stop or Halt, a child env copied from `os.environ` or a subprocess call with no `env=`, and `write=False` outside platform_gh's read helpers. `docs/retro/lessons.md` maps each finding to its check or checklist line.
- Trade-offs in every feature design: `kit/templates/feature/design.md` gains a `## Trade-offs` section (the chosen
  option first, then do-nothing and alternatives, with gains, costs, ops impact and why not; fit and verdict;
  reversibility and a fitness function), `new-feature.md` and the tasks template carry a settled decision's options
  into it, and `spec_lint.py` WARNs (exit code unchanged) when the design of a feature not Done or Dropped has no
  `##`/`###` Trade-offs heading outside a fence.
- `kit/scripts/hygiene.py` (v110 task 5): size budgets as a ratchet (a file over its budget is pinned at its exact
  size, so it may only shrink and its pin follows; a new file gets its budget), an 80-line Python function budget with a named exception list (each listed
  function carries a `shortcut:` comment), a ratchet on lines over 160 characters, and the `VAR=x func` shell lint
  (advisory inside a subshell). Configured by `hygiene` in `spec-kit.json`; does nothing until run. Specter's G1 now
  checks every shell file through `find … -exec` (no `.git` needed, names with spaces survive, 0 files fails) and runs
  hygiene.py; `tests/agents_gates.py` checks AGENTS.md's G1 to G4 and G6 rows call `tests/gates.sh`.
- `tests/selftest.sh` is split (v110 task 7, #176) into `tests/lib.sh` and `tests/sections/*.sh`, sections moved
  verbatim and sourced into one shell; `tests/sections.order` pins the section ids in run order and the runner fails if
  they drift.
- `spec_lint.py --cites` (#159): `path#symbol` resolves to exactly one definition line (FAIL "symbol not found" or
  "ambiguous symbol"); the playbook's `` `path` (lines a-b at `<sha>`) `` form is counted as pinned and never resolved;
  in a feature not Done or Dropped, a line citation into a file its design's Touches name, or into another feature's
  spec, WARNs. Specter's own specs no longer cite by line into a file the v110 pass edits (7 by symbol, 32 pinned).
- `kit/scripts/track.py` (#127): `track.py <issue> <status>` sets the `status:` label and the GitHub Project board column in
  one call, adding a missing issue to the board, and changes nothing when the repo lacks a status label; `--audit` lists
  label, board and blocker mismatches (GitHub's blocked-by links first) and exits 1 on any.
- `kit/scripts/provenance.py` (#137): `provenance.py <pr>` exits 0 only when the PR body agrees with git: its `### Gates`
  block (`ready.py`'s check, every gate `pass`) is for the head, and the head is its `- reviewed at:` SHA or that SHA plus
  clean merges of the base (gh's `baseRefOid`) alone. It catches drift after a review, not a false claim in the body.
  A PASS prints the full head for `gh pr merge --match-head-commit`.
- `### Review` block: an optional `- reviewed at: <sha>` item; `ready.py` refuses one that is not a sha, and the
  orchestrator writes it.
- `kit/scripts/sort_diff.py`: sorts a change into hot, logic and mechanical files, prints a `### Where to look` block
  with hot-spot line ranges. Config keys `hot_globs` and `generated_globs` are read at the base; it fails closed. Only a modified file can be mechanical
  (an added file is logic), "imports only" holds for java, kt, scala, groovy and cs, a mode change is always logic,
  and the docs run it from the trusted base copy.
- `### Behaviour` and `### Where to look` PR blocks in the kit docs and templates. `ready.py` does not require them yet.
- `spec_lint.py` WARN `steering_max_lines` (default 200) when a steering file, the root `AGENTS.md` or `CLAUDE.md` passes the line budget.
- Eval goal E6: five planted-bug patches to measure the reviewer's catch rate.

### Security
- The orchestrator scans the whole PR text before it is final (#163): Behaviour bullets, file paths, the tier text and
  the reviewer's rows were agent-written and unscanned. Every line `scan_text.py` flags (no allow-list) or that holds a
  well-known token shape reads `(agent-directed text withheld)`, other unsafe characters read `?`, the journal's `pr`
  event counts them as `withheld`, and a scanner that does not load halts as a decision. `ready.py` judges the screened
  text, and `pr.md` is the one text a later post step reads. Acme's G3b label no longer trips the scanner.
- The review parser fails closed on decorated verdict rows (#209): a blocker row written as `1. | blocker |` or
  `| _blocker_ |`, with no leading pipe (`blocker | a.py:1 | ...`) or as `| blocker (critical) |` outside the table was
  dropped and the review passed. Now any line outside the table with a pipe and the word `blocker` or `advisory` halts as
  a malformed review, and `_`, `*` or backticks around a table row's severity are stripped (pr.md carries the clean row).
  Cells split on unescaped pipes only, so `\|` in a cell stays one cell.
- `ready.py` applies the same rule to a PR's `### Review` block (#211): a blocker row written as `1. | blocker |`,
  `- | blocker |`, `> | blocker |`, indented, with no leading pipe or as `| P1 blocker |` was skipped and the PR could be
  ready. Now any pipe line in the block naming `blocker` or `advisory` that is not a parsed table row is not ready
  (`malformed review: N verdict rows in the block, M in the table`), and `| _blocker_ |` reads as a blocker.
- `ready.py` reads the whole `### Review` block (#218): it ended at any line starting with `#`, so a blocker under a
  `#### Found in round 2` sub-heading or after a `#2 is the last round:` line was dropped and the PR could be ready.
  Now only a level 1 to 3 heading ends the block, and a block without the six-column verdict table header is not ready
  (`review has no verdict table`, REQ-V060-13).
- `ready.py` no longer drops verdict rows the reader still sees (#232): a blocker row after a level 1 to 3 heading that
  ends the `### Review` block (a pasted `## Review at fix round N` log) was skipped; now a line after the block whose
  first cell, after any `-`, `*`, `+`, `>` or `1.` markers, is `blocker` or `advisory` is not ready (`verdict row
  outside the ### Review block`). A fence of four backticks closed on an inner run of three, and an info-string line, a
  ```` ```x``` ```` inline span or a fence indented four spaces or a tab counted as a fence, so `visible()` hid rows
  GitHub shows; a fence now opens with at most three spaces of indent and closes only on a run of its own character at
  least as long with no info string. Known limits (a `shortcut:` in `check_review`): a verdict table above
  `### Review`, `| P1 blocker |` after the block, an unclosed fence inside a list item, and a list item's fence
  opened at 4+ spaces but closed at 3 or fewer.
- The Foreman's injection screen fails closed (#172): when `kit/scripts/scan_text.py` does not load, `specter_run.py task`
  halts as a decision (`the injection scanner did not load (kit/scripts/scan_text.py): report withheld`) before any
  reviewer reads a report, and pr.md's gate lines and escalation.md's proposed fix are withheld. The loader moved to
  `orchestrator/scan.py`; the board page keeps failing open.
- One character class, `scan_text.UNSAFE`, built from scan_text's own classes (C0, C1, U+2028/2029, the invisible
  characters including U+061C, bidi controls, tag characters), replaces those characters with `?` in what
  `sort_diff.py` (`### Where to look`), `tiers.py` (`- set by:`) and `ready.py` (every text-mode line, so PR-body
  targets and row labels too) print. `escalation.clean` keeps an equal copy, checked by G6. A `scan_text.py` without
  `scan`, `parse_allow` or `redact` counts as not loaded.

### Changed, docs look
- The README's pictures finish the specter look (#259): `go-flow.svg` and `daily-loop.svg` get their animation back (steps light in turn, a dot walks the loop; still and complete under `prefers-reduced-motion`), and now match `GO.md` and the factory (the daily loop shows the by-hand path and the factory path); `factory-line.svg` gains a dot walking the line. The spec report page (`spec_report.py`) takes the tokens and system fonts, and its screenshot and the terminal screenshots in `docs/overview/` are redrawn from captured output with `docs/design/terminal_shot.py`.

### Changed, orchestrator
- `tests/gates.sh --docker` runs G3 and G6 side by side in the one container (own temp dirs, memory cap 4g), their output printed whole after G1, G2 and G4; a full run drops from about 190 s to about 140 s (#259). `board_model` imports `stream.USAGE` instead of keeping a copy (#264). A gate with no result file now fails the run instead of passing it.
- `gates.py` opt-in lanes: `"gates_parallel": ["G3", "G6"]` in `.specs/spec-kit.json` runs those rows together (default: in order); the `### Gates` block keeps table order, a lane with no result is a FAIL, and a lane that fails still lets the rest of its group finish. Specter turns it on for G3 and G6 (#259).
- `orchestrator/task.py` split into stations on a line (#259 step 1, v110 tasks 12 to 14): `prepare`, `passlist`, `build`,
  `gaterun`, `review`, `assemble`, `publish`, `escalate` and reconcile in `resume.py`, over shared `halt`, `stream`,
  `workspace`, `record` and `dispatch`; `task.py` keeps `run_task` and the fix-round loop. A pure move: no behaviour change,
  and the `task.py` size pin is gone.

### Fixed
- `install.put_block` and `install.drop_block` round-trip a file that ends in a lone CR (no `\n`) byte for byte, so install and uninstall keep it (#206).
- `gates.py` quoted a passing gate whose every line the scanner flags as that flagged line; it now says `exit 0`, as v100 section 29b specifies (v160 task 8, #395)
- `ready.py` reported a real file with a non-ASCII name in a `### Verification` line as "symlink or not a file" or "missing at the head", because git quoted the path; both listings now use `-z` (#200).
- `gates.py` and `guards.py` set `sys.dont_write_bytecode` before loading a sibling script, so running them never leaves a `__pycache__` in the kit folder (a trust path: the orchestrator escalated on a `scan_text` `.pyc`, #240). Selftest section 11 runs both with `PYTHONDONTWRITEBYTECODE` unset and asserts no bytecode appears.
- `--uninstall` kept no copy of an agent, skill, Cursor rule or pre-commit hook you had edited (v110 task 4, #173). It
  now removes such a file only when its bytes equal its `.specs/kit/MANIFEST` row and lists the others under
  `Kept (edited)`. With no MANIFEST it deletes none of them: each moves to `.specter-uninstalled/<its path>`, the hook
  to `.specter-uninstalled/git-hooks/pre-commit`. Install records the hook in MANIFEST; a hook with no row is removed
  only when it equals the kit's copy. A re-install backs up an edited hook to `.specs/kit.bak-*/project/git-hooks/`.

### Fixed, orchestrator
- Sub-numbered task ids (11.1) are refused, where the task-line parser read 11.1 as task 11 (#297, #298).
- #224: under the selftest's fake docker (G6 inside the gate container, with the real 196 MB acme m2 cache), PREP's copy no longer dies of SIGXFSZ (rc 153) on the 10 MB file-size limit: it lifts the limit for the copy and restores it before the gates start. In a real container the protection stays the docker client's output cap.
- #240 (R2 run 1, E3): `spec_lint --cites` resolves a bare file name to the project's file when the only other match is an installed kit file
  (`.specs/kit/...`, such as a template of the same name); two project files still report "ambiguous (use the repo-relative path)".
- #240 (R2 run 1, E4): a dispatch that exits non-zero with a clear network error in its output (EAI_AGAIN, ECONNRESET, ETIMEDOUT, DNS, an
  API 5xx or 429) is run once more after a short wait (20 s; `SPECTER_RETRY_WAIT_S` overrides). The retry is journaled (`dispatch_retry`),
  counted and costed as a dispatch; any other failure escalates as before.
- #240 (R2 run 1): `tests/live/github/factory_limits.py` also pushes a nested `orch/<name>/task-1` branch, which must be allowed; a ruleset
  that refuses the factory's real branch shape is a FAIL. Not run live here.
- #240: a rerun after a refused push no longer escalates `git branch failed: ... already exists`. The branch the first
  attempt left in the sandbox is reset to the new head when the remote does not hold it; one the remote holds is never forced.
- #245: a configured reviewer model whose tier is below the label's (a sonnet reviewer under a critical label) now
  halts as a decision before the reviewer is dispatched, instead of spending a review and opening an
  under-reviewed PR. An unknown model family still proceeds, as `ready.py` warns on it.
- #142: the PR's `### Review` block writes `- reviewer: <model> (<tier>)`, the tier of the configured
  reviewer model (opus deep, sonnet standard, haiku light), so `ready.py`'s tier check sees the real tier.
- v110 task 2 (#171): a cost or token count past float range (a 400-digit int) in the agent CLI's result line is
  dropped instead of escalating as an internal error (`num` now lives in `orchestrator/stream.py`). A fix round sends
  only the last gate output, its last 64 000 bytes read with `errors="replace"`, and the planner's diff is cut at
  200 000 bytes with a `[diff cut at 200000 bytes]` line, so a huge or non-UTF-8 output no longer floods the prompt or
  fails the run. The board builds at most 50 runs and is rendered only on events that start a run or an agent step
  or close a step.
- The Foreman's own git calls no longer start background maintenance: from 100 loose objects, git 2.54's repack wrote
  `info/refs` after a round commit and tripped the Foreman's own gitdir check.

### Known limits
- E6 ran on 2026-11-29: the reviewer caught 5 of 5 planted bugs on both runs, with 0 false blockers
  (`docs/evals/2026-11-29-acme.md`). That sample is too small to change a rule; the maintainer decides.
- A hot spot does not block auto-merge, and `ready.py` does not enforce the two blocks yet.
- R3 is at 14 of 20 (#329 open). On the host runtime agents still load the operator's user-scope `CLAUDE.md`; the
  container runtime gives them a clean HOME.

## [0.12.0] - 2026-11-25

Safe incremental upgrade (v075) and the platform layer's first slice (v080). The platform layer is off unless
`spec-kit.json` sets `layer: platform`; single-repo projects see no change.

### Added
- Platform layer, first slice: the `layer` and `members_root` config keys; `system/repos.md` and `contracts.md`
  templates; `spec_lint.py --members`; platform features resolve member REQ ids, with ambiguity FAILs; cross-repo task
  lines with `after:` and children.
- `.specs/kit/MANIFEST`: what specter wrote, as blob ids, so an upgrade knows what you edited.
- `.specs/kit/docs/upgrading.md`: one block per release since 0.4.1 with the manual `action` and optional `key` lines.
- An upgrade report (also in `install.sh --dry-run`): kit files added, changed and removed, config keys you can add,
  missing steering templates, and the `action` lines for the versions crossed.

### Changed
- An upgrade backs up every file you edited to `.specs/kit.bak-<old>/` before replacing it; without a MANIFEST or a
  `v<old>` tag it backs up everything that differs from the new kit.
- New config keys are listed, never written. A missing `project-profile.md` is reported, not reseeded.

### Known limits
- A missing member checkout is a WARN, not a FAIL.
- G4 to G14 of the platform layer are not done.
- The live GitHub test, eval E2 to E5, #73 and #78 are still open.

## [0.11.0] - 2026-11-25

Live and eval (v070). Human `none` is still off in every known repository. This release closes the paths the 0.11.0
security reviews found to reach it without a human, and adds the kit to test the recipe on a hosted repository and an
eval set to measure the loop.

### Security
- The commit-graph is off for every repository call: a forged commit-graph file could hide a parent, as a graft does.
  Found by the v070 reviews.
- A hidden submodule bump could reach `none`; diffs now see every gitlink. Fixed; the advisory is published with this
  release.
- Fork PRs never reach the auto-merge job.
- CRLF and aliased LFS pointers, symlinks, filtered paths (`filter=` attributes) and attribute files are guarded: each
  counts as over the cap or is `spot`.
- A PR title or a commit carrying `Human-Findings:` is refused for auto-merge.

### Added
- Byte cap: the optional `Max bytes` Evidence column (default 4000), with LFS pointer and filter detection.
- `kit/templates/github/specter-auto-merge.yml`: the step 5 recipe as a workflow template.
- `tests/live/github/`: a sandbox kit to run the recipe against a real GitHub repository.
- `examples/acme-shop/eval/`: an eval set (goals E1 to E5 and the run procedure) for the acme-shop example.
- G5 in a container: `tests/acme-build.sh --docker` builds acme-shop without Maven or a JDK on the host.

### Changed
- Evidence is keyed by the Tiers rows from the commit's tier down, plus the guarded globs.
- Human zeros count again in evidence.
- `tests/gates.sh --docker` copies tracked and unignored files only.
- `AGENTS.md` carries a generic "pick up and continue" resume rule.
- A failed re-check revokes a live approval; the eval sandbox is safe to run.

### Known limits
- The GitHub recipe is still not run live. Human `none` stays off until it is verified on a live host.
- GitLab stays an untested sketch.
- Switching off the commit-graph needs git 2.31 or newer (older git ignores the setting). The filter-attribute check
  needs git 2.40 or newer; older git marks every `none` change `spot`.
- The eval's reviewer is of the same model family as the implementer, so its findings are correlated.
- Round 3 of the security review left four advisories, which must be fixed before any repository turns `none` on (#73).

## [0.10.0] - 2026-11-25

Trust-layer hardening (v061). Human `none` is still off in every known repository; this release closes the ways the
0.9.0 reviews found to reach it without a human, and makes it apply only to small changes.

### Security
- Human `none` holds only when the label's base is the `merged_ref` tip: a PR behind it is `spot (base <sha7> is behind
  <ref>: update the branch)`, so a demotion or a tighter threshold on the trunk reaches PRs already in flight. Found by
  the 0.10.0 deep review; the advisory is published with this release.
- A ref is refused when another listed ref differs from it only by case (NFKC, casefold, upper, as NTFS and APFS fold),
  or when a symref's target is not listed under its exact name: a pushed `MAIN` shadowed `origin/main`. The recipe
  fetches `merged_ref` with an explicit refspec.
- `--evidence` ignores `refs/replace` and grafts (`GIT_NO_REPLACE_OBJECTS=1`, `GIT_GRAFT_FILE` set to a path that never
  exists), so a local object cannot hide a revert.
- A symref to a `.../HEAD` ref is refused; a full commit id is accepted only at the repository's hash length.

### Added
- Human `none` only within a size cap and a trivial review: at most 3 files and 50 lines by default (optional `Max files`
  and `Max lines` Evidence columns), tests only added (a deleted, edited, `chmod`ed or retyped test file, or any
  `conftest.py` or `__init__.py` change, is `spot`; default test globs are the usual test folders and names
  (`tests/`, `__tests__/`, `spec/`, `*_test.*`, `*.spec.*`, `test_*`, `conftest.py`…), or a `## Tests` section), a binary file or a gitlink counts as over the cap, and the reviewer writes `- complexity:
  trivial` (anything else, a missing line or a repeated one bars it). `ready.py` runs the same check.
- `kit/playbooks/parallel.md`: run several agents on one feature (batches of at most 3, a worktree base check, unique
  temp files, red first, land with `cherry-pick` and check its exit code, one gate run on the tip, stop leftover runs,
  no polling loops). A retro step in the review loop turns a mistake into a lessons line and the check that catches it.
- `kit/scripts/readme_check.py`: a README check any project can run (links, images and anchors resolve, alt text, a
  line cap, required sections in order, a word denylist; settings under `readme` in `spec-kit.json`).
- `kit/templates/SECURITY.md`, offered by setup for a public repository without one.
- Setup asks whether the machine inspects every process launch and, on yes, wraps heavy Gates rows in a container; the
  note says some runtimes (Colima) share only `$HOME`.
- "Pick up and continue" in `next-task.md`: read the `▶ Resume here` block and the pinned plan issue, run the next task.
- Specter runs its own trust layer: `.specs/steering/autonomy.md` (trust-layer files on Human `required`),
  `.specs/steering/lessons.md`, `SECURITY.md` with private vulnerability reporting, `tests/gates.sh` (G1 to G4,
  `--docker` in a container) and a local `.githooks/pre-push` hook. No CI was added.

### Changed
- `--evidence` reads its thresholds from the profile at the `merged_ref` tip, counts a commit only under the tier row it
  was labelled with (`- relabelled: <n>` for the rest), reaches every commit a revert or `Fixes:` names, and refuses a
  commit with an unreadable date (exit 2 with its sha).
- A `none` merge carries no `Human-Findings:` (nobody writes it for the human): a `0` on it is ignored, a value above 0
  still counts, and a `none` tier no longer holds for missing trailers.
- `section()` skips fenced code and HTML comments (an unclosed comment hides the rest of the file); Knowledge is read raw.
- `ready.py`: model family variants (`claude-…`, `anthropic/…`) are one family; a repeated `implementer:`, `reviewer:`
  or `complexity:` line is not ready. A profile that is not UTF-8 is refused with `<profile> at <sha7>: not UTF-8`.
- Review-loop step 5: the GitHub approver is an App whose key lives in a default-branch-only environment, never
  `GITHUB_TOKEN`; it approves with `commit_id=<head sha>`, merges with `--match-head-commit`, re-reads the head and
  withdraws on a move, one job per PR (`cancel-in-progress: false`), fetches full history with the explicit refspec, and
  names all five `none` conditions. The GitLab bullet is an untested sketch (a trusted project, `sha=`,
  `resource_group`).
- `spec_lint.py` exits 2 when `--specs` is not a directory (it printed `0 FAIL` and exited 0); a refused `origin/HEAD`
  fallback says why.
- `tests/selftest.sh`: section timings, `SELFTEST_ONLY` (an unknown name exits 2, a partial run is not a pass in
  `gates.sh`), copied fixtures, no clock or locale in the output.
- README rewritten: the problem first, the trust layer, where specter is going, decisions and limits.

### Known limits (follow-ups in #40)
- The step 5 recipe is written from the platforms' documented settings, not run live. Human `none` stays off until it
  is verified on a live host.
- "Small" is files and lines, not bytes: a one-line minified file or an LFS pointer passes the cap. An added line can
  still disable a test; the reviewer's `complexity:` is the backstop.
- On a `none` row one human finding in the window is a breach whatever the threshold (human zeros on `spot` merges are
  dropped). A stricter row narrowed by a human leaves its files on the lowest tier with that tier's evidence.
- Commit-graph files can carry parents the way grafts do (local `.git` write needed, as for grafts).
- `.githooks/pre-push` is a local habit: `--no-verify` skips it, and it is on only after `git config core.hooksPath
  .githooks`.

## [0.9.0] - 2026-11-24

### Added
- Review-loop step 5 branches by the label's Human value: `required`, `spot`, and `none` as a platform recipe: branch
  protection requires one approval on every PR, dropped on a new commit, and the Gates as required checks; a
  non-required job runs `ready.py --range <base sha>...<head sha> --pr … --auto-merge` from a trusted worktree of the
  base and, on exit 0 only, approves with a non-agent identity and enables auto-merge. The merge queue re-runs the
  Gates, not `ready.py` (its commit and rules checks are for the PR). One concrete line each for GitHub and GitLab.
  Nothing in the kit merges.
- `ready.py --auto-merge`: exit 0 only when the verdict is `ready`, the reported human is `none` and there is no
  warning (a missing `rounds:` line, a Gates row not in the base's table, a reviewer below the label's tier), else exit
  1 with `auto-merge: no (<why>)`; `--json` has `auto_merge`.
- Fix-round cap: at most 2 fix rounds per task (worker retry, then the planner), then the task goes to the human with
  both outputs. The `### Review` block carries `rounds: <n>`; `ready.py` says `not ready` above 2 or for a malformed
  value, warns when the line is missing, and `--json` has `review.rounds`.
- `tiers.py --evidence` prints `demote: <file>:<line> Human <cur> → <one step stricter>` under a tier in `breach`
  (`required` says already required) and `--json` has `demote` per tier. The profile is still a human edit.
- `kit/docs/pipeline.md`: triage, implement, review, merge and evidence mapped to the playbooks and roles, what each hands
  on, and when the human enters (spec approval, the fix-round cap, a disputed finding, the tier's Human value, a
  guarded path, `Deploy impact`, a `demote:` line). The queue is the host's; the kit ships no orchestrator.

### Changed
- `tiers.py` label: Human `none` survives only on the lowest Tiers row with every guardrail declared and the tier
  `eligible` in `--evidence`; otherwise `spot`, with `- human: none → spot (<why>)` and `reasons` in `--json`. A failing
  evidence read fails closed to `spot`; so does a run with no `merged_ref` or `origin/HEAD` (the history would be the
  change itself). The label and `ready.py` read the Evidence thresholds from the profile at the base, never the working
  tree (`tiers.py --evidence` still reads the working tree). `labels_only` is `false`; the `- autonomy:` line states what the Human value means.
- `tiers.py` guards the profile at the `--file` path too, so an edit of it takes the last tier.
- `ready.py` reads a `rounds:` list item in any Markdown spelling (`*`, indent, case, `rounds :`); a rounds item that does not parse is not ready.
- `ready.py` reports Human `none` as `spot` on the same rules as the label, and when reviewer and implementer share a
  model family (exit code unchanged).
- Guardrails template: row three is now "every PR needs an approval, dropped on a new commit; only the `ready.py
  --auto-merge` job's identity approves a `none` PR", and row six also bars agents from creating tags and
  `refs/replace/` refs. An existing profile keeps its old wording and stays declared: update both rows, check the
  platform does what they say, and re-date them. acme-shop's rows are re-dated 2026-11-24.

### Security
- Refs resolve to full names. `merged_ref`, its fallback (now spelled `refs/remotes/origin/HEAD`) and each `--range`
  end must name exactly one branch or remote-tracking ref (or `HEAD`, or a full commit id for a range end): git's own lookup
  takes `refs/tags/<name>` first, so a pushed tag `origin/HEAD` or `origin/main` stood in for merged history or moved the
  range base, and earned `none`. A tag or an ambiguous name is refused: the label says `spot` (`evidence: merged_ref
  … is ambiguous`), `tiers.py --evidence` and a bad `--range` end exit 2, staged mode takes the last row, and
  `spec_lint.py` skips that ref with `WARN merged-work check skipped in <repo>: merged_ref …`, and `spec_report.py`
  skips it. The staged note names the full ref (`merge base with refs/heads/main`).
- A `refs/remotes/<remote>/HEAD` counts only as a symbolic ref: a pushed branch named `HEAD` lands there as a plain
  ref in a CI fetch and stood in for merged history. A short sha is no longer a `--range` end (git looks it up as a ref
  first, and a loose tag can shadow it on a case-insensitive disk): pass full commit ids.
- The label and `ready.py` refuse evidence whose history holds any commit of the change (`evidence: <ref> contains the
  change`), so an `origin/HEAD` pointing at the PR branch earns nothing.

### Known limits (open in `.specs/features/v061-trust-hardening/`)
- `none` is earned from declarations and trailers: who writes `Human-Findings:` on an auto-merge is open (v061 task 8).
- The step 5 recipe is written from the platforms' documented settings, not run live; keep the approver identity out of
  reach of the PR's own jobs and approve the checked sha only (v061 tasks 11, 12).
- A hand-made symref chain (`origin/HEAD` → another remote's plain `HEAD` ref) and a 64-hex range end in a SHA-1 repo
  are still read; neither comes from a git command or a platform event (v061 task 13).
- The slice 3 evidence advisories (thresholds at the working tree for plain `--evidence`, fenced sections, rebase
  merges, renamed tiers, the idle-gap window, bad dates, `refs/replace`) are v061 tasks 1-7.

## [0.8.0] - 2026-11-23

Slice 3 of staged autonomy: guardrails and evidence. The profile records what the platform enforces, and
`tiers.py --evidence` says from merged history which tier has earned more autonomy. Still labels only: nothing
merges on its own yet (that is slice 4). Re-run `install.sh` to get the new script version.

### Added
- Autonomy profile `## Guardrails`: `| Guardrail | Enforced by | Verified |`, eight template rows (protected default
  branch, Gates as required checks, human review on `required` paths, agent credentials that cannot approve or merge,
  agent permissions from the host's configuration, history and review records agents cannot edit, untrusted-text
  agent jobs read-only and without secrets, chores from a clean clone). A row is declared when Enforced by names
  something (not `-`, `—`, `–`, `?`, `tbd`, `todo`, `n/a`, `na`, `none` or `pending`, any case, trailing `.` ignored)
  and Verified is a `YYYY-MM-DD` date that is not in the future. `tiers.py --check` lists each row.
- Autonomy profile `## Evidence`: `| Tier | Window (days) | Min merged | Max reverted % | Max escaped % | Max human-caught % |`,
  shipped as placeholders (no tier is eligible until you set numbers; suggested numbers in a comment). A Max of `-`
  is not checked.
- `tiers.py --evidence [--json]`: reads first-parent commits on `merged_ref`, labels each with the profile as of its
  parent, and prints per tier `eligible`, `hold (<why>)` or `breach (<metric> x% > y%)` with the counts. Reverted is a
  later commit whose change set has `This reverts commit <sha>` naming one of this commit's; escaped the same with a
  `Fixes: <sha>` trailer; human-caught a `Human-Findings: <n>` trailer above 0 or not plain digits, as a rate over the
  merges that carry one (`human-caught <c> of <k> (<pct>%)`). The window is by position: from the tip down to the
  oldest commit dated inside it, whatever the dates above it; a future date never sets it. Too few merges, placeholder
  thresholds, fewer trailered merges than max(Min merged, 1) or a shallow clone is a hold, never a pass; a change set
  git cannot read is exit 2. Commits whose parent has no profile are left out and counted. It edits nothing.
- `kit/playbooks/sync.md` § Trailers and review-loop step 5: write `Human-Findings: <n>` on every merge (`0` when
  none) and `Fixes: <sha>` on a fix for an escaped defect.
- acme-shop declares all eight guardrails and sets evidence thresholds. Selftest case 13c (guardrails, evidence).

### Changed
- A tier whose Human is `none` is labelled `spot` while any guardrail row is undeclared or the section is missing;
  the `### Risk tier` block adds `- guardrails: …` (`, none → spot` when downgraded) and `--json` a `guardrails`
  object. A 0.7.0 profile without Guardrails therefore labels `none` tiers as `spot`; `ready.py` reports the same.
- Setup Phase 5 keeps Guardrails and Evidence; it fills a guardrail row only with what the user names, and dates it.
- `kit/docs/chores.md` points to guardrail row eight.

### Known limits (`shortcut:` in code and design)
- Guardrails are declared, never probed: specter cannot see branch protection or CI permissions.
- `--evidence` runs one git log and labels each commit separately, no cache; slow on windows of thousands of merges.
  `Human-Findings:` and `Fixes:` are read as written; their honesty is the human's and the platform's review record.
  `Fixes:` and reverts match any commit a merge brought in. A recently dated commit deep in history widens the window
  down to it (merged history is guardrail row one's to protect).
- Open from the confirmation review (tasks 19e-19g): a `refs/replace` ref in the clone can hide a revert, so run
  `--evidence` in a clone without `refs/replace/*`; a commit with an unparseable date crashes it (exit 1); after an idle
  gap of a full window, the oldest backdated commits in the window can drop out with their reverts.

## [0.7.0] - 2026-11-22

Slice 2 of staged autonomy: every change gets a risk tier and one readiness verdict, and reviews follow a contract.
Labels only: nothing merges on its own yet (that is slice 4). Re-run `install.sh` to get the new scripts.

### Breaking
- `gates.py`'s `### Gates` block changed. Rows read `- <label>: pass (<last line>)`, `FAIL (exit N)` or `not run`
  (they were `- <label>: <last line>`); a last line `- verdict: ready (N passed)` or
  `- verdict: not ready (F failed, R not run)` follows; a red run prints the block on stdout too, so "stdout not
  empty" no longer means green. `commit:` is read after the gates run, and a run that changes `git status` or the
  diff against `HEAD` adds `- tree changed during gates`: gitignore gate output. Exit codes are unchanged. Scripts
  that grep the block must change, and a 0.6 PR description fails `ready.py`.
- The review verdict table is `| Severity | Location | Evidence | Trigger | Consequence | Fix |` with `blocker` or
  `advisory` only. A blocker with an empty cell is advisory (a follow-up); a non-empty Location that is not
  `path:line` is not ready. A 0.6-style `major`/`minor` row makes `ready.py` say not ready.
- Tiers and guarded globs are relative to the repository root. A 0.6.5 profile written relative to a subfolder's
  `.specs/` parent no longer matches and fails closed to the last tier: add the subfolder prefix.

### Added
- `kit/scripts/tiers.py`: `--check` validates the Tiers table of `steering/autonomy.md`. Label mode labels the staged
  change (a preflight) or `--range A...B` (binding) from the profile at the base: the merge base of the range, or for
  staged files the merge base with `merged_ref` as committed at `HEAD`; with no merge base every file takes the last
  tier (`- base: HEAD (no merge base: last tier)`). Set `merged_ref` in `spec-kit.json`. The strictest file sets the
  tier. Paths and globs are compared under NFKC and a full case fold (what APFS and NTFS fold). Guarded paths always
  take the last row: `AGENTS*.md`, `CLAUDE*.md`, `GEMINI*.md` at any depth, nested `.claude/` and `.cursor/`,
  `.github/*instructions*`, skills folders, other agents' rules files, CODEOWNERS, Knowledge targets,
  `.specs/README.md`, `.specs/steering/`, `.specs/kit/` (`tiers.GUARDED`). Prints `### Risk tier` (with a `- base:`
  line) or `--json`.
- `kit/scripts/ready.py`: reads the PR text (untrusted: parsed, never run; blocks inside HTML comments and code fences
  are ignored) and says ready only when the head's Gates table equals the base's row for row and every row passed,
  the block's commit is the head (`+dirty` while files are staged) and no gate changed the tree, one `### Review`
  block names implementer, reviewer and `rules: <base sha>` with no open blocker, and every `### Verification` line
  names a defined REQ and a regular file at the head. A change to the Gates table is never ready: it goes to the
  human. Same-family reviewer and a reviewer below the label's tier are warnings. Prints `### Readiness` or `--json`.
- Run both from a trusted copy of the base, never from the PR's own `.specs/kit/`:
  `git worktree add --detach /tmp/specter-base <base>`, then
  `python3 /tmp/specter-base/.specs/kit/scripts/ready.py --specs .specs --pr /tmp/pr.md` (staged, before the
  commit: a preflight), and after the commit rerun `gates.py` and use `--range <base>...HEAD --pr /tmp/pr.md` (the
  binding check). The first upgrade to 0.7.0 runs the scripts from the specter release checkout. Ready means the
  declarations agree with the base's rules and the head commit; it does not prove the gates ran.
- Decisions log: an optional `Checked by` column; a gate it names must be a row of the Gates table (lint FAIL).
- Autonomy template: a Tiers section with three suggested tiers, and a note to put gate scripts in the last tier;
  setup Q10 proposes them; acme-shop ships a table.
- Selftest cases 11b-11e, 12 (Checked by), 13b and 14 (install, label, verdict end to end).

### Changed
- Review loop, reviewer role, model routing and spec-rules §7.4: the reviewer's tier comes from `tiers.py`; reviewers
  read the rules at the base and check verification artifacts against acceptance.
- Kit scripts no longer write `__pycache__`; projects that committed one under `.specs/kit/` should delete it.

### Known limits (`shortcut:` in code and design)
- A gate command that runs a repository script is only as trusted as that script at the head (setup puts gate
  scripts in the last tier). Model ids are self-declared and families are a prefix heuristic (`o3` vs `gpt` is not
  detected). A reviewer tier below the label is a warning until slice 4. A committed `merged_ref` naming the branch
  itself hides the branch's commits in staged mode; only `--range` binds. `+dirty` binds no content. Evidence is
  checked for presence, not content. `gates.py` stops at the first failure. Verification URLs are never fetched.
  The guarded list is kept by hand.

## [0.6.5] - 2026-11-22

The acme-shop example gets real code, so the factory has a codebase to work on. The kit is unchanged: installed projects see no difference.

### Added
- `examples/acme-shop/`: a Java 21, Spring Boot 4 Maven reactor (`shop-common`, `orders-api` with Spring Modulith modules `order`, `partner`, `outbox`) on H2, in-process gRPC and a transactional outbox. Error Prone with NullAway, Spotless, ArchUnit and Modulith rules, an OpenAPI snapshot, jqwik properties and PIT. Its specs cite real lines and pass `--cites`.
- A Gates table in the example (`G1`–`G5`, with `G3b` scanning the build log for text aimed at agents: jqwik 1.10.x prints such text, kept on an exact pin and allow-listed for that one clause), drift rows D5–D7, ADRs 007/012/013, chores for spec health and weekly PIT, and seed tasks S1–S8 across the routine, domain and critical tiers.
- `examples/acme-shop/README.md`: build with JDK 21 (`.sdkmanrc`), run, and the factory sandbox recipe.
- `examples/cite-demo/`: a small fixture whose citations fail on purpose; it reproduces `docs/assets/lint-demo.svg`.
- `tests/acme-build.sh`, specter gate G5 (optional): builds the example. Without JDK 21 it prints `G5 SKIPPED` and exits 0; any build failure exits 1. It must run, not skip, when a change touches the example's code.

### Changed
- Specter G2 also checks the example's citations; the selftest covers that and the cite-demo failure.
- README "Try it" runs the passing check on acme-shop and the failing one on cite-demo.

### Known
- `docs/assets/report.png` predates this release: its citation count shows the old failing state.

## [0.6.0] - 2026-11-21

First slice of staged autonomy, set per repository. Without `steering/autonomy.md`, the lint and playbooks behave as in 0.5.0; the report always gains the In flight card.

### Added
- `kit/templates/steering/autonomy.md` with a Knowledge table (a `Read` column: `start` rows are read first) and a Chores table, and `kit/templates/steering/lessons.md` for one dated line per correction.
- Chores run with `gates.py --file .specs/steering/autonomy.md`; `kit/docs/chores.md` has cron, launchd and CI schedule recipes.
- `spec_report.py`: an In flight card from worktrees and unmerged branches.
- Setup question Q10 for Knowledge and Chores. Example `autonomy.md` and `lessons.md` in acme-shop.
- Selftest cases 13 and 13a.

### Changed
- `AGENT_RULES.md`: read the `start` rows, write lessons. `sync.md`: a lesson seen twice becomes a check (Gates row, lint rule or test) first, prose only when it can't be checked.
- `spec_lint.py`: the `merged_ref` lookup is a shared helper; output is unchanged.

## [0.5.0] - 2026-11-06

Settled decisions recorded once and cited by id, every cited id checked, names kept out of shared specs, deploy impact
stated per change, and the gates run by a script. A 0.4.1 project keeps its exit code: new checks are off until their
file or config exists, and the one new default output is a WARN for REQ ids cited but defined nowhere.

### Added
- Decisions log: `kit/templates/steering/decisions.md` (`| ID | Decision | Why | Where it lands | Supersedes |`, ids `D-<id>`, a decision changes only by a new dated row that supersedes it). Once `.specs/steering/decisions.md` (or `decisions.file`) holds at least one decision row, the lint FAILs with `file:line` on a cited `D-<id>` without a row (an id stands alone and holds a digit: not `REQ-D-01`, `D-1.md` or `D-DAY`) and on a "Where it lands" REQ that no `requirements.md` defines; rows a later row supersedes are skipped.
- `spec-kit.json` `decisions.enabled` (default `true`) turns the decision checks off; a `decisions.md` in another format, with no decision row, is never checked.
- `spec-kit.json` `decisions.backlinks` (`false` default, `"warn"`, `true`): each REQ a decision lands on must cite the decision in its definition (a `###` REQ section includes its sub-headings). Any other value, a non-string `file`, a non-boolean `enabled` or an unknown `decisions` key stops the lint with a message.
- Lint WARN for a REQ cited outside a feature's own `requirements.md`, `design.md` and `tasks.md` (router, `system/`, `steering/`, `AGENT_PROMPT.md`, domain designs) and outside inline code that is defined in no `requirements.md`: one line per id with up to three `file:line` locations. `spec-kit.json` `unresolved_req: "off"` silences it.
- Names denylist: `spec-kit.json` `denylist_sha256` (default `[]`). The lint tokenises each line of `.specs/**/*.md` outside `kit/` (letters of any script and digits, lower-cased; dots kept in tokens, each run of dot segments, adjacent pairs joined by `-`) and FAILs as `denylisted term (token #n)` without printing the word. `spec_lint.py --hash-term <one or two words>` prints the digest, tokenised the same way.
- `kit/scripts/gates.py`: runs the Gates table (`| # | Gate | Command |`) of `steering/spec-rules.md`, or `--file`, in order from the project root. It stops at the first failure (exit 1, naming the gate) and prints a `### Gates` block with `commit: <sha>[+dirty]`. The commit is read before the gates run, and gates get a closed stdin. It exits 2 without running anything on a missing file or table, a row without exactly one code span, an unfilled template placeholder, or an unknown argument; `--help` prints the usage.
- `kit/templates/ONBOARDING.md`: what the project is, read order, rules not to break, how to work a change, gotchas, four starter prompts for any agent. Setup offers to generate it as `.specs/ONBOARDING.md`.
- `Deploy impact: none | <job or env>: <what changes>` in the tasks template; the spec-rules Definition of Done, `AGENT_RULES.md` and the review loop say the people who run CI/CD hear before the merge when it isn't `none`.
- Setup question Q9 (must-ask): how CI/CD consumes the repository (a pinned artifact or image, or the default branch directly), recorded in the profile.
- `kit/docs/review-loop.md`: "Grill the artifact": independent reviewers attack a spec or plan with recommended answers they try to refute, in rounds until one finds nothing material; settled answers go into the decisions log.
- Example: decisions log with back-links and a superseded row, `Deploy impact:` lines, a Gates table, `ONBOARDING.md`.
- Selftest case 11.

### Changed
- The spec-rules template's Definition of Done holds the gates as a `| # | Gate | Command |` table, and §4 points to the decisions log. Setup writes the gate commands into that table.
- `AGENT_RULES.md`: don't reopen a settled decision; state the deploy impact.
- `spec_lint.py --json` has a `refs` list (the new `file:line` FAILs, counted in `fails`); `spec_report.py` lists them with the other findings.

## [0.4.1] - 2026-10-29

### Fixed
- A task whose REQ ID sits on an indented continuation line, or on a nested sub-item, counts as linked. A task ends at a blank line, a heading or the next item at its level (tabs count as 4 spaces). Ticked and total counts are unchanged.

## [0.4.0] - 2026-10-29

Add specter to a project that already has specs without changing anything that works: preview with `--dry-run`, install, and roll back byte for byte with `--uninstall`.

### Added
- Adopt mode: a project with `features/`, `domains/`, `system/` or `steering/` under `.specs/` and no kit keeps everything it has. Only `.specs/kit/`, an absent `spec-kit.json`, an appended `.gitignore` line and a seeded profile (`status: active`, `adopted:` line) are written under `.specs/`. `--fresh` forces the old behaviour.
- `--dry-run`: lists every path it would create, modify or replace, and the mode (fresh, adopt, upgrade); writes nothing. Refused together with `--uninstall`.
- Lint: structural FAILs in `Done` and `Dropped` features are reported as `WARN history: ...` and don't count toward the exit code; broken links and citations still FAIL.
- `AGENT_RULES.md`: for adopted systems the project's `steering/spec-rules.md` wins where it differs.
- Selftest case 7 (adopt, dry run, user-level agent, foreign kit, history); the selftest now runs with a temporary `HOME`.
- `--hook`: adopt mode installs no git hook unless it is given, and prints how to enable it.
- Uninstall is as careful as install: it removes `.specs/kit/`, the skill, the Cursor rule and role agents only when specter wrote them, restores marker-block files byte for byte (CRLF included), removes only the `.gitignore` lines specter added (marked `# specter`), removes the seeded profile and config only when neither was edited (any edited key keeps the config), restores files without a trailing newline or empty files byte for byte, removes empty directories it leaves, and lists what it removed and kept.
- `GO.md`: an adopt branch (dry run first, no setup interview); `--from-go` in adopt mode says setup was skipped.

### Changed
- An existing `.specs/spec-kit.json` is never rewritten (before, an upgrade added `kit_version` and reformatted it).
- A skill, Cursor rule or project role agent that specter didn't write is kept on install, with `<path> exists and is yours: kept it`; summary lines list only what was written.
- A `.specs/kit/` counts as specter's only with `VERSION` and the specter marker in `AGENT_RULES.md`.
- `install.sh` usage lists `--dry-run`, `--fresh`, `--hook`.
- The installer never writes `.claude/agents/<role>.md` when `~/.claude/agents/<role>.md` exists (every mode).
- A `.specs/kit/` without `VERSION` stops the install with exit 2 instead of being deleted.
- Appending a marker block leaves existing file bytes (leading and trailing whitespace, CRLF) untouched.

### Fixed
- `spec_sync_check.py` crashed with a `KeyError` on a `spec-kit.json` without `code_globs`, blocking commits; missing keys take defaults, and an unusable config (null, a list, wrong types) skips the check instead of blocking the commit.
- A skill counts as specter's only with the substituted `Kit source:` line too.

## [0.3.0] - 2026-10-28

Every feature says whether it is proposed, in progress, blocked, done or dropped, and the lint tells you when that disagrees with the tasks or with what has been merged.

### Added
- Feature `Status:` line (Proposed, In progress, Blocked on …, Done <date> (<branch, commit or PR>), Dropped <date> (<why>)) in the `requirements.md` template; the lint reads the first non-empty `Status:` field (colon required) before the first `## `, outside fenced blocks.
- Lint WARNs: no `Status:` line, unknown status, all tasks ticked but not Done/Dropped, Done with unticked tasks, Done without a date or a `(…)` reference.
- Merged-work detection: with `tracker_pattern` set, the lint WARNs when commits on `merged_ref` name a feature's key while its spec says Proposed, has no status, or has no task ticked. Keys match with no letter or digit on either side. One `git log` per repo; exit code unchanged, also when git is missing or times out, or `tracker_pattern` is invalid (one WARN, check skipped).
- `spec-kit.json` keys `tracker_pattern` (default `null`) and `merged_ref` (default `null`: `origin/HEAD`, then `HEAD`; when set, repos without it are skipped; `.specs`-only commits are ignored).
- Report: status comes from the `Status:` line; a `merged, not closed` badge and a counter.
- Close-out steps in `sync.md`, `next-task.md`, `refresh.md`, `AGENT_RULES.md` and the spec-rules Definition of Done.

### Changed
- The repo index for `--cites` and merged-work detection skips linked git worktrees (a stray worktree in a workspace no longer makes citations ambiguous); submodules stay indexed.
- Specs without a `Status:` line now get one WARN per feature (exit code unchanged); `spec_report.py` infers the status as before for them.
- The feature template moves the "Blocked on" note into `Status:`.

## [0.2.0] - 2026-10-28

Specs you can see at a glance, and a citation checker that understands how people actually cite code.

### Added
- `spec_report.py`: one self-contained HTML page (no JavaScript, light and dark) with feature progress, open drift, coverage and citation health; written to `.specs/report.html`.
- `spec_lint.py --json` for the default and `--cites` modes (same exit codes).
- `--cites` notations: repo prefix (`<repo>:path:12`), several ranges (`path:12-20,31`), GitHub style (`path#L12-L20`); each range is checked on its own.
- `--cites` indexes git repos two levels below the project (`charts/<chart>/.git`).
- Drift aging: unresolved Drift Register rows (any table with a `Drift` column) older than `drift_max_age_days` (default 90) WARN; open rows without a `Logged` date (or no `Logged` column) WARN once per file.
- `spec-kit.json` keys `cite_aliases`, `cite_ignore_globs`, `drift_max_age_days`.
- Installer writes `.specs/.gitignore` with `report.html`; `--uninstall` removes that line.
- `docs/assets/social-preview.svg`: source of the GitHub social preview card (render with `rsvg-convert -w 1280 -h 640`).

### Changed
- `--cites`: an elided path (`head/.../tail`) narrows to files containing `head` as whole path segments; if none does, it falls back to matching `tail` alone.
- `--cites` does not look for repos inside folders whose name starts with `.`.
- Multi-range citations (`path:12-20,31`) used to be skipped silently; they are now checked, so existing projects can see new `--cites` failures.
- `--cites` ambiguity can be resolved with `cite_ignore_globs`; a citation can name its repo.
- `spec_lint.py` is split into collect and print (`lint_all`, `cites`) so the report reuses the checks.
- `AGENTS.md` lists the contributor gates for changing specter itself; specter's own specs live in `.specs/`.

## [0.1.1] - 2026-10-27

From the first non-Claude dry run (Antigravity CLI, Gemini).

### Added
- Antigravity (`agy`) as a detected agent; the skill goes to `.agents/skills/`.
- Installer seeds `.specs/steering/project-profile.md` (`status: setup-incomplete`).
- `GO.md` says when the running model isn't the strongest available, and why setup depth depends on it.

### Changed
- Agents found only on the machine (CLI or home folder) are reported but not wired; `GO.md` wires the running agent plus any the user names.
- Codex is detected from `.codex/` only; `.agents/` is shared across agents.
- Setup verifies under `status: verifying` and sets `active` only after both lint runs pass.
- Drift Register rows must be disagreements or hazards, not restated facts.
- Router template lists one link per domain.

### Fixed
- `spec_lint.py --cites`: a range is valid if any cited line has content; the ambiguous-file message says to use the repo-relative path.
- Removed dead detection code in the installer.

## [0.1.0] - 2026-10-27

### Added
- `GO.md`: one-conversation flow (look → propose → install on yes → setup interview → generate → commit?), started from any agent with a single pasted line.
- Playbooks: `setup` (scan, must-ask / ask-if-unclear interview, one approval, generate, verify), `new-feature`, `next-task`, `sync`, `refresh`.
- Templates for feature specs (requirements / design / tasks / `AGENT_PROMPT`), as-built domains, system docs (architecture, data flows + Drift Register, traceability) and steering (spec rules, code standards, project profile).
- Generic roles `planner` / `generator` / `reviewer`, plus model-routing and review-loop guides.
- `spec-first` skill (Agent Skills format), installed per detected agent: Codex, Claude Code, Cursor, Gemini CLI, Copilot. Claude Code also gets the roles as native sub-agents.
- `install.sh`: idempotent install and upgrade, `--detect`, `--agents=`, `--user`, `--uninstall`; marker blocks in `AGENTS.md` / `CLAUDE.md` / `GEMINI.md` / Copilot instructions; code paths detected from build files; multi-repo workspaces skip the git hook.
- Scripts (stdlib Python 3.8+): `spec_lint.py` (structure, REQ traceability, links, `--cites` citation checker) and `spec_sync_check.py` (pre-commit / range spec-sync gate).
- Worked example `examples/acme-shop/` with a small decision-gated change and a cross-cutting refactor.
- MIT license.
- Logo and animated README diagrams (`docs/assets/*.svg`) and `tests/selftest.sh`.
