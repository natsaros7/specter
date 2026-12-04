"""The kit's injection scanner, kit/scripts/scan_text.py, loaded once from beside this orchestrator. The orchestrator fails closed
when it does not load (task.py halts, PR and escalation text is withheld); the board page fails open (board_queue.flagged)."""
import importlib.util
import re
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "kit" / "scripts" / "scan_text.py"
WITHHELD = "(agent-directed text withheld)"
# shortcut: a few well-known token shapes (the box's own sk-ant- OAuth token among them), no entropy check; upgrade to a real
# secret scanner when PR text leaves the sandbox repo
SECRET = re.compile(r"sk-ant-[\w-]{20,}|\bgh[pousr]_\w{30,}|github_pat_\w{30,}|\bAKIA[0-9A-Z]{16}\b|-----BEGIN [A-Z ]*PRIVATE KEY-----"
                    r"|\bxox[abpr]-[\w-]{10,}")
# a link reference definition renders as nothing on GitHub, yet bots read the raw text; it may sit in a list, a quote or both,
# and needs no space after the colon. WITHHELD has no brackets, so no definition can turn it into a link
HIDDEN = re.compile(r"^[\s>*+-]*(?:\d+[.)]\s*)?\[[^\]]*\]:")
_mod, error = None, None


def load():
    """scan_text as a module, or None when it is missing or broken; `error` then holds why. Tried once per process."""
    global _mod, error
    if _mod is None and error is None:
        try:
            spec = importlib.util.spec_from_file_location("specter_scan_text", PATH)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            missing = [n for n in ("scan", "parse_allow", "redact", "UNSAFE") if not hasattr(mod, n)]
            if missing:  # an emptied or gutted scanner is no scanner
                raise AttributeError("scan_text.py lacks " + ", ".join(missing))
            _mod = mod
        except Exception as e:  # noqa: BLE001 - an edited or missing scanner is the caller's decision, not a crash
            error = e
    return _mod


def pr_text(text):
    """(text, lines withheld) as pr.md carries it, or None when the scanner does not load. Each line scan_text flags, with no
    allow-list (an allowed clause still addresses the bots that read a PR), or that holds a token reads WITHHELD; UNSAFE characters
    left elsewhere read "?", as in the kit's review aids. "?" separates words for every class, so it can form no new hit."""
    mod = load()
    if mod is None:
        return None
    lines = text.split("\n")  # scan_text numbers lines by "\n" only
    # a marker already withheld is blanked for the scan: "...AI" above "[agent-..." must not match, nor count, a second time
    hit = {n for first, _, _, last in mod.scan("\n".join("" if line == WITHHELD else line for line in lines), []) for n in range(first, last + 1)}
    hit |= {i for i, line in enumerate(lines, 1) if SECRET.search(line) or HIDDEN.search(line)}
    new = {i for i in hit if lines[i - 1] != WITHHELD}  # a hit spanning an earlier marker counts only its new lines
    return "\n".join(WITHHELD if i in hit else mod.UNSAFE.sub("?", line) for i, line in enumerate(lines, 1)), len(new)


def tilde(text, home):
    """text with the home path read as ~: a posted body must not name the operator's machine."""
    return text.replace(home, "~") if home not in ("", "/") else text


# shortcut: exact values (8+ characters, or the home path) and SECRET's few token shapes, so an encoded or split secret passes; upgrade to a
# real secret scanner before R3
def leak(diff, values):
    """What pushed patches must not hold, by name (never the value), or None: one of values ({name: value}) or a SECRET shape."""
    hit = next((n for n, v in values.items() if v and v != "/" and (len(v) >= 8 or n == "the home path") and v in diff), None)
    return hit or ("a token or private key shape" if SECRET.search(diff) else None)
