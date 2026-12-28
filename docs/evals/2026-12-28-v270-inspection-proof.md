# Eval 2026-12-28: v270 proof, the Inspection manager's tool on its own story's PRs (#650)

REQ-V270-10 asks that from task 2 on, every task PR of this story is briefed with `inspection.py brief`, every re-review
with `--since`, every gates line filled by `gates-line`, and the story's follow-up issue assembled by `follow-up` and
filed with `track.py file`. Verdict: met for every task PR reviewed after the tool landed (#887, #896), and for the
follow-up issue. Not met for #762 (task 3): built out of order, it merged on 2026-12-21, six days before task 1's tool
(#881, 2026-12-27), so its briefs, its depth and its gates line were written by hand. That is hand step (e) below.

- Each of #650's five hand steps is now a tool step on #887 and #896: depth, scoped re-review, gates line, follow-up
  issue, and sorting blockers from notes.
- Five hand steps remain, each named below. Two come from merging main into a PR under review. One comes from a review
  quoting the very HTML it found. One comes from specter having no integration branch. One comes from building task 3
  before task 1.
- The follow-up issue is #902. No one wrote it by hand.

## The task PRs

The depth column is the tool's depth line. A full diff is review.patch, the PR against main. A fix diff is fix.patch,
the change since the last reviewed head, with the fix alone in brackets when a merge of main rode along.

| PR | Task | Round | Brief by | Depth | Full diff | Fix diff | Verdict | Gates line |
|---|---|---|---|---|---|---|---|---|
| #762 | 3 | all | by hand: the tool did not exist yet | - | - | - | CLEAN | by hand |
| #881 | 1 | 1 | the branch's copy (the tool under review) | deep, adversarial | 727 | - | BLOCKED | by hand |
| #881 | 1 | 2 | the branch's copy, `--since` | deep, adversarial | 931 | 453 | BLOCKED | by hand |
| #881 | 1 | 3 | the branch's copy, `--since` | deep, adversarial | 972 | 224 | CLEAN | by hand, then checked: `gates-line` gave the same line |
| #881 | 1 | re-stamp | the same reviewer, `git show --remerge-diff` of the CHANGELOG merge | - | - | - | CLEAN | by hand |
| #887 | 2 | 1 | main's copy (the first trusted brief) | deep, adversarial | 356 | - | BLOCKED | - |
| #887 | 2 | 2 | main's copy, `--since` | deep, adversarial | 448 | 312 (192) | BLOCKED | - |
| #887 | 2 | 3 | main's copy, `--since` | deep, adversarial | 491 | 1,469 (209) | CLEAN | `gates-line` |
| #896 | 4 | 1 | main's copy | deep, adversarial | 888 | - | BLOCKED | - |
| #896 | 4 | 2 | main's copy, `--since` | deep, adversarial | 983 | 979 (223) | CLEAN | `gates-line` |

What the rounds caught, each a real defect:

- #881: the brief had no Review block, then its empty blocker heading would have been read as an open blocker.
- #887: an advisory starting with a comment opener hid the rest of the issue, then a `<` after a list marker or an
  unclosed `details` tag mid-line did the same.
- #896: o16g lost its check that a posted body is cut at a line end.

Every brief made from main's copy picked deep, adversarial, because each PR touched the trust layer. Counting the fix
alone, a re-review read 23 to 49 % of the full diff.

## The follow-up issue

```
$ python3 kit/scripts/inspection.py follow-up --repo natsaros7/specter --integration main \
    --feature v270-inspection-manager --requirements .specs/features/v270-inspection-manager/requirements.md \
    --pr 762,881,887,896 > fu.txt
$ head -1 fu.txt > title.txt; tail -n +3 fu.txt > body.md
$ python3 kit/scripts/track.py file backlog --repo natsaros7/specter --title "$(cat title.txt)" --body-file body.md
#902: filed, column Backlog, label none
```

#902 holds 17 items:

- 12 advisories from #881, #887 and #896. #762's review predates the `### Advisories` part, so its three nits "left for
  a follow-up" were not read; they were added to #902 by hand, as a comment. The tool skips Notes by design.
- The requirements' 5 Out of scope bullets, as written.

5 of the 12 advisories repeat another item. The review shape asks for each advisory as a table row and again under
`### Advisories`, and the two texts never match. Filed as #903.

## Hand steps

| Step (#650) | v260, by hand | v270, by the tool | Left by hand |
|---|---|---|---|
| Review depth | the session picked a deep reviewer for guarded paths | `brief`'s depth line from `tiers.py`, run from main's copy | (e) below |
| Scoped re-review | the session wrote each re-review brief | `brief --since` writes fix.patch and quotes the open blockers | (a), (b) and (e) below |
| Gates line | each review's `rc PENDING` edited (#649) | `gates-line` from a `gates.py` run at the head | (e) below |
| Follow-up issue | #647 written by hand (15 items; 29 for v255) | `follow-up` plus `track.py file` (#902) | (c) below |
| Blockers from notes | the session sorted them | the reviewer sorts them into the shape's three parts; the reader takes advisories, never Notes | (e) below |

The hand steps left:

- **(a) A review that quotes a raw comment opener** (#887 round 2). The bar's line reader stops there, which is right:
  it fails closed. So `--since` could not read round 1's blocker. The session briefed from a copy with the opener
  written as an entity, and now tells each reviewer to write it that way (#886).
- **(b) A fix diff after a merge of main** (#887 round 3, #896 round 2). fix.patch is the last reviewed head to HEAD, so
  main's merged changes ride along: 1,469 lines against 209 for the fix alone. The session handed the reviewer the fix
  alone (#886).
- **(c) The PR list for `follow-up`.** specter's task PRs go straight to `main` with no integration branch, so
  `--pr 762,881,887,896` names them. That flag is this task's addition. A factory story passes its integration branch
  and needs no list.
- **(d) A CHANGELOG conflict on every move of main.** Each PR's entry conflicts with the next merge. #881 needed a
  re-stamp after its conflicted merge; later PRs merged main before their last round, so one review covered both.
- **(e) A task PR built before the tool.** #762 (task 3) was built and merged first, on 2026-12-21; the tool landed
  with task 1 on 2026-12-27. Its first brief, its two re-review briefs, its depth and its gates line were the session's,
  as in v260; the session sorted its findings, and its three nits reached #902 by hand. The wave order (1, then 2 and
  3) would have avoided it.

## Not in this eval

- The factory's own use of the tool at story close (task 4). Unit and shell cases prove it. A live run waits for the
  next factory story on another repo.
- Task 5's own PR. Its advisories reach the follow-up issue when `follow-up` runs again.
