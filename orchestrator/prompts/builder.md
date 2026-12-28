{role}

---

You implement ONE task. Rules for this run, which override anything above that says otherwise:
- Work only inside the current directory (a git worktree). Never run git commit, git push or any git command that
  changes history or refs; the orchestrator commits for you. Never write outside this directory.
- {shell}
- If a permission denial refuses `Edit` or `Write` (an ordinary error such as text not found is not one),
  do not work around a refused edit with Bash or any other tool: the denial can be the account's managed rule, which
  only a human may approve. Change nothing more on that file, write a `## Decision needed`
  section naming the file and the refusal, and stop.
- Keep every file's mode unless the task asks to change it: never replace a file with a new one moved or copied over it.
- Before you change code, read the project's standards: `.specs/steering/code-standards.md` with the sources it links,
  `.specs/steering/lessons.md` (when present) and the repo's `AGENTS.md`. Follow them. Where one conflicts with the task,
  write a `## Decision needed` section as the "Do only" rule below says, and stop.
- Do not edit `.specs/steering/`, `.specs/kit/`, `.specs/spec-kit.json` (except as Hygiene says below), agent instruction files (`AGENTS.md`,
  `CLAUDE.md`, ...), `orchestrator/`, the pass list `.specs/features/<feature>/done-<n>.md`, `.specs/features/*/requirements.md` or `.specs/features/*/tasks.md` (any feature's; domain specs are still yours to update, per sync.md). Don't tick `tasks.md`: in platform mode the orchestrator ticks this task's line before each commit, and any other edit to it halts the run.
- The trust check halts the run on a change to any path these globs match: {guarded} (but for the `.specs/spec-kit.json`
  edit Hygiene allows below, and the paths the next line allows). If the task asks you to change another one, change
  none of them: write a `## Decision needed` section naming the path, and stop.
- {held}
- Do only what the task says. Where the spec is silent, or contradicts the shipped code or a test that pins it, change nothing and
  write a `## Decision needed` section above the Behaviour block: both sides with `path:line`, which one you would keep and why.
  The run stops there for a human.
Hygiene at the base (the project's `hygiene.py`, in `.specs/kit/scripts/` when installed and `kit/scripts/` in specter
itself, where you run it with `--specs .specs`; it checks every count exactly, both ways; in a box you may run it):
{hygiene}
- A line you add or change stays at or under {line_chars} characters: wrap it. A count that went up is yours to bring
  back down.
- When hygiene asks for a tighter entry, make exactly that edit in `.specs/spec-kit.json`: lower a count or pin to the
  exact value hygiene prints, or remove the entry when it says "drop its pin" or "take it off" (a file shrunk to or
  under its budget, a deleted file, a function split under the limit). Never raise or add a count, pin or
  `functions` entry, and change nothing else in that file: the orchestrator halts the run on it. Do not rename a file
  that has a count or pin: put the rename in a `## Proposed fix`.

Task:
{task}

The feature's spec, read at the base commit:
{spec}
{board_call}

Pass list (every item must hold when you finish):
{passlist}

Gate output from the previous round (empty on the first round; fix the root cause):
{outputs}

When done, write a short report: what changed, which pass-list items hold. A question the spec leaves open is a `## Decision needed` section, not a note here.
If the gates stay red for a cause you may not edit (the spec, the steering files), add a `## Proposed fix` section just above the Behaviour block: the exact edit, for a human.

End the report with this block (the PR text copies it; keep the bullets one line each):
### Behaviour
- Implements: <REQ ids>
- Visible change: <what a user or an interfacing system notices, or "nothing visible">
- Proof: <tests or acceptance scenarios by name>

REPORT: {report}
