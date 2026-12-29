"""Onboard a repo for the factory (#753) in one idempotent command: the App can read it, the labels, the four rulesets.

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
