# v530 The control room from any browser — Design

Sign-in, the filter and the tunnel's key are trust questions: tasks 1 to 3 are reviewed deep.

## Approach

```mermaid
flowchart LR
    B[Browser] -->|HTTPS| P[Caddy on the web server]
    P -->|socket| L[login container, named GitHub logins]
    L -->|socket| T[SSH tunnel, opened by the factory host]
    T --> V[filter: GET / and /v]
    V --> R[specter_run.py serve]
```

| Where | What | Serves |
|---|---|---|
| `orchestrator/remote/settings.py` (new) | Reads and checks the env file, never by sourcing it, and fills the templates. Stdlib only | [REQ-V530-01] [REQ-V530-02] [REQ-V530-07] |
| `orchestrator/remote/remote.env.example` (new) | Every setting with a made-up value and one line on what it does | [REQ-V530-01] |
| `orchestrator/remote/web.sh` (new) | On the web server: `setup`, `login`, `remove`. User, SSH rule, folders, site file, login container | [REQ-V530-02] [REQ-V530-04] [REQ-V530-06] [REQ-V530-07] [REQ-V530-08] |
| `orchestrator/remote/factory.sh` (new) | On the factory host: `key`, `start`, `remove`. The filter and the tunnel as systemd services, and a `serve --repo` service when the file names a repository | [REQ-V530-03] [REQ-V530-04] [REQ-V530-08] |
| `orchestrator/remote/templates/` (new) | The site file, the filter, the compose file, the SSH rule, the units | [REQ-V530-01] |
| `orchestrator/board_live.py`, `orchestrator/specter_run.py` | `serve --repo owner/name`: the model is cut to one repository before it is rendered, with its own pid file | [REQ-V530-05] |

**Settings.** `NAME`, `ADDRESS`, `GITHUB_USERS`, `WEB_HOST`, `WEB_HOST_KEY`, `FACTORY_IP`, `ROOM_PORT`, `VIEW_PORT`, `SITES_DIR`, `SITES_MOUNT`, `PROXY_CONTAINER`
(empty: run an own Caddy), `REPO` (empty: every repository; with one also `FACTORY_USER` and `SPECTER_DIR`, for its service). `NAME` prefixes every user, unit, socket, cookie and container, so two
installations never share one. The same file is copied to both hosts.

**The login.** oauth2-proxy with its image pinned by digest. It decides by GitHub login, never by email address, and keeps no GitHub token in its cookie.
It runs as a user of its own in the tunnel user's group, so the tunnel's key can't put another socket in the login's place.

**The tunnel's SSH rule.** `restrict,port-forwarding` on the key with the factory host's address, and for its user no sessions, stream sockets in
the remote direction only, `PermitListen none` and `PermitOpen none`. `AllowTcpForwarding no` can't be used: OpenSSH 9.6 then refuses the socket too.

**One repository.** The cut happens on the server, not in the page, because a hidden story is still in the HTML. What names no repository is left out:
showing too little is a nuisance, showing another project's text is a leak.

## Trade-offs

- A second server instead of a port on the factory host: nobody who isn't signed in reaches the machine that holds the factory's keys.
- GitHub sign-in instead of an own identity server: a maintainer has the account, and there is no user database to look after.

## Tests

- `orchestrator/tests/remote_test.py` (new, G6): settings, rendering, refusals.
- `orchestrator/tests/one_repo_test.py` (new, G6): `--repo`.
- `tests/live/remote/` (new, by hand, not a gate): both scripts on a throwaway Ubuntu container with a stand-in for GitHub, for every line above that says "live test".

## Rollout / rollback

Nothing changes until a maintainer runs the scripts. `remove` on both hosts takes an address away.
