Explainer v3 notes
- Generator (not committed): scratchpad/ex3/build3.py rebuilds factory.html, factory-appendix.html, factory.css from the v2 page.
- Chapter screenshots hide the other chapters (temp copy with a CSS rule and a static current mark), because headless Chrome mis-captures hash-scrolled pages.
- Width checked at 500 px (Chrome's minimum), scrollWidth 485. 360 px not measurable here.

### Retro notes
- Went well: reusing the v2 SVGs by id let the rebuild take one script run; evidence: build3.py, 3 files in the commit.
- Went wrong: headless Chrome ignored the 360 px window, so the 360 px no-overflow check is by structure only; evidence: iw=500 in the probe screenshot.
- Improve: the lead's brief should say which origin main to branch from; the old worktree was already gone, evidence: "not a working tree" on removal.
