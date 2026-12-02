"""Station helper: the ratchet-aware trust check for .specs/spec-kit.json (D7, #223). Pure; stdlib only; never raises."""
import fnmatch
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


def check(base_text, head_text, base_files, head_files):
    """'ok' only when head differs from base in hygiene.pins alone and every change lowers a pin, removes one (file gone or
    budgeted) or pins a new file no budget glob covers (a pin is then an exact size where there was no limit); a diff that both
    removes and adds a pin escalates (no carry-over of a limit). Else the reason it escalates. base_files and head_files are the git
    trees' paths, so no filesystem is read. Fails closed on anything odd."""
    try:
        base, head = _load(base_text), _load(head_text)
        bp, hp = _pins(base), _pins(head)
        if _without_pins(base) != _without_pins(head):
            return "an edit outside hygiene.pins"
        budgets = base["hygiene"].get("budgets")
        globs = list(budgets) if isinstance(budgets, dict) else []
        if set(bp) - set(hp) and set(hp) - set(bp):
            return "a pin removed and another added: no carry-over of a limit"
        for path in sorted(set(bp) | set(hp)):
            covered = any(fnmatch.fnmatch(path, g) for g in globs)
            if path not in hp:  # nothing loosens when the file is gone or a budget still bounds it (hygiene fails it if over budget)
                if path in head_files and not covered:
                    return f"pin removed for a file with no budget: {path}"
                continue
            if path in bp:
                if hp[path] > bp[path]:
                    return f"pin raised: {path} {bp[path]} -> {hp[path]}"
            elif path not in head_files or path in base_files:
                return f"pin added for a file that is not new: {path}"
            elif covered:
                return f"pin added for a new file under a budget: {path}"
    except (ValueError, RecursionError) as e:
        return f"unreadable {CFG}: {e}"
    return "ok"
