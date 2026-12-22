"""Factory board: what a gates.py output says, one (gate name, ok|bad|todo) row per gate from its last ### Gates block. Stdlib
only; the output is untrusted text, read from its tail."""
import re
from pathlib import Path

GATE_ROW = re.compile(r"^- (.+): (pass\b.*|FAIL \(exit -?\d+\)|not run|skipped \(out of scope\))$")
GATE_OUT = re.compile(r"^gate-\d+\.out$")
GATE_TAIL = 64_000  # the ### Gates block is at the end; a huge output is read from its tail only


def gate_id(name):
    """'G3' of 'G3 Full build: ...', for the chip; the full name stays beside it."""
    return (name.split() or ["?"])[0][:8]


def read_gate_rows(path):
    """[(name, 'ok'|'bad'|'todo')] from the last ### Gates block of a gates.py output, or None when it can't be read."""
    p = Path(path) if isinstance(path, str) else None
    if p is None or not GATE_OUT.match(p.name):  # the journal names the file: read only a gate output, never any other path
        return None
    try:
        with open(p, "rb") as f:
            f.seek(max(0, p.stat().st_size - GATE_TAIL))
            text = f.read().decode(errors="replace")
    except OSError:
        return None
    return parse_gate_rows(text)


def parse_gate_rows(text):
    block = text.rsplit("### Gates\n", 1)
    if len(block) < 2:
        return None
    rows = []
    for line in block[1].splitlines():
        m = GATE_ROW.match(line)
        if m:
            st = m.group(2)
            rows.append((m.group(1), "ok" if st.startswith("pass") else "bad" if st.startswith("FAIL") else "todo"))
    return rows or None
