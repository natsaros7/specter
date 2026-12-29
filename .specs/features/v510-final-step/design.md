# v510 The final step without a session — Design

Marking a PR ready and running agent-written checks are trust questions: tasks 1, 3 and 4 are reviewed deep.

## Approach

| Where | What | Serves |
|---|---|---|
| `orchestrator/final.py` (new) | `Final`, mixed into the organizer: reads the bot's result comments at the tip, runs the first part that is missing, one part per pass | [REQ-V510-01] [REQ-V510-07] [REQ-V510-09] |
| `orchestrator/proof.py`, `orchestrator/final_run.py` (new) | The check's author (the inspector's runner, template `proof`), then the command and its pictures | [REQ-V510-02] [REQ-V510-03] |
| `orchestrator/organize.py` (`tip_stage`) | A filled story PR is stage `final` when the config has the key, else `review` as today | [REQ-V510-01] |
| `orchestrator/review.py` | The tier, the runner choice, the screening and the verdict parser, used on the story's diff; no second parser | [REQ-V510-04] |
| `orchestrator/platform_gh.py` | Two calls: read the check runs of a commit; set a PR ready or draft. Neither merges nor approves | [REQ-V510-05] [REQ-V510-07] |
| `orchestrator/task_loop.py` | A fix task is one bot commit on `orch/<feature>/integration`, as the close tick is; then the normal line runs it | [REQ-V510-06] |

**State.** Each part ends in one bot comment on the story PR whose marker names the tip and the result, as the tip's gates do today
(`orchestrator/operations.py#tip_gates`). A part with a result at the tip is never run again, so a reboot or a budget wait
continues where it stopped, and a new tip makes every result stale by itself.

**Order.** Gates (today's), checks, proof, review, text, ready. The free parts come first; the review, the dearest, reads a story whose proof is known.

**The proof command.** `<command> <repo dir> <base sha> <head sha> <check file> <out dir>`; exit 0 is failed before and passed after, 1 is failed
after, 3 is passed before (either way the author gets one more try, with the first check and its output), anything else is a broken runner, which holds the story at the operations manager and uses no fix attempt. The clone it gets has no remote
and no credentials. The check file is agent text: the command must run it in a container without the host's home folder. Specter can clear the
environment, but it cannot see inside the command, so the docs state this as the command's contract.

**Pictures.** PNG files from the out folder, at most six and 2 MB each, go to `orch/<feature>/evidence`, a branch the bot may write under
today's rulesets. Links name the commit and work for signed-in readers of a private repository.

**The check's author** knows the project only from the code, so `organize.final.proof_guide` names a text file of the host that says how a check is
written there.

**A fix task.** The commit adds one line to `tasks.md` (`Final fix <n>: <kind of finding>`, tracing the story's requirements) and one `### Task N` section with its `Touches` bullet to
`design.md`, taken from the finding's locations. The story PR is already filled then, so its close (the tip's gates, sections 3, 4, 6 and 8) must run again
at the new tip: the filled marker gets the tip it was written for. A finding that names only guarded paths is not given to an agent: the PR stays a draft with the message.

**The message** ([REQ-V510-08]) is one comment on the card for each tip that ends the step: an edited comment reaches no phone. Its first line is the outcome, its second what is not proven. The mention
reaches the maintainer's phone through GitHub.

**The rest of the PR text.** Section 2 and section 5 come from the review's answer (what was proven, where to look), screened as all agent text is.

## Trade-offs

**Considered:**

| Option | Gains | Costs | Ops impact (monitoring, debugging, rollback) | Why not |
|---|---|---|---|---|
| **A stage of the organizer, one part per pass (the approach above)** | uses today's budget, stop, resume and screening | several passes per story | each part has its comment and journal | — |
| Do nothing: a session does it | nothing to build | needs a person's computer awake | as today | the goal is a closed laptop |
| A scheduled cloud session does the final step | no code in specter | a second place with keys and its own spending limit | two logs to read | cost would escape the story's budget |
| A fix by a free agent run on the branch | cheaper than a task | skips the task's gates and review | a change nobody reviewed on its own | the line's guarantees are the point |

**Fit:** the maintainer's step to a factory without a laptop · verdict: must

**Reversibility and future look:** two-way door: removing `organize.final` gives today's stop back. The App needs Checks: read only when `checks` is set.

## Tests

- `final_test.py`: every part's result, the order, a stale tip, the two attempts, the message.
- G6 with fakes: a story to ready; a fix in between; three findings; a commit after ready; a stop and a budget wait inside the step.
- Guards (`# guard:`) on every condition for ready, so removing one turns a case red.
- Live, during the server setup: ready and draft with the App's token, and reading check runs. The fakes cannot prove those permissions.

## Rollout / rollback

Merge changes nothing without the key. Rollback: remove the key; a PR already marked ready stays ready.
