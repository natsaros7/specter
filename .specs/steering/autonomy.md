# Steering — Autonomy profile

What agents may do on specter without a human. Editing this file is always a human-tier change.

## Tiers
<!-- Least autonomous last: a file takes the lowest row a glob matches. AGENTS.md is a guarded path (tiers.py), so it sits in trust, not kit as the design had it. -->
| Tier | Paths | Reviewer | Human |
|---|---|---|---|
| docs | `docs/*` `README.md` `CHANGELOG.md` `examples/*` `.specs/features/*` | standard | spot |
| kit | `kit/*` `GO.md` | standard | required |
| trust | `kit/scripts/*` `install.sh` `tests/*` `.github/*` `.specs/steering/*` `AGENTS.md` | deep | required |

`Human: required` (the kit and trust tiers) is evaluated on the final story PR into `main`, not on each task PR into the story's
integration branch. Trust-layer sign-off is decision A (#343). Planned (the approved design names it): built by hand on deep, never by
the factory, inspected deep and adversarially, recorded by the Board, first under the final PR's "Where to look". Unplanned: a tripwire,
a hard stop to the Maintainer. Today `ready.py` still asks for the human on every task PR (#335).

## Guardrails
<!-- Only true rows. An admin can bypass both main rulesets, so they bind the factory's bot and every non-admin, not the maintainer. -->
| Guardrail | Enforced by | Verified |
|---|---|---|
| No direct or force push to the default branch | rulesets "main: PR and 1 approval" and "main: only admins update (O9)"; admins bypass | 2026-12-30 |
| Gates run on every pull request into main | `.github/workflows/gates.yml`, a required status check of "main: PR and 1 approval"; the local pre-push hook runs them earlier and `--no-verify` skips only that | 2026-12-30 |
| An agent job triggered by untrusted text runs read-only, without secrets | no agent job; the one workflow (`.github/workflows/gates.yml`) has `contents: read` and the repo holds no Actions secret | 2026-12-30 |
| Scheduled chores run from a clean clone | no chores, checked this profile has no Chores section | 2026-11-24 |

## Evidence
| Tier | Window (days) | Min merged | Max reverted % | Max escaped % | Max human-caught % |
|---|---|---|---|---|---|
| docs | <days> | <n> | <%> | <%> | <%> |
