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
sys.exit("\n".join(miss) or None)
PY
python3 -I "$O/srclint.py" || fail "lint: orchestrator/*.py breaks a rule above"
fi
