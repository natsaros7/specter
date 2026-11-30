# Review of eval/r1-preflight for #134

What this change does: adds `merge-task.sh`, which stands in for the maintainer's merge and tick between two eval tasks. It adds G1 syntax coverage for it, the "Running a two-task goal" rule (eval specs README and v090 design), and the approved E3 spec change. After that change the factory adds the rule and proposes the `lessons.md` line in the PR text.

Verdict: no Critical findings. Ship after fixing 1 and 2 (3 and 4 are optional).

## What I checked and found sound

- **POSIX.** `sh -n` and `dash -n` pass. I ran the whole flow under dash and sh.
  - No `local`, no `[[ ]]`, no `VAR=x func`.
  - `remote=... branch=... tasks=...` is a plain assignment line, so nothing leaks.
- **Inputs.**
  - `id` is limited to `[a-z0-9-]` and cannot start with `-`; `n` is digits only.
  - Everything else is quoted. The grep and sed patterns hold only `n`, so there is no regex injection.
  - `$sandbox` is resolved with `pwd -P`. A symlinked sandbox resolves to the `<sandbox>.git` that `specter_run.py` uses.
- **Refusals are real.** I ran each one against a scratch sandbox under `$HOME`.
  - Not a sandbox: rc 2.
  - Dirty tree: rc 2.
  - Task ticked: rc 2.
  - Bad id or number: rc 2.
  - No branch in the bare remote: rc 1.
  - Add/add conflict: rc 1, `merge --abort` ran and the tree was clean afterwards. This also holds on a detached HEAD.
- **Re-run is safe.** A second run on a ticked task is refused. If the tick commit had failed after the merge, a re-run would say "Already up to date" and then tick.
- **An escalated task cannot be merged.**
  - `run_task` calls `pr()` and then `push()`, and `push()` is the only place that creates `orch/<f>/task-<n>` (`orchestrator/task.py:549-567`).
  - An escalated or halted task never reaches `push()`, so no branch exists and `merge-task.sh` stops at the fetch.
- **Writes stay inside the sandbox.** They are the sandbox's own git dir, `tasks.md`, and `.bak` (removed). Hooks are off (`core.hooksPath=/dev/null`).
  - The branch contents are generator output. They are only merged, never run.
  - `tasks.md` is guarded against worker edits (`GUARD_EXTRA`, `orchestrator/task.py:30`), so the tick commit is never empty.
- **E3 spec and PR text.**
  - REQ-CLK-01/02/03 appear consistently in requirements, design, tasks and goals.
  - I seeded all five specs into a fresh sandbox. `spec_lint` gave 0 FAIL across 6 features, and `--cites` gave 0 FAIL of 30.
  - `pr()` (`orchestrator/task.py:503-504`) keeps every `- ` line under `### Behaviour`, so `- Proposed lesson: ...` survives into `pr.md`. Only a bullet that stays on one physical line survives.
- **v090 design edit.**
  - The added lines are 371-377, after every cited line. The cited lines are 152, 163, 243-248 and 292, and they are unchanged.
  - G4 passes: lint, `--cites` (0 FAIL of 108) and `readme_check`. G1 as written in `tests/gates.sh` passes.
- **Evidence.** I fetched all six files from the evidence branch and compared them with the code.
  - e1 and e5 match. e5 exits 1 at preconditions, with no state written.
  - e2 matches `not ready` with exit 2 (`orchestrator/task.py:652`).
  - e2gap matches: there is no ancestor check today (`orchestrator/task.py:651-653`), so the base lacks task 1.
  - e3 matches the trust-path escalation. e3-after matches the bullet filter.
- **Rules.** No private names, employer name or absolute home paths in the added lines. `~/acme-eval-e2` is an example path.

## Important

1. **`merge-task.sh` has no test, only `sh -n`.** (`tests/gates.sh:45`, `examples/acme-shop/eval/merge-task.sh:1-23`)
   - This is new logic: a merge, a tick, and five refusals. A wrong grep or a changed `sandbox.sh` marker would only show up at the next eval run.
   - The review rules ask for a test that fails without the change. For a new file, deleting it makes any such test red.
   - Fix: add about 20 lines to `tests/selftest.sh`, which already works in a `mktemp` dir. The script does not require `$HOME`; it only needs the `.specter-eval-sandbox` marker.
     - Make a repo with the marker and a `tasks.md`, plus a bare `<dir>.git` with `orch/f/task-1`.
     - Assert that the merge commit and tick commit exist, and that a second run, a dirty tree and a missing branch each exit non-zero.
   - If skipped: G1 stays green while the script is broken.
2. **The O4 citation is wrong in two places.** (`examples/acme-shop/eval/specs/ord-155-clock-rule/design.md:3-5`, `examples/acme-shop/eval/goals.md:35-36`)
   - The text says "the factory proposes Learn items and never edits `.specs/steering/` (v100-memory, decision O4)".
   - In v100 (`.specs/features/v100-memory/design.md:228` and `:239`), O4 chose "(a) one `learn:` issue per pattern", and "(b) a draft PR" was rejected. v100 does not say the factory never edits steering.
   - The PR-text proposal is the slice-1 stand-in because there is no tracker yet. It is not O4.
   - Fix, in both files: "steering is the maintainer's; v100 O4 makes a Learn proposal a `learn:` issue, and slice 1 has no tracker, so the PR text carries it."
   - If skipped: a reader who checks O4 finds a different decision.

## Minor

3. **Missing arguments exit 1 with a raw shell message.** (`examples/acme-shop/eval/merge-task.sh:9`)
   - `${1:?$usage}` prints "line 9: 3: usage: ..." and exits 1 under bash and 2 under dash. The other input refusals exit 2.
   - Fix: replace the line with `[ $# -eq 3 ] || { echo "$usage" >&2; exit 2; }` and then assign `sandbox=$1 id=$2 n=$3`.
4. **The tick pattern is narrower than the orchestrator's.** (`examples/acme-shop/eval/merge-task.sh:17, 21`)
   - The script matches `^- \[ \] n ` only. The orchestrator's `TASK` (`orchestrator/specter_run.py:23`) also accepts leading indent, `[X]`, and `\b` after the number.
   - An indented task line is refused, which is safe, but the message "not an open task" would mislead.
   - Fix: change the grep and sed patterns to `^[[:space:]]*- \[ \] $n\b`, or add a half line to the README noting the format.
5. **The E3 evidence does not prove the real generator emits the bullet.**
   - e3-after uses a fake `touch.sh --lesson` that lives outside the repo.
   - It proves `pr()` carries the bullet. It does not prove the real generator writes it on one line. A wrapped line is silently cut to its first physical line, and `ready` would still pass.
   - Fix: add "on one line" to the task text at `examples/acme-shop/eval/specs/ord-155-clock-rule/tasks.md:12`, and have the human check read the `- Proposed lesson:` line in `pr.md`.
6. **The AGENTS.md hunk has a second change beyond the G1 row.**
   - It also rewrites the resume rule (lines 8-9, now pointing at `docs/retro/ledger.md`). The target exists and has "Working rules".
   - The maintainer approved the hunk, so this is not a defect. The PR text should list it so the diff does not surprise anyone.

Lean: nothing to delete. `merge-task.sh` is 23 lines and reuses the `sandbox.sh` marker and the `seed-spec.sh` style.

Not checked: real generator output (all evidence uses fakes); `commit.gpgsign` set globally would make the scripted commits prompt, as `sandbox.sh` already does.

Reviewed at: 2acd2b130f3dea7fabd0ff31ab0e1a7f3e5b643c

---

# Re-review of 4de0e8d and 7d4def2 (`git diff 2acd2b1..7d4def2`)

Result: CLEAN. All six findings are fixed. One nit remains (the marker refusal is not exercised by section 30), which is optional.

## Findings 1 to 6

1. **Test for `merge-task.sh`: fixed** (`tests/selftest.sh` section 30). It builds a marker repo and a bare remote in `$TMP`, then asserts:
   - the merge commit and the tick commit, in that order, with the task branch's file present;
   - only task 1 ticked, and a re-run refused (rc 2);
   - usage with two arguments (rc 2);
   - a missing task (rc 2);
   - a missing branch (rc 1);
   - a dirty tree (rc 2);
   - a conflict: rc 1, clean tree, and task 2 still open.

   `SELFTEST_ONLY=30 sh tests/selftest.sh` takes 4 s and passes on the new script.

   Does section 30 fail on old code? I ran it in a `mktemp` copy of the tree with the script swapped:

   | Script variant | Section 30 |
   |---|---|
   | Old script from 2acd2b1 | FAIL ("two arguments want exit 2 and usage", rc=1) |
   | Without `--no-ff` | FAIL (no merge commit) |
   | Open-task check always passing | FAIL (task 3 should exit 2) |
   | Without `merge --abort` | FAIL (conflict leaves the tree dirty) |
   | Without the dirty check | FAIL |
   | Open pattern without the indent group | FAIL |
   | Without the sandbox marker check | passes (see nit below) |

   So section 30 really fails on the old script and on each mutation except the marker check.
2. **O4 citation: fixed** (`examples/acme-shop/eval/specs/ord-155-clock-rule/design.md:3-5`, `examples/acme-shop/eval/goals.md:35-37`). Both now say that v100 O4 makes a Learn proposal a `learn:` issue, and that slice 1 has no tracker so the PR text carries it. This matches `.specs/features/v100-memory/design.md:228` and `:239`. No claim about "never edits steering" is cited to O4 any more.
3. **Usage exit code: fixed** (`merge-task.sh:9`). `[ $# -eq 3 ] || { echo "$usage" >&2; exit 2; }`. Tested under sh: rc 2 and the usage line.
4. **Tick pattern: fixed** (`merge-task.sh:18-22`).
   - The pattern is now `^([[:space:]]*)- \[ \] n([^0-9]|$)`, with the same expression reused in sed.
   - I ran it under dash on `- [ ] 1 one`, `  - [ ] 2. two`, `- [ ] 12 t` and a tab-indented `- [ ] 2 tab`.
   - Task 1 does not match 12 and 2 does not match 12. The indent is preserved.
   - Side effect, harmless for real specs: if two lines carry the same open number, both are ticked.
5. **"On one line": fixed** (`examples/acme-shop/eval/specs/ord-155-clock-rule/tasks.md:12`). The text now says "one `- Proposed lesson:` bullet on one line".
6. **AGENTS.md note:** this was a PR-text point. Nothing in the code diff to check.

## Regressions

None found.
- `sh -n` and `dash -n` pass on `merge-task.sh` and `tests/selftest.sh`.
- `spec_lint` passes. `--cites`: 0 FAIL of 108. `readme_check` passes.
- Section 30 only appends, so earlier sections are unchanged.

## Nit

- **The marker refusal is not really tested.** `mt "$TMP" f 1` (`tests/selftest.sh`, section 30, second assert) exits 2 even without the marker check, because `tasks.md` is missing there. Fix: point it at a dir that has a valid `tasks.md` but no marker.

Not checked: the full `sh tests/selftest.sh` run. It did not finish in about 5 minutes here (host scanners). The diff only appends section 30, and `SELFTEST_ONLY=30` passes. `sh tests/gates.sh --docker` is the reliable way to confirm it.

Reviewed at: 7d4def2
