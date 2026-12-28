"""spec_view's cases (v230 design.md, "Tests"), run by G3 section 13f. One `ok <name>` or `FAIL <name>: <why>` line per case;
exit 1 if any fails. Stdlib only. Tasks 1 and 2: leads, the decisions parser, the lint findings, the page and its logic script
(the logic cases run under `node`: one SKIP line without it, a FAIL under SPEC_VIEW_REQUIRE_NODE=1)."""
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit/scripts"))
import spec_format as sf  # noqa: E402
import spec_lint  # noqa: E402
import specter_style  # noqa: E402

TMP = Path(tempfile.mkdtemp())
PAT = r"REQ-[A-Z0-9]+-[0-9]+"
FROZEN = (ROOT / "tests/spec_view/decisions.md").read_text()
failed = 0
NODE = shutil.which("node")
REQUIRE_NODE = os.environ.get("SPEC_VIEW_REQUIRE_NODE") == "1"
skipped = 0


def case(fn):
    global failed
    try:
        fn()
        print("ok " + fn.__name__)
    except Exception as e:  # a failed assert or a crash is one FAIL line
        failed += 1
        print("FAIL %s: %s" % (fn.__name__, e or traceback.format_exc().splitlines()[-1]))
    return fn


def entry_text(body, heading="### Q1 Which way?"):
    return "## Decisions\n\n" + heading + "\n" + body


def lint(design="", state="Proposed", req_rows="| [REQ-T-01] | plain text. | test |", tasks="- [ ] 1 do it [REQ-T-01]\n"):
    d = TMP / ("f%d" % len(list(TMP.iterdir())))
    d.mkdir()
    (d / "requirements.md").write_text("# T\n\nStatus: %s\n\n| ID | R | V |\n|---|---|---|\n%s\n" % (state, req_rows))
    (d / "design.md").write_text("# D [REQ-T-01]\n\n## Trade-offs\n\n" + design)
    (d / "tasks.md").write_text(tasks)
    return spec_lint.lint_feature(d, spec_lint.load_config(TMP), None)


def fails_of(design, **kw):
    return [f for f in lint(design, **kw)[0] if f.startswith("decision ")]


def warns_of(**kw):
    return [w for w in lint(**kw)[1] if "lead" in w]


GOOD = "- a: One — gain\n- b: Two — gain\n"


# --- REQ-V230-01: summaries -------------------------------------------------------------------------------------------
@case
def should_take_bold_lead_when_text_opens_with_one():
    assert sf.lead("**Summaries live here.** and more") == "Summaries live here"
    assert sf.lead("no lead **bold later**") is None
    assert sf.lead("  **not at start** after spaces") is None


@case
def should_define_req_by_first_id_in_table_heading_and_list():
    text = ("| [REQ-A-01] | **Table lead.** body | check |\n### [REQ-A-02] **Heading lead.** body\n"
            "- [REQ-A-03] List item body. More.\n| [REQ-A-04] | cites [REQ-A-01] and [REQ-A-03] | x |\nProse about [REQ-A-02].\n")
    t = sf.req_texts(text, PAT)
    assert list(t) == ["REQ-A-01", "REQ-A-02", "REQ-A-03", "REQ-A-04"], list(t)
    assert t["REQ-A-01"] == "**Table lead.** body", t["REQ-A-01"]
    assert t["REQ-A-02"] == "**Heading lead.** body", t["REQ-A-02"]
    assert t["REQ-A-03"] == "List item body. More.", t["REQ-A-03"]
    assert sf.summary(t["REQ-A-01"], 80) == "Table lead"
    assert sf.summary(t["REQ-A-03"], 80) == "List item body"  # first sentence


@case
def should_take_first_definition_when_id_is_cited_later():
    t = sf.req_texts("| [REQ-A-01] | first | x |\n| [REQ-A-02] | see [REQ-A-01] | x |\n- [REQ-A-01] second\n", PAT)
    assert t["REQ-A-01"] == "first", t["REQ-A-01"]


@case
def should_take_the_defining_row_when_an_earlier_row_cites_the_id():
    text = "| [REQ-A-01] | needs [REQ-A-02] to hold | x |\n| [REQ-A-02] | the real text | y |\n"
    d = sf.req_defs(text, PAT)
    assert d["REQ-A-02"] == (1, "the real text") and d["REQ-A-01"][0] == 0, d
    assert list(d) == ["REQ-A-01", "REQ-A-02"]
    only = sf.req_defs("Prose [REQ-A-03] cites it.\n", PAT)  # never defined in a row or heading: the first mention
    assert only["REQ-A-03"][0] == 0


@case
def should_show_cells_it_has_when_row_is_short():
    assert sf.req_texts("| [REQ-A-01] |\n", PAT) == {"REQ-A-01": ""}


@case
def should_cut_with_ellipsis_and_strip_marks():
    s = sf.summary("`code` and **bold** " + "x" * 200, 80)
    assert len(s) == 80 and s.endswith("…") and "`" not in s and "*" not in s, s
    assert sf.summary("**" + "y" * 90 + ".**", 80).endswith("…")  # an over-long lead is cut the same way
    assert sf.summary("short one", 48) == "short one"


@case
def should_read_task_text_up_to_after_or_dash():
    text = ("- [ ] 1 **Lead here.** rest — more\n  - [x] 2 Do the thing · after: 1 — and more\n"
            "- [ ] 3 Plain text — tail\n- [ ] 11.1 no number\n- [ ] 4 " + "z" * 90 + "\n")
    t = dict(sf.task_texts(text))
    assert list(t) == [1, 2, 3, 4], list(t)
    assert sf.summary(t[1], 48) == "Lead here"
    assert sf.summary(t[2], 48, task=True) == "Do the thing", sf.summary(t[2], 48, task=True)
    assert sf.summary(t[3], 48, task=True) == "Plain text"
    assert len(sf.summary(t[4], 48, task=True)) == 48


# --- REQ-V230-02: the decisions block ---------------------------------------------------------------------------------
@case
def should_parse_frozen_block_ids_and_keys():
    got = [(e["id"], [o[0] for o in e["options"]]) for e in sf.decisions(FROZEN)]
    want = [("Q1", "ab"), ("Q2", "ab"), ("Q3", "abc"), ("Q4", "abc"), ("Q5", "ab"), ("Q6", "abc"), ("Q7", "abc"), ("Q8", "abc")]
    assert got == [(i, list(k)) for i, k in want], got


@case
def should_parse_option_context_and_recorded_lines():
    e = sf.decisions(entry_text("Some context.\n" + GOOD + "- recommended: b\n- decided: b 2026-12-10 maintainer (#513)\n"
                                "- reverses: Q0\n- discussion: one\n- discussion: two\n"))[0]
    assert e["id"] == "Q1" and e["question"] == "Which way?" and e["context"] == "Some context."
    assert e["options"] == [("a", "One", "gain"), ("b", "Two", "gain")], e["options"]
    assert e["recommended"] == ["b"] and e["reverses"] == ["Q0"] and e["discussion"] == ["one", "two"]
    assert sf.decided(e) == ("b", "2026-12-10", "maintainer (#513)"), sf.decided(e)


@case
def should_skip_fenced_example_and_other_sections():
    fenced = "## Decisions\n\n```\n### Q1 In a fence\n" + GOOD + "```\n"
    other = "## Notes\n\n### Q1 Elsewhere\n" + GOOD + "\n## Decisions\n\n### Q2 Here\n" + GOOD + "\n## After\n\n### Q3 Past\n" + GOOD
    assert sf.decisions(fenced) == []
    assert [e["id"] for e in sf.decisions(other)] == ["Q2"]


@case
def should_ignore_heading_with_prose_and_free_form_sections():
    prose = entry_text("We chose Kafka because of ordering.\n", "### D1 Use Kafka")
    answered = "## Decisions\n\n### Open questions, answered 2026-11-29\n- a: not an id — heading\n"
    table = "## Decisions\n\n| # | Decision | Why |\n|---|---|---|\n| 1 | Use X | fast |\n"
    for text in (prose, answered, table):
        assert sf.decisions(text) == [], text
    assert sf.decisions(entry_text(GOOD, "### lowercase1 not an id")) == []
    assert sf.decisions(entry_text(GOOD, "### Q1"))[0]["question"] == ""
    v090 = next((ROOT / ".specs/features").glob("v090*/design.md"), None)
    assert v090 is None or sf.decisions(v090.read_text()) == [], "v090 parses to an entry"


# --- REQ-V230-03: lint findings ---------------------------------------------------------------------------------------
@case
def should_fail_fewer_than_two_options():
    assert fails_of(entry_text("- a: One — gain\n")) == ["decision Q1: fewer than two options"]


@case
def should_fail_repeated_option_key():
    assert any("repeated option key a" in f for f in fails_of(entry_text(GOOD + "- a: Again — dup\n")))


@case
def should_fail_option_without_trade_off():
    assert any("option b has no ' — <trade-off>'" in f for f in fails_of(entry_text("- a: One — gain\n- b: Two\n")))


@case
def should_fail_recommended_or_decided_naming_no_option():
    assert any("recommended: z names no option" in f for f in fails_of(entry_text(GOOD + "- recommended: z\n")))
    assert any("decided: z names no option" in f for f in fails_of(entry_text(GOOD + "- decided: z 2026-12-10 me\n")))


@case
def should_fail_decided_without_date_or_who():
    for bad in ("a", "a 2026-12-10", "a tomorrow me", "a 2026-13-45 me"):
        assert any("decided: needs" in f for f in fails_of(entry_text(GOOD + "- decided: %s\n" % bad))), bad


@case
def should_fail_reverses_own_id():
    assert any("reverses itself" in f for f in fails_of(entry_text(GOOD + "- reverses: Q1\n")))


@case
def should_fail_id_used_twice():
    assert any("id used twice" in f for f in fails_of(entry_text(GOOD) + "\n### Q1 Again\n" + GOOD))


@case
def should_fail_repeated_recorded_line():
    for line in ("recommended: a", "decided: a 2026-12-10 me", "reverses: Q0"):
        assert any("repeated" in f for f in fails_of(entry_text(GOOD + "- %s\n- %s\n" % (line, line)))), line


@case
def should_not_fail_valid_entries_prose_headings_or_open_discussion():
    ok = GOOD + "- recommended: a\n- decided: b 2026-12-10 maintainer (#513)\n- reverses: Q0\n- discussion: answered\n"
    assert fails_of(entry_text(ok)) == []
    assert fails_of(entry_text(GOOD + "- discussion: only a thread\n")) == []
    assert fails_of(entry_text("Prose only.\n", "### D1 Use Kafka")) == []
    assert fails_of(FROZEN) == [], fails_of(FROZEN)


@case
def should_fail_in_any_status_but_warn_leads_only_when_proposed():
    bad = entry_text("- a: One — gain\n")
    for state in ("Proposed", "Done", "In progress"):
        assert fails_of(bad, state=state) == ["decision Q1: fewer than two options"], state
    assert len(warns_of(state="Proposed")) == 2  # one REQ, one task
    for state in ("Done", "In progress", "Dropped"):
        assert warns_of(state=state) == [], state


@case
def should_warn_missing_and_overlong_leads():
    w = warns_of()
    assert "1 REQ(s) without a lead, e.g. REQ-T-01" in w and "1 task(s) without a lead, e.g. 1" in w, w
    ok = warns_of(req_rows="| [REQ-T-01] | **Lead.** text | t |", tasks="- [ ] 1 **Lead.** x [REQ-T-01]\n")
    assert ok == [], ok
    long = warns_of(req_rows="| [REQ-T-01] | **%s.** t | t |" % ("r" * 81), tasks="- [ ] 7 **%s.** [REQ-T-01]\n" % ("t" * 49))
    assert long == ["lead over 80 (48) characters: REQ-T-01, 7"], long
    edge = warns_of(req_rows="| [REQ-T-01] | **%s.** t | t |" % ("r" * 80), tasks="- [ ] 7 **%s.** [REQ-T-01]\n" % ("t" * 48))
    assert edge == [], edge


@case
def should_never_fail_a_missing_lead():
    assert [f for f in lint()[0] if "lead" in f] == []


# --- REQ-V230-04..09, 11, 13, 15: the page ---------------------------------------------------------------------------
SCRIPT = ROOT / "kit/scripts/spec_view.py"
THEME_JS = specter_style.THEME_JS
HOSTILE = '<script>alert(1)</script></script><!-- " onload="x()'
REQ_TABLE = "| ID | R | V |\n|---|---|---|\n| [REQ-T-01] | **Table lead.** body text | the acceptance |\n"


def view():  # by path: tests/spec_view/ (the frozen fixtures) would win a plain import as a namespace package
    if "spec_view_mod" not in sys.modules:
        import importlib.util
        spec = importlib.util.spec_from_file_location("spec_view_mod", SCRIPT)
        sys.modules["spec_view_mod"] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules["spec_view_mod"])
    return sys.modules["spec_view_mod"]


def mk(name, req=None, design=None, tasks=None, files=None, specs=None):
    specs = specs or (TMP / ("s%d" % len(list(TMP.iterdir()))) / ".specs")
    d = specs / "features" / name
    d.mkdir(parents=True)
    for fname, text in (("requirements.md", req), ("design.md", design), ("tasks.md", tasks)):
        if text is not None:
            (d / fname).write_text(text)
    for fname, data in (files or {}).items():
        (d / fname).write_bytes(data)
    return specs


def page(name="feat", req=None, design="", tasks="- [x] 1 **Done.** one [REQ-T-01]\n- [ ] 2 two [REQ-T-01]\n", files=None):
    head = "# Feat title — Requirements\n\nStatus: In progress\n\n## User story\n\nAs a maintainer I want X.\nSecond line.\n\nMore.\n\n## Requirements\n\n"
    return view().render(mk(name, head + (req or REQ_TABLE), design, tasks, files), name)


def cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))


def scripts_of(html):
    """The page's own scripts, the theme picker (#829) left out: it is specter_style's, the same on every page."""
    return [s for s in re.findall(r"<script[^>]*>(.*?)</script>", html, re.S) if s != THEME_JS]


@case
def should_write_byte_identical_pages_and_call_no_process_or_browser():
    specs = mk("feat", "# T\n\nStatus: Proposed\n\n" + REQ_TABLE, "# D\n\n## Decisions\n\n### Q1 Which?\n" + GOOD, "- [ ] 1 x [REQ-T-01]\n")
    a = cli("--specs", str(specs), "feat", "--out", str(TMP / "a.html"))
    b = cli("--specs", str(specs), "feat", "--out", str(TMP / "b.html"))
    assert a.returncode == 0 and b.returncode == 0, a.stderr
    assert a.stdout.strip() == str(TMP / "a.html") and (TMP / "a.html").read_bytes() == (TMP / "b.html").read_bytes()
    src = SCRIPT.read_text()
    assert "subprocess" not in src and "webbrowser" not in src and "datetime" not in src and "import time" not in src


@case
def should_exit_2_on_bad_feature_symlinked_out_unknown_or_all_without_out_dir():
    specs = mk("feat", "# T\n\nStatus: Proposed\n\n" + REQ_TABLE)
    assert cli("--specs", str(specs), "../x").returncode == 2
    assert cli("--specs", str(specs), "nope").returncode == 2
    target = TMP / "victim.txt"
    target.write_text("keep")
    (TMP / "link.html").symlink_to(target)
    r = cli("--specs", str(specs), "feat", "--out", str(TMP / "link.html"))
    assert r.returncode == 2 and target.read_text() == "keep", r.stderr
    assert cli("--specs", str(specs), "--all").returncode == 2
    assert cli("--specs", str(specs)).returncode == 2


@case
def should_name_a_feature_that_raises_write_the_rest_and_exit_1():
    specs = mk("good", "# G\n\nStatus: Proposed\n\n" + REQ_TABLE)
    mk("bad", "# B\n\nStatus: Proposed\n\n" + REQ_TABLE, specs=specs)
    (specs / "features/bad/design.md").write_bytes(b"\xff\xfe broken")
    out = TMP / "all"
    r = cli("--specs", str(specs), "--all", "--out-dir", str(out))
    assert r.returncode == 1 and "bad" in r.stderr, (r.returncode, r.stderr)
    assert (out / "good.html").exists() and not (out / "bad.html").exists()


@case
def should_show_header_title_lead_status_and_progress():
    h = page()
    assert "<h1>Feat title</h1>" in h and "As a maintainer I want X. Second line." in h and "More." not in h.split("<h2>")[0]
    assert "In progress" in h and "1 of 2 tasks done" in h
    stars = re.search(r'<span class="stars">(.*?)</span>', h, re.S).group(1).split("</svg>")[:-1]
    assert [("fill=\"var(--done)\"" in s) for s in stars] == [True, False], stars  # one done star, one todo: matches "1 of 2"
    bare = view().render(mk("old", "# Old — Requirements\n\nStatus: Done\n\n- [REQ-T-01] old text\n"), "old")
    assert "0 of 0 tasks done" in bare and 'class="lead"' not in bare


@case
def should_let_the_progress_stars_wrap_when_a_feature_has_many_tasks():
    h = page(tasks="".join("- [ ] %d t [REQ-T-01]\n" % i for i in range(1, 45)))
    rule = re.search(r"\.stars\{([^}]*)\}", h).group(1)
    assert h.count("<svg width=\"22\"") >= 44 and "flex-wrap:wrap" in rule and "max-width:100%" in rule, rule  # 44 x 24 px overflows a 390 px phone


@case
def should_draw_as_many_stars_as_the_progress_line_counts_even_when_the_graph_skips_tasks():
    h = page(tasks="- [x] 1 **Done.** one [REQ-T-01]\n- [x] unnumbered done\n- [ ] unnumbered open\n")
    stars = re.search(r'<span class="stars">(.*?)</span>', h, re.S).group(1).split("</svg>")[:-1]
    assert "2 of 3 tasks done" in h and [("fill=\"var(--done)\"" in s) for s in stars] == [True, True, False], stars


@case
def should_render_each_req_in_a_details_whatever_its_form():
    h = page(req=REQ_TABLE + "\n### [REQ-T-02] **Heading lead.** heading body\nmore heading lines\n\n- [REQ-T-03] List body. Next.\n  - wrapped\n")
    assert h.count("<details") == 3
    assert "Table lead" in h and "the acceptance" in h and "<b>Table lead.</b> body text" in h
    assert "Heading lead" in h and "more heading lines" in h and "List body" in h


@case
def should_embed_picture_only_as_img_data_uri_and_skip_symlinks():
    svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
    h = page(files={"what-changes.svg": svg})
    assert "<h2>What changes</h2>" in h and 'src="data:image/svg+xml;base64,' in h and "alert(1)" not in h
    assert len(scripts_of(h)) == 2 and 'alt="What changes: Feat title"' in h
    assert "data:image/png;base64," in page(name="p", files={"what-changes.png": b"\x89PNG"})
    assert "What changes" not in page(name="n")
    secret = TMP / "secret.svg"
    secret.write_bytes(b"SECRETDATA")
    specs = mk("s", "# S\n\nStatus: Proposed\n\n" + REQ_TABLE)
    (specs / "features/s/what-changes.svg").symlink_to(secret)
    h = view().render(specs, "s")
    assert base64.b64encode(b"SECRETDATA").decode() not in h and "skipped" in h and 'src="data:' not in h


DESIGN = ("## Decisions\n\n### Q1 Open one?\nSome context.\n" + GOOD + "- recommended: a\n- discussion: thread one\n\n"
          "### Q2 Decided one?\n" + GOOD + "- decided: a 2026-12-10 maintainer (#513)\n\n### Q3 Reversal?\n" + GOOD +
          "- decided: b 2026-12-11 maintainer\n- reverses: Q2\n")


@case
def should_render_cards_tags_flag_link_and_open_first():
    h = page(design=DESIGN)
    assert h.index('id="q-Q1"') < h.index('id="q-Q2"') < h.index('id="q-Q3"')
    assert "recommended" in h and "decided 2026-12-10 by maintainer (#513)" in h and 'href="#q-Q2"' in h and "reverses" in h
    assert 'class="opt' in h and 'data-key="a"' in h and "Some context." in h and '<ol class="thread"><li>thread one</li></ol>' in h


@case
def should_render_superseded_entry_greyed_without_controls():
    h = page(design=DESIGN)
    q2 = h[h.index('id="q-Q2"'):h.index('id="q-Q3"')]
    assert "superseded by" in q2 and 'href="#q-Q3"' in q2 and "decided 2026-12-10" in q2
    assert "<button" not in q2 and "<textarea" not in q2
    assert '"superseded": true' in h and '"id": "Q2"' in h


@case
def should_still_show_every_card_without_the_scripts():
    h = re.sub(r"<script.*?</script>", "", page(design=DESIGN), flags=re.S)
    assert h.count("<script") == 0 and "<b>a</b> One" in h and "<b>b</b> Two" in h and "gain" in h


@case
def should_render_a_recorded_decision_as_decided_and_preselect_it_in_data():
    h = page(design="## Decisions\n\n### Q1 Which?\n" + GOOD + "- decided: b 2026-12-10 maintainer (#513)\n")
    assert 'data-status="decided"' in h and "decided 2026-12-10 by maintainer (#513)" in h
    assert '"decided": "b"' in h


@case
def should_note_free_form_decisions_and_old_features():
    h = page(design="## Decisions\n\n| # | Decision |\n|---|---|\n| 1 | Use X |\n")
    assert "free-form Decisions section" in h and 'class="opt' not in h
    assert "<h2>Decisions</h2>" not in page(design="# D\n\nnothing\n")
    assert "REQ-T-01" in view().render(mk("old2", "# O\n\n### [REQ-T-01] heading req\n"), "old2")


@case
def should_escape_hostile_text_everywhere_and_keep_two_hashed_scripts():
    H = HOSTILE
    design = "## Decisions\n\n### Q1 %s\n%s\n- a: %s — %s\n- b: Two — gain\n- recommended: a\n- discussion: %s http://evil.example/x\n" % (H, H, H, H, H)
    h = page(req="| [REQ-T-01] | %s | %s |\n" % (H, H), design=design)
    for raw in ("<script>alert(1)", "<!-- ", 'onload="x()'):
        assert raw not in h, raw
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in h and "&quot; onload=&quot;x()" in h
    assert '<a href="http://evil' not in h and "http://evil.example/x" in h
    scripts = scripts_of(h) + [THEME_JS]
    assert len(scripts) == 3 and h.count("<script") == 3
    csp = re.search(r'Content-Security-Policy" content="([^"]*)"', h).group(1)
    for sc in scripts:
        assert "'sha256-%s'" % base64.b64encode(hashlib.sha256(sc.encode()).digest()).decode() in csp
    assert "default-src 'none'" in csp and "img-src data:" in csp and "unsafe-inline" in csp and "script-src 'sha256" in csp
    titled = view().render(mk("t", "# %s — Requirements\n\nStatus: Proposed\n\n%s" % (H, REQ_TABLE)), "t")
    assert "<script>alert" not in titled and "&lt;script&gt;" in titled.split("</title>")[0]


@case
def should_write_json_with_every_lt_escaped_and_parse_back_equal():
    d = {"s": HOSTILE, "k": ["</script>", "<!--"]}
    out = view().dump(d)
    assert "<" not in out and json.loads(out) == d
    data = json.loads(re.search(r"const DATA = (.*?);\n", scripts_of(page(design=DESIGN))[1]).group(1))
    assert data["feature"] == "feat" and [e["id"] for e in data["entries"]] == ["Q1", "Q2", "Q3"]
    assert data["entries"][1] == {"id": "Q2", "keys": ["a", "b"], "decided": "a", "superseded": True}


@case
def should_carry_every_remembered_pick_hook():
    h = page(design=DESIGN)
    for hook in ("pick-badge", "✓ your pick", "✓ Picked", "'Undo'", "aria-pressed", 'class="live"', 'class="changed"', "your pick: ", "no pick",
                 'class="thread"', 'class="note"', 'data-id="Q1"', "Reset to recorded", "specter-view:", "Copied", "Selected: press Cmd/Ctrl+C",
                 "navigator.clipboard", "localStorage", "location.pathname", "opacity"):
        assert hook in h, hook
    assert "innerHTML" not in h


def render_every_feature(*specs_dirs):
    for specs in specs_dirs:
        for d in sorted(d for d in (specs / "features").iterdir() if d.is_dir()):  # folders only, as G4's --all render
            assert "<h1>" in view().render(specs, d.name), d


@case
def should_render_every_real_feature_of_this_repo_and_acme_shop():
    render_every_feature(ROOT / ".specs", ROOT / "examples/acme-shop/.specs")


@case
def should_skip_a_loose_file_in_features_as_the_g4_render_does():
    specs = TMP / "loose" / ".specs"
    shutil.copytree(ROOT / "examples/acme-shop/.specs", specs)
    (specs / "features/README.md").write_text("# not a feature\n")
    render_every_feature(specs)


def node_run(body):
    logic = scripts_of(page(design=DESIGN))[0]
    f = TMP / ("h%d.js" % len(list(TMP.glob("h*.js"))))
    f.write_text(logic + "\nprocess.stdout.write(JSON.stringify((function(){\n" + body + "\n})()));\n")
    r = subprocess.run([NODE, str(f)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def ncase(fn):
    global skipped
    if NODE:
        return case(fn)
    if REQUIRE_NODE:
        return case(lambda: (_ for _ in ()).throw(AssertionError("node missing")))
    skipped += 1
    return fn


ENT = ('const E=[{id:"Q1",keys:["a","b"],decided:"",superseded:false},{id:"Q2",keys:["a","b","c"],decided:"b",superseded:false},'
       '{id:"Q3",keys:["a","b"],decided:"a",superseded:true}];')


@ncase
def node_copy_text_builds_the_line_and_note_lines():
    r = node_run(ENT + '''const S=(o)=>Object.assign({sel:{},dis:[],notes:{}},o);const out={};
    out.none=copyText("f",E,S({}));
    out.note=copyText("f",E,S({notes:{Q1:"why\\r\\nnot\\u2028so\\u2029"}}));
    out.pick=copyText("f",E,S({sel:{Q1:"a",Q2:"b"}}));
    out.changed=copyText("f",E,S({sel:{Q1:"b",Q2:"c"}}));
    out.nonee=copyText("f",E,S({sel:{Q1:"a"},dis:["Q1a","Q1b"]}));
    out.sup=copyText("f",E,S({sel:{Q3:"b"},notes:{Q3:"x"}}));
    return out;''')
    assert r["none"] == "decisions f: (nothing picked)", r
    assert r["note"] == "decisions f: (nothing picked)\nQ1: why  not so", r  # each separator is one space
    assert r["pick"] == "decisions f: Q1 a", r
    assert r["changed"] == "decisions f: Q1 b, Q2 c", r
    assert r["nonee"] == "decisions f: Q1 none", r
    assert r["sup"] == "decisions f: (nothing picked)", r


@ncase
def node_recorded_clean_and_storage_key():
    r = node_run(ENT + '''return {rec:recorded(E),k1:storageKey("f","/a/x.html"),k2:storageKey("f","/b/x.html"),
      c:clean("  a\\nb\\r\\nc\\u2028d\\u2029e  "),long:clean("x".repeat(3000)).length,nul:clean(null)};''')
    assert r["rec"] == {"sel": {"Q2": "b"}, "dis": [], "notes": {}}, r
    assert r["k1"] == "specter-view:/a/x.html:f" and r["k2"] != r["k1"]
    assert r["c"] == "a b  c d e" and r["long"] == 2000 and r["nul"] == "", r


@ncase
def node_restore_resets_changed_entries_and_drops_bad_shapes():
    r = node_run(ENT + '''const good=(o)=>JSON.stringify(Object.assign({decided:{Q1:"",Q2:"b",Q3:"a"},sel:{},dis:[],notes:{}},o));const out={};
    out.ok=restore(good({sel:{Q1:"a",Q2:"c"},dis:["Q1b"],notes:{Q1:"hi\\nthere"}}),E);
    out.reset=restore(good({decided:{Q1:"",Q2:"a",Q3:"a"},sel:{Q1:"a",Q2:"c"},dis:["Q2a"],notes:{Q2:"n"}}),E);
    out.unknown=restore(good({sel:{Q1:"z",Q9:"a"},dis:["Q9a","Q1z"],notes:{Q9:"n"}}),E);
    out.sup=restore(good({sel:{Q3:"b"},notes:{Q3:"n"}}),E);
    out.hostile=restore(good({sel:{Q1:"<img onerror=x>"},notes:{Q1:"<img src=x onerror=alert(1)>",Q2:5},dis:["<b>",7]}),E);
    out.shape=restore(JSON.stringify({decided:{},sel:[],dis:[],notes:{}}),E);
    out.shape2=restore(JSON.stringify({decided:{},sel:{},dis:{},notes:{}}),E);
    out.broken=restore("{nope",E);out.nul=restore(null,E);
    return out;''')
    rec = {"sel": {"Q2": "b"}, "dis": [], "notes": {}}
    assert r["ok"] == {"sel": {"Q1": "a", "Q2": "c"}, "dis": ["Q1b"], "notes": {"Q1": "hi there"}}, r["ok"]
    assert r["reset"] == {"sel": {"Q2": "b", "Q1": "a"}, "dis": [], "notes": {}}, r["reset"]  # only Q2 resets; Q1 keeps its pick
    assert r["unknown"] == rec, r["unknown"]
    assert r["sup"] == rec, r["sup"]
    assert r["hostile"]["sel"] == {"Q2": "b"} and r["hostile"]["dis"] == [] and r["hostile"]["notes"] == {"Q1": "<img src=x onerror=alert(1)>"}, r["hostile"]
    assert r["shape"] == rec and r["shape2"] == rec and r["broken"] == rec and r["nul"] == rec


# --- REQ-V230-08: the task graph -------------------------------------------------------------------------------------
sg = type("Lazy", (), {"__getattr__": lambda self, name: getattr(__import__("spec_graph"), name)})()  # imported when first used


def tasks_md(spec):
    """spec: {n: (ticked, after text or None)} -> tasks.md text"""
    return "".join("- [%s] %d Task %d text%s [REQ-T-01]\n" % ("x" if t else " ", n, n, " · after: " + a + " —" if a else "")
                   for n, (t, a) in spec.items())


def model(spec, extra=""):
    return sg.build(tasks_md(spec) + extra, PAT)


def pairs(m):
    return sorted((e["src"], e["dst"]) for e in m["edges"])


V200 = {1: (True, None), 2: (True, "1"), 3: (True, "1"), 4: (False, "2, 3"), 5: (False, "3"), 6: (False, "4, 5"), 7: (False, "5"),
        8: (False, "6, 7"), 9: (False, "1, 2, 3, 4, 5, 6, 7, 8")}
CHAIN = {n: (n < 3, None) for n in range(1, 6)}
LONG = {1: (True, None), 2: (True, "1"), 3: (True, "2"), 4: (False, "3"), 5: (False, "4, 6"), 6: (True, "1")}  # 6 to 5 spans 3 layers
FAN = {1: (True, None), 2: (True, "1"), 3: (False, "1"), 4: (False, "1"), 5: (False, "1"), 6: (False, "2, 3, 4, 5"), 7: (False, "1, 6")}


def crosses(seg, box):
    (x1, y1), (x2, y2) = seg
    bx, by, bw, bh = box
    if y1 == y2:
        return by < y1 < by + bh and max(x1, x2) > bx and min(x1, x2) < bx + bw
    if x1 == x2:
        return bx < x1 < bx + bw and max(y1, y2) > by and min(y1, y2) < by + bh
    raise AssertionError("diagonal segment %s" % (seg,))


@case
def should_reduce_v200_shape_to_the_expected_edges_and_layers():
    m = model(V200)
    assert pairs(m) == [(1, 2), (1, 3), (2, 4), (3, 4), (3, 5), (4, 6), (5, 6), (5, 7), (6, 8), (7, 8), (8, 9)], pairs(m)
    assert {n["n"]: n["layer"] for n in m["nodes"]} == {1: 0, 2: 1, 3: 1, 4: 2, 5: 2, 6: 3, 7: 3, 8: 4, 9: 5}
    assert m["notes"] == [] and not any(e["implicit"] for e in m["edges"])


@case
def should_drop_an_edge_reachable_through_a_chain_of_prerequisites():
    m = model({1: (False, None), 2: (False, "1"), 3: (False, "2"), 4: (False, "1, 3")})  # 1 reaches 4 only through 2 and 3
    assert pairs(m) == [(1, 2), (2, 3), (3, 4)], pairs(m)


@case
def should_read_after_none_as_no_prerequisite_and_any_other_word_as_unreadable():  # v490 task 1
    m = model({1: (False, None), 2: (False, "none"), 3: (False, None), 4: (False, "nothing")})
    state, after = ({n["n"]: n[k] for n in m["nodes"]} for k in ("state", "after"))
    assert state[1] == state[2] == "ready" and after[2] == [], (state, after)
    assert not any(e["dst"] == 2 for e in m["edges"]), pairs(m)
    assert state[3] == "waiting" and state[4] == "waiting" and after[4] is None, state
    assert any(n.startswith("task 4: unreadable after:") for n in m["notes"]) and not any(n.startswith("task 2:") for n in m["notes"])
    for word in ("nonesuch", "None", "none, 2"):  # #925 review: only the exact word, lower case and alone, names no prerequisite
        assert {n["n"]: n["state"] for n in model({1: (True, None), 2: (False, word)})["nodes"]}[2] == "waiting", word


@case
def should_chain_tasks_without_after_with_dashed_implicit_edges():
    m = model(CHAIN)
    assert pairs(m) == [(1, 2), (2, 3), (3, 4), (4, 5)] and all(e["implicit"] for e in m["edges"])


@case
def should_state_done_ready_or_waiting_from_the_ticks():
    st = {n["n"]: n["state"] for n in model(V200)["nodes"]}
    assert st[1] == st[2] == st[3] == "done" and st[4] == st[5] == "ready" and st[6] == st[9] == "waiting", st
    assert {n["n"]: n["state"] for n in model(CHAIN)["nodes"]} == {1: "done", 2: "done", 3: "ready", 4: "waiting", 5: "waiting"}


@case
def should_list_and_skip_bad_input_never_raise():
    m = model({1: (False, None), 2: (False, "9"), 3: (False, "3"), 4: (False, "soon"), 5: (False, "1")},
              "- [ ] 11.1 sub task\n- [ ] 1 repeated number\n")
    notes = " | ".join(m["notes"])
    for want in ("task 2: after: 9 names no task", "task 3: after: 3 names itself", "task 4: unreadable after:",
                 "11.1", "repeated task number 1"):
        assert want in notes, (want, m["notes"])
    st = {n["n"]: n["state"] for n in m["nodes"]}
    assert st[4] == "waiting" and 11 not in st and [e for e in pairs(m) if 4 in e] == [], (st, pairs(m))
    assert len(m["nodes"]) == 5
    cyc = model({1: (False, "2"), 2: (False, "1"), 3: (False, "2")})
    assert any("cycle" in n for n in cyc["notes"]) and len(cyc["edges"]) == 2, (cyc["notes"], pairs(cyc))


@case
def should_route_every_edge_orthogonally_without_crossing_any_node():
    for spec in (V200, CHAIN, LONG, FAN):
        m = model(spec)
        boxes = [(n["x"], n["y"], n["w"], n["h"]) for n in m["nodes"]]
        for i, a in enumerate(boxes):
            for b in boxes[i + 1:]:
                assert a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0] or a[1] + a[3] <= b[1] or b[1] + b[3] <= a[1], (a, b)
        node = {n["n"]: n for n in m["nodes"]}
        for e in m["edges"]:
            pts = e["points"]
            s, d = node[e["src"]], node[e["dst"]]
            assert pts[0] == (s["x"] + s["w"], s["y"] + s["h"] / 2) and pts[-1] == (d["x"], d["y"] + d["h"] / 2), e
            for seg in zip(pts, pts[1:]):
                assert not any(crosses(seg, b) for b in boxes), (spec, e["src"], e["dst"], seg)
    long_edge = next(e for e in model(LONG)["edges"] if (e["src"], e["dst"]) == (6, 5))
    assert len(long_edge["points"]) > 4, long_edge["points"]  # a bend point in each layer it crosses


@case
def should_lay_out_the_same_way_twice():
    assert model(V200) == model(V200)


@case
def should_draw_the_graph_legend_notes_and_tips_in_the_page():
    h = page(tasks=tasks_md(V200) + "- [ ] 11.1 sub\n")
    assert "<h2>Tasks</h2>" in h and h.count('<g class="nd ') == 9 and h.count('<g class="ed') == 11
    swatches = re.findall(r'<span class="chip c-(\w+)">', h)
    nodes = set(re.findall(r'<g class="nd (\w+)"', h))
    assert sorted(swatches) == ["done", "ready", "waiting"] and set(swatches) == nodes, (swatches, nodes)
    assert 'class="ed im"' in page(tasks=tasks_md(CHAIN))
    assert '<ul class="notes"><li>' in h and "11.1" in h and 'id="tip-4"' in h and 'tabindex="0"' in h
    assert len(scripts_of(h)) == 2 and "innerHTML" not in h
    assert "<h2>Tasks</h2>" not in page(tasks="")


@case
def should_escape_hostile_task_text_and_show_the_issue_in_the_tip():
    h = page(tasks="- [ ] 1 %s — #77 [REQ-T-01]\n" % HOSTILE)
    assert "<script>alert" not in h and "&lt;script&gt;" in h and "#77" in h and "REQ-T-01" in h
    assert len(scripts_of(h)) == 2


# --- REQ-V230-10: ADR stubs --------------------------------------------------------------------------------------------
ADR_DESIGN = ("## Decisions\n\n### Q1 Still open?\n" + GOOD + "\n### Q2 Which store?\nWe need one.\n- a: Postgres — durable\n- b: Redis — fast\n"
              "- c: Files — simple\n- recommended: a\n- decided: a 2026-12-10 maintainer (#513)\n- discussion: asked about cost, see #9\n\n"
              "### Q3 Which store, again?\n" + GOOD + "- decided: b 2026-12-11 maintainer\n- reverses: Q2\n")


@case
def should_print_one_adr_stub_per_decided_entry_in_file_order():
    specs = mk("feat", "# T\n\nStatus: Proposed\n\n" + REQ_TABLE, ADR_DESIGN)
    r = cli("--specs", str(specs), "feat", "--adr")
    assert r.returncode == 0 and r.stderr == "", r.stderr
    out = r.stdout
    assert out.count("\n# ") + out.startswith("# ") == 2 and "Q1" not in out, out
    q2, q3 = out.split("\n# feat Q3")
    assert q2.startswith("# feat Q2: Which store?\n") and "Status: Accepted 2026-12-10 by maintainer (#513)" in q2 and "Supersedes" not in q2
    at = [q2.index(h) for h in ("## Context", "## Options", "## Decision\n", "## Consequences")]
    assert at == sorted(at), at
    assert "We need one." in q2 and "- asked about cost, see #9" in q2 and "Feature: feat, design.md" in q2
    assert "- a. Postgres: durable\n- b. Redis: fast\n- c. Files: simple" in q2
    assert "## Decision\n\na. Postgres\n" in q2 and "durable\n\nNot taken: Redis, Files" in q2, q2
    assert ": Which store, again?" in q3 and "Status: Accepted 2026-12-11 by maintainer. Supersedes Q2." in q3 and "Not taken: One" in q3, q3


@case
def should_print_nothing_when_no_entry_is_decided_and_fail_on_bad_use():
    specs = mk("feat", "# T\n\nStatus: Proposed\n\n" + REQ_TABLE, "## Decisions\n\n### Q1 Open?\n" + GOOD)
    r = cli("--specs", str(specs), "feat", "--adr")
    assert r.returncode == 0 and r.stdout == "", (r.returncode, r.stdout)
    mk("old", "# T\n\nStatus: Proposed\n\n" + REQ_TABLE, specs=specs)
    assert cli("--specs", str(specs), "old", "--adr").stdout == ""
    assert cli("--specs", str(specs), "nope", "--adr").returncode == 2
    assert cli("--specs", str(specs), "feat", "--adr", "--out", str(TMP / "x.html")).returncode == 2
    assert cli("--specs", str(specs), "--all", "--adr").returncode == 2
    assert not (specs / "features/feat/report.html").exists()


# --- REQ-V230-13: a gate renders every feature's page ------------------------------------------------------------------
def repo_text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def gates_text():  # SPEC_VIEW_GATES points a mutation run at a mutated copy of tests/gates.sh
    return Path(os.environ.get("SPEC_VIEW_GATES") or ROOT / "tests/gates.sh").read_text(encoding="utf-8")


def gate_line(name):
    return next(l for l in gates_text().splitlines() if l.startswith("gate %s " % name))


@case
def should_render_every_feature_in_g2_and_g4_into_a_folder_it_removes():
    for name, specs in (("G2", "examples/acme-shop/.specs"), ("G4", " .specs")):
        line = gate_line(name)
        for want in ("spec_view.py", "--specs " + specs.strip(), "--all", '--out-dir "$d"', "mktemp -d", "trap", "rm -rf"):
            assert want in line, (name, want)
    assert "spec_view.py" not in gate_line("G1") and gate_line("G2").count("spec_view.py") == 1  # one render per gate


@case
def should_run_the_logic_cases_on_the_host_before_the_docker_gates_and_ignore_the_page():
    g = gates_text()
    docker = g[g.index('if [ "$docker" = 1 ]'):g.index('\ncd "$(dirname "$0")/.." || exit 2')]
    assert "command -v node" in docker and "tests/spec_view_test.py" in docker and "SPEC_VIEW_REQUIRE_NODE=1" in docker
    assert any("shortcut:" in l and "node" in l for l in docker.splitlines()), "the missing node in the image is a recorded shortcut"
    assert "report.html" in repo_text(".gitignore").splitlines()


@case
def should_write_one_page_per_feature_with_all_and_nothing_else():
    for specs in (ROOT / ".specs", ROOT / "examples/acme-shop/.specs"):
        out = TMP / ("all-" + specs.parent.name)
        r = cli("--specs", str(specs), "--all", "--out-dir", str(out))
        want = sorted(d.name + ".html" for d in (specs / "features").iterdir() if d.is_dir())
        assert r.returncode == 0 and sorted(p.name for p in out.iterdir()) == want, (specs, r.stderr)


def render_part(name, specs):
    """The gate's render step, taken from tests/gates.sh and made runnable: the specs path swapped for a fixture, whatever
    follows the render replaced by `true` (so a `;` where `&&` belongs lets a failed render through)."""
    cmd = re.fullmatch(r"gate %s '(.*)'" % name, gate_line(name), re.S).group(1)
    head, tail = cmd.split(">/dev/null", 1)
    head = re.sub(r"--specs \S+", "--specs " + str(specs), head, count=1)
    return head + ">/dev/null" + re.match(r"\s*(&&|;)\s*", tail).group(0) + "true"


def run_sh(script, env_extra, cwd=ROOT):
    return subprocess.run(["sh", "-c", script], cwd=cwd, capture_output=True, text=True, env=dict(os.environ, **env_extra))


@case
def should_fail_the_gate_and_clean_up_when_a_page_cannot_render_and_pass_clean_when_all_render():
    good = mk("good", "# G\n\nStatus: Proposed\n\n" + REQ_TABLE, "# D\n", "- [ ] 1 x [REQ-T-01]\n")
    bad = mk("bad", "# B\n\nStatus: Proposed\n\n" + REQ_TABLE)
    (bad / "features/bad/design.md").write_bytes(b"\xff\xfe not utf-8")
    for name, specs in (("G2", None), ("G4", None)):
        for label, fixture, want_ok in (("good", good, True), ("bad", bad, False)):
            tmpdir = TMP / ("gate-%s-%s" % (name, label))
            tmpdir.mkdir()
            fake = TMP / ("mktemp-%s-%s" % (name, label))  # BSD mktemp ignores TMPDIR: this one always makes its folder under it
            fake.mkdir()
            (fake / "mktemp").write_text('#!/bin/sh\nd="$TMPDIR/gate.$$"\nmkdir "$d" && echo "$d"\n')
            (fake / "mktemp").chmod(0o755)
            r = run_sh(render_part(name, fixture), {"TMPDIR": str(tmpdir), "PYTHONDONTWRITEBYTECODE": "1", "PATH": "%s:%s" % (fake, os.environ["PATH"])})
            assert (r.returncode == 0) == want_ok, (name, label, r.returncode, r.stderr[-300:])
            assert list(tmpdir.iterdir()) == [], (name, label, "TMPDIR not empty", list(tmpdir.iterdir()))


HOST_RUN = re.compile(r'^  if \{ \[ -z "\$only" \].*?^  fi$', re.M | re.S)


def host_run(only, python_rc, with_node=True):
    """Run the docker branch's host-run block with a fake python3 (exits python_rc, leaves a marker) and a fake node."""
    block = HOST_RUN.search(gates_text()).group(0)
    bin_dir = TMP / ("fake-%s-%s-%s" % (only or "all", python_rc, with_node))
    bin_dir.mkdir()
    marker = bin_dir / "python-ran"
    (bin_dir / "python3").write_text("#!/bin/sh\n: > %s\nexit %d\n" % (marker, python_rc))
    (bin_dir / "python3").chmod(0o755)
    if with_node:
        (bin_dir / "node").write_text("#!/bin/sh\n")
        (bin_dir / "node").chmod(0o755)
    r = subprocess.run(["/bin/sh", "-c", 'only="%s"; here=/nowhere; %s\necho fell-through' % (only, block)],
                       capture_output=True, text=True, env={"PATH": "%s:/usr/bin:/bin" % bin_dir})
    return r, marker.exists()


@case
def should_run_the_host_cases_only_for_g3_or_all_and_fail_the_gate_when_they_fail():
    r, ran = host_run("G1", 1)
    assert r.returncode == 0 and "fell-through" in r.stdout and not ran, (r, ran)  # another gate: not run, not failed
    for only in ("G3", ""):
        r, ran = host_run(only, 1)
        assert r.returncode == 1 and ran and "fell-through" not in r.stdout and "failed on the host" in r.stderr, (only, r)
        r, ran = host_run(only, 0)
        assert r.returncode == 0 and ran and "fell-through" in r.stdout, (only, r)
    r, ran = host_run("G3", 1, with_node=False)  # no node on the host: nothing to run, nothing to fail
    assert r.returncode == 0 and not ran and "fell-through" in r.stdout, (r, ran)


# --- REQ-V230-11, 12: the flow produces the page ------------------------------------------------------------------------
def doc(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


@case
def should_name_the_page_the_block_and_the_recording_rule_in_the_playbook():
    t = doc("kit/playbooks/new-feature.md")
    for want in ("spec_view.py", "decisions <feature>:", "decided:", "reverses:", "Evidence", "screenshot", "## Decisions", "bold lead"):
        assert want in t, want


@case
def should_list_the_page_among_the_planner_outputs():
    assert "spec_view.py" in doc("kit/roles/planner.md").split("## Inputs and outputs")[1].split("\n## ")[0]


@case
def should_show_the_decisions_block_and_leads_in_the_feature_templates():
    design = doc("kit/templates/feature/design.md")
    assert "## Decisions" in design and "- recommended:" in design and "- decided:" in design and "- discussion:" in design
    entries = sf.decisions(design)
    assert len(entries) == 1 and sf.findings({"design": design}, "Proposed", PAT)[0] == [], entries
    assert "**" in doc("kit/templates/feature/requirements.md").split("## Requirements")[1].split("## Behaviour")[0]
    assert "bold lead" in doc("kit/templates/feature/requirements.md") and "bold lead" in doc("kit/templates/feature/tasks.md")


@case
def should_document_the_command_and_the_decision_block_rule():
    assert "settled entries stay" in doc("kit/templates/feature/design.md")  # never "delete when nothing is open"
    assert "a new feature's design.md" in doc(".specs/steering/spec-rules.md").lower()
    assert "spec_view.py" in doc("docs/reference.md") and "--adr" in doc("docs/reference.md")
    assert "spec_view.py" in doc("CHANGELOG.md").split("## [0.13.0]")[0]
    rules = doc(".specs/steering/spec-rules.md")
    assert "keeps a Decisions table" not in rules and "decisions block" in rules


@case
def should_lint_a_fresh_copy_of_the_feature_templates_with_no_finding():
    d = TMP / "fresh" / "features" / "tst-fresh"
    d.mkdir(parents=True)
    for name in ("requirements", "design", "tasks"):
        (d / (name + ".md")).write_text(doc("kit/templates/feature/%s.md" % name).replace("<FEAT>", "TST"))
    fails, warns = spec_lint.lint_feature(d, spec_lint.load_config(TMP / "fresh"), None)
    assert fails == [] and warns == [], (fails, warns)



# --- REQ-V230-16: the page wears the one specter look --------------------------------------------------------------------
def style():
    sys.path.insert(0, str(ROOT / "kit/scripts"))
    import specter_style
    return specter_style


def stripped(h):
    """The page without its data: URIs (the font and the picture), where hex-like bytes are not colours."""
    return re.sub(r"data:[^\"')]*", "data:", h)


@case
def should_draw_the_page_with_the_kit_tokens_and_no_hex_outside_them():
    S, h = style(), page(design="## Decisions\n\n### Q1 Which way?\n" + GOOD, tasks=tasks_md(V200))
    css = S.css()
    assert css in h and 'font-family:"Hand"' in h and "prefers-color-scheme:light" in h, "tokens, Hand font, light and dark"
    hexes = {x.lower() for x in re.findall(r"#[0-9a-fA-F]{3,8}\b", stripped(h))}
    tokens = {v.lower() for t in ("dark", "light") for v in S.TOKENS[t].values()}
    assert hexes <= tokens, sorted(hexes - tokens)  # the page's own CSS and SVG name colours only as var(--token)


@case
def should_load_nothing_from_the_network_and_allow_only_the_inline_font():
    h = page(design="## Decisions\n\n### Q1 Which way?\n" + GOOD, tasks=tasks_md(V200))
    assert not re.findall(r"(?:https?:)?//[\w.-]+\.\w+", stripped(h).replace("http://www.w3.org/2000/svg", "")), "external URL"
    assert "url(" not in re.sub(r"url\((?:data:|#)[^)]*\)", "", h), "a font or image URL that is not inline"
    csp = re.search(r'Content-Security-Policy" content="([^"]*)"', h).group(1)
    assert "font-src data:" in csp and "default-src 'none'" in csp, csp


@case
def should_show_each_task_state_as_a_star_and_a_word_and_draw_edges_in_the_pen():
    h = page(tasks=tasks_md(V200))
    for state, word in (("done", "done"), ("ready", "ready"), ("waiting", "waiting")):
        g = re.search(r'<g class="nd %s".*?</text></g>' % state, h, re.S).group(0)
        assert "<circle" in g and ("· %s" % word) in g and "var(--" in g, (state, g)
    edge = re.search(r'<g class="ed[^"]*">(.*?)</g>', h, re.S).group(1)
    assert edge.count("<path") == 4 and 'stroke="var(--pen)"' in edge and 'opacity="0.75"' in edge and 'opacity="0.35"' in edge, edge  # the two-pass pen


@case
def should_put_decision_cards_on_fills_and_mark_the_pick_with_a_star():
    h = page(design="## Decisions\n\n### Q1 Which way?\n" + GOOD + "- decided: a 2026-12-10 maintainer\n")
    assert "var(--fill-done)" in h and "var(--fill-now)" in h and "var(--fill-review)" in h and "var(--fill-neutral)" in h
    assert h.count('class="opt dec"') == 1 and 'data-key="a"' in re.search(r'<div class="opt dec"[^>]*>', h).group(0)
    assert "✓ your pick" in h  # the badge text the logic script writes stays


@case
def should_give_the_kit_style_module_a_css_variable_star_and_a_chip_glyph():
    S = style()
    for state in ("done", "bad", "now", "todo", "dest"):
        assert not re.search(r"#[0-9a-fA-F]{6}", S.star(state, 10, 10, 1, css=True)), state
        assert "var(--" in S.star(state, 10, 10, 1, css=True) or state == "todo"
    assert re.search(r"#[0-9a-fA-F]{6}", S.star("done", 10, 10, 1)), "the default keeps the stand-alone dark hexes"
    c = S.chip("done", "merged")  # v240: the word is the table's, a detail follows it
    assert c.startswith('<span class="chip c-done"><svg') and c.endswith("done · merged</span>") and "var(--done)" in c
    assert "&lt;" in S.chip("done", "<b>")



@case
def should_take_a_feature_by_its_folder_path_in_lint_and_view():  # #541: an agent passes the folder new-feature.md names
    specs = mk("feat", "# T\n\nStatus: Proposed\n\n" + REQ_TABLE, "# D\n\n## Approach ([REQ-T-01])\n\n## Trade-offs\n\nOne way.\n",
               "- [ ] 1 **Do it.** x [REQ-T-01]\n")
    lint = lambda *a: subprocess.run([sys.executable, str(ROOT / "kit/scripts/spec_lint.py"), "--specs", str(specs), *a], capture_output=True,
                                     text=True, cwd=str(specs.parent), env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    for arg in ("feat", ".specs/features/feat", ".specs/features/feat/", "features/feat", str(specs / "features/feat")):
        r = lint(arg)
        assert r.returncode == 0 and "OK   feat" in r.stdout, (arg, r.stdout)
        v = subprocess.run([sys.executable, str(SCRIPT), "--specs", str(specs), arg, "--out", str(TMP / "p.html")], capture_output=True,
                           text=True, cwd=str(specs.parent), env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        assert v.returncode == 0, (arg, v.stderr)
    r = lint(".specs/domains/feat")  # a path outside features/ is no feature
    assert r.returncode == 1 and "no such feature directory" in r.stdout, r.stdout


if skipped:
    print("SKIP node missing: %d logic cases" % skipped)


print("spec_view_test: %d failed" % failed)
sys.exit(1 if failed else 0)
