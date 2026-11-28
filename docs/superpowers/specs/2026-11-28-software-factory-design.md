# Software factory: design (2026-11-28)

Status: draft for the maintainer's approval (builder check done 2026-11-28). It amends the v090 orchestrator proposal
([requirements](../../../.specs/features/v090-orchestrator/requirements.md),
[design](../../../.specs/features/v090-orchestrator/design.md)); everything v090 already decides stays unless a section
below changes it. Research behind it: [2026-11-21 software factories](../../research/2026-11-21-software-factories.md)
and the 2026-11-28 follow-up summarised under "Evidence".

## Intent

The maintainer approves a plan once, then says "do feature X, Y and Z" and gets on with other work. The factory runs the
planner, generator and reviewer loop for each task, lands what the trust layer allows, and pulls the maintainer in only
for:

- a change in behaviour that the risk tier marks critical (Human `required`), or a security concern;
- merging those critical PRs (not every PR);
- the stop points v090 already lists (open DECISION, fix-round cap hit, disputed finding, trust-layer path, red tip).

Two costs the maintainer pays today must go away:

1. **Approval prompts.** On the corporate laptop every few steps of an agent session asks for an approval, which breaks
   focus. The factory must run without per-step approvals.
2. **Big reviews.** A large PR gets skimmed, not reviewed. Big PRs are mostly mechanical churn (a framework migration
   touching many files), sometimes a lot of real logic. The factory must make a skim safe, and shrink what needs a read.

## Goals

- G-a: one command per feature (`specter-run feature <name>`) runs every ready task to a PR, unattended, inside the stop
  points.
- G-b: zero permission prompts during a run; the safety boundary is the runtime, not a human clicking yes.
- G-c: the maintainer reads only hot spots and behaviour; mechanical churn is proven mechanical and folded away.
- G-d: no change merges with less human checking than the trust layer requires today.

## Non-goals

- No autonomous spec writing: plans and specs are still approved by the maintainer first (v090 REQ-V090-02).
- No new memory store: no vector index, no graph database, no agent writes to a personal vault.
- No GitHub Actions in specter itself (local-first rule); CI triggers stay a later, separate decision (v090 O6).

## Anti-goals (a failure even if it works)

- The factory merges a behaviour change or a security-relevant diff the maintainer never saw.
- Prompts are avoided by weakening a control instead of by isolating the run (for example, a broad allow rule on the
  host, or bypass mode outside a container).
- The maintainer gets more PRs to read than today, just smaller ones.
- Steering files grow until agents pay for context that doesn't help.

## Constraints

- Corporate laptop: endpoint scanners slow every process; Docker runs on Colima, which mounts only `$HOME`; few
  parallel processes, no polling loops; scanners are never disabled or bypassed.
- Whether the employer's policy allows Claude Code's prompt-free mode inside a container is **unknown**. The design
  works either way (see "Runtime").
- Work repositories stay on the work network; nothing runs in a cloud sandbox for them.
- Public repo: no private project names in specter's files, issues or docs.

## Approaches considered

| | Approach | Trade-off | Verdict |
|---|---|---|---|
| A | Runs in a container with prompts off inside it; scoped token; scripts do every platform write | No prompts; strong boundary. Depends on employer policy allowing it | **Picked** as the factory runtime |
| B | Runs on the host in auto mode with a tuned allowlist | Works today; prompts drop but don't vanish; boundary is the allowlist | **Picked** as the fallback and the quick win now |
| C | Cloud sessions | No laptop prompts; ruled out for work repos (network, data rules) | Rejected for work repos; fine for specter itself later |

For review scaling, the alternatives were "the maintainer reviews harder" (doesn't scale, rejected) and "AI review
replaces human review for all tiers" (breaks G-d, rejected). The picked approach shrinks and sorts what reaches the
maintainer.

## Design

### 1. Runtime: prompt-free by isolation (A), allowlist fallback (B)

- **Container runtime.** `specter-run` starts each agent dispatch in a container built from a small image (the agent CLI,
  git, python3, the project's toolchain image as a base, for example JDK 21). Mounts: the task's worktree read-write,
  nothing else of `$HOME`. Environment: v090's allowlist (the runner's model credential, `PYTHONDONTWRITEBYTECODE=1`,
  `TMPDIR`), no platform token. Network: the model API only where the container runtime allows egress filtering;
  otherwise documented as open, with no secrets inside to leak. Inside, the agent runs with permission prompts off.
- **Gate on policy.** The run configuration has `runtime: container | host`. `container` is used only after the
  maintainer records in the run configuration that the employer allows it (a dated line, like a Guardrails row). Until
  then `host` is the default.
- **Host fallback.** `host` runs the agent in auto mode with a project allowlist generated from past prompts (the
  `fewer-permission-prompts` pass, reviewed by the maintainer) plus the factory's own commands. Every prompt that still
  fires is logged in the run journal with the command, so the next allowlist review is data-driven.
- **Safe outputs.** In both runtimes agents never hold a platform credential. The orchestrator process (outside the
  container, its own identity per v090 O4) does every push, PR, label and comment, from files the agents wrote. This is
  v090 REQ-V090-07 unchanged; the container makes it physical.

### 2. Review scaling

Four mechanisms, all producing blocks in the PR text so the trust layer and the maintainer read the same record.

1. **PR size cap per tier.** The planner step splits a task that would exceed the cap for its expected tier into
   sub-tasks before dispatch. Recommended caps (run configuration, revisited after the first eval report): Human
   `required` 400 changed logic lines, `spot` 800, `none` the existing trivial cap. Mechanical lines (below) don't count
   toward the cap. The caps are the planner's split rule only: they never change `tiers.py`, whose own caps and line
   counts (whole diff) stay as they are. The expected tier comes from the paths the task's design section names; when
   it names none, the planner assumes `required`. A split is recorded in the journal and in each sub-PR's text
   ("part 2 of 3 of task 4"); `tasks.md` keeps the parent line, ticked when every part has merged. A finished diff over
   its cap is split once more; over the cap again, it escalates. *(Builder-check calls, 2026-11-28.)*
2. **Behaviour first.** Every PR opens with a `### Behaviour` block: the REQ ids it implements, what a user or an
   interfacing system would notice (or "nothing visible"), and the acceptance scenarios that prove it, with their gate
   result. The maintainer approves this block; the gates and the independent reviewer cover the code.
3. **Change sort.** A deterministic script (`kit/scripts/sort_diff.py`, stdlib) classifies each changed hunk:
   - *mechanical*: pure rename or move (git's rename detection), import-only, formatting-only (diff empty after the
     project's formatter or whitespace-insensitive compare), version bumps in build files, files matching the
     profile's generated-path globs, and recipe-driven rewrites where the PR names the recipe and the script can
     re-run it to the same result (for example an OpenRewrite migration recipe);
   - *hot spot*: any path the risk tier guards, plus security, auth, crypto, migrations, schema/contract files
     (`.proto`, OpenAPI, SQL migrations), and config that changes runtime behaviour;
   - *logic*: everything else.

   The PR gets a `### Where to look` block: hot spots listed first with file and line ranges, logic next, mechanical
   collapsed to a count plus the proof (recipe name and rerun result, or the classifier rule that matched). A hunk the
   script can't prove mechanical is logic, never mechanical (fail closed). The sort only ever *raises* checking: a hot
   spot in a PR labelled `none` blocks auto-merge (it waits as `spot`), and the reviewer's verdict table gets a
   `security` category whose blocker escalates to the maintainer whatever the tier. That is what "a security concern"
   means. The sort runs from the trusted base copy, like `tiers.py`. *(Builder-check calls.)*
4. **Skim calibration.** The existing `Human-Findings: <n>` line is kept per PR. After the merge, a revert or a bug
   traced to the PR within 30 days is recorded against it (by hand at first, in the eval report). The eval report
   compares findings caught at review with defects found later, per tier and per sort class. That says where the
   reviewer agent must tighten and where the maintainer can be pulled in less.

### 3. Agree on "done" before coding

Before the generator starts, the reviewer runner (other model family) turns the task's acceptance lines into a
numbered pass list (`done.md` in the task worktree, committed in round 0). The generator works to it; the review judges
against it item by item; any item failing is a blocker. A pass list the reviewer can't derive from the spec (vague
acceptance) is an escalation back to the spec, not a guess.

### 4. Hidden scenarios for high-risk tiers

The maintainer (or a planner session the maintainer reviews) writes them; agents in a run never do. They live outside the repo, in
a separate git repo under `$HOME/.specter-run/scenarios/<repo>/`, because a scenario anywhere in the project's git
history is readable by the generator through its worktree's object store. The orchestrator mounts them only into the
gate container, never into the generator's. They run as an extra gate on Human `required` tasks. The generator and the
PR's Behaviour block see only each scenario's name and pass/fail. First use: acme-shop's eval set. *(Builder-check
call on the location.)*

### 5. Short steering, checked for staleness

A `spec_lint` check reports steering and AGENTS.md files over a line budget (profile setting) and dead links or
citations in them. The board staleness check (#78) is the first case: commits for a feature with no board update.

### 6. Obsidian as a viewer (spike, not a feature)

The maintainer opens a repo as an Obsidian vault to browse specs, REQs and links; `.obsidian/` is excluded locally.
Agents never read or write a vault. If the graph proves useful, a later change can make the kit write REQ references as
markdown links so the graph fills in. The maintainer's work vault is never connected.

### 7. One command per feature

`specter-run feature <name>` keeps moving tasks until nothing more can move (every task is in a PR, escalated, or
waiting on an unmerged prerequisite), then prints what waits on the maintainer and exits. No polling: the next run
starts when the maintainer runs it again, or after merges. Slice 1 stays single-task (`task`); `feature` arrives with
v090 slice 3 (batches). *(Builder-check call.)*

## Order of work

1. Now, no build: the maintainer tunes the host allowlist (B) and asks whether prompt-free in a container is allowed.
2. The eval baseline (#35, #65), as v090 already requires before slice 1.
3. v090 slice 1 (offline, single task) with sections 1 (host runtime first, container behind the policy flag) and 3.
4. Section 2 (size cap, behaviour block, change sort) in slice 1's PR text, measured on the eval set; skim calibration
   from the first real reports.
5. v090 slice 2 (platform, sandbox repo), then section 4 on the eval set's high-risk goals.
6. Section 5 alongside #78.

## Decided by the maintainer (2026-11-28)

- The factory day: pick features after the plan is approved; be told only about critical behaviour changes and
  security concerns; merge only the critical PRs.
- No per-step approvals; try the container route, and tune the allowlist either way.
- Big PRs are mostly churn, sometimes logic: both the change sort and the size cap are in.
- Obsidian: try it as a viewer.
- `spot` PRs still wait for the maintainer's merge, read fast through the "Where to look" block; the factory keeps
  working on tasks that don't depend on them. `spot` auto-merge is not on the table.
- Claude only: no second vendor (cost, and the employer provides only Claude). This amends v090 O5: the reviewer is
  Claude in a fresh context on the highest model and effort the account offers (today Opus at max effort), never the
  implementer's session, with only the spec, the pass list and the diff as input. Fresh context is what fixes
  self-grading; a second family would add only uncorrelated blind spots, a smaller effect.
- Auto-merge (Human `none`) stays off for factory PRs while `ready.py` requires another model family. The eval set gets
  a planted-bug goal class: known defects seeded into otherwise-correct diffs, and the report counts how many the
  fresh-context reviewer catches. If it catches them reliably, a rule change (the maintainer approves it, as every
  trust-layer change) lets "fresh context, top model and effort" stand in for "other family" at the `none` tier only.
  `none` covers trivial diffs, so until then the cost is a few extra merges, not a different workload.
- The factory gets its own platform identity (v090 O4: yes). GitHub: a GitHub App installed on the target repos, write
  limited to `orch/*` by a ruleset. Work repos on Gitea: a dedicated bot user with a scoped access token, write on the
  repo, branch protection on the default branch requiring the maintainer's approval. Setup steps are in the plan.

## Left to the builder

- The container image layout and how egress is limited on Colima.
- The classifier rules' exact implementation, provided "unproven means logic" holds.
- File names and the run configuration format, within v090's layout (`orchestrator/`, never installed).
- Exact cap numbers (start from the recommended ones above).

## Evidence (2026-11-28 follow-up)

- Self-grading agents approve too easily; a separate evaluator with pre-agreed criteria fixed it (Anthropic,
  "Harness design for long-running apps").
- Holdout scenarios and fakes of third-party services (StrongDM software factory; unmeasured independently).
- Agents propose, deterministic jobs write (GitHub Agentic Workflows, safe outputs).
- AGENTS.md files raised cost over 20% without raising success; generated ones slightly hurt (arXiv 2602.11988).
- Agent PRs merge less often than human ones; docs and CI best, bug fixes worst (AIDev studies) — supports tiering.
- Plain markdown in git as agent memory held up against graph memory (Letta, vendor-reported); memory files are an
  injection surface (OWASP GenAI) — supports "no vault access for agents".
