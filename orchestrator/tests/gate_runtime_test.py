"""v320 (#728), o7: the JDK from the base's root .sdkmanrc, and gate_docker's rootless sidecar, through a fake docker (a recorder
in place of subprocess.run). Pure: no task run. Run: python3 gate_runtime_test.py"""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import core  # noqa: E402
import gatebox  # noqa: E402
import prepare  # noqa: E402
import toolchain  # noqa: E402
import workspace  # noqa: E402
import gates_test  # noqa: E402
from halt import Halt  # noqa: E402

ARGS = ("g", "img", "4g", 6, "/base", "/exp", 60)


def fake_docker(seen, out="miss\n"):
    """subprocess.run as a docker that records each argv (without `docker`) and exits 0."""
    return lambda cmd, **kw: seen.append(cmd[1:]) or subprocess.CompletedProcess(cmd, 0, out, "")


class GateDockerTest(unittest.TestCase):
    tmp, stub = gates_test.ScopeTest.tmp, gates_test.ScopeTest.stub
    setUp = gates_test.ScopeTest.setUp

    def test_should_keep_todays_argv_when_the_key_is_off(self):
        self.assertEqual(gatebox.argv(*ARGS, cache=None, jdk=None, docker=False), [
            "docker", "run", "--rm", "--init", "--name", "g", "--user", f"{os.getuid()}:{os.getgid()}", "--memory", "4g", "--cpus", "6",
            "--pids-limit", "1024", "--network", "none", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "-e", "HOME=/tmp", "-e", "MAVEN_OPTS=-Duser.home=/tmp", "-e", "JAVA_TOOL_OPTIONS=-Duser.home=/tmp", "-e", "GATES_PASS_OUTPUT=1",
            "-v", "/base:/base:ro", "-v", "/exp:/exp:ro", "-w", "/exp", "img", "timeout", "-k", "10", "90", "sh", "-c", gatebox.PREP, "sh",
            "python3", "-I", "-B", "/base/.specs/kit/scripts/gates.py", "--specs", ".specs", "--file", "/base/.specs/steering/spec-rules.md"])

    def test_should_keep_the_bodys_own_error_when_the_teardown_also_leaves_something(self):
        def docker(cmd, **kw):  # every removal fails; the rest answers 0
            return subprocess.CompletedProcess(cmd, int(cmd[1] in ("rm", "volume", "network") and "rm" in cmd[1:3]), "", "busy")
        said = io.StringIO()
        with mock.patch.object(gatebox.subprocess, "run", docker), contextlib.redirect_stderr(said):
            with self.assertRaises(Halt) as got:
                with gatebox.sidecar("g", {"gate_docker": True, "box_memory": "4g", "gate_cpus": 6, "timeout_s": 60}, {}):
                    raise Halt(1, "the gate's own halt")
            self.assertEqual(got.exception.reason, "the gate's own halt")
            self.assertIn("left over g, g-docker, g-tree, g-net", said.getvalue())
            with self.assertRaisesRegex(RuntimeError, "left over g, g-docker, g-tree, g-net"):  # a clean body: the leftovers are the error
                with gatebox.sidecar("g", {"gate_docker": True, "box_memory": "4g", "gate_cpus": 6, "timeout_s": 60}, {}):
                    pass

    def test_should_run_the_gate_in_its_own_sidecar_and_tear_it_down_when_the_gate_ends_or_times_out(self):
        for why, gate_rc in (("exit", 1), ("timeout", None), ("error", RuntimeError("boom"))):
            with self.subTest(why):
                d, seen = self.tmp(), []
                run = self.stub(d)
                run.cfg.update(gate_docker=True, gate_image="specter-gate:0.2")

                def gate(cmd, *a):
                    seen.append(["<gate>", *cmd])
                    if isinstance(gate_rc, Exception):
                        raise gate_rc
                    return gate_rc
                with mock.patch.object(gatebox, "export"), mock.patch.object(gatebox.subprocess, "run", fake_docker(seen)), \
                        mock.patch.object(gatebox, "run", gate):
                    if isinstance(gate_rc, Exception):
                        self.assertRaises(Halt, run.gate_container, d / "gate-0.out", {})
                    else:
                        self.assertEqual(run.gate_container(d / "gate-0.out", {}), gate_rc)
                n = "specter-run-1-gates-0"
                side, vol, net = f"{n}-docker", f"{n}-tree", f"{n}-net"
                label = f"specter-run={n}"
                self.assertEqual(seen[:3], [["network", "create", "--label", label, net], ["volume", "create", "--label", label, vol], [
                    "run", "-d", "--init", "--name", side, "--label", label, "--network", net, "--security-opt", "seccomp=unconfined",
                    "--security-opt", "apparmor=rootlesskit", "--security-opt", "systempaths=unconfined", "--device", "/dev/net/tun",
                    "-e", "DOCKER_TLS_CERTDIR=", "-e", "DOCKERD_ROOTLESS_ROOTLESSKIT_FLAGS=-p 127.0.0.1:2375:2375/tcp",
                    "--memory", "4g", "--cpus", "6", "--pids-limit", "4096", "-v", f"{vol}:/gates-tree", "--entrypoint", "timeout",
                    gatebox.DIND, "-k", "10", "210", "dockerd-entrypoint.sh", "dockerd", "--host=unix:///run/user/1000/docker.sock",
                    "--host=tcp://0.0.0.0:2375", "--tls=false"]])
                self.assertEqual(seen[3:5], [["exec", side, "docker", "-H", "tcp://127.0.0.1:2375", "info"],
                                             ["exec", "-u", "0", side, "chmod", "1777", "/gates-tree"]])
                g = seen[5]
                self.assertEqual(g[0], "<gate>")
                for pair in (["--network", f"container:{side}"], ["-e", "HOME=/gates-tree"], ["-e", "DOCKER_HOST=tcp://127.0.0.1:2375"],
                             ["-e", "TESTCONTAINERS_RYUK_DISABLED=true"], ["-v", f"{vol}:/gates-tree"]):
                    self.assertTrue(any(g[i:i + 2] == pair for i in range(len(g))), pair)
                self.assertNotIn("none", g)
                self.assertEqual(seen[6:], [["rm", "-f", n], ["rm", "-fv", side], ["volume", "rm", vol], ["network", "rm", net]])

    def test_should_send_the_rows_stderr_to_stdout_when_prep_runs_them(self):
        # docker keeps no order between a container's two streams: a green run's kept output (stderr) landed after its Gates block (#773)
        with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as tree:
            r = subprocess.run(["sh", "-c", gatebox.PREP, "sh", "sh", "-c", "echo kept >&2; echo '### Gates'"], cwd=tree,
                               env={**os.environ, "HOME": home}, capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "kept\n### Gates\n", ""))

    def test_should_let_a_docker_row_through_only_when_the_key_is_on(self):
        self.assertIsNone(gatebox.refusal(["docker compose up -d"], True, None, docker=True))
        self.assertIn("no docker", gatebox.refusal(["docker compose up -d"], True, None))


class SdkmanrcTest(unittest.TestCase):
    tmp, linked = gates_test.ScopeTest.tmp, gates_test.SelfHostTest.linked

    def prep(self, text):
        """(Prepare.jdk_prep's result, the docker calls, the journal) on a base whose root .sdkmanrc holds text (None: no file)."""
        base, seen, journal = self.tmp(), [], mock.Mock()
        if text is not None:
            (base / ".sdkmanrc").write_text(text)
        stub = SimpleNamespace(cfg={"runtime": "container"}, base_wt=base, journal=mock.Mock(path=Path("run-1.jsonl")),
                               gates_env=lambda: {})
        stub.journal.write = journal
        with mock.patch.object(toolchain.subprocess, "run", fake_docker(seen)):
            return prepare.Prepare.jdk_prep(stub), seen, journal

    def test_should_install_the_pinned_jdk_and_mount_it_in_the_box_and_the_gate_when_the_id_is_valid(self):
        jdk, seen, journal = self.prep("# pins\r\njava=25.0.4-tem\r\nmaven=3.9.9\r\n")
        self.assertEqual(jdk, "25.0.4-tem")
        self.assertEqual(seen, [["run", "--rm", "--init", "--name", "specter-run-1-toolchain", "--cap-drop", "ALL", "--security-opt",
                                 "no-new-privileges", "--memory", "1g", "--pids-limit", "256", "-v", "specter-jdk:/opt/sdkman/candidates/java",
                                 "specter-toolchain:0.2", "timeout", "-k", "10", "900", "bash", "-c", toolchain.SCRIPT, "bash", "25.0.4-tem"]])
        self.assertEqual(journal.call_args[0][0], "toolchain")
        self.assertEqual({k: journal.call_args[1][k] for k in ("jdk", "hit")}, {"jdk": "25.0.4-tem", "hit": False})
        mount = ["-v", "specter-jdk:/opt/specter-jdk:ro", "-e", "JAVA_HOME=/opt/specter-jdk/25.0.4-tem"]
        g = gatebox.argv(*ARGS, jdk=jdk)
        box = core.box_cmd({"name": "b", "memory": "4g", "cpus": 2, "network": "n", "proxy": "p", "mounts": [], "image": "img", "jdk": jdk},
                           ["claude", "-p"], "/w", 60)
        for argv in (g, box):
            self.assertEqual(argv[argv.index("img") - 4:argv.index("img")], mount)
        self.assertEqual(g[g.index("-c") + 1], toolchain.PATH_FIRST + gatebox.PREP)
        self.assertEqual(box[-6:], ["sh", "-c", toolchain.PATH_FIRST + 'exec "$@"', "sh", "claude", "-p"])

    def test_should_accept_a_plus_in_the_id_when_sdkman_lists_one_like_that(self):
        jdk, seen, _ = self.prep("java=21.0.13.1+2-tem\n")  # #847: the id stays one argv word, so `+` needs no escaping
        self.assertEqual(jdk, "21.0.13.1+2-tem")
        self.assertEqual(seen[0][-1], "21.0.13.1+2-tem")
        self.assertEqual(gatebox.argv(*ARGS, jdk=jdk).count("JAVA_HOME=/opt/specter-jdk/21.0.13.1+2-tem"), 1)

    def test_should_halt_naming_the_file_when_it_is_malformed(self):
        for text in ("java=25-tem/../x\n", "java=25.0.4-tem\njava=21.0.9-tem\n", "maven=3.9.9\n", "java=latest\n", "java=\n",
                     "java=21.0.1;id-tem\n", "java=21.0.1$(id)-tem\n", "java=21.0.1 x-tem\n", "java=21/0-tem\n", "java=+21-tem\n",
                     "java=21.0.1`id`-tem\n"):
            with self.subTest(text):
                with self.assertRaises(Halt) as cm:
                    self.prep(text)
                self.assertEqual(cm.exception.kind, "decision")
                self.assertIn(".sdkmanrc", str(cm.exception))

    def test_should_refuse_a_symlinked_file(self):
        base = self.tmp()
        (base / "pin").write_text("java=25.0.4-tem\n")
        (base / ".sdkmanrc").symlink_to(base / "pin")  # it could point out of the base
        with self.assertRaisesRegex(ValueError, "symlink"):
            toolchain.jdk(base)

    def test_should_keep_the_image_jdk_with_one_journal_line_when_there_is_no_file(self):
        jdk, seen, journal = self.prep(None)
        self.assertEqual((jdk, seen), (None, []))
        self.assertEqual(journal.call_args[0][0], "toolchain")
        self.assertEqual(journal.call_args[1]["jdk"], "image")
        self.assertNotIn("JAVA_HOME", " ".join(gatebox.argv(*ARGS, jdk=None)))

    def test_should_guard_a_diff_that_touches_an_sdkmanrc(self):
        ws = self.linked(lambda d: "../kit")
        self.assertCountEqual(workspace.Workspace.guarded(ws, [".sdkmanrc", "services/a/.sdkmanrc", "docs/x.md"]),
                              [".sdkmanrc", "services/a/.sdkmanrc"])

    def test_should_guard_a_nested_maven_wrapper_and_the_node_pin(self):  # v420 [REQ-V420-09]
        ws = self.linked(lambda d: "../kit")
        hits = ["backend/mvnw", "backend/mvnw.cmd", "backend/.mvn/wrapper/maven-wrapper.properties", ".nvmrc", "frontend/.nvmrc"]
        self.assertCountEqual(workspace.Workspace.guarded(ws, hits + ["backend/pom.xml", "frontend/package-lock.json"]), hits)



class NvmrcTest(unittest.TestCase):
    """v420 [REQ-V420-06]: the Node of the base's root .nvmrc, installed once into specter-node, read-only and first on the gate's PATH."""
    tmp = gates_test.ScopeTest.tmp

    def prep(self, text, out="miss\n"):
        base, seen, journal = self.tmp(), [], mock.Mock()
        if text is not None:
            (base / ".nvmrc").write_text(text)
        stub = SimpleNamespace(cfg={"runtime": "container"}, base_wt=base, journal=mock.Mock(path=Path("run-1.jsonl")), gates_env=lambda: {})
        stub.journal.write = journal
        with mock.patch.object(toolchain.subprocess, "run", fake_docker(seen, out)):
            return prepare.Prepare.node_prep(stub), seen, journal

    def test_should_install_the_pinned_node_once_and_put_it_first_in_the_gate(self):
        for text in ("22.22.1\n", "v22.22.1\n", "# the frontend's Node\n\n22.22.1\r\n"):
            with self.subTest(text):
                node, seen, journal = self.prep(text)
                self.assertEqual(node, "22.22.1")
                self.assertEqual(seen, [["run", "--rm", "--init", "--name", "specter-run-1-node", "--cap-drop", "ALL", "--security-opt",
                                         "no-new-privileges", "--memory", "1g", "--pids-limit", "256", "-v", "specter-node:/opt/specter-node",
                                         "specter-toolchain:0.2", "timeout", "-k", "10", "900", "bash", "-c", toolchain.NODE_SCRIPT, "bash", "22.22.1"]])
                self.assertEqual((journal.call_args[0][0], journal.call_args[1]["node"], journal.call_args[1]["hit"]), ("toolchain", "22.22.1", False))
        g = gatebox.argv(*ARGS, node="22.22.1")
        self.assertEqual(g[g.index("img") - 4:g.index("img")], ["-v", "specter-node:/opt/specter-node:ro", "-e", "NODE_HOME=/opt/specter-node/22.22.1"])
        self.assertEqual(g[g.index("-c") + 1], toolchain.NODE_PATH_FIRST + gatebox.PREP)
        both = gatebox.argv(*ARGS, jdk="25.0.4-tem", node="22.22.1")
        self.assertEqual(both[both.index("-c") + 1], toolchain.PATH_FIRST + toolchain.NODE_PATH_FIRST + gatebox.PREP)

    def test_should_check_the_download_against_the_release_sums_and_mark_it_last(self):
        sc = toolchain.NODE_SCRIPT
        self.assertIn('curl -fsSLO "https://nodejs.org/dist/v$1/SHASUMS256.txt"', sc)
        self.assertIn("sha256sum -c -", sc)
        self.assertTrue(sc.rstrip().endswith('touch "$D/$1/.specter-ok" && echo miss'), sc)

    def test_should_keep_no_node_with_one_journal_line_when_there_is_no_file(self):
        node, seen, journal = self.prep(None)
        self.assertEqual((node, seen), (None, []))
        self.assertEqual((journal.call_args[0][0], journal.call_args[1]["node"]), ("toolchain", "none"))
        self.assertNotIn("specter-node", " ".join(gatebox.argv(*ARGS)))

    def test_should_halt_naming_the_file_when_it_is_not_one_exact_version(self):
        for text in ("lts/*\n", "22\n", "22.22\n", "node\n", "22.22.1 23.0.0\n", "22.22.1;id\n", "", "# only a comment\n"):
            with self.subTest(text):
                with self.assertRaises(Halt) as cm:
                    self.prep(text)
                self.assertEqual(cm.exception.kind, "decision")
                self.assertIn(".nvmrc", str(cm.exception))

    def test_should_refuse_a_symlinked_file(self):
        base = self.tmp()
        (base / "pin").write_text("22.22.1\n")
        (base / ".nvmrc").symlink_to(base / "pin")
        with self.assertRaisesRegex(ValueError, "symlink"):
            toolchain.node(base)


if __name__ == "__main__":
    unittest.main()
