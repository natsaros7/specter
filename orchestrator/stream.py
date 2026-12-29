"""Parsers of untrusted agent and journal values. Stdlib and escalation.clean only, no state; never raise on odd input."""
import json
import math
import os
import re
import shlex
import stat

import escalation

# a runner's stdout: whole file, one line, Bash entries and denials kept per dispatch; and each kept evidence file
STREAM_MAX, LINE_MAX, BASH_MAX, KEEP_MAX = 32_000_000, 1_000_000, 200, 2_000_000
NAMES_MAX = 64  # tool names counted by name; the rest go under "other"
USAGE = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")


def num(v):
    """A finite number from untrusted JSON (which allows NaN, Infinity and 400-digit ints), else None."""
    try:
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None
    except OverflowError:
        return None


def _open_regular(path):
    """A regular file opened for reading in binary, never through a symlink and never blocking on a FIFO; OSError otherwise."""
    f = os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb")
    if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
        f.close()
        raise OSError(f"not a regular file: {path}")
    return f


def _stream(path):
    """(events, last, truncated) of a runner's stdout: its JSON objects one per line (none when the file is over STREAM_MAX, then
    truncated is True), and the final non-empty line as an object (None when it is not one, or over LINE_MAX)."""
    def obj(line):
        try:
            e = json.loads(line, parse_constant=lambda _: None) if len(line) <= LINE_MAX else None
        except (ValueError, RecursionError):
            return None
        return e if isinstance(e, dict) else None
    try:
        with _open_regular(path) as f:
            size = os.fstat(f.fileno()).st_size
            f.seek(max(0, size - LINE_MAX - 2))
            _, nl, tail = f.read().rstrip().rpartition(b"\n")
            last = obj(tail) if nl or size <= LINE_MAX + 2 else None  # no newline in a read that began mid-file: the line is too long
            if size > STREAM_MAX:
                return [], last, True
            f.seek(0)
            return [e for e in map(obj, f) if e is not None], last, False
    except OSError:
        return [], None, False


def last_result(report):
    """The runner's closing result object (the final non-empty line, which the CLI writes itself), or None."""
    last = _stream(f"{report}.stdout")[1]
    return last if last is not None and last.get("type") == "result" else None


def read_result(report):
    """The final `result` text of the runner's stdout next to the report: only the final non-empty line counts, as for usage
    (a line forged earlier never does). "" when there is none. Never raises."""
    _, last, _ = _stream(f"{report}.stdout")
    ok = last is not None and last.get("type", "result") == "result" and isinstance(last.get("result"), str)
    return last["result"] if ok else ""


def _text(content):
    """A tool_result's content, a string or a list of text blocks, as one string."""
    if isinstance(content, list):
        return "".join(b.get("text", "") for b in content if isinstance(b, dict) and isinstance(b.get("text"), str))
    return content if isinstance(content, str) else ""


def read_stdout(report):
    """(usage, tools) from the runner's stdout next to the report. `--output-format json` is one result object (usage and
    denials, no tool calls); `stream-json` is one event per line, its result line last. Usage and denials come only from the final
    non-empty line, which the CLI writes after the agent is done (a line forged earlier by a process in the box never counts).
    Never raises on odd input."""
    events, last, truncated = _stream(f"{report}.stdout")
    ok = last is not None and last.get("type", "result") == "result"
    data = last if ok else {}
    u, c = data.get("usage") if isinstance(data.get("usage"), dict) else {}, data.get("total_cost_usd")
    usage = {k: u[k] for k in USAGE if type(u.get(k)) is int and num(u[k]) is not None}
    if num(c) is not None and c >= 0:
        usage["total_cost_usd"] = c
    sid = lambda v: v if isinstance(v, str) else None  # ids are matched as keys: never an unhashable value from the stream
    pd = data.get("permission_denials")
    denials = [d for d in pd if isinstance(d, dict)][:BASH_MAX] if isinstance(pd, list) else []
    denied = {sid(d.get("tool_use_id")) for d in denials} - {None}
    stream = truncated or any(e.get("type") in ("system", "assistant", "user") for e in events)  # only stream-json grows that big
    counts, bash, calls, nbash = {}, [], {}, 0
    for e in events if stream else ():
        msg = e.get("message") if isinstance(e.get("message"), dict) else {}
        for b in msg.get("content") if isinstance(msg.get("content"), list) else ():
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use":
                name = _clip(b.get("name"), 64)
                key = name if name in counts or len(counts) < NAMES_MAX else "other"
                counts[key] = counts.get(key, 0) + 1
                nbash += name == "Bash"
                if name == "Bash" and len(bash) < BASH_MAX:
                    inp = b.get("input") if isinstance(b.get("input"), dict) else {}
                    bash.append({"cmd": _clip(inp.get("command"), 200), "ok": None})  # None: no result came back (a timeout)
                    if piped(inp.get("command")):
                        bash[-1]["piped"] = True  # ok is then the pipeline's (its last command's), not the inner command's
                    if sid(b.get("id")):
                        calls[b["id"]] = bash[-1]
            elif b.get("type") == "tool_result" and sid(b.get("tool_use_id")) in calls:
                # shortcut: rc comes from the Bash tool's text ("Exit code N" first on an error, CLI 2.1.332), a nonzero exit the CLI
                # does not count as an error (grep finding nothing) reads ok, and a call with no result (timed out) keeps ok None;
                # R1 checks the format on a real box run; upgrade when the stream carries the exit code
                call = calls.pop(b["tool_use_id"])
                call["ok"] = b.get("is_error") is not True
                m = re.match(r"Exit code (\d{1,3})\b", _text(b.get("content")))
                if m and not call["ok"]:
                    call["rc"] = int(m.group(1))
                if b["tool_use_id"] in denied:
                    call["denied"] = True
    tools = {"source": "stream-json" if stream else "json" if ok else "none", "counts": counts if stream and not truncated else None,
             "bash": bash, "denials": [], "stream_ok": ok}
    for d in denials:
        inp = d.get("tool_input") if isinstance(d.get("tool_input"), dict) else {}
        path = inp.get("file_path", inp.get("notebook_path"))  # a refused Write, Edit or NotebookEdit: box-path names the box guard (#830)
        tools["denials"].append({"tool": _clip(d.get("tool_name"), 64), **({"cmd": _clip(inp["command"], 200)} if "command" in inp else {}),
                                 **({"file": _clip(path, 300)} if isinstance(path, str) else {})})
    if nbash > len(bash):
        tools["bash_dropped"] = nbash - len(bash)
    if truncated:
        tools["truncated"] = True
    first = events[0] if events else {}  # only the first event counts: a later line forged in the box never does
    if first.get("type") == "system" and first.get("subtype") == "init" and isinstance(first.get("permissionMode"), str):
        tools["permissionMode"] = _clip(first["permissionMode"], 40)
    return usage, tools


def piped(cmd):
    """True when a shell command has a pipe (| or |&, not ||) outside quotes; an unparsable one with any | counts."""
    if not isinstance(cmd, str) or "|" not in cmd:
        return False
    lex = shlex.shlex(cmd, posix=True, punctuation_chars=True)
    lex.commenters = ""  # a # inside a word (--format=%H#%s) must not hide the rest of the line
    try:
        return any(t in ("|", "|&") for t in lex)
    except ValueError:  # an unclosed quote: say piped rather than vouch for ok
        return True


def _clip(v, cap):
    """Agent-derived text for the journal: whitespace runs to one space, control characters gone, capped."""
    return escalation.clean(" ".join(str(v).split()), cap) if v is not None else ""
