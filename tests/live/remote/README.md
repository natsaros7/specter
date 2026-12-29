# Live test of the control room's web address

Runs the real `orchestrator/remote/web.sh` and `factory.sh` on two throwaway servers and tries to get in. Spec:
`.specs/features/v530-remote-control-room/`. Run by hand after a change to `orchestrator/remote/`, never by a gate.

```
bash tests/live/remote/run.sh; echo "rc=$?"
```

It needs Docker with privileged containers, and network for Ubuntu's packages and the two images. It takes about a minute, the first
time longer. Exit 0: every check passed. Exit 1: one failed. Exit 2: it couldn't start. It removes its containers and network at the end.

Each server is an Ubuntu 24.04 container with its own systemd, sshd and Docker. `fake_github.py` stands in for GitHub: it signs in whoever
the test names. `stories.py` writes two made-up stories, each in a repository of its own. Two addresses run side by side: one shows both
repositories and brings its own Caddy, the other shows one repository and joins that Caddy. `checks.sh` holds the checks, by requirement.

What it doesn't prove: GitHub's real sign-in, a real certificate, DNS and a cloud firewall. Check those once on your own address, signed out,
signed in, and with a second GitHub account.

| Variable | For |
|---|---|
| `LOGIN_IMAGE`, `CADDY_IMAGE` | a local copy, when a registry is out of reach |
| `BUILD_ARGS` | more arguments for `docker build`, such as `--network host` |
