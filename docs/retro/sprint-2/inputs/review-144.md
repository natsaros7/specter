# Review of bb9be8c (feat/read-steering, issue #144)

What this change does: the generator and planner-fix prompts now tell the agent to read code-standards.md, lessons.md and AGENTS.md first. The reviewer prompt reads the standards from {basewt}. Selftest greps pin the wording.

Verdict: FIX (0 must, 2 should, 1 nice)

1. Placeholders: OK. task.py:238 renders with one re.sub over \{(\w+)\} and leaves unknown names as-is. The new generator/planner-fix text has no braces. Reviewer gets basewt via task.py:480 fields. {basewt} appears twice, both rendered.
2. Trust: OK. tiers.py:106 GUARDED has ".specs/steering/*", "AGENTS*.md", "CLAUDE*.md"; trust_check (task.py:361) halts on any touch, so the generator's worktree steering == base for any run that survives. Reviewer path is {basewt}, mounted ro in the box (task.py:261); no cwd path used.
3. Test red/green: old prompts have 0 hits for code-standards.md (all three), so the new selftest.sh:474-475 lines fail on HEAD~1. Full G6 run on HEAD did not finish in time (slow scanners); not confirmed.

Findings
- SHOULD orchestrator/prompts/generator.md:9-10 and planner-fix.md:10-11: "where one conflicts with the task, record an open question" does not say whether to stop. The next rule (generator.md:14) says "record an open question and stop" for a silent spec; here the agent may stop or carry on. Say which (e.g. "record an open question and follow the task"/"and stop").
- SHOULD same lines + reviewer.md:13-14: kit/templates/steering/code-standards.md is "Index only. The linked sources are authoritative", a table of <path or link>. The prompts never say to follow the links, so the agent may read an empty index; the reviewer's `code-standards.md:<line>` citation then points at a link row, not the rule. Add "and the sources it links".
- NICE generator.md:9-10 == planner-fix.md:10-11 (same two lines, two files). Acceptable as prompts are separate files; the selftest loop already covers both. No action unless a third copy appears.
- Phrasing/no-op: all three lines are positive and short. Each changes behaviour (the clean-HOME box has no other route to these files; AGENTS.md is not auto-loaded by claude -p, only CLAUDE.md is). Planner-fix "no shell" is not in conflict: reading files is not a shell. "Do only what the task says" is compatible with "follow standards" because of the conflict clause (see finding 1).
- Gap, not a bug: the reviewer is not told to read AGENTS.md; its cwd copy equals base (guarded), so it loads as project memory anyway. Fine.

Not checked: full G6 green on HEAD (run timed out); a live box run (issue #144 item 4).

## Re-review of 777cc50 (prompt diff bb9be8c..777cc50)
CLEAN. Finding 1 fixed: generator.md:9-11 and planner-fix.md:10-12 now end "record an open question in your report and stop", consistent with generator.md:15. Finding 2 fixed: all three prompts add "with the sources it links"; the reviewer now cites "the rule's own file and line", so the citation no longer points at an index row. No new braces; `{basewt}` still used twice in reviewer.md. Selftest greps (code-standards.md, lessons.md, `{basewt}/.specs/steering/code-standards.md`) still match: the reviewer's line keeps that exact string. My earlier selftest process (pid 79488) is no longer running; I did not run it again.

Reviewed at: 777cc500dd6b5b44e8019451b0f85a74bc2b25fd
