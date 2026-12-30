"""config.load_config and core.box_cmd (o1): the gate box's CPU quota, the box's cache TTL, the example runners' tool lists and
the runner model check (v263). Pure: no run, no docker. Run: python3 config_test.py"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
ORCH = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ORCH))
import config  # noqa: E402
import core  # noqa: E402

HOST = json.loads((ORCH / "config.example.json").read_text())


def load(**changes):
    """load_config on the host example with top-level keys changed: (config, stderr), or (the SystemExit code, stderr)."""
    raw = {**json.loads(json.dumps(HOST)), **changes}
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "c.json"
        p.write_text(json.dumps(raw))
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            try:
                return config.load_config(str(p)), err.getvalue()
            except SystemExit as e:
                return e.code, err.getvalue()


def dies(**changes):
    """The stderr of a load_config that must exit 2."""
    got, err = load(**changes)
    if got != 2:
        raise AssertionError(f"load_config accepted {changes}")
    return err


def runner(role, cmd_model=None, eq=False, model=None):
    """The host example's runners with role's --model value (or its --model=X form) and model key replaced."""
    rs = json.loads(json.dumps(HOST["runners"]))
    cmd = rs[role]["cmd"]
    i = cmd.index("--model")
    if cmd_model is None:
        del cmd[i:i + 2]
    elif eq:
        cmd[i:i + 2] = [f"--model={cmd_model}"]
    else:
        cmd[i + 1] = cmd_model
    if model:
        rs[role]["model"] = model
    return rs


class BoxRefuses(unittest.TestCase):
    """#894: the globs this account's box refuses to write, on top of the built-in workflow ones."""

    def test_should_default_to_none_and_keep_a_list_of_globs(self):
        self.assertEqual(load()[0]["box_refuses"], [])
        self.assertEqual(load(box_refuses=["*.sh", "*.lock"])[0]["box_refuses"], ["*.sh", "*.lock"])

    def test_should_refuse_anything_but_a_short_list_of_non_empty_strings(self):
        for bad in ("*.sh", [""], [1], ["*"], ["**/*.sh"], ["a"] * 21):
            self.assertIn("box_refuses", dies(box_refuses=bad), bad)


class GateCpus(unittest.TestCase):
    def test_should_default_to_box_cpus_when_gate_cpus_is_unset(self):
        self.assertEqual(load(box_cpus=3)[0]["gate_cpus"], 3)

    def test_should_take_gate_cpus_when_set(self):
        c = load(box_cpus=2, gate_cpus=6)[0]
        self.assertEqual((c["box_cpus"], c["gate_cpus"]), (2, 6))

    def test_should_refuse_a_gate_cpus_that_is_not_a_cpu_count(self):
        for bad in (0, 65, "6", True):
            self.assertIn("gate_cpus", dies(gate_cpus=bad), bad)

    def test_should_refuse_gate_docker_outside_runtime_container(self):
        self.assertIn("runtime container", dies(gate_docker=True))  # host example: the sidecar runs only around the gate container

    def test_should_not_warn_about_gate_cpus(self):
        self.assertNotIn("unknown key", load(gate_cpus=6)[1])


CONTAINER = {"runtime": "container", "container_allowed": "2026-12-26 t"}


class GateCache(unittest.TestCase):
    """v420 [REQ-V420-02]: gate_cache names the project's own dependency cache volume; no default, container runtime only."""
    def load(self, **kw):
        with mock.patch.dict(os.environ, {core.BOX_TOKEN: "t"}):
            return load(**CONTAINER, **kw)

    def test_should_have_no_cache_when_the_key_is_unset(self):
        self.assertIsNone(self.load()[0]["gate_cache"])

    def test_should_take_a_volume_name(self):
        c, err = self.load(gate_cache="specter-cache-shop")
        self.assertEqual(c["gate_cache"], "specter-cache-shop")
        self.assertNotIn("unknown key", err)

    def test_should_refuse_a_name_that_is_not_a_volume_or_belongs_to_something_else(self):
        for bad in ("", 3, True, "-v", "Cache", "a", "x" * 65, "has space", core.BOX_M2, "specter-jdk", "specter-node",
                    "specter-20261226T101010-123-gates-0"):
            with mock.patch.dict(os.environ, {core.BOX_TOKEN: "t"}):
                self.assertIn("gate_cache", dies(**CONTAINER, gate_cache=bad), bad)

    def test_should_refuse_it_outside_runtime_container(self):
        self.assertIn("gate_cache", dies(gate_cache="specter-cache-shop"))


class AgentsToken(unittest.TestCase):
    """#835: a container config needs the agents' token only for a pass that may dispatch an agent."""
    def load(self, **kw):
        """load_config of the host example in runtime container, with no token in the environment: (runtime or exit code, stderr)."""
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ), contextlib.redirect_stderr(io.StringIO()) as err:
            os.environ.pop(core.BOX_TOKEN, None)
            (Path(d) / "c.json").write_text(json.dumps({**HOST, "runtime": "container", "container_allowed": "2026-12-25 t"}))
            try:
                return config.load_config(str(Path(d) / "c.json"), **kw)["runtime"], err.getvalue()
            except SystemExit as e:
                return e.code, err.getvalue()

    def test_should_refuse_a_container_config_without_the_token_by_default(self):
        rc, err = self.load()
        self.assertEqual(rc, 2)
        self.assertIn(core.BOX_TOKEN, err)

    def test_should_load_it_without_the_token_for_a_pass_that_dispatches_nothing(self):  # organize --survey, --dry-run
        self.assertEqual(self.load(token=False)[0], "container")


class BoxCacheTtl(unittest.TestCase):
    def test_should_give_every_agent_box_a_five_minute_cache(self):
        box = {"name": "b", "memory": "4g", "cpus": 2, "network": "n", "proxy": "p", "mounts": [], "image": "i"}
        argv = core.box_cmd(box, ["claude"], "/w", 60)
        i = argv.index("CLAUDE_CODE_PROMPT_CACHE_TTL=5m")
        self.assertEqual(argv[i - 1], "-e")
        self.assertLess(i, argv.index("i"), "the variable must come before the image")


class ExampleRunners(unittest.TestCase):
    def test_should_offer_each_example_runner_only_its_allowed_tools(self):
        for f in ("config.example.json", "config.container.example.json"):
            for role, r in json.loads((ORCH / f).read_text())["runners"].items():
                cmd, where = r["cmd"], f"{f} {role}"
                self.assertIn("--disable-slash-commands", cmd, where)
                self.assertIn("--strict-mcp-config", cmd, where)
                tools = cmd[cmd.index("--tools") + 1].split(",")
                at = cmd.index("--allowedTools") + 1
                allowed = []
                while at < len(cmd) and not cmd[at].startswith("-"):
                    allowed.append(cmd[at])
                    at += 1
                self.assertEqual(tools, allowed, where)


class RunnerModel(unittest.TestCase):
    def test_should_refuse_a_cmd_model_other_than_the_model_key(self):
        err = dies(runners=runner("inspector", "claude-haiku-5-5"))
        self.assertIn("runners.inspector", err)
        self.assertIn("claude-haiku-5-5", err)

    def test_should_refuse_the_equals_form_too(self):
        self.assertIn("runners.planner", dies(runners=runner("planner", "claude-sonnet-5-5", eq=True)))

    def test_should_load_a_matching_model_in_either_form(self):
        self.assertEqual(load(runners=runner("planner", "claude-opus-5-5", eq=True))[0]["runners"]["planner"]["model"], "claude-opus-5-5")

    def test_should_load_a_cmd_without_model(self):
        self.assertEqual(load(runners=runner("builder"))[0]["runners"]["builder"]["model"], "claude-haiku-5-5")



class MaxAgents(unittest.TestCase):  # v090 task 14: tasks of one feature run at once
    def test_should_default_to_one_agent(self):
        self.assertEqual(load()[0]["max_agents"], 1)

    def test_should_take_one_to_three(self):
        self.assertEqual([load(max_agents=n)[0]["max_agents"] for n in (1, 2, 3)], [1, 2, 3])

    def test_should_refuse_anything_else(self):
        for bad in (0, 4, 2.0, "2", True):
            self.assertIn("max_agents", dies(max_agents=bad))


class PasslistModel(unittest.TestCase):  # #656 P2: the pass list's own model, for a trial
    def test_should_default_to_none_so_the_pass_list_runs_on_the_inspector(self):
        self.assertIsNone(load()[0]["passlist_model"])

    def test_should_take_a_full_model_id(self):
        self.assertEqual(load(passlist_model="claude-sonnet-5-5")[0]["passlist_model"], "claude-sonnet-5-5")

    def test_should_refuse_a_bad_id_or_the_builder_model(self):
        for bad in ("sonnet", 5, HOST["runners"]["builder"]["model"]):
            self.assertIn("passlist_model", dies(passlist_model=bad))

class Limits(unittest.TestCase):  # v500
    def test_should_keep_the_old_behaviour_when_no_new_key_is_set(self):
        cfg = load()[0]
        self.assertEqual({k: cfg[k] for k in ("story_usd", "day_usd", "month_usd", "more_usd", "pick_label", "control_issue")},
                         {"story_usd": 15, "day_usd": None, "month_usd": None, "more_usd": 3, "pick_label": "specter:pick", "control_issue": None})

    def test_should_refuse_a_bad_limit_label_or_issue_naming_the_key(self):
        for k, bad in (("story_usd", (0, 201, "5", True, None)), ("day_usd", (0, 1001, "5", False)), ("month_usd", (0, 10001)), ("more_usd", (0, 201, None)),
                       ("pick_label", ("pick", "specter:stop", "specter:pick x", "specter:pick&x", 3)), ("control_issue", (0, "7", True))):
            for v in bad:
                self.assertIn(f"organize.{k}", dies(organize={k: v}), v)

    def test_should_refuse_an_organize_that_is_no_object(self):
        self.assertIn("config: organize", dies(organize=5))

    def test_should_refuse_a_day_or_month_limit_when_a_runner_has_no_cap(self):  # [REQ-V500-02]
        rs = json.loads(json.dumps(HOST["runners"]))
        for r in rs.values():
            r["cmd"] = [a for i, a in enumerate(r["cmd"]) if "--max-budget-usd" not in (a, r["cmd"][i - 1])] + ["--max-budget-usd", "2"]
        for k in ("day_usd", "month_usd"):
            self.assertEqual(load(organize={k: 10}, runners=rs)[0][k], 10)
        rs["inspector"]["cmd"] = rs["inspector"]["cmd"][:-2]
        for k in ("day_usd", "month_usd"):
            self.assertIn("runners.inspector.cmd", dies(organize={k: 10}, runners=rs))


if __name__ == "__main__":
    os.environ.pop("CLAUDE_CODE_OAUTH_TOKEN", None)
    unittest.main(verbosity=0)
