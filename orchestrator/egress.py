"""The box egress allowlist, host side (v120). Task 2 holds only the `egress_allow` validator; the network and relay
lifecycle (start, check, drain, stop) come with the wiring.

    allow(raw)   the `egress_allow` config value, validated, or the default
"""
import sys
sys.dont_write_bytecode = True

from container.egress_relay import name_ok  # the relay's own rule, so the config accepts exactly what the relay can match
from specter_run import die

DEFAULT = ["api.anthropic.com"]


def allow(raw):
    if not isinstance(raw, list) or not 1 <= len(raw) <= 10:
        die("egress_allow", "must be a list of 1 to 10 DNS names")
    for n in raw:
        if not (isinstance(n, str) and name_ok(n)):  # lowercase, no trailing dot, port, scheme, wildcard or IP literal
            die("egress_allow", "each entry must be a lowercase DNS name like api.anthropic.com (no wildcard, port, scheme or IP)")
    return list(raw)
