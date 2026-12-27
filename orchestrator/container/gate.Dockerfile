# Two images for the v320 gate runtime (orchestrator README, "Container runtime"); the box's own Dockerfile is unchanged.
#   docker build -f orchestrator/container/gate.Dockerfile --target toolchain -t specter-toolchain:0.2 orchestrator/container
#   docker build -f orchestrator/container/gate.Dockerfile --target gate -t specter-gate:0.2 orchestrator/container  (after the box)

# toolchain: sdkman, owned by a non-root user, with the java candidates dir and /opt/specter-node made here, so a fresh specter-jdk or
# specter-node volume mounted on one takes that user as owner (orchestrator/toolchain.py installs into them; 0.2 added the Node dir).
FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09 AS toolchain
# The installer's bytes pin sdkman itself (its version is baked in); ci=true writes auto_answer=true and selfupdate=false.
ARG SDKMAN_INSTALL_SHA256=48c9776546188a211316b6e8245eb27dc27e003fd2bbab5b3713995b9c4a0609
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates zip unzip bash \
 && rm -rf /var/lib/apt/lists/* \
 && (userdel -r ubuntu 2>/dev/null || true) && useradd --uid 1000 --create-home --shell /bin/bash sdk \
 && mkdir -p /opt/sdkman /opt/specter-node && chown sdk:sdk /opt/sdkman /opt/specter-node
USER sdk
ENV SDKMAN_DIR=/opt/sdkman
RUN curl -fsSL "https://get.sdkman.io?rcupdate=false&ci=true" -o /tmp/sdkman-install.sh \
 && echo "$SDKMAN_INSTALL_SHA256  /tmp/sdkman-install.sh" | sha256sum -c - \
 && bash /tmp/sdkman-install.sh && rm /tmp/sdkman-install.sh \
 && mkdir -p /opt/sdkman/candidates/java

# The docker CLI and its compose and buildx plugins, from the same pinned image the gate sidecar runs (orchestrator/gatebox.py#DIND).
FROM docker:29.10.2-dind-rootless@sha256:e56c5ebc87cf108b571f65b11955793eeeda593c7ef40565e368a222c28f9ad9 AS dind

# gate: the box plus a docker client (gate_docker), nc and jq for stack gates' checks.
FROM specter-box:0.2 AS gate
USER root
COPY --from=dind /usr/local/bin/docker /usr/local/bin/docker
COPY --from=dind /usr/local/libexec/docker/cli-plugins/docker-compose /usr/local/libexec/docker/cli-plugins/docker-compose
COPY --from=dind /usr/local/libexec/docker/cli-plugins/docker-buildx /usr/local/libexec/docker/cli-plugins/docker-buildx
RUN apt-get update && apt-get install -y --no-install-recommends netcat-openbsd jq && rm -rf /var/lib/apt/lists/*
USER agent
