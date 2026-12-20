# v170 The merge bar in the kit — Design

Trust-layer work. Tasks 1 to 4 add two scripts under `kit/scripts/` (guarded: a `.pyc` or an unplanned edit there trips the
trust check) and task 5 edits `kit/playbooks/parallel.md` (a trust-layer file by its own last section). **The factory cannot
deliver any of them.** The session's builders deliver each one by hand on `story/merge-bar/task-<n>`, built on the deep
tier (working rule 3), as a PR into `story/merge-bar/integration`.

Merge split (#343, decision A): tasks 1 to 3 merge into the story branch through today's out-of-repo script; from task 4
on, the kit's own bar merges them, run from the story worktree (specter on itself, and the first landings the audit sees). The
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
| `kit/playbooks/*.md`, `kit/roles/*.md`, `kit/docs/*.md`, `docs/reference.md`, `CHANGELOG.md` | Name the scripts; the body format where PRs are written ([REQ-V170-11]) |
| `tests/live/github/README.md` | The fresh-clone recipe; the proof's transcript goes in the story PR ([REQ-V170-12]) |

New code is Python 3.8+, stdlib and the gh CLI, like its neighbours: `sys.dont_write_bytecode = True`, run with
`python3 -I`, siblings imported by path as `provenance.py` does. No shell file is added. The one shell edit in the story is
the three lines of section 33b (task 1), made by the session itself: a headless builder's `.sh` edit is refused by the
account's managed rule (#307, #414), and a builder hands back instead of working around it. Each new file stays under the
500-line budget for `kit/scripts/*.py` and the 80-line function budget; no new line exceeds 160 characters. No existing
script or orchestrator file changes ([REQ-V170-13]).

### Markers and scopes

The filler wraps what it generates in `<!-- pr_body:fill -->` and `<!-- /pr_body:fill -->`, each a whole line outside
fenced code; a marker quoted in a fence or in inline code is no marker. One ordered pair splits a body into the **base**
(the author's text: the body with the region cut out) and the **region** (the Gates block and the review file). The part,
placeholder and evidence rules read the base, so review text can neither supply a missing part nor fail a correct body with
a quoted `TODO`. The Review rules read the **Review scope**: from the `### Review` line to the closing marker, bounded by
the check itself whatever headings it holds. A body with no marker (hand-written, or from before v170) is read whole for
both, and its Review scope runs to the end of the body. Any other marker count (one marker, two pairs, a closing marker
first), or a `### Gates` or `### Review` line outside the region of a pair, is a finding (`part: fill markers unpaired`),
never a fallback: a deleted closing marker or one hidden by an unclosed fence would otherwise let review text supply parts.
Either way the text is read as `ready.visible` returns it (HTML comments and fences dropped).

### The PR-body check ([REQ-V170-01] [REQ-V170-02] [REQ-V170-03] [REQ-V170-04] [REQ-V170-05])

- `python3 .specs/kit/scripts/pr_body.py check [FILE | - | --pr N --repo OWNER/NAME]`. One `pr_body: <rule>: <detail>`
  line per finding, the rule one of `part`, `placeholder`, `evidence`, `review`; exit 0, 1 or 2. `--pr` reads the body and
  the head with one REST read. `check(body, head=None) -> [finding]` is the function the bar calls in-process with the head
  provenance printed.
- Parts: a label is `^ {0,3}([-*+]\s+)?(\*\*|#{1,6}\s+)<label>` case-insensitive (4 or more spaces render as code), for "In
  one line", "For you" or "For users", "See it in action", "Not in this PR". A label is empty when nothing but markup and
  a colon (or only `...`, `…` or `n/a`) follows it on its line and no non-blank line that is not a label or heading follows before the next one. The
  table: a pipe row whose cells include one matching `before|today` and one matching `after`, then a separator row, then
  at least one body row. #382's header (`| Area | main today | After this PR |`) and #359's
  (`| | Before (main today) | After this PR |`) both match.
- Placeholders, with inline code spans also dropped (so a PR that discusses the check can quote the words): `(filling)`,
  `\bTBD\b`, `\bTODO\b`, `comes with task \d+`, and a template placeholder: a `<...>` as `tiers.PLACEHOLDER` matches it,
  whose text starts with a letter (so `x < 5 and y > 3` and `old <- new -> next` are prose), holds a space and no `=` (an
  attribute, as in `<p align="center">`, has one), does not end in `/` (`<hr />`), and whose first word is not an HTML tag
  name (`details`, `summary`, `img`, `a`, `br`, `sub`, `sup`, `kbd`). A comment hides text only when it starts a line (0 to 3
  spaces) or closes on its line: `shortcut:` a mid-line `<!--` that spans lines is read as text, though GitHub hides it
  inside a paragraph (pr_body.lines).
- Evidence: a heading `#{2,4} Evidence` or a bold `**Evidence` label at a line start, with a non-blank line before the next
  heading; or an image (`![`) or link (`](` or a bare `https://`) between the "See it in action" label and the next label or
  heading. A line matching `Evidence (block|section)` with no Evidence heading fails with its line number. `shortcut:` any
  link passes, the PR's own URL included; require a link to a file or a run if a body ever games it.
- Review, in the Review scope:
  - exactly one `### Review` line;
  - exactly one verdict line, `^\W*VERDICT\W*:\W*(CLEAN|BLOCKED)\b` case-insensitive, and it says CLEAN;
  - blockers: a heading, a list item (`-`, `*`, `+`, `1.`, `1)`, and the same behind `>`, as `ready.py`'s lead pattern) or
    a bold lead whose text starts with `BLOCKER` or `BLOCKERS` (case-insensitive) fails unless the rest of its line matches
    `^\W*(none|0)\W*$`; for a heading, the section up to the next heading must be exactly one such line. So
    `- BLOCKER: None of the callers check x` and `### BLOCKER` / `None at first; on re-read:` / an item both fail. #382's
    `### BLOCKER` / `None.` passes; #414's `#### Round-1 blocker: closed` does not start with the word and passes;
  - blocker rows: a table row whose first cell, markup stripped, is `blocker` or `blockers` fails, whatever its column count
    or empty cells (a blocker row in a CLEAN review is a contradiction); #382's `## A. Provenance` table has none;
  - must-fix: a list item (as above) or table row matching `must[- ]fix`, case-insensitive. Prose does not count, so #359's "Its four
    must-fix-before-merge items are fixed in #378" passes while the four items listed as bullets would not;
  - exactly one `^- gates at ([0-9a-f]{7,40}): rc (\d+) \(run by [^)]+\)` line, rc 0, and one of its sha and the Gates
    block's `- commit:` a prefix of the other;
  - given a head: the Gates `- commit:`, the gates line's sha and `- reviewed at:` are each a 7 to 40 hex prefix of it.
    This binds the body the check reads to the head provenance checked, though the two reads are seconds apart.

### The filler ([REQ-V170-06] [REQ-V170-07])

- `python3 .specs/kit/scripts/pr_body.py fill --pr N --repo OWNER/NAME --gates FILE --review FILE`.
- Reads the head and the body with one REST read (`gh api repos/<repo>/pulls/<n>`). Then, before any write:
  - neither file holds a fill marker (a marker in a review file would break every later refill), and neither file nor the
    body ends inside an open fence or HTML comment (`pr_body.lines` at the last line), which would hide the markers the
    filler writes and stack a region on every refill;
  - the gate block is the last `### Gates` in the file through its `- verdict:` line; its `- commit:` is 7 to 40 hex, a
    prefix of the head, and not `+dirty`;
  - the review file, read with `pr_body.lines` as the check reads the body it lands in, holds exactly one
    `- reviewed at:` line, the head in full or a prefix of 7 or more; no visible text above its `### Review` line (the
    check's Review scope starts there, so text above would reach the page unread); and no `### Gates` line or second
    Review heading;
  - the review holds exactly one `- gates at <sha>: rc <n> (run by <who>)` line, its sha a prefix of the head. The reviewer
    writes it: it names the gate run the verdict relies on and who ran it, which is what #400 asks; the filler never makes it up;
  - the base's visible text holds no `### Gates` or `### Review` heading, and the markers are absent or one ordered pair.
- Region: the opening marker, the gate block, a blank line, the review file (a `### Review` heading added when it has none),
  the closing marker. It replaces the old region in place, or is appended after a blank line. The playbook templates put the
  empty pair above the attribution footer, so the footer stays last without the filler knowing any footer.
- Writes with `gh api -X PATCH repos/<repo>/pulls/<n> --input -` (JSON on stdin, so no body size limit on argv), and
  compares the `body` the response returns with what it sent: a difference is exit 2.

### The merge bar ([REQ-V170-08] [REQ-V170-09])

`python3 .specs/kit/scripts/merge_bar.py PR --repo OWNER/NAME [--specs DIR] [--config FILE] [--skip-track]`, run from a
clone of the base (never the PR's own checkout, as `provenance.py` requires); `--specs` defaults to `.specs` under the
working directory's repo root, never provenance's own default, the kit's source folder in specter (#421). Precondition,
in its docstring and the playbooks: the repo allows merge commits (`merge_method=merge` is fixed, as provenance's clean-merge walk and the story
history assume); a 405 from GitHub prints that hint.

1. `git fetch --quiet origin pull/<n>/head <base>`; facts with one REST read: state, merged, draft, base ref, head ref,
   head sha, head repo; the repo's default branch with a second. Refused with exit 1: a PR that is not open (its state is
   printed, so a rerun after a merge says "already merged", never "nothing merged"), a draft ("mark it ready": a draft is
   the author's "not done"), and a base that is the default branch (the final story PR is the maintainer's merge,
   `kit/playbooks/final-pr.md` step 6).
2. `python3 -I <kit>/provenance.py <n> --repo <repo> --specs <specs>` as a child process; its exit code is read from the
   process. Non-zero: print its output, exit 1. On 0, the head is the 40-hex sha after `--match-head-commit` in its output,
   and it must equal the REST head; otherwise exit 1.
3. `pr_body.check(body, head)` on the REST body: any finding prints and exits 1.
4. A REST re-read: a state, draft, base, head or body other than step 1's refuses (exit 1). Then
   `gh api -X PUT repos/<repo>/pulls/<n>/merge -f merge_method=merge -f sha=<head>`. GitHub refuses with 409 when the
   head moved after step 2, the REST form of `--match-head-commit`. Non-zero: re-read the PR. Not merged: exit 1, no
   cleanup. Merged (the call failed after GitHub merged, a timeout or a 5xx on the response): go on, and exit 3.
5. Re-read the base ref. If it differs from step 1's (a retarget between the read and the merge, which the `sha` does not
   pin), exit 3 naming both, before cleanup. The real control against a merge into the default branch is that branch's
   ruleset (a required human review); step 1's refusal and this re-read only make the bar honest about it.
6. Cleanup, each condition checked and reported: a head that is the default branch (a back-merge) and a fork head are
   never deleted, nor a branch another open PR uses as its head (`pulls?state=open&head=<owner>:<ref>`, read first),
   nor a protected one (`GET repos/<repo>/branches/<ref>` before any retarget; a 404 there is no keep: the
   retargets still run, then the `DELETE` decides); `git worktree list --porcelain` shows no
   worktree on `refs/heads/<head ref>` and none detached at the merged head. Each open PR with `base=<head ref>` is
   retargeted first, `gh api -X PATCH repos/<repo>/pulls/<m> -f base=<merged PR's base>`; a failed retarget keeps the
   branch. Then `gh api -X DELETE repos/<repo>/git/refs/heads/<head ref>`. The local branch goes (`git branch -D -- <head
   ref>`) only when `refs/heads/<head ref>` is the merged head (any other tip holds unpushed work) and
   `git for-each-ref --contains <merged head> refs/heads/` lists no other branch that is not merged into the fetched base:
   a stacked builder's branch cut from this one still needs the ref for `git rebase --onto` (retro 4 pain 6), so the ref
   stays, named in the output, and is deleted by hand once that branch has rebased (parallel.md Landing step 5). Branch names are URL-encoded in every REST path
   and query.
7. The landing audit; a finding makes the exit code 3.

Exit 0: merged, cleaned, audit clean. 1: refused, nothing merged. 2: bad argument or tool failure before the merge call. 3:
merged, with a merge-call error, a base mismatch, a cleanup failure or an audit finding printed. Exit 3 is never retried:
the playbooks say to clear the findings and run `merge_bar.py --audit` to 0 before the next merge.

The out-of-repo merge script (~/.specter-run/merge-at-bar.sh) goes away once the story merges (task 7): #76's resume step 5
then reads `python3 kit/scripts/merge_bar.py <pr> --repo <repo> --specs .specs`. A one-line wrapper would keep state outside
the repo, which is what #335 removes.

### The landing audit ([REQ-V170-10])

`merge_bar.py --audit --repo OWNER/NAME [--config FILE] [--skip-track]`, read-only; exit 0 clean, 1 a finding, 2 a bad
argument or a git or gh failure of the audit itself:

- `python3 -I <kit>/track.py --audit --repo <repo> [--config FILE]`: exit 1 reports its lines, and exit 2 is a finding
  ("track: could not run" and its last stderr line), not an audit error. `--skip-track` prints `track: skipped` for a project
  without a board.
- Each registered worktree on a branch: `gh api "repos/<repo>/pulls?state=closed&head=<owner>:<branch>"`; a merged PR whose
  head sha is the worktree's `HEAD` is a finding (a reused branch with new commits is not).
- The kit folder the bar runs from, as a path from a repo root read from the script's own path with no git call (G3
  runs a copy without `.git`): `.specs/kit/` when the folder above `kit/` is `.specs`, else the kit folder's own name
  (`kit/` in specter itself). In each registered worktree of the working directory's repo, walked without following links: a `__pycache__` folder is a finding, since a `.pyc` there
  trips the trust check (`kit/scripts/guards.py` and every kit script set `dont_write_bytecode`). Elsewhere `__pycache__` is
  normal in a Python project and no finding.
- A local branch whose upstream is `[gone]` (`for-each-ref --format=%(upstream:track)`; the bar drops the remote-tracking
  ref with its `DELETE`), checked out in no registered worktree, whose tip some `origin/` ref holds (unpushed commits are
  never flagged), and kept by no other local branch: one that has the tip on its first-parent chain (a stacked branch
  builds on it; a base takes it through a merge's second parent, so a local base pulled past the merge keeps nothing,
  #421) and that no `origin/` ref holds besides its own upstream and its same-named `origin/` ref (its own push is no
  merge, so a pushed stacked branch keeps it): a finding, "delete it". No REST call (spec review advisory 5).

### Known gaps

- `shortcut: orchestrator/assemble.py writes the review-loop table form with none of the five parts, no Evidence, no VERDICT:
  line and no gates line, so the check refuses factory-built bodies; upgrade when #368 publishes task PRs to an integration
  branch, which must adapt assemble.py's body to the check.` No factory body reaches the bar today: the orchestrator opens
  its PRs against the default branch, and a ported scratch-copy PR (`tests/live/factory/README.md` step 3 of section 5, as it was then) is opened at specter
  by the session, which writes its body to the format.
- Blockers named with other words ("Critical", "P1", a `### Must fix` heading over plain lines) pass under CLEAN: the
  limit of a word rule. The inspector card names the vocabulary (task 5), and the fitness function counts misses.
- The filler's write can lose an author's edit made between its read and its PATCH: GitHub's REST API has no
  conditional write for a PR body. The window is seconds.
- The `protected` flag of `GET branches/<ref>` does reflect rulesets: checked live on the factory sandbox (task 6, #422),
  where a branch under only a ruleset deletion rule, and the ruleset-guarded default branch, read `protected: true`, and
  the bar kept the branch. No `rules/branches` read is needed.
- `shortcut:` a local base fast-forwarded by hand to a landed branch's tip (no merge commit) has that tip on its
  first-parent chain, so it keeps the landed gone ref and the audit misses it; upgrade if such leaks show up at a retro.
- `shortcut:` a local branch pushed without an upstream never reads `[gone]`, so the audit misses it; upgrade if such
  leaks show up at a retro.
- The worktree checks see only the clone the bar runs in; a builder in another clone is invisible (requirements.md, Out of
  scope).
- A PR opened on the merged branch between the bar's list call and its DELETE, or one past the first 100 (the list reads
  one page, `per_page=100`), gets GitHub's own behaviour on the delete. The window is seconds (spec review advisory 7).

## Trade-offs: the controller's calls

1. **Merge bar: one Python script, REST writes, drafts and the default branch refused, the old script retired** (item 1).

   | Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
   |---|---|---|---|---|
   | **Python script, REST merge with `sha`, provenance as a child process** | Runs in any project; exit codes read from processes; no GraphQL write at all (#339) | A draft needs a manual "ready" first | One script to read when a merge is refused; revert the PR to undo | — |
   | Move the shell script into the kit as is | 14 lines, known | `.sh` edits are refused to headless builders (#414); parses provenance's text with `sed`; GraphQL merge | Same | The constraint rules it out |
   | Call `provenance.check` in-process | No child process | Its exceptions and prints become the bar's; a change to its return shape breaks the bar silently | Harder to tell whose error it was | The child process keeps the contract its exit codes already define |

   The default-branch refusal enforces a written rule (final-pr.md step 6, roles note 4); a delegated final merge stays a
   human action on GitHub. Only one sensible way for the old script: it goes away, since a wrapper would keep the
   out-of-repo state #335 removes.
2. **Filler: markers in the body, no base file; the review must be at the head** (item 2).

   | Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
   |---|---|---|---|---|
   | **An HTML-comment pair around the generated region** | The base lives on GitHub, so any session re-fills; refill is idempotent; invisible to readers and to `ready.visible` | Two comment lines in every body | A broken pair is refused with its reason | — |
   | A base body file argument | No markers | The base lives in a session's scratch folder, which is what lost the filler before | Lost base = hand rebuild | Not durable (durable handoff) |
   | Cut from the first `### Gates` to the end | No markers | A review with `##` sections or text after the blocks is cut or stacked | Silent text loss | Data loss on a re-fill |

   The filler and the bar are stricter than provenance: provenance accepts a review at an ancestor plus clean merges of the
   base, but the filler takes only a review at the head (#405), and the bar's `check(body, head)` requires `- reviewed at:`
   to prefix the head, so that allowance never reaches a merge. Cost: a merge of the base into a task branch forces a
   re-review. Task 5 rewrites `kit/docs/review-loop.md`'s provenance paragraph so it promises nothing the bar refuses;
   `provenance.py` itself is unchanged.
3. **PR-body check: the rules as specified, the Retro notes rule waits, the merged fixtures narrowed** (item 3).
   - Evidence: an Evidence heading, or an image or link in "See it in action". #382's merged body carries its renders there
     and has no Evidence heading; the maintainer accepted it, so the rule takes it. A command alone in "See it in action"
     (as #414) is not evidence.
   - Verdict: the check also requires one `VERDICT: CLEAN` line, and accepts only that form. The bar is "a clean review at
     the head" and nothing read the verdict; #405's BLOCKED block was caught only because its sha was stale. Task 5 adds the
     line to review-loop.md's Review block, so the kit's own format passes.
   - Gates line: the reviewer writes `- gates at <sha>: rc <n> (run by <who>)` in its review file, naming the run its
     verdict relies on and who ran it (#400's widening: #383, #385, #391 and #394's reviewers did not run the gates). The
     filler refuses a review without it; the check ties it to the Gates block and to the head.
   - Merged fixtures: #382's merged body passes every rule except the gates line, and #359's every rule except the gates
     line and the verdict line (its verdict is a bold `**CLEAN**`). Both predate the rules; the test asserts exactly those
     findings. That narrows #400's "merged bodies pass", by this call.
   - Retro notes: waits for #330. An option off by default is code nobody runs; on, it fails every PR today (0 of 26 carry
     the block) before #330 says what the notes hold. #330 adds the one rule when it lands.
4. **Landing audit: generic, the plan-issue check cut** (item 4).

   | Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
   |---|---|---|---|---|
   | **track, merged worktrees, `__pycache__` in the kit folder; the plan list cut** | Every check reads GitHub or git, in any project | The plan body can still drift | Findings print one per line; `--audit` re-runs it alone | — |
   | Plan issue as an argument, parse its merged list | Covers #76's drift | The list is prose ("Merged 2026-12-03: #286, …") in one project; a parser invents a format | False findings on any rewrite | Not generic; GitHub's merged PR list is the record, and `track.py --audit` already checks closed issues sit in Done |
   | `__pycache__` anywhere in a worktree | Catches more | Every Python project's test runs leave gitignored caches: every landing exits 3 and callers learn to ignore it | Noise | Only the kit folder is a trust path |

   "No stray `__pycache__` outside the repo" is read as: none in the kit folder of any worktree, where a `.pyc` trips the
   trust check. Follow-up: the plan issue drops its merged list (on #339).
5. **Render script: stays out of the kit** (item 5).

   | Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
   |---|---|---|---|---|
   | **Stay out; use `tests/shots.sh`; the extras go to #389** | No new dependency, not even optional | Dark and light and `scrollWidth` wait for #389, which is specter's own: projects get no render tool | `tests/shots.sh` already runs in a pinned container | — |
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
8. **Docs fold in #379** (REQ-V170-11). A check whose format is written nowhere an author looks fails PRs for reasons the
   kit does not state. #379's done-when (final-pr.md template, next-task.md, goal.md) is the smallest place, so task 5 does
   it and closes #379.
9. **Stacked PRs: the bar retargets them itself.**

   | Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
   |---|---|---|---|---|
   | **REST `PATCH` of each stacked PR's base, then delete; keep the local ref while a stacked branch contains it** | No reliance on GitHub's behaviour; no leaked branch; rule 5 and rule 20 in code | One list call and one `PATCH` per stacked PR; a local ref can linger until its stacked branch rebases | Each retarget and kept ref is printed | — |
   | Rely on GitHub's retarget on delete | No code | Retro 1 pain 8 recorded a stacked PR (#112) closed instead; tasks 4 and 5 merge through the bar before task 6 could prove it | A closed PR cannot reopen until the branch is restored | Working rule 5 stands as recorded |
   | Keep the branch while a PR is stacked on it | Safe | Nothing deletes it later, and the audit does not list it | Branches leak | Leaks |

   The worktree check alone misses rule 20: a stacked builder works on its own branch cut from the merged one, so the
   `for-each-ref --contains` check keeps the local ref its rebase names.

**Fit:** retro 4's first sprint-5 item; every later story merges through it · verdict: must (tasks 1 to 4), prio (5, 6).

**Reversibility:** two-way doors, the scripts are additive. Tasks 2 to 4 build on task 1's `check`, so revert in reverse
order (or the whole story merge). Reverting task 3 brings back the out-of-repo script, which stays on disk until task 7.

**Fitness functions** (measured at retro 5): the landing audit at 0 on three landings in a row; merges into an integration
branch that did not go through the bar: 0 (`gh pr list --state merged` against the bar's output on the issues); PR bodies
merged with a missing part, a placeholder or no evidence: 0; merged Review blocks that say CLEAN over a listed blocker or
must-fix item: 0.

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
- Cases (33b): each missing and each empty part; labels only in the region; one marker, two pairs, a `### Review` below
  the closing marker; each placeholder, and the same words in a
  comment, a fence, a code span and the region; HTML tags; each evidence case; each Review case of REQ-V170-04; the four
  real bodies with their exact findings; the structural scrub case (URL owners are `owner`, no `@login`).
- Review step (manual, not committed): grep the fixtures for the maintainer's name and login.

**Trade-offs (task 1):**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **A kit script the bar calls, also runnable on a draft** | Deterministic; one rule set for the bar and the author | Regexes on prose can be fooled by a careful writer | One finding per line names the rule | — |
| Prose in the playbooks only | No code | Retro 4: the format missed twice with the prose in place | — | The lesson repeated, so it becomes a check (rule 13) |
| A GitHub Actions check | Runs on every edit | Needs GitHub Actions, which this story may not add | A workflow to maintain | Ruled out |

### Task 2: the filler (#335, #405)

- **Touches:** kit/scripts/pr_body.py (`fill`), tests/merge_bar_test.py.
- Cases (33b): stale review sha; gates line missing, repeated or stale; stale, short or dirty gate commit; no gate block; no
  `- reviewed at:`; a marker or an unclosed fence in either file: exit 1 and no `PATCH` in the fake gh log. First fill appends the region; a
  second fill is byte-identical; text above and below a pair is kept; a marker in a fence or code span is no marker; a base
  with `### Gates`, an unpaired marker and two pairs are refused; the filled body passes `check`; a response body that
  differs from the sent one exits 2.
- Only one sensible way, given call 2.

### Task 3: the merge bar (#335)

- **Touches:** kit/scripts/merge_bar.py (new), tests/merge_bar_test.py.
- Cases (33b), with a fixture repo and origin as in section 33 and the fake gh: a merged PR, a closed PR, a draft, a
  default-branch base, provenance FAIL, provenance exit 2, a check finding, a provenance head that differs from the REST
  head: each logs no merge and exits 1. A refused `PUT` with the PR unmerged: exit 1, no cleanup; with the PR merged: exit
  3. A base that changed during the merge: exit 3. A 405 prints the merge-commit hint. A passing PR: one `PUT` carrying
  the full 40-hex head, then the `DELETE` with the branch URL-encoded. A stacked open PR: its `PATCH` precedes the `DELETE`
  in the gh log; a failed `PATCH` keeps the branch. Cleanup: fork head, worktree on the branch, detached worktree at the
  head, local tip ahead of the head, a local branch cut from the head: each keeps the branch (or its local ref) and prints
  why.

**Trade-offs (task 3):**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **Retarget stacked PRs, then delete after the worktree and contains checks** | Rules 5 and 20 in code; the remote stays lean | A few calls per merge | A kept branch says why; the audit flags a merged worktree | — |
| `gh pr merge --delete-branch` | One flag | Deletes under a local builder (retro 4 pain 6); GraphQL | — | The failure it caused is the reason for rule 20 |
| Never delete; prune by hand | No risk at merge | 148 branches pruned by hand on 12-04 | — | The maintainer asked for branch hygiene |

### Task 4: the landing audit (#335)

- **Touches:** kit/scripts/merge_bar.py (`--audit`, the call after a merge), tests/merge_bar_test.py.
- Cases (33b): `track.py --audit` exit 1 through a fake gh (its findings printed), track exit 2 (a finding), `--skip-track`,
  a worktree at a merged PR's head, a worktree on a reused branch with a new commit (no finding), a `__pycache__` in the kit
  folder of a worktree, one in a source folder (no finding), a gone local branch (a finding) and one kept by an unmerged
  branch or a worktree (no finding), a clean fixture (exit 0), a merge followed by a finding (exit 3). From the #420
  comment: cleanup keeps a protected branch, and a draft flip or a base retarget before the `PUT` refuses.
- From this task on, task PRs merge through the kit's bar from the story worktree.

### Task 5: the docs and the body format (#379, #335)

- **Touches:** `kit/playbooks/next-task.md` (step 8), `kit/playbooks/parallel.md` (Landing steps 1 and 5),
  `kit/playbooks/final-pr.md` (template sections 1 and 7, steps 2 and 3), `kit/playbooks/goal.md` (step 1),
  `kit/playbooks/rule-to-gate.md` (step 5), `kit/roles/README.md` (the decision-rights row and note 4),
  `kit/roles/gates-and-tools.md`, `kit/roles/inspection-manager.md`, `kit/roles/maintainer.md`, `kit/docs/pipeline.md`,
  `kit/docs/review-loop.md` (step 5, the provenance paragraph, and the Review block: the `VERDICT:` line and the gates
  line), `kit/roles/inspector.md` and `kit/adapters/claude/agents/inspector.md` (the review file holds the `VERDICT:` line,
  the gates line, and names blockers with the word BLOCKER),
  `kit/templates/steering/autonomy.md`, `docs/reference.md`, `CHANGELOG.md`, tests/merge_bar_test.py (the two doc cases).
- Every "until the kit ships it" and "the merge-at-bar script" becomes the script's command or "the merge bar". next-task.md
  step 8 and parallel.md Landing say: exit 3 means merged, never retry, clear the findings and run `merge_bar.py --audit` to
  0 before the next merge; the repo must allow merge commits. Landing step 5 adds "the bar deletes the merged branch after
  its worktree checks; delete a branch by hand only after the same checks" (rule 20, #340's half). goal.md: run the check
  on the day-one draft story PR; only `review:` and `evidence:` findings may remain.
- Tests: two cases in 33b (section 1 of the final-pr template, its placeholders replaced by fixed text, passes the part
  rules; review-loop.md's Review example passes the Review rules), G4, and
  `git grep -n -i -E "until (the kit|that script|the merge-at-bar script) ships|merge-at-bar" kit/` finding nothing (the
  pattern skips pipeline.md's "The kit ships no queue").

### Task 6: the proof and the recipe (#335)

- **Touches:** `tests/live/github/README.md` (a "Merge bar from a fresh clone" section).
- By hand, with the maintainer's OK for the sandbox writes: clone specter at the story head into a fresh folder under
  `$HOME`, install the kit into a clone of the factory sandbox repo (merge commits allowed, checked 2026-12-07), open a task
  PR into an integration branch there and a second PR stacked on it, show one refusal (a body with a placeholder), fill,
  merge the first through the bar, show the bar retargeting the stacked PR to the integration branch before the delete, and paste the transcript as
  the story PR's Evidence.
- After the story merges (task 7): retire the out-of-repo merge script and filler, point #76 step 5 at the kit command, and
  comment on #389 (the render extras), #330 (the Retro notes rule) and #339 (the plan's merged list). The three-landing
  audit is recorded on #335 as the landings happen; #335 closes after the third.

## Tests

- Tasks 1 to 5: G3 section 33b (`SELFTEST_ONLY=33b sh tests/selftest.sh` while building); each case red on the base.
- Task 5: also G4 and the `git grep`. Task 6: the transcript and the three audits (not gates); G4 for the README.
- Every task: G1 to G4 and G6 (`sh tests/gates.sh --docker`, each rc captured).

## Rollout / rollback

Both scripts install into every project with the kit (`kit/scripts/` is copied whole) on the next release, which is the
maintainer's. Nothing existing changes behaviour: the scripts run only when called. Revert task PRs in reverse order, or
the story merge, to undo; the out-of-repo merge script stays on disk until task 7 retires it after the story merges.

## Spec and doc impact

- The kit docs in task 5; `docs/reference.md`; `CHANGELOG.md` under Unreleased.
- `tests/live/github/README.md` (task 6).
- #76's resume steps 2 and 5 and its local-state list (task 7, after the merge; not in git).
