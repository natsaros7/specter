"""Onboard a repo for the factory (#753) in one idempotent command: the App can read it, its CI can leak nothing, the labels, the
four rulesets.

    python3 orchestrator/onboard.py <owner/repo> --config <config.json> [--dry-run]

One line per object: ok (there), done (created), would create (--dry-run). It creates what is missing and never edits or
deletes; a ruleset is matched by name only, so one with the same name and other rules is left alone. Labels and rulesets
are written with the maintainer's own gh login: the App has no Administration permission, by design, and its token (never
printed or on argv) only proves the install. Exit 0 all there or created, 1 a check or gh call failed, 2 bad input.
"""
import sys
sys.dont_write_bytecode = True
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import core
import platform_gh
import spend
from organize import LABELS

RULESETS = Path(__file__).resolve().parent / "rulesets"  # specter's own live rulesets, as the API takes them


def gh(*args, env=None):
    try:
        return subprocess.run(["gh", *args], capture_output=True, text=True, timeout=120, env=env)
    except (OSError, subprocess.TimeoutExpired) as e:
        return subprocess.CompletedProcess(args, 1, "", type(e).__name__)


def ok(r, what):
    """r's stdout, or RuntimeError naming the call and gh's last words."""
    if r.returncode:
        raise RuntimeError(f"{what}: {(r.stderr.strip() or 'exit %d' % r.returncode)[-200:]}")
    return r.stdout


def ensure(kind, name, have, dry, create):
    if name in have:
        return print(f"ok {kind} {name}")
    if dry:
        return print(f"would create {kind} {name}")
    ok(create(), f"create {kind} {name}")
    print(f"done {kind} {name}")


def actions(repo):
    """What must change before CI may run a pushed `orch/*` branch, [] when nothing: the branch's build files run in any workflow the
    repo already has, so the job must hold a read-only token and no secret. An environment's secrets count only when any branch can
    use it. RuntimeError when a setting cannot be read."""
    def read(path):
        return json.loads(ok(gh("api", f"repos/{repo}/{path}"), f"read {path}"))
    if not read("actions/permissions")["enabled"]:
        return []
    token = read("actions/permissions/workflow")
    bad = ["set Workflow permissions to read-only"] * (token["default_workflow_permissions"] != "read")
    bad += ["do not let Actions create and approve pull requests"] * bool(token["can_approve_pull_request_reviews"])
    org = gh("api", f"repos/{repo}/actions/organization-secrets?per_page=1")
    counts = {"repository": read("actions/secrets?per_page=1")["total_count"],  # a user's repo has no organization: 422
              "organization": 0 if org.returncode and "HTTP 422" in org.stderr else json.loads(ok(org, "read organization secrets"))["total_count"]}
    bad += [f"remove the {n} {kind} secret(s) Actions can read here, or move them to an environment only main can use"
            for kind, n in counts.items() if n]
    for env in read("environments?per_page=100").get("environments", []):
        if env["deployment_branch_policy"] is None and read(f"environments/{env['name']}/secrets?per_page=1")["total_count"]:
            bad.append(f"limit environment `{env['name']}` to its protected branches: it holds secrets and any branch can use it")
    return bad


def onboard(repo, plat, dry, pick=spend.PICK):
    hint = f"install the App on {repo}: https://github.com/apps/{platform_gh.Platform.login(plat['bot'])}/installations/new"
    try:
        with tempfile.TemporaryDirectory() as cwd:
            tok = platform_gh.mint(plat["token_cmd"], cwd)
        ok(gh("api", f"repos/{repo}", "--jq", ".full_name", env={**core.child_env(), "GH_TOKEN": tok}), "the App's token reads the repo")
        print(f"ok app can read {repo}")
    except (platform_gh.PlatformError, RuntimeError) as e:
        print(f"FAIL app: {e}; {hint}")
        return 1
    try:
        if bad := actions(repo):  # before anything is created: a repo that fails this is not onboarded
            print("FAIL actions: a pushed branch's CI run could reach a secret or a write token. In the repo's settings: " + "; ".join(bad))
            return 1
        print("ok actions: off, or a read-only token and no secret a branch can reach")
        have = {x["name"] for x in json.loads(ok(gh("label", "list", "--repo", repo, "--json", "name", "--limit", "500"), "label list"))}
        for name in (pick, *LABELS[1:], spend.MORE):
            ensure("label", name, have, dry, lambda: gh("label", "create", name, "--repo", repo))
        have = {x["name"] for x in json.loads(ok(gh("api", f"repos/{repo}/rulesets?per_page=100"), "ruleset list"))}
        for f in sorted(RULESETS.glob("*.json")):
            ensure("ruleset", json.loads(f.read_text())["name"], have, dry,
                   lambda: gh("api", "-X", "POST", f"repos/{repo}/rulesets", "--input", str(f)))
    except RuntimeError as e:
        print(f"FAIL {e}")
        return 1
    return 0


def main(argv=None):
    a = argparse.ArgumentParser(description="Onboard a repo for the factory: App check, labels, rulesets.")
    a.add_argument("repo")
    a.add_argument("--config", required=True)
    a.add_argument("--dry-run", action="store_true")
    a = a.parse_args(argv)
    try:
        raw = json.loads(Path(a.config).read_text())
    except (OSError, ValueError) as e:
        core.die("--config", f"cannot read it as JSON ({type(e).__name__})")
    plat = platform_gh.parse(raw.get("platform") if isinstance(raw, dict) else None, {}) or core.die("platform", "the config needs one")
    plat["repo"] == a.repo or core.die("platform.repo", f"is {plat['repo']}, not {a.repo}: the token_cmd mints for the config's repo")
    org = raw.get("organize")
    pick = spend.limits({"pick_label": org["pick_label"]} if isinstance(org, dict) and "pick_label" in org else {}, {}, core.die)["pick_label"]
    return onboard(a.repo, plat, a.dry_run, pick)


if __name__ == "__main__":
    sys.exit(main())
