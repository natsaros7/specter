# Lessons ledger

Every review finding and post-mortem gets one row here the first time it is found (#251). The row says what the
lesson is and what now catches it. Each finding takes the strongest layer that fits:

1. **Scripted check** (preferred): a source lint, a G6 sweep or a guard mutation. Generic checks go in `kit/scripts/`, so
   every repo gets them. Orchestrator-only checks go in `orchestrator/` and run in G6.
2. **Checklist line**, from the builder security checklist (#136), when no script can see the trap. The row then says why.
3. This ledger, so no lesson lives only in a chat.

Checks named below:
- **sweep**: G6's closing secret sweep, in `orchestrator/selftest.sh`. Every Python process the selftest starts records
  each child's argv (`orchestrator/fakes/rec`), and each run keeps its stdout, stderr and journal. No fake secret value
  may appear in any of them.
- **srclint 1, 2, 3**: `orchestrator/srclint.py` rules, run in the G6 section `lint`.
- **guard (case)**: a `# guard:` line that `kit/scripts/guards.py` removes in G6 (an `if` gets `False and`, so its branch is dead), so the named case must turn red.

| Finding (PR) | Lesson | Check or checklist line |
|---|---|---|
| A broad `except Exception` swallowed a STOP and turned it into an escalation (#249) | STOP wins and exits 3. A broad handler re-raises `Halt` and `Stop` first, or says why it cannot meet them | srclint 1. The existing handlers now either re-raise them first or carry a `# noqa: BLE001 - <reason>`, including #249's own escalation post, which re-raises Stop only |
| A token could reach an argv. o13 recorded argv in one test only (#241) | A secret never goes on argv, in output or in the journal. Test it by recording, not by reading the code | sweep. It covers every run in G6, not only o13 |
| A child env built from `os.environ` would hand the token to the child (#241) | Build child envs from an allow-list, never from `os.environ` or a copy of it; a call with no `env=` inherits it all | srclint 2: `os.environ`, `.copy()`, `dict(...)`, `{**...}`, a dict union with it, a comprehension over it or a name assigned one, and a `subprocess` call with no `env=` unless its line says `# noqa: env - <reason>`. It found `_git`'s `{**os.environ, ...}` and `_lint`'s bare call (the repo's own spec_lint saw the box token); both now use `ENV_ALLOW`. The board's `gh project` call keeps the user's env, with a reason. Builder checklist 2 |
| `write=False` passed outside the platform adapter skips the STOP check and the journal (#241) | Writes are guarded by default; only named reads opt out | srclint 3. task.py's PR lookup moved into `Platform.prs`; the listed read helpers are `_list`, `prs`, `remote_sha` and `stopped`. Builder checklist 5 |
| Builders said a protection was "not shown red alone" (#246, #249) | Each protection gets a test that turns red when that protection alone is removed | guards.py. Marked: the platform write guard (o13), the `api()` allow-list (o16a), the under-tier halt (o5), the leak tripwire and the in-review refusal (o14). Builder checklist 8 |
| A reviewer below the label's tier reviewed anyway (#245, fixed in #250) | Refuse the run before the review when the reviewer's tier is below the label's | guard (o5) on the under-tier halt |
| A secret added in one round and removed in the next was still in the pushed history (#246) | Scan every pushed commit's patch with `--text --no-ext-diff --no-textconv`, never the net diff | guard (o14) on the tripwire's refusal, plus o14's undo case. Builder checklist 3 stays: a script cannot tell whether a *new* outbound path scans per commit |
| The open-PR lookup had to match the bot's own login, with or without `[bot]` (#246) | A lookup matches the bot's own author (is_bot) plus the full marker key | guard (o14) on the in-review refusal of any other state. Builder checklist 6 covers new lookups |
| A human-only signal (a label removed, a PR closed, an approval) was trusted without checking who sent it (#233) | Check the actor against `platform.maintainers`, never the bot; read every event page and take the newest | Builder checklist 4. Not scriptable: which events are human-only, and where the actor sits in each payload, is platform meaning that a lint cannot read. A missing check looks the same as one that is not needed |
| A refusal was matched on its status code alone (#244) | Match a refusal on its reason text, never on a bare status code | Builder checklist 6. Not scriptable: a grep for status codes flags every honest exit-code check. Only a reader knows which call can fail for two reasons with one code |
| A decision table had no row for an unexpected state (#233) | Every decision table ends in a catch-all row that escalates and writes nothing | Builder checklist 9. Not scriptable: the tables are if-chains and prose, so a lint cannot know whether the listed states cover the domain |
| Platform calls in list form (`p.gh("pr", "merge")`) can escape a string grep (#136 checklist) | Allow-list methods and routes. The source grep must catch the list forms | o13's source grep, proved on each form first, and guard (o16a) on `api()`'s method and route allow-list (#249), selector `ORCH_SELFTEST_ONLY=o16 O16_CASE=a`. Builder checklist 7 |
| Inherited credential helpers could answer for the bot (#136 checklist) | Credentials are scoped to their host and purpose; reset inherited helpers and config | o13's planted helper case. Builder checklist 2 covers new credential uses |
| A secret could leak through an error, a traceback or the box (#136) | A secret never goes in an error, a traceback or the box | sweep covers run output and journals. Builder checklist 1 stays for the box: G6 has no real box to sweep |
| Test cases leaked state into the next case (#136) | Restore state per case, so cases do not pile up | Partly scripted: guards.py first runs each case alone, with nothing removed, and a case that is red alone fails there. Builder checklist 8 covers the rest |
