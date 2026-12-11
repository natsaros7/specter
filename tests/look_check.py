"""The look check's unit cases (v240 REQ-V240-01 and -02): the state table, chip() and audit(). One `ok <name>` or
`FAIL <name>: <why>` line per case; exit 1 if any fails. Stdlib only; Python 3.8+. Task 8 adds the rendered surfaces."""
import contextlib
import io
import re
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit/scripts"))
import specter_style as S  # noqa: E402

failed = 0
HOSTILE = "<img src=x onerror=alert(1)>"


def case(fn):
    global failed
    try:
        fn()
        print("ok " + fn.__name__)
    except Exception:  # noqa: BLE001 - report any failure as one FAIL line
        failed += 1
        print("FAIL %s: %s" % (fn.__name__, traceback.format_exc().strip().splitlines()[-1]))
    return fn


@case
def should_draw_every_key_with_its_word():
    for key, (_, word, _) in S.STATES.items():
        c = S.chip(key)
        assert c.startswith('<span class="chip c-%s"><svg' % key) and c.endswith("</svg>%s</span>" % word), key
    assert len(S.STATES) >= 7 and S.STATES["dest"][1] == "reached its star"


@case
def should_escape_the_detail_and_add_it_after_the_word():
    c = S.chip("done", HOSTILE)
    assert "<img" not in c and "&lt;img" in c and c.endswith("done · %s</span>" % S.html.escape(HOSTILE)), c


@case
def should_raise_on_a_key_outside_the_table():
    for bad in ("Succeeded", '"><script>', ""):
        try:
            S.chip(bad)
        except ValueError:
            continue
        raise AssertionError("no ValueError for %r" % bad)


@case
def should_draw_waiting_in_faint_and_ready_in_ink():
    w, r = S.chip("waiting"), S.chip("ready")
    assert "var(--faint)" in w and "var(--dim)" not in w, w
    assert "var(--ink)" in r and "var(--faint)" not in r, r
    assert "stroke-dasharray" in w and "stroke-dasharray" in r  # both still read as the to-do ring


@case
def should_draw_stopped_as_a_ring_with_a_slash_never_dashed():
    c = S.chip("stopped")
    assert "stroke-dasharray" not in c and "var(--faint)" in c and "<path" in c, c


@case
def should_list_every_key_in_style_md():
    md = (ROOT / "docs/design/style.md").read_text()
    missing = [k for k in S.STATES if "`%s`" % k not in md]
    assert not missing, missing


@case
def should_use_only_token_colours_and_real_star_states_in_the_table():
    for key, (star, _, colour) in S.STATES.items():
        assert colour in S.TOKENS["dark"] and colour in S.TOKENS["light"], (key, colour)
        assert S.STATES[star][0] == star, (key, star)  # an alias maps to one of the seven base states


NAVY = "#0b1530"


@case
def should_find_a_navy_hex_in_a_style_block_and_in_attributes():
    assert S.audit("<style>body{background:%s}</style>" % NAVY, "p.html")
    assert S.audit('<svg><rect fill="%s"/></svg>' % NAVY, "p.svg")
    assert S.audit('<rect stroke="%s"/>' % NAVY, "p.svg") and S.audit('<stop stop-color="%s"/>' % NAVY, "p.svg")
    assert S.audit('<div style="color:%s">x</div>' % NAVY, "p.html")
    assert S.audit(":root{--x:%s}" % NAVY, "site.css")


@case
def should_accept_token_values_and_ignore_issue_numbers_and_anchors():
    tok = S.TOKENS["dark"]["sky"]
    clean = ('<style>body{background:%s;color:var(--ink)}a:hover #beef{color:red}</style><p>see #343 and #bad</p>'
             '<a href="#i-ok">x</a><svg><use href="#i-ok"/><rect fill="%s"/><path fill="url(#g)"/></svg>' % (tok, tok.upper()))
    assert S.audit(clean, "p.html") == [], S.audit(clean, "p.html")


@case
def should_find_a_chip_word_outside_the_table():
    bad = '<span class="chip c-done"><svg></svg>Succeeded</span>'
    assert S.audit(bad, "p.html")
    assert S.audit('<span class="chip c-wat"><svg></svg>done</span>', "p.html")
    assert S.audit(S.chip("done", "merged") + S.chip("dest") + S.chip("proposed"), "p.html") == []


@case
def should_give_no_findings_on_a_clean_page():
    page = "<style>%s</style><p>%s</p>" % (S.css(), "".join(S.chip(k) for k in S.STATES))
    assert S.audit(page, "p.html") == [], S.audit(page, "p.html")


@case
def should_print_look_lines_and_exit_by_the_findings():
    cli = [sys.executable, "-B", str(ROOT / "kit/scripts/specter_style.py"), "audit"]
    with tempfile.TemporaryDirectory() as d:
        bad, good = Path(d, "bad.html"), Path(d, "good.html")
        bad.write_text("<style>a{color:%s}</style>" % NAVY)
        good.write_text(S.chip("done"))
        r = subprocess.run(cli + [str(bad), str(good)], capture_output=True, text=True)
        assert r.returncode == 1 and r.stdout.startswith("look: %s: " % bad) and "good.html" not in r.stdout, (r.stdout, r.stderr)
        assert subprocess.run(cli + [str(good)], capture_output=True, text=True).returncode == 0
        assert subprocess.run(cli + [d + "/missing.html"], capture_output=True, text=True).returncode == 2


def _report_page():
    """spec_report.py on a throwaway .specs with one feature per status; returns the page text."""
    import spec_report as R  # noqa: PLC0415 - after sys.path is set
    with tempfile.TemporaryDirectory() as d:
        feats = {"f-done": ("Done", None), "f-prog": ("In progress", None), "f-prop": ("Proposed", None),
                 "f-block": ("Blocked on something", None), "f-drop": ("Dropped", None), "f-new": (None, None)}
        for name, (st, _) in feats.items():
            fd = Path(d, ".specs", "features", name)
            fd.mkdir(parents=True)
            fd.joinpath("requirements.md").write_text("# %s\n\n%s\n## Requirements\n" % (name, "Status: %s\n" % st if st else ""))
        out = Path(d, "report.html")
        with contextlib.redirect_stdout(io.StringIO()):
            assert R.main(["--specs", str(Path(d, ".specs")), "--out", str(out)]) == 0
        return out.read_text()


@case
def should_render_each_report_status_as_its_own_chip():
    page = _report_page()
    for key in ("done", "in-progress", "proposed", "blocked", "dropped", "todo"):
        assert 'class="chip c-%s"' % key in page, key
    assert page.count('class="chip c-todo"') == 1, "Proposed or Dropped fell back to to do"
    assert "<td>Done</td>" not in page and 'class="warn">In progress' not in page


@case
def should_map_every_lint_status_to_a_table_key():
    import spec_lint  # noqa: PLC0415
    import spec_report as R  # noqa: PLC0415
    for name in [n for _, n in spec_lint.STATES] + ["Not started"]:
        assert R.STATUS_KEY[name] in S.STATES, name


@case
def should_wear_the_look_and_stay_script_free_and_url_free():
    page = _report_page()
    assert "<script" not in page and "http://" not in page and "https://" not in page
    assert S.css() in page and "@font-face" in page and "--fill-neutral" in page
    assert S.audit(page, "report.html") == [], S.audit(page, "report.html")
    assert ".bar i{display:block;height:100%;background:var(--done)}" in page


print("look_check: %d failed" % failed)
sys.exit(1 if failed else 0)
