# v170 The merge bar in the kit — Design

Trust-layer work. Tasks 1 to 4 add two scripts under `kit/scripts/` (guarded: a `.pyc` or an unplanned edit there trips the
trust check) and task 5 edits `kit/playbooks/parallel.md` (a trust-layer file by its own last section). **The factory cannot
deliver any of them.** The session's builders deliver each one by hand on `story/merge-bar/task-<n>`, built on the deep
tier (working rule 3), as a PR into `story/merge-bar/integration`.

Merge split (#343, decision A): tasks 1 to 3 merge into the story branch through today's out-of-repo script; from task 4
on, the kit's own bar merges them, run from the story worktree (dogfood, and the first landings the audit sees). The
maintainer merges the story PR to `main`. Review depth: deep and adversarial for tasks 1 to 5 (the check, the filler, the
bar and its audit decide what merges; task 5 changes `parallel.md`); deep for task 6 (trust tier: `tests/live/`); the
story's final review is deep and adversarial (`kit/playbooks/final-pr.md` step 5).

## Approach ([REQ-V170-01] to [REQ-V170-13], each traced below)

| Where | What |
|---|---|
| kit/scripts/pr_body.py (new), `check` | The five parts, placeholders, evidence, the Review block ([REQ-V170-01] [REQ-V170-02] [REQ-V170-03] [REQ-V170-04] [REQ-V170-05]) |
| kit/scripts/pr_body.py, `fill` | Head check first, then rebuild between markers, REST write ([REQ-V170-06] [REQ-V170-07]) |
| kit/scripts/merge_bar.py (new) | Provenance, check, REST merge on the head sha, safe branch cleanup ([REQ-V170-08] [REQ-V170-09]) |
| kit/scripts/merge_bar.py, `--audit` | The landing audit, alone or after a merge ([REQ-V170-10]) |
| tests/merge_bar_test.py (new), fixtures under tests/pr_bodies/ (new), G3 section 33b in `tests/sections/track.sh` | Every case above, red first ([REQ-V170-01] to [REQ-V170-10]) |
| `kit/playbooks/*.md`, `kit/roles/README.md`, `kit/docs/*.md`, `docs/reference.md`, `CHANGELOG.md` | Name the scripts; the body format where PRs are written ([REQ-V170-11]) |
| `tests/live/github/README.md` | The fresh-clone recipe; the proof's transcript goes in the story PR ([REQ-V170-12]) |

New code is Python 3.8+, stdlib and the gh CLI, like its neighbours: `sys.dont_write_bytecode = True`, run with
`python3 -I`, siblings imported by path as `provenance.py` does. No shell file is added. The one shell edit in the story is
the three lines of section 33b (task 1), made by the session itself: a headless builder's `.sh` edit is refused by the
account's managed rule (#307, #414), and a builder hands back instead of working around it. Each new file stays under the
500-line budget for `kit/scripts/*.py` and the 80-line function budget; no new line exceeds 160 characters.

### The PR-body check ([REQ-V170-01] [REQ-V170-02] [REQ-V170-03] [REQ-V170-04] [REQ-V170-05])

- `python3 .specs/kit/scripts/pr_body.py check [FILE | - | --pr N --repo OWNER/NAME]`. One `pr_body: <rule>: <detail>`
  line per finding; exit 0, 1 or 2. `check(body) -> [finding]` is the function the bar calls in-process.
- The body is read as `ready.visible` returns it (HTML comments and fences dropped). Placeholders are searched with inline
  code spans dropped too, so a PR that discusses the check can quote the words.
- Parts: a label is `^\s*([-*+]\s+)?(\*\*|#{1,6}\s*)<label>` case-insensitive, for "In one line", "For you" or "For users",
  "See it in action", "Not in this PR". The table: a pipe row whose cells include one matching `before|today` and one
  matching `after`, followed by a `|---|` row. #382's header (`| Area | main today | After this PR |`) and #359's
  (`| | Before (main today) | After this PR |`) both match.
- Placeholders: `(filling)`, `\bTBD\b`, `\bTODO\b`, `comes with task \d+`, case-insensitive except TBD and TODO.
- Evidence: a heading `#{2,4} Evidence` or a bold `**Evidence` label at a line start, with a non-blank line before the next
  heading; or an image (`![`) or link (`](` or a bare `https://`) between the "See it in action" label and the next label or
  heading. A line matching `Evidence (block|section)` with no Evidence heading fails with its line number.
- Review: the block is the lines after `### Review` up to the next heading of level 1 to 3, as in
  `kit/scripts/ready.py#check_review` (which the check calls for open blockers). Verdict: a `VERDICT: CLEAN` line or a bold
  `**CLEAN**`, and no `VERDICT: BLOCKED` or `**BLOCKED**`. Must-fix: a list item or table row in the block matching
  `must[- ]fix`, case-insensitive; prose does not count, so #359's "Its four must-fix-before-merge items are fixed in #378"
  passes while the four items listed as bullets would not. Gates line: `^- gates at ([0-9a-f]{7,40}): rc (\d+)\b`, rc 0,
  and one of its sha and the Gates block's `- commit:` a prefix of the other.

### The filler ([REQ-V170-06] [REQ-V170-07])

- `python3 .specs/kit/scripts/pr_body.py fill --pr N --repo OWNER/NAME --gates FILE --review FILE`.
- Reads `headRefOid` and the body with one REST read (`gh api repos/<repo>/pulls/<n>`). Then, before any write:
  - the gate block is the last `### Gates` in the file through its `- verdict:` line; its `- commit:` must be a prefix of
    the head and not `+dirty`;
  - the review's `- reviewed at:` (read with `ready.py#check_review`) must be the head, full or a prefix of 7 or more;
  - the base (the body with the marked region cut out) must hold no `### Gates` or `### Review` heading, and the markers
    must be absent or one ordered pair.
- Region: `<!-- pr_body:fill -->`, the gate block, a blank line, the review (a `### Review` heading added when the file has
  none; `- gates at <commit>: rc <0 when the verdict is ready, else 1>` inserted after `- reviewed at:` when absent, and a
  refusal when present and naming another sha), `<!-- /pr_body:fill -->`. It replaces the old region in place, or is
  appended after a blank line. The playbook templates put the empty pair above the attribution footer, so the footer stays
  last without the filler knowing any footer.
- Writes with `gh api -X PATCH repos/<repo>/pulls/<n> --input -` (JSON on stdin, so no body size limit on argv), and
  compares the `body` the response returns with what it sent: a difference is exit 2.

### The merge bar ([REQ-V170-08] [REQ-V170-09])

`python3 .specs/kit/scripts/merge_bar.py PR --repo OWNER/NAME [--specs DIR] [--config FILE] [--skip-track]`, run from a
clone of the base (never the PR's own checkout, as `provenance.py` requires):

1. `git fetch --quiet origin pull/<n>/head <base>`; facts with one REST read: state, draft, base ref, head ref, head sha,
   head repo; the repo's default branch with a second. A base that is the default branch is refused: the final story PR is
   the maintainer's merge (`kit/playbooks/final-pr.md` step 6).
2. `python3 -I <kit>/provenance.py <n> --repo <repo> --specs <specs>` as a child process; its exit code is read from the
   process. Non-zero: print its output, exit 1. On 0, the head is the 40-hex sha after `--match-head-commit` in its output,
   and it must equal the REST head; otherwise exit 1.
3. `pr_body.check(body)` on the REST body: any finding prints and exits 1. (`shortcut:` provenance and the check read the
   body seconds apart, so an edit in between is judged by the check alone; the merge's `sha` still pins the code.)
4. A draft is marked ready with `gh pr ready` (GraphQL: REST has no endpoint for it; the one GraphQL write, under a
   `shortcut:` comment).
5. `gh api -X PUT repos/<repo>/pulls/<n>/merge -f merge_method=merge -f sha=<head>`. GitHub refuses with 409 when the
   head moved after step 2, the REST form of `--match-head-commit`. Non-zero: exit 1, no cleanup.
6. Cleanup, each condition checked and reported: a fork head is never deleted; `git worktree list --porcelain` has no
   `branch refs/heads/<head ref>`; `gh api "repos/<repo>/pulls?state=open&base=<head ref>"` is empty (a stacked PR keeps
   its base). Then `gh api -X DELETE repos/<repo>/git/refs/heads/<head ref>`, and `git branch -D <head ref>` only when
   `refs/heads/<head ref>` is the merged head (any other tip holds unpushed work and stays).
7. The landing audit; a finding makes the exit code 3.

Exit 0: merged, cleaned, audit clean. 1: refused, nothing merged. 2: bad argument or tool failure before the merge. 3:
merged, with a cleanup failure or an audit finding printed. The out-of-repo merge script (~/.specter-run/merge-at-bar.sh) goes away once the story
merges (task 7): #76's resume step 5 then reads `python3 kit/scripts/merge_bar.py <pr> --repo <repo> --specs .specs`. A
one-line wrapper would keep state outside the repo, which is what #335 removes.

### The landing audit ([REQ-V170-10])

`merge_bar.py --audit --repo OWNER/NAME [--config FILE] [--skip-track]`, read-only:

- `python3 -I <kit>/track.py --audit --repo <repo> [--config FILE]`: exit 1 reports its lines, exit 2 reports that it
  could not run. `--skip-track` prints `track: skipped` for a project without a board.
- Each registered worktree on a branch: `gh api "repos/<repo>/pulls?state=closed&head=<owner>:<branch>"`; a merged PR whose
  head sha is the worktree's `HEAD` is a finding (a reused branch with new commits is not).
- Each registered worktree's tree, walked without following links, skipping `.git` and any folder holding `pyvenv.cfg`:
  a `__pycache__` folder is a finding.

## Trade-offs: the controller's calls

1. **Merge bar: one Python script, REST writes, the default branch refused, the old script retired** (item 1).

   | Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
   |---|---|---|---|---|
   | **Python script, REST merge with `sha`, provenance as a child process** | Runs in any project; exit codes read from processes; no GraphQL budget for writes (#339) | One GraphQL write left (`gh pr ready`) | One script to read when a merge is refused; revert the PR to undo | — |
   | Move the shell script into the kit as is | 14 lines, known | `.sh` edits are refused to headless builders (#414); parses provenance's text with `sed`; GraphQL merge | Same | The constraint rules it out |
   | Call `provenance.check` in-process | No child process | Its exceptions and prints become the bar's; a change to its return shape breaks the bar silently | Harder to tell whose error it was | The child process keeps the contract its exit codes already define |

   The default-branch refusal enforces a written rule (final-pr.md step 6, roles note 4); a delegated final merge stays a
   human action on GitHub. Only one sensible way for the old script: it goes away, since a wrapper would keep the
   out-of-repo state #335 removes.
2. **Filler: markers in the body, no base file** (item 2).

   | Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
   |---|---|---|---|---|
   | **An HTML-comment pair around the generated region** | The base lives on GitHub, so any session re-fills; refill is idempotent; invisible to readers and to `ready.visible` | Two comment lines in every body | A broken pair is refused with its reason | — |
   | A base body file argument | No markers | The base lives in a session's scratch folder, which is what lost the filler before | Lost base = hand rebuild | Not durable (durable handoff) |
   | Cut from the first `### Gates` to the end | No markers | A review with `##` sections or text after the blocks is cut or stacked | Silent text loss | Data loss on a re-fill |
3. **PR-body check: the rules as specified, the Retro notes rule waits, the merged fixtures narrowed** (item 3).
   - Evidence: an Evidence heading, or an image or link in "See it in action". #382's merged body carries its renders there
     and has no Evidence heading; the maintainer accepted it, so the rule takes it. A command alone in "See it in action"
     (as #414) is not evidence.
   - Verdict: the check also requires a CLEAN verdict. The bar is "a clean review at the head" and nothing read the
     verdict; #405's BLOCKED block was caught only because its sha was stale.
   - Gates line: the filler writes it from the gate file, so a reviewer's verdict names the run it rests on and the check
     ties it to the Gates block. #359's and #382's merged bodies predate it: they pass every other rule, and the fixture test
     asserts the gates line is their only finding. That narrows "merged bodies pass", by this call.
   - Retro notes: waits for #330. An option off by default is code nobody runs; on, it fails every PR today (0 of 26 carry
     the block) before #330 says what the notes hold. #330 adds the one rule when it lands.
4. **Landing audit: generic, the plan-issue check cut** (item 4).

   | Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
   |---|---|---|---|---|
   | **track, merged worktrees, `__pycache__`; the plan list cut** | Every check reads GitHub or git, in any project | The plan body can still drift | Findings print one per line; `--audit` re-runs it alone | — |
   | Plan issue as an argument, parse its merged list | Covers #76's drift | The list is prose ("Merged 2026-12-03: #286, …") in one project; a parser invents a format | False findings on any rewrite | Not generic; GitHub's merged PR list is the record, and `track.py --audit` already checks closed issues sit in Done |

   "No `__pycache__` outside the repo" is read as outside what git tracks: any `__pycache__` in a registered worktree,
   since a `.pyc` in the kit trips the trust check. Virtualenvs are skipped, as `hygiene.py` skips them. Follow-up: the
   plan issue drops its merged list (a comment on #339).
5. **Render script: stays out of the kit** (item 5).

   | Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
   |---|---|---|---|---|
   | **Stay out; use `tests/shots.sh`; the extras go to #389** | No new dependency, not even optional | Dark and light and `scrollWidth` wait for #389 | `tests/shots.sh` already runs in a pinned container | — |
   | Optional in the kit, skip when Playwright is missing | One command in every project | A dependency-shaped hole: kit code no gate can run; duplicates `tests/shots.py` | A skip that hides a missing render | A new dependency is never worth a few lines |
6. **`resume --check`: out** (item 6). Config files: the orchestrator validates its config when it loads and mints the
   token (the Keychain item) before any dispatch (`orchestrator/platform_gh.py`), so a missing item already fails first and
   loud. Keychain is macOS and one session's setup, not a kit concern. Worktrees: the landing audit. The smallest complete
   change is none.
7. **Tests: one G3 section running one Python file.** Section 33b in `tests/sections/track.sh`, after provenance's 33,
   is `python3 "$KIT/tests/merge_bar_test.py" || fail "33b: ..."`; `tests/sections.order` gains `33b`. Cases print
   `ok <name>` or `FAIL <name>: <why>`, as `tests/prop.py` does, and later tasks add cases without touching shell. The test
   file builds its own fake gh (a Python script on `PATH` that logs argv and stdin and answers from canned JSON) and its own
   git fixtures, so section 32's fake stays as it is. Alternative: a section per script: three more `.sh` edits, each one
   a refused edit for a builder.
8. **Docs fold in #379** (item 1's "say which", and REQ-V170-11). A check whose format is written nowhere an author looks
   fails PRs for reasons the kit does not state. #379's done-when (final-pr.md template, next-task.md, goal.md) is the
   smallest place, so task 5 does it and closes #379.

**Fit:** retro 4's first sprint-5 item; every later story merges through it · verdict: must (tasks 1 to 4), prio (5, 6).

**Reversibility:** two-way doors: each task is one revertable PR, and the scripts are additive. Reverting task 3 brings
back the out-of-repo script, which stays on disk until task 7.

**Fitness functions** (measured at retro 5): the landing audit at 0 on three landings in a row; merges into an integration
branch that did not go through the bar: 0 (`gh pr list --state merged` against the bar's output on the issues); PR bodies
merged with a missing part, a placeholder or no evidence: 0; merged Review blocks that say CLEAN over a listed must-fix
item: 0.

## Tasks

Touches per task, in the orchestrator's `- **Touches:**` form. Each code task is test first: the named cases are red on the
base, green after. New files are named without backticks until they exist.

### Task 1: the PR-body check (#400)

- **Touches:** kit/scripts/pr_body.py (new), tests/merge_bar_test.py (new), tests/pr_bodies/ (new: four bodies),
  `tests/sections/track.sh` (section 33b), `tests/sections.order`.
- `check` and its CLI as above. Fixtures: #359's and #382's first bodies, fetched read-only with
  `gh api graphql` (`repository.pullRequest.userContentEdits(last: 100) { nodes { createdAt diff } }`; nodes come newest
  first, so the last node is the body as opened), and their merged bodies (`gh pr view <n> --json body`). Every personal
  name becomes "the maintainer" and every login in a URL becomes `owner`; the structure the rules read stays.
- Cases (33b): each missing part; each placeholder, and the same words in a comment, a fence and a code span; each
  evidence case; each Review case; the four real bodies (first: fail; merged: the gates line only); no personal name in
  the fixtures.

**Trade-offs (task 1):**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **A kit script the bar calls, also runnable on a draft** | Deterministic; one rule set for the bar and the author | Regexes on prose can be fooled by a careful writer | One finding per line names the rule | — |
| Prose in the playbooks only | No code | Retro 4: the format missed twice with the prose in place | — | The lesson repeated, so it becomes a check (rule 13) |
| A GitHub Actions check | Runs on every edit | Needs GitHub Actions, which this story may not add | A workflow to maintain | Ruled out |

### Task 2: the filler (#335, #405)

- **Touches:** kit/scripts/pr_body.py (`fill`), tests/merge_bar_test.py.
- Cases (33b): stale review sha, stale gate commit, dirty gate commit, no gate block, no `- reviewed at:`: exit 1 and no
  `PATCH` in the fake gh log; first fill appends the region; second fill is byte-identical; text above and below a pair is
  kept; a base with `### Gates`, an unpaired marker, two pairs and a mismatching `gates at` line are refused; the filled body
  passes `check`; a response body that differs from the sent one exits 2.
- Only one sensible way, given call 2.

### Task 3: the merge bar (#335)

- **Touches:** kit/scripts/merge_bar.py (new), tests/merge_bar_test.py.
- Cases (33b), with a fixture repo and origin as in section 33 and the fake gh: provenance FAIL, provenance exit 2, a check
  finding, a default-branch base, a provenance head that differs from the REST head, a refused `PUT`: each logs no merge (or
  no cleanup after a refused merge) and exits 1. A passing PR: one `PUT` carrying the full 40-hex head, then the `DELETE`.
  Cleanup: fork head, worktree on the branch, open PR based on it, local tip ahead of the head: each keeps the branch and
  prints why.

**Trade-offs (task 3):**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Delete after the worktree and stacked-PR checks** | Rule 20 and rule 5 in code; the remote stays lean | Two reads per merge | A kept branch says why; the audit flags a merged worktree | — |
| `gh pr merge --delete-branch` | One flag | Deletes under a stacked builder (retro 4 pain 6); GraphQL | — | The failure it caused is the reason for rule 20 |
| Never delete; prune by hand | No risk at merge | 148 branches pruned by hand on 12-04 | — | The maintainer asked for branch hygiene |

### Task 4: the landing audit (#335)

- **Touches:** kit/scripts/merge_bar.py (`--audit`, the call after a merge), tests/merge_bar_test.py.
- Cases (33b): `track.py --audit` exit 1 through a fake gh (its findings printed), `--skip-track`, a worktree at a merged
  PR's head, a worktree on a reused branch with a new commit (no finding), a `__pycache__` in a worktree, one inside a
  virtualenv (no finding), a clean fixture (exit 0), a merge followed by a finding (exit 3).
- From this task on, task PRs merge through the kit's bar from the story worktree.

### Task 5: the docs and the body format (#379, #335)

- **Touches:** `kit/playbooks/next-task.md` (step 8), `kit/playbooks/parallel.md` (Landing steps 1 and 5),
  `kit/playbooks/final-pr.md` (template sections 1 and 7, steps 2 and 3), `kit/playbooks/goal.md` (step 1),
  `kit/playbooks/rule-to-gate.md` (step 5), `kit/roles/README.md` (note 4), `kit/roles/gates-and-tools.md`,
  `kit/docs/pipeline.md`, `kit/docs/review-loop.md` (the Review block's `- gates at` line),
  `kit/templates/steering/autonomy.md`, `docs/reference.md`, `CHANGELOG.md`, tests/merge_bar_test.py (the template case).
- Every "until the kit ships it" becomes the script's command. Landing step 5 adds "the bar deletes the merged branch
  after its worktree and stacked-PR checks; delete a branch by hand only after the same checks" (rule 20, #340's half).
- Test: the template case in 33b (section 1 of the final-pr template, with its placeholders filled by a fixed string,
  passes the part rules), `git grep`, G4.

### Task 6: the proof and the recipe (#335)

- **Touches:** `tests/live/github/README.md` (a "Merge bar from a fresh clone" section).
- By hand, with the maintainer's OK for the sandbox writes: clone specter at the story head into a fresh folder under
  `$HOME`, install the kit into a clone of the factory sandbox repo (merge commits allowed, checked 2026-12-07), open a task
  PR into an integration branch there, show one refusal (a body with a placeholder), fill, merge through the bar, and paste
  the transcript as the story PR's Evidence.
- After the story merges (task 7): retire the out-of-repo merge script and filler, point #76 step 5 at the kit command, and comment
  on #389 (the render extras), #330 (the Retro notes rule) and #339 (the plan's merged list). The three-landing audit is
  recorded on #335 as the landings happen; #335 closes after the third.

## Tests

- Tasks 1 to 5: G3 section 33b (`SELFTEST_ONLY=33b sh tests/selftest.sh` while building); each case red on the base.
- Task 5: also G4 and the `git grep`. Task 6: the transcript and the three audits (not gates); G4 for the README.
- Every task: G1 to G4 and G6 (`sh tests/gates.sh --docker`, each rc captured).

## Rollout / rollback

Both scripts install into every project with the kit (`kit/scripts/` is copied whole) on the next release, which is the
maintainer's. Nothing existing changes behaviour: the scripts run only when called. Revert a task's PR, or the story
merge, to undo; the out-of-repo merge script stays on disk until task 7 retires it after the story merges.

## Spec and doc impact

- The kit docs in task 5; `docs/reference.md`; `CHANGELOG.md` under Unreleased.
- `tests/live/github/README.md` (task 6).
- #76's resume steps 2 and 5 and its local-state list (task 7, after the merge; not in git).
