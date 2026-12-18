# Scaling the factory: software first, then people, then hardware (2026-12-18)

For anyone who runs specter's factory (`orchestrator/`), on specter or on their own repo, and wants it to do more work
per day. It answers three questions in order: what to fix in the software, how several operators share one factory, and
what hardware to move to when one laptop is the limit. Measurements come from the factory's own journals (#656, #663);
prices and outside facts come from the sources at the end, as seen on 2026-12-18.

## 1. Where a task's time and money go

| What | Measured | Source |
|---|---|---|
| A gate round on specter, same 6-CPU box | 614 s before v262, **85 s** after (copy-in, sharded G6, guards on changed lines only) | #662 |
| A gate round on acme-shop | 35 s mean over 46 rounds | #656 |
| Builder dispatch | 30 to 40 s of model time; it used to sit 830 to 1494 s running the gates itself | #660 |
| Cost per task | acme $0.69, specter-self $1.16 (list price) | #656 |
| Spend by role (specter-self) | reviewer 38%, inspector 30%, generator 18%, planner 11%, builder 3% | #656 |
| Spend by token class | cache writes 61%, all of them 1-hour writes at 2x the input price | #663 |
| Runs that end without a PR | 27% of spend (28% on acme) | #663 |
| Fixed overheads | box start 1 to 1.6 s, first dispatch after 10 s, about 40 s of orchestrator gaps per run | #663 |

Two things follow. CPU was never the limit: a gate round took 800 s on 2 CPUs and 799 s on 6 before v262, because the time
went to repeated work and file access across the VM. Memory decides how many boxes run at once: each box asks for 4 to 8
GiB, and the factory VM on a 24 GiB laptop has 18 GiB.

## 2. Software levers, ranked

Do these before buying anything. Each one is measured or reproduced; the issue holds the numbers.

| Lever | Gain | Effort | Issue |
|---|---|---|---|
| Gate box gets its own CPU quota (`gate_cpus`): today it shares `box_cpus`, 2 in the shipped configs, so G6 never shards | about 140 s per gate round | S | #664 |
| 5-minute prompt cache in the box: our cached prompts are almost never read again across dispatches | about −23% of spend | S | #664 |
| Lean CLI: offer only the tools a role uses, no slash commands, no MCP | −6 to −9% of spend, no sleeping builders | S | #664 |
| Pass list on Sonnet, A/B on acme first | about −14% per specter task | S | #664, #370 |
| Skip the Maven cache copy where no Gates row runs Maven | 2 to 10 s per round | S | #664 |
| Start the review once the cheap rows pass, beside G3 and G6 | −44 s per green round | M | #656 |
| Reuse the pass list when a task is rerun on the same spec | −$0.07 and −25 s per rerun | M | #656 |
| Balance the G6 shards by time and split G3 | −16 to −18 s per round | M | #656 |
| Re-review only the delta, with the previous verdict | −$0.05 per specter task | M | #650 |
| Skip fix rounds that cannot succeed | one wasted round per doomed task | M | #133 |
| Gates by impact per task, full set at the story PR | most of a gate round on small tasks | M | #653 |

Three correctness fixes ride along in #664 because a factory that misreports costs a human's time: the runner's `model`
key must match the `--model` it runs, a network retry at the dispatch cap must escalate as `infra`, and platform faults
must escalate as `infra`, not as "unexpected". The maintainability audit on #110 ranks the rest. Its main point for
scale: the stations are 13 mixins that share state, and each new seat adds one. The first step is making `Workspace` an
owned object (#190, #638) before v260 and v270 add two more.

## 3. Get the most out of one Mac

- **Size boxes by role.** Agent boxes mostly wait on the model: 2 CPUs and 4 GiB are enough. The gate box does the CPU
  work: give it 6 or more CPUs once `gate_cpus` exists (#664). One key for both, as today, either starves the gates or
  wastes memory on agents.
- **Count boxes by memory.** Boxes at once ≈ (VM memory − about 2 GiB for the engine) ÷ box memory. An 18 GiB VM holds
  four 4 GiB boxes, or two at 8 GiB. Leave the host about 6 GiB for macOS and the operator's own work.
- **Copy files into the box; don't read them across the VM.** A bind mount through the macOS VM was 1.4x slower in our
  A/B, and up to 3x in outside benchmarks. The gate box copies in since v262; agent boxes still use a mount.
- **The container runtime matters less than the work.** Colima with `vz` and `virtiofs` (the factory profile today) had
  the fastest warm start of four runtimes on an M4 (0.29 s per short container). OrbStack was faster on bind-mount I/O and
  idle memory (1.0 GB against Colima's 2.2 GB), and Apple's `container` tool lighter still (0.3 GB) but slower to start a
  container (1.28 s). Since the factory copies files in, stay on Colima. Look at OrbStack only if idle memory becomes the
  wall, and check its licence for commercial use first.
- **One owner per VM.** Restarting or resizing the VM kills every running box; it happened once on 2026-12-18 while two
  sessions shared it. Until the factory starts and stops its own VM (#327), whoever resizes it tells the others first.
- **Endpoint scanners.** A security scanner that inspects every process start slows the shell-heavy suites on the host.
  Run gates in containers (`sh tests/gates.sh --docker`), and prefer Python over many short shell processes (#281).

## 4. Several operators, one factory

### What the code does today

- **Locks are files on one machine.** `workspace.lock` takes an exclusive `flock` under `~/.specter-run/locks/`: one per
  sandbox repo, one per organizer, one per task. Two runs on the same machine never take the same task. Two machines
  share nothing, so two operators on two laptops can pick the same task.
- **State is local.** Config, journals, work dirs, the board page and the factory App's key live in `~/.specter-run/`.
- **GitHub is the shared memory.** Plan issues, escalations, retro issues and PRs are where another session or person
  picks up. The plan issue (#76 for specter) holds the resume steps.
- **The board names one person.** "Waiting on Nikos" is hard-coded in `board_queue.py`; a team needs it from config.

### How to share it now, without code changes

Pick one of these per repo, and write the choice in that repo's plan issue.

| Model | How | Fits when | Watch out for |
|---|---|---|---|
| **A. One shared factory host** (recommended first) | The orchestrator, Docker and the App key live on one machine; operators reach it over SSH (for example Tailscale SSH with ACLs and session recording) | Two or more operators, one repo or a few | One OS user per operator, or a shared factory user with recorded sessions; the host's owner approves VM changes |
| **B. One factory per operator, disjoint stories** | Each operator runs their own laptop factory on stories they have claimed: assignee on the story issue, one operator per story, never two on one story | Operators in different time zones, or a repo per person | Shared branches (`main`, integration branches) still merge one at a time; the App key is copied to every laptop |
| **C. A lease on GitHub** (needs code) | The run adds a claim label and a comment with a nonce and a TTL, re-reads, and the earliest comment wins; a sweeper expires stale claims; long tasks renew | Many hosts, or the #210 service | A label is not a lock: the comment timestamp decides. It fits minute-scale work, not sub-second contention |

Rules that hold for every model:

1. **Claim before you start.** The story issue gets an assignee before the first run, and the plan issue says who runs
   what. A run never starts on a story someone else holds.
2. **Shared resources get a message first.** VM restarts and resizes, merging `main` into a story branch, and rewriting
   a shared branch. On 2026-12-18 two sessions shared one VM by message: one held its run for ten minutes while the
   other timed a gate round, and nobody restarted anything.
3. **Everything durable goes to GitHub.** Decisions on the issue, resume steps in the plan issue, evidence in the PR.
   Nothing lives only on one laptop or in one chat.
4. **The merge gate stays human, and it is the real limit.** Fleet reports from 2026 agree: 49 agents opened 44 PRs with
   a median of 29.6 hours to merge; a 15-worker fleet built a queue of 50 decisions; one person follows 3 or 4 parallel
   threads well. Add operators before agents, and size the review capacity before the box count.
5. **Know whose budget a run spends.** Each operator's runs count against their own Claude seat, or against the
   organisation's API tier when an API key is used. API tiers have monthly spend caps; past the cap every call returns
   429 until the next month. Cache reads don't count toward the input-token rate limit, so the cache settings in #664
   also raise throughput.

## 5. Scaling out on hardware

The factory bind-mounts local paths into its boxes, so its Docker engine must run on the same machine as the
orchestrator. A remote `DOCKER_HOST` resolves mounts on the remote host, where those paths don't exist. To use a bigger
machine, move the whole factory there (orchestrator, Docker, config) and let operators reach it over SSH. Per-task
sandboxes in the cloud need the orchestrator to clone or copy into the box instead of mounting, which is the #210 path.

| Option | Boxes at once (4 to 8 GiB each) | Cost, seen 2026-12-18 | Monitoring and debugging | Rollback | Fits when |
|---|---|---|---|---|---|
| **The laptop** (today) | 2 to 4 | none | the board page and journals on the laptop | none needed | one operator, a run at a time |
| **Mac mini or Mac Studio on the LAN** | 7 to 14 at 64 GB; 15 to 30 at 128 GB | Mac mini M5 Pro 64 GB about $2,700; Mac Studio M5 Max 128 GB about $5,100 | same tools as today, over SSH; still a VM in the way | move back to the laptop: same scripts | the team wants macOS, or an office box is allowed and a cloud host is not |
| **Linux box, own or rented** | 15 to 30 at 128 GB | Hetzner AX102 (128 GB) about EUR 104 a month; buying DDR5 RAM costs more in 2026 than a year earlier | native Docker: no VM, no file-sharing penalty, no desktop scanner; needs Linux upkeep | keep the laptop factory working; the box is a second host | two or more operators, or more than four boxes wanted |
| **Cloud VM on demand** | 7 to 15 at 64 GiB | AWS m7i.4xlarge (16 vCPU, 64 GiB) about $0.81 an hour | cloud logs and metrics; the VM is disposable | throw it away and rebuild from the image | bursty load: a few long runs a week |
| **Agent sandbox services** (E2B, Daytona, Modal, Fly) | per task | about $0.05 per vCPU-hour, billed while running | the vendor's console; per-task logs | per task by design | the #210 service: one sandbox per task, triggered from GitHub |
| **CI runners** (GitHub-hosted larger runners) | per job | 16-core Linux $0.042 a minute (about $1,800 a month if always on) | the Actions UI | per job by design | gates only, in bursts; needs the maintainer's OK (local-first rule) |

Two rules of thumb. Always-on load favours owning or renting a box: at 24 hours a day a 128 GB Hetzner machine costs a
fraction of the same capacity as sandboxes or runners. Tokens cost more than hardware: at $0.69 to $1.16 a task, 100 tasks
a month in tokens is about the monthly price of that box.

Before moving agent runs off the laptop, check your organisation's policy. Agents run with repository access and a
model login, and some organisations approve local containers only. A cloud host or a shared box may need approval of its
own: where it runs, who can reach it, and where the App key and logins are stored.

## 6. A path, with the trigger for each step

| Step | Do | Move on when |
|---|---|---|
| 0. Now | Land #664 (quick wins), then the M levers in section 2 by gain | gate rounds and dispatch costs stop dropping, and runs wait on memory |
| 1. One shared host | Move the whole factory to one Linux box (or a Mac mini if macOS is required); operators use SSH; one set of locks | a second regular operator, or more than four boxes wanted |
| 2. Leases and names from config | GitHub claims (model C), the board's names from config, per-operator config files | factories run on more than one host |
| 3. The team service (#210) | Event triggers from GitHub, one throwaway sandbox per task, run state off local files, budgets per team | several repos or teams, with review capacity planned |

## Sources

Factory measurements: #656 (factory performance), #662 (v262 evidence), #663 (sweep of `main` and audit), #664 (v263).

Outside sources, as seen on 2026-12-18:

- Container runtimes on macOS: [computingforgeeks four-runtime benchmark on an M4](https://computingforgeeks.com/?p=181884)
  (2026-11-30; on a shared host, so re-measure locally), [engineered.at, "Docker on macOS is still slow"](https://engineered.at/articles/docker-on-macos-is-still-slow),
  [OrbStack on its file system](https://orbstack.dev/blog/fast-filesystem), [Docker synchronized file shares](https://www.docker.com/blog/announcing-synchronized-file-shares/),
  [Colima FAQ](https://github.com/abiosoft/colima/blob/main/docs/FAQ.md).
- Remote Docker and bind mounts: [Docker bind mounts](https://docs.docker.com/engine/storage/bind-mounts/),
  [VS Code: develop on a remote Docker host](https://code.visualstudio.com/remote/advancedcontainers/develop-remote-host).
- Hardware and cloud prices: [Daring Fireball on the 2026 Mac mini and Mac Studio prices](https://daringfireball.net/2026/08/configurations_and_pricing_for_new_mac_minis_and_mac_studios),
  [Hetzner AX102](https://www.hetzner.com/dedicated-rootserver/ax102), [Hetzner price adjustment](https://docs.hetzner.com/general/infrastructure-and-availability/price-adjustment/),
  [AWS m7i.4xlarge](https://instances.vantage.sh/aws/ec2/m7i.4xlarge), [EC2 Mac instances](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-mac-instances.html),
  [GitHub Actions runner pricing](https://docs.github.com/en/billing/reference/actions-runner-pricing), [E2B pricing](https://docs.e2b.dev/faq/calculate-sandbox-price.md),
  [Fly on AI sandbox pricing](https://fly.io/learn/ai-sandbox-pricing/), [Tom's Hardware on DDR5 prices](https://www.tomshardware.com/pc-components/ddr5/32gb-of-ddr5-now-costs-usd375-minimum-ai-shortage-continues-to-squeeze-pc-building).
- Claude Code and the API: [headless mode](https://code.claude.com/docs/en/headless), [costs](https://code.claude.com/docs/en/costs),
  [monitoring usage](https://code.claude.com/docs/en/monitoring-usage), [devcontainer](https://code.claude.com/docs/en/devcontainer),
  [GitHub Actions](https://code.claude.com/docs/en/github-actions), [rate limits](https://platform.claude.com/docs/en/api/rate-limits),
  [prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching).
- Several operators: [labels as locks](https://agentpatterns.ai/workflows/labels-as-locks-pipeline/),
  [work attempts, leases and checkpoints for coding agents](https://dev.to/odrin/why-ai-coding-agents-need-work-attempts-leases-and-checkpoints-53k4),
  [GitHub Actions concurrency](https://docs.github.com/en/actions/using-jobs/using-concurrency), [Tailscale SSH](https://tailscale.com/kb/1193/tailscale-ssh).
- Agent fleets and their limits: [LaunchDarkly, "The Botfather"](https://launchdarkly.com/blog/the-botfather-from-developer-to-ai-crime-boss/),
  [Seibert, firstmate: 15 coding agents](https://us.seibert.group/blog/firstmate-15-ai-coding-agents-dark-factory),
  [Addy Osmani on parallel agents](https://addyosmani.com/blog/cognitive-parallel-agents/),
  [Simon Willison on parallel coding agents](https://simonwillison.net/2025/oct/5/parallel-coding-agents/),
  [21 agents on one codebase](https://dev.to/seakai/the-3-failure-modes-we-hit-running-21-ai-agents-on-one-codebase-p09).
