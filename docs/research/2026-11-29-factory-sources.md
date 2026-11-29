# Software factory sources, read 2026-11-29

What five outside sources say a software factory needs, and where specter stands. Read by a research agent; anything
marked unverified came from a secondary source.

| Source | Read | Core idea |
|---|---|---|
| Kiro, [Building a software factory around human attention](https://kiro.dev/blog/software-factory-human-attention/) | in full | Agents got faster at writing than humans at reviewing, so design around attention. Seven scheduled stages share a task board. The factory settles reversible choices and states them in the PR; it escalates only hard-to-reverse ones. |
| Will Larson, [Passing 100+ PRs in a week](https://lethain.com/passing-100-prs-in-a-week/) | in full | Approval speed was not the bottleneck: PR quality was. Agents write verification files, and he reviews those. Small changes get a streamlined path, config changes keep a human, and agents run on events. |
| Lauren Tan, on agent PRs at scale | secondary write-ups only; PR counts unverified | Effort goes into codebase quality, then static checks, then runtime and formal verification; prose rules are the thinnest layer. A repeated review comment becomes a lint rule. She reviews evidence (videos, traces), not diffs. |
| AWS Emulator team ([About Amazon](https://www.aboutamazon.com/news/aws/how-autonomous-ai-agents-built-aws-emulator)) | launch article; the "20M lines" figure unverified | Agent teams write tests, find issues and fix them, all checked against real AWS. A merge gate (build, standards, security, fidelity) carries the trust. Tasks are bounded. |
| [cursor/plugins pstack](https://github.com/cursor/plugins/tree/main/pstack) | README only | Playbooks and skills, adversarial multi-model review that keeps only proven findings, "prove it works" on the real artifact, and asking the human only about irreversible choices. |

## Where specter stands

| Practice the sources share | Specter |
|---|---|
| Humans review evidence and decisions, not diffs | Partial: Behaviour, Where to look, Gates and Review blocks. Missing: a list of the decisions the factory settled, and what was not run |
| Verify against the real thing | Partial: gates build and test in Docker. Missing: run the app and attach the evidence |
| Corrections become deterministic checks | Yes: every lesson ships as a kit tool. Missing: an automatic step that mines review comments |
| A strict merge gate carries the trust | Yes: tiers, `ready.py`, and a bot that can't approve or merge |
| Escalate only the irreversible | Yes: risk tiers and escalations |
| Small, bounded tasks | Yes: one PR per task, a size cap, and the planner splits big work |
| Accurate docs in the repo first | Yes, specter's core: as-built docs, `path:line` citations, the Drift Register |
| Event-driven, one shared team instance | Not yet: started by hand on one laptop |

Specter goes the same way as these sources, more slowly and on purpose, because it runs on a corporate laptop and
does regulated work. What none of the sources has: citations checked by a lint, a Drift Register, and autonomy that
each tier earns from merged history. The gaps are tracked in [#99](https://github.com/natsaros7/specter/issues/99).
