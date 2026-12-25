# v400 Any default branch — Requirements

Status: Done 2026-12-25 (feat/839-default-branch)
Tracker: #839. Size S: one platform read, its use in the start check, the story PR and the gate export, the guard's default
base, the auto-merge template, the run docs.

## Why

The factory runs only on a repository whose default branch is called `main`. On a repository whose default branch is
`master` (a project added to the factory's GitHub App) a story cannot start: a story's first task compares the
sandbox's `HEAD` with `refs/heads/main` (`orchestrator/prepare.py#precheck`), which does not exist there, so the start
check refuses. Were it past that, the story PR would target `main` (`orchestrator/story_pr.py`, `DEFAULT`, already marked
`shortcut:`), and the gate export would name the task base `refs/remotes/origin/main` (`orchestrator/gatebox.py#export`),
so a project gate that diffs against `origin/master` would not find its base. The rulesets, the merge bar
(`kit/scripts/merge_bar.py`), the organizer and the spec station already follow the platform's default branch; the
driver reads it with `git ls-remote --symref origin HEAD` (`tests/live/factory/line.py#check_clone`).

## User story

As the maintainer of a repository whose default branch is not `main`, I want the factory to run a story on it as it does
on `main`, from pick to a draft story PR into my default branch, so that I do not have to rename my branch to use it.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V400-01] | `Platform.default_branch()` SHALL return the name of the branch the platform remote's `HEAD` points to, read with one `git ls-remote --symref <platform url> HEAD` per `Platform` (per run), or None when the remote names none (an empty repository, a `HEAD` to a missing branch). A failing ls-remote SHALL raise `PlatformError`. | test: `orchestrator/tests/platform_test.py`: `master`, `main`, no symref line (None), a second call runs no second ls-remote, exit 128 raises |
| [REQ-V400-02] | A story's first task (no integration branch yet) SHALL check the sandbox's `HEAD` against the default branch's tip, and name that branch when it refuses. With no default branch the start check SHALL exit 2 with `the platform remote has no default branch` before anything is created. | test: `orchestrator/tests/default_branch_test.py` (o24): `master` and `main` start, off the tip exit 2 naming the branch, no default branch exits 2 with that line; G6 o24: a real remote on `master` runs the first task and creates the integration branch at the base; the `main` cases unchanged |
| [REQ-V400-03] | The draft story PR SHALL be looked up and opened with the default branch as its base. With no default branch it SHALL open none. | test: `orchestrator/tests/default_branch_test.py` (o24): `master` and `main` open one draft story PR `--base <name>` and find an open one only by that base; no default branch opens none and makes no platform call; G6 o33's `main` cases unchanged |
| [REQ-V400-04] | The gate export of a task's gate round SHALL name the task base `refs/remotes/origin/<default branch>` and point `refs/remotes/origin/HEAD` at it; a run without a platform keeps `main`. | test: `orchestrator/tests/gates_test.py` (o7): an export with branch `master` resolves `origin/master` and `origin/HEAD` to the base, and has no `origin/main`; `gate_container` passes the platform's name, `main` without one |
| [REQ-V400-05] | `kit/scripts/guards.py` without `--base` SHALL diff against `origin/HEAD` when that ref resolves, else `origin/main` as today. | test: G3 34d: a scratch repo whose only remote ref is `origin/master` with `origin/HEAD` pointing at it lists the changed guard; with no `origin/HEAD` the default is still `origin/main` |
| [REQ-V400-06] | `kit/templates/github/specter-auto-merge.yml` SHALL run only for a PR into the repository's default branch and fetch and read that branch by the name the event carries (`github.event.repository.default_branch`), with no branch named `main` in it. | test: G3 14b: the template names `github.event.repository.default_branch` in the job `if:` and no `heads/main` or `origin/main` |
| [REQ-V400-07] | `docs/run-the-factory.md` SHALL say `origin/<default branch>` where it says `origin/main`, and the story PR's target as the default branch. | G4 (docs check); review |

## Out of scope

- `kit/docs/review-loop.md`'s merge bar recipe, which names `origin/main` as an example of a `merged_ref`: it is the
  project's own setting there.
- specter's own `tests/gates.sh` release check against `origin/main`: specter's default branch is `main`.
- Following a default branch renamed while a run is going: the name is read once per run.
