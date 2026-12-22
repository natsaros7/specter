"""Run ids, journal times and processes, for the board (v370): is a run's process still there (REQ-V370-01). Stdlib only."""
import os
import re
import subprocess
import time
from datetime import datetime, timezone

START_SLACK_S = 60  # the interpreter starts before the run id is stamped; a pid reused later started after this
RUN_ID = re.compile(r"(\d{8}T\d{6})-(\d+)")
PS_ENV = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin"}  # ps needs nothing of the caller's environment


def ts(s):
    """Epoch seconds of a journal timestamp; None when odd or outside 2000-2100 (fromtimestamp fails near years 1 and 9999)."""
    try:
        d = datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        return None
    return d.replace(tzinfo=timezone.utc).timestamp() if 2000 <= d.year <= 2100 else None


_STARTED = {}  # pid -> its start (epoch s): one ps per live pid, not per render; dropped once the pid is seen gone


def pid_alive(pid):
    try:
        os.kill(pid, 0)
    except PermissionError:
        return True  # someone else's process holds the pid
    except (OSError, OverflowError, ValueError):
        return False
    return True


def started(pid):
    """Epoch seconds the process started, from `ps -o etime=` (`[[dd-]hh:]mm:ss`); None when ps cannot say."""
    try:
        out = subprocess.run(["ps", "-o", "etime=", "-p", str(pid)], capture_output=True, text=True, timeout=5, env=PS_ENV).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    m = re.fullmatch(r"(?:(?:(\d+)-)?(\d+):)?(\d+):(\d+)", out)
    if not m:
        return None
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return time.time() - (((d * 24 + h) * 60 + mi) * 60 + s)


def alive(run_id):
    """True while the run's process runs, False once it is gone, None when the id names no pid (`r1`, a demo or test id `-1`).
    A pid reused by a later process started after the id's stamp, so it reads gone. Without ps, the pid check alone decides."""
    m = RUN_ID.fullmatch(str(run_id))
    if not m or int(m[2]) <= 1:
        return None
    pid = int(m[2])
    if not pid_alive(pid):
        _STARTED.pop(pid, None)
        return False
    try:
        t0 = datetime.strptime(m[1], "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc).timestamp()
    except ValueError:
        return None
    if pid not in _STARTED:
        _STARTED[pid] = started(pid)
    return _STARTED[pid] is None or _STARTED[pid] <= t0 + START_SLACK_S
