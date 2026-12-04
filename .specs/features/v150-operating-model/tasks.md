# v150 Operating model in the kit — Tasks

Deploy impact: kit and specter-run.
- **Installed into projects:**
  - ten role cards, `CHARTER.md` and seven new playbooks (tasks 1, 3, 4)
  - the sub-agents `builder` and `inspector`, which replace `generator` and `reviewer`; an upgrade removes the old ones
    only if they are unedited (task 7)
  - the kit script `org_check.py` (task 2)
- **specter-run:**
  - runner keys `builder` and `inspector`, with the old keys accepted as aliases for one release, and the builder on
    Haiku (task 6)
  - a rung line in every escalation brief (task 8)
- **Rule texts change** as approved by the maintainer on 2026-12-04 (task 9).

## ▶ Resume here (2026-12-04)

- **Goal.** Write the approved operating model (#343) into the kit, and make every existing statement consistent with
  it, so the factory cannot drift from the agreed setup.
- **How.**
  - Each task runs as a PR from `story/operating-model/task-<n>` into `story/operating-model/integration`, merged at the
    bar with `~/.specter-run/merge-at-bar.sh`. The final PR to `main` is the maintainer's (task 13).
  - Tasks 6 and 8 are guarded paths, delivered by hand. Tasks 2, 6, 7 and 8 get a deep review.
  - Up to three builders at a time on disjoint files. Task 1 goes first.
- **Decisions.** The design and its calls, the rule changes, and trust-layer sign-off A: approved by the maintainer,
  2026-12-04 (#343).
- **Gates.**
  - Every task: `sh tests/gates.sh --docker` (G1 to G4 and G6, each rc captured), with Colima started for the run and
    stopped after.
  - Builders run one section on the host first: `SELFTEST_ONLY=<id> sh tests/selftest.sh` or
    `ORCH_SELFTEST_ONLY=<id> sh orchestrator/selftest.sh`.

- [ ] 1 Write the roster (with the Aliases and decision-rights tables), the ten role cards, the charter and the org chart
  page into the kit (#344) — [REQ-V150-01] [REQ-V150-11]
- [ ] 2 Add `kit/scripts/org_check.py`, test first in a new G3 section `org`, one fixture per finding (#345). Kit; deep
  review · after: 1 — [REQ-V150-02] [REQ-V150-11]
- [ ] 3 Write the playbooks `goal`, `organize`, `escalate` and `final-pr` (#346) · after: 1 — [REQ-V150-03] [REQ-V150-11]
- [ ] 4 Write the playbooks `retro`, `rule-to-gate` and `gate-inspection`; fold the board brief; update the ledger's
  cycle, rules 3, 5 and 6 and line 135 (#347) · after: 1 — [REQ-V150-03] [REQ-V150-07] [REQ-V150-11]
- [ ] 5 Update the six existing playbooks: owners, names, the integration branch, two-level evidence in `sync.md`
  (#348) · after: 1 — [REQ-V150-03] [REQ-V150-07] [REQ-V150-11]
- [ ] 6 Rename the runners to `builder` and `inspector` in the orchestrator, with aliases, the card fallback, the board
  names, and the builder on Haiku after a live probe; test first in G6 config, o4 and board (#349). Guarded; by hand;
  deep review · after: 1 — [REQ-V150-04] [REQ-V150-11]
- [ ] 7 Install the new cards, charter and sub-agents; retire `generator` and `reviewer` safely on upgrade; test first
  in G3 install, upgrade and uninstall (#350). Kit; deep review · after: 1, 6 — [REQ-V150-05] [REQ-V150-11]
- [ ] 8 Give every escalation kind a rung and print it in the brief; test first in G6 o7 and a new KINDS case (#351).
  Guarded; by hand; deep review · after: 1 — [REQ-V150-06] [REQ-V150-11]
- [ ] 9 Make every inventory statement in the kit docs, the steering, the root docs, `orchestrator/README.md` and the
  v090 spec consistent; write the approved rule texts (#352) · after: 3, 4, 5 — [REQ-V150-07] [REQ-V150-11]
- [ ] 10 Update the pictures and the deck source to the roster and tiers; regenerate `factory-line.svg` (#353) · after:
  1 — [REQ-V150-08] [REQ-V150-11]
- [ ] 11 Wire `org_check.py` into G4 with both configs and update the AGENTS.md G4 row (#354) · after: 2, 6, 7, 9, 10 —
  [REQ-V150-02] [REQ-V150-11]
- [ ] 12 The maintainer's `/writing-for-agents` pass over the cards, the sub-agents, the prompts, `SKILL.md` and
  AGENTS.md (#355) · after: 11 — [REQ-V150-09] [REQ-V150-11]
- [ ] 13 Open the final story PR to `main` to `final-pr.md`, and file the next stories as sub-issues of #343 (#356) ·
  after: 12 — [REQ-V150-10] [REQ-V150-11]
