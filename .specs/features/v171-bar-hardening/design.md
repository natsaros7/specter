# v171 Merge bar hardening — Design

Trust-layer work: `kit/scripts/` (guarded) and the bar that decides what merges. Built by hand on the deep tier on
`story/bar-hardening/integration`, with a deep adversarial review; the maintainer merges the story PR to `main`.

## Approach ([REQ-V171-01] to [REQ-V171-06])

| Where | What |
|---|---|
| `kit/scripts/ready.py#walk` (moved from `pr_body.py#lines`), `ready.visible` | One document-order walk; `visible` joins its lines and reads other line breaks as spaces ([REQ-V171-01]) |
| `kit/scripts/pr_body.py#lines` | Calls `ready.walk` with its fill markers; its rules are unchanged ([REQ-V171-01] [REQ-V171-06]) |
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

The walk's one shortcut stays (`pr_body.lines`' comment): a mid-line `<!--` that closes on a later line of the same
paragraph is read as text, though GitHub hides it. It cannot hide a forged Gates block from ready: a `### ` heading and a
`- ` list item each interrupt a paragraph, so GitHub renders them, as the walk does.

**The filters ([REQ-V171-02]).** A `head=` PR counts when `head.ref` is the branch and `head.repo.full_name` is the repo
(case-insensitive); a `base=` PR is retargeted when `base.ref` is the branch. A skipped PR is safe both ways: one that
does not use the branch as its head is not closed by the DELETE, and one not based on it needs no retarget.

**The remote tip ([REQ-V171-03]).** The protected read (`GET branches/<ref>`) already returns `commit.sha`. When it is not
the merged head, the bar keeps the branch like a protected one: no retarget (the stacked PRs stay on a branch that still
exists), no DELETE, no local delete, exit 0. The local branch's upstream still exists, so the audit's gone check passes it.
A 404 there has no sha; the retargets and the DELETE run as before.

**Exit 3 ([REQ-V171-04]).** `merge()` wraps its `land()` call, and `main()` wraps the audit after a merge, each in an
`except Exception` that prints the error and returns 3. Before `land()` nothing changes: a `Fail` is exit 2 and any other
exception is Python's own exit 1.

### Known gaps

- `shortcut:` the protected read and the DELETE are two calls: a push between them still loses the branch. GitHub's REST
  DELETE takes no expected sha; a lease delete (`git push --force-with-lease=<ref>:<head> origin :<ref>`) would close it.
  Upgrade if a lost push is ever seen. The window is now the two calls, not the whole cleanup.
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
| Exit 3 | one `except Exception` around `land()` and one around the audit after a merge | a flag set at the merge call: global state for the same result |

## Tests

G3 section 33b (`python3 tests/merge_bar_test.py`, in the worktree and in a copy without `.git`); then G1 to G4 and G6
(`python3 kit/scripts/gates.py --specs .specs`, rc captured).

## Rollout / rollback

Installs with the kit on the next release. Revert the story merge to undo.
