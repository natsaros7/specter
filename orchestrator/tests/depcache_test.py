"""v420 (#861), o7: a project's gate dependency cache: the gate's read-only mount and copy, the offline variables, the key.
Pure: no task run, no docker. Run: python3 depcache_test.py"""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import gatebox  # noqa: E402
from gates_test import ScopeTest  # noqa: E402


class CacheTest(unittest.TestCase):
    """v420 [REQ-V420-03]: argv(cache=) mounts the project's cache read-only where PREP copies it from, and an offline gate
    tells npm and Maven to stay offline; with gate_docker (network) it does not."""
    args = ("n", "img", "4g", 6, "/base", "/exp", 60)

    def test_should_mount_nothing_and_set_nothing_without_a_cache(self):
        a = gatebox.argv(*self.args)
        self.assertFalse([x for x in a if x != gatebox.PREP and (gatebox.CACHE_AT in x or "offline" in x.lower())])

    def test_should_mount_the_cache_read_only_with_the_offline_variables_when_the_gate_has_no_network(self):
        full, lean = gatebox.argv(*self.args, cache="shop-cache"), gatebox.argv(*self.args)
        k = full.index(f"shop-cache:{gatebox.CACHE_AT}:ro")
        self.assertEqual(full[k - 1], "-v")
        e = full.index("npm_config_offline=true")
        self.assertEqual(full[e - 1:e + 3], ["-e", "npm_config_offline=true", "-e", "MAVEN_ARGS=--offline"])
        self.assertEqual([x for i, x in enumerate(full) if i not in (k - 1, k, e - 1, e, e + 1, e + 2)], lean)
        self.assertEqual(full[full.index("--network") + 1], "none")

    def test_should_leave_the_offline_variables_out_when_the_gate_has_docker(self):
        a = gatebox.argv(*self.args, cache="shop-cache", docker=True)
        self.assertIn(f"shop-cache:{gatebox.CACHE_AT}:ro", a)
        self.assertNotIn("npm_config_offline=true", a)
        self.assertNotIn("MAVEN_ARGS=--offline", a)

    def test_should_copy_each_part_of_the_cache_that_is_there_into_home(self):
        self.assertIn(f'{{ [ ! -d {gatebox.CACHE_AT}/m2 ] || cp -R {gatebox.CACHE_AT}/m2/. "$HOME/.m2/"; }}', gatebox.PREP)
        self.assertIn(f'{{ [ ! -d {gatebox.CACHE_AT}/npm ] || cp -R {gatebox.CACHE_AT}/npm/. "$HOME/.npm/"; }}', gatebox.PREP)

    def test_should_pass_the_configured_cache_from_a_task_round(self):
        st = ScopeTest()
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        st.tmp = lambda: d
        run = ScopeTest.stub(st, d)
        run.cfg["gate_cache"] = "shop-cache"
        with mock.patch.object(gatebox, "export"), mock.patch.object(gatebox, "run", return_value=0) as box:
            run.gate_container(d / "gate-0.out", {})
        self.assertIn(f"shop-cache:{gatebox.CACHE_AT}:ro", box.call_args[0][0])


if __name__ == "__main__":
    unittest.main()
