# v530 The control room from any browser — Requirements

Status: Done 2026-12-29 (one PR to main; spec approved by the maintainer in #938)

## Problem

The control room answers on the factory host's loopback address only. To watch a story from a phone or a second computer, the maintainer needs
an SSH tunnel per device. Every project that wants more has to build its own login, filter and tunnel, and one mistake there opens **Stop the
line** or a private project's text to the internet.

## User story

As a maintainer, I want to switch on a web address for my factory's control room by filling in one file, so that I can follow the stories of
any of my projects from any browser, and nobody else can.

## Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| [REQ-V530-01] | **One file of settings per address.** `orchestrator/remote/` SHALL hold the scripts and templates, and an env file SHALL hold every value of an installation: a name, the address, the allowed GitHub logins, the web server, the paths and ports, and optionally one repository. The repository SHALL hold an example file with made-up values only. | `remote_test.py`: rendered with the example file, no template keeps a placeholder; a missing, unknown or malformed value stops before any file is written; a value that holds a quote, a newline or a shell character is refused. |
| [REQ-V530-02] | **Nothing without signing in.** Only the GitHub logins the file names SHALL get in, and an empty list SHALL be refused. | `remote_test.py`: no login, an empty list and a wildcard are refused. The live test in `design.md`: signed out, with forged identity headers and as another GitHub user, no story text is sent. |
| [REQ-V530-03] | **Watch, not steer.** On the factory host a filter SHALL pass only `GET` and `HEAD` of `/` and `/v`. | `serve` behind the filter: a `POST /stop` with the page's own token gets 403 and writes no STOP file. |
| [REQ-V530-04] | **No open port on the factory host.** The factory host SHALL open an outgoing SSH tunnel to the web server. Its key SHALL be able to leave one socket there and nothing else. | The live test: with that key, a shell, a TCP port, another socket and a connection into the web server are refused. |
| [REQ-V530-05] | **One factory, or one repository.** An address SHALL show every repository of the factory, as the control room does today. With a repository in its file it SHALL show that repository only, through `serve --repo owner/name`. Several addresses SHALL run side by side, each with its own logins. | `one_repo_test.py`: with `--repo`, stories, runs, waiting items, costs and containers of another repository are absent, and its `/?story=` and `/?run=` answer 404; a run whose repository is unknown is left out. |
| [REQ-V530-06] | **It stands apart from the app next to it.** The login SHALL run in a container project and network of its own. The web server's proxy SHALL need one import line, or run its own Caddy when the file says there is no proxy yet. | The live test: with the login or the tunnel stopped, the other sites of that proxy answer as before. |
| [REQ-V530-07] | **Secrets are typed, not filed.** The GitHub client secret SHALL be read with hidden input on the web server and kept there with mode 600. The env file SHALL refuse it. | `remote_test.py`: a secret in the env file is refused; no script prints one. |
| [REQ-V530-08] | **It can be taken away.** Each script SHALL be safe to repeat, and `remove` SHALL undo what it installed for that name only. | The live test: a second run changes nothing; after `remove` of one of two addresses the other still answers. |

## Behaviour deltas — sign-off

| Delta | Impact | Decision |
|---|---|---|
| The control room can be reached from the internet, when a maintainer sets this up (today: loopback only) | off by default; `serve` still binds loopback only and stays unchanged without `--repo` | with this spec's approval |

## Out of scope

- Steering from the web page: STOP stays on the host, or in the project's own switch.
- Other sign-ins than GitHub, and hosts other than Linux with systemd and Docker.
- Buying a server, DNS records and the GitHub OAuth app: the guide lists the steps.

## Open decisions

- None.
