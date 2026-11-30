# Review: eval/e4-reapproval (de4b7f0 over main adaf7d5)

What this change does: E4's "Why" line stops citing the moved CurrencyPolicy.java as a live path:line and pins it as
plain text to base commit 502ba3e. The eval specs README records the E4 re-approval and why E2 task 2 is routine.
The new-feature playbook gets the matching lesson.

Verdict: CLEAN (0 must fix, 0 should fix, 1 nice to have)

Checks
- 502ba3e is a specter sha, not a sandbox sha: `git log` shows "502ba3e Merge pull request #114 from natsaros7/feat/factory-board" (2026-11-29, matches "verified 2026-11-29"). The sandbox is a fresh `git init` made by sandbox.sh, so its shas are different.
- `git show 502ba3e:examples/acme-shop/orders-api/src/main/java/com/acme/shop/orders/order/rest/CurrencyPolicy.java`: lines 9-19 are `@Component` through the closing brace, with ACCEPTED = EUR/USD/GBP (line 12) and the 422 UNKNOWN_CURRENCY throw (line 16). File is unchanged between 502ba3e and main. Accurate.
- Cite gate: seeded the spec into a copy of acme-shop in mktemp; `spec_lint.py --cites` gives 0 FAIL of 13. The plain-text `order/rest/CurrencyPolicy` is not treated as a citation. G2/G4 on the worktree: lint 0 FAIL / 108 cites, readme_check PASS.
- Playbook nesting: a double-backtick code span holding single backticks is valid CommonMark and renders as one code span with the inner backticks shown. Reads clearly.
- README accuracy: `*.md` is in the acme-shop routine tier glob (examples/acme-shop/.specs/steering/autonomy.md:19), so a task that only edits domains/orders-api/requirements.md is routine; E2 task 1 touches src/main/java so the change as a whole is domain/spot, matching E2 tasks.md:7 and goals.md:11. #65 is the first-eval-run issue.
- Private names, employer name, home paths: none in the diff (grep for Users/, <user>, <employer>, <employer>, <private> clean). Only the public repo owner appears in git log output, not in the diff.

Findings
1. Nice to have: examples/acme-shop/eval/specs/README.md:22 (the new E2 sentence) sits between the E4 paragraph and the "E2's spec is the one the Architect wrote..." paragraph, so the two E2 paragraphs are split by an unrelated one. Swap the order (E2 routine-tier line after line 24). Cosmetic.

Not checked: full `sh tests/gates.sh` (only G2/G4 lint and readme_check re-run).

Reviewed at: de4b7f03c624ef02ced14afb07d14ba6e3562fa2
