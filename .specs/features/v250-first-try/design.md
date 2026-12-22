# v250 First try — Design

Trust-layer work in two places: `kit/scripts/gates.py` writes the gate claim every PR carries, and
`kit/scripts/pr_body.py` is half of the merge bar. Tasks 1 and 3 change them: built by hand on deep, reviewed deep and
adversarially. Task 4 adds `kit/scripts/handover.py`, which pushes commits and writes PR bodies but decides nothing the
bar trusts: standard build, deep review. Task 2 is `tests/gates.sh` and tasks 1 and 4 each add one line to a G3
section: **shell, the controller edits by hand (a managed rule)**; the builders hand over the exact lines. Task 5 is
cards and playbooks. Task PRs merge into `story/first-try/integration` at the bar; the maintainer merges the story PR.

## Depends on (by name, not re-specified)

| From | What this story calls | Used by |
|---|---|---|
| `kit/scripts/provenance.py` (unchanged) | A PASS when the head is the reviewed sha or reaches it through clean merges of the base only | Q2, task 3 |
| `kit/scripts/merge_bar.py` (unchanged) | Provenance first (its step 3), then `pr_body.check(body, head)` (its step 4) | Q2, task 3 |
| `kit/scripts/spec_graph.py` `NUM` | The task checkbox pattern, so `handover.py` ticks the line every other tool reads | task 4 |
| `kit/scripts/hygiene.py` | The G1 checks a last edit most often breaks (#535) | task 4 |
| The factory Colima profile (#438) | `~/.colima/factory/docker.sock`; mounts `~/.specter-run` and the projects folder only | task 2 |

## Approach ([REQ-V250-01] to [REQ-V250-09])

Bind every gate run to a sha and every handover to a body that already passes; leave the bar's rules as they are except
the two that refuse honest bodies.

| Piece | Where | REQs |
|---|---|---|
| `--head SHA --base REF`: merge-tree first, the copy, the table in the copy, cleanup; `- started at:` | `kit/scripts/gates.py` (193 lines, budget 500) | [REQ-V250-01] [REQ-V250-02] |
| The container path streams `git archive`; the factory socket; a no-Docker exit; a named container | `tests/gates.sh` (shell: the controller) | [REQ-V250-03] |
| `skeleton`; the closed-blocker form; the reviewed-at form rule | `kit/scripts/pr_body.py` (412 lines) | [REQ-V250-04] [REQ-V250-06] [REQ-V250-07] |
| Tick, evidence, body links, hygiene, check | new `kit/scripts/handover.py` | [REQ-V250-05] |
| Builders call skeleton and handover; reviewers cite the gate line; one gate command | `kit/roles/builder.md`, `kit/roles/inspector.md`, `kit/playbooks/next-task.md`, `kit/playbooks/final-pr.md`, `kit/docs/review-loop.md` | [REQ-V250-08] |

### The head run ([REQ-V250-01] [REQ-V250-02])

```
python3 kit/scripts/gates.py --specs .specs --head <sha> --base origin/<base branch> > $TMPDIR/gates-<sha7>.out
```

1. Resolve both with `git rev-parse --verify --end-of-options <x>^{commit}`; either missing: exit 2, nothing run.
2. `git merge-tree --write-tree <base> <sha>`: exit 1 (conflict) prints `rebase first` and exits 2. The caller fetches
   the base first; `gates.py` makes no network call.
3. `tempfile.mkdtemp(prefix="gates-<sha7>-")` under `<git common dir>/specter/heads/` (since #765; first `$TMPDIR`), an
   exclusive `flock` on that folder held to exit (#774), then `git worktree add --detach <dir> <sha>`.
4. Run the table from `<dir>/.specs/steering/spec-rules.md` with `root = <dir>`, exactly as a plain run does (the same
   rows, the same parallel lanes, the same block).
5. `finally`: `git worktree remove --force <dir>`, then `git worktree prune`. A SIGTERM handler raises `SystemExit`, so
   the `finally` runs on TERM and Ctrl-C too; a SIGKILL leaves the folder, and since #774 the next `--head` run removes
   every copy no lock holds that is a minute old or more, registration too.

`- started at:` is `commit(root)` taken before the first row, printed above `- commit:`. It is not a `- <label>: pass`
row, so `ready.check_gates` ignores it, and `pr_body.py fill` copies the block whole. A plain run keeps working as
today, so the pre-push hook and installed projects see one new line and nothing else.

The table the copy runs is the head's own, as in a plain run on a checked-out branch; provenance still judges the block
against the base's table.

### The container path ([REQ-V250-03])

Today `--docker` lists the files on the host and the container tars them from a bind mount of the checkout. The factory
profile does not share `$TMPDIR`, so a copy there mounts empty. When `git status --porcelain` is empty, the host pipes
`git archive --format=tar HEAD` into `docker run -i` and the container untars it into `/tmp/s`: no mount, 0.1 s for
the 678 tracked files (measured 2026-12-12; the host `tar` of the same files took 1.5 to 5 s under the scanners). A
dirty checkout keeps today's mount, so a hand run on a work tree still sees its edits.

Docker choice, before anything runs: `DOCKER_HOST` set by the caller wins; else `~/.colima/factory/docker.sock` when
`docker -H unix://... info` answers; else the current context when `docker info` answers; else exit 2 with the
no-Docker line. The container is `--name specter-gates-$$`; a `trap` on INT and TERM runs `docker rm -f` on it.

### The skeleton ([REQ-V250-04])

`pr_body.py skeleton` prints `final-pr.md` section 1's five parts, built from `PARTS` (so a label cannot drift from
what `check` reads), a `| Area | Before | After |` table, `### Evidence`, then the two marker lines. Every slot is a
`<...>` placeholder, which the check already flags, so an unfilled skeleton cannot pass.

### The handover ([REQ-V250-05])

```
python3 .specs/kit/scripts/handover.py --pr <n> --repo <owner/name> --task <feature>/<n> [--shots <dir>]
```

Run on the task branch after its last commit, by whoever hands the PR over: the session in a hand-run project, or a
builder whose brief has it push (the builder card's Never list stays for the rest). Steps, each skipped when already done:

1. `git status --porcelain` not empty: exit 2. What is handed over is a commit, never a work tree (#535).
2. The tick: `NUM` finds exactly one line for task n; ` ` becomes `x`; `git commit --only <tasks.md>` with
   `docs(specs): tick <feature> task <n>`. Then `git push` (the branch's upstream; none: exit 2 with the command to set
   it). The head moves here, so the gate run comes after the handover.
3. The evidence: `git fetch origin evidence` (missing on the remote: the first commit has no parent); for each
   `*.png|*.jpg|*.jpeg|*.gif` in `--shots`, `git hash-object -w`; with a temporary `GIT_INDEX_FILE`,
   `read-tree origin/evidence`, `update-index --add --cacheinfo` at `<pr>/<name>`, `write-tree`,
   `commit-tree -p origin/evidence`, then `git push origin <commit>:refs/heads/evidence` (no force). A rejection fetches
   `evidence` and redoes the step once. The link lines go under `### Evidence` in the body (read and written with
   `pr_body.read` and `pr_body.write`); a missing heading is added above the opening fill marker.
4. `hygiene.py --specs <specs>` (about 3 s): a red line exits 1 before the body is judged.
5. `pr_body.check(body)` with no head; `review:` findings are dropped (the review comes later, `final-pr.md` step 3).
   Any other finding: exit 1. Else `handover: ready at <sha>` and exit 0.

It never touches the fill region, never marks a PR ready and never merges.

### The blocker rule ([REQ-V250-06])

In `blocker()`, after `BLOCKERS?\b`, a list item or bold lead whose remaining text matches
`\s*[\w#./-]*\s*(?:\([^()]*\))?\s*[:,.-]?\s*(?:fixed|closed|resolved)\b` (case-insensitive) returns False. Headings are
untouched: a `### Blockers` section must still say only none or 0. See Q1 for the trust trade-off.

### The reviewed sha ([REQ-V250-07])

In `review_rules`, `reviewed at` leaves the head loop and keeps its own rule: exactly one line, 7 to 40 hex. In
`fill_body`, the same. The Gates commit and the gates line stay bound to the head, so after a clean merge of the base
the controller re-gates at the new head (`gates.py --head`) and the review file's gates line names that run. See Q2.

### AGENTS.md (proposed text, the maintainer's edit)

The story PR proposes replacing the "Normal way to run them" sentence with: "Agents gate a head with
`python3 kit/scripts/gates.py --specs .specs --head <sha> --base origin/<base>`: it refuses a head that conflicts with its base, runs
the table in a detached copy under `$TMPDIR` (each row in the container, on the factory Colima profile when it is up)
and removes the copy. By hand: `sh tests/gates.sh --docker`; the bare command runs on the host." The G1 to G6 rows stay.

## What each step costs and saves

Working rule 25: every check says what it removes.

| Step | Adds | Saves |
|---|---|---|
| merge-tree before the run | under 1 s | a full run on a head that cannot merge: about 9 min in the container (#527) |
| The copy, added and removed by the script | under 1 s | voided runs (five named above, about 9 min each), about 15 hand-typed commands per two stories, the hand cleanup of a stopped run |
| `- started at:` | 0 s | reading two files to learn whether the head moved |
| `git archive` over stdin | 0.1 s (less than the mount it replaces) | the empty-mount refusal on the factory profile; a copy under `$TMPDIR` |
| Docker probe and named container | about 0.3 s | a red row from a missing daemon, a host fallback of 69 min, the hand `docker rm` |
| `skeleton` | 0 s | the #549 refusal and its body patch |
| `handover.py` | about 10 s (tick and push 3, evidence 3, hygiene 3, check 1) | a bar bounce (#549), a void G1 run and fix round (#535, about 10 min), the hand ticks of three stories, the controller's evidence push (#547) |
| Closed-blocker form | 0 s | a hand reword per re-verify review (#547, #585) |
| Reviewed sha left to provenance | 0 s | a whole re-review per merge of the base (#580: about 15 min and a deep dispatch) |
| Reviewers cite the gate line | 0 s | a G3 or G6 re-run per review (9 min in the container, up to 69 on the host) |

## Decisions

### Q1 How does the blocker rule treat a closed blocker in a re-verify review?
#557 asks for it. A re-verify review lists the earlier findings and says each is fixed; "Blocker 1 (...): fixed" failed
the check twice (#547, #585) and was reworded by hand.
- a: Stays strict; the inspector card says to write "Earlier finding 1: fixed" — no code; the rule keeps its one meaning; reviewers wrote "Blocker" twice in two stories despite the card, so the hand rewords go on.
- b: `### Notes` is out of the blocker rule — one line; any open blocker a reviewer puts under Notes passes, and the VERDICT line is then the only guard.
- c: A closed form: a blocker item whose words after its id start with fixed, closed or resolved passes, anywhere; every other form fails, headings included — about 3 lines and four planted cases; it trusts a reviewer's "fixed" as it already trusts "VERDICT: CLEAN", and an open blocker still fails under any heading.
- recommended: c
- decided: c 2026-12-12 maintainer (#587)

### Q2 Must the reviewed sha be the head for fill and check?
Provenance, which the bar runs first, accepts a review followed by clean merges of the base; `fill` and `check` want
the head, so a merge of the story branch costs a whole re-review (#580).
- a: Keep the head rule — no change; every merge of the base costs a review round (about 15 min, a deep dispatch).
- b: `fill` and `check` test the line's form only; provenance decides the relation — about 4 lines, the same answer the bar already gets from provenance, at 0 s; run alone, `check` no longer catches a stale review, so it says so in its doc.
- c: `fill` and `check` repeat provenance's walk — the same answer even when run alone; needs a clone with the PR's commits and the base wherever `fill` runs, and about 20 lines moved out of `provenance.py`.
- recommended: b
- decided: b 2026-12-12 maintainer (#587)

### Q3 What does a gate run do when no Docker answers?
The factory profile is up only while runs need it (#438). Starting it costs about 30 to 60 s; stopping it under a
sibling run breaks that run.
- a: Exit 2 with the start command; the controller starts the profile once per wave — 0 s; one clear stop when it is down.
- b: `gates.sh` starts the factory profile and leaves it up — no stop; a VM starts behind the maintainer's back and stays.
- c: Start it and stop it after the run — no VM left; 30 to 60 s per run, and a stop kills a parallel run.
- recommended: a
- decided: a 2026-12-12 controller (#587)

## Choices made here

| Choice | Why |
|---|---|
| The entry point is `gates.py --head`, not `gates.sh --head` | The PR needs the block, which only `gates.py` prints; it is a kit tool, so every installed project gets it; it is Python, so its tests need no shell edit beyond one line |
| `--base` is required with `--head` | `gates.py` never guesses a command; a wrong default base would pass a head that conflicts, or refuse one that merges |
| A new `handover.py`, not a `pr_body.py` subcommand | `pr_body.py` would pass its 500-line budget; `handover.py` writes commits and pushes, which `pr_body.py` never does |
| Evidence through a temporary index, not a worktree | Nothing to clean up after a stopped run, which is the cleanup this story removes |

## Trade-offs

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **`gates.py --head` plus `handover.py`, two rules loosened to what provenance and a closed form already prove** | Runs bound to a sha, refused before they start when they cannot merge; bodies pass the first time | One mode, one script, two rule changes in the trust layer | The block names both shas; `handover` prints the head it handed over; each task reverts alone | — |
| Keep working rule 19 and hand fixes | No code | About 15 hand commands and five voided runs per two stories, bar bounces | Found by the bar, late | Retro 5's finding |
| A gate run inside the merge bar | The bar sees its own run | A 9 min run inside every merge; the bar needs Docker | Slower merges | #343 slice 2 posts a commit status instead |

**Fit:** milestone 0.14.0 (#556 and #557 under #343); the factory line runs at least once per task, so each minute
saved repeats on every task of every story. Verdict: prio.

**Reversibility and future look:** two-way doors. `--head` is an added mode; the two rule changes revert in one commit
each. Slice 2's commit status can be posted from the same `--head` run.

## Tests

- `tests/gates_head_test.py` (task 1, new, Python; one line in `tests/sections/lint.sh` by the controller): the source
  edit during a run, the conflict refusal, cleanup after green, red and TERM, the missing `--base`, `- started at:` in
  both modes, `ready.check_gates` unchanged by the new line.
- `tests/merge_bar_test.py` (task 3, existing, run by G3 section 33b): the skeleton cases, the four closed-blocker
  cases, the reviewed-at cases; the cases that pinned the reviewed-at head rule change their expected finding, each
  named in the task PR.
- `tests/handover_test.py` (task 4, new, Python, with a fake `gh` like `merge_bar_test.py`'s; one line in
  `tests/sections/track.sh` by the controller).
- Task 2: the scripted transcripts of REQ-V250-03 in the task PR (they need Docker, so no gate runs them).
- Every task: `sh tests/gates.sh --docker` exits 0; from task 2 on, through `gates.py --head`.

## Rollout / rollback

Projects get `gates.py --head`, the `- started at:` line, `pr_body.py skeleton`, the two rule changes and
`handover.py` on the next release; no config and no installer change (the installer copies `kit/scripts/*`). A plain
`gates.py` run, the pre-push hook and the bar behave as today apart from the new line and the two loosened rules.
Rollback: revert the task PR; the controller's two section lines go with tasks 1 and 4.

## Spec and doc impact

`kit/roles/builder.md`, `kit/roles/inspector.md`, `kit/playbooks/next-task.md`, `kit/playbooks/final-pr.md`,
`kit/docs/review-loop.md`, `docs/reference.md` (the two commands), `CHANGELOG.md`; the docstrings of `gates.py` and
`pr_body.py`. Working rule 19 in `docs/retro/ledger.md` points to `gates.py --head` once it lands. AGENTS.md: the
proposed paragraph above, flagged on the story PR as the maintainer's edit.
