# Retro ledger

Specter improves itself in sprints. This file records what worked, what hurt, the root causes, and the actions taken.
The agent that works on specter writes the entries, and the maintainer (Nikos) reads them. Any new session can run the next
retro from this file. The plan issue #76 (pinned) holds the current sprint.

## The cycle

| Step | When | What happens | Where it lands |
|---|---|---|---|
| Plan | start of a sprint | Pick the sprint goal and its items from #76 "Next". Every item is an issue on the [project board](https://github.com/users/natsaros7/projects/6) | #76 body, board |
| Build | during | One issue per item, its status kept current. Each PR carries an `### Evidence` block (#122) | issues, PRs |
| Review | each PR, and at sprint end | A fresh reviewer checks the diff and the evidence. The sprint demo is the eval report or the screenshots | PR body, `docs/evals/` |
| Retro | sprint end, or right after a factory run escalates | A new entry below | this file, `retro` issues |
| Check | start of the next retro | `gh issue list --label retro --state all`: was each action done, and did it work? Close it, or carry it forward with a reason | this file |

A sprint is one wave of work toward one goal, usually one to three days.

### Writing an entry
1. Start with the Check step on the previous entry's "Carried" list.
2. Numbers, each from a named source:
   - PRs merged: `gh pr list --state merged --search "merged:>=<sprint start>"`.
   - Factory runs: the journals in `~/.specter-run/journal/<run-id>.jsonl` (outside the repo; cite the run id) and the eval
     reports in `docs/evals/`.
   - Review passes and the findings per PR: the PR or issue comments.
   - Corrections from the maintainer: quote them and log each quote on its issue. A count from memory doesn't count.
3. Went well; then a table of pain, root cause and action. Copy Retro 1's layout.
4. Each action gets one of three homes:
   - an issue with the label `retro`;
   - a check or tool, named;
   - a line in **Working rules** below.
   A lesson that repeats across two retros moves from a working rule to a check or tool. Prose alone has already failed it once.

The factory's own runs feed the same loop: each eval report's "What to fix next" is an input. From v100 on, the factory files
its own `learn:` issues (decision O4), and the retro triages them.

## Working rules
The rules retros produced for the agent. #76 "How to work" links here, so every session reads them.

1. Smoke-test the infrastructure path with fakes before any run that spends real tokens. (Retro 1)
2. Evidence for a live UI includes two captures taken some time apart. (Retro 1)
3. Containment and trust-layer fixes are implemented on the deep tier from the first round; their reviews already are. (Retro 1)
4. While waiting on a run, start the next independent item, and say in one line what is being waited on. (Retro 1)
5. Rebase a stacked PR onto main before merging its base. Merging with `--delete-branch` closes the stacked PR. This
   moves into `kit/playbooks/parallel.md` with #110's Markdown review. (Retro 1)

---

## Retro 1: 2026-11-28 to 2026-11-30, "slice 1 to the first green run in the box"

Scope: orchestrator slice 1 (#96) up to the container runtime (#123) and its first real run. Earlier work (v0.12.0 and
before) is out of scope.

**Goal:** a real task runs end to end in the orchestrator. **Result:** met on 2026-11-30 by the container trial on E2. It
went from spec to a branch pushed to the sandbox's local remote (with `pr.md` written) in 3m23s, with 0 fix rounds and
3 dispatches: reviewer (pass list), generator, reviewer (review), shown on the board as Inspector, Builder, Inspector. Source: journal `20261130T063739-90697`.
R1 is still at 0 of 2 full runs (#65).

| Numbers | Value | Source |
|---|---|---|
| PRs merged | 16 (#93 to #123) | `gh pr list --state merged --search "merged:>=2026-11-28"` |
| Real factory runs | 3. R1 run 1 escalated (no shell), R1 run 2 escalated (DOCKER_HOST lost), the container trial was green | `docs/evals/2026-11-29-acme-orchestrator*.md`, journal above |
| Escalations caused by infrastructure, not the task | 2 of 2 | the two R1 reports |
| Review passes on the container work | 4. The first three found criticals (2, 1 and 1; all 4 closed), and the fourth was clean (TRIAL-READY) | #103 comments |

Corrections from the maintainer in this sprint:
- "all issues i see are on backlog. i dont see changes in the statuses"
- the stale "0.11" body of #76
- board v2: "too much data"
- the board needing a manual refresh (#124)
- "i see task.py for example is huge" (#110)

### Went well
- **Fresh-context review before the first real run.** Four criticals in the containment were found by reviewers before any
  incident: the symlink trap, gate scripts the worker could edit, planted ignored files, and nested repos.
- **Before/after evidence** (#122) made the security fixes checkable. Each attack's transcript shows the attack working
  before the fix and failing after it (`evidence` branch, `103/`).
- **Asking with previews:** the board layout was approved at the next preview (#119), after v2 was judged "too much data".
- **Memory in the tracker:** after one context compaction, the session resumed from #76 and the issue comments without
  asking the maintainer anything.

### Pain, root cause, action
| # | Pain | Root cause | Action |
|---|---|---|---|
| 1 | Both R1 runs escalated on infrastructure and spent tokens to find it out | The runtime path (shell, Docker env) was never run with fakes before a real-token run | Done: `preflight` (#108), and a gate-container smoke test before the trial. Working rule 1 |
| 2 | An escalation says that something needs the maintainer, but not what or what to do | The design asked for raw evidence, with no diagnosis or next step | #125 |
| 3 | The board didn't refresh while idle, and looked frozen during a long stage | "It updates itself" was claimed without watching it from the user's seat through a full run | #124 (PR #126). Working rule 2 |
| 4 | Issue statuses and board columns went stale | Each status change takes two manual steps, and one gets forgotten | #127 |
| 5 | The pinned plan #76 went stale | It was rewritten only on request | Done: rewritten at each landing. v100's freshness rule will check it |
| 6 | `task.py` and `selftest.sh` keep growing | Fix rounds add code where the bug was, not where it belongs | #110: the split, plus a code-size budget lint |
| 7 | `VAR=x shell_function` leaked a variable under POSIX sh, twice | No check exists | #110: a lint for the pattern |
| 8 | A stacked PR (#112) was closed when its base branch was deleted on merge | Merging with `--delete-branch` under a stacked PR | Working rule 5 |
| 9 | Containment fix rounds 0 and 1 ran on the standard tier, and each re-review found a new critical; the fix implementer moved to the deep tier only at round 2 | The implementer's tier was picked by diff size, not by risk | Working rule 3 |
| 10 | The agent went silent while waiting on a run | It waited instead of starting the next independent item | Working rule 4 |

### Carried into sprint 2
Goal: **R1, two full runs of E1 to E5 in the box (#65)**, with escalations a human can act on. Then the #110 quality pass.
Open actions to check at retro 2: #124, #125, #127, #110, and working rules 1 to 5.
