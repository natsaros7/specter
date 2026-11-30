# Review: explainer v3 (docs/explainer-v3, 64685de)

Verdict: FIX. 0 Critical, 4 Important, 5 Minor. The brief is met, the facts hold, and nothing renders broken.

## What was checked and passed
- Sentences outside details: ch1 3, ch2 4, ch3 3, ch4 3, ch5 3, ch6 3, ch7 3. One diagram outside "More" in every chapter. Reads as a story in order (idea, one task, box, stuck, learning, where now, next).
- Ch2 vs journal 20261130T063739-90697: pass list 24.6 s $0.137, build 90.95 s $0.156, gates 06:39:42 to 06:40:19 (37 s) rc 0, review 37.46 s $0.304, push 06:41:04, task start 06:37:41 = 3:23, total $0.598 = $0.60. All match.
- Issues (gh): #125 OPEN in progress, #130 OPEN in progress (pilot), #131 #134 #135 #136 #137 OPEN, #100 #110 #65 #122 OPEN, #123 #96 #94 MERGED. Matches the facts. `learn:` is marked "not built". Ladder says trial green, R1 at 0 of 2. #125 is shown as planned, not built.
- Rendering (headless Chrome, light and dark via data-theme, 1280 and 500 wide, details closed and open): no page-level horizontal overflow (doc width 1265 of 1280 with scrollbar, 485 of 500). Wide SVGs scroll inside their own `.fig` at 500, with a hint. No clipped SVG text apart from finding 3. The 1280 rail sits in its own column. The 500 rail is a sticky strip with `scroll-margin-top:44px`. `<details>` opens and closes. Screenshots: exp2/v3-*.png.
- Inline script: no external resources. No http(s), src=, @import, or url() other than `#marker` refs. `factory.css` link is relative and resolves.
- Rules: no private project names, employer name, emails or /Users paths. No marketing words. `python3 tests/readme_check.py` passes (rc 0, C1 links resolve, C17 no marketing words).

## Important

1. Chapter 2 has 4 sentences outside More (brief says 2 or 3).
   - Where: docs/overview/factory.html, `#c2 .lead` (line 12 of the file).
   - "It is 06:37." is a separate sentence. It also implies the spec was approved at 06:37, which the journal does not say (it starts at task_start 06:37:41).
   - Fix: merge the first two sentences, e.g. "At 06:37:41 a run starts on an approved spec (task ord-152 in the acme-shop example, 'a duplicate order is cancelled'); at 06:41:04, 3 min 23 s later, a branch is pushed and the PR text is written."

2. Appendix pain table says "issue #124 open", but #124 is CLOSED (closed 2026-11-30T07:13Z). #126 is merged.
   - Where: docs/overview/factory-appendix.html, A2 row "The board did not refresh while idle" (chip `open`, text "fix merged (#126), issue #124 open").
   - The text came from v2 and is now stale.
   - Fix: chip `done`, text "done (#126, #124 closed)".

3. Two diagram sentences are cut off mid-phrase.
   - Where: docs/overview/factory.html, ch6 ladder R2 box, last line "human minutes per PR at or". Ch4 ping diagram, Analyst brief box, last line "2 or 3 options, and a".
   - Both were already in v2 but are visible on the new front page. The ch6 one sits in the chapter-6 diagram, and the ch4 one is in the chapter-4 diagram.
   - Fix: finish the lines. Ch6: add the missing threshold text. Ch4: add "a recommended action" or similar. Or drop the line and keep the sentence whole.

4. True v2 content was lost and is on neither page.
   - "New in #100" list: a kit memory playbook for every repo, a resume check gate, a resume eval, the factory working on specter's own backlog. The ch5 memory diagram now only says "Learn step ... auto: #100".
   - Footer link to docs/superpowers/specs/2026-11-28-software-factory-design.md. The file exists. The new footer has orchestrator README, design.md and README only.
   - "Display names are a display layer (they land in the docs with #91)", and "a rung is only earned on the eval set".
   - Fix: re-add the design-doc link to both footers and the #100 list as one line in the ch5 More or in an appendix section. Add the display-name and eval-set sentences to the appendix intro or ch6 More.

## Minor

5. Run numbering is ambiguous.
   - Where: factory.html ch4 diagram footnote "Layer 1 ... comes before R1 run 1", against ch6 "R1 runs 1 and 2 ran here" (host mode) and "0 of 2 full runs" (box).
   - The two uses of "R1 run N" mean different things.
   - Fix: say "before the next R1 run".

6. Ch6 lead does not say #125 lands before R1, which v2 did. The roadmap lists it under NOW, so it is not lost, only less visible. Optional: add "(#125 first)".

7. A3 direction check marks "Corrections become deterministic checks" as `have` while its own line says the automatic Learn step is missing (appendix, A3 card 3). It should be `partial`. Pre-existing from v2.

8. Mobile rail strip does not scroll the active chapter link into view. At 500 wide the strip overflows, so chapters 5 to 7 and Appendix are off-screen and the highlight can sit out of sight. Fix: in the observer callback call `a.scrollIntoView({inline:'nearest',block:'nearest'})`, or accept it.

9. Dead CSS left from v2 in docs/overview/factory.css. `h1`, `.sub`, `.two`, `.sub3` and `.hint+.fig`-style legacy rules are used by neither page. The generic `.legend` flex rules are used only by the rail variant. The loop SVG also has empty `<text>` elements (ch5 loop, blank spacer lines). Remove them for about 15 lines.

# Re-review of 4871007 (fixes for findings 1 to 9)

Verdict: CLEAN. All 9 findings are fixed and nothing new broke.

- 1 Done. The ch2 lead is now 2 sentences and starts at 06:37:41, the journal's task_start time. All 7 leads are 3 sentences or fewer.
- 2 Done. The A2 chip is now `done`, "done (#126, #124 closed)". #124 is CLOSED and #126 is MERGED.
- 3 Done. The R2 box now ends "human minutes per PR at or / below the baseline", which matches design.md line 291. The Analyst brief box now ends "and a / recommendation". Both lines fit their boxes in the light and dark 1280 renders.
- 4 Done.
  - The #100 list is in the ch5 More.
  - The display-names line (#91, open) is in the ch1 More.
  - "A rung is only earned on the eval set" is in the ch6 More.
  - The design-doc link is in both footers and resolves: docs/superpowers/specs/2026-11-28-software-factory-design.md exists.
- 5 Done. The footnote now says "before the next R1 run".
- 6 Done. The ch6 lead names #125 ("first layer of the escalation brief"), still as planned work.
- 7 Done. The A3 card is `partial`, with class `st part`.
- 8 Done. The observer scrolls the rail strip only when the rail is `display:flex` (the phone layout). Tested at 500 wide: at chapter 7, "7 · Next" is the current link and scrollLeft is 263 of 263. Desktop is unaffected.
- 9 Done. The dead CSS rules (`h1`, `.sub`, `.two*`, `.sub3`) are removed and the 6 empty `<text>` elements are gone. The `.legend` rules stay because the rail uses them.

Re-render of ch2, ch4 and ch6, light and dark at 1280: no overflow, no clipped text, nothing covered. `readme_check.py` still passes (rc 0). The work tree is clean.

One cosmetic point is left and not worth a fix. In the ch2 timeline, a gridline crosses a few of the grey time labels (for example the 06:39 line crosses "$0.14"). It was there before.
