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
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import quote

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
    """(what must change before CI may run a pushed `orch/*` branch, workflows to look at): the branch's build files run in any
    workflow the repo already has, so the job must hold a read-only token and no secret. An environment's secrets count unless it
    names its branches one by one and none is the factory's. RuntimeError when a setting cannot be read."""
    def read(path, *more):
        return json.loads(ok(gh("api", f"repos/{repo}/{path}", *more), f"read {path}"))
    if not read("actions/permissions")["enabled"]:
        return [], []
    token = read("actions/permissions/workflow")
    bad = ["set Workflow permissions to read-only"] * (token["default_workflow_permissions"] != "read")
    bad += ["do not let Actions create and approve pull requests"] * bool(token["can_approve_pull_request_reviews"])
    org = ok(gh("api", f"repos/{repo}", "--jq", ".owner.type"), "read the owner").strip() == "Organization"  # a user's repo has none
    counts = {"repository": read("actions/secrets?per_page=1")["total_count"],
              "organization": read("actions/organization-secrets?per_page=1")["total_count"] if org else 0}
    bad += [f"remove the {n} {kind} secret(s) Actions can read here, or move them to an environment only main can use"
            for kind, n in counts.items() if n]
    envs = read("environments?per_page=100")
    bad += ["more than 100 environments: this check reads the first 100 only"] * (envs.get("total_count", 0) > len(envs["environments"]))
    for env in envs["environments"]:
        at, policy = f"environments/{quote(env['name'], safe='')}", env["deployment_branch_policy"] or {}
        if not read(f"{at}/secrets?per_page=1")["total_count"]:
            continue
        # "protected branches only" is every branch on a repo that rulesets alone protect, which is how onboard sets a repo up
        names = [b["name"] for b in read(f"{at}/deployment-branch-policies?per_page=100")["branch_policies"]] \
            if policy.get("custom_branch_policies") else ["*"]
        if any(set(n) & set("*?[") or n.startswith("orch/") for n in names):
            bad.append(f"limit environment `{env['name']}` to branches named one by one (Selected branches, no pattern): it holds secrets")
    # shortcut: a workflow's own `permissions:` can raise its token past the default and is only pointed at, not refused, since a
    # release workflow on main needs one; refuse when a factory repo's CI runs such a job on pull requests.
    flows = gh("api", f"repos/{repo}/contents/.github/workflows")
    look = [f["name"] for f in (json.loads(ok(flows, "read the workflows")) if "HTTP 404" not in flows.stderr else [])
            if f["type"] == "file" and re.search(r":\s*write\b|write-all", ok(gh("api", f"repos/{repo}/contents/.github/workflows/{quote(f['name'])}",
                                                                           "-H", "Accept: application/vnd.github.raw"), f"read {f['name']}"))]
    return bad, look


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
        bad, look = actions(repo)
        if bad:  # before anything is created: a repo that fails this is not onboarded
            print("FAIL actions: a pushed branch's CI run could reach a secret or a write token. In the repo's settings: " + "; ".join(bad))
            return 1
        print("ok actions: off, or a read-only token and no secret a branch can reach")
        if look:
            print("look actions: " + ", ".join(f"`{n}`" for n in sorted(look)) + " give their own job a write or id-token permission: "
                  "make sure none runs on `orch/*` pushes or on pull requests")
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
