# Eval 2026-12-11: v200 live proof, task PRs merged into the integration branch at the bar (#468)

REQ-V200-09 asks for one live run on the dogfood mirror with three results. First, a task PR opened against
`orch/<feature>/integration` and merged there by `merge_bar.py` (exit 0). Second, its dependant made ready by the merged
tick, then run and merged the same way. Third, a final story PR from the integration branch into `main`, written as
`final-pr.md` says, with `pr_body.py check` exit 0. The run has the same shape as
[the v180 live proof](2026-12-09-v180-routing-live.md): one task per call against the public mirror
`natsaros7/specter-dogfood`, with the container runtime and real agents. The fixture is the feature `v201-live-fixture`,
which exists only in the sandbox. It has two one-line tasks on one new file, and task 2 names `after: 1`.

| Item | Value |
|---|---|
| Orchestrator under test | `471934c`, the tip of `story/integration-publishing/integration` after #512 |
| Deviation from the recipe | Section 1 says to run from `main`. The driver checkout and the sandbox were built from `471934c` instead, because the v200 code is not on `main` yet. |
| Mirror `main` | `8041fb3`: the sandbox (`6d37378`) plus the fixture commit, merged `-s ours` over `0cb9371`, fast-forward push |
| Integration branch | `orch/v201-live-fixture/integration`, created by task 1's run at `8041fb3` (journal `integration_created`) |
| Plan issue | [specter-dogfood#29](https://github.com/natsaros7/specter-dogfood/issues/29) |
| Config | run 3's: Builder `claude-haiku-5-5`, Inspector and Planner `claude-opus-5-5` |
| Holds at start | specter-dogfood#10, #11, #14 and #15. None holds a fixture task, so all were left alone. No PR carried the label. |
| Integration branches at start | none (`ls-remote 'refs/heads/orch/*/integration'` was empty), so recipe step 5 had nothing to delete |
| Cap | 2 tasks plus one rerun. Spent: 2 tasks, no rerun, 0.69 USD |
| Colima | the `default` profile was already running and was left running. Other profiles were not touched. |

## Result

| Step | Run | Outcome | Cost (USD) |
|---|---|---|---|
| plan on `main` | | `ready: 1` (task 2 waits on 1) | 0 |
| task 1 | `20261210T090939-83500`, rc 0, 668 s | [#30](https://github.com/natsaros7/specter-dogfood/pull/30) ready into the integration branch, 0 fix rounds, the PR ticks its own line (journal `tick` verdict ok), `pr_body` findings `[]` | 0.36 |
| re-gate #30 | `63d7458`, `sh tests/gates.sh --docker` | G1, G2, G3, G4, G6 rc 0 | 0 |
| `merge_bar.py 30` | from the sandbox at the integration tip | exit 0: provenance PASS, merged at `63d7458`, task branch deleted, audit clean | 0 |
| plan on the integration tip `b8c24e6` | | `ready: 2`, from task 1's merged tick | 0 |
| task 2 | `20261211T083539-11713`, rc 0, 832 s | [#31](https://github.com/natsaros7/specter-dogfood/pull/31) ready into the integration branch, 0 fix rounds, its own tick, `pr_body` findings `[]` | 0.33 |
| re-gate #31 | `6a3ebc6`, `sh tests/gates.sh --docker` | G1, G2, G3, G4, G6 rc 0 | 0 |
| `merge_bar.py 31` | from the sandbox at the integration tip | exit 0: provenance PASS, merged at `6a3ebc6`, task branch deleted, audit clean | 0 |
| final story PR | [#32](https://github.com/natsaros7/specter-dogfood/pull/32), `eca9141` into `main` | written by hand from `final-pr.md`. `pr_body.py check` after the fill: exit 0, `pr_body: clean` | 0 |

**Every step of REQ-V200-09 held on the first try.** The factory found the integration branch absent, created it from
`main` and opened each task PR into it. Each PR ticked its own line and carried a body the bar accepted. The bar merged
each one at its head. After task 1's merge, task 2 was ready on the integration tip, and nothing else had to change.

## Final story PR

The session filled the Organizer seat and wrote #32 from the `final-pr.md` template. Before the review, `pr_body.py check`
found only `review: needs exactly one ### Review line, found 0`, the one finding the playbook allows at that point.
`gates.py` then ran at `eca9141` in a git clone inside a `python:3.12` container and passed all 5 gates. A
fresh-context reviewer (`claude-sonnet-5-5`) gave `VERDICT: CLEAN`, reviewed at `eca9141`. `pr_body.py fill` wrote both blocks in, and the check after the fill is quoted
under Evidence. #32 is closed unmerged once this note lands (recipe section 5: the next run rebuilds the mirror from
specter).

## Platform writes

All writes went to the mirror:

- `main`: one fast-forward push.
- The fixture branches: `orch/v201-live-fixture/task-1`, `task-2` (both deleted by the bar) and `integration`.
- Their PRs: #30, #31 and #32.
- The plan issue #29 and its comments.

The stop rule's write check held. On specter, the only write is this note's PR.

The integration branch is never ported: the fixture exists only on the mirror. It is recorded as dropped on #29, so
recipe step 5 deletes it before the next run.

## Findings

1. **The final PR's Gates block needs `gates.py` in a Linux git checkout.** `gates.py` records `- commit:`, so it must
   run where `.git` exists. `tests/gates.sh --docker` copies the tree without `.git`, so it cannot write that block. A
   native run on the macOS host took 69 minutes and failed twice, both times because of the host. G3 13e E2 failed
   because the filesystem ignores case in ref names (`origin/main` and `origin/MAIN`). G6 o19 l failed with the known
   timeout noise (rc 124). The same `gates.py` in a git clone inside `python:3.12` passed all 5 gates in about 9
   minutes. The organizer (#331) should take this block from a container run at the integration head.
2. **The driver stalled between steps.** The session lost about 16 hours between task 1 and its re-gate, waiting on
   background completions that did not wake it. The recipe's driver is a session today; the organizer (#331) removes
   that wait.

## Evidence

The transcripts of `merge_bar.py`, run from the sandbox at the integration tip, with `--skip-track`:

```
provenance: PASS #30: reviewed and gated at the head 63d7458f571e316f625df5bf234d4e59d3d46a0b; merge it with: gh pr merge 30 --match-head-commit 63d7458f571e316f625df5bf234d4e59d3d46a0b
merge_bar: merged #30 at 63d7458f571e316f625df5bf234d4e59d3d46a0b into orch/v201-live-fixture/integration
merge_bar: deleted the remote branch orch/v201-live-fixture/task-1
merge_bar: deleted the local branch orch/v201-live-fixture/task-1
merge_bar: track: skipped
merge_bar: audit clean
```

```
provenance: PASS #31: reviewed and gated at the head 6a3ebc603468bd5d98dd206330e4697f0a479a64; merge it with: gh pr merge 31 --match-head-commit 6a3ebc603468bd5d98dd206330e4697f0a479a64
merge_bar: merged #31 at 6a3ebc603468bd5d98dd206330e4697f0a479a64 into orch/v201-live-fixture/integration
merge_bar: deleted the remote branch orch/v201-live-fixture/task-2
merge_bar: deleted the local branch orch/v201-live-fixture/task-2
merge_bar: track: skipped
merge_bar: audit clean
```

The `pr_body.py check --pr 32 --repo natsaros7/specter-dogfood` output after the fill:

```
pr_body: clean
(exit 0)
```

Journals: `~/.specter-run/journal/20261210T090939-83500.jsonl` and `20261211T083539-11713.jsonl` on the maintainer's machine.
The run notes (plan, holds, summary and gate outputs) are in `~/.specter-run/v200-live/`.
