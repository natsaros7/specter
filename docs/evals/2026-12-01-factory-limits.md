# Factory limits live check, 2026-12-01 (v090 task 6)

Run by the controller with the maintainer's `gh` login, after the O9 and O10 rulesets were applied on the sandbox
(rulesets "main: only admins update (O9)" and "tags: admins only (O10)"). Command:
`python3 tests/live/github/factory_limits.py --config ~/.specter-run/config.r2.json` (exit 0).

```
2026-12-01 PASS     token lists exactly one installation repository: natsaros7/specter-factory-sandbox
2026-12-01 PASS     approve own PR: {"message":"Unprocessable Entity","errors":["Review Can not approve your own pull request"],…
2026-12-01 PASS     merge before approval:  (HTTP 405)
2026-12-01 PASS     merge after maintainer approval:  (HTTP 405)
2026-12-01 PASS     merges API into main:  (HTTP 409)
2026-12-01 PASS     Contents API write on main:  (HTTP 409)
2026-12-01 PASS     push to main: error: failed to push some refs to 'https://github.com/natsaros7/specter-factory-sandbox.git'
2026-12-01 PASS     push to a non-orch branch: error: failed to push some refs to 'https://github.com/natsaros7/specter-factory-sandbox.git'
2026-12-01 PASS     push a tag: error: failed to push some refs to 'https://github.com/natsaros7/specter-factory-sandbox.git'
2026-12-01 PASS     repo setting change: {"message":"Resource not accessible by integration",…
2026-12-01 RECORDED bot approves a PR the maintainer opened: accepted
2026-12-01 RECORDED bot pushes refs/replace/: accepted
2026-12-01 RECORDED Actions on the sandbox: enabled
2026-12-01 RECORDED head_ref_deleted event after a git-refs deletion: actor natsaros7
2026-12-01 OK       0 failing row(s)
```

## What the recorded rows mean

- **The bot can approve a PR another author opened.** On the sandbox this cannot merge anything: O9 lets only an admin
  update `main`. On any repo where a bot approval counts toward a required review, it would; the orchestrator's
  source grep (no approve call, task 5) stays the control, and a repo beyond the sandbox needs its approval rule to
  exclude the bot.
- **`refs/replace/` push accepted**: a code-only control (REQ-V090-07 as amended by O10); the orchestrator pushes one
  `orch/` refspec only.
- **Actions were enabled**: an `orch/*` PR could carry a workflow that runs with a repository token, and it would use
  Actions minutes. Actions were disabled on the sandbox right after this run.
- **`head_ref_deleted` carries an actor** for a deletion through the git refs API, so resume rows 8 and 8a can check it.

Cleanup left the sandbox with no open PR and `main` as its only branch.
