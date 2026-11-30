# R1 run 1 fixes (#65): evidence

Branch `fix/review-inputs` at `4287aab`. Home paths shown as `~`, temp dirs as `<tmp>`.

| File | What it shows |
|---|---|
| `e4-escalation-before.md` | E4's real `escalation.md` from run `20261130T090301-27849`: generic "fix the spec or the code", no proposal |
| `e4-escalation-after.md` | The same escalation re-rendered by the new `escalation.brief` from E4's own kept `gate-2.out` and `planner-fix-2.report.md` (no AI, no rerun): "Edit the spec" naming the failing cite, then the planner's Proposed fix, fenced |
| `escalation-fake-after.md` | A full fake run (`run.sh`, part 2) whose only gate is a red `G5 Citations` row: the brief the orchestrator writes after the cap |
| `reviewer-and-cite-transcript.txt` | `run.sh` output: part 1, the reviewer prompt names `inputs/review-0.report.md` and says it has no Bash tool, and the fake reviewer (`rv-show.sh`) reads that file; part 2, the journal's `escalated` action |
| `run.sh`, `rv-show.sh` | The script and fake reviewer that made them: `SPECTER_DIR=<checkout> sh run.sh` |

The `piped: true` change has no run evidence: selftest o11 covers it (`./mvnw ... \| tail`, quoted pipes, `\|\|`, `\|&`).
