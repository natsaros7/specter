# v250 First try — Tasks

Deploy impact: kit. Projects get `gates.py --head` and its `- started at:` line, `pr_body.py skeleton`, the closed-blocker
form and the reviewed-at rule (Q1 and Q2 as decided), and `handover.py` on upgrade. No config, no installer change. On
specter, `tests/gates.sh --docker` streams the tree and prefers the factory Colima profile.

## ▶ Resume here (2026-12-12)

- **Goal.** #556 and #557: a gate run counts for the head it started on and never runs on a head that cannot merge; a
  task PR passes the bar the first time.
- **How.** Story branch `story/first-try/integration`; task branches `story/first-try/task-<n>`. Tasks 1 and 3 are
  trust layer (the gate claim, the bar's body check): built by hand on deep, reviewed deep and adversarially. Task 4:
  standard build, deep review. Shell is the controller's: all of task 2 (`tests/gates.sh`), and one line each from
  tasks 1 and 4 into `tests/sections/lint.sh` and `tests/sections/track.sh`. Waves: 1; then 2 and 3 in parallel (disjoint
  files); then 4, 5 and 6.
- **Decisions.** Q1 to Q3 in design.md are open. The tasks build the recommended options (Q1 c, Q2 b, Q3 a) unless the
  maintainer picks another.
- **Gates.** Every task: its own check below, then the full gates at the task head, each rc captured, output under
  `$TMPDIR`. Before task 1 lands: the detached worktree by hand (working rule 19). From task 1 on:
  `python3 kit/scripts/gates.py --head <sha> --base origin/story/first-try/integration`. From task 4 on, every task PR
  runs `handover.py` before its handover comment, and the bar's first try is recorded for the story PR.

- [ ] 1 **Gate an exact head.** `gates.py --head SHA --base REF`: merge-tree first, the copy, the table in it, cleanup on every exit; `- started at:` — [REQ-V250-01] [REQ-V250-02]
  Touches: `kit/scripts/gates.py` (docstring, `main`, a SIGTERM handler), new `tests/gates_head_test.py`;
  `tests/sections/lint.sh` (one line running the test: shell, handed to the controller).
  Goal: one command gates a sha in a copy nobody writes to, and refuses a head that cannot merge before a row runs
  Read: design.md The head run; `kit/scripts/gates.py`; `kit/scripts/ready.py` `check_gates`; `tests/sections/lint.sh`
  section 11 (how gates.py is tested today)
  Do: red first: `tests/gates_head_test.py` on today's `gates.py` fails every case (`--head` is an unknown argument);
  then the mode, the line, the docstring. Hand the controller the exact line for `lint.sh` section 11. Trust layer:
  built on deep; deep adversarial review
  Verify: `python3 tests/gates_head_test.py` exits 0 and prints one line per case; `python3 kit/scripts/gates.py
  --head HEAD --base HEAD` in a scratch clone with a one-row table prints both commit lines; then the full gates
- [ ] 2 **Container runs from any copy.** `git archive` over stdin, the factory socket, a no-Docker exit, a named container · after: 1 — [REQ-V250-03]
  Touches: `tests/gates.sh` (the `--docker` branch only). Shell: the controller edits it by hand.
  Goal: `gates.py --head` runs specter's container rows from `$TMPDIR` on the factory profile
  Read: design.md The container path; Q3
  Do: red first: from `git worktree add --detach $TMPDIR/g <sha>`, `sh tests/gates.sh --docker --only G1` on the
  factory profile exits 2 with `/src is empty` (keep the transcript); then the change
  Verify: the three transcripts of REQ-V250-03, each with its rc; `python3 kit/scripts/gates.py --head <sha> --base
  origin/story/first-try/integration` exits 0 with the factory profile up; then the full gates through that command
- [ ] 3 **The bar's body check, first-try edition.** `pr_body.py skeleton`; the closed-blocker form (Q1); the reviewed sha left to provenance (Q2) · after: 1 — [REQ-V250-04] [REQ-V250-06] [REQ-V250-07]
  Touches: `kit/scripts/pr_body.py` (docstring, `skeleton`, `blocker()`, `review_rules`, `fill_body`),
  `tests/merge_bar_test.py`, `docs/reference.md` (the skeleton line; check's head binding).
  Goal: a body built from the skeleton and a re-verify review that lists its closed findings pass the bar; a merge of
  the base costs a gate run, not a review
  Read: design.md The skeleton, The blocker rule, The reviewed sha, Q1, Q2; `kit/scripts/provenance.py` (what it
  already proves); the existing blocker and reviewed-at cases in `tests/merge_bar_test.py`
  Do: red first: the new cases in `tests/merge_bar_test.py` fail on today's `pr_body.py`; then the change. Name each
  existing case whose expected finding changes, and why, in the PR. Trust layer: built on deep; deep adversarial review
  Verify: `python3 tests/merge_bar_test.py` exits 0; `python3 kit/scripts/pr_body.py skeleton | python3
  kit/scripts/pr_body.py check -` exits 1 with placeholder findings only; then the full gates
- [ ] 4 **One pre-handover command.** `handover.py`: clean tree, tick and push, evidence on the `evidence` branch with links, hygiene, the body check · after: 2, 3 — [REQ-V250-05]
  Touches: new `kit/scripts/handover.py`, new `tests/handover_test.py`; `tests/sections/track.sh` (one line next to
  section 33b: shell, handed to the controller); `docs/reference.md` (one line).
  Goal: one command, run before the handover comment, leaves a PR that the bar's body check passes
  Read: design.md The handover; `kit/scripts/pr_body.py` `read`, `write`, `check`; `tests/merge_bar_test.py`
  `fake_gh`; `kit/scripts/spec_graph.py` `NUM`
  Do: red first: `tests/handover_test.py` fails (no script); then the script. Run it on this task's own PR before the
  handover comment. Kit, standard build; deep review
  Verify: `python3 tests/handover_test.py` exits 0; this task's PR passes `merge_bar.py` on the first run; then the full
  gates through `gates.py --head`
- [ ] 5 **Cards and playbooks call the two commands.** Builders start from the skeleton and run handover; reviewers cite the gate line; one gate command · after: 1, 2, 3, 4 — [REQ-V250-08]
  Touches: `kit/roles/builder.md`, `kit/roles/inspector.md`, `kit/playbooks/next-task.md` (steps 4 and 8),
  `kit/playbooks/final-pr.md` (steps 2, 3 and 5), `kit/docs/review-loop.md`, `CHANGELOG.md`, `docs/retro/ledger.md`
  (working rule 19 points to `gates.py --head`).
  Goal: the next builder and reviewer use the two commands without a line of brief
  Read: design.md Approach, AGENTS.md (proposed text); the five files
  Do: the edits; the maintainer runs `/writing-for-agents` on the two cards. Run `handover.py` on this task's PR. Kit
  and docs; standard review
  Verify: the greps of REQ-V250-08; `sh tests/gates.sh --only G4` exits 0; this task's PR passes `merge_bar.py` on the
  first run; then the full gates through `gates.py --head`
- [ ] 6 **The story PR to `main`, summary first.** The `--head` transcripts and the first-try bar runs of tasks 4 and 5 as Evidence; the proposed AGENTS.md paragraph flagged as the maintainer's edit; the maintainer merges it · after: 1, 2, 3, 4, 5 — [REQ-V250-09]
