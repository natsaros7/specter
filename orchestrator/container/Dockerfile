# specter-box:0.2, the throwaway box agents run in (orchestrator README, "Container runtime").
# glibc JDK 21 (protoc needs glibc) on Ubuntu 24.04 (python 3.12, git 2.43), the Claude Code CLI. No docker CLI, no socket.
# Pinned by digest (the multi-arch index). To move it: docker buildx imagetools inspect eclipse-temurin:<tag>
FROM eclipse-temurin:21.0.13_9-jdk-noble@sha256:bc12ebd88ffa6dda0092940e179365b05aef8d813b867f9df5a1f168c9a44feb
ARG CLAUDE_VERSION=2.1.332
RUN apt-get update && apt-get install -y --no-install-recommends git python3 curl ca-certificates unzip \
 && rm -rf /var/lib/apt/lists/* \
 && HOME=/tmp/ci curl -fsSL https://claude.ai/install.sh | HOME=/tmp/ci bash -s "$CLAUDE_VERSION" \
 && cp -L /tmp/ci/.local/bin/claude /usr/local/bin/claude && rm -rf /tmp/ci \
 && (userdel -r ubuntu 2>/dev/null || true) \
 && useradd --uid 1000 --create-home --shell /bin/sh agent \
 && mkdir -p /home/agent/.m2 && chmod -R 0777 /home/agent
# A clean HOME (no operator CLAUDE.md or settings), writable by any uid: the box runs as the host's uid, not "agent".
ENV HOME=/home/agent DISABLE_AUTOUPDATER=1 PYTHONDONTWRITEBYTECODE=1
USER agent
WORKDIR /home/agent
