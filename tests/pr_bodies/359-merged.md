## 1. What it does and for whom

**In one line:** the factory's company structure is now written into the kit and checked by a gate, so every agent and every human follows the same roles, decision ladder and merge rules.

**For you (maintainer):** you are touched at three points only: the goal, real trade-offs the board can't settle, and one final merge per story (this PR is the first). **For any project that installs the kit:** the same roles, playbooks and checks arrive with `install.sh`.

| | Before (main today) | After this PR |
|---|---|---|
| **Roles** | 3 kit roles (planner, generator, reviewer); 3 different name sets across kit, board and retro | 10 roles with a card each, a charter and an org chart (`kit/roles/`, `kit/CHARTER.md`, `kit/docs/org-chart.html`); one name set, old names accepted as aliases for one release |
| **Who decides** | every problem stops the line for you | written ladder: station manager → board → you, with ≤3 proposals (design §2). The code still halts to you until #369; the session fills the empty seats by their playbooks |
| **Merging** | you merge every PR | task PRs merge into a story branch at the bar (gates + clean review at the head + provenance, by script); you merge one story PR |
| **Processes** | goal, retro and rule-to-gate lived in memory | 7 new playbooks: goal, organize, escalate, final PR, retro, rule-to-gate, gate inspection; the 6 old ones owned and aligned |
| **Cheap labour** | builder on Sonnet; stuck task → you | builder on Haiku (light), deep fix round, then the Build manager; trust-layer work by hand on deep (decision A) |
| **Drift** | nothing failed when names or rules drifted | G4 runs `org_check.py`: missing card or section, unowned playbook, retired name, runner on the wrong tier → red |
| **Installer** | installs `generator`/`reviewer` agents | installs `builder`/`inspector`; retires the old ones only when unedited, keeps and warns otherwise |

**See it in action after the merge:** R3 run 2 (#329) is the first production run under these roles (builder on Haiku, the session in the empty seats, every step-in logged). Today you can run `python3 kit/scripts/org_check.py --root .` (prints `org: ok (10 roles, 13 playbooks)`) and open `kit/docs/org-chart.html`.

**Not in this PR:** the seats in code (routing by rung, the organizer, the on-demand board, integration-branch publishing, the inspector split, gate inspection) are the next stories under #343.

## 2. Goal and end state

Goal (#343): write the approved operating model into the kit, make every existing statement agree with it, and stop the factory drifting from it.

- **Roster, cards, charter and org chart in `kit/`** ([REQ-V150-01]): `kit/roles/README.md`, ten cards, `kit/CHARTER.md`, `kit/docs/org-chart.html` (#358). Evidence: `org_check.py` prints `org: ok (10 roles, 13 playbooks)` at the head.
- **Drift fails a gate** ([REQ-V150-02]): `org_check.py` (#357) runs in G4 against both config examples (#377). Evidence: G3 section 37 (one fixture per finding) and G4 green at the head.
- **Every playbook has an owner and matches design §3** ([REQ-V150-03]): #363, #364, #365, #375.
- **The orchestrator speaks the roster** ([REQ-V150-04]): runner keys `builder`/`inspector`, with the old keys kept as aliases (they warn; setting both exits 2), a card fallback read at the base sha, board names, and the builder on Haiku after a live probe (#362, probe on #349).
- **The installer ships it safely** ([REQ-V150-05]): it installs the new cards and agents and retires the old ones only when unedited (#373, G3 15g).
- **Every escalation names its rung** ([REQ-V150-06]): #360 and #367. Evidence: G6 o21, o7, o9.
- **No contradiction left** ([REQ-V150-07], [REQ-V150-08]): rule texts and prose (#374), pictures (#366), and the inventory rows resolved or marked "today the code still … (#issue)".
- **Behaviour otherwise unchanged** ([REQ-V150-11]): every gate green at each task head and at this head. Existing cases were edited only where a task names them.

## 3. What changed, wave by wave

- **Wave 1:** the roster, cards, charter and org chart (#358).
- **Wave 2:**
  - kit and checks: `org_check.py` (#357), the playbooks for the line (#363), the learning playbooks plus ledger and board brief (#364), the existing playbooks (#365);
  - orchestrator: a rung per escalation kind (#360), the runner renames (#362);
  - docs: the pictures (#366);
  - fix: the fallback brief keeps the rung (#367).
- **Wave 3:**
  - the installer (#373);
  - rules and prose (#374);
  - the review sweep (#375);
  - `org_check` in G4 plus the AGENTS.md row (#377);
  - fixes from the final review (#378);
  - your `/writing-for-agents` pass over the cards, sub-agents, SKILL.md and the pass-list prompt (task 12, #380).

## 4. Decisions taken along the way

- **The design and its five rule changes, approved 2026-12-04:** `docs/superpowers/specs/2026-12-04-factory-operating-model-design.md` ("Decided by the maintainer", "For the maintainer: rule changes").
- **Trust-layer sign-off, decision A:** same file, "Trust-layer sign-off (decided: A)".
- **Escalation thresholds:**
  - manager alone: inside the approved design and reversible;
  - Board: a design change, over budget, or the trust layer;
  - you: a split board, a goal change, or the reserved list.
  - See design §2 and `kit/roles/README.md`.
- **Merge model:** task PRs merge into `story/operating-model/integration` at the bar via the merge-at-bar script, and you merge this PR with a merge commit (#343).
- **Builder on Haiku:** decided after a live probe (#349).
- **Kit files carry no specter issue numbers:** where code lags, they say "today the orchestrator still …"; repo docs cite the next-story issue.
- **The orchestrator code advisories wait for a follow-up after this PR:** they sit in guarded paths, and the docs advisories went into #375 instead (#361).
- **The next stories are filed as sub-issues of #343:** #335, #368, #369, #370, #330, #331, #371, #339, #372, and #376 (found in review). `track.py --audit` reports 0 mismatches across 234 issues.
- **All 13 tasks are ticked, and the feature's Status is Done** (#380).

## 5. Where to look

1. **Trust layer (planned, built by hand on deep): `orchestrator/escalation.py`** (#360, #367).
   - Every kind now names a rung, and the brief prints it, the fallback path included.
   - The rung is only recorded: nothing routes on it yet (#369).
   - `tripwire` and `guarded-task` stay at maintainer.
2. **Trust layer (planned, by hand): the runner renames** (#362) in `specter_run.py`, `dispatch.py`, `review.py`, `passlist.py`, `assemble.py` and the board files.
   - Every check survives: the card is read at the base sha, and the model-differ rule and the tier halt still apply.
   - The old keys are aliases for one release.
   - One quiet tightening: `assemble.py:98`'s `implementer:` line now names the round's real runner. A round-2 PR therefore names the planner (Opus), which with an Opus inspector bars Human `none`. That is more truthful, but no case pins it.
   - `kit/scripts/provenance.py` changes only in a comment (#374).
3. **The rule texts you approved** (#374, #364). Check that the wording matches:
   - `kit/templates/steering/autonomy.md:35-36`: the Guardrails row is scoped to the default branch. The approval row now reads "Every PR **into the default branch** needs an approval". That follows from rule 1 and decision A but is not one of the five texts you listed, so please confirm it.
   - `.specs/steering/autonomy.md:13`: `Human: required` is evaluated on this PR.
   - `spec-rules.md` §4 now points at the decision-rights table, and ledger rule 6 says who merges at each level.
   - One tension, carried over from the approved design: the decision-rights row "Tightening a gate: the Board" sits beside note 5, which reserves "changes to rules and gates" to you. Either way a gate change reaches main only through your merge.
4. **`kit/scripts/install.py`** (#373). This code writes into users' projects. The deep review caught a second upgrade deleting an edited card; it was fixed test-first (15g).
5. **`tests/gates.sh` and the AGENTS.md G4 row** (#377). Both are on your reserved list. G4 now runs `org_check`, which is rule change 3, and it was proven to go red on a broken card, a model outside its tier, and a malformed config.
6. **Your writing pass (#380) settles two rule wordings:** roster note 5 says the Board may tighten a gate, but it still reaches main only in your merge. Note 4 says that until the kit ships merge-at-bar, a task PR merges only through a local copy you installed, or by your hand.

## 6. Risks and known limits

- shortcut: the seats exist on paper, not in code. Every halt still stops for you, and the session fills the seats by their playbooks. Upgrade when #369 and #331 land.
- shortcut: the Inspector runs on Opus for every task. Upgrade when #370 lands.
- shortcut: merge-at-bar is a local script, not in the kit; README note 4 is the interim. Upgrade when #335 lands.
- shortcut: the old runner keys and card names are accepted as aliases for one release. Remove them in the release after this one.
- shortcut: `install.py` sits at its 675-line pin, and the compaction left dense lines. #203 splits `install()`.
- shortcut: line citations in dated review reports (`docs/reviews/`) were not re-pointed. They are history.
- shortcut: `org_check` does not scan `docs/overview/`, `docs/img/`, `docs/ui/` or `docs/design/factory-v2/`, so a retired name could come back in the pictures (they are clean today). Fix: add the globs (#361).
- `docs/img/factory-line.svg` labels Build "Sonnet". That is the measured E2 run, as its caption says; the shipped configs run Haiku.
- The deck's HTML and PDF get rebuilt at the next release, as the release rule says.
- The remaining advisories and nits (orchestrator code nits, installer ownership warning, `.DS_Store` in host G4, the none-tier squash #376) are post-story follow-ups on #361.

## 7. Gates and review

### Gates
- G1 Shell syntax of every shell file, and hygiene: pass (G1 rc=0)
- G2 Example specs lint and citations: pass (G2 rc=0)
- G3 Selftest: pass (G3 rc=0)
- G4 Specter's own specs and README: pass (G4 rc=0)
- G6 Orchestrator selftest: pass (G6 rc=0)
- commit: 62c3b53
- verdict: ready (5 passed)

### Review
Final whole-story review, deep and adversarial (planner, Opus) at tree `66e3f55`: **CLEAN**, no blockers. Summary: no line anywhere lets an agent approve or merge into `main` or lets an agent (not a script) merge a task PR; tripwire and `guarded-task` are hard stops to you everywhere; decision A reads the same everywhere; the trust-layer code keeps every check; install/upgrade/uninstall lose no data. Its four must-fix-before-merge items are fixed in #378: scoped review clean at f8c3cec, merged at the bar. Your writing pass (#380, trust tier) got its own deep adversarial review. Round 1 found 2 blockers: the Board's bar forbade its own tightening, and SKILL.md handed a next-task session the Build manager's card. Both were fixed, and round 2 was clean at d62b5d2.
Earlier reviews: the whole story at tree `66e3f55` (story commit 8f7d055); #378 at f8c3cec; #380 at d62b5d2. At the head, a fresh-context check (reviewer, Sonnet) confirmed that 62c3b53 holds exactly that reviewed content: 8f7d055 plus #378 and #380 and their two merge commits. Nothing in it is unreviewed, and main is an ancestor: **CLEAN**.
- reviewed at: 62c3b5384b0bcc0a0347e3f66234760e8ed40dc7

### Evidence
- Each task PR carries its own Gates, Review and Evidence blocks. The final review checks the whole diff once.

## 8. Cost and wall time

- Wall time: design approved at 08:11 UTC 2026-12-04; last task PR (#380) merged at 11:13 UTC.
- Cost: hand-run sessions are not metered per story. The work took 33 agent dispatches: builders on Sonnet (the session's pinned worker, not the shipped Haiku config), reviewers on Opus for deep and trust-layer work, Sonnet for scoped checks, and once on Haiku.


🤖 Generated with [Claude Code](https://claude.com/claude-code)



