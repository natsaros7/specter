# v340 Onboard a repo for the factory — Design

One script, `orchestrator/onboard.py` ([REQ-V340-01] [REQ-V340-02] [REQ-V340-04]), four JSON templates in `orchestrator/rulesets/`
([REQ-V340-03]), and the token mint moved out of `Platform.token` into `orchestrator/platform_gh.py#mint`, so the run and
the onboarding mint the same way (an empty directory as cwd, only the exit code and line count reported).

## Decisions (the builder's, for review)

- **Two identities.** The App's token only proves the install (`gh api repos/<repo>`). Labels and rulesets go through
  the maintainer's own `gh` login: the App has no Administration permission, by design, so it cannot write a ruleset,
  and `Platform.api`'s route list stays as it is.
- **Matched by name, never edited.** A same-named ruleset is `ok` whatever its rules; nothing is deleted. That keeps the
  command safe to rerun on any repo.
- **Labels come from `organize.LABELS`**, the four the organizer checks for; no new constants.
- **The config's repo must be the repo named** (exit 2): `token_cmd` mints for the config's installation, so another repo
  would check the wrong install.

## Tests

`orchestrator/tests/onboard_test.py`, run by G6 o13 (`orchestrator/tests/sections/platform.sh`), patches
`subprocess.run` with a fake gh that keeps the repo's labels and rulesets in memory and records each argv and the
`GH_TOKEN` it got. No gh or token command runs.
