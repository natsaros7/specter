"""The final step's two agents (v510), in the spec station's box and work dir: the author of the proof's check, and the review of the whole
story from where it left the default branch to its tip, through the review station (tier, runner, screening, verdict table)."""
import sys
sys.dont_write_bytecode = True
from contextlib import contextmanager
from pathlib import Path

import egress
import escalation
from core import _git
from halt import Halt
from proof import answer
from review import HEADER, SHAPE, Review
from spec_station import SpecRun
from workspace import _cleanup

PROMPTS = ("proof", "final-review", "reformat")
SECTIONS = {"1": "Final PR section 1", "2": "Final PR section 2", "5": "Final PR section 5"}

AGAIN = {
    "before": "Your check before this one already passed on the default branch, so it shows nothing new. Write another one that can only pass with this "
              "story's change.",
    "failed": "Your check before this one failed at the story's last commit. Find out from the code which of the two is wrong, the check or the story. When "
              "the output says the same without and with the story, the check most likely looked in the wrong place, or too early or too late.\n"
              "- The check is wrong: write it again. It must still test every promise the first one tested. Leave none out.\n"
              "- The story does not keep the promise: give the same check again, so that it fails again.\n"
              "`### Nothing visible` is no answer here.",
}


class FinalRun(SpecRun, Review):
    review_prompt = "final-review"

    def __init__(self, cfg, plat, journal, n, feature, tip):
        super().__init__(cfg, plat, journal, n)
        self.feature = self.story = feature
        self.work = journal.root / "work" / f"{journal.path.stem}-final"
        self.runs = journal.root / "runs" / self.work.name
        self.base_wt, self.task_wt, self.reports, self.outbox = self.work / "base", self.work / "task", self.work / "reports", self.work / "outbox"
        self.review_wt, self.inputs = self.work / "review", self.work / "inputs"
        self.templates = {t: (Path(__file__).parent / "prompts" / f"{t}.md").read_text() for t in PROMPTS}
        self.at, self.said = tip, ""

    @contextmanager
    def opened(self):
        """Egress, the worktrees and the evidence copy around the caller's dispatches; the work dir stays on a Halt."""
        try:
            self.egress = egress.start(self.cfg, self.work.name, self.reports)
            self.setup(self.at)
            self.inputs.mkdir()
            self.inv["work"] = sorted(p.name for p in self.work.iterdir())
            yield self
        finally:
            if self.egress:
                self.egress.stop(self.journal)
            self.keep()
        _cleanup(self.sandbox, self.work)

    def trunk(self):
        """Where the story left the default branch: its rules, kit and diff base."""
        main = self.plat.fetch("HEAD")
        return main and _git(self.sandbox, "merge-base", main, self.at).stdout.strip()

    def spec(self):
        base = f".specs/features/{self.feature}"
        return "\n".join(f"### {base}/{x}\n{_git(self.sandbox, 'show', f'{self.at}:{base}/{x}').stdout}" for x in ("requirements.md", "design.md", "tasks.md"))

    def task_line(self):
        return f"story #{self.n}, feature {self.feature}"

    def factory_own(self):
        """The story's own spec folder: the maintainer approved it, and the factory ticks and adds its tasks."""
        return [p for p in self.changed(self.base) if p.startswith(f".specs/features/{self.feature}/")]

    def tier(self):
        super().tier()
        if self.review_runner["model"] == self.cfg["runners"]["builder"]["model"]:  # guard: ORCH_SELFTEST_ONLY=o34
            raise Halt(1, "the final review would run on the builder's model: configure another runners.inspector.model", kind="decision",
                       cause=escalation.ENVIRONMENT)

    def author(self, i, guide, last):
        """[REQ-V510-02] proof.answer of the check's author. last: proof.prove's (result, output, check) of its first check, which proved nothing."""
        adm = self.fresh_wt()
        again = "" if last is None else (AGAIN[last[0]] + "\n\nIts output:\n" + escalation._fence(escalation.clean(last[1]))
                                         + "\n\nThe check itself:\n" + escalation._fence(escalation.clean(last[2])))
        guide = guide or "(none: write a Playwright test file in TypeScript that reads the app's address from the environment variable BASE_URL)"
        report = self.dispatch("inspector", "proof", f"proof-{i}", self.review_wt, guide=guide, again=again)
        self.untouched(adm)
        try:
            return answer(report)
        except ValueError as e:
            fixed = self.dispatch("inspector", "reformat", f"proof-{i}-reformat", None, True, fault=str(e), old=report,
                                  shape="either `### Check` and one fenced block with the whole check file, or `### Nothing visible` and the reason")
        try:
            return answer(fixed)
        except ValueError as e:
            raise Halt(1, f"the proof's author: {e}", kind="review-shape")

    def verdict(self, text, quoted=()):
        self.said = text
        return super().verdict(text, quoted)

    def whole(self, done, proven, body, faults):
        """[REQ-V510-04] The review's result. faults(sections): what pr_body.py finds in the PR text with them; one reformat puts it right."""
        self.last_report = f"### Tasks merged\n{done}\n\n### Proof on the app\n{proven}\n\n### The PR text so far\n{body}"
        self.done = "Every acceptance cell of the feature's requirements.md, below."
        clean = self.review()
        read = lambda text: {k: escalation.section(text, name) for k, name in SECTIONS.items()}
        sections = read(self.said)
        bad = clean and faults(sections) + [f"no {SECTIONS[k]}" for k in ("2", "5") if not sections[k]]
        if bad:
            shape = SHAPE + "\nThen `### Final PR section 1`, `### Final PR section 2` and `### Final PR section 5`, as the review prompt asked."
            again = read(self.dispatch("inspector", "reformat", "review-sections", None, True, runner=self.review_runner, fault="; ".join(bad)[:1500],
                                       old=self.said, shape=shape))
            sections = {k: again[k] or sections[k] for k in SECTIONS}
        return {"clean": clean, "rows": self.rows, "header": HEADER, "model": self.review_runner["model"], "complexity": self.complexity, "sections": sections}
