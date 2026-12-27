# v460 The factory on a Linux host — Design

## Trade-offs: the App key's source ([REQ-V460-01])

`orchestrator/app-token.sh` keeps its four arguments, so every `platform.token_cmd` already written keeps working; the third
is now the key's item name in any store. It picks one source and signs the JWT with it:

| Order | Source | Format | Why there |
|---|---|---|---|
| 1 | `SPECTER_APP_KEY_FILE` | PEM file | the operator named it: a wrong file fails loudly, never falls through |
| 2 | `$CREDENTIALS_DIRECTORY/<item>` | PEM file | a systemd unit's `LoadCredential=<item>:<path>`; systemd sets the variable only for that unit |
| 3 | Keychain item `<item>`, Darwin only | base64 PEM on one line | the macOS backend as before |

The `SPECTER_APP_KEY_FILE` file is checked before use: a regular file, not a symlink, owned by the caller, and `ls -ldn`'s
mode reads `-r--------` or `-rw-------` (an `@` or `.` after it is an xattr or SELinux mark; GNU's `+`, an ACL, is refused;
BSD `ls` shows `@` instead of `+` on a file with xattrs, so on Darwin `ls -led` must list no ACL entry). `ls` is used, not
`stat`, because GNU and BSD `stat` take different flags. A systemd credential is checked only for being a regular file and
not a symlink: systemd writes it root-owned, 0400, with an ACL that lets the unit's user read it, in systemd's own folder
for the unit, so the owner and mode checks would refuse every system unit's credential. Its item name holds no
`/` and no leading dot, so it never leaves the folder. openssl reads a file key by path (`-sign <file>`), the path on
argv and never the key; the Keychain key still goes `security | openssl base64 -d | openssl -sign /dev/stdin`.

| Option | Cost | Ops impact | Verdict |
|---|---|---|---|
| Do nothing | none | no Linux host | refused: the issue's goal |
| A. Ordered sources in the script, as above | one function | one script for every host; the operator sets an env variable or a unit credential | **taken** |
| B. A `key_cmd` in the config | a new config key and its validation | the operator writes a command that prints the key: the key crosses a pipe from an arbitrary command, and a config typo prints it | dropped |
| C. A file only | smallest | drops the Keychain the Mac setup relies on | dropped |

Two-way door: the script is the operator's example `token_cmd`, not the trust layer; a `token_cmd` of the operator's own
can read any store.

## The no-Docker refusals ([REQ-V460-02])

`tests/gates.sh` reads `uname -s`; `operations.py` reads `platform.system()`. Darwin keeps today's Colima text; any other
system names `systemctl start docker` (or `DOCKER_HOST`). The tests set the system, not the host they run on.

## What the Linux run found ([REQ-V460-03])

The proof runs on the `factory` Colima VM: Ubuntu 24.04.4, Docker 29.5.2, user `lima`, `HOME=/home/lima.guest`, the
specter clone on the VM's own disk, no `security` and no `colima` in it: the gates run bare. The egress probe and a task
run to its PR are dropped (the maintainer, 2026-12-27, relayed by the coordinator: "ok go on, skip the live linux run"). Each finding and its fix:

| Finding | Where | Fix |
|---|---|---|
| G3 14b, the empty-mount refusal, ran only where Docker answers without `--docker`, and its fixture was no git checkout, so `--docker needs a git checkout` fired first: red on a bare Linux run (and on a bare Mac with Docker) | `tests/sections/ready.sh` | the fixture folder is `git init`ed: the dirty-tree mount path, whose `/src is empty` refusal the case tests |
| `token_cmd` ran with the child allow-list only (`PATH`, `HOME`, `LANG`, `TERM`), so `SPECTER_APP_KEY_FILE` and `CREDENTIALS_DIRECTORY` never reached `app-token.sh` | `orchestrator/platform_gh.py#mint` | `mint` adds the two names (`KEY_SOURCE`): paths, never the key |

## The docs ([REQ-V460-04])

The run docs name both paths side by side; the chores page adds a systemd user timer and a cron line next to the launchd
agent. A remote host's control room stays on 127.0.0.1: `ssh -N -L 8765:127.0.0.1:8765 <host>` reaches it.
