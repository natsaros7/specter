# Review: docs/overview/factory.html, branch docs/explainer-v2 (eaae1a7, 1a2fb86, 15d7fd4)

Verdict: FIX. 0 Critical, 5 Important, 6 Minor. Docs only, so no test is owed. `python3 tests/readme_check.py` exits 0.

What this change does: it rewrites the factory explainer from 9 to 12 sections. New: where things run, every stage of one task with real
times and costs, how a stuck task reaches you, the improvement cycle, the retro board, and a pain table. Line numbers below are lines of
`docs/overview/factory.html` in the worktree.

## Critical
None. No private names, secrets, emails or absolute home paths. No `<script>` and no external URL. Dark and light both render, and every
new class (`.tbl`, `.chip`, `.note`) uses the `--var` tokens, with no hard-coded colour outside `:root`.

## Important

1. Retro-board figure text is cut off at the right edge (line 121, SVG `factory-retro`).
   `<text x="830" y="320">Pilot question: what did the board find</text>` is 235 px wide and ends at x=1065 on a 1040 canvas.
   The screenshot shows "find" missing. Measured with getBBox.
   Fix: put both lines at `x="780"`, or split into 3 short lines ("Pilot question:" / "what did the board find" / "that the solo Retro 1 missed?").

2. The roadmap contradicts itself and the page (line 127, SVG `factory-roadmap`).
   - NOW says "R1 run 2". Runs 1 and 2 already happened in host mode and both escalated (page section 05, ledger). R1 is at 0 of 2 full runs in the box.
     Fix: "R1: 2 full runs in the box (#65)".
   - The `<desc>` is stale: it puts "container runtime" under Later (it is DONE, #123) and lists "gate names" under Next. The SVG has no gate-names item (#91 is open, 0.13).
     Fix: rewrite the desc from the SVG, and add "gate names #91" to NEXT or drop it from the desc.

3. The "How a stuck task reaches you" figure mislabels what is not built (line 119, SVG `factory-ping`).
   The bottom row is titled `FROM SLICE 2 (#125, NOT BUILT)`, and the desc says "From slice 2 it also names a category...".
   #125 says layer 1 (category, evidence, next action) comes before R1 run 1, and only layer 2 (the analyst brief) is slice 2. The footnote text at y=350 says so, so the page disagrees with itself.
   Fix: title it `PLANNED (#125, NOT BUILT)` and change the desc to "Planned in #125: first a category and next action, then, in slice 2, an analyst brief".

4. "MOUNTS, AND NOTHING ELSE" is incomplete (line 117, SVG `factory-where`, y=214 to 288).
   `box_cmd` (`orchestrator/specter_run.py:154`) also mounts the volume `specter-box-m2` read-write at `/home/agent/.m2`.
   The page's own pain row (#132, "shared writable box Maven cache") depends on that mount. The README says "nothing else from the host", which is true only because it is a Docker volume, not a host dir.
   Fix: rename the heading to "HOST MOUNTS, AND NOTHING ELSE" and add one line "volume specter-box-m2 at ~/.m2, read-write (the box's own cache)".
   Also "4 GB, 2 CPUs" are the defaults (`box_memory`, `box_cpus`). Say "default 4 GB, 2 CPUs".

5. #125 reads as built (line 120, section 05 caption).
   "Escalations should now say what to do (#125) before the first of them." #125 is open, `status: in progress`; the Foreman has no category or next-action code on main.
   "now" plus "should" is ambiguous, and "the first of them" has no clear antecedent.
   Fix: "Escalations should say what to do (#125, in progress) before R1 run 1."

## Minor

6. "Ten steps, with the names the journal uses" (line 118) is not exact.
   The journal events are `task_start, preflight, dispatch, commit, trust_check, gate, kit(tiers.py), review, pr, pushed`.
   Pass list, Build, Verify, Gates, Review and PR or Escalated are the board's names (`orchestrator/README.md` "Factory board"). Plan has no journal event, which the table admits ("not in the task journal").
   Fix: "with the board's names".

7. Pain row on the deep tier (line 123): "implemented on the deep tier from round 1".
   The row's own pain says rounds 0 and 1 ran on the standard tier. The ledger (Working rule 3) says "from the first round".
   Fix: "from the first fix round".

8. #124 row (line 123).
   PR #126 ("reload an idle board and tick live durations") merged 2026-11-30T07:13Z. The issue is open, `status: waiting on maintainer`.
   Chip "#124, open" is true. Fix: "fix merged (#126), issue open" so it does not look unstarted.

9. R2 exit (line 120): "no write outside orch/*".
   The design (`.specs/features/v090-orchestrator/design.md:291`) allows `orch/*` branches, issues and PRs.
   Fix: "no write outside orch/* branches, issues and PRs".

10. Ping figure (line 119): the text "Architect, read-only, in the" ends at x=609 in a box that ends at x=610. It touches the border.
    Fix: shorten to "Architect, read-only:" and move "in the box" to the next line.

11. Stale sibling docs and small prose items.
    - `docs/overview/README.md:7` still describes `factory.html` as "(2026-11-29)" with the old section list. `factory-cast.svg` and `factory-flow.svg` ("Exported from factory.html") now lag the page: section 03 changed from "One task through the loop" to "Every stage of one task".
      Fix: update line 7 and say the two SVGs predate v2, or re-export them.
    - The tables in sections 03 and 08 have `min-width:760px` inside a scroll wrapper but no ".hint" line like the SVGs. On a phone the scroll is invisible. Add `<p class="hint">wide table: scroll it sideways</p>`.
    - "This is the honest list" (line 123) is a sincerity tag. Drop "the honest list:".

## Verified true on main (afd8545)

- **Journal `20261130T063739-90697`:** feature ord-152, 3 dispatches, 3 m 23 s (06:37:41 to 06:41:04). Costs $0.137, $0.156 and $0.304 add up to $0.60.
- **Per-stage numbers:** 24.6 s, 91 s and 37.46 s. Output tokens 2434, 4664 and 3712. Gates 37 s (rc 0). Verify 2 s. Preflight under 1 s. Trust check 2 files, none guarded. Tier domain / standard / spot. Review 0 blockers, 2 advisories. Timeout 2700 s = 45 min.
- **Models:** the example config pins reviewer Opus 5.5, generator Sonnet 5.5 and planner Opus 5.5.
- **Fix rounds:** `ROUNDS` has 3 entries (Builder, Builder, Architect). One shared counter (`task.py:595`). `max_dispatches` defaults to 7 and is capped at 7 (`specter_run.py:107`).
- **Box flags:** user, memory, cpus, pids-limit, bridge network, cap-drop ALL, no-new-privileges, token by name only, killed by name on timeout.
- **Gate container:** `--network none`, `HOME=/tmp`, base read-only, export writable, Maven cache read-only and copied per run, 10 MB output cap (`gatebox.py:23`, `:131-134`).
- **Report and exit checks:** report read as a regular file of at most 1 MB with `O_NOFOLLOW`. Nested `.git`, symlink and gitlink halts are documented in the README "Container runtime" items 5 to 7.
- **Issue states:**
  - Merged: #94, #96, #111, #123.
  - Closed: #108.
  - Open: #91, #100, #103 (in progress), #110 (blocked, retro), #122, #124, #125 (in progress), #127, #130 (in progress), #131, #132, #133 and #76.
  - #125 and #130 are correctly marked not built or pilot, except where items 3 and 5 above blur it.
- **Ladder:** R1 shadow, 0 of 2 full runs, container trial green. R2 and R3 exits match the design. "Every 20 tasks" matches.
- **Retro cycle:** the five steps match `docs/retro/ledger.md`. The #130 design matches: five lenses, up to 3 actions each, `retro_note` event after R1.
- **Evals:** E2 and E6 "5 of 5, twice" matches `docs/evals/2026-11-29-acme.md`.

## Rendering

- Headless Chrome at 1280 px: every new figure renders, and the stage flow, the fix-round row and the table are legible in dark and light.
- Measured with getBBox, text-in-box overflow is only item 1 (off canvas) and item 10 (touching).
  The "Only these three" / "are agents." bbox overlap in the cast figure is old, and it is not visible in the render.
- Horizontal scroll: no element outside a `.fig` wrapper is wider than the viewport, at 485 px (Chrome's minimum window) and in a 360 px iframe (scrollWidth 345 = clientWidth).
- Tokens: both the `prefers-color-scheme: dark` and the `data-theme` branches define the full set. Light checked with `data-theme="light"`.

## Rules

- No names outside specter, acme-shop and the sandbox. External references (Kiro, Larson, Lauren Tan, Cursor pstack, the AWS Emulator team) are in main too.
- No emails, tokens or `/Users` paths. `~/.specter-run/...` is a tilde path.
- No external script or stylesheet.
- No em or en dashes.
- Only marketing-ish word: "honest" (item 11).

---

# Re-review of 656d85f (scoped)

Verdict: FIX. 0 Critical, 1 Important, 1 Minor. All 11 earlier findings are fixed.

## Earlier findings

| # | Result |
|---|---|
| 1 | Fixed. The pilot question is now 3 lines at x=830, and the getBBox probe reports no off-canvas text. |
| 2 | Fixed. NOW is "R1 pre-flight, fakes #134 / R1: 2 full runs in box #65 / #125 layer 1". The desc matches the SVG, and "container runtime" is out of Later. Gate names (#91) are not in the roadmap, which is acceptable. |
| 3 | Fixed. The label is "PLANNED (#125, NOT BUILT)" and the desc says "Planned in #125: first a category and the next action, then, in slice 2, an analyst brief". |
| 4 | Fixed. The heading is "HOST MOUNTS, AND NOTHING ELSE", with a line "+ volume specter-box-m2 at ~/.m2, rw", and "default 4 GB, 2 CPUs". Verified visually; no overlap. |
| 5 | Fixed. "(#125, in progress) before R1 run 1". |
| 6 | Fixed. "the names the board uses". |
| 7 | Fixed. "from the first fix round". |
| 8 | Fixed. "fix merged (#126), issue #124 open". |
| 9 | Fixed. "orch/* branches, issues, PRs". |
| 10 | Fixed. The Analyst brief text is re-wrapped and no longer touches the border. |
| 11 | Fixed. The `docs/overview/README.md` line is updated and says the two SVGs predate v2. Table hints were added to sections 03 and 08. "honest list" is removed. |

## New pain rows against the issues

- **#134 row:** matches the issue (E2 spec unrunnable as approved, task-2 handoff undefined, blocks R1). #134 is open, `status: in progress`.
- **#135 row:** matches. The journal has no tool events, the Inspector's "red evidence holds" was reasoning, and "measure before R1, change prompts after" is in the issue.
- **#136 and #137 rows:** the numbers match the issue bodies (12 of 16 PRs name no SHA, four fix waves unreviewed). Both issues are open.

## Open items

1. Important: the #136 and #137 rows and the "working rule 6" text rest on `docs/retro-board`, which is not merged.
   - `main:docs/retro/ledger.md` has working rules 1 to 5 and no "Board pass" section.
   - Rule 6, the Board pass and the "whole-work-dir mount / opening ruling" root cause exist only on branch `docs/retro-board` (a112eb6), and `gh pr list --head docs/retro-board` shows no PR.
   - The #136 row's root cause ("the brief mounted the whole work dir and the opening ruling kept gates on the host") is not in the #136 issue body either. It comes only from that ledger branch.
   - The #137 chip says "rule written", but on main it is not.
   - The branch is also not rebased: `main` is not an ancestor of HEAD, and `docs/retro/ledger.md` is missing in the worktree.
   - Fix: merge `docs/retro-board` first, then rebase or merge main into `docs/explainer-v2`. If this PR must land first, say "working rule 6 (proposed)" and take the root-cause clause from the issue.

2. Minor: the roadmap SVG has no gate-names item (#91, open, 0.13), although section 01 says display names "land in the docs with #91". Optional: add it to NEXT.

## Rendering (light and dark)

- Roadmap, mounts, attention and retro figures were rendered in both themes.
- No off-canvas or overflowing text. The only bbox hit is the old "Only these three / are agents." overlap, which is not visible.
- No horizontal page scroll at 1265 px or in a 360 px iframe.
- `tests/readme_check.py` and `spec_lint --specs .specs` exit 0.
