# v100 Memory in the tracker and self-improvement — Tasks

Deploy impact: none for installed projects (`memory` defaults to null). In specter, the pre-push hook makes a network
call through `gh` and refuses a push while #76 is stale (task 6).

## ▶ Resume here (2026-11-29)

- **Goal.** The tracker becomes the memory, in specter and in every repo using the kit, so "continue" in a fresh
  session finds the right next step. Repeated findings become proposed checks. Issue #100. Pinned plan issue: #76.
- **Branch.** `spec/v100-memory` (worktree `specter-wt-100`). Spec only, not pushed.
- **Now.** Spec written, Status `Proposed`.
- **Next.** Task 1: the maintainer approves the spec and answers O1 to O6 in design.md. Nothing below starts before.
- **Open.** O1 to O6 (design.md, Open questions).
- **Gates.** `sh tests/gates.sh --docker` (G1 to G4, G6). Per task: `SELFTEST_ONLY=29 sh tests/selftest.sh` first.
  Spec only: `python3 kit/scripts/spec_lint.py --specs .specs && python3 kit/scripts/spec_lint.py --specs .specs --cites`.

- [ ] 1 DECISION: the maintainer approves or amends the spec and answers O1 to O6. The answers go into design.md as a
  dated Decisions table, the losing options are deleted, and Status becomes `In progress`. This is also the approval
  for task 6's rule change in principle; task 6 still needs its own OK on the diff — [REQ-V100-01] [REQ-V100-02] [REQ-V100-03] [REQ-V100-04] [REQ-V100-05] [REQ-V100-06] [REQ-V100-07] [REQ-V100-08] [REQ-V100-09] [REQ-V100-10] [REQ-V100-11]
- [ ] 2 `kit/scripts/resume_check.py`, red first: selftest section 29 fixture rows fail before the script exists, then
  the script makes them pass; trust tier, deep review — [REQ-V100-05] [REQ-V100-03] [REQ-V100-11]
- [ ] 3 `kit/playbooks/memory.md`: Start, During, End, the body template, No tracker, Platforms (GitHub, Gitea, keychain
  recipe), Trusted text; section 29 rows for its headings and the no-token-argument grep, red first; the `memory` key
  line in `kit/docs/upgrading.md` — [REQ-V100-01] [REQ-V100-02] [REQ-V100-03] [REQ-V100-11]
- [ ] 4 Setup Q13, GO's Memory row, `next-task.md` step 0 and the tasks template's Resume line point to memory.md —
  [REQ-V100-04]
- [ ] 5 memory.md's Learn section, and one close-out line in `sync.md` that runs it; section 29's heading row gains
  Learn, red first — [REQ-V100-09]
- [ ] 6 HUMAN-REQUIRED (rule change: the gate machinery and AGENTS.md; the maintainer approves this diff): specter's
  pre-push hook runs the live check before the gates; AGENTS.md's "continue" paragraph runs it at session start;
  `.specs/spec-kit.json` sets `memory` to GitHub and #76; #76's body is rewritten from the template with `Main at:`.
  Probe by hand: a push with #76 current passes, a push after a merge and before the rewrite refuses, and the probe is
  logged on #100 — [REQ-V100-06]
- [ ] 7 v090 spec edits: the R3 row names specter first, the out-of-scope line is amended, and task 5's line cites the
  memory constraints — [REQ-V100-08] [REQ-V100-10]
- [ ] 8 Resume eval: `docs/evals/resume-eval.md`, then scenario A twice and B once, with the true next step sealed
  outside the repo before each run; the report goes in `docs/evals/`; spends tokens, so the maintainer OKs it first —
  [REQ-V100-07]
- [ ] 9 First Learn run on specter: PRs merged since v0.12.0 and `lessons.md`; `learn:` proposal issues with two or
  more evidence links each; no file edited; the maintainer approves or closes each — [REQ-V100-09]
- [ ] 10 Gitea probe, by the maintainer: run memory.md's `tea` and REST recipes read-only against a work tracker on
  Gitea, with the token from the keychain; record which steps worked on #100, with no host name; fix the recipes in
  memory.md — [REQ-V100-02]
- [ ] 11 Close-out: CHANGELOG, `README.md` and `docs/reference.md` name memory.md, G1 to G4 and G6 green (capture each
  rc), gate-review, PR with the Behaviour, Where to look, Gates and Review blocks and the Deploy impact line; rewrite
  #76 — [REQ-V100-01] [REQ-V100-02] [REQ-V100-03] [REQ-V100-04] [REQ-V100-05] [REQ-V100-06] [REQ-V100-07] [REQ-V100-08] [REQ-V100-09] [REQ-V100-10] [REQ-V100-11]

## Lanes

Lanes run in parallel after task 1. Tasks inside a lane run in order, one merged before the next starts.

| Lane | Files | Tasks, in order |
|---|---|---|
| A check | `kit/scripts/resume_check.py`; section 29 fixture rows | 2 |
| B playbook | `kit/playbooks/memory.md`, `setup.md`, `next-task.md`, `sync.md`, `GO.md`, tasks template, `upgrading.md`; section 29 heading rows | 3 → 4 → 5 |
| C v090 | `.specs/features/v090-orchestrator/` | 7 |
| D probe | none (tracker only, then a memory.md fix after lane B) | 10, after 3 |

Then, in order: 6 (after 2 and 3), 8 (after 6), 9 (after 5), 11 last. Lanes A and B both add rows to section 29 in
separate blocks, so a rebase is a textual merge.
