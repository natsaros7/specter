"""Parsers of untrusted agent and journal values. Stdlib only, no state; never raise on odd input."""
import math


def num(v):
    """A finite number from untrusted JSON (which allows NaN, Infinity and 400-digit ints), else None."""
    try:
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None
    except OverflowError:
        return None
