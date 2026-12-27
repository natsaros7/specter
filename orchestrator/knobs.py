"""Seconds an operator may set in the environment (docs/factory-config.md); the selftest sets them short. And the host's own
way to start Docker, for the refusals that name it."""
import os
import platform


def seconds(name, default, top=300):
    """$name as seconds when it is a number from 0 to top, else default: a typo must neither halt a run nor skip a wait."""
    try:
        w = float(os.environ.get(name, default))
    except ValueError:
        return default
    return w if 0 <= w <= top else default


def docker_fix(system=None):
    """What starts Docker on this host (#892): the factory's Colima profile on macOS, the system's service elsewhere."""
    if (system or platform.system()) == "Darwin":
        return ("colima start factory, detached as docs/run-the-factory.md (Before the first run, step 1) shows, outside the agent's "
                "process tree (or set DOCKER_HOST to the profile's socket)")
    return "sudo systemctl start docker, as docs/run-the-factory.md (Before the first run, step 1) shows (or set DOCKER_HOST to a Docker that answers)"
