#!/usr/bin/env python3
"""Re-export of kit/scripts/specter_style.py (the one source: tokens, font, pen, stars), so
`import specter_style` and `python3 docs/design/specter_style.py check` keep working from here."""
import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True
_src = Path(__file__).resolve().parents[2] / "kit" / "scripts" / "specter_style.py"
_spec = importlib.util.spec_from_file_location("specter_style_kit", _src)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
sys.modules[__name__] = _mod  # `import specter_style` now hands back the kit module itself

if __name__ == "__main__":
    sys.exit(_mod.main(sys.argv[1:]))
