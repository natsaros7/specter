"""review.Review#pick_runner and #scope: the label picks the review's model (REQ-V270-06), a re-review reads the fix (REQ-V270-07),
through the real dispatch_once around review_test's stubbed agent run (o5). No task run, no git. Run: python3 review_depth_test.py"""
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from review_test import ROW, Line, report  # noqa: E402  (it puts orchestrator/ on the path)
import review  # noqa: E402
import dispatch  # noqa: E402
from halt import Halt  # noqa: E402


OPUS, SONNET, HAIKU = "claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"


def runner(model, *extra):
    return {"cmd": ["claude", "-p", "--model", model, *extra], "model": model, "report": "file", "env_pass": []}


class Depth(Line):
    """A Line whose base kit labels the range with `label` (tiers.py --json and the text form); the factory's own files are
    unchanged, so the range is the head's (#781's view: G6 o5)."""
    passlist, tasks_md = "done-1.md", "tasks.md"

    def changed(self, since):
        return []

    def __init__(self, label, inspector=SONNET, planner=OPUS, builder=HAIKU):
        super().__init__({})
        self.base, self.head, self.label = "b" * 40, "h" * 40, label
        self.cfg["runners"] = {"builder": runner(builder, "--tools", "Read,Edit,Write"), "planner": runner(planner, "--tools", "Read,Bash"),
                               "inspector": runner(inspector, "--tools", "Read,Glob,Grep")}

    def kit(self, script, *args):
        out = json.dumps({"reviewer": self.label}) if "--json" in args else f"- tier: x (reviewer: {self.label}, human: spot)"
        return SimpleNamespace(stdout=out, stderr="", returncode=0)

    def run(self, role, runner, prompt, cwd, report, timeout, journal, box=None, logbase=None):
        self.ran = runner
        return super().run(role, runner, prompt, cwd, report, timeout, journal, box, logbase)

    def depth_events(self):
        return [c.kwargs for c in self.journal.write.call_args_list if c.args == ("review_depth",)]


class DepthTest(unittest.TestCase):
    """REQ-V270-06 (Q1 c): the label picks the review's model; a deep review keeps the inspector's command and tools."""
    def halt(self, r):
        with self.assertRaises(Halt) as c:
            r.tier()
        return c.exception

    def test_should_review_on_the_planner_model_with_the_inspector_tools_when_the_label_asks_deeper_than_the_inspector(self):
        r = Depth("deep")
        r.tier()
        self.assertEqual(r.review_runner["model"], OPUS)
        self.assertEqual(r.review_runner["cmd"], ["claude", "-p", "--model", OPUS, "--tools", "Read,Glob,Grep"])  # never the planner's Bash
        self.assertEqual(r.cfg["runners"]["inspector"]["model"], SONNET)  # the config is not changed in place
        self.assertTrue(r.depth.startswith("Depth: deep, adversarial."))
        self.assertEqual(r.depth_events(), [{"tier": "deep", "model": OPUS, "via": "planner model"}])

    def test_should_review_on_the_inspector_when_its_model_reaches_the_label(self):
        for label, model, depth in (("standard", SONNET, "Depth: standard."), ("deep", OPUS, "Depth: deep, adversarial.")):
            r = Depth(label, inspector=model)
            r.tier()
            self.assertIs(r.review_runner, r.cfg["runners"]["inspector"], label)
            self.assertTrue(r.depth.startswith(depth), label)
            self.assertEqual(r.depth_events(), [{"tier": label, "model": model, "via": "inspector"}])

    def test_should_point_to_the_card_section_when_the_card_has_it_and_inline_the_list_when_it_is_older(self):
        card = (Path(review.__file__).parent.parent / "kit/roles/inspector.md").read_text()
        self.assertIn(review.ON_DEEP + "\n", card)  # the heading DEEP names is in the shipped card
        for text, depth in ((card, review.DEEP), ("# Role: Inspector\n", review.DEEP_INLINE)):
            r = Depth("deep")
            r.card = lambda role, text=text: text
            r.tier()
            self.assertEqual(r.depth, depth)

    def test_should_halt_as_a_decision_when_neither_model_reaches_the_label(self):
        h = self.halt(Depth("deep", planner=SONNET))
        self.assertEqual((h.kind, h.cause), ("decision", "environment"))
        self.assertIn("label asks for deep", h.reason)

    def test_should_halt_as_a_decision_when_the_only_deep_model_is_the_builders(self):  # the author never reviews itself
        h = self.halt(Depth("deep", builder=OPUS))
        self.assertEqual(h.kind, "decision")
        self.assertIn("runners.builder.model", h.reason)

    def test_should_swap_the_equals_form_and_halt_when_the_command_names_no_model_token(self):
        r = Depth("deep")
        r.cfg["runners"]["inspector"]["cmd"] = ["claude", f"--model={SONNET}"]
        r.tier()
        self.assertEqual(r.review_runner["cmd"], ["claude", f"--model={OPUS}"])
        for cmd in (["/bin/sh", "rv.sh", "clean"], ["sh", "-c", f"exec claude -p --model {SONNET}"]):  # an appended flag may never arrive
            r = Depth("deep")
            r.cfg["runners"]["inspector"]["cmd"] = cmd
            self.assertIn("names no --model", self.halt(r).reason, cmd)

    def test_should_halt_as_a_decision_when_the_planner_family_is_unknown(self):  # it proves no tier
        self.assertEqual(self.halt(Depth("deep", planner="claude-fable-5-5")).kind, "decision")

    def test_should_run_the_chosen_runner_and_fill_depth_and_scope_when_the_review_dispatches(self):
        mock.patch.object(dispatch, "stop_requested", lambda: False).start()
        self.addCleanup(mock.patch.stopall)
        r = Depth("deep")
        r.script = {"review-0": report()}
        mock.patch.object(dispatch, "run_role", r.run).start()
        r.tier()
        r.dispatch("inspector", "inspector", "review-0", None, runner=r.review_runner, depth=r.depth, scope="SCOPE LINE")
        self.assertIs(r.ran, r.review_runner)
        self.assertEqual(r.review_model, OPUS)  # the Review block's claim comes from what ran
        r.script["review-1"] = report()
        r.dispatch("inspector", "inspector", "review-1", None, depth=r.depth, scope="")
        self.assertEqual((r.ran, r.review_model), (r.cfg["runners"]["inspector"], SONNET))
        prompt = (r.reports / "review-0.prompt.md").read_text()
        self.assertIn("Depth: deep, adversarial.", prompt)
        self.assertIn("SCOPE LINE", prompt)
        self.assertNotIn("{depth}", prompt)
        self.assertNotIn("{scope}", prompt)



POM = """<?xml version="1.0"?>
<project>
  <parent>
    <groupId>org.x</groupId>
    <version>1.0</version>
  </parent>
  <version>0.1.0</version>
  <properties>
    <redis.version>3.0</redis.version>
  </properties>
  <!-- <dependency> in a comment
  -->
  <dependencyManagement>
    <dependencies>
      <dependency>
        <groupId>org.bom</groupId>
        <version>2.0</version>
        <scope>import</scope>
      </dependency>
    </dependencies>
  </dependencyManagement>
  <dependencies>
    <dependency>
      <groupId>org.a</groupId>
      <version>1.2.3</version>
      <scope>test</scope>
    </dependency>
  </dependencies>
  <build>
    <plugins>
      <plugin>
        <groupId>org.p</groupId>
        <version>9.0</version>
        <dependencies>
          <dependency>
            <groupId>org.pd</groupId>
            <version>4.0</version>
          </dependency>
        </dependencies>
      </plugin>
    </plugins>
  </build>
</project>
"""


def pom(*edits):
    text = POM
    for old, new in edits:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    return text


class VersionOnlyTest(unittest.TestCase):
    """#656 P1: a pom.xml diff that changes nothing but the <version> of a dependency that was already there."""
    def test_should_accept_a_version_bump_of_an_existing_dependency(self):
        self.assertTrue(review.version_only(POM, pom(("<version>1.2.3</version>", "<version>1.2.4</version>"))))
        self.assertTrue(review.version_only(POM, pom(("<version>2.0</version>", "<version>2.1</version>"),
                                                     ("<version>1.2.3</version>", "<version>${a.version}</version>"))))

    def test_should_refuse_every_other_change(self):
        cases = {"plugin": ("<version>9.0</version>", "<version>9.1</version>"),
                 "plugin dependency": ("<version>4.0</version>", "<version>4.1</version>"),
                 "parent": ("<version>1.0</version>", "<version>1.1</version>"),
                 "project": ("<version>0.1.0</version>", "<version>0.2.0</version>"),
                 "property": ("<redis.version>3.0</redis.version>", "<redis.version>3.1</redis.version>"),
                 "scope": ("<scope>test</scope>", "<scope>compile</scope>"),
                 "new dependency": ("  </dependencies>\n  <build>", "    <dependency>\n      <groupId>org.n</groupId>\n"
                                    "      <version>1</version>\n    </dependency>\n  </dependencies>\n  <build>"),
                 "repository": ("  <build>", "  <repositories><repository><url>http://x</url></repository></repositories>\n  <build>"),
                 "comment": ("<!-- <dependency> in a comment", "<!-- <dependency> in a changed comment"),
                 "another element": ("<version>1.2.3</version>", "<optional>true</optional>")}
        for name, edit in cases.items():
            self.assertFalse(review.version_only(POM, pom(edit)), name)
        bump = ("<version>1.2.3</version>", "<version>1.2.4</version>")
        self.assertFalse(review.version_only(POM, pom(bump, cases["scope"])), "a bump plus a scope change")
        self.assertFalse(review.version_only(POM, POM), "no change")
        hidden = "<project>\n  <!-- <dependency> -->\n  <version>0.1.0</version>\n</project>\n"
        self.assertFalse(review.version_only(hidden, hidden.replace("0.1.0", "0.2.0")), "a tag inside a comment opens nothing")
        self.assertFalse(review.version_only(None, POM), "a new pom")
        self.assertFalse(review.version_only(POM, None), "a deleted pom")


class Bump(Depth):
    """A Depth whose head bumps svc/pom.xml; `rest` is the label tiers.py gives the change without it (None: nothing else changed)."""
    def __init__(self, new, rest=None, others=()):
        super().__init__("deep", inspector=OPUS)
        self.files, self.new, self.rest, self.ranges = ["svc/pom.xml", *others], new, rest, []

    def changed(self, since):
        return list(self.files)

    def blob(self, rev, path):
        return POM if rev == self.base else self.new

    def tier_view(self, own):
        self.left_out = own
        return "v" * 40

    def kit(self, script, *args):
        self.ranges.append(args[args.index("--range") + 1])
        rest = "--range" in args and args[args.index("--range") + 1].endswith("v" * 40)
        label = self.rest if rest else self.label
        return SimpleNamespace(stdout=json.dumps({"reviewer": label}) if "--json" in args else f"- tier: x (reviewer: {label})",
                               stderr="", returncode=0)


class BumpTest(unittest.TestCase):
    BUMPED = pom(("<version>1.2.3</version>", "<version>1.2.4</version>"))

    def test_should_review_at_standard_depth_when_only_version_bumps_made_the_label_deep(self):
        for others, rest in (((), None), (("svc/App.java",), "standard"), (("README.md",), "light")):
            r = Bump(self.BUMPED, rest, others)
            r.tier()
            self.assertTrue(r.depth.startswith("Depth: standard."), others)
            self.assertEqual(r.depth_events(), [{"tier": "standard", "model": OPUS, "via": "inspector"}], others)
            self.assertIn("- review depth: standard (svc/pom.xml changes only dependency versions", r.tier_text)
            self.assertIn("(reviewer: deep)", r.tier_text)  # the label and its Human column stay as tiers.py gave them

    def test_should_stay_deep_when_anything_else_asks_for_deep(self):
        r = Bump(self.BUMPED, "deep", ("svc/adapter/Web.java",))
        r.tier()
        self.assertTrue(r.depth.startswith("Depth: deep"))
        self.assertNotIn("review depth", r.tier_text)

    def test_should_stay_deep_without_a_second_rating_when_the_pom_change_is_more_than_a_version(self):
        r = Bump(pom(("<scope>test</scope>", "<scope>compile</scope>")), "standard")
        r.tier()
        self.assertTrue(r.depth.startswith("Depth: deep"))
        self.assertEqual(len(r.ranges), 2)  # the --json and the text rating of the whole change only

class Scope(Line):
    def __init__(self):
        super().__init__({})
        self.inputs, self.head, self.diffs = self.runs.parent / "inputs", "h" * 40, []
        self.inputs.mkdir()

    def git(self, *args):
        self.diffs.append(args)
        return "diff --git a/edited.txt b/edited.txt\n+fixed\n"


class ScopeTest(unittest.TestCase):
    """REQ-V270-07 (Q2 b): a re-review reads the fix since the last review, with its blockers quoted; advisories once."""
    def test_should_review_the_whole_patch_when_no_review_left_blockers_in_this_run(self):
        r = Scope()
        self.assertIn("first review", r.scope())
        self.assertEqual((r.diffs, list(r.inputs.iterdir())), ([], []))
        r.reviewed = "a" * 40  # a round reached by a red gate after a clean review cannot happen; no blockers, no scope
        self.assertIn("first review", r.scope())

    def test_should_name_the_fix_patch_and_quote_the_blockers_when_the_last_review_left_some(self):
        r = Scope()
        r.verdict(report(ROW, "| advisory | b.py:1 | e | t | c | f |"))
        r.reviewed, r.round = "a" * 40, 1
        text = r.scope()
        fix = r.inputs / "review-1.fix.patch"
        self.assertEqual(r.diffs, [("diff", "--no-renames", "--no-ext-diff", "--no-textconv", f"{'a' * 40}..{'h' * 40}")])
        self.assertIn("+fixed", fix.read_text())
        for want in (str(fix), ROW, "| advisory | b.py:1 | e | t | c | f |", "(outside the fix)", "- closed: "):
            self.assertIn(want, text)
        fence = "`" * 3
        self.assertLess(text.index(fence), text.index(ROW))

    def test_should_record_a_quoted_blocker_as_unconfirmed_when_the_re_review_neither_lists_nor_closes_it(self):
        r = Scope()
        self.assertTrue(r.verdict(report(), quoted=[ROW]))  # the header only: no stop, but the blocker is not lost
        want = "| advisory | a.py:3 | it breaks | on x | y | unconfirmed: the re-review did not say it was closed. fix z |"
        self.assertEqual(r.rows, [want])
        self.assertIn(want, (r.runs / "advisories.md").read_text())
        self.assertTrue(any("a.py:3 is unconfirmed" in w for w in r.warnings()))
        r = Scope()
        self.assertTrue(r.verdict(report(extra="- closed: a.py:3: the check moved to a.py:5\n"), quoted=[ROW]))
        self.assertEqual((r.rows, r.warnings()), ([], []))
        self.assertFalse(r.verdict(report("| blocker | a.py:7 | it breaks | on x | y | fix z |"), quoted=[ROW]))  # listed again, moved
        self.assertEqual(len(r.rows), 1)

    def test_should_not_take_another_blocker_or_a_longer_location_as_an_answer_for_a_quoted_one(self):
        for answer in (report("| blocker | a.py:40 | other | t | c | f |"), report(extra="- closed: a.py:30: fixed\n")):
            r = Scope()
            r.verdict(answer, quoted=[ROW])
            self.assertTrue(any("unconfirmed" in line and "a.py:3 |" in line for line in r.rows), answer)

    def test_should_take_a_closed_line_with_or_without_backticks_around_the_location(self):  # #763
        for row, line in ((ROW, "- closed: `a.py:3`: fixed\n"), (ROW.replace("a.py:3", "`a.py:3`"), "- closed: a.py:3: fixed\n")):
            r = Scope()
            self.assertTrue(r.verdict(report(extra=line), quoted=[row]))
            self.assertEqual((r.rows, r.warnings()), ([], []), (row, line))
        r = Scope()  # a Location of backticks only is kept as written: an empty one would match any `- closed: :` line
        r.verdict(report(extra="- closed: : fixed\n"), quoted=[ROW.replace("a.py:3", "``")])
        self.assertTrue(any("unconfirmed" in line for line in r.rows), r.rows)

    def test_should_take_a_blocker_listed_again_with_other_backticks_as_listed(self):  # #800 item 1
        ticked = "| blocker | `a.py:3` | `it breaks` | on x | y | fix z |"  # both cells: either one as written already matches
        for row, again in ((ROW, ticked), (ticked, ROW)):
            r = Scope()
            self.assertFalse(r.verdict(report(again), quoted=[row]))
            self.assertEqual((r.rows, r.warnings()), ([again], []), (row, again))
        r = Scope()  # cells of backticks only stay as written: "" would match another blocker of other backticks only
        r.verdict(report("| blocker | ```` | ```` | t | c | f |"), quoted=["| blocker | `` | `` | on x | y | fix z |"])
        self.assertTrue(any("unconfirmed" in line for line in r.rows), r.rows)

    def test_should_not_take_the_next_line_as_the_location_of_a_bare_closed_line(self):  # #800 item 2
        r = Scope()
        r.verdict(report(extra="- closed:\na.py:3: fixed\n"), quoted=[ROW])
        self.assertTrue(any("unconfirmed" in line and "a.py:3 |" in line for line in r.rows), r.rows)

    def test_should_read_closed_lines_from_the_report_before_its_reformat(self):
        r = Scope()
        r.script = {"review-0-reformat": report()}
        mock.patch.object(dispatch, "stop_requested", lambda: False).start()
        mock.patch.object(dispatch, "run_role", r.run).start()
        self.addCleanup(mock.patch.stopall)
        self.assertTrue(r.verdict("no table here\n- closed: a.py:3: fixed at a.py:5\n", quoted=[ROW]))
        self.assertEqual(r.rows, [])

    def test_should_ask_the_next_review_again_and_keep_the_row_when_a_blocker_stays_unconfirmed(self):
        r = Scope()
        other = "| blocker | b.py:9 | y breaks | on y | z | fix y |"
        self.assertFalse(r.verdict(report(other), quoted=[ROW]))  # review 1: X forgotten, Y found
        r.reviewed = "a" * 40
        text = r.scope()
        asked, recorded = text.split("Advisories already recorded:")
        self.assertIn(ROW, asked)  # X is asked about again as a blocker
        self.assertNotIn("a.py:3", recorded)  # and not listed as do-not-repeat
        self.assertTrue(r.verdict(report(extra="- closed: b.py:9: fixed\n"), quoted=r.blocker_rows))  # review 2: Y closed, X forgotten
        self.assertTrue(any("unconfirmed" in line and "a.py:3 |" in line for line in r.rows))  # X is in the last review's table

    def test_should_keep_the_last_blockers_and_forget_them_when_a_review_is_clean(self):
        r = Scope()
        self.assertFalse(r.verdict(report(ROW)))
        self.assertEqual(r.blocker_rows, [ROW])
        self.assertTrue(r.verdict(report()))
        self.assertEqual(r.blocker_rows, [])

    def test_should_record_an_advisory_once_when_a_later_review_repeats_it(self):
        r = Scope()
        adv = "| advisory | b.py:1 | e | t | c | f |"
        r.verdict(report(ROW, adv))
        r.round = 1
        r.verdict(report("| advisory | b.py:1 | e | other trigger | c | f |", "| advisory | c.py:2 | e | t | c | f |",
                         "| blocker | b.py:1 | e |  | c | f |"))  # an incomplete blocker on the same spot keeps its severity
        text = (r.runs / "advisories.md").read_text()
        self.assertEqual(text.count("| advisory | b.py:1 | e |"), 1)
        self.assertIn("| c.py:2 |", text)
        self.assertIn("| blocker | b.py:1 | e |", text)
        self.assertEqual([c.kwargs["advisories"] for c in r.journal.write.call_args_list if c.args == ("review",)], [1, 3])
        self.assertNotIn(review.HEADER, r.recorded())  # the section headers are not quoted back as rows


if __name__ == "__main__":
    unittest.main()
