# v460 The factory on a Linux host — Requirements

Status: Done 2026-12-28 (feat/892-linux-host); the live run of REQ-V460-03 dropped (the maintainer, 2026-12-27, relayed by the coordinator: "ok go on, skip the live linux run")
Tracker: #892. Size M: the App key's source, the no-Docker refusals, what a run on Ubuntu 24.04 with plain Docker shows,
the run docs.

## Why

The factory runs only on macOS. `orchestrator/app-token.sh` reads the GitHub App's private key from the macOS Keychain
(`security`), the one hard macOS call in the code; the refusals for a missing Docker name only `colima start factory`; the
run docs say "macOS only" and start Docker in Colima. The maintainer wants the factory on any machine, a Linux VPS first:
Ubuntu 24.04, plain Docker, a personal GitHub App and a personal Claude token. macOS with Keychain and Colima stays, as one
backend.

## User story

As the maintainer, I want to run the factory on a Linux host with plain Docker, its secrets in files only my user reads, so
that a VPS runs stories as my Mac does.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V460-01] | `app-token.sh <app-id> <installation-id> <key-item> <repo-name>` SHALL read the App's private key (PEM) from the first source set: the file `SPECTER_APP_KEY_FILE` names; else `$CREDENTIALS_DIRECTORY/<key-item>` when that file exists and the item holds no `/` and no leading dot (a systemd credential); else, on Darwin only, the Keychain item `<key-item>` (base64 PEM, as before). With none, it SHALL exit 2 naming the three. The `SPECTER_APP_KEY_FILE` file SHALL be a regular file, not a symlink, owned by the caller, with no group or other permission bits and no ACL; a credential SHALL be a regular file, not a symlink, its owner and mode left to systemd (root, 0400, an ACL for the unit's user). Else exit 2 naming the file and why, without falling through to another source. The key SHALL never be on argv, in a repository file or in the output. `token_cmd` SHALL get `SPECTER_APP_KEY_FILE` and `CREDENTIALS_DIRECTORY` in its environment, and no other variable beyond the child allow-list. | G6 o13 (`app_token_test.py`): a 600 or 400 PEM file signs (the JWT verifies against its public key); 644, 640, 604, 660, a symlink to a 600 file, another owner (an `id` stub), an ACL (an `ls` stub printing `+`, and on macOS a real `chmod +a`) each exit 2 and name the reason; a credential signs whatever its mode and owner, a symlinked one is refused, and the items `../evil` and `.hidden` never read a file; with neither set and `uname` not Darwin, exit 2 naming the three; a fake `security` on PATH with `uname` Darwin signs from base64 as before; curl is a stub that reads the header on stdin, and no argv of any child holds the key. G6 o13 (`platform_test.py` MintEnvTest): the two names reach `token_cmd`, another set variable does not. |
| [REQ-V460-02] | When no Docker answers, `tests/gates.sh --docker` and the run's preflight (`orchestrator/operations.py`) SHALL name the host's own fix: on Darwin `colima start factory` as today, elsewhere `systemctl start docker` (or `DOCKER_HOST`). | `orchestrator/tests/operations_test.py` PreflightTest (G6 o30): the refusal with `platform.system` Darwin and Linux, each its own text; o30n expects the text of the host it runs on. |
| [REQ-V460-03] | Specter's gates SHALL run bare and green on Ubuntu 24.04 with plain Docker and no macOS tool on the path, from a clone on the host's own disk. What breaks there SHALL be fixed in the code that assumed macOS, and each fix listed in design.md. Amended 2026-12-28: the egress probe and a task run to its PR, with the secrets in 600 files, are dropped (the maintainer, 2026-12-27, relayed by the coordinator: "ok go on, skip the live linux run"); the run docs give that path untested on Linux. | Bare `sh tests/gates.sh` on the factory VM (Ubuntu 24.04.4, Docker 29.5.2, no `security`, no `colima`): G1, G2, G3, G4 and G6 rc 0, in the PR's Evidence; main at b1f44395 was red there on G3 14b. |
| [REQ-V460-04] | The run docs SHALL give the Linux path next to the macOS one: Docker (`systemctl`) beside Colima, the App key and the Claude token in 600 files (or systemd credentials) beside the Keychain, a systemd timer and a cron line beside launchd for the chores, and an SSH tunnel to reach the control room on a remote host's 127.0.0.1:8765. Review: `docs/run-the-factory.md`, `docs/factory-config.md`, `docs/guardrails.md`, `orchestrator/README.md`, `tests/live/box/README.md`, `tests/live/egress/README.md` and `kit/docs/chores.md` (which already had the cron line) hold both paths; `git grep -i "macos only"` finds no doc line. |

Out of scope: a provisioning script for a VPS, Docker rootless mode, other Linux distributions than Ubuntu 24.04 (they
likely work; the proof is on 24.04).
