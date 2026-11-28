#!/usr/bin/env python3
"""specter_run: run a spec's tasks through planner, generator and reviewer agents. Exit: 0 done, 1 escalated, 2 bad input, 3 stopped."""
import sys
sys.dont_write_bytecode = True
import argparse
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

STATE = Path.home() / ".specter-run"  # config, journal/, STOP; outside any repo
MODEL = re.compile(r"claude-[a-z]+-[0-9]+-[0-9]+")


def die(key, reason):
    print(f"config: {key}: {reason}", file=sys.stderr)
    sys.exit(2)


def _runner(runners, role):
    r = runners.get(role) if isinstance(runners, dict) else None
    if not isinstance(r, dict):
        die(f"runners.{role}", "missing")
    cmd = r.get("cmd")
    if not isinstance(cmd, list) or not cmd or not all(isinstance(a, str) for a in cmd):
        die(f"runners.{role}.cmd", "must be a non-empty list of strings")
    model = r.get("model")
    if not isinstance(model, str) or not MODEL.fullmatch(model):
        die(f"runners.{role}.model", "must be a full model id like claude-opus-5-5")
    if r.get("report", "file") != "file":
        die(f"runners.{role}.report", 'must be "file"')
    return {"cmd": cmd, "model": model, "report": "file"}


def load_config(path):
    try:
        raw = json.loads(Path(path).read_text())
    except OSError as e:
        die("file", f"cannot read {path}: {e.strerror}")
    except ValueError as e:
        die("file", f"bad JSON in {path}: {e}")
    if not isinstance(raw, dict):
        die("file", "top level must be an object")
    runners = {role: _runner(raw.get("runners"), role) for role in ("planner", "generator", "reviewer")}
    if runners["reviewer"]["model"] == runners["generator"]["model"]:
        die("runners.reviewer.model", "must differ from runners.generator.model")
    t = raw.get("timeout_s", 2700)
    if type(t) is not int or not 60 <= t <= 14400:
        die("timeout_s", "must be an integer from 60 to 14400")
    runtime = raw.get("runtime", "host")
    if runtime not in ("host", "container"):
        die("runtime", "must be host or container")
    allowed = raw.get("container_allowed")
    if runtime == "container":
        if not allowed:
            die("runtime", 'container needs "container_allowed": "<YYYY-MM-DD> <who>"')
        die("runtime", "container runtime arrives in a later slice")
    md = raw.get("max_dispatches", 6)
    if type(md) is not int or not 1 <= md <= 6:
        die("max_dispatches", "must be an integer from 1 to 6")
    image = raw.get("gate_image", "python:3.12")
    if not isinstance(image, str) or not image:
        die("gate_image", "must be a non-empty string")
    return {"runtime": runtime, "container_allowed": allowed, "timeout_s": t,
            "max_dispatches": md, "runners": runners, "gate_image": image}


class Journal:
    def __init__(self, run_id, root=STATE):
        d = Path(root) / "journal"
        d.mkdir(parents=True, exist_ok=True)
        self.path = d / f"{run_id}.jsonl"

    def write(self, event, **fields):
        rec = {**fields, "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "event": event}  # ts and event win
        with open(self.path, "a") as f:
            f.write(json.dumps(rec) + "\n")
            f.flush()
            os.fsync(f.fileno())


def stop_requested(root=STATE):
    return (Path(root) / "STOP").exists()


def main(argv=None):
    p = argparse.ArgumentParser(prog="specter_run.py", description=__doc__)
    p.add_argument("--config", type=Path, default=STATE / "config.json")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan", help="plan a feature").add_argument("feature")
    t = sub.add_parser("task", help="run one task of a feature")
    t.add_argument("feature")
    t.add_argument("n", type=int)
    t.add_argument("--sandbox", type=Path, required=True)
    args = p.parse_args(argv)
    load_config(args.config)
    print(f"{args.cmd}: not implemented yet", file=sys.stderr)  # Tasks 3-6
    return 2


if __name__ == "__main__":
    sys.exit(main())
