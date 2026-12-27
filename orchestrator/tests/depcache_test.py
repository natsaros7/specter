"""v420 (#861), o7: a project's gate dependency cache: the gate's read-only mount and copy, the offline variables, the key.
Pure: no task run, no docker. Run: python3 depcache_test.py"""
import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import depcache  # noqa: E402
import gatebox  # noqa: E402
import gaterun  # noqa: E402
from gates_test import ScopeTest  # noqa: E402
from halt import Halt  # noqa: E402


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

    def test_should_point_the_jvm_home_at_the_gate_home_whatever_the_uid(self):  # review MAJOR: uid 1000 is the images' agent
        for docker in (False, True):
            for fill in (False, True):
                with self.subTest(docker=docker, fill=fill):
                    a = gatebox.argv(*self.args, cache="c", docker=docker, fill=fill)
                    home = a[a.index("--security-opt") + 3].split("=", 1)[1]
                    e = a.index(f"MAVEN_OPTS=-Duser.home={home}")
                    self.assertEqual(a[e - 1], "-e")
                    j = a.index(f"JAVA_TOOL_OPTIONS=-Duser.home={home}")  # re-review A: a row's own MAVEN_OPTS replaces the gate's
                    self.assertEqual(a[j - 1], "-e")

    def test_should_hold_not_redden_when_the_cache_copy_fails(self):  # re-review B: a refill swapping the cache under a gate's copy
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        (d / "cache/m2").mkdir(parents=True)
        (d / "cache/m2/gone.jar").write_text("x")
        (d / "home/.m2/gone.jar").mkdir(parents=True)  # a copy cp cannot make, as root too: stands in for a file the swap removed
        (d / "src").mkdir()
        prep = gatebox.PREP.replace(gatebox.CACHE_AT, str(d / "cache"))
        r = subprocess.run(["sh", "-c", prep, "sh", "sh", "-c", "echo rows ran"], cwd=str(d / "src"), capture_output=True, text=True,
                           env={"HOME": str(d / "home"), "PATH": "/usr/bin:/bin"})
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertNotIn("rows ran", r.stdout)
        self.assertTrue(gaterun.cache_miss(r.stdout + r.stderr), "both gate callers hold infra on it, no fix round")

    def test_should_copy_each_part_of_the_cache_that_is_there_into_home(self):
        self.assertIn(f'for d in m2 npm; do [ ! -d {gatebox.CACHE_AT}/$d ] || cp -R {gatebox.CACHE_AT}/$d/. "$HOME/.$d/" || ', gatebox.PREP)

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


class FillArgvTest(unittest.TestCase):
    """[REQ-V420-04] Q4 condition: the fill is the gate's own docker run with only these four things switched: the network, the cache
    mount's mode, the offline variables and the save tail. Anything else in the diff (a second container path) fails here."""
    args = ("n", "img", "4g", 6, "/base", "/exp", 60)

    def diff(self, docker):
        gate, fill = gatebox.argv(*self.args, cache="c", docker=docker), gatebox.argv(*self.args, cache="c", docker=docker, fill=True)
        ro, rw = f"c:{gatebox.CACHE_AT}:ro", f"c:{gatebox.CACHE_AT}"
        want = [rw if x == ro else gatebox.FILL_PREP if x == gatebox.PREP else x for x in gate]
        if not docker:
            want[want.index("--network") + 1] = "bridge"
            for x in gatebox.OFFLINE[1::2]:
                i = want.index(x)
                del want[i - 1:i + 1]
        return fill, want

    def test_should_switch_only_the_network_the_mount_mode_the_offline_variables_and_the_tail(self):
        for docker in (False, True):
            with self.subTest(docker=docker):
                fill, want = self.diff(docker)
                self.assertEqual(fill, want)

    def test_should_save_the_run_home_caches_back_whatever_the_rows_returned(self):
        self.assertTrue(gatebox.FILL_PREP.startswith(gatebox.PREP[:-len('exec "$@"')]))
        tail = gatebox.FILL_PREP[len(gatebox.PREP) - len('exec "$@"'):]
        self.assertTrue(tail.startswith('{ "$@"; rc=$?;') and tail.endswith('exit "$rc"; }'), tail)
        self.assertIn(f'for d in m2 npm; do rm -rf {gatebox.CACHE_AT}/$d.new && cp -R "$HOME/.$d" {gatebox.CACHE_AT}/$d.new', tail)

    def test_should_run_the_save_tail_on_a_red_row(self):  # the tail itself, on the host, a temp dir in place of CACHE_AT
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        (d / "home/.m2/repository").mkdir(parents=True)
        (d / "home/.m2/repository/a.jar").write_text("jar")
        (d / "cache/npm").mkdir(parents=True)
        (d / "cache/npm/old").write_text("old")
        tail = gatebox.FILL_PREP[len(gatebox.PREP) - len('exec "$@"'):].replace(gatebox.CACHE_AT, str(d / "cache"))
        r = subprocess.run(["sh", "-c", "mkdir -p \"$HOME/.npm\" && " + tail, "sh", "sh", "-c", "exit 1"],
                           env={"HOME": str(d / "home"), "PATH": "/usr/bin:/bin"})
        self.assertEqual(r.returncode, 1)
        self.assertEqual((d / "cache/m2/repository/a.jar").read_text(), "jar")
        self.assertFalse((d / "cache/npm/old").exists(), "npm/ is replaced by the run's ~/.npm")
        self.assertFalse(list((d / "cache").glob("*.new")))


def git(cwd, *a):
    return subprocess.run(["git", "-C", str(cwd), "-c", "user.name=t", "-c", "user.email=t@t", *a], capture_output=True, text=True, check=True).stdout.strip()


RUN = "20261227-090000-4242"


class FillTest(unittest.TestCase):
    """[REQ-V420-04] the fill: the default branch's tip or --ref only, a networked run, a proof run, the stamp only on a green proof."""
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d)
        remote, self.sandbox = self.d / "remote.git", self.d / "sandbox"
        git(self.d, "init", "-q", "--bare", "-b", "master", str(remote))
        git(self.d, "clone", "-q", str(remote), str(self.sandbox))
        (self.sandbox / "backend").mkdir()
        (self.sandbox / "backend/pom.xml").write_text("<project/>")
        git(self.sandbox, "add", "-A")
        git(self.sandbox, "commit", "-q", "-m", "one")
        git(self.sandbox, "push", "-q", "origin", "HEAD:master")
        self.tip = git(self.sandbox, "rev-parse", "HEAD")
        (self.sandbox / "local.txt").write_text("a commit no one merged")
        git(self.sandbox, "add", "-A")
        git(self.sandbox, "commit", "-q", "-m", "local")
        self.local = git(self.sandbox, "rev-parse", "HEAD")
        self.cfg = {"runtime": "container", "gate_image": "specter-gate:0.2", "box_image": "specter-box:0.2", "box_memory": "4g",
                    "gate_cpus": 6, "timeout_s": 60, "gate_docker": False, "gate_cache": "shop-cache"}
        self.state = self.d / "state"

    def fill(self, rcs, ref=None, proof_text="### Gates\n- 1 a: pass\n- verdict: ready (1 passed)\n", live="", old_stamp=None, sandbox=None):
        cmds, stamps, exports, self.said = [], [], [], io.StringIO()
        stamp = self.state / "caches/shop-cache.json"

        def run(cmd, name, out, cwd, timeout_s, env):
            cmds.append(cmd)
            stamps.append(stamp.exists())
            Path(out).write_text(proof_text if len(cmds) == 2 else "### Gates\n- verdict: x\n")
            return rcs[len(cmds) - 1]
        stamp.parent.mkdir(parents=True, exist_ok=True)
        stamp.write_text(json.dumps(old_stamp or {}))  # a stale stamp from an earlier fill
        with mock.patch.object(gatebox, "run", run), mock.patch.object(depcache.toolchain, "prep", return_value=None), \
                mock.patch.object(depcache.toolchain, "prep_node", return_value=None), \
                mock.patch.object(gatebox, "export", side_effect=lambda sb, sha, dest, **k: exports.append(sha) or dest.mkdir() or
                                  (dest / "backend").mkdir() or (dest / "backend/pom.xml").write_text("<project/>")), \
                mock.patch.object(depcache, "_docker", lambda args, env: subprocess.CompletedProcess(args, 0, live, "")), \
                mock.patch.object(gatebox, "sidecar", lambda *a: contextlib.nullcontext()), contextlib.redirect_stdout(self.said):
            rc = depcache.fill(self.cfg, sandbox or self.sandbox, ref, {}, mock.Mock(path=self.state / "journal" / f"{RUN}.jsonl"), self.state)
        return rc, cmds, stamps, exports, stamp

    def test_should_fill_from_the_default_branch_tip_and_stamp_after_a_green_proof(self):
        rc, cmds, stamps, exports, stamp = self.fill([1, 0])
        self.assertEqual(rc, 0)
        self.assertEqual(set(exports), {self.tip}, "the default branch's tip, not the checkout's own HEAD")
        self.assertEqual(stamps, [False, False], "the old stamp goes before the networked run")
        net, proof = cmds
        self.assertEqual(net[net.index("--network") + 1], "bridge")
        self.assertIn(f"shop-cache:{gatebox.CACHE_AT}", net)
        self.assertEqual(proof[proof.index("--network") + 1], "none")
        self.assertIn(f"shop-cache:{gatebox.CACHE_AT}:ro", proof)
        self.assertNotIn("--scope", net + proof)
        got = json.loads(stamp.read_text())
        self.assertEqual((got["volume"], got["commit"], got["ref"]), ("shop-cache", self.tip, "origin/master"))
        self.assertEqual(list(got["files"]), ["backend/pom.xml"])
        self.assertEqual(got["root"], [git(self.sandbox, "rev-list", "--max-parents=0", self.tip)], "the stamp names its repository")
        self.assertTrue(got["offline"])
        self.assertIn("proven offline", self.said.getvalue())

    def test_should_refuse_to_fill_while_a_container_mounts_the_volume(self):  # review MINOR: a refill under a live gate's copy
        rc, cmds, _, _, stamp = self.fill([0, 0], live="0123abcd\n")
        self.assertEqual((rc, cmds), (1, []))
        self.assertTrue(stamp.exists(), "refused before the old stamp goes")
        self.assertIn("0123abcd", self.said.getvalue())

    def test_should_refuse_a_volume_stamped_for_another_repository(self):  # coordinator: the stamp binds the volume to its repo
        rc, cmds, stamps, _, stamp = self.fill([0, 0], old_stamp={"volume": "shop-cache", "commit": "c", "files": {}, "root": ["f" * 40]})
        self.assertEqual((rc, cmds), (1, []))
        self.assertEqual(json.loads(stamp.read_text())["root"], ["f" * 40], "the other repository's stamp is left as it was")
        self.assertIn("another repository", self.said.getvalue())

    def test_should_say_the_proof_had_network_with_gate_docker(self):  # review MINOR: the stamp must not claim an offline proof
        self.cfg["gate_docker"] = True
        rc, _, _, _, stamp = self.fill([0, 0])
        self.assertEqual(rc, 0)
        self.assertFalse(json.loads(stamp.read_text())["offline"])
        self.assertNotIn("proven offline", self.said.getvalue())
        self.assertIn("gate_docker", self.said.getvalue())

    def test_should_refuse_a_shallow_clone(self):  # re-review C: its root lookup returns the shallow boundary, not the root
        shallow = self.d / "shallow"
        git(self.d, "clone", "-q", "--depth", "1", "file://" + str(self.d / "remote.git"), str(shallow))
        rc, cmds, _, _, _ = self.fill([0, 0], sandbox=shallow)
        self.assertEqual((rc, cmds), (2, []))
        self.assertIn("--unshallow", self.said.getvalue())

    def test_should_refill_over_this_repositorys_own_stamp(self):
        root = [git(self.sandbox, "rev-list", "--max-parents=0", self.tip)]
        rc, cmds, _, _, _ = self.fill([0, 0], old_stamp={"volume": "shop-cache", "commit": "c", "files": {}, "root": root})
        self.assertEqual((rc, len(cmds)), (0, 2))

    def test_should_leave_no_stamp_when_the_proof_is_red(self):
        rc, cmds, stamps, _, stamp = self.fill([0, 1], proof_text="### Gates\n- verdict: not ready\n")
        self.assertEqual((rc, len(cmds)), (1, 2))
        self.assertFalse(stamp.exists())

    def test_should_keep_a_red_proofs_output_in_the_runs_folder_and_print_it(self):  # #885: the finally removed it
        rc, *_ = self.fill([0, 1], proof_text="### Gates\n- 1 a: fail\n- verdict: not ready (1 failed)\n")
        kept = self.state / "runs" / RUN / "proof.out"
        self.assertEqual(rc, 1)
        self.assertIn("- 1 a: fail", kept.read_text())
        self.assertIn(str(kept), self.said.getvalue())
        self.assertFalse((self.state / "work" / f"cache-{RUN}").exists(), "the work dir still goes")

    def test_should_keep_a_fill_that_did_not_finish(self):  # #885: it printed a path the finally had removed
        rc, *_ = self.fill([None])
        kept = self.state / "runs" / RUN / "fill.out"
        self.assertEqual((rc, kept.exists()), (1, True))
        self.assertIn(f"its output: {kept}", self.said.getvalue())

    def test_should_say_the_output_is_lost_when_it_cannot_be_kept(self):  # review MINOR: never print a path the cleanup removes
        with mock.patch.object(depcache.shutil, "move", side_effect=OSError("disk full")):
            rc, *_ = self.fill([None])
        self.assertEqual(rc, 1)
        self.assertIn("its output: lost, it could not be kept in", self.said.getvalue())
        self.assertIn("disk full", self.said.getvalue())

    def test_should_keep_no_output_after_a_green_proof(self):
        rc, *_ = self.fill([1, 0])
        self.assertEqual(rc, 0)
        self.assertFalse((self.state / "runs").exists())
        self.assertFalse((self.state / "work" / f"cache-{RUN}").exists())

    def test_should_fill_from_the_ref_the_maintainer_names(self):
        rc, _, _, exports, stamp = self.fill([0, 0], ref=self.local)
        self.assertEqual((rc, set(exports)), (0, {self.local}))
        self.assertEqual(json.loads(stamp.read_text())["ref"], self.local)

    def test_should_refuse_a_ref_that_does_not_resolve(self):
        rc, cmds, _, _, _ = self.fill([0, 0], ref="no-such-ref")
        self.assertEqual((rc, cmds), (2, []))


class CheckTest(unittest.TestCase):
    """[REQ-V420-03] [REQ-V420-07] the run-start check: the volume, the host stamp, and the lock files that changed since the fill."""
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d)
        self.base, self.state = self.d / "base", self.d / "state"
        self.base.mkdir()
        git(self.base, "init", "-q")
        for f, t in (("backend/pom.xml", "a"), ("frontend/package-lock.json", "b"), ("docs/x.md", "c")):
            (self.base / f).parent.mkdir(parents=True, exist_ok=True)
            (self.base / f).write_text(t)
        git(self.base, "add", "-A")
        git(self.base, "commit", "-q", "-m", "x")
        self.cfg = {"gate_cache": "shop-cache"}

    def check(self, inspect_rc=0):
        seen, journal = [], mock.Mock()
        with mock.patch.object(depcache, "_docker", lambda args, env: seen.append(["docker", *args]) or subprocess.CompletedProcess(args, inspect_rc, "", "")):
            depcache.check(self.cfg, self.base, {}, journal, self.state)
        return seen, journal

    def stamp(self, files, root=None):
        (self.state / "caches").mkdir(parents=True, exist_ok=True)
        root = root or [git(self.base, "rev-list", "--max-parents=0", "HEAD")]
        (self.state / "caches/shop-cache.json").write_text(json.dumps({"volume": "shop-cache", "commit": "c" * 40, "filled": "2026-12-26T00:00:00Z",
                                                                      "files": files, "root": root}))

    def test_should_halt_when_the_stamp_is_another_repositorys(self):  # review MINOR: two configs naming one volume
        self.stamp({}, root=["f" * 40])
        with self.assertRaises(RuntimeError) as e:
            self.check()
        self.assertIn("another repository", str(e.exception))

    def rules(self, cmd):
        (self.base / ".specs/steering").mkdir(parents=True, exist_ok=True)
        (self.base / ".specs/steering/spec-rules.md").write_text(f"## Gates\n\n| # | Gate | Command |\n|---|---|---|\n| G1 | b | `{cmd}` |\n")

    def test_should_halt_naming_the_key_when_a_row_fetches_and_there_is_no_cache(self):  # review MINOR: the upgrade without gate_cache
        self.cfg = {"gate_cache": None}
        for cmd in ("cd backend && ./mvnw -B verify", "mvn -q test", "cd frontend && npm ci"):
            with self.subTest(cmd=cmd):
                self.rules(cmd)
                with self.assertRaises(RuntimeError) as e:
                    self.check()
                self.assertIn("gate_cache", str(e.exception))
                self.assertIn("specter_run.py cache", str(e.exception))
        for cmd in ("sh scripts/npm-audit-check.sh", "./ci/check-mvn.sh", "python3 mvnw_lint.py"):  # re-review E: command words only
            with self.subTest(cmd=cmd):
                self.rules(cmd)
                self.assertEqual(self.check()[0], [])
        self.rules("./mvnw -B verify")
        self.cfg = {"gate_cache": None, "gate_docker": True}  # its gate has network: no cache needed
        self.assertEqual(self.check()[0], [])

    def test_should_halt_naming_the_fill_when_the_volume_is_missing_without_running_a_container(self):
        with self.assertRaises(RuntimeError) as e:
            self.check(inspect_rc=1)
        self.assertIn("specter_run.py cache", str(e.exception))

    def test_should_halt_naming_the_fill_when_there_is_no_stamp_or_a_bad_one(self):
        for text in (None, "{not json"):
            with self.subTest(text=text):
                if text:
                    (self.state / "caches").mkdir(parents=True, exist_ok=True)
                    (self.state / "caches/shop-cache.json").write_text(text)
                with self.assertRaises(RuntimeError) as e:
                    self.check()
                self.assertIn("specter_run.py cache", str(e.exception))

    def test_should_journal_the_lock_files_that_changed_since_the_fill(self):
        hashes = depcache.lock_files(self.base)
        self.assertEqual(sorted(hashes), ["backend/pom.xml", "frontend/package-lock.json"])
        self.stamp({"backend/pom.xml": hashes["backend/pom.xml"], "frontend/package-lock.json": "0" * 64, "gone/pom.xml": "1" * 64})
        seen, journal = self.check()
        self.assertEqual(seen, [["docker", "volume", "inspect", "shop-cache"]], "no docker run: the volume is inspected only")
        ev, kw = journal.write.call_args[0][0], journal.write.call_args[1]
        self.assertEqual((ev, kw["volume"], kw["commit"]), ("dep_cache", "shop-cache", "c" * 40))
        self.assertEqual(kw["stale"], ["frontend/package-lock.json", "gone/pom.xml"])

    def test_should_do_nothing_without_the_key(self):
        self.cfg = {"gate_cache": None}
        self.rules("sh check.sh")
        seen, journal = self.check(inspect_rc=1)
        self.assertEqual((seen, journal.write.called), ([], False))


class CacheMissTest(unittest.TestCase):
    """[REQ-V420-07] the spike's exact miss lines (docs/evals/2026-12-26-gate-dep-cache-spike.md) hold the task for a refill."""
    LINES = ["[ERROR] \tCannot access central (https://repo.maven.apache.org/maven2) in offline mode and the artifact "
             "com.google.j2objc:j2objc-annotations:jar:3.0.0 has not been downloaded from it before.",
             "Failed to install the Maven distribution",
             "curl: Failed to fetch https://repo.maven.apache.org/maven2/org/apache/maven/apache-maven/3.9.16/apache-maven-3.9.16-bin.zip",
             "npm error code ENOTCACHED"]

    def test_should_find_each_miss_line_and_nothing_in_an_ordinary_red(self):
        for line in self.LINES:
            self.assertEqual(gaterun.cache_miss(f"x\n{line}\ny\n"), line.strip())
        self.assertIsNone(gaterun.cache_miss("[ERROR] Tests run: 3, Failures: 1\nnpm error code E404\nFailed to fetch the weather\n"))

    def gates(self, text, rc):
        st, d = ScopeTest(), Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        run = ScopeTest.stub(st, d)
        run.reports, run.round, run.gates_env, run.verify = d, 0, lambda: {}, lambda *a: None
        run.base = "b" * 40

        def box(out, env):
            Path(out).write_text(text)
            return rc
        with mock.patch.object(run, "gate_container", box, create=True):
            return run.gates()

    def test_should_hold_a_red_gate_with_a_miss_line_for_a_refill(self):
        with self.assertRaises(Halt) as e:
            self.gates("### Gates\n- 1 a: fail\n" + self.LINES[3] + "\n- verdict: not ready\n", 1)
        self.assertEqual(e.exception.kind, "infra")
        self.assertIn("ENOTCACHED", e.exception.reason)
        self.assertIn("specter_run.py cache", e.exception.reason)

    def test_should_send_a_red_gate_without_one_to_the_fix_round(self):
        self.assertEqual(self.gates("### Gates\n- 1 a: fail\n- verdict: not ready\n", 1), 1)


if __name__ == "__main__":
    unittest.main()
