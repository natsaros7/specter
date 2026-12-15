"""The sibling kit (this clone's kit/scripts/), loaded by name from beside the orchestrator: trusted code, never the sandbox's
.specs/kit/. kit("spec_lint") is the module itself, so a rule the kit changes is the rule here; scan.load wraps it for the scanner."""
import importlib
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "kit" / "scripts"


def kit(name):
    """The kit script `name` as a module (loaded once). ImportError when the kit or the script is missing."""
    sys.dont_write_bytecode = True  # a kit folder must stay free of __pycache__ (trust path)
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))  # the kit's scripts import each other by name
    return importlib.import_module(name)
