"""Station: the pass list, the inspector's numbered acceptance list committed as round 0. Mixed into TaskRun."""
import sys
sys.dont_write_bytecode = True
import re

from halt import Halt


class PassList:
    """Hands the line the pass list text and round0, the commit it is pinned at."""

    def pass_list(self):
        """The reviewer's numbered pass list, committed as round 0: what the build is accepted against."""
        self.done = self.dispatch("inspector", "passlist", "passlist", None).strip()
        if not re.search(r"^\s*\d+[.)]\s+\S", self.done, re.M):
            raise Halt(1, "vague acceptance: the pass list is empty or not a numbered list", kind="decision")
        (self.task_wt / self.passlist).write_text(self.done + "\n")
        self.commit("round 0: pass list", self.ident)
        self.round0 = self.head
