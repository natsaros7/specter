#!/usr/bin/env python3
"""control (v500): one pass of the factory's switch, for a timer that runs it every minute. The switch is `specter:stop` on the issue
organize.control_issue names: every dispatch and platform write already refuses under it (Platform.check); this ends what is running and
keeps one status comment on that issue. It starts nothing, clears nothing and never touches the STOP file.
Usage: python3 orchestrator/control.py --config FILE
Exit: 0 the line may run, 1 GitHub could not be read (nothing is ended), 2 bad config, 3 stopped (by the label or the STOP file)."""
import sys
sys.dont_write_bytecode = True
import argparse
import fcntl
import os
import re
import signal
from datetime import datetime, timedelta, timezone
from pathlib import Path

import config
import core
import spend
from platform_gh import Platform, PlatformError

EVERY = timedelta(minutes=10)  # the comment's oldest age while its state stays the same
SEEN = re.compile(r"^- last check: (\S+)$", re.M)
STATE_LINE = re.compile(r"^- state: (.+?)\r?$", re.M)


class Switch(Platform):
    """The platform for the status comment alone: that write must also go out while everything else is stopped."""
    def check(self):
        pass


class Quiet:
    """A journal for passes that journal nothing: 1,440 files a day would hide the runs."""
    def write(self, event, **fields):
        pass


def running(root):
    """The pids of the organizers at work: each writes its pid into its lock and holds it until it exits (workspace.lock)."""
    out = []
    for p in sorted((Path(root) / "locks").glob("organize-*")):
        try:
            with open(p) as f:
                try:
                    fcntl.flock(f, fcntl.LOCK_SH | fcntl.LOCK_NB)
                except OSError:  # held: the pid is its holder's, so never a reused one
                    pid = f.read().strip()
                    out += [int(pid)] if pid.isdigit() and int(pid) > 1 else []
        except OSError:
            continue
    return out


def state(cfg, root, label, pids):
    """One line for the comment, of fixed words, amounts and times only."""
    if label:
        return "stopped (the label specter:stop on this issue)" + ("; ending the running agent" if pids else "")
    if core.stop_requested(root):
        return "stopped (the STOP file on the host)" + ("; the running agent may finish" if pids else "")
    if pids:
        return "running"
    why = spend.refuse(cfg, root) or spend.waiting(root)
    return f"waiting ({why})" if why else "waiting (no story is being worked on)"


def report(plat, line, root, now):
    """The status comment: at once when the state changed, else once in EVERY."""
    found = plat.find_comment(plat.control, "control", "key=status")
    body = (found or {}).get("body") or ""
    was, at = STATE_LINE.search(body), SEEN.search(body)
    try:
        fresh = at and now - datetime.strptime(at[1], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) < EVERY
    except ValueError:
        fresh = False
    if fresh and was and was[1] == line:  # guard: ORCH_SELFTEST_ONLY=o13
        return False
    day, month = spend.host(root, now)
    text = (f"**The factory.** Add `specter:stop` to this issue to stop it, remove the label to let it go on (only a maintainer's removal counts).\n\n"
            f"- state: {line}\n- last check: {now:%Y-%m-%dT%H:%M:%SZ}\n- spent today: {day:.2f} USD, this month: {month:.2f} USD (Claude Code's estimate, UTC)")
    plat.post_comment(plat.control, "control", "key=status", text, found)
    return True


def pass_once(cfg, plat, root, now=None):
    label = plat.line_stopped()
    pids = running(root)
    if label:  # guard: ORCH_SELFTEST_ONLY=o13
        for pid in pids:
            try:
                os.kill(pid, signal.SIGTERM)  # the organizer unwinds: it ends its task child, which kills its box by name
            except OSError:
                pass
    line = state(cfg, root, label, pids)
    report(plat, line, root, now or datetime.now(timezone.utc))
    print(f"control: {line}")
    return 3 if line.startswith("stopped") else 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="control.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", type=Path, default=core.STATE / "config.json")
    cfg = config.load_config(p.parse_args(argv).config, token=False)  # it dispatches no agent
    if not cfg["control_issue"]:
        core.die("organize.control_issue", "control.py needs one")
    plat = None
    try:
        plat = Switch(cfg, cfg["control_issue"], Quiet())
        return pass_once(cfg, plat, core.STATE)
    except (PlatformError, OSError) as e:
        print(f"control: {e if isinstance(e, PlatformError) else type(e).__name__}", file=sys.stderr)
        return 1
    finally:
        if plat:
            plat.close()


if __name__ == "__main__":
    sys.exit(main())
