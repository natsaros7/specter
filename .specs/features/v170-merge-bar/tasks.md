# v170 The merge bar in the kit — Tasks

Deploy impact: installed into projects on the next release. Two new kit scripts: the PR-body check and filler (tasks 1
and 2) and the merge bar with its landing audit (tasks 3 and 4). The playbooks write the PR body format and name the
scripts (task 5). No existing script changes behaviour.

## ▶ Resume here (2026-12-07)

- **Goal.** The merge path in the kit (#335) with a PR-body check at the bar (#400), so any session or project merges a
  task PR the same way.
- **How.** Story branch `story/merge-bar/integration`, worktree under the session's run folder. Every task is delivered by
  hand on `story/merge-bar/task-<n>` (guarded paths), built on deep; the session merges each task PR into the story branch
  at the bar, through today's script for tasks 1 to 3 and through the kit's bar from task 4 on; the maintainer merges
  the story PR to `main`.
- **Shell.** Only task 1 edits shell (section 33b, three lines in `tests/sections/track.sh`): the session makes that edit,
  never a headless builder.
- **Gates.** Every task: `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured). One section first:
  `SELFTEST_ONLY=33b sh tests/selftest.sh`.

- [ ] 1 The PR-body check: five parts (none empty), placeholders and evidence on the base; verdict, blockers and the
  reviewer's gates line in the Review scope; four real bodies as fixtures, scrubbed; G3 section 33b and its Python test
  file, red first (#400). Trust; deep adversarial review; the session merges into the story branch — [REQ-V170-01]
  [REQ-V170-02] [REQ-V170-03] [REQ-V170-04] [REQ-V170-05] [REQ-V170-13]
- [ ] 2 The filler: review, gates line and gate commit at the head before any write, rebuild between markers, REST write;
  cases in 33b, red first (#335, #405). Trust; deep adversarial review; the session merges into the story branch · after:
  1 — [REQ-V170-06] [REQ-V170-07] [REQ-V170-13]
- [ ] 3 The merge bar: open non-draft PRs only, default branch refused, provenance and the check bound to one head, REST
  merge on that sha, exit 3 after any merge that is not clean, stacked PRs retargeted, branch cleanup after the worktree
  and contains checks; cases in 33b, red first (#335). Trust; deep adversarial review; the session merges into the story branch · after: 2 — [REQ-V170-08]
  [REQ-V170-09] [REQ-V170-13]
- [ ] 4 The landing audit, alone and after each merge (exit 3); cases in 33b, red first; merged through the kit's bar
  (#335). Trust; deep adversarial review; the kit's bar merges it into the story branch · after: 3 — [REQ-V170-10]
  [REQ-V170-13]
- [ ] 5 The docs: the scripts named where the kit says "until the kit ships it", the summary-first body, Evidence, the
  fill markers, the `VERDICT:` and gates lines, the draft check and exit 3 in the PR playbooks, branch cleanup in
  `parallel.md`; the two doc cases in 33b; G4 (#379, #335). Trust (`parallel.md`); deep adversarial review; the kit's bar
  merges it · after: 2, 3, 4 — [REQ-V170-11] [REQ-V170-13]
- [ ] 6 The proof: a fresh clone merges a sandbox test PR through the kit's filler and bar after one refusal, and a
  stacked PR is retargeted, recorded as the story PR's Evidence; the recipe in `tests/live/github/README.md`; G4 (#335).
  Trust tier; deep review; the kit's bar merges it · after: 4, 5 — [REQ-V170-12] [REQ-V170-13]
- [ ] 7 The final story PR to `main`, summary first and checked by the kit's own `pr_body.py check`; the maintainer merges
  it. Then, by hand: retire the out-of-repo merge script and filler, point #76 at the kit command, comment on #389, #330 and
  #339, and record the landing audit on #335 at the next three landings (#335, #400) · after: 1, 2, 3, 4, 5, 6 —
  [REQ-V170-12] [REQ-V170-13]
