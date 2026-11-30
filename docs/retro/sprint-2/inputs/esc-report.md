# esc-brief notes (#125 layer 1)
Branch feat/escalation-brief in specter-wt-esc. New orchestrator/escalation.py (TABLE, classify, clean, brief). task.py uses it (clean() replaces the inline strip at the env-fault raise). board_model adds category/action to each run; board_view shows them in Waiting panel and the run annotation. Selftest: briefed() helper in o4 plus new section o9 (AST walk of every Halt(1,...) site). README paragraph added.
Evidence: evidence branch 125/ (before/after gates-red and infra-fault, board-escalated.png).
Deviations/concerns: see final message.

Follow-up f5aa335: the premise was wrong. gatebox.run and gates_host already pass stderr=STDOUT, so gate-N.out held the command's output; escalation.evidence() filtered it out (the summary's "failed" matched the error regex). No gate-N.err added.

### Retro notes
- Went well: the AST raise-site check (o9) found 9 unmapped reasons on its first run, before any review.
- Went wrong: I wrote task.py before the tests and had to stash to see red; the concern about "stdout only" was my misdiagnosis, shown by gatebox.run's stderr=STDOUT.
- Improve: read the raw gate-N.out before judging what it holds; each selftest run is 3-8 min on this laptop, so batch assertion edits before running.
