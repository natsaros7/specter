# Project profile

status: active

| Question | Answer |
|---|---|
| Layout | One repo. The kit is `kit/`; `install.sh` copies it into a project's `.specs/kit/`. |
| Stack | Markdown, POSIX sh, Python 3.8+ stdlib only. No dependencies, no network. |
| Gate | `tests/selftest.sh`, then both `spec_lint.py --specs .specs` runs (see the [router](../README.md)). |
| REQ prefix | Per feature, e.g. `REQ-V020-NN`. |
| Branching | Trunk + tags: short `feat/`/`fix/` branches merged `--no-ff` into `main`. A story has an integration branch `story/<story>/integration` (the bot's will be `orch/<story>/integration`) and task branches `story/<story>/task-<n>`; task PRs merge into it at the bar through the kit's merge bar, `kit/scripts/merge_bar.py`, and the Maintainer merges the final story PR to `main` with a merge commit. Between releases `VERSION` on `main` reads the next release with `-dev` (`0.15.0-dev`). A release closes a `CHANGELOG.md` section, sets `VERSION` from `X.Y.Z-dev` to `X.Y.Z`, refreshes `docs/overview/`, and gets an annotated `vX.Y.Z` tag and a GitHub Release, whose text is the last part of the release PR's body, below the empty `<!-- pr_body:fill -->` pair `pr_body.py skeleton` prints (`main_bar.py` fills that pair in place; a body without one gets its Gates and Review block appended at the end, under the text); the next commit on `main` sets the next minor's dev label. |
| Cost | Free: no GitHub Actions, no paid APIs. |
