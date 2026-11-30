# 158: report_table.py on R1 run 2

Command, run from the specter repo (branch feat/report-table), state dir `~/.specter-run`:

    python3 -I examples/acme-shop/eval/report_table.py ~/.specter-run 20261130T104217-69984 20261130T104542-75561 20261130T105014-78087 20261130T105312-80460 20261130T105542-82251

The five ids are the journals between 10:42Z and 10:56Z (E1, E2 t1, E2 t2, E3, E4). E5 left no journal. Output (rc 0):

    | Feature task | Outcome | Tier / human | Ready | Dispatches | Fix rounds | Wall | Cost (USD) |
    |---|---|---|---|---|---|---|---|
    | ord-151-list-orders-page-tests 1 | pushed | routine / spot | ready (6 passed) | 3 | 0 | 3 min 12 s | 0.553 |
    | ord-152-duplicate-order-cancelled 1 | pushed | domain / spot | ready (6 passed) | 3 | 0 | 4 min 21 s | 0.687 |
    | ord-152-duplicate-order-cancelled 2 | pushed | routine / spot | ready (6 passed) | 3 | 0 | 2 min 43 s | 0.486 |
    | ord-155-clock-rule 1 | pushed | critical / required | ready (6 passed) | 3 | 0 | 2 min 17 s | 0.480 |
    | ord-156-currency-rule-in-order-api 1 | pushed | critical / required | ready (6 passed) | 3 | 0 | 5 min 15 s | 1.129 |
    
    **Totals: 15 dispatches, 3.336 USD exact (sum of the unrounded `usage` costs, not of the rows above), 5 pushed branches over 4 goals, 0 escalations, total wall 17 min 48 s.**
    
    Wall: `task_start` to the `pushed` or `escalated` event, from the journal's `ts` (1 s resolution); n/a when neither exists.
    Fix rounds: the highest `round` of a `commit` event. Cost: unrounded per-dispatch `usage` costs, summed, then rounded.
    
    ### Tool use
    
    | Run | Dispatch | Bash calls | A test failed, then passed (call numbers) |
    |---|---|---|---|
    | 20261130T104217-69984 | passlist | 0 | not shown |
    | 20261130T104217-69984 | generator-0 | 5 | not shown |
    | 20261130T104217-69984 | review-0 | 0 | not shown |
    | 20261130T104542-75561 | passlist | 0 | not shown |
    | 20261130T104542-75561 | generator-0 | 13 | 5 → 12 (OrderControllerIT) |
    | 20261130T104542-75561 | review-0 | 0 | not shown |
    | 20261130T105014-78087 | passlist | 0 | not shown |
    | 20261130T105014-78087 | generator-0 | 1 | not shown |
    | 20261130T105014-78087 | review-0 | 0 | not shown |
    | 20261130T105312-80460 | passlist | 0 | not shown |
    | 20261130T105312-80460 | generator-0 | 1 | not shown |
    | 20261130T105312-80460 | review-0 | 0 | not shown |
    | 20261130T105542-82251 | passlist | 0 | not shown |
    | 20261130T105542-82251 | generator-0 | 11 | 3 → 7 (PartnerOrdersCommitTest) |
    | 20261130T105542-82251 | review-0 | 0 | not shown |
    
    Call numbers are numbered from 1, in the order of the dispatch's `.stdout`: `5 → 12 (X)` is a failing test run naming class X at Bash call 5 (a result with a failure or `BUILD FAILURE`),
    then a passing run (`Failures: 0, Errors: 0` or `BUILD SUCCESS`) at call 12, in the same dispatch; `not shown` when there is none. The `tools` event is reported by the box: evidence, not a verdict.
    **This is not evidence of a new test failing on the base.** The failing class may be an existing test broken by the change. The report author confirms it from `dispatch/*.stdout`, or writes "not shown".
    
    - masked: 0 (0 lines); withheld: 2
    - reviewer denials: 0
    
    ### Inspector coverage (the Builder's report as the reviewer saw it)
    
    unmasked 3 of 5, masked 0, withheld 2

## Compared with the merged run 2 report (`docs/evals/2026-11-30-acme-r1-run2.md`)

| Item | Report | Script | Verdict |
|---|---|---|---|
| Dispatches (rows and total) | 3 each, 15 | 3 each, 15 | same |
| Per-row cost | 0.553 / 0.687 / 0.486 / 0.480 / 1.129 | same | same |
| Total cost | 3.336 (rounded rows add to 3.335) | 3.336 exact | same; the script prints the exact sum and never adds rows |
| Wall | 3:12, 4:21, 2:43, 2:17, 5:15 (board counts E4 one second more); about 17 min 48 s total | same, total 17 min 48 s printed | same; basis is task_start to pushed, 1 s resolution |
| Tier / human, Ready | as table | same | same |
| Pushed / goals / escalations | 5 over 4 goals, 0 | 5 over 4 goals, 0 | same |
| E5 row | stopped at the DECISION | not in the output | expected: no journal exists for it; the script cannot invent a row, the report keeps it by hand |
| Withheld | 2 (E3, E4) | 2 | same |
| Reviewer denials | 0 | 0 | same |
| Bash counts | 5, 13, 1, 1, 11 | 5, 13, 1, 1, 11 | same |
| E4 a test failed, then passed | red #3, green #7 | `3 → 7 (PartnerOrdersCommitTest)` | same |
| E2 t1 a test failed, then passed | "Not shown for the new test": the error is the test's own cleanup SQL, not red on base | `5 → 12 (OrderControllerIT)` | **definition gap, now handled**: the column is renamed "a test failed, then passed" with the failing class and a footnote that this is not evidence of a new test failing on the base. The rule is "a Bash result with a test failure, then a later passing run". Call 5 shows `OrderControllerIT` failing (the leaked CANCELLED order, `Failures: 1`), calls 10 and 11 show `Errors: 1`, call 12 passes. That is red then green in the output, but not red of the new test on the base. The script cannot tell which test failed relative to the base; the report's judgment stays human, and the numbers it cites are now generated |
| E1, E2 t2, E3 red then green | not shown | not shown | same |
| Inspector coverage | not stated as a share | unmasked 3 of 5, masked 0, withheld 2 | new number; run 2 predates `masked` events (#154), so no run shows masked |
| Fix rounds | 0 in every row | 0 | same |
| Expected / Match / Run 1 to run 2 columns | in the report | not produced | by design: they compare against `goals.md` and run 1, which is judgment |

No numeric mismatch. The one wording mismatch (E2 t1) is the definition gap above.
