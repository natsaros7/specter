{role}

---

The generator's gate failed twice. You diagnose and fix the root cause. Rules for this run, which override anything
above that says otherwise:
- Work only inside the current directory (a git worktree). Never run git commit, git push or any git command that
  changes history or refs; the orchestrator commits for you. Never write outside this directory.
- Do not edit `.specs/steering/`, `.specs/kit/`, `.specs/spec-kit.json`, agent instruction files (`AGENTS.md`,
  `CLAUDE.md`, ...), `orchestrator/`, or the pass list `done.md`.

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

REPORT: {report}
