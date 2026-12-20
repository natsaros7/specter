# v100 Memory in the tracker and self-improvement — Requirements

Status: In progress
Tracker: #100 (related: #76 the rolling resume issue, #99 the Learn step, #107 the injection scanner, #75 finding 1).
Branch `spec/v100-memory`. Size M to L.

## Why

The maintainer, 2026-11-29: the point of the factory is to improve itself, in specter and in every repo it runs on.
Memory and context live in the issue tracker, so that any new session keeps the work going without the maintainer
explaining much. The same day he added: "of course also add prompt injection scanner" (#107).

Verified 2026-11-30 at the #154 merge (task.py lines re-pointed):

- `kit/playbooks/next-task.md` (lines 11-12 at `840a001`): "continue" reads the `▶ Resume here` block, and the pinned plan issue only "when the
  project has a tracker". No kit file says how to keep that issue, what goes in it, or that decisions are logged there.
  `grep -rn "Log every decision" kit/` finds nothing. The rule exists only in #76's own body ("How to work").
- `kit/templates/feature/tasks.md:3`: the Resume block template names "the pinned plan issue (if the project has a
  tracker)", nothing more.
- `kit/playbooks/parallel.md:21`: workers claim their issue with a comment. That is the only tracker write the kit asks
  for. The file is a trust-layer file (`kit/playbooks/parallel.md:57`).
- `AGENTS.md` (lines 7-9 at `85b9b4c`): in specter, "continue" reads the pinned plan issue (#76), whose body is "the current state and
  order", and the Working rules in `docs/retro/ledger.md`. #76's body is rewritten each session, but nothing checks that it is current. On 2026-11-29 its "In flight" table still listed #98
  as merged, so a stale row is already possible.
- `gh issue view 76 --json` offers `updatedAt` but no body-edit time, and `updatedAt` moves on every comment. Freshness
  therefore needs a reference point written in the body itself: the default-branch sha it was written at.
- `.specs/features/v090-orchestrator/requirements.md:89-90` and `.specs/features/v090-orchestrator/design.md:152` and
  `.specs/features/v090-orchestrator/design.md:163`: slice 2 already plans a plan-issue comment, claim comments,
  escalation labels and follow-up issues, written as the bot identity. This feature uses them as they are.
- `.specs/features/v090-orchestrator/requirements.md:160-161`: specter's own development is out of scope for the
  orchestrator ("every such task escalates by design"). `.specs/features/v090-orchestrator/design.md:292`: R3 is "a real
  repository". #76 orders R3 as "a personal project, then work repos". The maintainer now wants specter first.
- `kit/playbooks/sync.md:28` and `.specs/steering/lessons.md:3`: a lesson seen twice becomes a check, by hand. Review
  findings that repeat across PRs feed nothing. That is the Learn step of #99.
- Untrusted text. The kit has no injection scanner: `grep -rni inject kit/` finds only "env-injected settings" in
  `kit/playbooks/setup.md:44`. The only scanner is the example's tripwire for build output,
  `examples/acme-shop/scripts/scan-agent-text.sh:16` (phrases) and `examples/acme-shop/scripts/scan-agent-text.sh:34`
  (ESC and C1 CSI). It was written after jqwik hid agent-directed text in its build output
  (`examples/acme-shop/scripts/scan-agent-text.sh:4`). It catches no zero-width, bidi or tag characters and no HTML
  comments, and nothing outside acme calls it. `kit/scripts/gates.py` (lines 127-128 at `85b9b4c`) takes each gate's last output line as its
  summary, so that jqwik line reaches every PR description (#75 finding 1). The orchestrator pastes that block into
  its PR text (`orchestrator/task.py` (line 698 at `85b9b4c`)) and reads agent reports as plain text (`orchestrator/task.py` (line 100 at `85b9b4c`)). Other
  guards exist: the guardrail row for agent jobs triggered by untrusted text (`kit/templates/steering/autonomy.md:39`),
  the orchestrator's rule never to paste issue text into a prompt
  (`.specs/features/v090-orchestrator/design.md:243-248`), and its bullets-only Behaviour filter
  (`orchestrator/task.py` (line 682 at `85b9b4c`)). Memory makes tracker text the first thing every session reads.
- `AGENTS.md` (lines 36-37 at `85b9b4c`): G1 to G4 and G6 need no network. A check that reads the tracker live cannot be one of them.
- `kit/scripts/spec_lint.py#load_config`: `spec-kit.json` is merged over the defaults, so an unknown top-level key such as
  `memory` is ignored by the lint. A new config key needs no lint change.

## User story

As the maintainer, I want every session, in specter and in any repo using the kit, to start from a current state that
lives in the tracker and to log what it decides there. Then "continue" in a fresh session picks the right next step
without my explaining, no hidden text in the tracker or in tool output reaches an agent unflagged, and repeated
mistakes turn into proposed checks that I approve.

## Requirements

### [REQ-V100-01] The memory playbook

- A playbook `kit/playbooks/memory.md` SHALL define the tracker as the project's memory: one pinned **resume issue**
  whose body is the current state and is rewritten, never appended to; one issue per spec task; and one comment per
  event, written in the same session as the event.
- The **lead session** SHALL be the only writer of the body: the session that owns the plan, the maintainer's own
  session, or the dispatcher in `parallel.md`. Workers and the orchestrator only comment.
- Session start SHALL read the memory through the memory reader ([REQ-V100-05]), never a raw `gh` or API dump. The
  reader prints the body and the trusted comments, scanned, plus the freshness findings. Then the session reads the
  in-progress feature's Resume block and takes the first open item under "Next". A lead session whose reader reports
  stale repairs the body first. A worker reports the staleness to the lead.
- During a session, every decision, probe result, new piece of work, status change, claim and human correction SHALL be
  a comment that starts with its kind (`decision:`, `probe:`, `new:`, `status:`, `claim:`, `correction:`). It goes on
  the task's issue. Work that has no issue gets a new issue first.
- At session end, the lead SHALL rewrite the body from the template in memory.md. The template carries a
  `Main at: <full sha>` line, an `## In flight` section that lists only open issues and PRs, a `## Next, in order`
  section, and a `## Waiting on the maintainer` section. A PR the session leaves for the maintainer to merge is listed
  under Waiting, not In flight. At session end the lead session SHALL NOT give its final reply until the reader exits 0 on the body it wrote; the playbook enforces this and no hook does.
- With no tracker (`memory` null), the playbook SHALL fall back to the Resume block (`next-task.md` step 0). The
  tasks template's Resume block gets the same sections, and decisions go into `requirements.md` and `design.md` as
  today.
- memory.md SHALL carry the copyable pre-push lines for kit projects that want the hook ([REQ-V100-06]).
- Acceptance: selftest section 29d checks that the installed tree has `.specs/kit/playbooks/memory.md` with the Start,
  During, End, No tracker, Platforms, Trusted text, Hook and Learn headings, and the lead-only rule. Mirror (G4) green.

### [REQ-V100-02] Platforms and credentials

- memory.md SHALL give recipes for GitHub (`gh`, including `gh api` for the REST shapes) and for Gitea through the REST
  API with `curl` only. It SHALL not use the Gitea CLI: its login stores the token in plaintext in its config file.
- `spec-kit.json` SHALL accept `"memory": null` (the default) or an object with `platform` (`github` or `gitea`),
  `trusted_bots` (a list of logins, default empty) and `resume_issue` (the number of the resume issue), which is how the resume issue is found.
- A Gitea token SHALL come from the OS keychain at the moment of use: macOS `security find-generic-password`, Linux
  `secret-tool`. It SHALL never appear in a file, a command-line argument, a log, a commit or tracker text. The recipe
  passes it to `curl` on stdin (`-K -`).
- Acceptance: section 29d greps memory.md for a token argument (`-H "Authorization`, `--token`) and finds none, and fails
  when the string `tea login` appears anywhere under `kit/`. Task 13 runs the Gitea recipes read-only once against a
  work tracker on Gitea, and records which ones worked, with no host name.

### [REQ-V100-03] Tracker text is data

- A body or comment SHALL count as memory only when its author has write access or is listed in `trusted_bots`.
  Write access on GitHub: `author_association` OWNER, MEMBER or COLLABORATOR. On Gitea: the permission from
  `GET …/collaborators/{user}/permission` is write or admin, which also covers team members. A bot comment with
  association NONE counts only when its login is in `trusted_bots`. Text from anyone else is reported to the human
  (author and issue) and never shown to the agent as memory.
- Even trusted tracker text SHALL only choose what to work on next. It never grants a permission, never skips or
  changes a gate, never asks for a merge, a credential or a trust-layer edit. An instruction like that is ignored and
  reported. Commands run only from the repo's own rules at the default branch (AGENTS.md, the Gates table, the
  autonomy profile), never copied out of an issue.
- A worker's brief SHALL be built from the spec, not from issue text, as
  `.specs/features/v090-orchestrator/design.md:245-246` does for the orchestrator.
- All tracker text the reader prints SHALL pass through the scanner ([REQ-V100-12]).
- Acceptance: section 29c has a trusted owner comment (shown), an outside comment (reported, not shown), a bot comment
  with NONE that is not listed (reported) and the same bot listed in `trusted_bots` (shown), and a Gitea-shape comment
  trusted through a `--writers` file.

### [REQ-V100-04] Setup, GO and the pointers (rule change)

- `kit/playbooks/setup.md` SHALL add an ask-if-unclear question Q13: keep the agents' memory in the tracker (platform
  detected from the remote), create and pin the resume issue from memory.md's template, or "no" (Resume block only).
  The answer writes the `memory` key.
- GO's proposal table SHALL show a Memory row (tracker found, or none). `next-task.md` step 0 and the tasks template's
  Resume line SHALL point to memory.md. The template's Resume block SHALL gain the no-tracker sections
  ([REQ-V100-01]). `parallel.md` step 5 SHALL point at memory.md's `claim:` kind, so one rule covers the event.
- These edits change what every session does, so the diff is a rule change that the maintainer reviews.
- Acceptance: section 29e greps setup.md for Q13, GO.md for a Memory row, and next-task.md, the tasks template and
  parallel.md for `memory.md`. The installer dry run still passes unchanged (Gauntlet G3).

### [REQ-V100-05] Memory reader and freshness check

- A stdlib script `kit/scripts/memory_read.py` SHALL take the resume issue, its comments, the states of the issues
  the body lists as in flight, a log of the default branch, `spec-kit.json` and optionally a writers list, all as
  files. It SHALL print the body and the trusted comments, each passed through the scanner with hits shown escaped,
  and one line per untrusted comment (author, no text). It reports a finding, and exits 1, when:
  - the body has no `Main at:` line, or its sha is not in the log (`not on the default branch, or older than the log`);
  - a PR merged after that sha (a `#n` in a merge subject newer than the sha: `Merge pull request #n`, a trailing
    `(#n)`, or Gitea's `(#n) from`) is not named anywhere in the body;
  - a `#n` in the `## In flight` section is closed, or is missing from the states files (fail closed);
  - the scanner flags any text it prints.
- A `--refs` mode SHALL print the `#n` numbers in the In flight section, so a recipe fetches only those states.
- It SHALL read only the files it is given: no network, no git, no writes, no credentials. A bad argument, an
  unreadable file or bad JSON exits 2.
- Acceptance: section 29c, red first, covers fresh (exit 0), an unnamed merged PR (each subject shape), a merged PR the
  body names under Waiting (0), a missing or unknown `Main at:`, a closed ref in flight, a missing ref, a scanner hit
  in the body and in a trusted comment, the trust rows of [REQ-V100-03], `--refs`, and each exit-2 case.

### [REQ-V100-06] Where the check runs

- G1 to G4 and G6 run offline, so they hold only the fixture tests (G3, sections 29c and 29f). #100 asked for "a gate".
  A tracker-reading G-row would need the network, and AGENTS.md rules that out.
- A shell function `resume_warn` in `kit/hooks/resume-warn.sh` SHALL build the snapshot with `gh api` into a
  `mktemp -d` directory, run the reader, print its findings as `pre-push WARN:` lines, remove the directory, and return 0.
  When `gh` is missing or not logged in, it warns that the check did not run. `SPECTER_SKIP_GATES=1` skips it. With
  `memory` null it prints nothing.
- The hook SHALL warn and never block. The lead session's end blocks on a stale result through the playbook ([REQ-V100-02]), not through the hook.
- In specter, `.githooks/pre-push` SHALL call it before the gates. `.specs/spec-kit.json` SHALL set `memory`, and #76's
  body SHALL gain the `Main at:` line. Those edits change the gate machinery and AGENTS.md, so they are
  Human-required: one task, with the maintainer's approval.
- Acceptance: section 29f sources the function with stub `gh` and `git` on PATH. No `gh` gives a warning and rc 0. The
  skip env prints the skip and rc 0. A stale fixture gives the warning lines and rc 0. A fresh fixture prints nothing.
  The temp directory is gone afterwards. Task 8 probes the live case once by hand.

### [REQ-V100-07] Resume eval

- A protocol SHALL run on specter itself, in `docs/evals/`, with each run sealing its sha and note; an acme-shop goal on the sandbox repository is added when R2 runs there. It SHALL score a fresh session that gets only "continue". It runs with no user-level memory
  or notes beyond the repo and the tracker.
- Before each run, the lead SHALL write the true next step where the session cannot read it: outside the repo and the
  tracker. The score is the first action against that note: match, partial or miss. It also counts the questions asked
  whose answer was in the tracker, and records whether the reader ran.
- Two scenarios: A, a current body; B, a stale body (an unnamed merge since `Main at`), where a pass means the session
  names the staleness and, as lead, repairs the body before it acts.
- Pass: A matches on two runs and B passes once. Each miss becomes a memory.md fix or a Learn proposal. A run spends
  tokens, so it needs the maintainer's OK and is not a gate.
- Acceptance: the protocol and the first report in `docs/evals/`. Mirror (G4) green.

### [REQ-V100-08] The factory works on specter

- v090's rollout SHALL name the order of R3's real repositories: specter first (docs and kit tiers), then other projects. Trust-tier tasks on specter keep
  escalating under v090's trust-layer boundary ("Humans stay where the trust layer puts them"), unchanged.
- The factory SHALL take a specter backlog item only once it is a task in an approved spec (v090's "It starts only from
  an approved spec", unchanged). Until the triage stage exists, a human session writes that spec.
- Acceptance: the R3 row (`.specs/features/v090-orchestrator/design.md:292`) and the out-of-scope line
  (`.specs/features/v090-orchestrator/requirements.md:160-161`) are amended to the decided order and cite
  [REQ-V100-08]. Mirror (G4) green.

### [REQ-V100-09] Learn step

- memory.md SHALL define a Learn step, run at each feature close-out (`sync.md`) and on request. It reads the
  `correction:` comments, the verdict-table findings of PRs merged since the last Learn run, and `lessons.md`. It
  reads only through the reader, so only trusted text counts ([REQ-V100-03]) and scanner hits are flagged. It groups
  findings that recur in at least two distinct PRs or sessions and that no existing check catches.
- Each such pattern SHALL become one proposal, as one `learn:` issue. The proposal carries at least two
  evidence links, the proposed check (a Gates row, lint rule or test), its tier, and the line "Human-required: the
  maintainer approves before any rule changes". When the check would edit the autonomy profile, the Gates or
  AGENTS.md, it says it needs its own Human-required task.
- Learn SHALL never change a rule, a gate, the autonomy profile or AGENTS.md on its own. It ends with a
  `status: learn ran at <sha>, <n> proposals` comment on the resume issue, which is where the next run starts.
- Acceptance: the first run on specter (task 12) produces proposals with two or more evidence links each, and changes
  no rule.

### [REQ-V100-10] What memory needs from the orchestrator

- v090 slice 2 (its task 8) SHALL write its plan comment on the resume issue and start its marker comments with
  memory.md's kinds, so one reader handles sessions and the bot alike. It SHALL never rewrite the resume issue body. Its
  bot login goes into `trusted_bots`.
- Nothing else in v090's issue state changes. Claims, labels, escalations, follow-ups and resume stay as designed.
- Acceptance: v090 task 8's line cites this requirement by name (the cross-feature convention). Mirror (G4) green.

### [REQ-V100-11] The kit stays what it is

- Markdown plus stdlib Python 3.8+, agent-neutral, no service, no new dependency, no GitHub Actions. G1 to G4 and G6
  still need no network. With `memory` null, a project behaves exactly as before, apart from the gates summary fix of
  [REQ-V100-12].
- Acceptance: G1 to G4 and G6 green. The existing selftest sections pass unedited.

### [REQ-V100-12] Injection scanner

- A stdlib script `kit/scripts/scan_text.py [--allow <file>] FILE...` (`-` for stdin) SHALL be ported from
  `examples/acme-shop/scripts/scan-agent-text.sh` and widened. It SHALL flag these classes:
  - agent-directed phrases (the acme list, matched on NFKC-normalised text; words separated by any non-alphanumeric
    run except `/`, zero-width characters included, and lines joined);
  - ANSI ESC and C1 controls (U+0080 to U+009F, also as a raw 8-bit byte);
  - zero-width and other invisible characters (U+200B to U+200D, U+2060, U+FEFF, and the ones that break a phrase
    unseen: soft hyphen, CGJ, ALM, LRM, RLM, Hangul fillers, invisible operators, U+E0100 to U+E01EF);
  - bidi controls (U+202A to U+202E, U+2066 to U+2069);
  - Unicode tag characters (U+E0000 to U+E007F);
  - HTML comments.
- The allow-list file holds one entry per line: a literal string, or `re:` and a case-insensitive regex for a known
  text's paraphrases (#154). A hit that lies fully inside an occurrence or a match of an entry is dropped; the text is never edited, so a short entry cannot hide a longer hit. A `re:` entry clears phrases only, never a control or invisible character. A literal under 40 characters is refused when the list is loaded (scan_text and G3b exit 2, the orchestrator halts as a decision), so a short entry cannot hide the phrase it is part of from G3b, which strips literals. The orchestrator hands the reviewer every allowed occurrence or match as `[known library notice: jqwik]`, so allowed text never reaches an agent in a worker's words. A project keeps it in
  `.specs/steering/scan-allow.txt`, which is a trust-layer file. The kit ships no default allow-list.
- It SHALL exit 0 when clean, 1 on any hit and 2 on usage or read errors. It prints each hit as
  `<file>:<line>: <class>: <excerpt>`, with every non-printable character shown as an escape (`\x1b`, `​`,
  `\U000e0041`) and never the raw sequence.
- It SHALL be wired in where untrusted text enters:
  - the memory reader, for the resume body and comments ([REQ-V100-05]);
  - `gates.py`, whose summary skips a line the scanner flags and takes the last clean line instead, or "exit 0" (#75
    finding 1);
  - the orchestrator, which scans agent reports before parsing them and its PR text before writing it.
- A hit SHALL never pass silently. It is quoted as data when the text comes from the tracker and the session continues; it escalates to the maintainer when it comes from an agent report or from PR text in the orchestrator.
- Its docstring and memory.md SHALL call it a tripwire, not a classifier, in a `shortcut:` line naming what it misses
  (synonyms, homoglyphs, letter-split text, images and link titles). The boundary stays the container (#103) and the
  strict exit gate.
- Acceptance: section 29, red first, has one fixture per class. Among them: the jqwik line (from
  `examples/acme-shop/.specs/steering/scan-allow.txt:1`, exit 1 without an allow-list, 0 with it), a phrase split by
  U+200B, `\033[8m` concealed text, a U+202E override, a U+E0041 tag run, an HTML comment, a clean file (0), a missing
  file (2), and the output check that no raw ESC or tag byte is printed. Section 29b: a gate whose last line is the
  jqwik line gets the previous clean line as its summary. G6: a fake generator whose report carries a tag character
  and a gate output with the jqwik line each escalate, with nothing pushed.

## Out of scope

- A service, daemon, webhook or bot that keeps the memory. Sessions write it, and slice 2's orchestrator writes its own
  comments.
- Mirroring issues into repo files. Rewriting the history of existing specter issues.
- GitLab, Jira and other trackers. The Gitea CLI.
- A hook path for Gitea: `shortcut: the hook speaks GitHub only; add the Gitea REST path when a Gitea project wants the
  hook`. Gitea sessions run the reader through memory.md's recipe.
- A script that clusters review findings. The agent groups them by judgment and cites the evidence. Upgrade if
  proposals miss repeats in the Learn reports.
- Any automatic rule change. Learn proposes and the maintainer approves.
- A classifier or model-based injection detection. Replacing acme's G3b script with the kit scanner (a follow-up once
  the scanner ships).
- Running the resume eval in a gate. It spends tokens and runs by hand.
- Redesigning the orchestrator's issue state (v090 slice 2).

## Open decisions

Decided: O1 to O6 are answered in [design.md](design.md#decisions-accepted-by-the-maintainer-on-2026-11-29).
