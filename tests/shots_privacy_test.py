"""shots.py's local-path guard (#575), without a browser. One `ok <name>` or `FAIL <name>: <why>` line per case; exit 1 on any
FAIL. Stdlib only."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import shots  # noqa: E402  (shots.py imports playwright only inside main)

CASES = [
    ("home_mac", "worktree /Users/jane/dev/x", ["/Users/jane/"]),
    ("home_linux", 'href="/home/bob/repo"', ["/home/bob/"]),
    ("private_var", "tmp /private/var/folders/ab", ["/private/var/"]),
    ("specter_run", "in ~/.specter-run/wt/v1", [".specter-run"]),
    ("clean", "Hello /usr/bin and ~/repo and https://github.com/Users/x", []),
    ("two_markers", "/Users/a/b and .specter-run", ["/Users/a/", ".specter-run"]),
]
bad = 0
for name, text, want in CASES:
    got = shots.local_path_hits(text)
    if got == want:
        print(f"ok {name}")
    else:
        bad += 1
        print(f"FAIL {name}: wanted {want}, got {got}")
sys.exit(1 if bad else 0)
