# v171 Merge bar hardening — Design

Trust-layer work: `kit/scripts/` (guarded) and the bar that decides what merges. Built by hand on the deep tier on
`story/bar-hardening/integration`, with a deep adversarial review; the maintainer merges the story PR to `main`.

## Approach ([REQ-V171-01] to [REQ-V171-06])

| Where | What |
|---|---|
| `kit/scripts/ready.py#walk` (moved from `pr_body.py#lines`), `ready.visible` | One document-order walk that stops at an ambiguous opener; `visible` joins its lines and reads other line breaks as spaces ([REQ-V171-01]) |
| `kit/scripts/pr_body.py#lines`, `#check` | Calls `ready.walk` with its fill markers; an ambiguous opener is one `html:` finding, the other rules unchanged ([REQ-V171-01] [REQ-V171-06]) |
| `kit/scripts/merge_bar.py#cleanup` | Each listed PR's head or base checked; the remote tip read from the protected read ([REQ-V171-02] [REQ-V171-03]) |
| `kit/scripts/merge_bar.py#merge`, `#main` | Any exception at or after the merge call is exit 3 ([REQ-V171-04]) |
| `tests/merge_bar_test.py` (G3 33b) | Every case, red first ([REQ-V171-01] to [REQ-V171-04]) |
| `.specs/steering/project-profile.md`, `kit/playbooks/parallel.md`, `CHANGELOG.md` | The docs ([REQ-V171-05]) |

**The walk ([REQ-V171-01]).** The walk moves into `ready.py` as `walk(text, marks=None)`, because `pr_body.py` imports
`ready.py` and not the other way round; `pr_body.lines(text)` becomes `ready.walk(text, MARKS)`. `visible(text)` joins the
walk's lines with `\n` and maps the other `splitlines` breaks (`\v`, `\f`, `\x1c` to `\x1e`, `\x85`, U+2028, U+2029) to
spaces: `ready.block` and `ready.check_review` split the result with `splitlines()`, and GitHub breaks lines only on
`\n` and `\r`. `human_findings` keeps reading the raw text with `splitlines()` (wider is the safe side there).
`provenance.py` reads the body through `ready.visible`, so it is fixed with no change of its own.

**Ambiguous openers fail closed (reviews of 7132b10 and 05aeac4).** GitHub hides text behind a `<!--` inside an HTML
block, and HTML blocks also start behind `>` and list markers, use cmark-gfm's own tag list (`source` in, `search` out),
and end `<?` at the first `>`. Round 1 emulated that parser and leaked both ways: hidden Gates blocks that provenance
accepted, and shown BLOCKER items that the check skipped. So the walk does not emulate it. It hides only what is safe to
read either way: a fence, a `<!--` at 0 to 3 spaces that does not close on its line (up to the first line holding
`-->`, as at `7132b10`), and a comment closed on its line. Anything else that may open a hidden region is
**ambiguous**: an unclosed `<!--` anywhere else (behind `>`, a list marker or a tag, or mid-line), a `<?`, `<!X` or
`<![CDATA[`, a line that starts with a tag (other than `<!--`) or sits in a run of such lines whose comment pairs differ
when read with and without code spans (raw HTML reads no code span, markdown does; a line that starts with `<!--` is
raw for certain and read that way), and a fence opened in a run of lines that started with a tag (up to a blank line,
or `</pre>` and the like). The walk stops there with the row
`(n, ready.AMBIGUOUS)`. `visible` drops everything from that row, so provenance finds no Gates block after it and
refuses ("found 0"); `pr_body.check` returns one finding, `html: line N: a comment opener GitHub may hide; close it on its
line or quote it in a code span`, and reads nothing else, so nothing past it can pass; `fill` refuses such a file.

A false refusal is the price, and it is cheap: bodies come from the template, which has no such opener, and the fix is to
reword (close the comment on its line, or quote the opener in a code span, as #425 did). #424's "a mid-line `<!--`
followed by a blank line" is now such a refusal: GitHub shows that line, but the walk no longer reads past it. The round-1
shortcut (a mid-line `<!--` closed later in the same paragraph read as text) is gone with it.

`pr_body.lines` against v170's, over the tests/pr_bodies fixtures, every string literal of the test file and 100,000
random strings (101,525 inputs): 21,487 differ. 19,968 now stop at an ambiguous opener (the rows before it unchanged in
19,937); 1,325 read a line that starts with `<!--` as raw HTML (a pair through a code span is cut); 194 cut a closed pair
in the rest of a comment's last line. No other input changed, and the fixtures keep their findings, except the two v170
cases that pinned a mid-line opener as text (B1, B3), which now give the `html:` finding.

**The filters ([REQ-V171-02]).** A `head=` PR counts when `head.ref` is the branch and `head.repo.full_name` is the repo
(case-insensitive); a `base=` PR is retargeted when `base.ref` is the branch. A skipped PR is safe both ways: one that
does not use the branch as its head is not closed by the DELETE, and one not based on it needs no retarget.

**The remote tip ([REQ-V171-03]).** The protected read (`GET branches/<ref>`) already returns `commit.sha`. When it is not
the merged head, the bar keeps the branch like a protected one: no retarget (the stacked PRs stay on a branch that still
exists), no DELETE, no local delete, exit 0. The local branch's upstream still exists, so the audit's gone check passes it.
A 404 there has no sha; the retargets and the DELETE run as before.

**Exit 3 ([REQ-V171-04]).** `merge()` wraps its `land()` call, and `main()` wraps the audit after a merge, each in an
`except (Exception, KeyboardInterrupt)` (Ctrl-C would otherwise exit 130) that prints the error and returns 3. Before
`land()` nothing changes: a `Fail` is exit 2 and any other
exception is Python's own exit 1.

### Known gaps

- Deferred to #443 (review of c8d95d1), all present at `dd61260` and `7132b10`: an indented `<!--` inside a list item, a
  fence closed on a closer GitHub reads as content, and `CODE` masking spans that are not code. The root cause: the bar
  trusts the body's Gates block as written; the lasting fix is a gates result recorded outside the body.
- `shortcut:` a push after the protected read and before the DELETE still loses the branch: the window holds the read,
  the `base=` list call, each retarget PATCH and the DELETE. GitHub's REST DELETE takes no expected sha; a lease delete
  (`git push --force-with-lease=<ref>:<head> origin :<ref>`) would close it. Upgrade if a lost push is ever seen.
- #436 item 3: provenance reads the body with `gh pr view` and the check over REST; an edit to B and back to A during the
  run lets provenance judge B while A merges. The head stays pinned.
- #436 item 5: the inspector card does not say that a list item naming required fixes fails the check, or that only the
  first table cell is read for blocker.
- #436 item 6: `fill` and `check` accept `- reviewed at:` under a `### Findings` heading, where provenance cannot see it.
- #436 item 7: a merge call that times out with a still-unmerged re-read exits 1, though GitHub might finish the merge.

## Trade-offs

| Call | Taken | Rejected, and why |
|---|---|---|
| Where the walk lives | `ready.walk`, called by `pr_body.lines` | `ready.py` importing `pr_body.py`: a circular import (`pr_body` imports `ready`); two copies: the drift #424 is |
| A push after the merge | keep on the protected read's sha | a lease delete with `git push`: needs git credentials the REST-only bar does not use |
| Hidden HTML | refuse an ambiguous opener (fail closed) | emulating cmark-gfm's HTML blocks: round 1 did, and leaked both ways (containers, its tag list, `<?` ends) |
| Exit 3 | one `except (Exception, KeyboardInterrupt)` around `land()` and one around the audit after a merge | a flag set at the merge call: global state for the same result |

## Tests

G3 section 33b (`python3 tests/merge_bar_test.py`, in the worktree and in a copy without `.git`); then G1 to G4 and G6
(`python3 kit/scripts/gates.py --specs .specs`, rc captured).

## Rollout / rollback

Installs with the kit on the next release. Revert the story merge to undo.
