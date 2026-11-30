"""The kit's injection scanner, kit/scripts/scan_text.py, loaded once from beside this orchestrator. The Foreman fails closed
when it does not load (task.py halts, PR and escalation text is withheld); the board page fails open (board_queue.flagged)."""
import importlib.util
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "kit" / "scripts" / "scan_text.py"
_mod, error = None, None


def load():
    """scan_text as a module, or None when it is missing or broken; `error` then holds why. Tried once per process."""
    global _mod, error
    if _mod is None and error is None:
        try:
            spec = importlib.util.spec_from_file_location("specter_scan_text", PATH)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            missing = [n for n in ("scan", "parse_allow", "redact") if not hasattr(mod, n)]
            if missing:  # an emptied or gutted scanner is no scanner
                raise AttributeError("scan_text.py lacks " + ", ".join(missing))
            _mod = mod
        except Exception as e:  # noqa: BLE001 - an edited or missing scanner is the caller's decision, not a crash
            error = e
    return _mod
