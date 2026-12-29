# A throwaway server: Ubuntu 24.04 with systemd, sshd and a Docker of its own.
FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends systemd systemd-sysv dbus \
  openssh-server docker.io docker-compose-v2 python3 openssl curl procps iproute2 iptables ca-certificates && rm -f /etc/ssh/ssh_host_*
VOLUME ["/var/lib/docker", "/var/lib/containerd"]
CMD ["/sbin/init"]
