# v266 Workspace becomes an object the task run owns: Requirements

Status: Proposed 2026-12-18 (build after v265 merges; Q1 to Q3 decided by the controller on the maintainer's delegation, #76)
Tracker: #682 (v266: Workspace becomes an object the task run owns), from the #663 sweep; milestone 0.15.0. Order: v265
(#653), then v266, then v270 (#650, which must add no mixin). #677 (no host mounts: files copied into a box and a diff
copied out) builds on it. Branch `spec/v266-workspace-object`, one PR into `main` after v265's story merges. Size M: one
class reshaped, its callers in 13 files, no behaviour change.

## Why

Measured on `main` (d4bca0a), counting `self.<name>` and `run.<name>` with Python's `ast` over `orchestrator/*.py`:

- **`Workspace` (`orchestrator/workspace.py#Workspace`) is a mixin of two classes.** `TaskRun`
  (`orchestrator/task.py#TaskRun`) has 13 bases and `SpecRun` (`orchestrator/spec_station.py#SpecRun`) has `Workspace` and
  `Dispatch` plus four borrowed methods. Each shares one `self` with every station.
- **13 methods, 49 call sites outside `workspace.py`, in 10 files:** spec_station 10 (`at_base` 2, `commit`, `git`,
  `gitstate`, `guarded`, `kit`, `nested_repos`, `taskgit`, `verify`), build 8 (`git` 3, `changed` 2, `commit`, `guarded`,
  `verify`), dispatch 8 (`at_base` 6, `snapshot`, `verify`), prepare 6 (`at_base`, `check_remote`, `gates_env`, `gitstate`,
  `guarded`, `taskgit`), assemble 4 (`at_base` 2, `kit` 2), publish 4 (`verify` 2, `check_remote`, `git`), review 4 (`git`,
  `gitstate`, `kit`, `verify`), gaterun 2 (`gates_env`, `verify`), passlist 2 (`commit`, `kit`), and operations 1
  (`orchestrator/operations.py#card_guarded` calls `Workspace.guarded` unbound on a `SimpleNamespace`). `changed` has one
  caller file, `check_remote` and `gates_env` read no worktree state.
- **The state it reads is set and changed elsewhere.** `Workspace` reads `sandbox`, `work`, `base_wt`, `task_wt`, `adm`,
  `inv`, `base`, `head`, `journal` and `round` off `self`, and writes only `head` (in `commit`). The writers of the rest:
  `TaskRun.__init__` and `SpecRun.__init__` set the paths; `orchestrator/prepare.py#setup` and
  `orchestrator/spec_station.py#setup` each hold their own 13-line copy that adds the two worktrees and writes `base`,
  `head`, `adm` and `inv`; `orchestrator/review.py#review` adds the reviewer worktree and rewrites `inv["gitdir"]` and
  `inv["work"]`; `orchestrator/route.py#consult` adds `escalation.md` to `inv["work"]`; `orchestrator/resume.py#recover`
  writes `head`; `orchestrator/build.py#ratchet_ok` reads `adm["task"]` to call git in the task worktree itself.
- **The paths are read in 12 files:** `work` 23 times (task 9, spec_station 7, escalate 4, record 2, review 1),
  `task_wt` 20, `base_wt` 13, `review_wt` 9, `inv` 9, `adm` 5, `gatesdir` 2. `base` and `head` are read 67 times in 10
  files, most for PR text and journal lines.
- **Fixtures build stand-in runs from these names:** `orchestrator/tests/operations_test.py` (`SpecRun.guard_check` on
  `task_wt` and `guarded`), `orchestrator/tests/review_test.py` (`PassList.bad_cites` on `task_wt` and `kit`), the o22
  block of `orchestrator/tests/sections/escalate.sh` (`tr.inv`, `tr.work`), and o16 in `publish.sh` (`tr.head`).

So any station can reach any worktree or invariant, and #677, which moves box file I/O to copy in and copy out, would
have to change every station. On an owned object it changes one class.

## What the selftest covers today (characterisation)

| Workspace member | G6 sections that exercise it | Gap |
|---|---|---|
| `verify`, `snapshot`, `gitstate`, `taskgit` | o4e escape cases (`orchestrator/tests/sections/line.sh#esc4`: commit, escape, tag, sbwrite, basewrite, pyc, gatetamper, basecommit, baseskip, redirect, filter), o5b and o5d (`redit`, `pyc`), o22 (the guard on `dispatch.py`'s inspector check) | no `# guard:` marker on any `verify` branch |
| `commit`, `nested_repos` | o4 (every round), o7 (the `nested` plant), o25 (the tick before a commit), o31 (the spec station's nested check) | no marker on `commit`'s nested check |
| `git` | every o4 and o5 part's run | the failure halt ("failed in the task worktree") |
| `at_base` | o4b (`card3`: "roles/inspector.md missing at base"), every run's card and spec reads | none |
| `guarded` | o4e (trust, orchwrite, donewrite, reqwrite, taskswrite, rename), o7, o30 (`card_guarded`), o31 (`guard_check`) | the "tiers.py missing at base" halt |
| `kit` | o4d (tier and ready children get no `DOCKER_*`), o5, o11, o31 (spec_lint) | a script missing at base returns None |
| `check_remote` | o5e (a marked bare remote; "not made by specter") | the pushurl refusal and the `insteadOf` refusal |
| `gates_env` | o4d (`denv`: the gates child and the preflight get `DOCKER_HOST`) | none |
| `changed` | o4e trust cases | none |
| worktree setup in `prepare.setup` and `spec_station.setup` | o4, o31 | the "cannot create a worktree at the base" halt |
| reviewer worktree in `review.review` | o5b and o5d (`redit`, `pyc`: "reviewer edited code") | none |
| `inv["work"]` in `route.consult` | o22 (guard on `route.py`) | none |
| gate export in `gaterun.gate_container` | o6 (the gate argv mounts `work/gates/0`) | none |
| `_cleanup` | o4 and o4e (green and STOP leave no worktree), o5 (clean) | none |

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V266-01] | **Characterise before the move.** Before any code moves, a new `orchestrator/tests/workspace_test.py`, run by o4, SHALL pin the gaps above through today's classes: `git` on a failing command halts `kind: infra` naming the subcommand; `kit` returns None and journals nothing when the script is missing at base; `guarded` halts `kind: decision` when `.specs/kit/scripts/tiers.py` is missing at base; `check_remote` halts `kind: decision` on a pushurl pointing at `<sandbox>.git` and on a `url.*.insteadOf` rewrite; and both setups halt `kind: infra` with "cannot create a worktree at the base" when the worktree cannot be added. Each of `verify`'s four tripwire `if`s SHALL carry `# guard: ORCH_SELFTEST_ONLY=o4e`, and `commit`'s nested check `# guard: ORCH_SELFTEST_ONLY=o7`. | G6 o4 runs `workspace_test.py` green on today's code; G6's guard step (guards.py on changed lines) shows all five new guards bite. |
| [REQ-V266-02] | **The run owns a Workspace.** `TaskRun` and `SpecRun` SHALL stop inheriting `Workspace` and build one in `__init__` as `self.ws = Workspace(sandbox, work, journal)`. The object SHALL own `work`, `base_wt`, `task_wt`, `review_wt`, `gatesdir`, `adm`, `inv`, `base` and `head`; its method bodies keep their checks, messages, journal events and order. `commit` SHALL take the round as an argument. `base` and `head` SHALL stay readable on the run as properties that read `self.ws`; `head`'s setter writes `self.ws.head` (for `resume.recover`). No new mixin. | G6 green with no assertion changed; `workspace_test.py`: `Workspace` is in neither class's `__mro__`, and `run.head = x` sets `run.ws.head`. |
| [REQ-V266-03] | **One owner for every worktree and invariant write.** `Workspace` SHALL take over: the worktree and invariant code of both setups as `open(base, expect=None)` (`expect`: the work entries to record, else the folder's listing, as the spec station does today); the reviewer worktree as `review_tree()` (fresh, detached at `head`, invariants re-recorded) and `review_clean()`; `route.consult`'s write as `expect(name)`; the gate export as `export(n)` under `gatesdir`; `_cleanup` as `cleanup()`. No station SHALL assign `inv`, `adm`, `base` or a worktree path. | G6 o4 (setup), o4e (every escape case), o31 (spec station), o5 (clean worktree list), o5b and o5d (`redit`, `pyc`), o22 (the guard on `route.py`'s line), o6 (export path), o4e STOP (no worktree left); `workspace_test.py`'s setup-failure case unchanged. |
| [REQ-V266-04] | **Stations call the interface, never the internals.** No module of a class in `TaskRun`'s or `SpecRun`'s `__mro__` other than `workspace.py` SHALL read a Workspace method or `work`, `base_wt`, `task_wt`, `review_wt`, `gatesdir`, `adm` or `inv` off `self` or `run`; they SHALL use `self.ws` (or `run.ws`). `gitstate` and `taskgit` SHALL have no caller outside `workspace.py`. The stand-in fixtures SHALL set the same values on a `ws` stand-in, their assertions unchanged. | `workspace_test.py`: an `ast` walk over those modules finds no such read; G6 green (o5 `review_test.py`, o30 `operations_test.py`, o22). |
| [REQ-V266-05] | **What reads no worktree state leaves the class.** `check_remote` SHALL become the module function `check_remote(sandbox)` and `gates_env` the module function `gates_env()`, both in `workspace.py`; `changed` SHALL move to `Build` in `build.py`, its only caller; `build.ratchet_ok` SHALL read through `self.ws.git` (a Halt reads as the empty text it reads today). | G6 o5e ("not made by specter"), o4d (`denv`), o4e (trust cases), o20 (ratchet), `workspace_test.py`'s `check_remote` cases moved to the function. |
| [REQ-V266-06] | **Budgets and docs hold.** Every `orchestrator/*.py` SHALL stay at or under 400 lines with no new long line (`hygiene.long_lines` pins unchanged). `task.py`'s docstring SHALL list what the run owns and what `self.ws` owns in place of the mixin attribute table; `workspace.py`'s docstring, `orchestrator/README.md`'s layout paragraph and `docs/guardrails.md`'s line citations into `workspace.py` SHALL match the code. | G1 (`hygiene.py`), G4 (specs, README), G6 green at the PR head. |

## Out of scope

- #677's copy in and copy out. This story only gives it one place to change.
- The run's own folders `reports`, `outbox` and `inputs`, and `runs`: they stay on the run, built from `self.ws.work`.
- Rewriting the 67 reads of `self.base` and `self.head`: the run keeps them as properties (design.md Decisions).
- Any other mixin, and v270's stations (#650).
- `operations.card_guarded`'s unbound call: it keeps working because `guarded` reads the same four names.
