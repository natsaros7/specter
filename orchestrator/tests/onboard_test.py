"""onboard.py (#753, o13): the App check, the labels and the four rulesets on a fake gh that keeps the repo's objects in
memory. Pure: no gh, no token command runs. Run: python3 onboard_test.py"""
import contextlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import onboard  # noqa: E402
import platform_gh  # noqa: E402
import record  # noqa: E402
from organize import LABELS as REQUIRED  # noqa: E402

LABELS = (*REQUIRED, "specter:more-budget")  # v500: created by onboard, not required by the organizer

TOK = "tok-secret-753"
RULESETS = {"main: PR and 1 approval", "bot writes only orch/*", "main: only admins update (O9)", "tags: admins only (O10)"}
PLAT = {"repo": "o/r", "token_cmd": ["/bin/mint"], "bot": "specter-bot[bot]", "maintainers": ["alice"]}


class Repo:
    """A fake gh and token command over one repo's labels and rulesets; calls records every argv and the env's GH_TOKEN."""
    def __init__(self, labels=(), rulesets=(), installed=True, fail=None, actions=None):
        self.labels, self.rulesets, self.installed, self.fail, self.calls = set(labels), set(rulesets), installed, fail, []
        self.actions = {"enabled": False, "token": "read", "approve": False, "secrets": 0, "org": None, "envs": {}, "workflows": {}, **(actions or {})}

    def run(self, cmd, **kw):
        cmd = list(cmd)
        self.calls.append((cmd, (kw.get("env") or {}).get("GH_TOKEN")))
        if cmd[0] == "/bin/mint":
            return subprocess.CompletedProcess(cmd, 0, TOK + "\n", "")
        ok = lambda out="": subprocess.CompletedProcess(cmd, 0, out, "")  # noqa: E731
        if self.fail and self.fail in " ".join(cmd):
            return subprocess.CompletedProcess(cmd, 1, "", "HTTP 403: Resource not accessible")
        if cmd[1:3] == ["api", "repos/o/r"] and ".owner.type" in cmd:
            return ok("User\n" if self.actions["org"] is None else "Organization\n")
        if cmd[1:3] == ["api", "repos/o/r"]:
            return ok("o/r\n") if self.installed else subprocess.CompletedProcess(cmd, 1, "", "HTTP 404: Not Found")
        if cmd[1:3] == ["label", "list"]:
            return ok(json.dumps([{"name": n} for n in sorted(self.labels)]))
        if cmd[1:3] == ["label", "create"]:
            self.labels.add(cmd[3])
            return ok()
        if cmd[1:3] == ["api", "repos/o/r/rulesets?per_page=100"]:
            return ok(json.dumps([{"id": 1, "name": n} for n in sorted(self.rulesets)]))
        if cmd[1:5] == ["api", "-X", "POST", "repos/o/r/rulesets"]:
            self.rulesets.add(json.loads(Path(cmd[cmd.index("--input") + 1]).read_text())["name"])
            return ok()
        if cmd[1] == "api" and cmd[2].startswith("repos/o/r/"):
            a, count = self.actions, lambda n: ok(json.dumps({"total_count": n}))
            path = cmd[2][len("repos/o/r/"):].split("?")[0]
            if path == "actions/permissions":
                return ok(json.dumps({"enabled": a["enabled"]}))
            if path == "actions/permissions/workflow":
                return ok(json.dumps({"default_workflow_permissions": a["token"], "can_approve_pull_request_reviews": a["approve"]}))
            if path == "actions/secrets":
                return count(a["secrets"])
            if path == "actions/organization-secrets":  # asked only of an organization's repo: a user's answers 422
                return count(a["org"]) if a["org"] is not None else subprocess.CompletedProcess(cmd, 1, "", "gh: Validation Failed (HTTP 422)")
            if path == "environments":
                envs = [{"name": n, "deployment_branch_policy": {"protected_branches": e[0] is True, "custom_branch_policies": isinstance(e[0], list)}
                         if e[0] is not None else None} for n, e in a["envs"].items()]
                return ok(json.dumps({"total_count": a.get("env_total", len(envs)), "environments": envs}))
            if path.startswith("environments/"):
                name, leaf = path.split("/")[1:]
                e = a["envs"][{"prod%2Feu": "prod/eu"}.get(name, name)]  # the name arrives URL-encoded
                return count(e[1]) if leaf == "secrets" else ok(json.dumps({"branch_policies": [{"name": b, "type": "branch"} for b in e[0]]}))
            if path == "contents/.github/workflows":
                if not a["workflows"]:
                    return subprocess.CompletedProcess(cmd, 1, "", "gh: Not Found (HTTP 404)")
                return ok(json.dumps([{"name": n, "type": "file"} for n in a["workflows"]]))
            if path.startswith("contents/.github/workflows/"):
                return ok(a["workflows"][path.rsplit("/", 1)[1]])
        raise AssertionError(f"unexpected call {cmd}")

    def writes(self):
        return [c for c, _ in self.calls if c[1:3] == ["label", "create"] or "POST" in c]


def run(repo, *args, plat=PLAT, organize=None):
    """(exit code, stdout) of onboard.main on a config file holding plat."""
    with tempfile.TemporaryDirectory() as d:
        cfg = Path(d) / "c.json"
        cfg.write_text(json.dumps({"platform": plat, **({"organize": organize} if organize else {})}))
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(onboard.subprocess, "run", repo.run), mock.patch.object(platform_gh.subprocess, "run", repo.run), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                rc = onboard.main(["o/r", "--config", str(cfg), *args])
            except SystemExit as e:
                rc = e.code
        return rc, out.getvalue() + err.getvalue()


class OnboardTest(unittest.TestCase):
    def test_should_take_each_label_name_from_its_one_constant_when_organize_lists_them(self):  # #701: no second spelling to drift
        spec = importlib.util.spec_from_file_location("organize_fresh", Path(onboard.__file__).with_name("organize.py"))
        fresh = importlib.util.module_from_spec(spec)
        with mock.patch.object(record, "FOLLOW_UP", "f"), mock.patch.object(platform_gh, "STOP", "s"):
            spec.loader.exec_module(fresh)
        self.assertEqual(fresh.LABELS[2:], ("f", "s"))

    def test_should_report_ok_and_write_nothing_when_every_object_is_there(self):
        repo = Repo(LABELS, RULESETS)
        rc, out = run(repo)
        self.assertEqual(rc, 0, out)
        self.assertEqual([l.split()[0] for l in out.splitlines()], ["ok"] * 11, out)
        self.assertEqual(repo.writes(), [])

    def test_should_create_only_what_is_missing_then_find_it_all_on_a_rerun(self):
        repo = Repo(LABELS[:1], ["tags: admins only (O10)"])
        rc, out = run(repo)
        self.assertEqual(rc, 0, out)
        self.assertEqual(sum(l.startswith("done ") for l in out.splitlines()), 7, out)
        self.assertEqual((repo.labels, repo.rulesets), (set(LABELS), RULESETS))
        n = len(repo.writes())
        self.assertEqual(run(repo)[0], 0)
        self.assertEqual(len(repo.writes()), n, "a rerun wrote again")

    def test_should_only_say_what_it_would_create_when_dry_run(self):
        repo = Repo()
        rc, out = run(repo, "--dry-run")
        self.assertEqual(rc, 0, out)
        self.assertEqual(sum(l.startswith("would create ") for l in out.splitlines()), 9, out)
        self.assertEqual(repo.writes(), [])

    def test_should_create_the_configured_pick_label_when_organize_names_one(self):  # [REQ-V500-07]
        repo = Repo(LABELS[1:], RULESETS)
        rc, out = run(repo, organize={"pick_label": "specter:pick-vps"})
        self.assertEqual((rc, [c[3] for c in repo.writes()]), (0, ["specter:pick-vps"]), out)
        self.assertEqual(run(Repo(), organize={"pick_label": "other"})[0], 2)

    def test_should_fail_with_the_install_hint_and_touch_nothing_when_the_app_is_not_installed(self):
        repo = Repo(installed=False)
        rc, out = run(repo)
        self.assertEqual(rc, 1, out)
        self.assertIn("https://github.com/apps/specter-bot/installations/new", out)
        self.assertEqual([c for c, _ in repo.calls if c[1:2] == ["label"] or "rulesets" in " ".join(c)], [])

    ON = {"enabled": True}

    def test_should_pass_when_ci_runs_with_a_read_only_token_and_no_secret_a_branch_can_reach(self):
        for actions in ({}, self.ON, {**self.ON, "org": 0}, {**self.ON, "envs": {"prod/eu": (["main", "release/1"], 3), "docs": (None, 0)}}):
            rc, out = run(Repo(LABELS, RULESETS, actions=actions))
            self.assertEqual((rc, out.count("ok actions")), (0, 1), (actions, out))

    def test_should_refuse_and_create_nothing_when_a_pushed_branch_could_reach_a_secret_or_a_write_token(self):
        for bad, word in (({"token": "write"}, "read-only"), ({"approve": True}, "approve pull requests"), ({"secrets": 2}, "2 repository secret"),
                          ({"org": 1}, "1 organization secret"), ({"envs": {"prod": (None, 1)}}, "`prod`"),
                          ({"envs": {"prod": (True, 1)}}, "`prod`"),  # "protected branches only": every branch, when only rulesets protect
                          ({"envs": {"prod": (["main", "orch/*"], 1)}}, "`prod`"), ({"envs": {"prod": (["*"], 1)}}, "`prod`"),
                          ({"envs": {"prod": (["release/*"], 1)}}, "`prod`"), ({"env_total": 101}, "more than 100 environments")):
            repo = Repo(actions={**self.ON, **bad})
            rc, out = run(repo)
            self.assertEqual(rc, 1, (bad, out))
            self.assertIn("FAIL actions", out)
            self.assertIn(word, out)
            self.assertEqual(repo.writes(), [], bad)

    def test_should_refuse_when_the_actions_settings_cannot_be_read(self):
        rc, out = run(Repo(fail="actions/permissions"))
        self.assertEqual((rc, "FAIL" in out), (1, True), out)
        repo = Repo(actions={**self.ON, "org": 0}, fail="organization-secrets")  # an organization's repo must answer
        self.assertEqual((run(repo)[0], repo.writes()), (1, []))

    def test_should_point_at_a_workflow_that_grants_itself_more_than_the_default_token(self):  # a look line, not a refusal
        flows = {"ci.yml": "on: push\npermissions:\n  contents: read\n", "bot.yml": "on: pull_request\npermissions:\n  pull-requests: write\n",
                 "aws.yml": "permissions:\n  id-token: write\n", "all.yml": "permissions: write-all\n"}
        rc, out = run(Repo(LABELS, RULESETS, actions={**self.ON, "workflows": flows}))
        look = [l for l in out.splitlines() if l.startswith("look actions")]
        self.assertEqual((rc, len(look)), (0, 1), out)
        self.assertEqual(["`all.yml`" in look[0], "`aws.yml`" in look[0], "`bot.yml`" in look[0], "`ci.yml`" in look[0]], [True, True, True, False])
        self.assertNotIn("look actions", run(Repo(LABELS, RULESETS, actions=self.ON))[1])

    def test_should_never_print_or_pass_the_token_on_argv(self):
        repo = Repo()
        rc, out = run(repo)
        self.assertNotIn(TOK, out)
        self.assertTrue(all(TOK not in " ".join(c) for c, _ in repo.calls))
        self.assertEqual({t for c, t in repo.calls if c[0] == "gh"}, {TOK, None})  # only the App check carries it
        self.assertEqual([c[1:3] for c, t in repo.calls if t], [["api", "repos/o/r"]])

    def test_should_exit_1_naming_the_call_when_a_create_fails(self):
        rc, out = run(Repo(fail="POST"))
        self.assertEqual(rc, 1, out)
        self.assertIn("FAIL", out)
        self.assertIn("403", out)

    def test_should_exit_2_when_the_config_names_another_repo_or_has_no_platform(self):
        self.assertEqual(run(Repo(), plat={**PLAT, "repo": "o/other"})[0], 2)
        self.assertEqual(run(Repo(), plat=None)[0], 2)

    def test_should_keep_four_templates_with_only_the_api_keys_and_the_admin_bypass(self):
        files = sorted(onboard.RULESETS.glob("*.json"))
        rs = [json.loads(f.read_text()) for f in files]
        self.assertEqual({r["name"] for r in rs}, RULESETS)
        for r in rs:
            self.assertEqual(set(r), {"name", "target", "enforcement", "conditions", "rules", "bypass_actors"}, r["name"])
            self.assertEqual(r["bypass_actors"], [{"actor_id": 5, "actor_type": "RepositoryRole", "bypass_mode": "always"}])
            self.assertEqual(r["enforcement"], "active")


if __name__ == "__main__":
    unittest.main()
