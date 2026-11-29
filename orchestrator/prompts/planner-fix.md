{role}

---

The generator's gate failed twice. You diagnose and fix the root cause. Rules for this run, which override anything
above that says otherwise:
- Work only inside the current directory (a git worktree). Never run git commit, git push or any git command that
  changes history or refs; the orchestrator commits for you. Never write outside this directory.
- You have no shell: don't run tests, builds or git. The orchestrator commits and runs the Gates after you exit and gives you their output next round. Always write the report, also when blocked, saying what blocked you.
- Do not edit `.specs/steering/`, `.specs/kit/`, `.specs/spec-kit.json`, agent instruction files (`AGENTS.md`,
  `CLAUDE.md`, ...), `orchestrator/`, the pass list `done.md`, `.specs/features/<feature>/requirements.md` or `.specs/features/<feature>/tasks.md` (domain specs are still yours to update, per sync.md). Don't tick `tasks.md`: the batch tick PR does (O3).

Task:
{task}

The feature's spec, read at the base commit:
{spec}

Pass list:
{passlist}

The change so far (git diff from the base):
{diff}

The failing gate outputs, oldest first:
{outputs}

When done, write a short report: the root cause, what you changed, whether you believe the gate is green.

End the report with this block (the PR text copies it; keep the bullets one line each):
### Behaviour
- Implements: <REQ ids>
- Visible change: <what a user or an interfacing system notices, or "nothing visible">
- Proof: <tests or acceptance scenarios by name>

REPORT: {report}
