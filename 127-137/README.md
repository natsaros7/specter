# #127 track.py and #137 provenance.py (branch feat/track-provenance, f931255)

- `track-audit.txt`: `--audit` against the real board, read-only. One mismatch: #76 sits in In progress with no status label.
- `track-dry-run.txt`: two `--dry-run` moves. The reads are real; the writes are printed and not run.
- `provenance-real.txt`: seven merged PRs. #126 fails (its body has no "Reviewed at" line). #140 fails (df5dac2 came after the
  review and is not a merge). #143, #148 and #152 pass on the clean-merge-of-main carve-out. #138 passes, because its
  body's SHAs match its head; the script reads only the body, not the review file.
- `selftest-red-green.txt`: sections 31 and 32 fail without the scripts, then pass with them.
- `gates.txt`: `sh tests/gates.sh --docker`, every gate rc=0.

## Fix round (e5f6c73, 4e5597a, 6d0237b), after the deep review

- `fix-track-live.txt`: #167, a throwaway issue, moved by real gh writes through backlog, progress, review, waiting,
  blocked and done, with its labels and board column read back after each step, then closed. Every move exits 0.
- `fix-track-live-1-bug.txt`: the first live run. Every label edit exited 2 with "printed no JSON" after both writes had
  landed: `gh issue edit` prints the issue URL. The fake gh printed nothing, which hid it. Fixed in 6d0237b.
- `fix-blockedby-shape.txt`: the `blockedBy` JSON that `--audit` now reads, probed on the sandbox repo.
- `fix-provenance-real.txt`: the same merged PRs now all FAIL, #138 among them: none carries the kit's `### Gates` block,
  only a prose gate line (#138's named one `--only G4` run). That is C1 working; it is also why every specter PR from
  here on needs `gates.py`'s block and a `- reviewed at:` item.
- `fix-selftest-red-green.txt`: the new section 31 and 32 cases, each red against f931255's scripts, then green.
- `fix-gates.txt`: `sh tests/gates.sh --docker` at 6d0237b: G1, G2, G3, G4 and G6 rc=0, exit 0.
