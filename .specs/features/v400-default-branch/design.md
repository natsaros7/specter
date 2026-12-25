# v400 Any default branch — Design

One read, `Platform.default_branch()` (`orchestrator/platform_gh.py`), feeds the three places that named `main`: the start
check (`orchestrator/prepare.py#precheck`), the story PR (`orchestrator/story_pr.py#StoryPR.story_pr`) and the gate export
(`orchestrator/gatebox.py#export`, called from `orchestrator/gaterun.py#Gates.gate_container`). Two kit files follow the
same name without the orchestrator: `kit/scripts/guards.py` through `origin/HEAD`, the auto-merge template through the
event payload.

## Trade-offs: where the name comes from ([REQ-V400-01])

| Option | Cost | Ops impact | Verdict |
|---|---|---|---|
| Do nothing | none | a repository on `master` cannot run a story; its owner renames the branch | refused: the issue's goal |
| A. `git ls-remote --symref <url> HEAD` on the platform URL, once per `Platform` | one read on the URL every tip lookup already uses (`remote_sha`) | the name comes from the same remote as the tips, so they cannot disagree; works with a `platform.remote` path, so the selftest's bare remotes test it; the driver already reads it so (`tests/live/factory/line.py#check_clone`) | **taken** |
| B. REST `repos/<repo>` `default_branch`, as `merge_bar.py` | one API read | widens `Platform.api`'s route allow-list (trust layer, guard o16); with `platform.remote` set the API and the git remote can name different repositories; the fake gh needs a new route | dropped |
| C. A config key | none at run time | a second source of truth the operator must keep in step; the issue rules it out | refused |

Two-way door: one method, three callers; going to B later changes only its body.

It is a read (`write=False`: no STOP check, no journal line), so it joins `READS` in `orchestrator/srclint.py`, the list
of `platform_gh.py`'s read helpers that rule 3 there allows; that list changes only in review.

The result is cached on the `Platform` instance: a task run, an organizer run and a spec station each build one, so the
name is read at most once per run. A default branch renamed mid-run is followed from the next run (`shortcut:` on the cache).

## The callers ([REQ-V400-02], [REQ-V400-03], [REQ-V400-04])

- **Start check.** With no integration branch, `branch = plat.default_branch()`; None exits 2 with `the platform remote has
  no default branch` (the words `operations.py` and `spec_station.py` already use for a missing `HEAD`), else
  `tip = plat.remote_sha(f"refs/heads/{branch}")` and the refusal names `branch` as today.
- **Story PR.** `DEFAULT` goes; the lookup's `baseRefName` and `gh pr create --base` take `self.plat.default_branch()`. None
  returns before any lookup: there is nothing for the integration branch to be ahead of.
- **Gate export.** `export(..., branch="main")` names `refs/remotes/origin/<branch>` and, with `git symbolic-ref`,
  `refs/remotes/origin/HEAD` -> it. `gate_container` passes `self.plat.default_branch()` when a platform is set, else
  `"main"`: a host run has no trusted remote to ask (`shortcut:`). The start check reads the name on every task, not only
  the first, so the gate round reuses the cached name and a failed read stops the task before any dispatch. A later task
  on a remote that names no default branch (its integration branch exists) still runs; its export falls back to `main`.

## The kit ([REQ-V400-05], [REQ-V400-06])

- **guards.py.** The default `--base` becomes `origin/HEAD` when `git rev-parse --verify -q origin/HEAD` succeeds, else
  `origin/main`. A clone made by `git clone` has `origin/HEAD`; a CI checkout often has not, and keeps today's default. The
  gate export sets it (above), so a factory gate round on `master` lists the task's own changed guards.
- **Auto-merge template.** `on.pull_request_target.branches` cannot hold an expression, so the filter moves into the job
  `if:` (`github.event.pull_request.base.ref == github.event.repository.default_branch`); the fetch and the `rev-parse` read
  `$DEFAULT_BRANCH`, set in `env:` from the same field. Ops impact: the workflow now starts for a PR into any branch and the
  job shows as skipped there; it is not a required check. Repository data, not PR data, but read through the environment
  as the template's other fields are.

## Decisions

### Q1 What does the factory do when the platform remote has no default branch?
An empty repository, or a `HEAD` that points at a branch that does not exist.
- a: refuse — the start check exits 2 naming the cause; the story PR opens none
- b: fall back to `main` — today's behaviour, but the refusal then names a branch that does not exist either
- recommended: a
- decided: a 2026-12-25 planner (two-way door inside the issue's proposal, #839)

### Q2 Where does the name come from?
- a: `git ls-remote --symref` on the platform URL — no allow-list change, same remote as the tips
- b: REST `default_branch` — widens the trust layer's route allow-list
- recommended: a
- decided: a 2026-12-25 planner (#839: "read the default branch name from the platform once per run, no config key")

## Tests

- `orchestrator/tests/platform_test.py` (o13): `default_branch` on `master`, `main`, no symref (None), the cache, a failing ls-remote.
- `orchestrator/tests/default_branch_test.py`, run at the head of G6 o24: `precheck` on `master` and `main` (starts; off the
  tip, refused naming the branch) and with no default branch (refused with the cause); `story_pr` on `master` and `main`
  (opens `--base <name>`; finds an open story PR only by that base) and with no default branch (no call at all). A fake
  platform: `orchestrator/tests/sections/publish.sh` and `taskloop.sh` are at their 400-line hygiene budget.
- G6 o24 (`orchestrator/tests/sections/publish.sh`): one end-to-end case, a real bare remote on `master`: the first task runs
  through the real `Platform.default_branch` and creates the integration branch at the base.
- `orchestrator/tests/gates_test.py` (o7): the export on branch `master` (`origin/master` and `origin/HEAD` at the base, no
  `origin/main`); `gate_container` passes the platform's name, and `main` without a platform.
- G3 34d and 14b (`tests/sections/quality.sh`, `tests/sections/ready.sh`): the guard default and the template text.

## Rollout / rollback

No flag. On a `main` repository every read returns `main` and the behaviour is today's. Rollback is a revert. A project
that copied the auto-merge template before keeps it working on `main`, and copies it again for another name (CHANGELOG;
`kit/docs/upgrading.md` takes no `- action:` line since 0.15.0, so the release's block says it in prose).

## Spec and doc impact

- `docs/run-the-factory.md` ([REQ-V400-07]): the clone and detach commands, the story PR's target, the spec's branch.
- `CHANGELOG.md`: Unreleased, Fixed.
