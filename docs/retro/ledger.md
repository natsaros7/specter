# Retro ledger

Specter improves itself in sprints. This file is the memory between them: what worked, what hurt, why it hurt, and what
changed because of it. Any session can read it and continue the cycle. The plan issue (#76, pinned) holds the current
sprint. This file holds the lessons.

## The cycle

| Step | When | What happens | Where it lands |
|---|---|---|---|
| Plan | start of a sprint | Pick the sprint goal and its items from #76 "Next". Every item is an issue on the [project board](https://github.com/users/natsaros7/projects/6) | #76 body, board |
| Build | during | One issue per item, its status kept current. Each PR carries an `### Evidence` block (#122) | issues, PRs |
| Review | each PR, and at sprint end | A fresh reviewer checks the diff and the evidence. The sprint demo is the eval report or the screenshots | PR body, `docs/evals/` |
| Retro | sprint end, or right after a factory run escalates | One entry below: numbers, what went well, pain with its root cause, actions | this file, `retro` issues |
| Check | start of the next retro | Was each earlier action done? Did it work? Close it, or carry it forward with a reason | this file |

A sprint is one wave of work toward a goal, usually one to three days. It is not a calendar slot.

Rules for an entry:
- Every pain gets a **root cause**, not just a symptom.
- Every action is an issue (label `retro`), or it names where the lesson now lives: a kit check, a rule, a prompt, or a
  memory. A lesson that lives only in this file is not done.
- A lesson that repeats across two retros becomes a check or a tool. Prose alone has already failed it once.
- Numbers come from the tracker and the journals, not from recall.

The factory's own runs feed the same loop. Each eval report's "What to fix next" is an input to the retro. From v100 on,
the factory files its own `learn:` issues (decision O4), and the retro triages them.

---

## Retro 1: 2026-11-28 to 2026-11-30, "slice 1 to the first green run in the box"

**Goal:** orchestrator slice 1 runs a real task end to end. **Result:** met on 2026-11-30. The container trial on E2 went from
spec to pushed PR in 3m23s, with 0 fix rounds and 4 dispatches. R1 is still at 0 of 2 full runs.

| Numbers | |
|---|---|
| PRs merged | 16 (#93 to #123) |
| Real factory runs | 3: R1 run 1 escalated (no shell), R1 run 2 escalated (DOCKER_HOST), container trial green |
| Escalations caused by infrastructure, not the task | 2 of 2 |
| Review rounds on the container PR | 4. Each found criticals; 4 criticals closed in total |
| Times Nikos had to point out something I should have caught | 5 (stale statuses, stale #76, board "too much data", board not refreshing, big files) |

### Went well
- **Fresh-context review before the first real run.** Four criticals in the containment were found by reviewers, not by
  an incident: the symlink trap, gate scripts the worker could edit, planted ignored files, and nested repos.
- **Before/after evidence** (#122) made security fixes checkable. Each attack's transcript shows the attack working
  before the fix and failing after it.
- **Asking with previews** turned "too much data" into a board Nikos liked on the next try.
- **Memory in the tracker held up.** After a context compaction, the session resumed from #76 and the issue comments
  without asking Nikos anything.

### Pain, root cause, action
| # | Pain | Root cause | Action |
|---|---|---|---|
| 1 | Both R1 runs escalated on infrastructure and spent tokens to find it out | The runtime path (shell, Docker env) was never exercised with fakes before a real-token run | Done: `preflight` (#108) and a gate-container smoke test before the trial. **Rule:** smoke-test the infra path with fakes before any real-token run |
| 2 | An escalation says that something needs Nikos, not what or what to do | The design specified raw evidence, not a diagnosis or a next step | #125 |
| 3 | The board didn't refresh while idle and looked frozen during a long stage | "It updates itself" was claimed without watching it from the user's seat for a full run | #124. **Rule:** UI evidence includes two captures over time when the page is live |
| 4 | Issue statuses and board columns went stale | Two manual steps per status change, easy to forget | #127 (one command for both) |
| 5 | The pinned plan #76 went stale ("0.11") | It was rewritten only on request | Done: rewritten at each landing. v100's freshness rule (a PR merged since `Main at:` that the body doesn't name) will check it |
| 6 | `task.py` and `selftest.sh` keep growing | Fix rounds add code where the bug was, not where it belongs | #110: the split, plus a code-size budget lint |
| 7 | `VAR=x shell_function` leaked a variable under POSIX sh, twice | No check exists. The second hit shows prose wasn't enough | #110: a lint for the pattern |
| 8 | A stacked PR (#112) was closed when its base branch was deleted on merge | Merging with `--delete-branch` under a stacked PR | **Rule:** rebase a stacked PR onto main before merging its base. Goes into `kit/playbooks/parallel.md` with #110's Markdown review |
| 9 | Security-heavy work went to Opus only from round 2 | Model picked by diff size, not by risk | **Rule:** containment and trust-layer diffs are reviewed on the deep tier from round 1 (memory: merge-authority) |
| 10 | Nikos had to ask "well??" and "why don't you continue?" | While waiting on a run, I went silent instead of starting the next independent item | **Rule:** while waiting, start the next independent item and say in one line what I'm waiting on |

### Carried into sprint 2
Goal: **R1, two full runs of E1 to E5 in the box**, with escalations a human can act on (#125). Then the #110 quality pass.
