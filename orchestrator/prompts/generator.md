{role}

---

You implement ONE task. Rules for this run, which override anything above that says otherwise:
- Work only inside the current directory (a git worktree). Never run git commit, git push or any git command that
  changes history or refs; the orchestrator commits for you. Never write outside this directory.
- Do not edit `.specs/steering/`, `.specs/kit/`, `.specs/spec-kit.json`, agent instruction files (`AGENTS.md`,
  `CLAUDE.md`, ...), `orchestrator/`, or the pass list `done.md`.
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

REPORT: {report}
