# v430 Faster gates — Design

## Guards at once ([REQ-V430-01])

`kit/scripts/guards.py#check` makes every mutation first, in the main thread, so a marker that starts no statement is
still exit 2 before anything runs. A thread pool of `guards.py#jobs` workers (1 unless `GUARDS_JOBS` says more: a project opts in once its guards commands keep their state inside the copy) then takes, in order, one run with nothing
removed per selector and one mutated run per guard. A worker takes a free scratch copy or makes one, so at most `jobs`
copies exist. Because every unmutated run is queued first, a mutated run waits only on a run that has started: no
deadlock at any pool size. A mutated run starts at once, then waits for its selector's unmutated result: red kills its
process group, green sets its limit from its own start (`guards.py#finish`).

## G6 beside its guards ([REQ-V430-02])

The G6 row in `tests/gates.sh` starts `guards.py` in the background with its output in a temp file, runs the selftest,
waits, then prints the guards' lines, so the row's last line stays the guards' count. `GUARDS_JOBS` defaults to the
CPUs `tests/gates.sh` computes (the cgroup quota, else `nproc`).

## Lanes first ([REQ-V430-03])

`kit/scripts/gates.py#gate_table` submits the lanes to its pool before the first other row. On a red row it sets
`CANCEL` and sends TERM to every live row's tree; `gates.py#execute` signals a row that registers after that, as it
does for a stop. Each lane's result carries whether `CANCEL` was set when it ended: a late one is dropped and reads `not run`, an earlier one stays. `guards.py#stop` does the same for the guards: it kills every live run's group, no queued run starts after it, and `check`'s cleanup removes the copies.

| Option | For | Against |
|---|---|---|
| A. Lanes first, a red row stops them (taken) | about 6 s off every head; a red cheap row still ends the run in seconds | a lane starts work that a red row throws away |
| B. Rows first, then lanes (before) | no wasted lane work on a red row | the cheap rows' seconds sit before every run |

## The slow G6 sections in parts ([REQ-V430-04])

A part starts with `S="$TMP/<id>"` and builds its own fixtures. Parts that share setup call one function with their id
(`orchestrator/tests/sections/reconcile.sh#setup17`, `orchestrator/tests/sections/organize.sh#setup31`), and each part
ends by removing what it made, so `tests/shard.sh` may put any part on any child in any order. `G6_WEIGHT` in
`orchestrator/selftest.sh` lists each part's seconds alone; one shard running 1.5x another is the cue to re-measure.

| Option | For | Against |
|---|---|---|
| A. Split the five slow sections into parts (taken) | the shards pack to within a few seconds; a red part names a smaller set of cases | more ids and weights to keep; shared setup runs once per part |
| B. Keep the sections, pull ids from a queue | no weights to keep | a 40 to 57 s section still bounds its child, so the wall stays at the slowest section |

## A short box-gone wait in the selftest ([REQ-V430-05])

`orchestrator/knobs.py#seconds` reads an operator's seconds for both waits: the box-gone wait in `core._box_kill` and the
retry wait in `dispatch`. A value that is not a number from 0 to 300 keeps the default, so a typo neither halts a run
early nor skips a wait. A shorter box-gone wait only halts sooner: a box still running after it is the same halt.

## Docs-only heads ([REQ-V430-06] [REQ-V430-07] [REQ-V430-08])

`kit/scripts/gates.py#scope` takes the `gates_docs_rows` ids: when the per-row scope holds a row outside them, the run
falls back to every row, the same fallback an unclaimed path gets. `gates.py#docs_ids` takes the ids every given spec
folder lists, and `gates_head.py#run` passes the invoking checkout's folder beside the copy's, so a head cannot widen its
own list. `gate_table` records in `VOUCHES` whether the run may back a marker (every row ran, or a docs-only scope), and
`gates_head.py#run` writes it only when the scope ref is the `--base` commit, the marker's own base.
`kit/scripts/provenance.py#docs_need` reads the base's `spec-kit.json` and table, never the head's, so the merge bar
decides from what the base trusts.

| Option | For | Against |
|---|---|---|
| A. Docs rows or every row, into main only via provenance (taken) | a docs PR clears in seconds; any code path still runs every row; one bar command for every PR | a key to keep in step with the `Runs on` globs (pinned by gates_head_test's own-table cases) |
| B. The per-row scope at main too | the most rows skipped | a code change would merge without G6 or G2 when no glob of theirs matches: Nikos's yes covered docs only |
| C. No marker for any scoped run (v265's rule as it was) | nothing changes in the hook | a docs head pays the full gates again at `git push`, so the bar saves nothing |

## One section helper ([REQ-V430-09])

`tests/sect.sh` holds what both drivers had a copy of: `sect`, `sect_end`, and the checks of the section list, now
`sect_ids`. Each lib sources it after defining `fail`, and each driver sets `ONLY` before its first `sect`; the shard
calls stay in the drivers. One id pattern serves both drivers: G3 files glue sections as `fi; if sect <id>`, G6 files open each on its
own line, and the pattern takes either, giving the same 72 and 44 ids as each driver's own grep did. An unknown asked id
exits 2 on both, as G3 did; G6 exited 1.

## A section and its DEPS on one shard ([REQ-V430-10])

Each G3 child added the DEPS of its own ids, so a needed section ran in every child that held a section needing it: at
main, 12 sections ran in two or three children, 90 runs for 72 ids. `tests/shard.sh` now joins each pair's ids into one
unit (union-find in awk) and places the units longest first. The largest unit, 5f and the ten sections that read what
it builds, weighs 26 s by `G3_WEIGHT`; three children still get 45, 45 and 44 s.

| Option | For | Against |
|---|---|---|
| A. One unit per DEPS chain (taken) | no section runs twice; one awk change, and G3 passes the list it already has | a big chain bounds a child once the shards outnumber it |
| B. Each needer builds its own fixtures, as G6's parts do | any section can run on any child | many sections to rewrite, each paying its setup again |

## One command for the bar into the default branch ([REQ-V430-11] [REQ-V430-12] [REQ-V430-13])

`merge_bar.py` merges task PRs into a story branch and refuses the default branch, whose PRs the maintainer merges.
Before this, a PR into the default branch took five hand steps (gate, fill, check, provenance, the merge line), and
every move of the base cost a rebase, a full gate run and a fresh review. `gates.py --head` gates the head's own tree and
only checks that it merges onto the base without a conflict, so after the base moved the tree that lands was never
gated. `main_bar.py` merges the base into the PR instead: the reviewed commits stay byte for byte, provenance already
carries a review across a clean two-parent merge of the base (and refuses one with a hand edit or a resolved conflict),
and the gates run on the very tree GitHub's merge will make, as long as the base tip is still an ancestor of the head
when the merge line prints. It runs each tool as a child process, so each keeps its own exit codes and checks.

| Option | For | Against |
|---|---|---|
| A. Merge the base into the PR, gate the merge (taken) | no review lap when the base moves; the gated tree is the merged tree | a merge commit per move of the base in the PR's history |
| B. Rebase, gate, review again | linear history | a review lap and a gate run per move of the base |
| C. Gate the head alone, merge behind the base | no extra commit | the tree that lands was never gated |

## Part 2, the task loop: review depth and a pipe in a code span ([REQ-V430-14] [REQ-V430-15])

Five delivered tasks on the factory's first real project (#656 part 2): review took 28 % of the time and 76 % of the cost. Every change
to a module's `pom.xml` matched the profile's critical row, so the deep reviewer ran (165 to 198 s, $1.08 to $1.37). A
standard review of a test-only task on the same Opus inspector cost about $0.20. The depth makes most of the difference;
the model makes the rest. `orchestrator/review.py#version_only` reads a pom.xml diff line by line: each changed line must
be a `<version>` line replaced one for one, right inside a `<dependency>` (the stack of open tags up to that line, with
comments and processing instructions dropped first, quoted attributes skipped, and any CDATA failing closed), with no
`<plugin>` around it and no `<scope>import</scope>` in it: a BOM bump moves every version it manages. When the label asks for deep, `Review.bumped` takes those files
out (the #781 tier view) and rates the rest with the base's `tiers.py`. An empty rest, or one rated standard or lighter,
gives a standard review. The label and its Human column stay, so a bump still needs the human the profile asks for.

| Option | For | Against |
|---|---|---|
| A. The review station lowers only the depth, from a line diff (taken) | the label, the Human column and `tiers.py` (pinned) stay; no profile change | a version bump through a property, or a plugin bump, still reviews deep |
| B. A profile row per file kind in `tiers.py` | one place for every project | grows a pinned trust file; every project's profile changes |
| C. A cheaper inspector model for every standard review | larger saving | lowers every standard-tier review, beyond the yes for P1 |

One review in five spent a reformat dispatch because a cell held a backticked path with a `|` in it, and the row split
into 7 cells. `review.cells` escapes a `|` inside a code span before it splits a row. GitHub would split the cell there
too, so the rebuilt row carries the escape, and `ready.py`, which splits on unescaped pipes only, reads the same 6 cells.

P2 ([REQ-V430-16]) is a trial, so it is a switch, not a new default. The pass list cost $0.05 to $0.40 a task on the deep
model, with 0 fix rounds in 5 delivered tasks (the baseline on #656). `passlist_model` moves only the pass list: reviews
keep `runners.inspector`, so the tier rule and P1 stay as they are. A new runner role would be wider than the trial. An
environment variable would not reach the task children, because the line driver passes no `SPECTER_*` names.
