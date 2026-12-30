"""config: the run's config file, read once at start. A value that fails a check prints `config: <key>: <reason>` and exits 2
(core.die); an unknown key prints a warning and is ignored. Every key, its default and its range: docs/factory-config.md."""
import hashlib
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

import board_queue
import depcache
import egress
import platform_gh
import spend
from core import ALIASES, BOX_ONLY, BOX_TOKEN, die, warn_unknown

MODEL = re.compile(r"claude-[a-z]+-[0-9]+-[0-9]+")
ROLES = ("planner", "builder", "inspector")
ENV_NAME = re.compile(r"[A-Z_][A-Z0-9_]*")
TOP_KEYS = ("runtime", "container_allowed", "timeout_s", "max_dispatches", "max_agents", "runners", "passlist_model", "gate_image",
            "preflight", "gate_cpus", "gate_docker", "gate_cache", "box_image", "box_memory", "box_cpus", "queue", "platform",
            "egress_allow", "organize", "box_refuses")


def _runner(runners, role):
    r = runners.get(role) if isinstance(runners, dict) else None
    if not isinstance(r, dict):
        die(f"runners.{role}", "missing")
    warn_unknown(r, ("cmd", "model", "report", "env_pass"), f"runners.{role}.")
    cmd = r.get("cmd")
    if not isinstance(cmd, list) or not cmd or not all(isinstance(a, str) for a in cmd):
        die(f"runners.{role}.cmd", "must be a non-empty list of strings")
    model = r.get("model")
    if not isinstance(model, str) or not MODEL.fullmatch(model):
        die(f"runners.{role}.model", "must be a full model id like claude-opus-5-5")
    runs = [cmd[i + 1] for i, a in enumerate(cmd[:-1]) if a == "--model"] + [a[8:] for a in cmd if a.startswith("--model=")]
    if any(m != model for m in runs):  # the PR's reviewer line and the family check read model: it must be what cmd runs
        die(f"runners.{role}.model", f"must match the --model in cmd ({', '.join(runs)})")
    env_pass = r.get("env_pass", [])
    if not isinstance(env_pass, list) or not all(isinstance(n, str) and ENV_NAME.fullmatch(n) for n in env_pass):
        die(f"runners.{role}.env_pass", "must be a list of environment variable names like API_KEY")
    return {"cmd": cmd, "model": model, "report": "file", "env_pass": env_pass}


def _read(path):
    """(the file's bytes, its JSON object)."""
    try:
        data = Path(path).read_bytes()
        raw = json.loads(data)
    except OSError as e:
        die("file", f"cannot read {path}: {e.strerror}")
    except ValueError as e:
        die("file", f"bad JSON in {path}: {e}")
    if not isinstance(raw, dict):
        die("file", "top level must be an object")
    return data, raw


def _runners(raw):
    """The three roles' runners and the pass list's model; a retired role name is read as its new one, with a warning."""
    if isinstance(raw.get("runners"), dict):
        rs = raw["runners"] = dict(raw["runners"])
        for old, new in ALIASES.items():
            if old in rs:
                if new in rs:
                    die(f"runners.{old} and runners.{new} both set", f"keep runners.{new}")
                print(f"config: warning: runners.{old} is a retired name: use runners.{new}", file=sys.stderr)
                rs[new] = rs.pop(old)
        warn_unknown(rs, ROLES, "runners.")
    runners = {role: _runner(raw.get("runners"), role) for role in ROLES}
    if runners["inspector"]["model"] == runners["builder"]["model"]:
        die("runners.inspector.model", "must differ from runners.builder.model")
    pm = raw.get("passlist_model")  # #656 P2: only the pass list's model, for a trial; None: runners.inspector's
    if pm is not None and not (isinstance(pm, str) and MODEL.fullmatch(pm) and pm != runners["builder"]["model"]):
        die("passlist_model", "a full id, not the builder's")
    return runners, pm


def _runtime(raw, runners, token):
    """(runtime, container_allowed): container needs a recorded OK and, with `token`, the box token; host refuses a box-only runner."""
    runtime = raw.get("runtime", "host")
    if runtime not in ("host", "container"):
        die("runtime", "must be host or container")
    allowed = raw.get("container_allowed")
    if allowed is not None:
        try:
            ok = bool(re.fullmatch(r"\d{4}-\d{2}-\d{2} \S.*", allowed)) and datetime.strptime(allowed[:10], "%Y-%m-%d")
        except (TypeError, ValueError):
            ok = False
        if not ok:
            die("container_allowed", 'must be a string "<YYYY-MM-DD> <who>" with a real date')
    if runtime == "container":
        if not allowed:
            die("runtime", 'container needs "container_allowed": "<YYYY-MM-DD> <who>"')
        if token and not os.environ.get(BOX_TOKEN):  # token=False: a pass that dispatches no agent (#835)
            die("runtime", f"container needs {BOX_TOKEN} in the environment (see README, Container runtime)")
    if runtime == "host":  # the container example's runners (Bash, no permission prompts) must not run on the host
        for role, r in runners.items():
            if any(word in a for a in r["cmd"] for word in BOX_ONLY):  # substrings: --allowedTools=Bash, "Read,Bash", --x=bypassPermissions
                die(f"runners.{role}.cmd", "Bash and permission bypass are for runtime container only")
    return runtime, allowed


def _boxes(raw, runtime):
    """The box and gate container keys: images, memory, CPUs, the gate's own Docker, the box's extra refusals."""
    images = {k: raw.get(k, d) for k, d in (("box_image", "specter-box:0.2"), ("gate_image", None))}
    for k, v in images.items():
        if v is not None and not (isinstance(v, str) and re.fullmatch(r"[a-z0-9][\w./:@-]*", v, re.A)):  # a leading "-" would parse as a docker flag
            die(k, "must be an image reference like specter-box:0.2 (no leading dash)")
    box_memory = raw.get("box_memory", "4g")
    if not isinstance(box_memory, str) or not re.fullmatch(r"[1-9]\d*[mg]", box_memory):
        die("box_memory", 'must be a string like "4g" or "512m"')
    box_cpus = raw.get("box_cpus", 2)
    gate_cpus = raw.get("gate_cpus", box_cpus)  # the gate box's own quota: G6 shards only at 4+ CPUs (tests/gates.sh)
    for k, v in (("box_cpus", box_cpus), ("gate_cpus", gate_cpus)):
        if type(v) not in (int, float) or not 0 < v <= 64:
            die(k, "must be a number above 0 and up to 64")
    gate_docker = raw.get("gate_docker", False)
    if type(gate_docker) is not bool or gate_docker and (runtime != "container" or not images["gate_image"]):
        die("gate_docker", "must be true or false; true needs runtime container and a gate_image with the docker CLI (gate.Dockerfile)")
    refuses = raw.get("box_refuses", [])  # #894: this account's managed rules
    if not (isinstance(refuses, list) and len(refuses) <= 20
            and all(isinstance(g, str) and g.strip("*/ ") and g[:3] != "**/" for g in refuses)):
        die("box_refuses", 'up to 20 globs like "*.sh" (`*` crosses `/`)')
    return {**images, "box_memory": box_memory, "box_cpus": box_cpus, "gate_cpus": gate_cpus, "gate_docker": gate_docker,
            "box_refuses": refuses}


def _limits(raw):
    """timeout_s, max_dispatches, max_agents and the preflight command."""
    t, md, agents = raw.get("timeout_s", 2700), raw.get("max_dispatches", 7), raw.get("max_agents", 1)
    if type(t) is not int or not 60 <= t <= 14400:
        die("timeout_s", "must be an integer from 60 to 14400")
    if type(md) is not int or not 1 <= md <= 7:
        die("max_dispatches", "must be an integer from 1 to 7")
    if type(agents) is not int or not 1 <= agents <= 3:
        die("max_agents", "must be an integer from 1 to 3 (tasks of one feature at once)")
    pre = raw.get("preflight")
    if pre is not None and (not isinstance(pre, list) or not pre or not all(isinstance(a, str) for a in pre)):
        die("preflight", "must be a non-empty list of strings (a command)")
    return {"timeout_s": t, "max_dispatches": md, "max_agents": agents, "preflight": pre}


def load_config(path, token=True):
    """The validated config of the file at `path`, every default filled in, with the file's path and sha256."""
    data, raw = _read(path)
    warn_unknown(raw, TOP_KEYS)
    runners, pm = _runners(raw)
    limits = _limits(raw)
    runtime, allowed = _runtime(raw, runners, token)
    boxes = _boxes(raw, runtime)
    gate_cache = raw.get("gate_cache")
    if gate_cache is not None and not depcache.name_ok(gate_cache, runtime):
        die("gate_cache", depcache.WANT)
    queue = raw.get("queue")
    if queue is not None and board_queue.queue_of(queue) is None:
        die("queue", 'must be {"owner": "<login>", "project": <number>}')
    money = spend.limits(raw.get("organize"), runners, die)  # v500: organize.* limits, the pick label, the control issue
    plat = platform_gh.parse(raw.get("platform"), runners)
    return {"runtime": runtime, "platform": plat, "path": os.path.abspath(path), "sha256": hashlib.sha256(data).hexdigest(),
            "container_allowed": allowed, **limits, "queue": board_queue.queue_of(queue), **money, "runners": runners,
            "passlist_model": pm, **boxes, "gate_cache": gate_cache, "egress_allow": egress.allow(raw.get("egress_allow", egress.DEFAULT))}
