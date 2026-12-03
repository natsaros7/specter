# v100 Memory in the tracker and self-improvement — Design

Two new kit scripts, both read-only: the scanner and the memory reader. One hook function. One kit playbook. A summary
fix in `gates.py`. A scan step in the orchestrator. Small edits to kit docs and to the v090 spec. Review the scanner,
the reader's trust rules, memory.md's "Trusted text" section and the orchestrator change as trust-layer code. Every
session reads that text first, and the orchestrator's change is containment code.

## Approach

| Where | What | REQ |
|---|---|---|
| `kit/scripts/scan_text.py` | New. Port of the acme tripwire, widened to hidden characters and HTML comments; escapes in its output | [REQ-V100-12] |
| `kit/scripts/gates.py` | The summary takes the last line the scanner does not flag (#75 finding 1) | [REQ-V100-12] |
| `kit/scripts/memory_read.py` | New. Prints the trusted, scanned memory; freshness findings; `--refs` | [REQ-V100-05] [REQ-V100-03] |
| `kit/hooks/resume-warn.sh` | New. `resume_warn` builds the snapshot with `gh api`, runs the reader, warns, returns 0 | [REQ-V100-06] |
| `kit/playbooks/memory.md` | New. Start, During, End, the body template, No tracker, Platforms, Trusted text, Hook, Learn | [REQ-V100-01] [REQ-V100-02] [REQ-V100-03] [REQ-V100-09] |
| `kit/playbooks/setup.md` Q13, `GO.md` step 3, `next-task.md` step 0, tasks template, `parallel.md` step 5, `sync.md` close-out | Rule change: offer memory, point to memory.md, run Learn at close-out | [REQ-V100-04] [REQ-V100-09] |
| `orchestrator/task.py` | Scan each agent report before parsing, and the PR text before writing it | [REQ-V100-12] |
| `tests/selftest.sh` sections 29 to 29f; `orchestrator/selftest.sh` | Fixtures, red first | all code REQs |
| `.githooks/pre-push`, `AGENTS.md` "continue" paragraph, `.specs/spec-kit.json`, #76 body | Specter wiring. Human-required | [REQ-V100-06] |
| `docs/evals/` | Resume eval protocol and reports, per O2 | [REQ-V100-07] |
| `.specs/features/v090-orchestrator/` | R3 row, out-of-scope line, task 8 line | [REQ-V100-08] [REQ-V100-10] |
| `kit/docs/upgrading.md`, `CHANGELOG.md`, `README.md`, `docs/reference.md` | The `memory` key line; the new playbook and scripts | [REQ-V100-11] |

No change to `spec_lint.py`. It ignores unknown top-level keys (`kit/scripts/spec_lint.py#load_config`), and only the reader
and memory.md read `memory`.

### The memory model

```mermaid
flowchart LR
  S[Session start] -->|memory_read.py| R[(Resume issue body)]
  S -->|memory_read.py: trusted, scanned| T[(Task issues)]
  S -->|read| B[Resume block in tasks.md]
  W[Any session, worker or bot] -->|"decision: probe: new: status: claim: correction:"| T
  E[Lead session end] -->|rewrite, Main at = tip| R
  O[Orchestrator slice 2] -->|one edited plan comment| R
  L[Learn at close-out] -->|reads correction: + verdict findings via the reader| T
  L -->|proposal, per O4| P[(Proposals)]
  H[Maintainer] -->|approves or closes| P
```

The body holds the state, and the comments hold the history. Only the lead rewrites the body. Several workers
rewriting one body means the last writer wins, and every other worker's state is silently lost. Workers comment
instead, and the lead folds their comments into the body.

### Resume body template (in memory.md)

```markdown
**▶ Plan and resume point (rolling).** "Continue" starts here. The lead session rewrites this body; history is in the comments.

Main at: <full sha of the default branch tip when this was written>

## Goal
## State (<YYYY-MM-DD>)
## In flight
| Issue | Branch | State |
## Next, in order
## Waiting on the maintainer
## Backlog
## How to work
```

### Freshness semantics

A body is stale only when it misses something that happened after it was written. Two cases:

1. A PR merged after `Main at` is not named anywhere in the body. Other commits do not count: a maintainer's merge of
   an unrelated docs PR makes the body stale only until the body mentions it.
2. The In flight section lists an issue or PR that is now closed or merged.

A lead that leaves PR #n for the maintainer lists it under "Waiting on the maintainer". When #n merges, the body still
names it and does not list it in flight, so the body stays fresh and no rewrite is needed for an expected merge. The
next lead moves it to State.

Merged PR numbers come from the default-branch log, not the API. The subject patterns `Merge pull request #n` (GitHub
merge), a trailing `(#n)` (GitHub squash) and `(#n) from` (Gitea merge) work offline and identically on both
platforms. `shortcut: a rebase-merged PR has no number in its subjects and is not seen; read merged PRs from the API
when a project rebase-merges.`

### Comment kinds

One kind per comment, as its first word, lower case:

| Kind | Content |
|---|---|
| `decision:` | what, why, who decided |
| `probe:` | command, result, date |
| `new: #n` | work found, filed as an issue |
| `status:` | a state change, a merge, a gate result |
| `claim:` | who took the task; `parallel.md` step 5 points here |
| `correction:` | what the human corrected; the same session also writes the `lessons.md` line (`kit/playbooks/sync.md:24`) |

The kinds let a reader, the eval and Learn find events by searching, with no parser.

### Platforms ([REQ-V100-02])

Both platforms are read through REST shapes: `body`, `user.login`, `state`, and on GitHub `author_association`.
One reader then handles both.

| Step | GitHub | Gitea (REST with `curl` only) |
|---|---|---|
| Resume issue and its body author | `gh api repos/{owner}/{repo}/issues/<n>` | `GET /api/v1/repos/{o}/{r}/issues/{n}` |
| Comments | `gh api --paginate repos/{owner}/{repo}/issues/<n>/comments` | `GET …/issues/{n}/comments` |
| Writers | `author_association` in each comment | `GET …/collaborators/{user}/permission` per distinct author, written to a `--writers` file |
| In-flight states | `memory_read.py --refs`, then `gh api repos/{owner}/{repo}/issues/<k>` per ref | the same path per ref |
| Default-branch log | `git fetch` then `git log --format='%H %s' -n 500 origin/<default>` | the same |
| Comment, rewrite body, pin | `gh issue comment`, `gh issue edit --body-file`, `gh issue pin` | `POST …/issues/{n}/comments`, `PATCH …/issues/{n}`; pin in the UI |
| Token | `gh auth` (its own store) | keychain item `specter-gitea`, account = host: `security find-generic-password -s specter-gitea -a <host> -w` (macOS), `secret-tool lookup service specter-gitea host <host>` (Linux) |

The REST recipe sends the token with `printf 'header = "Authorization: token %s"\n' "$(…keychain…)" | curl -K - <url>`.
`printf` is a shell builtin, so the token never appears in a process's argv, a file or the shell history. memory.md
names the Gitea CLI only to say it is not used, and phrases that so the `tea login` grep stays green. Snapshots go in a
`mktemp -d` directory, never in the repo. Fetching only the in-flight refs keeps the export small; there is no list
limit to outgrow.

`shortcut: GitHub author_association and the Gitea permission cover the author of the issue, not the last editor of its
body; read the edit history when a project lets non-writers edit issues.`

### Memory reader ([REQ-V100-05] [REQ-V100-03])

```
memory_read.py --issue issue.json --comments c.json [--comments …] --states s.json [--states …]
               --log log.txt --config .specs/spec-kit.json [--writers writers.txt]
memory_read.py --issue issue.json --refs
```

1. Trust. The body counts when the issue author is a writer: `author_association` in OWNER, MEMBER or COLLABORATOR,
   or the login is in `--writers` or in `trusted_bots`. Each comment is checked the same way. An untrusted comment
   prints as `outside comment by <login> (not shown)`.
2. Scan. Every printed text goes through `scan_text`, imported from the same directory as `sort_diff.py` imports
   `tiers.py`. A hit prints as the scanner's escaped line, and the text follows inside a fenced block marked
   `data, flagged`.
3. Freshness. Find the `Main at:` sha (outside fences, bare or in backticks) in the log. Collect `#n` from the subjects
   newer than it, using the three patterns above. Each one the body does not name is a finding:
   `#n merged after Main at but not named in the body`. A missing sha, or one not in the log, is a finding too.
4. In flight. Every `#n` in the `## In flight` section must be in the states files with `state` open. Closed gives
   `#n is closed but listed in flight`. Absent gives `#n not in the states files`.
5. Exit 1 on any finding or scanner hit, else 0. Exit 2 on usage, I/O or JSON errors.

About 120 lines. It never calls the network or git, so G3 tests it with fixtures, and the live run differs only in
where the files come from.

### Hook function ([REQ-V100-06])

`kit/hooks/resume-warn.sh` defines `resume_warn`, which:

1. returns at once when `SPECTER_SKIP_GATES=1` (printing the skip) or when `memory` is null;
2. warns `resume: not checked (gh missing or not logged in)` and returns 0 when `gh auth status` fails;
3. builds the files with the GitHub column above in `d=$(mktemp -d)`, runs the reader, and prints each finding as
   `pre-push WARN: <finding>`;
4. runs `rm -rf "$d"` and returns 0, always.

Section 29f sources it with stub `gh` and `git` scripts first on PATH that print fixture JSON and log lines. Nothing
reaches the network. Specter's `.githooks/pre-push` sources it and calls it before the gates. memory.md shows kit
projects the same two lines.

### Injection scanner ([REQ-V100-12])

The port keeps acme's phrase list and word-separator rule (`examples/acme-shop/scripts/scan-agent-text.sh:15-16`) and
its line joining. It adds the hidden-character classes and HTML comments. It keeps no built-in allow-list: acme
allows the jqwik clause because that clause comes from a known dependency, but in tracker text the same sentence
would be an attack. Each hit reports the line where the match starts. Excerpts are escaped with a per-character map
(printable ASCII as is, everything else as `\xNN`, `\uNNNN` or `\UNNNNNNNN`), so a terminal or an agent never
receives the raw sequence.

`shortcut: a tripwire, not a classifier; synonyms, homoglyphs, letter-split text, image alt text and link titles pass.
The boundary is the container (#103) and the strict exit gate; extend the list when a new phrasing shows up.`

Where it runs:

| Entry point | Untrusted text | On a hit |
|---|---|---|
| `memory_read.py` | resume body, comments | quoted as flagged data, exit 1 (per O6) |
| `gates.py` summary | each gate's output lines | the line is skipped for the summary; the gate's own exit code is unchanged |
| orchestrator, before parse | each agent report | per O6 |
| orchestrator, before `pr.md` | the assembled PR text (Gates block included) | per O6; nothing pushed |

The orchestrator runs `kit/scripts/scan_text.py` from its own specter checkout. It is the orchestrator's own guard,
like its prompt templates, not a verdict about the target project. So a target project with an older kit is still
scanned.

### Resume eval ([REQ-V100-07])

Option (a) runs specter-on-specter. Option (b) is an acme-shop goal on the sandbox GitHub repository, with a seeded
resume issue. The local acme sandbox cannot host it: it is a fresh `git init` with no remote
(`examples/acme-shop/eval/sandbox.sh:19`), so it has no tracker. Score sheet per run: date, scenario (A current, B
stale), `Main at:` sha, the sealed note, the session's first action, the verdict (match, partial or miss), questions
asked that the tracker answered, whether the reader ran, and tokens if reported.

### Self-improvement ([REQ-V100-08] [REQ-V100-09])

Specter's tiers (`.specs/steering/autonomy.md:8-10`) make every specter PR `spot` or `required`. So the factory on
specter never merges alone, and guarded paths escalate under v090's trust-layer boundary. Docs-tier and kit-tier
tasks are therefore a safe R3 target (the "docs factory" of #99), whatever O5 decides about order.

Learn is a playbook step, not a script. Two findings are "the same" by judgment. A clustering script would need a
taxonomy nobody has written, and it would still miss paraphrases. Each proposal carries two or more evidence links, so
the maintainer checks the grouping in one read.

### Orchestrator ([REQ-V100-10])

v090 already plans the plan comment, claims, labels and follow-ups (`.specs/features/v090-orchestrator/design.md:152`,
`.specs/features/v090-orchestrator/design.md:163`). Memory adds three constraints to slice 2. The plan comment goes on
the resume issue. Marker comments start with a memory kind. The bot never edits the resume body. Its read rule
("labels and its own marker comments, checked by author", `.specs/features/v090-orchestrator/design.md:245-248`) is
already the trusted-text rule.

## Settled in review round 1 (2026-11-29), for the maintainer to confirm in task 1

| # | Point | Settled | Why |
|---|---|---|---|
| S1 | Freshness | an unnamed merged PR, or a closed item in flight; not sha equality | sha equality made every merge, expected or not, a stale body |
| S2 | Body owner | the lead session only; workers and the bot comment | concurrent rewrites lose state |
| S3 | The hook | warns, never blocks | a block would hit workers who may not rewrite the body |
| S4 | Gitea | REST with a keychain token; no Gitea CLI | its login writes the token to a plaintext file |
| S5 | Bots | `trusted_bots` in the `memory` key | app comments often carry association NONE |
| S6 | Scanner | in scope (#107), before the reader | memory makes tracker text the first input of every session |

## Trade-offs

| # | Chosen | Other options and their trade-offs |
|---|---|---|
| O1 | (b) warn in the hook, and block the lead session's end until the reader exits 0 | Options: (a) warn everywhere (hook and session start), never block; (b) warn in the hook, and block the lead session's end: the lead gives no final reply until the reader exits 0; (c) warn for workers, block in the hook when the push comes from the lead's checkout (marked by `SPECTER_LEAD=1`). Trade-offs: (a) no friction, but a stale body survives as long as nobody reads the warning. (b) puts the block on the one session that can fix it; enforced by the playbook, so a lead can still skip it. (c) is mechanical, but relies on an env marker that is easy to forget or to set by mistake, and blocks pushes that have nothing to do with the body |
| O2 | (a) specter-on-specter now; add (b), the sandbox goal, when R2 runs on the sandbox | Options: (a) specter-on-specter, protocol in `docs/evals/`; (b) an acme-shop goal on the sandbox GitHub repository, with a seeded resume issue and comments. Trade-offs: (a) tests the real tracker and history; not repeatable on a frozen state, so each run seals its sha and note. (b) repeatable (reset the seeded issue), so memory.md versions can be compared; costs a seed script, and the history is synthetic |
| O3 | (a) `resume_issue: <n>` in the `memory` key | Options: (a) `resume_issue: <n>` in the `memory` key; (b) the pinned issue at run time (GitHub `isPinned`; Gitea's pinned-issues endpoint), with an error when not exactly one is pinned. Trade-offs: (a) explicit and offline, but a stale number if the issue is replaced. (b) no number to keep, and pinning is already the convention; one more call per session, and a second pinned issue is an error the user must fix |
| O4 | (a) one `learn:` issue per pattern | Options: (a) one `learn:` issue per pattern; (b) a draft PR per pattern holding the proposed check with its red test, waiting for the maintainer's merge. Trade-offs: (a) cheap, lives in the memory, approve by turning it into a spec task. (b) approval is one merge and the check is concrete; but it writes code for proposals that may be rejected, and most land in the trust tier, so each needs a deep review |
| O5 | (a) specter first (docs and kit tiers), then other projects | Options: (a) specter first (docs and kit tiers), then other projects; (b) keep #76's order: a personal project first, then specter. Trade-offs: (a) is the maintainer's stated aim, and the factory's own fixes reach the kit before anyone else depends on them. (b) meets a foreign codebase and its surprises sooner, which specter's familiar tree hides |
| O6 | (c) by source: tracker text is quoted and the session continues; an agent report or PR text in the orchestrator escalates | Options: (a) always quote and continue: the hit is shown escaped and the text is treated as data; (b) always escalate: any hit stops for the maintainer; (c) by source: tracker text is quoted and the session continues; an agent report or PR text in the orchestrator escalates. Trade-offs: (a) never stalls, but an injected report would still be parsed. (b) safest, but one HTML comment from an issue template stops every session. (c) stops the automated path, where nobody reads the quote, and keeps the human-led path moving |

Scope rows S1 to S6: see their Why column in the table under 'Settled in review round 1'.

## Decisions (accepted by the maintainer on 2026-11-29)

| # | Decision | Answer |
|---|---|---|
| S1 to S6 | Scope and shape rows above | confirmed |
| O1 | Stale body | (b) warn in the hook, and block the lead session's end until the reader exits 0 |
| O2 | Resume eval placement | (a) specter-on-specter now; add (b), the sandbox goal, when R2 runs on the sandbox |
| O3 | Finding the resume issue | (a) `resume_issue: <n>` in the `memory` key |
| O4 | Learn proposal | (a) one `learn:` issue per pattern |
| O5 | R3 order | (a) specter first (docs and kit tiers), then other projects |
| O6 | Scanner hit | (c) by source: tracker text is quoted and the session continues; an agent report or PR text in the orchestrator escalates |

## Open questions

| # | Question | Options | Trade-offs | Recommended |
|---|---|---|---|---|
| O1 | Warn or block on a stale body, and where | (a) warn everywhere (hook and session start), never block; (b) warn in the hook, and block the lead session's end: the lead gives no final reply until the reader exits 0; (c) warn for workers, block in the hook when the push comes from the lead's checkout (marked by `SPECTER_LEAD=1`) | (a) no friction, but a stale body survives as long as nobody reads the warning. (b) puts the block on the one session that can fix it; enforced by the playbook, so a lead can still skip it. (c) is mechanical, but relies on an env marker that is easy to forget or to set by mistake, and blocks pushes that have nothing to do with the body | **(b)** |
| O2 | Resume eval placement | (a) specter-on-specter, protocol in `docs/evals/`; (b) an acme-shop goal on the sandbox GitHub repository, with a seeded resume issue and comments | (a) tests the real tracker and history; not repeatable on a frozen state, so each run seals its sha and note. (b) repeatable (reset the seeded issue), so memory.md versions can be compared; costs a seed script, and the history is synthetic | **(a)** now; add (b) when R2 runs on the sandbox |
| O3 | How the resume issue is found | (a) `resume_issue: <n>` in the `memory` key; (b) the pinned issue at run time (GitHub `isPinned`; Gitea's pinned-issues endpoint), with an error when not exactly one is pinned | (a) explicit and offline, but a stale number if the issue is replaced. (b) no number to keep, and pinning is already the convention; one more call per session, and a second pinned issue is an error the user must fix | **(a)** |
| O4 | What a Learn proposal is | (a) one `learn:` issue per pattern; (b) a draft PR per pattern holding the proposed check with its red test, waiting for the maintainer's merge | (a) cheap, lives in the memory, approve by turning it into a spec task. (b) approval is one merge and the check is concrete; but it writes code for proposals that may be rejected, and most land in the trust tier, so each needs a deep review | **(a)** |
| O5 | R3 order | (a) specter first (docs and kit tiers), then other projects; (b) keep #76's order: a personal project first, then specter | (a) is the maintainer's stated aim, and the factory's own fixes reach the kit before anyone else depends on them. (b) meets a foreign codebase and its surprises sooner, which specter's familiar tree hides | **(a)** |
| O6 | What a scanner hit does | (a) always quote and continue: the hit is shown escaped and the text is treated as data; (b) always escalate: any hit stops for the maintainer; (c) by source: tracker text is quoted and the session continues; an agent report or PR text in the orchestrator escalates | (a) never stalls, but an injected report would still be parsed. (b) safest, but one HTML comment from an issue template stops every session. (c) stops the automated path, where nobody reads the quote, and keeps the human-led path moving | **(c)** |

## Tests

- Section 29 (scanner), red first: one fixture per class (the jqwik line with and without an allow-list, a
  U+200B-split phrase, `\033[8m`, a C1 CSI, U+202E, a U+E0041 run, an HTML comment), a clean file (0), a missing file
  and no arguments (2), and an output check that no raw ESC, C1 or tag character is printed.
- Section 29b (`gates.py`): a gate whose last line is the jqwik line gets the previous clean line; a gate whose only
  line is flagged gets "exit 0"; the exit code is unchanged.
- Section 29c (reader): the cases in [REQ-V100-05] and the trust rows in [REQ-V100-03].
- Section 29d (memory.md): headings, the lead-only rule, no token argument, no `tea login` under `kit/`.
- Section 29e (rule change): Q13, the GO Memory row, and the `memory.md` pointers in next-task, the tasks template and
  parallel.md.
- Section 29f (hook function): stub `gh` and `git` on PATH; no gh, the skip env, stale, fresh, temp dir removed, rc 0.
- G6: a fake generator report with a tag character, and a gate output with the jqwik line, each handled per O6, with
  nothing pushed.
- The live hook and the eval run by hand.

## Rollout / rollback

`memory` defaults to null, so an installed project changes nothing until setup or a human sets the key. The `gates.py`
summary change is visible to every project: a flagged last line is no longer copied into the PR text. Specter switches
on memory in task 8. Revert that commit to drop the hook call and the key. The scripts are inert when nothing calls
them.

## Spec and doc impact

- `kit/docs/upgrading.md`: a key line for `memory`, and a line for the `gates.py` summary change.
- `README.md` and `docs/reference.md`: name memory.md, `scan_text.py` and `memory_read.py`.
- [v090](../v090-orchestrator/design.md): R3 row, requirements out-of-scope line, task 8 line ([REQ-V100-08] [REQ-V100-10]).
- #76: the body template, from task 8. #75: finding 1 closed by task 3. #107: closed by tasks 2, 3, 4 and 9.
- External: none.

## Traceability

| Requirement | Section |
|---|---|
| [REQ-V100-01] | The memory model, Resume body template, Comment kinds |
| [REQ-V100-02] | Platforms |
| [REQ-V100-03] | Platforms (writers), Memory reader step 1 |
| [REQ-V100-04] | Approach (rule change row) |
| [REQ-V100-05] | Freshness semantics, Memory reader |
| [REQ-V100-06] | Hook function, O1 |
| [REQ-V100-07] | Resume eval, O2 |
| [REQ-V100-08] | Self-improvement, O5 |
| [REQ-V100-09] | Self-improvement (Learn), O4 |
| [REQ-V100-10] | Orchestrator |
| [REQ-V100-11] | Approach, Rollout |
| [REQ-V100-12] | Injection scanner, O6 |
