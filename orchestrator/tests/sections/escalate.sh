# every halt reason in the orchestrator maps to a category: an unmapped one would escalate as "unexpected state" by accident
if sect o9 "escalation: every Halt(1) names a valid kind"; then
python3 -I - "$O" <<'PY' || fail "o9: a Halt(1, ...) lacks a valid kind (listed above), or the brief is not safe"
import ast, sys, tempfile
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import escalation
# (file, call) for every Halt(1, ...) in the orchestrator's modules; resume()'s one dynamic kind (d["kind"], o17's rows) is exempt
calls = [(p.name, n) for p in sorted(Path(sys.argv[1]).glob("*.py")) for n in ast.walk(ast.parse(p.read_text()))
         if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "Halt" and isinstance(n.args[0], ast.Constant) and n.args[0].value == 1
         and not (p.name == "resume.py" and any(k.arg == "kind" and ast.unparse(k.value) == "d['kind']" for k in n.keywords))]
def kinds(c):  # every value the kind= keyword can take; None marks anything that is not a string constant
    def of(n):
        if isinstance(n, ast.IfExp): return of(n.body) + of(n.orelse)
        return [n.value] if isinstance(n, ast.Constant) and isinstance(n.value, str) else [None]
    kw = next((k.value for k in c.keywords if k.arg == "kind"), None)
    return of(kw) if kw is not None else [None]
def lead(n):  # the literal start of a reason
    if isinstance(n, ast.Constant): return str(n.value)
    if isinstance(n, ast.JoinedStr): return lead(n.values[0]) if n.values else ""
    if isinstance(n, ast.BinOp): return lead(n.left)
    return ""
# a reason that says something other than the Foreman wrote a file, or a worker reached outside its box, is a tripwire
CONTAINMENT = ("green gate output must end", "the last gate output has no", "nested repository planted", "symlink or gitlink", "trust path touched",
               "worker changed something", "worker committed", "reviewer edited code", "report is not a regular file", "report too large",
               "outbox ", "task worktree has an unreadable")
bad = [f"{f}:{c.lineno}: kind {kinds(c)}" for f, c in calls if any(k not in escalation.KINDS for k in kinds(c))]
bad += [f"{f}:{c.lineno}: containment reason {lead(c.args[1])!r} must be a tripwire category" for f, c in calls if lead(c.args[1]).startswith(CONTAINMENT) and not all(escalation.KINDS.get(k, (None,))[0] == escalation.TRIP for k in kinds(c))]
assert len(calls) > 40, len(calls)
for b in bad: print("bad:", b)
# the brief survives its own failure, and strips C0, C1 and bidi characters
class Boom:
    name = "gate-0.out"
    def is_file(self): return True
    def read_text(self, **kw): raise OSError("unreadable")
t = escalation.safe_brief("f", 1, "x\u202e\x9b[2Jy", "gates", 0, 1, "unknown", "/sb", Boom(), ["## Paths"])
assert "the brief failed (OSError)" in t and "Do this" not in t and "\u202e" not in t and "\x9b" not in t, t
assert "```text\nx" in t, t  # the reason sits in a fence
assert "- rung: build manager (until the seat exists" in t, t  # the fallback keeps the rung (#343 ladder)
assert "\u200b" not in escalation.clean("a\u200bb\ufeff"), "zero-width characters must be stripped"
sys.exit(1 if bad else 0)
PY
fi

if sect o21 "escalation: every kind names its rung"; then
python3 -I - "$O" <<'PY' || fail "o21: a kind lacks a valid rung, or a rung is mapped wrong"
import sys
sys.path.insert(0, sys.argv[1])
import escalation
rungs = {"build manager", "inspection manager", "operations manager", "board", "maintainer"}
bad = [k for k in escalation.KINDS if escalation.rung(k) not in rungs]
assert not bad, bad
assert escalation.rung("tripwire") == escalation.rung("guarded-task") == "maintainer"
assert escalation.rung("gates") == "build manager" and escalation.rung("decision") == "board"
assert escalation.rung("no-such-kind") == "operations manager"  # an unmapped kind is an unexpected state
PY
fi
