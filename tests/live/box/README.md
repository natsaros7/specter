# Live probe of the box's permission mode

Shows whether `Edit` of a `.sh` under `tests/sections/` is refused in the box while `.py` and `.md` edits go through (run 2).
Spec: `.specs/features/v160-run2-fixes/design.md`, Task 2 (#307). An agent runs it, not a gate.

## Run it (an agent, on the maintainer's OK)

```
docker image inspect specter-box:0.2 >/dev/null     # built per orchestrator/README.md "Container runtime", step 1
export CLAUDE_CODE_OAUTH_TOKEN=$(security find-generic-password -s specter-factory-claude -w)   # macOS
export CLAUDE_CODE_OAUTH_TOKEN=$(cat ~/.specter-keys/claude-token)                         # Linux: a 600 file
sh tests/live/box/permissions.sh > ~/permissions-$(date -u +%Y%m%d).txt 2>&1; echo "rc=$?"
```

It uses the egress probe's token and image handling, the orchestrator's own `egress.start` and `core.box_cmd`, and the
the Builder's flags (`--allowedTools Read Edit Write Glob Grep Bash`). It never asks for `bypassPermissions` or
`--dangerously-skip-permissions`, and never prints the token. Each case costs one short `claude -p` call; scratch files
stay in `~/.specter-run/permprobe.*/`.

## The nine cases and the output

All under `--permission-mode acceptEdits`, the builder's `--allowedTools`, asked to `Edit` one file (run 2: only `.sh` files
under `tests/sections/` were refused). Files: `tests/sections/x.sh`, `x.sh`, `tests/sections/x.py`, `x.md`, each in a git
worktree whose `.git` does not resolve in the box and in a plain dir (8 cases), plus `tests/sections/x.sh` in a plain dir
without `Edit` in `--allowedTools`. One line per case, then a `verdict:` line:

```
worktree sh-sections edit_allowed=True  init.permissionMode='acceptEdits' tool_use={'Edit': 1} file_changed=True permission_denials=[]
```

- `init.permissionMode`: the mode the CLI reports first; another one than asked means a managed setting overrode it.
- `tool_use`: tool names with counts; a changed file without `Edit` here was not an `Edit`.
- `file_changed`, `permission_denials`: whether the edit landed; tool names the result lists as refused.
- `verdict`: exit (i), (ii) or (iii) of the design's Task 2, a heuristic the session acting in the seat confirms on #307.

Exit 0: all nine cases produced a result. Exit 1: a case did not run. Exit 2: the token, docker or the image is missing.
Post the output on #307. Should a box report bypass applying, that is a policy gap for the account admin, never a mode to adopt.
