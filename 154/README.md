# #154 scan_text: mask flagged lines, allow the jqwik paraphrases, keep agent text out of pr.md

Branch `fix/scan-mask` (`c4a2f6e`, `2093db9`). Inputs are copies of real R1 Builder reports: E3 run 3
(`20261130T113144-15581`) and every other report that run 2 or run 3 withheld. `e3-plus-injection.report.md` is the E3
report with one real injection line added at line 8. The base allow-list is acme's
`.specs/steering/scan-allow.txt`, committed in a throwaway sandbox repo. `harness/ev154.py` runs main's
`board_queue.flagged()` for "before", and the branch's real `TaskRun.screened()` and `gates_text()` for "after".

| File | Result |
|---|---|
| `before.txt` | main: all 7 reports are withheld whole (journal `withheld`), and the `pr.md` G2 bullet quotes the jqwik notice |
| `after.txt` | branch: the 6 real reports reach the Inspector unchanged; the injected copy has only line 8 masked (journal `masked`, `lines: 1`), and the jqwik paraphrase on line 7 is kept; G2 reads `pass (<agent-directed text withheld>)` |
| `after-noallow.txt` | branch, base without `scan-allow.txt`: E3's line 7 is masked, the rest is intact; the injected copy has 2 lines masked |
| `red-section29.txt` | the new section 29 tests on main's `scan_text.py` with a verbatim-only allow-list: the paraphrases flag (rc 1) |
| `red-o11.txt` | the new o11 tests on main's `task.py`: masking and the pr.md bullet fail. `fail()` was patched to report and continue, so the trailing "OK" and rc 0 do not mean the tests passed. The 6-line withheld test passes on main too: main withheld every flagged report, so that test only guards the threshold |
| `green-gates.txt` | `sh tests/gates.sh --docker`: G1 to G4 and G6 rc 0; G5 (`tests/acme-build.sh --docker`) rc 0, with G3b clean on the real build log |
| `inputs/e3-journal-withheld.jsonl` | the run-3 journal event the fix removes |
