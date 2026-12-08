# v171 Merge bar hardening — Tasks

Deploy impact: installed into projects on the next release. `ready.visible` (and so provenance) reads a body as GitHub
renders it; the merge bar checks GitHub's list filters, keeps a branch pushed after the merge, and exits 3 on any
exception after the merge call.

- [ ] 1 `ready.visible` through the document-order walk shared with `pr_body.lines`, failing closed on an ambiguous
  comment opener; #424's inputs, the reviews' shapes and the provenance case in 33b, red first (#424) — [REQ-V171-01] [REQ-V171-06]
- [ ] 2 The bar: listed PRs checked against the branch, the branch kept when its remote tip is not the merged head, exit 3
  on any exception after the merge call; cases in 33b, red first (#436 items 1, 2 and 4) — [REQ-V171-02] [REQ-V171-03]
  [REQ-V171-04] [REQ-V171-06]
- [ ] 3 The docs: the profile's Branching row, `merge_bar.py`'s docstring, `parallel.md` Landing step 5, `CHANGELOG.md`
  · after: 2 — [REQ-V171-05]
