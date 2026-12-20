#!/bin/sh
# Runs ./mvnw in a container so Maven never touches the host: sh scripts/mvnw-docker.sh -B verify
# Run it from examples/acme-shop. The source is mounted read-only and copied to the container's /tmp (host
# scanners slow bind-mount writes); ~/.m2 lives in a named volume, so later runs work offline (-o).
# The cache volume is mounted read-only and copied into the container per run: a plugin or test the code under check
#   runs cannot poison later runs (orchestrator review, #103). Only ACME_M2_SEED=1 mounts it read-write: the one run that
#   fills it (needs network). The copy is ~200 MB.
# ACME_IMAGE: the JDK 21 image. Not Alpine: protoc and protoc-gen-grpc-java are glibc binaries and fail on musl
#   (tried 2026-11-25).
# ACME_NETWORK: docker network, default bridge; "none" for a fully offline run (the volume must be filled).
# With no unzip in the image (azul and temurin JDK 21 images, 2026-12), mvnw fetches the .tar.gz, so the copy's
#   checksum is swapped for the pinned distributionSha256SumTarGz, only when that is 64 hex digits: an empty sum
#   would make mvnw skip the check, so a missing or odd pin keeps the zip's sum and the check fails.
# shortcut: image tag not pinned by digest, pin it when CI uses this.
set -u
image=${ACME_IMAGE:-azul/zulu-openjdk:21}
if [ -n "${ACME_M2_SEED:-}" ]; then m2="specter-acme-m2:/root/.m2"; fill=true
else m2="specter-acme-m2:/m2ro:ro"; fill='cp -a /m2ro/. /root/.m2/'; fi
exec docker run --rm --memory 3g --network "${ACME_NETWORK:-bridge}" \
    -v "$PWD":/src:ro -v "$m2" "$image" sh -c \
    '[ -f /src/mvnw ] || { echo "mvnw-docker: /src is empty (run from examples/acme-shop; does your container runtime share this path?)" >&2; exit 2; }
     mkdir -p /root/.m2 && '"$fill"' && cp -R /src /tmp/a && cd /tmp/a || exit 2
     p=.mvn/wrapper/maven-wrapper.properties; t=$(sed -n "s/^distributionSha256SumTarGz=//p" $p)
     if ! command -v unzip >/dev/null; then case $t in *[!0-9a-f]*) ;; ????????????????????????????????????????????????????????????????)
       sed -i "s/^distributionSha256Sum=.*/distributionSha256Sum=$t/" $p ;; esac; fi; ./mvnw "$@"' sh "$@"
