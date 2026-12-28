# v270 Inspection manager — Design

The seat works at three points. **Before a review** it picks the depth from the label and writes the brief. **Before a
re-review** it scopes the brief to the fix diff and the open blockers. **At story end** it gathers the advisories of every
merged task PR, and the requirements' Out of scope, into one follow-up issue. The same rules run in two places: a kit
script, `kit/scripts/inspection.py`, which a session runs by hand in any repo (as `track.py` and `handover.py` are run),
and the factory, where the review station (`orchestrator/review.py`) applies the depth and the scope for each task run
and a new organizer station, `orchestrator/follow_up.py` (amended 2026-12-28: not `inspection.py`, which the kit's script of that name would shadow on kitload's sys.path), runs the kit script at story end. The routed-halt answer
(`orchestrator/route.py`, v180) stays as it is.

Trust: `kit/scripts/*` is the trust row of `.specs/steering/autonomy.md`, so tasks 1 and 2 are reviewed deep and
adversarially. They add a reader and a brief writer; neither changes what the bar accepts. Task 3 changes which runner
reviews a factory task and what the reviewer reads: built by hand on deep, reviewed deep and adversarially. Task 4 writes
one issue per story and removes the per-task issue: built by hand on deep, reviewed deep. **Shell is the controller's, by
hand**: the builders write the exact lines into their PR and the controller pastes them (listed per task in tasks.md).
Task PRs merge into `story/inspection-manager/integration` at the bar; the maintainer merges the story PR.

## Depends on (by name, not re-specified)

| From | What this story calls | Used by |
|---|---|---|
| `kit/scripts/tiers.py` (unchanged) | The label for a range, from a trusted copy at the base; its refusals (a tag, an expression) | tasks 1, 3 |
| `kit/scripts/pr_body.py#lines`, `#split`, `#blocker`, `#fill_body` (unchanged) | The fill region of a body; the BLOCKER item rule; the fill that must accept a gates-line output | tasks 1, 2 |
| `kit/scripts/gates.py` (unchanged) | The `### Gates` block shape: `- commit:` and `- verdict:` | task 1 |
| `orchestrator/review.py#parse_review` (unchanged) | The verdict table rows, fail closed | task 3 |
| `orchestrator/dispatch.py#dispatch_once` | One agent run; gains a runner override, the one change outside the review station | task 3 |
| v260's `StoryPR.close` order (`tip_gates`, then the fill, then `story_end`) and `StoryPR.screen` | Where the follow-up step goes, and the screen on its text | task 4 |
| `orchestrator/platform_gh.py` `find_issue`, `create_issue`, `find_comment`, `post_comment` (unchanged) | The marked issue, found or created; a rerun's list as one bot comment on it, edited in place. `api` refuses a PATCH of an issue itself (guard o16 case a), so the issue body is never edited | task 4 |
| `kit/scripts/track.py file` (unchanged) | How a session files the assembled issue onto the board | task 5 |

## Approach ([REQ-V270-01] to [REQ-V270-11])

| Piece | Where | When | REQs |
|---|---|---|---|
| Depth and brief | `kit/scripts/inspection.py brief` | a session, before each review | [REQ-V270-01] |
| Scoped re-review brief | `brief --since PREV --prev FILE` | a session, after each fix round | [REQ-V270-02] |
| The gates line | `inspection.py gates-line` | a session, when the gate run ends, before `pr_body.py fill` | [REQ-V270-03] |
| Three parts of a review | `kit/roles/inspector.md`, the review-loop prompt; the reader `advisories()` in the tool | every review | [REQ-V270-04] |
| Story follow-up body | `inspection.py follow-up` | a session at the final review; the factory at `close` | [REQ-V270-05] |
| Factory depth | `orchestrator/review.py` `tier()` and `review()`, `dispatch.py` runner override, `prompts/inspector.md` `{depth}` | each factory review | [REQ-V270-06] |
| Factory scoped re-review | `review.py` `review()`, `prompts/inspector.md` `{scope}` | factory fix rounds after review blockers | [REQ-V270-07] |
| Factory story follow-up | new `orchestrator/follow_up.py` `follow_up()`, one call in `StoryPR.close`; `publish.py` loses `follow_up` | stage `close` | [REQ-V270-08] |
| The seat on paper | roster, cards, review-loop, final-pr, org chart and generator | with task 4 | [REQ-V270-09] |
| Proof; gates green, nothing else changed | `docs/evals/`, every task head | task 5; every task | [REQ-V270-10] [REQ-V270-11] |

### The kit tool

`kit/scripts/inspection.py`, Python 3.8, stdlib and the gh CLI, under the kit's 500-line budget. It imports `tiers`,
`pr_body` and `gates` from its own folder, as `pr_body.py` imports `tiers` and `gates`: run from the trusted copy, it reads
the base's rules, never the PR's. No `inspect` name: a kit script on `sys.path` named after a stdlib module would shadow it.

**`brief`** ([REQ-V270-01] [REQ-V270-02]). Labels `BASE...HEAD` with `tiers`; deep when the label's `reviewer` is `deep`.
Writes into `--out`:

| File | What |
|---|---|
| `review.patch` | `git diff --no-renames --no-ext-diff --no-textconv --text --no-color BASE..HEAD` (`--text`: a `-diff` attribute in the change cannot hide its code; amended 2026-12-27) |
| `fix.patch` | with `--since`: the same flags, `PREV..HEAD` |
| `brief.md` | the Inspector prompt of `kit/docs/review-loop.md` (read from the trusted copy) with `<patch file>`, `<feature>` and `<base>` filled; then `Depth: deep, adversarial: follow the "On deep: adversarial" section of your card` or `Depth: standard`; then, with `--since`, the scope part; then the output shape (REQ-V270-04) with `- rules: <BASE>`, `- reviewed at: <HEAD>` and `- gates at <HEAD7>: rc PENDING (run by <who>)` (`--who`, default `the session`) |

It prints the depth line, the why line and the paths it wrote. The session dispatches the Inspector on the tier the depth
line names (`planner` for deep, `reviewer` for standard, in a Claude Code session) with `brief.md` as the whole prompt.

**The scope part** ([REQ-V270-02], Q2 b). From the `--prev` review file: its open blockers (table rows of severity
`blocker`; list items and bold leads that `pr_body.blocker` reads as open) quoted inside a fence, so they cannot pose as
this review's blockers; its advisories (REQ-V270-04 reader) listed as "already recorded: do not repeat them". The ask:

1. For each quoted blocker: `closed` with the evidence (a `path:line` and what changed), or `open` as a blocker row again.
2. Review `fix.patch` for new defects. `review.patch` is context: the rest of the change was reviewed at PREV.
3. A real defect outside the fix diff is still a blocker; its Fix cell starts `(outside the fix)`.

**`gates-line`** ([REQ-V270-03]). Reads the review file's one line matching `- gates at <hex>: rc <PENDING or digits>
(run by <who>)` and the gate file's last `### Gates` block. The rc is `0` for `- verdict: ready (...)` with no `- tree
changed during gates` line, `1` for a `not ready` verdict or a changed tree. Refuses (exit 1, file untouched) on no line or
two, no block, a verdict line `gates.py` does not write, a `+dirty` commit, or shas that are not prefixes of each other.
Writes through a temporary file in the target's folder and a rename, so a crash leaves the old file; only the line
changes (line endings, mode and a symlink kept). Amended 2026-12-27 (deep review).

**`follow-up`** ([REQ-V270-05], Q3 a). One REST list, `gh api --paginate repos/R/pulls?state=closed&base=BRANCH&per_page=100`
(bodies included, no GraphQL), keeps those with `merged_at`, sorts by `merged_at`. `--pr N,N` (task 5) keeps only the
named PRs, for a story with no integration branch, and exits 2 on one not merged into BRANCH. For each body: the fill region
(`pr_body.lines`, then `pr_body.split`), then `advisories()`. The title is `<F> follow-ups: what the story left out`. The body opens with one
line naming the integration branch and the PR count, then one `## <title> (#<n>)` section per PR with advisories, each
item `- <text> [#<n>]`, then `## Out of scope (requirements.md)` from `--requirements` (top-level bullets, wrapped lines
joined). The body is cut at a line end under 60,000 characters, with a last line naming how many items were cut, under
the platform's 65,536 (the cut o16g checks today for the per-task issue).

**`advisories(text)`** ([REQ-V270-04]). Table rows whose first cell is `advisory` (the cells joined as `Location:
Evidence; Fix`), and the list items under an `### Advisories` heading up to the next heading; never Notes, never Blockers.
A table advisory whose Fix starts `follow-up:` is kept: it names where it was meant to go.

### The card and the prompt ([REQ-V270-04])

`kit/roles/inspector.md` gains a section, **On deep: adversarial**, taken from what the session's deep reviews did (#649,
#642, #643): confirm the root cause from the code path, not the PR text; sweep sibling call sites for the same fault;
for each new guard or branch, show the test that fails without it (with a shell, delete the line and run the test; without
one, name the test and the line and say why it fails); try to refute each Evidence claim; check that fakes keep the real
contract. Its output part names the three parts. The review-loop prompt gets one sentence for the three parts. The
factory's `orchestrator/prompts/inspector.md` keeps its table (the factory reads rows, not headings) and gains `{depth}`
and `{scope}`.

### The factory review ([REQ-V270-06] [REQ-V270-07])

**Depth** (Q1 c). `tier()` keeps its label read. It now picks the runner: `inspector` when its tier reaches the label,
else the inspector's command on `runners.planner.model` when that model does and is not the builder's, else the halt as
today (`decision`, naming both). `review()` passes the chosen runner to `dispatch(..., runner=...)`, which runs it in
place of the role's (`orchestrator/review.py#with_model` swaps or appends `--model`). Amended 2026-12-21 (controller, at
the build): the planner's own command would hand a reviewer its tools, `Bash` in the container config, so a deep review
takes only its model; `usage()` reads the inspector's command, which is the one that ran. A command with no `--model`
token halts as `decision`: an appended flag may never reach the agent, and the Review block would claim a model that
did not run. The `- reviewer:` line reads the model `dispatch_once` ran, and the journal's `dispatch` event carries it.
Accepted: in fix round 2 the planner is the author, so a deep review there shares its model in a fresh context, as an
Opus inspector did before. The journal gets `review_depth` (`tier`, `runner`, `model`). `assemble.py` names the model that ran in `- reviewer:`,
so `ready.py`'s family check reads the truth. The shipped example configs move `runners.inspector` to Sonnet, so a
standard label stops paying deep rates; `core.py`'s check that the inspector differs from the builder still holds.

**Scope** (Q2 b). `review()` keeps `self.reviewed`, the head of the last review in this run, and the blocker rows it
returned. In a later round with both set: `review-<round>.fix.patch` (`reviewed..head`, the same flags) goes into
`inputs/` (read-only for the reviewer, as the patch is today) and `{scope}` gets the quoted rows, the advisories already in
`advisories.md` and the ask above. A round reached by a red gate before any review has no scope. `advisories.md` skips a
row whose Severity, Location and Evidence cells are already in it. A quoted blocker the re-review neither lists
again (a blocker row with its Location or Evidence) nor closes (a `- closed: <Location>` line) becomes an unconfirmed
advisory row of that review (amended 2026-12-21, controller): failing closed would cost a fix round and a stop for a
forgotten line. The row is in that review's table, so it reaches the PR when that review is the last, and the next
review, if any, is asked about it again.

### The story follow-up in the factory ([REQ-V270-08])

`orchestrator/follow_up.py`, a mixin on `Organizer` like v260's `Operations`; `StoryPR.close` calls
`self.follow_up(s, f)` after `tip_gates` and before the fill, so section 6 can carry the link:

1. Write `requirements.md` at the tip (`git show <tip>:.specs/features/<f>/requirements.md` in the owned clone) to the
   run's folder.
2. Run the orchestrator's own `kit/scripts/inspection.py follow-up --json --repo <repo> --integration orch/<f>/integration
   --feature <f> --requirements <file>` as an isolated child (`-I -B`) with the platform's environment, timeout 60 s.
3. Count 0: section 6 gets `- follow-up: none`. Else `find_issue(FOLLOW_UP, "follow-up", "story=<f>")`; found: one
   body stays as filed (`Platform.api` refuses a PATCH of an issue itself, guard o16 case a) and the current list goes in
   one bot comment on it, key `follow-up-update story=<f>`, edited in place (`find_comment`, `post_comment`); not found:
   `create_issue`. The title, body and comment go through `StoryPR.screen`.
   Section 6 gets `- follow-up: <url> (<count> items)`.
4. A child exit other than 0, unreadable JSON or a platform error: section 6 gets `- follow-up: not filed (<why>); run
   python3 .specs/kit/scripts/inspection.py follow-up --repo <repo> --integration orch/<f>/integration --feature <f>
   --requirements .specs/features/<f>/requirements.md`, and the journal `follow_up_failed`. Never a hold: the maintainer's
   final review goes on.

`publish.py` loses `follow_up()` and its call in `opened()`; `finish()` drops the `follow-up` part of the plan row;
`assemble.py`'s summary line says the advisories are in the Review table and gather into the story's follow-up issue.
Old per-task issues stay as they are.

## What each step costs and saves

Working rule 25: every check says what it removes. Times and sizes are estimates unless named as measured.

| Step | Adds | Saves (Removes:) |
|---|---|---|
| `brief` | under 2 s (one `tiers` label, one or two diffs) | the hand-written deep brief per trust-layer PR (#649's); a trust-layer PR reviewed on standard because nobody checked the label |
| `--since` scope | under 1 s | the full re-read in each re-review (35 of 71 PRs had one or more, retro 4); advisories carried forward by hand ("Carried from 5366a78" in #642) |
| `gates-line` | under 1 s | the hand edit of `rc PENDING` before `pr_body.py fill` (#649), once per task PR |
| Three parts of a review | a heading the reviewer writes | the session reading every note of every round to find the open ones |
| `follow-up` | about 2 s (one paged REST list) | the hand-written follow-up issue per story (#638, 29 items; #647, 15 items); in the factory, N per-task issues become 1 |
| Factory depth (Q1 c) | about 15 lines; a deep review costs a deep dispatch, as today's default does | the `decision` halt on every deep-labelled task with a standard inspector; deep rates on standard-labelled reviews |
| Factory scope (Q2 b) | about 25 lines; a second patch file per re-review | the full patch re-read per fix round; duplicate advisory rows in `advisories.md` |

## Decisions

### Q1 What depth does a factory review run at when the label and the configured inspector differ?
Today `review.py#tier` halts as `decision` when `runners.inspector` is shallower than the label, and the shipped example
runs every review on Opus, so a docs-only task pays deep rates.
- a: Keep the halt; add only the adversarial line on a deep label — no config change; a project with a standard inspector still halts every deep task.
- b: A deep label runs the review on `runners.planner`'s runner, with the adversarial line; a standard label runs on `runners.inspector` as configured — about 15 lines, no new key, no halt; cost unchanged while the example inspector stays on Opus.
- c: b, and the shipped example configs set `runners.inspector` to Sonnet — standard-labelled reviews stop paying deep rates (the roster's Inspector tier is standard); a project that wants deep everywhere keeps an Opus inspector.
- recommended: c
- decided: c 2026-12-17 controller (maintainer's delegation, #76)

### Q2 What does a re-review after a fix round read?
- a: The whole patch again, as today — no change; every round pays the full read and finds the same advisories again.
- b: The fix diff and the previous blockers, the whole patch as read-only context; a new blocker outside the fix diff stays a blocker, marked `(outside the fix)` — a focused round with no repeated advisories; a real defect anywhere still blocks.
- c: The fix diff only; findings outside it become advisories — the cheapest round; a defect the first round missed in unchanged code can reach the integration branch, caught at the final review at best.
- recommended: b
- decided: b 2026-12-17 controller (maintainer's delegation, #76)

### Q3 Where does a story's one follow-up issue come from?
- a: At story end, from the merged task PRs' Review blocks plus the requirements' Out of scope; the factory's per-task issues stop — one writer and one durable source, which also holds the by-hand task PRs; `orchestrator/publish.py`'s `follow_up` goes, and the shell cases that assert its issue or its PR link comment change (o15 main, `big`, `flag`; o16c, o16f, o16g; o17b).
- b: Each task run appends its advisories to one story issue (key `story=<f>`) when it publishes; story end adds the Out of scope — advisories visible while the story runs; two writers to one issue, and by-hand tasks need the session to append.
- c: Keep the per-task issues and add a story issue that links them — the least code change; N+1 issues per story, and the maintainer still opens N.
- recommended: a
- decided: a 2026-12-17 controller (maintainer's delegation, #76)

## Choices made here

| Choice | Why |
|---|---|
| One kit script for the session, the factory runs it at story end | The same reader for hand and factory PRs; the orchestrator runs its own kit copy as a child, as v260 runs `track.py` |
| The task-level depth and scope stay in `review.py`, the story step in `orchestrator/follow_up.py` | `review.py` is the review station already; the story step sits beside v260's story-end calls; tasks 3 and 4 touch disjoint files except `assemble.py` (chained) |
| Deep implies adversarial | One rule both places; a profile that marks a path deep asks for the hardest look there too |
| Advisories read from PR bodies, not local `advisories.md` | The body is durable (working rule 22) and holds by-hand tasks; local run folders do not |
| The tool prints, a session files with `track.py file` | `track.py` already boards an issue; a second filing path would drift |
| A new heading, `### Advisories`, not a new table column | Hand reviews write prose; `pr_body.py check` already passes advisory list items, so the bar is unchanged |

## Trade-offs

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **A kit tool and two factory changes, one story-end step** | Depth picked from the label everywhere; re-reviews of the fix; one assembled follow-up | One kit script, ~40 orchestrator lines, a story-end call | `review_depth` and `follow_up_failed` journal lines; each piece reverts alone | — |
| Do nothing | No change | The five hand steps stay on every story; per-task issues keep multiplying | — | The seat stays empty; #597's bar is not met |
| A manager dispatch per task that decides depth and scope by AI | Judgement per task | A deep dispatch per task (managers are called only at decision points, roster note); its call is a claim to check | Another agent to cap and audit | The label already decides depth; a script is cheaper and cannot be talked round |

**Fit:** milestone 0.15.0, seat 2 of #597; the build manager (seat 3) splits waves on top of reviews that already scale
with risk. Verdict: prio.

**Reversibility and future look:** two-way doors. Each piece is one call site or one mode; reverting a task PR removes it.
#251 and #337 read the follow-up issue's grouped advisories as their input.

## Tests

- `tests/inspection_test.py` (new, run by G3 section 33d in `tests/sections/track.sh`): `brief` on a temp repo with a
  profile (standard, deep, unmatched, a tag refused), `--since` (scope part, refusals), `gates-line` (fill, refusals,
  byte-identical on refusal, `pr_body.fill_body` accepts the output), `advisories()`, `follow-up` with the fake gh.
- `orchestrator/tests/review_test.py` (existing, run at o5's head): the runner choice, the depth line, the scope part, the
  advisory de-duplication.
- `orchestrator/tests/inspection_test.py` (new, run by one line at o15's head): the story follow-up with a fake platform
  and a fake child (create, edit in place, none, failure).
- Shell, the controller: o5 (a deep label with a Sonnet inspector dispatches on the planner runner); o15 (main, `big`,
  `flag`), o16c, o16f, o16g and o17b (a task run files no issue and posts no follow-up link comment on its PR). Each new `# guard:` line names its case.

## Rollout / rollback

Projects get `inspection.py` on upgrade; nothing runs it until a session does. Specter's factory gets the depth, the scope
and the story follow-up on the next release. Config: the example configs' `runners.inspector` moves to Sonnet (Q1 c);
an existing config keeps its model. No installer change. Rollback: revert the task PR; the controller's shell lines go
with it.

## Spec and doc impact

`kit/roles/README.md` (Seat today), `kit/roles/inspection-manager.md` (seat line, Inputs and outputs),
`kit/roles/inspector.md` (On deep: adversarial; the three parts), `kit/docs/review-loop.md` (steps 3 and 4, the prompt),
`kit/playbooks/final-pr.md` (the follow-up step), `kit/docs/org-chart.html`, `docs/design/docs_diagrams.py` (ROSTER) and
the org chart it renders, `docs/reference.md` (the tool's modes), `orchestrator/README.md`,
`orchestrator/config.example.json` and `orchestrator/config.container.example.json`, `CHANGELOG.md`.
