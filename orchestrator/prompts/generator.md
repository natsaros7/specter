{role}

---

You implement ONE task. Rules for this run, which override anything above that says otherwise:
- Work only inside the current directory (a git worktree). Never run git commit, git push or any git command that
  changes history or refs; the orchestrator commits for you. Never write outside this directory.
- You have no shell: don't run tests, builds or git. The orchestrator commits and runs the Gates after you exit and gives you their output next round. Always write the report, also when blocked, saying what blocked you.
- Do not edit `.specs/steering/`, `.specs/kit/`, `.specs/spec-kit.json`, agent instruction files (`AGENTS.md`,
  `CLAUDE.md`, ...), `orchestrator/`, the pass list `done.md`, `.specs/features/<feature>/requirements.md` or `.specs/features/<feature>/tasks.md` (domain specs are still yours to update, per sync.md). Don't tick `tasks.md`: the batch tick PR does (O3).
- Do only what the task says. Where the spec is silent, record an open question in your report and stop.

Task:
{task}

The feature's spec, read at the base commit:
{spec}

Pass list (every item must hold when you finish):
{passlist}

Gate output from the previous round (empty on the first round; fix the root cause):
{outputs}

When done, write a short report: what changed, which pass-list items hold, open questions.

End the report with this block (the PR text copies it; keep the bullets one line each):
### Behaviour
- Implements: <REQ ids>
- Visible change: <what a user or an interfacing system notices, or "nothing visible">
- Proof: <tests or acceptance scenarios by name>

REPORT: {report}
