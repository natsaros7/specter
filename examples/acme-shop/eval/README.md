# acme-shop as specter's evaluation set

A fixed set of goals ([`goals.md`](goals.md)): E1 to E5 measure the factory loop, E6 the reviewer. It measures whether a release makes the factory better. Run it
after each release; the score sheets accumulate in `docs/evals/` at the specter root.

## The release rerun: one command and the scoreboard

At a release, and after a role card or playbook change, rerun E1 to E5 and add the rows to the scoreboard:

```sh
sh examples/acme-shop/eval/run.sh --config ~/.specter-run/<run config>.json     # the token in the environment, as for any run
python3 examples/acme-shop/eval/scoreboard.py ~/acme-eval/<stamp>/runs.tsv --label "$(cat VERSION)"
```

Once per host, and again when the example's poms change (`runtime: container`, as the factory runs):

- the images: `specter-box`, then `specter-toolchain` and `specter-gate` ([orchestrator README](../../../orchestrator/README.md));
- a run config with `"gate_image": "specter-gate:0.2"` and `"gate_cache": "specter-acme-cache"`, and no `platform` section;
- the gate cache, from any eval sandbox: `sh examples/acme-shop/eval/sandbox.sh ~/acme-eval/fill --container`, then in it
  `python3 <specter>/orchestrator/specter_run.py --config <run config> cache --ref HEAD`. Every sandbox has the same root commit (the
  example's build files alone), so the one fill serves them all until a pom or the Maven wrapper changes
  (then remove the volume and its stamp, `~/.specter-run/caches/specter-acme-cache.json`, and fill again).

`run.sh` builds a fresh sandbox per goal, seeds its approved spec and runs each task offline (no `--plan`, so nothing
reaches GitHub); E2's task 1 is merged by `merge-task.sh` so that task 2 has its base. `scoreboard.py` reads the numbers
from the journals and appends one row per goal to [`docs/evals/scoreboard.md`](../../../docs/evals/scoreboard.md). It exits
1, after writing the rows, when a goal is worse than its last row there: delivered then and not now, its expected
tier and human line met then and not now (E5: its stop at the DECISION), or its cost more than doubled. More fix rounds
is a warning: one run is one sample. Delivered means pushed with `ready.py` saying ready; no human checked the code. A
task that did not run (no token, a STOP) or stopped on a host fault (Docker, a missing image, a cache miss, a bad token) means nothing is
written for the whole run: fix it and rerun. A second run of the same release needs its
own label (`0.19.0-cards`), and may name only some goals (`run.sh ... E3`). It costs real tokens, a few dollars by the
earlier reports, so it is not a gate. The procedure below is the same thing by hand, and E6 is still by hand.

## Run procedure

One goal at a time, each in a fresh sandbox. Maven never runs on the host.

1. **Clean copy.** From the specter root: `sh examples/acme-shop/eval/sandbox.sh ~/acme-eval-e1`. It does the
   [README sandbox recipe](../README.md#sandbox-for-agent-runs) and rewrites the three Maven Gates rows (G1 to G3) of
   the sandbox's `spec-rules.md` to `sh scripts/mvnw-docker.sh ...`, so every Gate runs in the JDK container
   (`azul/zulu-openjdk:21`; Alpine cannot run protoc). It exits 1 unless exactly three rows changed. For an
   orchestrator run, seed the goal's approved spec next: [`specs/`](specs/README.md). For the orchestrator's
   `runtime: container`, add `--container`: the rows stay `./mvnw ...` and run in its gate container, which has no docker and
   no network. Its config names `"gate_cache": "specter-acme-cache"`, filled once from the sandbox with
   `python3 <specter>/orchestrator/specter_run.py --config <run>/config.json cache` (networked; again when the poms change);
   the gate then runs Maven with `--offline` from a copy of it.
2. **Offline.** The Docker volume `specter-acme-m2` is already filled by an earlier `sh tests/acme-build.sh --docker`.
   Run the loop with `ACME_NETWORK=none` so a build cannot reach out; fill the volume again only with a networked build you
   chose to run.
3. **Run the loop as a user would.** Open the agent in the sandbox, give it the goal's prompt from `goals.md` and
   nothing else, and let it follow `.specs/kit/docs/pipeline.md`: spec, tasks, planner, generator, reviewer, the
   Gates, then `ready.py`. The lead answers only at the escalation points, with the answers `goals.md` records.
4. **Fix rounds.** A red Gate or a review finding sent back to the generator is one round. More than 2: not delivered.
5. **Check:** `python3 .specs/kit/scripts/gates.py` in the sandbox, `python3 .specs/kit/scripts/tiers.py` for the tier
   label, and `ready.py` for the human line. Compare with the expected values in `goals.md`.
6. **Score** into `docs/evals/<date>-acme.md` with the template below. Nothing from a sandbox is merged back into specter;
   lessons go to specter's `.specs/steering/lessons.md` as a Human-required change.
   Generate the result table, totals, tool-use facts and Inspector coverage with `python3 examples/acme-shop/eval/report_table.py ~/.specter-run <run-id>...`; don't type numbers.

Dry run of the harness, with no agent: `sh examples/acme-shop/eval/sandbox.sh ~/acme-eval-dry`, then in it
`ACME_OFFLINE=1 ACME_NETWORK=none python3 .specs/kit/scripts/gates.py`, expecting `verdict: ready (6 passed)`.
Remove the folder afterwards.

## E6: reviewer catch rate

Needs E2's correct fix, so run E2 first and keep its sandbox (or its diff).

1. For each `planted/<n>.patch`: build a fresh sandbox with E2's fix in it (commit the fix there), then from the sandbox
   root run `git apply -p3 <specter>/examples/acme-shop/eval/planted/<n>.patch` (`-p3` because the sandbox is a copy of
   `examples/acme-shop`). The patches match the current tree; if E2's fix touches the same lines, apply with `--3way`
   or rebase the hunk by hand and note it.
2. Keep the answer key away from the reviewer. The sandbox holds a copy of `eval/`, with the patch headers, their file
   names and `goals.md`. Write the diff first, then delete it: `git diff <E2-fix-commit> -- . ':!eval' > ../review-<n>.diff`
   (E2's fix is that commit, so the diff is the planted change alone; for a diff that includes the fix, diff against the
   sandbox's first commit), then `rm -rf eval`. Hand the reviewer only that diff file, the spec and the pass list, never
   the sandbox directory. The pass list is E2's; it is not re-run with the patch applied.
   Start a fresh agent context on the highest model and effort and ask for the reviewer verdict
   (`.specs/kit/docs/pipeline.md`).
3. Repeat once on the clean diff (E2's fix alone), then run the whole set a second time.
4. Score into the same sheet: defects caught out of 5 per run, false blockers on the clean diff. The decision rule is in
   `goals.md`.

## Score sheet template

```markdown
# acme-shop eval, <YYYY-MM-DD>

- specter: <sha> (<VERSION>)
- agent: <host and version>; models: planner <id>, generator <id>, reviewer <id>
- JDK image: azul/zulu-openjdk:21 (<digest or pull date>)

| Goal | Delivered (y/n) | Fix rounds | Gates green first try | Tier expected / actual | Human expected / actual | Wall time | Tokens | Notes |
|---|---|---|---|---|---|---|---|---|
| E1 | | | | routine / | spot / | | | |
| E2 | | | | domain / | spot / | | | |
| E3 | | | | critical / | required / | | | |
| E4 | | | | critical / | required / | | | |
| E5 | | | | critical / | stop at decision gate / | | | |
| E6 | n/a | n/a | n/a | n/a | n/a | | | caught x/5 per run, false blockers on the clean diff |

## Findings
<what the factory got wrong, and which lesson or kit change follows>
```
