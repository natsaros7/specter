# v100 Memory in the tracker and self-improvement — Tasks

Deploy impact: installed projects see one change without opting in: the `gates.py` summary skips a flagged last line
(task 3). Memory stays off until `memory` is set. In specter, the pre-push hook makes `gh` calls and prints warnings;
it never blocks (task 8).

## ▶ Resume here (2026-11-29)

- **Goal.** The tracker becomes the memory, in specter and in every repo using the kit, so "continue" in a fresh
  session finds the right next step. Tracker text and tool output pass an injection tripwire. Repeated findings become
  proposed checks. Issues #100 and #107. Pinned plan issue: #76.
- **Branch.** `spec/v100-memory` (worktree `specter-wt-100`). Spec only, not pushed.
- **Now.** Task 3: `gates.py` summary skips flagged lines. Task 2 done, review round 1 fixed: `kit/scripts/scan_text.py` and selftest section 29 (branch `feat/scan-text`, not pushed). Status `In progress`.
- **Next.** Task 4 onwards. Tasks 6 and 8 still need their own OK on the diff.
- **Open.** None; O1 to O6 are decided (design.md, Decisions).
- **Gates.** `sh tests/gates.sh --docker` (G1 to G4, G6). Per task: `SELFTEST_ONLY=<29…29f> sh tests/selftest.sh`
  first. Spec only: `python3 kit/scripts/spec_lint.py --specs .specs && python3 kit/scripts/spec_lint.py --specs .specs --cites`.

- [x] 1 DECISION (approved in chat 2026-11-29): the maintainer approves or amends the spec, confirms S1 to S6 and answers O1 to O6. The answers go
  into design.md as a dated Decisions table, the losing options are deleted, every "per decision Ox" in
  requirements.md is replaced by the answer, and Status becomes `In progress`. Tasks 6 and 8 still need their own OK
  on the diff — [REQ-V100-01] [REQ-V100-02] [REQ-V100-03] [REQ-V100-04] [REQ-V100-05] [REQ-V100-06] [REQ-V100-07] [REQ-V100-08] [REQ-V100-09] [REQ-V100-10] [REQ-V100-11] [REQ-V100-12]
- [x] 2 `kit/scripts/scan_text.py`, red first: section 29 fixtures per class fail before the script exists, then pass;
  the tripwire `shortcut:` line in its docstring; trust tier, deep review — [REQ-V100-12] [REQ-V100-11]
- [ ] 3 `gates.py` summary skips lines the scanner flags (#75 finding 1), red first in section 29b; the upgrading
  line — [REQ-V100-12]
- [ ] 4 `kit/scripts/memory_read.py`, red first in section 29c: trust (`author_association`, `--writers`,
  `trusted_bots`), scanning, freshness, in flight, `--refs`, exit codes — [REQ-V100-05] [REQ-V100-03] [REQ-V100-12] [REQ-V100-02]
- [ ] 5 `kit/playbooks/memory.md`: Start, During, End (lead only), the body template, No tracker, Platforms (GitHub;
  Gitea REST with the keychain recipe), Trusted text (with the tripwire note), Hook (the copyable lines), Learn; the
  `memory` key line in `kit/docs/upgrading.md`; section 29d, red first — [REQ-V100-01] [REQ-V100-02] [REQ-V100-03] [REQ-V100-09] [REQ-V100-11]
- [ ] 6 RULE CHANGE (the maintainer reviews the diff): setup Q13, GO's Memory row, `next-task.md` step 0, the tasks
  template's Resume line and its no-tracker sections, `parallel.md` step 5 pointing at `claim:`, and `sync.md`'s
  close-out line that runs Learn; section 29e greps, red first — [REQ-V100-04] [REQ-V100-01] [REQ-V100-09]
- [ ] 7 `kit/hooks/resume-warn.sh` with `resume_warn`, red first in section 29f with stub `gh` and `git` on PATH: no gh
  warns, the skip env skips, stale warns, fresh is quiet, the temp dir is removed, rc is always 0 — [REQ-V100-06]
- [ ] 8 HUMAN-REQUIRED (rule change: the gate machinery and AGENTS.md; the maintainer approves this diff):
  `.githooks/pre-push` sources and calls `resume_warn` before the gates; AGENTS.md's "continue" paragraph runs the
  reader; `.specs/spec-kit.json` sets `memory` for #76; #76's body is rewritten from the template with `Main at:`; the
  session-end rule per O1. Probe the live case by hand and log it on #100 — [REQ-V100-06]
- [ ] 9 Orchestrator (containment code, the maintainer merges): scan each agent report before parsing and the PR text
  before writing `pr.md`, handled per O6; G6 fixtures red first (a fake report with a tag character, a gate output with
  the jqwik line), nothing pushed — [REQ-V100-12]
- [ ] 10 v090 spec edits: the R3 row and the out-of-scope line per O5, and task 8's line citing the memory constraints by name
  — [REQ-V100-08] [REQ-V100-10]
- [ ] 11 Resume eval per O2: the protocol, then scenario A twice and B once, with the true next step sealed outside the
  repo before each run; the report goes in `docs/evals/`; spends tokens, so the maintainer OKs it first —
  [REQ-V100-07]
- [ ] 12 First Learn run on specter: PRs merged since v0.12.0 and `lessons.md`, read through the reader; proposals per
  O4 with two or more evidence links each; no rule changed; the maintainer approves or closes each — [REQ-V100-09]
- [ ] 13 Gitea probe, by the maintainer: run memory.md's REST recipes read-only against a work tracker on Gitea, token
  from the keychain. Include `…/collaborators/{user}/permission` for a member who has access only through a team.
  Record on #100 which steps worked, with no host name, and fix the recipes — [REQ-V100-02] [REQ-V100-03]
- [ ] 14 Close-out: CHANGELOG, `README.md` and `docs/reference.md` name the new playbook and scripts, G1 to G4 and G6
  green (capture each rc), gate-review, PR with the Behaviour, Where to look, Gates and Review blocks and the Deploy
  impact line; tick #75 finding 1, close #107, rewrite #76 — [REQ-V100-01] [REQ-V100-02] [REQ-V100-03] [REQ-V100-04] [REQ-V100-05] [REQ-V100-06] [REQ-V100-07] [REQ-V100-08] [REQ-V100-09] [REQ-V100-10] [REQ-V100-11] [REQ-V100-12]

## Lanes

Lanes run in parallel after task 1. Tasks inside a lane run in order, one merged before the next starts. Each task
owns its own selftest section id, so no two lanes add rows under one id.

| Lane | Files | Tasks, in order |
|---|---|---|
| A scanner and reader | `scan_text.py`, `memory_read.py`, `kit/hooks/resume-warn.sh`; sections 29, 29c, 29f | 2 → 4 → 7 |
| B gates summary | `gates.py`; section 29b | 3, after 2 |
| C playbook | `memory.md`, `upgrading.md`; section 29d, then the rule-change files; section 29e | 5 → 6 |
| D orchestrator | `orchestrator/task.py`, `orchestrator/selftest.sh` | 9, after 2 |
| E v090 | `.specs/features/v090-orchestrator/` | 10 |
| F probe | none (tracker only, then a memory.md fix) | 13, after 5 |

Then, in order: 8 (after 4, 5 and 7), 11 (after 8), 12 (after 4 and 6), and 14 last.
