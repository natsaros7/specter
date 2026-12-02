"""Station helper: the ratchet-aware trust check for .specs/spec-kit.json (D7, #223). Pure; stdlib only; never raises."""
import json
import sys
sys.dont_write_bytecode = True

CFG = ".specs/spec-kit.json"


def _load(text):
    def pairs(items):
        keys = [k for k, _ in items]
        if len(set(keys)) != len(keys):
            raise ValueError("duplicate key")
        return dict(items)
    obj = json.loads(text, object_pairs_hook=pairs)
    if not isinstance(obj, dict):
        raise ValueError("not an object")
    return obj


def _pins(cfg):
    hyg = cfg.get("hygiene")
    pins = hyg.get("pins") if isinstance(hyg, dict) else None
    if not isinstance(pins, dict) or not all(type(v) is int and v >= 0 for v in pins.values()):
        raise ValueError("hygiene.pins is not a map of non-negative integers")
    return pins


def _without_pins(cfg):
    return {k: v for k, v in cfg.items() if k != "hygiene"}, {k: v for k, v in cfg["hygiene"].items() if k != "pins"}


def check(base_text, head_text, exists):
    """'ok' only when head differs from base in hygiene.pins alone, and every change lowers a pin, adds a pin for a file that
    exists at head (exists(path)) or drops the pin of a file that is gone; else the reason it escalates. Fails closed on anything odd."""
    try:
        base, head = _load(base_text), _load(head_text)
        bp, hp = _pins(base), _pins(head)
        if _without_pins(base) != _without_pins(head):
            return "an edit outside hygiene.pins"
        for path in sorted(set(bp) | set(hp)):
            if path in bp and path in hp and hp[path] > bp[path]:
                return f"pin raised: {path} {bp[path]} -> {hp[path]}"
            if path not in bp and not exists(path):
                return f"pin added for a file that does not exist: {path}"
            if path not in hp and exists(path):
                return f"pin removed for a file that still exists: {path}"
    except (ValueError, RecursionError) as e:
        return f"unreadable {CFG}: {e}"
    return "ok"
