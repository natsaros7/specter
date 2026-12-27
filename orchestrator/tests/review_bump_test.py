"""review.version_only and Review.bumped (#656 P1, REQ-V430-14): a deep label caused only by pom.xml files whose diff changes
nothing but dependency versions gets a standard review; the label stays. Through review_depth_test's Depth line (o5). No task
run, no git. Run: python3 review_bump_test.py"""
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from review_depth_test import OPUS, Depth  # noqa: E402  (it puts orchestrator/ on the path)
import review  # noqa: E402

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
        self.assertTrue(review.version_only(POM, pom(("<version>1.2.3</version>", "<version>${a.version}</version>"))))

    def test_should_refuse_every_other_change(self):
        cases = {"BOM import": ("<version>2.0</version>", "<version>2.1</version>"),  # it moves every version it manages
                 "plugin": ("<version>9.0</version>", "<version>9.1</version>"),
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
        plugin = ("<project><build><plugins>\n{}\n{}\n{}\n<dependencies><dependency>\n<version>4.0</version>\n"
                  "</dependency></dependencies>\n</plugin>\n</plugins></build></project>\n")
        for noise in (("", "<plugin>", "<![CDATA[ </plugin> ]]>"), ("", '<plugin x="/>">', ""), ("", "<plugin>", "<?pi </plugin>?>"),
                      ("<![CDATA[ <!-- ]]>", "<plugin>", "<!-- -->")):  # review of #876: markup that is not a tag opens or closes nothing
            old = plugin.format(*noise)
            self.assertFalse(review.version_only(old, old.replace("4.0", "4.1")), noise)
        commented = "<project><dependencies><dependency>\n<!--\n<version>1.0</version>\n-->\n</dependency></dependencies></project>\n"
        self.assertFalse(review.version_only(commented, commented.replace("1.0", "1.1")), "a version line inside a comment")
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
            self.assertEqual(r.tier_reviewer, "deep", others)  # the Review block and ready.py read the label's reviewer
            if others:
                self.assertIn("svc/pom.xml", r.left_out, others)  # the rest is rated without the bump

    def test_should_stay_deep_when_the_rating_of_the_rest_fails_or_names_an_unknown_reviewer(self):
        for rest in ("expert", "", None):
            r = Bump(self.BUMPED, rest, ("svc/App.java",))
            r.tier()
            self.assertTrue(r.depth.startswith("Depth: deep"), rest)
        r = Bump(self.BUMPED, "standard", ("svc/App.java",))
        kit = r.kit
        r.kit = lambda *a: SimpleNamespace(**{**vars(kit(*a)), "returncode": 2}) if a[-2].endswith("v" * 40) else kit(*a)
        r.tier()
        self.assertTrue(r.depth.startswith("Depth: deep"))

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


if __name__ == "__main__":
    unittest.main(verbosity=0)
