# Live probe of the box's permission mode

Shows what `--permission-mode` the box really runs, and whether `Edit` works on a non-ASCII path. Spec:
`.specs/features/v140-run1-fixes/design.md`, Task 3 (#307, #313). Run by hand, not by a gate.

## Run it (Nikos)

```
docker image inspect specter-box:0.2 >/dev/null     # built per orchestrator/README.md "Container runtime", step 1
export CLAUDE_CODE_OAUTH_TOKEN=$(security find-generic-password -s specter-factory-claude -w)
sh tests/live/box/permissions.sh > ~/permissions-$(date -u +%Y%m%d).txt 2>&1; echo "rc=$?"
```

It uses the egress probe's token and image handling, the orchestrator's own `egress.start` and `specter_run.box_cmd`, and the
generator's flags (`--allowedTools Read Edit Write Glob Grep Bash`). It never asks for `bypassPermissions` or
`--dangerously-skip-permissions`, and never prints the token. Each case costs one short `claude -p` call; scratch files
stay in `~/.specter-run/permprobe.*/`.

## The four cases and the output

`--permission-mode` `default` and `acceptEdits`, each asked to `Edit` an ASCII path (`docs/abc-e.png`) and a non-ASCII one
(`docs/αβγ-é.png`). One line per case:

```
default     non-ascii init.permissionMode='default' file_changed=False permission_denials=['Edit']
```

- `init.permissionMode`: what the CLI reports in its first event. A mode other than the one asked means a managed setting
  overrode it.
- `file_changed`: whether the `Edit` landed.
- `permission_denials`: tool names the result event lists as refused.

Exit 0: all four cases produced a result. Exit 1: a case did not run. Exit 2: the token, docker or the image is missing.
Post the output on the task's issue. Should a box report bypass applying, that is a policy gap for the account admin, never a
mode to adopt.
