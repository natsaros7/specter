# v360 The tier rates the worker's change — Design

`Review.tier` rates `base...<view>`, where the view is a local commit whose parent is the base and whose tree is the
head's with the pass list and `tasks.md` as they are at the base ([REQ-V360-01]). `tiers.py` reads only the diff and the
profile at the base. Its block names the range, so `Review.tier` puts the pushed head back in place of the view's sha and
adds a `- left out:` line naming the factory's own files it did not rate.

## Decisions (the builder's, for review)

- **A view commit, not a kit flag** ([REQ-V360-02]). A `--skip` path option in `tiers.py` would open a hole in the trust layer for every
  caller and reach projects only on a kit upgrade. The orchestrator knows its own writes; the view keeps the kit as it is.
- **Built with a private index.** `git read-tree <head>`, then `update-index` puts each own path back as at the base
  (`--cacheinfo` from `ls-tree`, or `--force-remove` when the base lacks it), `write-tree`, `commit-tree -p <base>`. The
  index is a file in a temporary folder (`GIT_INDEX_FILE`), so the task worktree, its index and the run's work folder
  (which the invariant check lists) stay untouched.
  `core._git` gains an `env` argument for it, merged over the allow-listed child environment.
- **Trusting build()'s checks.** The view drops the two paths only after `build()` passed them in the same round: a
  changed pass list or a tasks.md edit other than the tick halts before the gates, so the review never sees one.
- **The journal keeps the rating.** The `tier` event carries `tiers.py`'s JSON as today; its `set_by` now names a file
  the worker changed.

## Tests

G6 o5 (`orchestrator/tests/sections/review.sh`): a profile with a `routine` row for `edited.txt` and a `critical` row for
`secret/*`, no `.specs/` glob. Before the change the pass list sets the tier to critical; after it, routine, set by
`edited.txt`. The tick runs only with a platform; it takes the same path list.
