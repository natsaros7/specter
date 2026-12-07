"""Station: build, one fix round's change by the round's role, committed and trust-checked. Mixed into TaskRun."""
import sys
sys.dont_write_bytecode = True
import escalation
from dispatch import ROUNDS
from halt import Halt
import ratchet
from workspace import _git, tail_text

# a fix prompt: the last gate output's tail (the GATE FAILED line and the ### Gates block are at its end), the planner's diff's head
GATE_OUT_MAX, DIFF_MAX = 64_000, 200_000


class Build:
    """Hands the line the new head and the author's report."""

    def build(self):
        """One fix round's build: the round's role writes the change, the orchestrator commits it and checks it touched no trust path."""
        role, template = ROUNDS[self.round]
        diff = self.git("diff", "--no-renames", "--no-ext-diff", "--no-textconv", f"{self.base}..{self.head}", errors="replace") \
            if role == "planner" else ""
        raw = diff.encode()
        if len(raw) > DIFF_MAX:
            diff = raw[:DIFF_MAX].decode(errors="ignore") + f"\n[diff cut at {DIFF_MAX} bytes]"
        outputs = "\n\n".join([tail_text(p, GATE_OUT_MAX) for p in self.outputs[-1:]] + [self.feedback] * bool(self.feedback)) or "(none)"
        self.last_report = self.dispatch(role, template, f"{template}-{self.round}", self.task_wt, outputs=outputs, passlist=self.done, diff=diff)
        self.commit(f"round {self.round}: {role}", self.ident)
        self.trust_check()
        if escalation.DECISION_HEAD.search(self.last_report):  # after the trust check: a planted path still trips first
            raise Halt(1, f"the {role} asks for a decision (its report's Decision needed section)", kind="decision")

    def trust_check(self):
        self.verify("before trust check")
        raw = self.git("diff", "--raw", "--no-renames", "--ignore-submodules=none", "-z", f"{self.base}..{self.head}").split("\0")
        links = [path for meta, path in zip(raw[::2], raw[1::2]) if meta.split()[1:2] in (["120000"], ["160000"])]
        if links:  # a gate or a host step could follow a symlink out of the worktree, or recurse into a gitlink's repo
            raise Halt(1, "symlink or gitlink added or changed in the committed diff: " + ", ".join(sorted(links)), kind="tripwire")
        files = [f for f in self.changed(self.base) if f != self.passlist]
        hits = self.guarded(files)
        hits += [f for f in self.changed(self.round0) if f == self.passlist]
        if ratchet.CFG in hits and self.ratchet_ok():  # guard: ORCH_SELFTEST_ONLY=o20
            hits.remove(ratchet.CFG)
        self.journal.write("trust_check", files=len(files), guarded=hits)
        if hits:
            note = f" (ratchet: {self.ratchet_why})" if ratchet.CFG in hits else ""
            declared = set(hits) <= set(self.touched_paths()) and not {ratchet.CFG, self.passlist} & set(hits)  # exact tokens, no globs
            raise Halt(1, "trust path touched: " + ", ".join(sorted(hits)) + note, kind="guarded-task" if declared else "tripwire")

    def ratchet_ok(self):
        """D7: a spec-kit.json edit that only tightens hygiene pins, long_lines or functions is no trust breach; the verdict is journaled."""
        def show(rev):  # a file missing at a rev reads as "" and fails the check closed; bad bytes halt inside check
            r = _git(self.task_wt, "show", f"{rev}:{ratchet.CFG}", adm=self.adm["task"], errors="replace")
            return r.stdout if r.returncode == 0 else ""

        def tree(rev):
            return set(self.git("ls-tree", "-r", "--name-only", "-z", rev, errors="replace").split("\0"))
        self.ratchet_why = ratchet.check(show(self.base), show(self.head), tree(self.base), tree(self.head))
        self.journal.write("ratchet", path=ratchet.CFG, verdict=self.ratchet_why)
        return self.ratchet_why == "ok"
