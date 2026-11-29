# specter-box:0.1, the throwaway box agents run in (orchestrator README, "Container runtime").
# glibc JDK 21 (protoc needs glibc), git, python3, the Claude Code CLI. No docker CLI, no socket.
FROM azul/zulu-openjdk:21
ARG CLAUDE_VERSION=2.1.332
RUN apt-get update && apt-get install -y --no-install-recommends git python3 curl ca-certificates \
 && rm -rf /var/lib/apt/lists/* \
 && HOME=/tmp/ci curl -fsSL https://claude.ai/install.sh | HOME=/tmp/ci bash -s "$CLAUDE_VERSION" \
 && cp -L /tmp/ci/.local/bin/claude /usr/local/bin/claude && rm -rf /tmp/ci \
 && useradd --uid 1000 --create-home --shell /bin/sh agent \
 && mkdir -p /home/agent/.m2 && chmod -R 0777 /home/agent
# A clean HOME (no operator CLAUDE.md or settings), writable by any uid: the box runs as the host's uid, not "agent".
ENV HOME=/home/agent DISABLE_AUTOUPDATER=1
USER agent
WORKDIR /home/agent
