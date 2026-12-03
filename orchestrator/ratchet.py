"""Station helper: the ratchet-aware trust check for .specs/spec-kit.json (D7, #223). Pure; stdlib only; never raises."""
import fnmatch
import json
import sys
sys.dont_write_bytecode = True

CFG = ".specs/spec-kit.json"
RATCHETED = ("pins", "long_lines", "functions")  # the hygiene keys an edit may tighten; any other change escalates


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


def _ints(hyg, key):
    v = hyg.get(key, {})
    if not isinstance(v, dict) or not all(type(n) is int and n >= 0 for n in v.values()):
        raise ValueError(f"hygiene.{key} is not a map of non-negative integers")
    return v


def _names(hyg):
    v = hyg.get("functions", [])
    if not isinstance(v, list) or not all(isinstance(f, str) for f in v):
        raise ValueError("hygiene.functions is not a list of strings")
    return set(v)


def _rest(cfg):
    return {k: v for k, v in cfg.items() if k != "hygiene"}, {k: v for k, v in cfg["hygiene"].items() if k not in RATCHETED}


def check(base_text, head_text, base_files, head_files):
    """'ok' only when head differs from base in hygiene.pins, long_lines and functions alone and every change tightens: a pin is
    lowered, removed (file gone or budgeted) or added for a new file no budget glob covers (a pin is then an exact size where there
    was no limit); a long_lines count is lowered or removed (the default is 0); a functions entry is removed. Hygiene fails a file
    the tighter limit no longer fits. A diff that both removes and adds a pin escalates (no carry-over of a limit). Else the reason
    it escalates. base_files and head_files are the git trees' paths, so no filesystem is read. Fails closed on anything odd."""
    try:
        base, head = _load(base_text), _load(head_text)
        if not isinstance(base.get("hygiene"), dict) or not isinstance(head.get("hygiene"), dict):
            raise ValueError("hygiene is not an object")
        bp, hp = _ints(base["hygiene"], "pins"), _ints(head["hygiene"], "pins")
        bl, hl = _ints(base["hygiene"], "long_lines"), _ints(head["hygiene"], "long_lines")
        added = _names(head["hygiene"]) - _names(base["hygiene"])
        if json.dumps(_rest(base)) != json.dumps(_rest(head)):  # order and type count: budget_of takes the first matching glob
            return "an edit outside hygiene." + ", ".join(RATCHETED)
        raised = [f"{path} {bl.get(path, 'none')} -> {hl[path]}" for path in sorted(hl) if hl[path] > bl.get(path, -1)]
        if raised:  # guard: ORCH_SELFTEST_ONLY=o20
            return "long_lines added or raised: " + ", ".join(raised)
        # an entry exempts a function from the budget; only removing one tightens
        if added:  # guard: ORCH_SELFTEST_ONLY=o20
            return "functions entry added: " + ", ".join(sorted(added))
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
