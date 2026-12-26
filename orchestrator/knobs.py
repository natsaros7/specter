"""Seconds an operator may set in the environment (docs/factory-config.md); the selftest sets them short."""
import os


def seconds(name, default, top=300):
    """$name as seconds when it is a number from 0 to top, else default: a typo must neither halt a run nor skip a wait."""
    try:
        w = float(os.environ.get(name, default))
    except ValueError:
        return default
    return w if 0 <= w <= top else default
