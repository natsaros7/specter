"""A project's gate dependency cache (v420, #861): one Docker volume, named by the run config's gate_cache, holding m2/ (Maven's
~/.m2 with the wrapper's dists) and npm/ (~/.npm). Every gate mounts it read-only and copies it in (gatebox.PREP); only the fill,
`specter_run.py cache`, writes it.

    name_ok(name, runtime)   the gate_cache value is a volume this key may name
"""
import sys
sys.dont_write_bytecode = True
import re

import core
import toolchain

WANT = "must be a Docker volume name like specter-cache-shop (not the box's, a toolchain's or a run's), with runtime container"


def name_ok(name, runtime):
    """True for a volume name gate_cache may hold: runtime container, Docker's shape, never the box's own cache (an agent could plant
    a jar the gates run), a toolchain volume, or a name operations' cleanup sweeps as a run's (it would remove the cache)."""
    from operations import LEFT  # here: operations imports this module
    return (runtime == "container" and isinstance(name, str) and bool(re.fullmatch(r"[a-z0-9][a-z0-9_.-]{1,63}", name))
            and name not in (core.BOX_M2, toolchain.VOLUME, toolchain.NODE_VOLUME) and not LEFT.match(name))
