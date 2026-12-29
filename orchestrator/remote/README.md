# The control room's web address

What is installed where, and why it is built this way. The steps to set it up, change it and take it away are in the
guide: [watch from any browser](../../docs/run-the-factory.md#watch-from-any-browser). The spec: `.specs/features/v530-remote-control-room/`.

```mermaid
flowchart LR
    B[Browser] -->|HTTPS| P[Caddy on the web server]
    P -->|socket| L[login: the GitHub logins you name]
    L -->|socket| T[SSH tunnel, opened by the factory host]
    T --> V[filter: GET and HEAD of / and /v]
    V --> R[specter_run.py serve, loopback only]
```

## The files here

| File | What |
|---|---|
| `remote.env.example` | Every setting, with a made-up value and what it does. One copy per address |
| `settings.py` | Checks that file, never sources it, and fills `templates/`. `python3 settings.py check <env file>` tries a file without installing anything |
| `web.sh`, `factory.sh`, `lib.sh` | The two halves, one per server, and what they share |
| `templates/` | What gets installed: the site, the login, the filter, the SSH rule, the services |

## What an address installs

`<NAME>` is the one in the env file. Two addresses share nothing but the web server's Caddy.

| Host | What | Where |
|---|---|---|
| Web server | The login container `control-room-<NAME>-login`, its compose file and `login.env` with the secrets (mode 600) | `/opt/control-room/control-room-<NAME>/` |
| Web server | Two system users without password or shell: `cr-<NAME>` for the tunnel, `cr-<NAME>-login` for the login | |
| Web server | The SSH rule for the tunnel's user | `/etc/ssh/sshd_config.d/10-control-room-<NAME>.conf` |
| Web server | The site file and the login's socket | `SITES_DIR/<NAME>.caddy`, `SITES_DIR/<NAME>/` |
| Web server | Without `PROXY_CONTAINER`: one Caddy for all addresses, `control-room-proxy`, which goes with the last address | `/opt/control-room/proxy.yml` |
| Factory host | The services `control-room-<NAME>-view` (the filter) and `control-room-<NAME>-tunnel`, and with `REPO` also `control-room-<NAME>-room` | `/etc/systemd/system/` |
| Factory host | The user `cr-<NAME>`, the tunnel's key, the web server's host key and the filter's rules | `/etc/control-room-<NAME>/` |

## Why it is built this way

- **A second server.** Nobody who isn't signed in reaches the machine that holds the factory's keys, and that machine opens no port.
- **GitHub signs in.** A maintainer has the account, and there is no user database to look after. The login decides by GitHub login, never by email address.
- **Looking only.** The filter runs on the factory host, so a mistake on the web server can't let **Stop the line** through.
- **A key that can do one thing.** The tunnel's key works from `FACTORY_IP` only. It gets no shell and no port, and it can't write where the login's
  socket is. `AllowTcpForwarding no` would refuse the tunnel's own socket too, so the rule is `remote` with `PermitListen none` and `PermitOpen none`.
- **Who may log in over SSH stays as it was.** If the web server has an `AllowUsers` list, the tunnel's user joins it. If it has none, none is made.

## Upkeep

- **Images.** Both are pinned by digest in `templates/`. To update one, change the digest and the version beside it, run
  `bash tests/live/remote/run.sh`, then `web.sh setup` and `factory.sh start` on the servers.
- **A new web server.** Put its address and host key in the env file, then run `setup`, `login` and `start` again, and change the DNS record.
- **A lost or leaked key.** `factory.sh remove`, `key`, then `web.sh setup` with the new key, then `factory.sh start`.
- **A leaked client secret.** Make a new one in the GitHub OAuth app, delete the old one, and run `web.sh login`. That also ends every session.
