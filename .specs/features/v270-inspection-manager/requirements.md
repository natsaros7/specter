# v270 Inspection manager: review depth by risk, re-reviews scoped to the fix, one follow-up per story — Requirements

Status: Approved 2026-12-17 (Q1 c, Q2 b and Q3 a by the controller on the maintainer's delegation, #76; see design.md Decisions)
Tracker: #650 (v270 inspection manager), seat 2 of #597 (fill the org chart's seats); part of #343, milestone 0.15.0.
Related, not folded in: #251 (every finding becomes a lesson), #337 (recurring review classes become checks, 1.0).
Branch `spec/v270-inspection-manager`; story branch `story/inspection-manager/integration`. Size M: one kit script with
three modes, two changes to the factory's review station, one story-end step, the seat's docs, a proof on this story's own
task PRs and the story PR. Tasks 3 and 4 touch `orchestrator/*` (guarded): delivered by hand. Builds on v260 (#599, story
PR #648): it must be on `main` before the story branch is cut, because task 4 adds a step to v260's story end.

## Why

The seat answers routed halts only (`orchestrator/route.py#consult`, v180: `review` and `review-shape` halts reach it
through `orchestrator/escalation.py`). Everything else on its card is done by the session, by hand, on every story:

- **Choosing the review depth.** For a guarded-path fix (PR #649, `orchestrator/organize.py`) the session picked a deep
  reviewer and wrote an adversarial brief from memory: confirm the root cause from the code path, sweep sibling call
  sites, delete the fix line and show the new test go red, check the fakes keep the real contract. Nothing prints that
  brief, and nothing stops a trust-layer PR from being reviewed on standard. In factory runs the depth is checked but not
  picked: a deep label with a standard inspector configured halts the task as `decision` (`orchestrator/review.py#tier`).
- **Briefing a re-review after a fix wave.** Re-reviews are common: 35 of 71 PRs needed two or more rounds in the retro 4
  count (docs/retro/ledger.md, "Review rounds"). Each round reads the whole patch again
  (`orchestrator/review.py#review` writes `base..head` every round), and the session carries the open advisories forward by
  hand ("Carried from 5366a78, still open, all advisory" in #642; "Review round 2" lines in #643 and #644).
- **Filling the gates line.** The review runs while the gates run. #649's posted review says `rc PENDING`; the PR body
  says `rc 0`: a hand edit before `pr_body.py fill` accepts the file (`kit/scripts/pr_body.py#fill_body`).
- **Sorting blockers from notes.** Hand reviews write `### Blockers` and `### Notes`. The notes mix what the reviewer
  checked ("Root cause confirmed") with open items worth filing ("No test catches dropping the dash"). The session reads
  every note of every round to pick the open ones.
- **Filing the story's follow-up issue.** #638 (v255, 29 items from 7 task PRs and the story PR) and #647 (v260, 15 items) were written by
  hand from the task PRs' review notes and the requirements' Out of scope. Factory runs instead file one issue per task
  PR (`orchestrator/publish.py#follow_up`): N issues per story, none holding the story's Out of scope.

What already exists and stays: the risk label (`kit/scripts/tiers.py`, run from a trusted copy at the base; a file no row
matches, or a guarded one, takes the last row, deep); the verdict table and its parser (`orchestrator/review.py#parse_review`,
fail closed on an incomplete blocker since 7190802); only complete blockers go back to the builder (`review.py`
`self.feedback`); the bar (`kit/scripts/merge_bar.py`, `kit/scripts/provenance.py`, `pr_body.py check`); routed halts.

## User story

As the maintainer, I want the inspection manager to pick each review's depth from the risk label, scope every re-review to
the fix, and gather the story's open advisories into one follow-up issue, so that a trust-layer change is always reviewed
deep and adversarially, a fix round costs a review of the fix, and I read one follow-up per story that nobody wrote by hand.

## Requirements

Terms: **the label** is the `### Risk tier` output of `tiers.py` for the change's range, run from a trusted copy of the kit
at the base; its `reviewer:` is `standard` or `deep`. **Deep** means the label's reviewer is `deep`; a deep review is also
adversarial. **The fix diff** is `<last reviewed head>..<head>`. **An advisory** is a verdict-table row of severity
`advisory`, or a list item under a `### Advisories` heading of a review; a **note** is anything under `### Notes`.
**The tool** is the new kit script `kit/scripts/inspection.py`.

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V270-01] | **The tool picks the depth from the label.** `inspection.py brief --specs DIR --range BASE...HEAD --feature F --out DIR`, run from a trusted copy of the kit at the base, SHALL label the range with the same code `tiers.py` runs (imported from its own folder) and print `depth: deep, adversarial` or `depth: standard`, then `- why: <tier> (<up to 5 files that set it>)`. It SHALL write `review.patch` (`BASE..HEAD`, `--no-renames --no-ext-diff --no-textconv --text --no-color`; `--text` amended 2026-12-27 at the build: a `-diff` attribute in the change hid its own code) and `brief.md`: the Inspector prompt of `kit/docs/review-loop.md` filled with the patch, the feature and the base, and on deep one line sending the reviewer to the card's "On deep: adversarial" section. A range `tiers.py` refuses exits 2 with its message. | `tests/inspection_test.py` (run by G3 section 33d): a range touching only `docs/x.md` prints `depth: standard`; `kit/scripts/x.py` prints `depth: deep, adversarial` and `brief.md` names the section; an unmatched `orchestrator/x.py` prints deep; a tag as the range end exits 2. |
| [REQ-V270-02] | **A re-review reads the fix, not the whole change again** (design.md Q2). `brief --since PREV --prev FILE` SHALL refuse (exit 1, one line, nothing written) when PREV is not an ancestor of HEAD or FILE's `- reviewed at:` is not PREV. Otherwise it SHALL also write `fix.patch` (`PREV..HEAD`) and give `brief.md` a scope part: the previous review's open blockers quoted (table rows and BLOCKER items, read with `pr_body.py`'s own reader), its advisories listed as already recorded, and the ask: say of each blocker `closed` with evidence or `open`; review the fix diff for new defects; read `review.patch` as context; a new blocker outside the fix diff stays a blocker and its Fix cell says `(outside the fix)`. | `tests/inspection_test.py`: a previous review with one blocker row and one advisory gives a brief quoting the row, listing the advisory and naming `fix.patch`, whose diff holds only the fix commit; PREV not an ancestor exits 1; a `- reviewed at:` of another sha exits 1; no `--since` gives no scope part. |
| [REQ-V270-03] | **The gates line fills itself.** `inspection.py gates-line --review FILE --gates FILE` SHALL rewrite the review's one `- gates at <sha>: rc <PENDING or n> (run by <who>)` line to `rc 0` when the gate file's last `### Gates` block says `- verdict: ready`, else `rc 1`, keeping `<who>`, when the block's `- commit:` (not `+dirty`) and the line's sha are prefixes of each other; any other case exits 1 and leaves the file as it was. `pr_body.py` is not changed. | `tests/inspection_test.py`: `rc PENDING` and a ready block at the same sha give `rc 0`, and `pr_body.fill_body` accepts the pair; a block at another sha exits 1 with the file byte-identical; a red block gives `rc 1`; no gates line, or two, exit 1. |
| [REQ-V270-04] | **A review says which items are blockers, advisories and notes.** The Inspector card and the review-loop prompt SHALL ask for three parts: blockers (rows of severity `blocker`, or a `### Blockers` heading), advisories (rows of severity `advisory`, or list items under `### Advisories`, each an open item worth filing) and `### Notes` (what was checked, never filed). The tool's reader SHALL return the advisories of a review text and nothing from Notes or Blockers. | `tests/inspection_test.py`: a review with two advisory rows, one `### Advisories` item, three Notes items and `### Blockers` / `None.` gives 3 advisories; a review file in that shape passes `pr_body.py check` with no `names a blocker` finding. |
| [REQ-V270-05] | **The story's follow-up issue is assembled, not written.** `inspection.py follow-up --repo R --integration BRANCH --feature F --requirements FILE [--json]` SHALL read the merged PRs into BRANCH (REST `pulls?state=closed&base=`, every page), take the advisories of each body's fill region (REQ-V270-04 reader), drop repeats (same text after folding whitespace; the first PR keeps it), tag each with its `[#PR]`, group them under `## <PR title> (#PR)` in merge order, and add `## Out of scope (requirements.md)` with that section's bullets. It prints the title and body (`--json`: title, body, count); with nothing to file it prints `follow-up: none` and exits 0. Exit 2 on a gh failure. It files nothing: a session files it with `track.py file`. | `tests/inspection_test.py` with a fake gh: three merged PRs (factory table rows, a hand `### Advisories` list, one with no advisory) and one closed unmerged PR give two PR sections and the Out of scope section; a repeated advisory appears once; nothing to file prints `follow-up: none`; a body over the cap is cut at a line end with the count line (the coverage o16g holds today); a failing gh exits 2. |
| [REQ-V270-06] | **A factory review runs at the label's depth** (design.md Q1). In the review station, a deep label SHALL run the review on `runners.planner`'s model with `runners.inspector`'s command and tools when `runners.inspector` is shallower (amended 2026-12-21, design.md Depth), and the prompt SHALL say `Depth: deep, adversarial` with the card's section named; a standard label runs on `runners.inspector` with `Depth: standard`. The journal gets `review_depth` with the tier and the runner; the Review block's `- reviewer:` names the model that ran. The halt stays only when the chosen runner is still shallower than the label. | `orchestrator/tests/review_depth_test.py`: a deep label with a Sonnet inspector dispatches the inspector's command on the planner's model and the prompt says `Depth: deep, adversarial`; a standard label uses the inspector runner; a deep label with a non-deep planner halts as `decision`; o5 (the controller) checks the dispatch and the `- reviewer:` line. |
| [REQ-V270-07] | **A factory re-review reads the fix** (design.md Q2). In a fix round after a review that left blockers in the same run, the review SHALL get `review-<round>.fix.patch` (the last reviewed head to the head) in its read-only inputs, the previous blocker rows, and the advisories already recorded, with REQ-V270-02's ask. A round after a red gate with no review yet in the run reviews the whole patch, as today. An advisory row whose Severity, Location and Evidence are already in `advisories.md` is not written again. A quoted blocker the re-review neither lists again (its Location or Evidence, backticks aside) nor closes (a `- closed: <Location>` line, backticks aside, the Location on that line) is an unconfirmed advisory row of that review and is quoted to the next one. | `orchestrator/tests/review_depth_test.py` with a fake dispatch: round 0's prompt says it is the first review; round 1's names the fix patch and quotes round 0's blocker; the fix patch holds only the fix commit; a repeated advisory is written once. |
| [REQ-V270-08] | **The factory files one follow-up per story** (design.md Q3). At stage `close`, after the tip is gated and before the fill, the seat SHALL run the orchestrator's own `kit/scripts/inspection.py follow-up --json` as an isolated child with the platform's token, and when there is something to file create one issue labelled `specter:follow-up` (marker key `follow-up story=<f>`) or, when that issue exists, post or edit in place one bot comment on it with the current list (the issue body is never edited: `orchestrator/platform_gh.py#api` refuses it), its text screened as the story PR's is. Section 6 of the story PR gets `- follow-up: <url>` or `- follow-up: none`. A child failure puts one line in section 6 with the command to run, never a hold. Task runs file no follow-up issue: their advisories stay in the task PR's Review table. | `orchestrator/tests/inspection_test.py` (run at o15's head): advisories in two merged task PRs give one issue and the section 6 line; a rerun edits one bot comment on that issue in place, creates no issue and sends no PATCH of the issue; an advisory with a flagged phrase reads withheld in what gh received (the coverage o15's `flag` case holds today); nothing to file creates none and says `none`; a failing child gives the line and no hold. o15 (its main, `big` and `flag` cases), o16c, o16f, o16g and o17b (the controller) check that a task run creates no issue; o15 `big` keeps its PR-body cut. |
| [REQ-V270-09] | **The seat is filled on paper too.** The roster's Seat today, the card's seat line and Inputs and outputs, `kit/docs/review-loop.md` steps 3 and 4, `kit/playbooks/final-pr.md`, the org chart and its generator SHALL say: review depth, scoped re-reviews and the story's follow-up in code and in the tool; routed halts as before. `orchestrator/route.py` is not in the diff. | `sh tests/gates.sh --only G4` exits 0; `grep -c "routed halts only" kit/roles/README.md` prints 1 (the build seat); `git diff --stat origin/main -- orchestrator/route.py` is empty. |
| [REQ-V270-10] | **Proof on this story's own PRs.** From task 2 on, every task PR of this story SHALL be briefed with `inspection.py brief` (its depth line in the PR), every re-review with `--since`, every gates line filled by `gates-line`, and the story's follow-up issue assembled by `follow-up` and filed with `track.py file`. | `docs/evals/` gets a dated eval: per task PR the depth line, the rounds, fix-diff lines against full-diff lines per re-review; the follow-up issue linked; the hand steps left, each by name, against v260's (#647 by hand, #649's `rc PENDING` edit). |
| [REQ-V270-11] | **Everything else stays as it is.** No new dependency; kit scripts stay Python 3.8 clean; the bar, the trust check and the gate container are reused, not changed; every gate green. | `git diff --stat origin/main -- kit/scripts/pr_body.py kit/scripts/merge_bar.py kit/scripts/provenance.py orchestrator/build.py orchestrator/gatebox.py` is empty; `sh tests/gates.sh --docker` exits 0 at every task head, run through `gates.py --head`. |

## Out of scope

- **An incomplete blocker becoming an advisory in factory runs.** The card and `ready.py` read a blocker with an empty cell
  as advisory; `review.py` halts it as `review-shape` on purpose (7190802, fail closed). Reversing that is a design change
  for the Board, not this story; the routed halt reaches this seat as before.
- **Disputed verdicts in code.** A builder or the Planner disputing a blocker still reaches the seat as a routed halt or
  the session; no dispute protocol is added.
- **Every finding becomes a lesson** (#251) and **recurring review classes become checks** (#337, 1.0): the follow-up issue
  is their input, not their tool.
- **A factory run on a scratch copy of specter for this story.** The factory parts are proven by unit and shell cases; the next
  seat's live proof (build manager, #597 step 3) runs through them.
- **Mutation testing as a tool.** The adversarial section asks the reviewer to mutate a guard where it has a shell; a
  script that mutates is #337's.
