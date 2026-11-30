# #127 track.py and #137 provenance.py (branch feat/track-provenance, f931255)

- `track-audit.txt`: `--audit` against the real board, read-only. One mismatch: #76 sits in In progress with no status label.
- `track-dry-run.txt`: two `--dry-run` moves. The reads are real; the writes are printed and not run.
- `provenance-real.txt`: seven merged PRs. #126 fails (its body has no "Reviewed at" line). #140 fails (df5dac2 came after the
  review and is not a merge). #143, #148 and #152 pass on the clean-merge-of-main carve-out. #138 passes, because its
  body's SHAs match its head; the script reads only the body, not the review file.
- `selftest-red-green.txt`: sections 31 and 32 fail without the scripts, then pass with them.
- `gates.txt`: `sh tests/gates.sh --docker`, every gate rc=0.
