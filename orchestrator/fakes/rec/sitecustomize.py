"""G6 argv recorder (#251): selftest.sh puts this folder on PYTHONPATH, so every Python process it starts logs each child's argv,
one line per child, to $SWEEP_ARGV. The closing secret sweep greps that log. Test-only: never installed."""
import os
import subprocess

_LOG = os.environ.get("SWEEP_ARGV")
if _LOG:
    _init = subprocess.Popen.__init__

    def _rec(self, args, *a, **kw):
        line = str(args) if isinstance(args, (str, bytes, os.PathLike)) else " ".join(map(str, args))
        with open(_LOG, "a", encoding="utf-8", errors="replace") as f:
            f.write(line.replace("\n", "\\n") + "\n")
        _init(self, args, *a, **kw)

    subprocess.Popen.__init__ = _rec
