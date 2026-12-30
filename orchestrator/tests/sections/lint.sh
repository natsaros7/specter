if sect lint "source lint: a broad except keeps Stop and Halt, no inherited env, reads only in platform read helpers (#251)"; then
# each bad form is caught alone in a scratch text, each good form passes, then the real tree passes
python3 -I - "$O" <<'PY' || fail "lint: srclint.py misses a bad form or flags a good one (above)"
import sys
sys.path.insert(0, sys.argv[1])
import srclint
T = "try:\n    f()\n"
bad = {"except Exception swallows": T + "except Exception:\n    pass\n", "bare except": T + "except:\n    pass\n",
       "BaseException kept": T + "except BaseException:\n    log()\n", "in a tuple": T + "except (ValueError, Exception):\n    pass\n",
       "only Stop re-raised": T + "except Stop:\n    raise\nexcept Exception:\n    pass\n",
       "noqa without a reason": T + "except Exception:  # noqa: BLE001\n    pass\n",
       "env os.environ": "subprocess.run(a, env=os.environ)\n", "env dict()": "subprocess.run(a, env=dict(os.environ))\n",
       "env .copy()": "subprocess.run(a, env=os.environ.copy())\n", "env {**}": "subprocess.run(a, env={**os.environ, 'X': '1'})\n",
       "env |": "subprocess.run(a, env=os.environ | {'X': '1'})\n", "env via a name": "e = os.environ.copy()\ne['X'] = '1'\nPopen(a, env=e)\n",
       "write=False outside platform_gh": "p.gh('pr', 'list', write=False)\n", "no env=": "subprocess.run(a)\n",
       "Popen, no env=": "subprocess.Popen(a)\n", "check_output, no env=": "subprocess.check_output(a)\n",
       "env comprehension": "subprocess.run(a, env={k: v for k, v in os.environ.items()})\n",
       "env dict(.items())": "subprocess.run(a, env=dict(os.environ.items()))\n", "env dict(**)": "subprocess.run(a, env=dict(**os.environ))\n",
       "env | on the right": "subprocess.run(a, env={'X': '1'} | os.environ)\n",
       "noqa env without a reason": "subprocess.run(a)  # noqa: env\n"}
good = {"Stop and Halt re-raised first": T + "except (Halt, Stop):\n    raise\nexcept Exception:\n    pass\n",
        "noqa with a reason": T + "except Exception:  # noqa: BLE001 - the board must never fail a run\n    pass\n",
        "BaseException re-raised": T + "except BaseException:\n    close()\n    raise\n", "narrow": T + "except ValueError:\n    pass\n",
        "env allow-list": "subprocess.run(a, env={k: os.environ[k] for k in ALLOW if k in os.environ})\n",
        "no env=, said why": "subprocess.run(a)  # noqa: env - the user's own gh, with the user's own login\n"}
miss = [k for k, src in bad.items() if len(srclint.check("task.py", src)) != 1]
miss += [k for k, src in good.items() if srclint.check("task.py", src)]
rd = "class P:\n    def %s(self):\n        return self.gh('x', write=False)\n"
miss += ["platform_gh read helper flagged"] * bool(srclint.check("platform_gh.py", rd % "stopped"))
miss += ["platform_gh other method passed"] * (len(srclint.check("platform_gh.py", rd % "post")) != 1)
# REQ-V255-24: ENV_ALLOW is read only in core.child_env; the [bot] strip lives only in platform_gh.py's login
ce = "def %s(*extra):\n    return {k: 1 for k in ENV_ALLOW + extra}\n"
miss += ["core child_env flagged"] * bool(srclint.check("core.py", ce % "child_env"))
miss += ["ENV_ALLOW in another core function passed"] * (len(srclint.check("core.py", ce % "other")) != 1)
miss += ["ENV_ALLOW in task.py passed"] * (len(srclint.check("task.py", ce % "child_env")) != 1)
miss += ["ENV_ALLOW attribute passed"] * (len(srclint.check("task.py", "e = sr.ENV_ALLOW\n")) != 1)
bs = "def %s(name):\n    return name.removesuffix('[bot]')\n"
miss += ["platform_gh login flagged"] * bool(srclint.check("platform_gh.py", bs % "login"))
miss += ["platform_gh other function passed"] * (len(srclint.check("platform_gh.py", bs % "other")) != 1)
miss += ["removesuffix elsewhere passed"] * (len(srclint.check("resume.py", bs % "login")) != 1)
miss += ["re.sub of [bot] passed"] * (len(srclint.check("task.py", 're.sub(r"\\[bot\\]$", "", login)\n')) != 1)
sys.exit("\n".join(miss) or None)
PY
python3 -I "$O/srclint.py" || fail "lint: orchestrator/*.py breaks a rule above"
# A *_test.py runs only because a section names it, or a test that one names imports it: a file nobody names never runs, and
# every gate stays green. Prints the stems (and any more given) that no other file under the two tests folders names.
unrun() { python3 -I - "$O" "$@" <<'PY'
import sys
from pathlib import Path
dirs = [Path(sys.argv[1]) / "tests", Path(sys.argv[1]).parent / "tests"]
text = {p: p.read_text(errors="replace") for d in dirs for p in d.rglob("*") if p.suffix in (".sh", ".py")}
stems = [p.stem for d in dirs for p in sorted(d.glob("*_test.py"))] + sys.argv[2:]
lost = [s for s in stems if not any(s in t for p, t in text.items() if p.stem != s)]
sys.exit("\n".join(lost) or None)
PY
}
unrun "nobody_runs_$$_test" 2>/dev/null && fail "lint: the unrun-test check misses a test file no section names"
unrun || fail "lint: no section runs the test file(s) above: name each in its section, as the others are"
fi
