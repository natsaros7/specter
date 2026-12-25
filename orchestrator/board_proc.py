"""Run ids, journal times and processes, for the board (v370): is a run's process still there (REQ-V370-01). Stdlib only."""
import calendar
import os
import re
import time
from datetime import datetime, timezone

START_SLACK_S = 60  # the interpreter starts before the run id is stamped; a pid reused later started after this
RUN_ID = re.compile(r"(\d{8}T\d{6})-(\d+)")


def ts(s):
    """Epoch seconds of a journal timestamp; None when odd or outside 2000-2100 (fromtimestamp fails near years 1 and 9999)."""
    try:
        d = datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        return None
    return d.replace(tzinfo=timezone.utc).timestamp() if 2000 <= d.year <= 2100 else None


_STARTED = {}  # pid -> (resume.proc_start(pid), when asked): one ps per live pid per STARTED_S, not per render
STARTED_S = 30  # a pid reused between two renders is asked again within this
LSTART = "%a %b %d %H:%M:%S %Y"  # ps -o lstart=, in UTC: resume.proc_start runs ps with TZ=UTC0 (#825)


def pid_alive(pid):
    try:
        os.kill(pid, 0)
    except PermissionError:
        return True  # someone else's process holds the pid
    except (OSError, OverflowError, ValueError):
        return False
    return True


def alive(run_id, lstart=None):
    """True while the run's process runs, False once it is gone, None when the id names no pid (`r1`, a demo or test id `-1`).
    lstart: the start time task_start recorded (record.py): then the exact check resume.py makes (rows 12, 12a). Without it (an
    organizer journal, an older run) the process must have started by a minute after the id's stamp: a reused pid started later.
    When ps cannot say, the pid check alone decides."""
    import resume  # here, not at the top: resume loads the platform layer, which the board needs for this one call
    m = RUN_ID.fullmatch(str(run_id))
    if not m or int(m[2]) <= 1:
        return None
    pid = int(m[2])
    if not pid_alive(pid):
        _STARTED.pop(pid, None)
        return False
    if pid not in _STARTED or time.monotonic() - _STARTED[pid][1] > STARTED_S:
        _STARTED[pid] = (resume.proc_start(pid), time.monotonic())
    now = _STARTED[pid][0]
    if not now:
        return now is None  # "": ps ran and found none
    if lstart:
        return now == lstart
    try:
        t0 = datetime.strptime(m[1], "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc).timestamp()
        return calendar.timegm(time.strptime(now, LSTART)) <= t0 + START_SLACK_S  # proc_start prints UTC (#825)
    except ValueError:  # an odd stamp, or a localized lstart
        return True
