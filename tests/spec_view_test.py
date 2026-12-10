"""spec_view's cases (v230 design.md, "Tests"), run by G3 section 13f. One `ok <name>` or `FAIL <name>: <why>` line per case;
exit 1 if any fails. Stdlib only. Task 1: leads, the decisions parser and the lint findings."""
import sys
import tempfile
import traceback
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "kit/scripts"))
import spec_format as sf  # noqa: E402
import spec_lint  # noqa: E402

TMP = Path(tempfile.mkdtemp())
PAT = r"REQ-[A-Z0-9]+-[0-9]+"
FROZEN = (ROOT / "tests/spec_view/decisions.md").read_text()
failed = 0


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


print("spec_view_test: %d failed" % failed)
sys.exit(1 if failed else 0)
