"""The sibling kit (this clone's kit/scripts/), loaded by name from beside the orchestrator: trusted code, never the sandbox's
.specs/kit/. kit("spec_lint") is the module itself, so a rule the kit changes is the rule here; scan.load wraps it for the scanner."""
import importlib
import re
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "kit" / "scripts"
CONTRACTS = (1, 2)  # the base-kit contracts this orchestrator drives: the previous one and the sibling kit/CONTRACT
# Every path of the base's .specs/kit/ that the orchestrator or tests/live/factory/line.py runs, reads or prints (G6 keeps it
# whole). Bump rule: a kit change that removes a path here, or changes a flag, an output shape or a function its callers use,
# bumps kit/CONTRACT; the orchestrator keeps the previous contract working, and moves CONTRACTS only in a release whose
# upgrading.md block says so.
KIT_SURFACE = ("scripts/spec_lint.py", "scripts/gates.py", "scripts/ready.py", "scripts/sort_diff.py", "scripts/tiers.py",
               "scripts/pr_body.py", "scripts/track.py", "scripts/merge_bar.py", "scripts/inspection.py", "roles/{role}.md", "playbooks/goal.md",
               "playbooks/new-feature.md", "roles/board.md", "CONTRACT", "VERSION")


def kit(name):
    """The kit script `name` as a module (loaded once). ImportError when the kit or the script is missing."""
    sys.dont_write_bytecode = True  # a kit folder must stay free of __pycache__ (trust path)
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))  # the kit's scripts import each other by name
    return importlib.import_module(name)


def contract(base):
    """The base kit's contract: its CONTRACT integer (unreadable: 0); without the file, 1 for a VERSION of 0.14.0 or later
    (contract 1 is v0.14.0's surface, before --scope), else 0."""
    kit = Path(base) / ".specs/kit"
    try:
        return int((kit / "CONTRACT").read_text())
    except FileNotFoundError:
        pass
    except (OSError, ValueError):
        return 0
    try:
        m = re.match(r"(\d+)\.(\d+)\.", (kit / "VERSION").read_text())
    except OSError:
        return 0
    return 1 if m and (int(m[1]), int(m[2])) >= (0, 14) else 0


def contract_fail(base, repo):
    """The preflight line when the base kit's contract is outside CONTRACTS, else None."""
    n = contract(base)
    if n > CONTRACTS[-1]:
        return f"kit contract {n} at HEAD is newer than this orchestrator: update specter's checkout"
    if n < CONTRACTS[0]:
        return (f"kit contract {n} at HEAD; this orchestrator drives {CONTRACTS[0]} and {CONTRACTS[-1]}: upgrade the kit: "
                f"sh {Path(__file__).resolve().parents[1] / 'install.sh'} {repo}")
    return None
