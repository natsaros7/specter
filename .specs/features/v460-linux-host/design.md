# v460 The factory on a Linux host — Design

## Trade-offs: the App key's source ([REQ-V460-01])

`orchestrator/app-token.sh` keeps its four arguments, so every `platform.token_cmd` already written keeps working; the third
is now the key's item name in any store. It picks one source and signs the JWT with it:

| Order | Source | Format | Why there |
|---|---|---|---|
| 1 | `SPECTER_APP_KEY_FILE` | PEM file | the operator named it: a wrong file fails loudly, never falls through |
| 2 | `$CREDENTIALS_DIRECTORY/<item>` | PEM file | a systemd unit's `LoadCredential=<item>:<path>`; systemd sets the variable only for that unit |
| 3 | Keychain item `<item>`, Darwin only | base64 PEM on one line | the macOS backend as before |

A file source is checked before use: a regular file, not a symlink, owned by the caller, and `ls -ln`'s mode reads
`-r--------` or `-rw-------` (an `@` or `.` after it is an xattr or SELinux mark; a `+`, an ACL, is refused). `ls` is used,
not `stat`, because GNU and BSD `stat` take different flags. openssl reads a file key by path (`-sign <file>`), the path on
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

The proof runs on the `factory` Colima VM: Ubuntu 24.04.4, Docker 29.5.2, user `lima`, `HOME=/home/lima.guest`. The clone,
the factory's state folder (`~/.specter-run`) and the two secrets sit on the VM's own disk; only the GitHub remote and the
Claude API are shared with the Mac. Each finding and its fix is listed here as the run shows it.

## The docs ([REQ-V460-04])

The run docs name both paths side by side; the chores page adds a systemd user timer and a cron line next to the launchd
agent. A remote host's control room stays on 127.0.0.1: `ssh -N -L 8765:127.0.0.1:8765 <host>` reaches it.
