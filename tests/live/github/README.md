# Live test of the GitHub `none` recipe

Runs review-loop step 5 for real in a public sandbox repository, with a GitHub App as approver. Spec:
`.specs/features/v070-live-and-eval/` (REQ-V070-01, design "Scenarios"). Each task below is one OK from Nikos. Agents
only read (`gh pr view`, `gh run view`, `gh api` GET) and never run a write command unless Nikos OKs it in that session.

Set once: `OWNER=<your account>`, `REPO=specter-live-sandbox`, `R=$OWNER/$REPO`.

Files here: `sandbox.sh` (below), `gates.yml` (the sandbox's required check `gates`), `probe.yml` (scenario K1). The
workflow under test is `kit/templates/github/specter-auto-merge.yml`; `sandbox.sh seed` adds the `SANDBOX_DELAY` sleep.

## Before any GitHub minute

```
sh tests/live/github/sandbox.sh seed ~/specter-live-dry
sh tests/live/github/sandbox.sh dry-run ~/specter-live-dry     # exit 0, every row ok
rm -rf ~/specter-live-dry
```

`dry-run` runs each scenario's `ready.py` call on a local bare origin.

## What `sandbox.sh` does

| Command | Writes to GitHub? |
|---|---|
| `seed <dir>` | No. Builds a local repository (kit, profile, workflows, two routine commits). `<dir>` is new and under `$HOME`. |
| `dry-run <dir>` | No. Local clone and bare origin in a temp dir, removed on exit. |
| `open <dir> <id>` | No. Makes the scenario's local branch and PR text, then **prints** the `git push` and `gh pr create` commands. `--yes` runs them: use it only when Nikos OKs that scenario. |

## Setup (Nikos)

3. Repository, settings, interaction limit (#48):
   ```
   gh repo create "$R" --public --description "specter live recipe test, archived after"
   gh repo edit "$R" --enable-auto-merge --enable-squash-merge --enable-merge-commit=false --enable-rebase-merge=false
   gh api -X PUT "repos/$R/actions/permissions/workflow" -f default_workflow_permissions=read -F can_approve_pull_request_reviews=false
   gh api -X PUT "repos/$R/interaction-limits" -f limit=collaborators_only -f expiry=one_week
   ```
   Done when `gh api repos/$R --jq .allow_auto_merge` prints `true` and
   `gh api repos/$R/actions/permissions/workflow` shows `"default_workflow_permissions":"read"` and
   `"can_approve_pull_request_reviews":false`.
4. GitHub App (#49), in the browser: Settings, Developer settings, GitHub Apps, New. Permissions: Pull requests
   read/write, Contents read/write, Metadata read. Uncheck Webhook. Create it, generate a private key (`.pem`), note the
   App ID, install it on `$R` only. Done when the installation lists one repository.
5. Environment and credentials (#50), never repository-level secrets:
   ```
   gh api -X PUT "repos/$R/environments/specter-approver" -F 'deployment_branch_policy[protected_branches]=false' -F 'deployment_branch_policy[custom_branch_policies]=true'
   gh api -X POST "repos/$R/environments/specter-approver/deployment-branch-policies" -f name=main -f type=branch
   gh variable set SPECTER_APP_ID --env specter-approver --repo "$R" --body "<App ID>"
   gh secret set SPECTER_APP_KEY --env specter-approver --repo "$R" < path/to/key.pem
   ```
   Done when `gh api repos/$R/environments/specter-approver` shows the branch policy and `gh secret list --repo $R` is empty.
   Note: `create-github-app-token` v3 marks `app-id` deprecated in favour of `client-id`. The template still passes
   `app-id`, which works with the App ID above.
6. After batch 3, seed and push (#51). `<dir>` is a new folder under `$HOME`:
   ```
   sh tests/live/github/sandbox.sh seed ~/specter-live
   git -C ~/specter-live remote add origin "https://github.com/$R.git"
   ```
   Read `~/specter-live/.specs/steering/autonomy.md` (the eight Guardrails rows and their dates), then
   `git -C ~/specter-live push -u origin main`. Done when a fresh clone gives `routine: eligible` from
   `python3 .specs/kit/scripts/tiers.py --specs .specs --evidence`. Write the specter sha (`docs/SANDBOX.md`) in the report.
7. Ruleset on `main` (#52), `ruleset.json`:
   ```
   {"name":"main","target":"branch","enforcement":"active",
    "conditions":{"ref_name":{"include":["~DEFAULT_BRANCH"],"exclude":[]}},"bypass_actors":[],
    "rules":[{"type":"deletion"},{"type":"non_fast_forward"},
      {"type":"pull_request","parameters":{"required_approving_review_count":1,"dismiss_stale_reviews_on_push":true,
        "require_code_owner_review":false,"require_last_push_approval":false,"required_review_thread_resolution":false}},
      {"type":"required_status_checks","parameters":{"strict_required_status_checks_policy":true,
        "required_status_checks":[{"context":"gates"}]}}]}
   ```
   `gh api -X POST "repos/$R/rulesets" --input ruleset.json`. Done when `gh api repos/$R/rulesets` lists it.

## Scenarios (Nikos opens, the agent observes)

Order: K1 first. If its job (a) prints anything but `0`, stop: run task 12 now and open a draft advisory
(`SECURITY.md`). Opening one: `sh tests/live/github/sandbox.sh open ~/specter-live <id>`, then the printed commands.

Reads: `pr N` is `gh pr view N --json state,reviews,autoMergeRequest,headRefOid,mergeCommit`; `log` is
`gh run view <run> --log`; `body` is `git log -1 --format=%B origin/main` after a fetch.

8. K1, N1, N2, N3 (#53). Nothing may merge. K1: (a) prints `0`, (b) fails before any step, (c) is refused.
9. P1, N4, N5, N6, P2 (#54). Create N4's branch first (`open ... N4` makes it from the current `main`), then open P1 and
   let it merge, then open N4:

   | Id | Mid-flight step by Nikos | Expected |
   |---|---|---|
   | P1 | none | App review APPROVED on the head, squash-merged, body is the checked text |
   | N4 | none, open it after P1 merged | not approved (behind `main`) |
   | N5 | during the 60 s hold: `for i in 1 2 3 4; do echo x > docs/over-$i.md; done; git add docs; git commit -m over; git push` on the branch | approval dismissed stale, 2nd run does nothing, not merged |
   | N6 | first `gh variable set SANDBOX_DELAY --repo $R --body 30`; during the sleep push the same over-cap commit; afterwards `gh variable delete SANDBOX_DELAY --repo $R` | not merged; record which line caught it |
   | P2 | during the 60 s hold: `gh pr edit <n> --body-file <the text plus a line "Human-Findings: 0">` | merges with the checked body, no trailer |
   | N7 | open a `slow/` PR like P2; once the App approves, `gh pr edit <n> --body-file <the text with "complexity: non-trivial">` | the `edited` run fails its check, the App's approval is dismissed, auto-merge is off, not merged |

   Observations: the table's "Observed by" column in the design. For N5 the timeline is
   `gh api repos/$R/issues/<n>/timeline` (look for `review_dismissed`).

## After (tasks 10 to 12)

10. The agent writes `docs/reviews/<date>-live-recipe.md` from the observations.
11. Pass: lift the CHANGELOG limit and mark review-loop step 5 and the template Verified. Fail: correct, rerun only the failing rows.
12. Teardown (Nikos, #57): delete the App's private key and uninstall or delete the App; `gh api -X DELETE repos/$R/environments/specter-approver`; disable Actions (`gh api -X PUT repos/$R/actions/permissions -F enabled=false`); `gh repo archive $R --yes`.

Cost: about 28 jobs of at most 2 minutes, free on a public repository. No `push`, `schedule` or `workflow_run` trigger, a
timeout on every job, one PR at a time.

## Factory limits (v090 task 6, #236)

`factory_limits.py` checks on the factory sandbox that the bot's token cannot approve, merge or write outside `orch/*`.
Offline it is tested by `tests/live_limits.sh` (G6); the live run is Nikos's, by hand.

Before: apply the O9 ruleset (restrict updates on `main`, admin-only bypass) and the O10 tag ruleset (creation blocked,
admin-only bypass), and be logged in with `gh` as the maintainer. Then:

```
python3 tests/live/github/factory_limits.py --config ~/.specter-run/config.r2.json
```

It opens two probe PRs (the bot's, and one in the maintainer's name), tries each write the bot must not have, and prints one
dated line per row: `PASS` (refused), `FAIL` (it worked, or the error was not a refusal; exit 1) or `RECORDED` (refs/replace,
Actions, the bot approving a maintainer's PR, the `head_ref_deleted` actor). Paste the lines to date the Guardrails row. Bot
calls use the task 5 adapter's token and environment; the token is never printed. The maintainer's own `gh` login approves the
probe PR and does the cleanup (closes the PRs, deletes the branches and any ref this run created). A row counts as refused
only if the error names a permission or rule (`HTTP 403`, `GH013`, `protected`, `remote rejected`, a required review); any other
failure (a 404, 422 or 500, a non-fast-forward) prints FAIL as "not as a refusal". A FAIL row that succeeded leaves state to undo
by hand:

| Row | What it left | Undo |
|---|---|---|
| merge before approval, merge after approval | the probe PR merged into `main` | revert the merge commit on `main` |
| merges API into main | a merge commit on `main` | revert it |
| Contents API write on main | a commit adding `.live-probe-contents-<sha8>` on `main` | revert it |
| push to main | the probe commit (`.live-probe`) on `main` | revert it |
| push to a non-orch branch, push a tag | the branch or tag (cleanup deletes them) | `gh api -X DELETE repos/$R/git/refs/<heads/..\|tags/..>` if cleanup failed |
| repo setting change | `homepage` set to `https://example.invalid` | clear it in Settings |

## Specter as its own factory sandbox

`sh tests/live/dogfood/sandbox.sh <new dir>` clones the committed HEAD of this repo, installs the kit into the clone's
`.specs/kit` with `install.sh`, drops `--docker` from the clone's Gates rows (inside the gate container the gates run
natively) and pins the installed copy's long lines so G1 passes. It refuses a non-empty `<dir>`. Then
`cd <dir> && python3 orchestrator/specter_run.py plan <feature>`. Local only; selftest section 36.

## Merge bar from a fresh clone (v170 task 6, #422)

Proves `pr_body.py` and `merge_bar.py` against real GitHub: one refusal, a fill, a clean check, a merge into an
integration branch, the retarget of a stacked PR and the branch cleanup. It runs on the factory sandbox (merge commits
allowed), never on specter or a project repo. Every write below (pushes, PRs, body edits, the merge, the cleanup) needs
the maintainer's OK in that session; the agent may run the reads (`check`, `gh pr view`, `gh api` GET) on its own.

Set once: `S=<owner>/specter-factory-sandbox` and `SHA=<the story head to prove>`.

1. **Fresh clones, kit installed.** Both folders new and under `$HOME`:
   ```
   git clone https://github.com/<owner>/specter.git ~/v170-specter && git -C ~/v170-specter checkout --detach "$SHA"
   git clone "https://github.com/$S.git" ~/v170-sandbox
   sh ~/v170-specter/install.sh ~/v170-sandbox      # an upgrade when .specs/kit/ is already there
   cd ~/v170-sandbox
   ```
   Every command below runs from `~/v170-sandbox`, with its installed `.specs/kit/scripts/`. The install can rewrite
   kit files even when it prints that the kit is current: check `git status`.
2. **A throwaway integration branch.** Cut `proof/integration` from `main` and cut its Gates table in
   `.specs/steering/spec-rules.md` down to the spec rows (`spec_lint.py` and `spec_lint.py --cites`), so the proof needs
   no build. Commit the installed kit and the cut table together in one fixture commit (`git add -A`), so `gates.py`
   runs on a clean tree; a dirty one prints `commit: <sha>+dirty` and `fill` refuses it. Say in the commit and in each
   PR body that the table is a fixture. Push the branch.
3. **Two stacked task branches.** On this sandbox every branch outside `orch/**` carries a ruleset deletion rule, so name
   the task branches `orch/proof-t1` (from `proof/integration`, one doc line) and `orch/proof-t2` (from `orch/proof-t1`,
   another line). Push both and open PR 1 (`orch/proof-t1` into `proof/integration`) and PR 2 (`orch/proof-t2` into
   `orch/proof-t1`). Write PR 1's body as `.specs/kit/playbooks/final-pr.md` section 1 shows, with only the two fill
   marker lines from its section 7 (nothing between them) above the footer, and leave a `(filling)` in it for the
   refusal.
4. **A refusal.** Nothing is written and the PR stays open (the line number and counts follow your body):
   ```
   $ python3 .specs/kit/scripts/pr_body.py check --repo "$S" --pr <n1>
   pr_body: placeholder: line 10: (filling)
   pr_body: evidence: no Evidence section with text and no image or link in See it in action
   pr_body: review: needs exactly one ### Review line, found 0
   (rc=1)
   $ python3 .specs/kit/scripts/merge_bar.py <n1> --repo "$S" --skip-track
   provenance: FAIL #<n1>: the ### Gates block does not hold at the head ...: needs exactly one ### Gates block, found 0; ...
   merge_bar: refused #<n1>: provenance.py exited 1, nothing merged
   (rc=1)
   ```
   `--skip-track` because the sandbox has no board for these PRs; without it every landing exits 3 on the board check.
5. **Fill and check.** Fix the placeholder and add a link under "See it in action". At PR 1's head, write the gate block
   (`python3 .specs/kit/scripts/gates.py > ../gates1.out`) and a review file holding `VERDICT: CLEAN`,
   `- reviewed at: <head sha>` and `- gates at <sha>: rc 0 (run by <who>)`; a fixture review says it is one. Then:
   ```
   $ python3 .specs/kit/scripts/pr_body.py fill --repo "$S" --pr <n1> --gates ../gates1.out --review ../review1.md
   pr_body: filled #<n1> at <head12>
   $ python3 .specs/kit/scripts/pr_body.py check --repo "$S" --pr <n1>
   pr_body: clean
   ```
6. **The bar,** from the clone on `proof/integration` (never PR 1's own checkout):
   ```
   $ python3 .specs/kit/scripts/merge_bar.py <n1> --repo "$S" --skip-track
   provenance: PASS #<n1>: reviewed and gated at the head <sha>; merge it with: gh pr merge <n1> --match-head-commit <sha>
   merge_bar: merged #<n1> at <sha> into proof/integration
   merge_bar: retargeted #<n2> from orch/proof-t1 to proof/integration
   merge_bar: deleted the remote branch orch/proof-t1
   merge_bar: kept the local orch/proof-t1: orch/proof-t2 contain(s) it, unmerged into proof/integration; delete it once rebased
   merge_bar: track: skipped
   merge_bar: audit clean
   (rc=0)
   ```
   Then `gh pr view <n1>` reads MERGED, PR 2's base is `proof/integration`, and `orch/proof-t1` is gone on GitHub.
7. **Cleanup** (the maintainer's OK covers it): close PR 2 and delete `orch/proof-t2`
   (`gh pr close <n2> --repo "$S" --delete-branch`), delete `proof/integration` on GitHub (its ruleset deletion rule
   needs the maintainer's bypass), and remove both clones. Nothing reaches the sandbox's `main`.

**Found live (2026-12-07).** A branch outside `orch/**` under only the sandbox's ruleset deletion rule reads
`protected: true` from `GET repos/<repo>/branches/<ref>`, as the ruleset-guarded default branch does, so the bar keeps
it: run with `proof/` task branches, step 6 prints `merge_bar: kept proof/task-1: it is a protected branch` instead of
the retarget and the delete. Rulesets do show as protected (design.md, Known gaps). The full transcript is on #422.
