"""v420 [REQ-V420-13], o7: no task-run code path reaches the fill. The fill runs project code with network and writes the cache every
later gate trusts, so only the maintainer's own command may start it: `specter_run.py cache`. Read with ast, not grep, so a comment
or a string naming it does not count and an alias does. Run: python3 fill_reach_test.py"""
import ast
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ORCH = Path(__file__).resolve().parent.parent


def callers(root):
    """{module file name: [the enclosing branch or function of each place it names depcache.fill]}."""
    found = {}
    for f in sorted(Path(root).glob("*.py")):
        tree = ast.parse(f.read_text(), str(f))
        for node in ast.walk(tree):
            named = (isinstance(node, ast.Attribute) and node.attr == "fill" and isinstance(node.value, ast.Name) and node.value.id == "depcache") \
                or (isinstance(node, ast.ImportFrom) and node.module == "depcache" and any(a.name in ("fill", "*") for a in node.names))
            if named:
                found.setdefault(f.name, []).append(node.lineno)
    return found


def in_cache_branch(src, lines):
    """True when every line is inside an `if args.cmd == "cache":` block of src."""
    tree = ast.parse(src)
    spans = [(n.lineno, max(getattr(x, "lineno", n.lineno) for x in ast.walk(n))) for n in ast.walk(tree) if isinstance(n, ast.If)
             and isinstance(n.test, ast.Compare) and ast.dump(n.test.left) == ast.dump(ast.parse("args.cmd").body[0].value)
             and len(n.test.comparators) == 1 and getattr(n.test.comparators[0], "value", getattr(n.test.comparators[0], "s", None)) == "cache"]
    return all(any(a <= l <= b for a, b in spans) for l in lines)


class FillReach(unittest.TestCase):
    def test_should_name_the_fill_only_in_specter_runs_cache_branch(self):
        found = callers(ORCH)
        self.assertEqual(list(found), ["specter_run.py"], found)
        self.assertTrue(in_cache_branch((ORCH / "specter_run.py").read_text(), found["specter_run.py"]), found)

    def test_should_catch_a_planted_caller(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        for f in ORCH.glob("*.py"):
            shutil.copy(f, d / f.name)
        sneak = "\n\ndef sneak(cfg):\n    import depcache\n    depcache.fill(cfg, None, None, {}, None)\n"
        (d / "prepare.py").write_text((d / "prepare.py").read_text() + sneak)
        (d / "task_loop.py").write_text((d / "task_loop.py").read_text() + "\nfrom depcache import fill as f2\n")
        self.assertEqual(sorted(callers(d)), ["prepare.py", "specter_run.py", "task_loop.py"])


if __name__ == "__main__":
    unittest.main()
