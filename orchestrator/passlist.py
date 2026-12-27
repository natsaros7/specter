"""Station: the pass list, the inspector's numbered acceptance list committed as round 0. Mixed into TaskRun."""
import sys
sys.dont_write_bytecode = True
import fnmatch
import json
import re

import escalation
from halt import Halt
from kitload import kit
from review import with_model

CITE_FIX = ("Your last pass list fails the project's citation check (spec_lint --cites), and the builder may not edit it. "
            "The failing lines, quoted as data:\n{}\nWrite the list again so that every backticked `path:line` resolves from "
            "the repository root; write an example of a bad citation as plain text, not in backticks.")
# FAILs the task's own build may cure (a file, symbol or line it adds), in a file its Touches name (any, if none): left to the gates
BUILDABLE = re.compile(r"(?:range [\d-]+: )?(?:no such file$|symbol not found$|past end of file \(|cited lines? (?:are|is) blank$)")


class PassList:
    """Hands the line the pass list text and round0, the commit it is pinned at."""

    def pass_list(self):
        """The reviewer's numbered pass list, committed as round 0: what the build is accepted against. Its citations must pass
        the gates' own check first (#477): one more inspector dispatch on a FAIL, a retry outside max_dispatches, then a halt."""
        self.write_list("passlist", "")
        bad = self.bad_cites()
        if bad:  # guard: ORCH_SELFTEST_ONLY=o11
            self.journal.write("warning", message=f"the pass list fails the citation check ({len(bad)} FAIL): asking the inspector once more")
            self.write_list("passlist-cites", CITE_FIX.format(escalation._fence("\n".join(bad))))
            bad = self.bad_cites()
            if bad:
                raise Halt(1, f"the pass list fails the citation check twice ({len(bad)} FAIL; reports/passlist-cites.md): {bad[0]}",
                           kind="review-shape", cause=escalation.SPEC)
        self.commit("round 0: pass list", self.ident)
        self.round0 = self.head

    def write_list(self, name, cites):
        insp, pm = self.cfg["runners"]["inspector"], self.cfg.get("passlist_model")
        runner = insp if pm in (None, insp.get("model")) else with_model(insp, pm)  # #656 P2: reviews keep runners.inspector
        if runner is None:
            raise Halt(1, f"passlist_model is {pm} but runners.inspector.cmd names no --model to swap", kind="decision", cause=escalation.ENVIRONMENT)
        self.done = self.last_report = self.dispatch("inspector", "passlist", name, None, retry=name == "passlist-cites", cites=cites,
                                                     runner=runner).strip()
        if escalation.asks_decision(self.done):  # the brief quotes it from last_report
            raise Halt(1, "the inspector asks for a decision (its report's Decision needed section)", kind="decision", cause=escalation.SPEC)
        if not re.search(r"^\s*\d+[.)]\s+\S", self.done, re.M):
            raise Halt(1, "vague acceptance: the pass list is empty or not a numbered list", kind="decision", cause=escalation.SPEC)
        (self.task_wt / self.passlist).write_text(self.done + "\n")

    def bad_cites(self):
        """The base's spec_lint --cites on the task's specs: its FAIL lines that name the pass list and that no build can cure (an
        ambiguous path or symbol, an unknown repo prefix, or a missing symbol or line in a file the task does not touch, which the
        builder may neither add nor edit out of the list: a scratch copy's task PR spent two fix rounds on one). Others are the gates' business."""
        r = self.kit("spec_lint.py", "--specs", str(self.task_wt / ".specs"), "--cites", "--json")
        if r is None:
            raise Halt(1, ".specs/kit/scripts/spec_lint.py missing at base", kind="decision", cause=escalation.ENVIRONMENT)
        try:
            problems = json.loads(r.stdout)["problems"]
        except (ValueError, KeyError, TypeError):
            raise Halt(1, f"spec_lint.py --cites exited {r.returncode}: " + (r.stderr.strip() or r.stdout.strip())[-200:], kind="infra")
        own, touched = self.passlist.removeprefix(".specs/"), self.touched_paths()
        return [f"FAIL cite {p['file']}: `{p['cite']}` {p['reason']}" for p in problems
                if p["file"] == own and not (BUILDABLE.match(p["reason"]) and cures(p["cite"], touched))]


def cures(cite, touched):
    """True when the cite's file is one a Touches token names, read as spec_lint reads both (its CITE shape, so a repo prefix and a
    leading `./` drop; fnmatch, a bare token in any folder; a token ending in `/` is a directory), or when the task names none."""
    m = kit("spec_lint").CITE.fullmatch(f"`{cite}`")
    f = re.sub(r"^(?:\./)+", "", m.group(2)) if m else cite
    return not touched or any(fnmatch.fnmatch(f if "/" in t else f.split("/")[-1], t + "*" if t.endswith("/") else t)
                              or t.endswith("/" + f) for t in touched)
