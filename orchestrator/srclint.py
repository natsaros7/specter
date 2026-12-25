"""Source lint for orchestrator/*.py (G6, section lint; #251): three review findings as checks, read with ast.
Usage: python3 orchestrator/srclint.py [FILE...]   (default: every orchestrator/*.py). Exit 1 and one line per finding.
1. A broad except (bare, Exception, BaseException) must not swallow Stop or Halt: an earlier handler of the same try
   re-raises both, or its body ends in a bare raise, or its except line says why: `# noqa: BLE001 - <reason>` (#249).
2. A child env is never os.environ or a copy of it: built from an allow-list (#241). A subprocess call with no env= inherits
   the whole environment, so it needs `# noqa: env - <reason>` on its first line.
3. write=False (a platform call that skips the STOP check and the journal) only inside READS of platform_gh.py (#241).
4. ENV_ALLOW is read only in core.child_env: every child env comes from that one builder (REQ-V255-24).
5. The `[bot]` login strip (removesuffix("[bot]"), re.sub of \\[bot\\]) lives only in platform_gh.py's `login`, which Platform.is_our_bot uses."""
import ast
import re
import sys
from pathlib import Path

READS = {"_list", "default_branch", "fetch", "heads", "prs", "remote_sha", "stopped"}  # platform_gh.py's read helpers; a new one is added here, in review
NOQA = re.compile(r"#\s*noqa: BLE001 - \S")
NOQA_ENV = re.compile(r"#\s*noqa: env - \S")
RUNS = {"run", "Popen", "check_output", "check_call", "call"}  # subprocess.<name>
BROAD = {"Exception", "BaseException"}


def _names(node):
    """The class names an except clause catches (Name or attribute tail), from a single type or a tuple."""
    items = node.elts if isinstance(node, ast.Tuple) else [node]
    return {n.id if isinstance(n, ast.Name) else n.attr for n in items if isinstance(n, (ast.Name, ast.Attribute))}


def _environ(n):
    return (isinstance(n, ast.Attribute) and n.attr == "environ" and getattr(n.value, "id", "") == "os") or getattr(n, "id", "") == "environ"


def _whole(n):
    """os.environ itself, or its .copy(), .items(), .keys() or .values()."""
    return _environ(n) or (isinstance(n, ast.Call) and getattr(n.func, "attr", "") in ("copy", "items", "keys", "values") and _environ(n.func.value))


def _copy(n):
    """_whole, or dict() / {**...} / a comprehension / | over it: anything that passes every variable on."""
    if _whole(n):
        return True
    if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "dict":
        return bool(n.args and _whole(n.args[0])) or any(k.arg is None and _whole(k.value) for k in n.keywords)
    if isinstance(n, ast.Dict):
        return any(k is None and _whole(v) for k, v in zip(n.keys, n.values))
    if isinstance(n, ast.DictComp):  # iterating ENV_ALLOW is the allow-list; iterating os.environ is a copy
        return any(_whole(g.iter) for g in n.generators)
    return isinstance(n, ast.BinOp) and (_whole(n.left) or _whole(n.right))


def _in(n, parent, names):
    """True when n sits inside a function named one of names."""
    while n is not None:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name in names:
            return True
        n = parent.get(n)
    return False


def _bot_strip(c):
    """A call that removes the `[bot]` suffix from a login."""
    f, a = c.func, c.args[:1]
    lit = a[0].value if a and isinstance(a[0], ast.Constant) and isinstance(a[0].value, str) else ""
    return (getattr(f, "attr", "") == "removesuffix" and lit == "[bot]") or (getattr(f, "attr", getattr(f, "id", "")) in ("sub", "subn") and "\\[bot\\]" in lit)


def check(name, text):
    """[(line, message)] for one file; name is its basename (rule 3 reads it)."""
    tree, lines, out = ast.parse(text), text.splitlines(), []
    parent = {c: p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}
    for t in (n for n in ast.walk(tree) if isinstance(n, ast.Try)):
        for i, h in enumerate(t.handlers):
            if h.type is not None and not (_names(h.type) & BROAD):
                continue
            kept = any({"Stop", "Halt"} <= _names(e.type) and isinstance(e.body[0], ast.Raise) and e.body[0].exc is None
                       for e in t.handlers[:i] if e.type is not None)
            ends = isinstance(h.body[-1], ast.Raise) and h.body[-1].exc is None
            if not (kept or ends or NOQA.search(lines[h.lineno - 1])):
                out.append((h.lineno, "broad except: re-raise (Halt, Stop) in a handler before it, or say why: # noqa: BLE001 - <reason>"))
    # shortcut: a name counts as a copy if it is assigned one anywhere in the file, not per scope; scope it if that misfires
    copies = {t.id for a in ast.walk(tree) if isinstance(a, ast.Assign) and _copy(a.value) for t in a.targets if isinstance(t, ast.Name)}
    for n in ast.walk(tree):  # rule 4: reads only (the definition in core.py stores)
        if (getattr(n, "id", None) == "ENV_ALLOW" or getattr(n, "attr", None) == "ENV_ALLOW") and isinstance(getattr(n, "ctx", None), ast.Load) \
                and not (name == "core.py" and _in(n, parent, {"child_env"})):
            out.append((n.lineno, "ENV_ALLOW read outside core.child_env: build the child env with child_env(...)"))
        if isinstance(n, ast.Call) and _bot_strip(n) and not (name == "platform_gh.py" and _in(n, parent, {"login"})):
            out.append((n.lineno, "[bot] login strip outside Platform.login: use plat.is_our_bot(user) or Platform.login(name)"))
    for c in (n for n in ast.walk(tree) if isinstance(n, ast.Call)):
        f = c.func
        spawns = (isinstance(f, ast.Attribute) and f.attr in RUNS and getattr(f.value, "id", "") == "subprocess") or getattr(f, "id", "") == "Popen"
        if spawns and not any(k.arg in ("env", None) for k in c.keywords) and not NOQA_ENV.search(lines[c.lineno - 1]):
            out.append((c.lineno, "subprocess call with no env= inherits os.environ: pass an allow-listed env, or say why: # noqa: env - <reason>"))
        for k in c.keywords:
            if k.arg == "env" and (_copy(k.value) or getattr(k.value, "id", None) in copies):
                out.append((c.lineno, "child env from os.environ: build it from an allow-list (ENV_ALLOW)"))
            if k.arg == "write" and isinstance(k.value, ast.Constant) and k.value.value is False:
                fn = parent.get(c)
                while fn is not None and not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    fn = parent.get(fn)
                if name != "platform_gh.py" or fn is None or fn.name not in READS:
                    out.append((c.lineno, f"write=False outside platform_gh.py's read helpers ({', '.join(sorted(READS))}): add a read helper there"))
    return out


def main(argv):
    files = [Path(a) for a in argv] or sorted(Path(__file__).resolve().parent.glob("*.py"))
    found = [f"{p}:{n}: {m}" for p in files for n, m in check(p.name, p.read_text())]
    print("\n".join(found + [f"srclint: {len(files)} file(s), {len(found)} finding(s)"]))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
