# v510 The final step without a session — Requirements

Status: Done 2026-12-29 (one PR to main; spec approved by the maintainer in #930)

## Problem

When every task of a story is merged, the organizer stops at `waiting: final review`. A Claude session then proves the change on the real app,
reviews the whole story, writes the rest of the PR text and marks the PR ready (`kit/playbooks/final-pr.md`). On a host nobody sits at,
no session is there, so every story ends as a draft.

## User story

As the maintainer, I want the factory to prove, review and hand over a finished story by itself, so that the next thing I do is read one
message on my phone and merge, or not.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V510-01] | **The step is opt-in.** With `organize.final` in the run config, the organizer SHALL carry on after the story PR is filled. Without it, it SHALL stop at `waiting: final review` as today. | G6: without the key, o32 and o33 pass unedited; with it, the next pass starts the proof. |
| [REQ-V510-02] | **The change is proven before and after.** An agent that built nothing in the story SHALL write one check of the story's requirements against the running app, or say that nothing is visible and why. The command in `organize.final.proof` SHALL run that check at the default branch's tip and at the story's tip. Only a check that fails before and passes after is proof. | `final_test.py`: exit 0 is proof; passing before, failing after and a broken runner are three different results, and a check that passes before, or fails after, is written once more (#942); a "nothing visible" answer runs no command, and is no answer to a check that failed. |
| [REQ-V510-03] | **The proof gets no keys.** The command SHALL start with an allowlisted environment that holds no GitHub or Claude token, a time limit and an output folder of its own. | G6: a fake command that prints its environment shows neither token; one that hangs is ended with its children. |
| [REQ-V510-04] | **A second model reviews the whole story.** The review SHALL read the diff from the default branch to the story's tip, on a model that is not the builder's and that reaches the depth the risk tier asks for. | `final_test.py`: the builder's model is refused; a critical file gets a deep reviewer; the verdict counts only with a complete table. |
| [REQ-V510-05] | **Named GitHub checks must be green.** For each name in `organize.final.checks`, the check run at the story's tip SHALL have succeeded. A running or missing one, and one that GitHub skipped, cancelled or never started (#943), is waited for, up to `organize.final.checks_wait_min` (default 60). | G6: success goes on, a failure is a finding, a missing or never started one waits and then ends as a draft with the message and no fix task; a check of another commit does not count. |
| [REQ-V510-06] | **Two attempts to fix.** A finding (no proof, a blocker, a red check) SHALL become one fix task on the story, run by the normal line with its own gates and review. After it, every part of this step SHALL run again at the new tip. After two fix tasks a further finding SHALL leave the PR a draft, and so SHALL one that no code of the story can fix: a check that never started, or two checks of which none fails before and passes after. | G6: a finding fixed at once ends ready with one fix task; three findings in a row end as a draft with two fix tasks and one message. |
| [REQ-V510-07] | **Ready means proven at this commit.** The organizer SHALL mark the PR ready only when proof, review, checks and gates all name the story's current tip and `pr_body.py check` and `provenance.py` pass. A new commit afterwards SHALL turn it back into a draft and start the step again. It SHALL never merge and never approve. | G6: each part missing in turn keeps the draft; a commit after ready makes a draft again; the o13 source check for merge and approve calls stays green. |
| [REQ-V510-08] | **One message.** At the end the organizer SHALL post one comment on the card that mentions the maintainers: ready or not, what the story does, the proof with its pictures, what is not proven, the cost, and the link. A later commit that ends the step gets a comment of its own. | G6: one comment after three passes; a story with nothing visible says so in its first lines; no token or host path is in it. |
| [REQ-V510-09] | **It is part of the story's budget.** Every agent run of this step SHALL pass the limits of v500 and count as the story's cost. At a limit the step waits and later goes on from the part that is missing, without repeating a finished one at the same tip. | G6: a budget reached between proof and review waits; the next pass runs the review only. |

## Behaviour deltas — sign-off

| Delta | Impact | Decision |
|---|---|---|
| Code marks a story PR ready, when `organize.final` is set (today: never) | the maintainer's merge stays the only way into the default branch | the maintainer said yes on 2026-12-29, with this spec's approval |
| A story with nothing to see on the app can be marked ready without a picture | the message says "not proven on the app" and why, first | with this spec's approval |
| The factory adds up to two tasks to an approved spec | each names the finding it fixes, and the message lists them | with this spec's approval |

## Out of scope

- Merging the story PR, and any deploy.
- The proof command of a project: it lives on the host or in the project, never in specter.
- The timers and other server setup.
- Starting GitHub checks: a check must start by itself on the story's branch or PR.

## Open decisions

- None.
