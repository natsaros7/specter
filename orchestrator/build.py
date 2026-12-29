"""Station: build, one fix round's change by the round's role, committed and trust-checked. Mixed into TaskRun."""
import sys
sys.dont_write_bytecode = True
import os
import subprocess
import escalation
from assemble import behaviour
from dispatch import ROUNDS
from halt import Halt
import ratchet
from core import SAFE, child_env
from kitload import kit
from stream import _open_regular
from workspace import _git, box_refused, tail_text

# a fix prompt: the last gate output's tail (the GATE FAILED line and the ### Gates block are at its end), the planner's diff's head
GATE_OUT_MAX, DIFF_MAX = 64_000, 200_000
SHAPE = ("the report as it was, ending in a `### Behaviour` section of one-line `- ` bullets: `- Implements: <REQ ids>`, "
         "`- Visible change: <what a user or an interfacing system notices, or \"nothing visible\">`, `- Proof: <tests by name>`.")


def tick(text, n):
    """text with task n's checkbox line (as task_items reads it) turned from [ ] to [x] and nothing else; None when that line
    is missing, ticked or not the only one for n."""
    lines = text.splitlines(keepends=True)
    num = kit("spec_graph").NUM.match
    found = [(i, m) for i, line in enumerate(lines) if (m := num(line.rstrip("\r\n"))) and int(m.group(2)) == n]
    if len(found) != 1 or found[0][1].group(1) != " ":
        return None
    lines[found[0][0]] = lines[found[0][0]].replace("[ ]", "[x]", 1)  # NUM anchors the line on its checkbox: the first [ ] is it
    return "".join(lines)


def blob(repo, rev, path):
    """path's exact bytes at rev, or None when it is missing there (_git decodes and turns CRLF into LF: too loose for a byte match)."""
    r = subprocess.run(["git", *SAFE, "-C", str(repo), "cat-file", "blob", f"{rev}:{path}"], capture_output=True, timeout=600,
                       env=child_env(git=True))
    return r.stdout if r.returncode == 0 else None


def ticked(raw, n):
    """tick() on bytes: surrogateescape keeps every other byte as it was; None when raw is None or tick() is."""
    t = None if raw is None else tick(raw.decode("utf-8", "surrogateescape"), n)
    return None if t is None else t.encode("utf-8", "surrogateescape")


class Build:
    """Hands the line the new head and the author's report."""
    held_paths = ()  # the trust check's passed held paths, for publish.hold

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
        if self.may_tick():
            self.write_tick()
        self.commit(f"round {self.round}: {role}", self.ident)
        self.trust_check()
        if escalation.asks_decision(self.last_report):  # after the trust check: a planted path still trips first
            # the CLI's own denial list, not the report: the box guard's cause
            if refused := box_refused(getattr(self, "denied", []), rooted=True, extra=self.cfg.get("box_refuses", ())):
                raise Halt(1, f"the box refused the {role}'s write under {', '.join(f'`{g}`' for g in refused)} and the {role} asks "
                              "for a decision: a human lands this file", kind="box-path")
            # a refusal no glob lists yet (an account's managed rule): the same cause. Host mode's agent may name the resolved path
            roots = {os.path.abspath(self.task_wt) + os.sep, os.path.realpath(self.task_wt) + os.sep}
            if mine := sorted({q[len(r):] for q in map(os.path.normpath, getattr(self, "denied", [])) for r in roots if q.startswith(r)}):
                raise Halt(1, f"the box refused the {role}'s write to {', '.join(f'`{f}`' for f in mine)} and the {role} asks for a decision: "
                              "a human lands this file. No glob lists it: add one to `box_refuses` in the run's config and the next "
                              "such task stops before any dispatch", kind="box-path")
            raise Halt(1, f"the {role} asks for a decision (its report's Decision needed section)", kind="decision", cause=escalation.SPEC)
        if not behaviour(self.last_report):  # after the trust check (a planted path trips first) and before the gates: one reformat
            self.last_report = self.dispatch(role, "reformat", f"{template}-{self.round}-reformat", None, True, shape=SHAPE,
                                             fault="it has no `### Behaviour` section of `- ` bullets", old=self.last_report)
            if not behaviour(self.last_report):  # guard: ORCH_SELFTEST_ONLY=o5
                raise Halt(1, f"the {role}'s report has no ### Behaviour bullets after one reformat (no gate ran)", kind="unexpected")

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
        if self.tasks_md in hits and self.may_tick() and self.tick_ok(dict(zip(raw[1::2], raw[::2]))):  # guard: ORCH_SELFTEST_ONLY=o25
            hits.remove(self.tasks_md)
        named = set(self.named_paths()) if hits else set()  # [REQ-V450-02] a held path the task names passes; its PR waits (publish.hold)
        self.held_paths = [f for f in self.held(hits, self.cfg["runtime"]) if f in named] if named else []  # guard: ORCH_SELFTEST_ONLY=o7
        hits = [h for h in hits if h not in self.held_paths]
        self.journal.write("trust_check", files=len(files), guarded=hits, held=self.held_paths)
        if hits:
            note = f" (ratchet: {self.ratchet_why})" if ratchet.CFG in hits else ""
            note += f" (tick: {self.tick_why})" if self.tasks_md in hits and self.may_tick() else ""
            declared = set(hits) <= set(self.touched_paths()) and not {ratchet.CFG, self.passlist} & set(hits)  # exact tokens, no globs
            raise Halt(1, "trust path touched: " + ", ".join(sorted(hits)) + note, kind="guarded-task" if declared else "tripwire")

    def may_tick(self):
        """v200: a platform run's PR carries its own tick (offline runs have no PR). v490: a `--batch` run's carries none, so no two
        open PRs tick, and any tasks.md change it makes is a trust hit; the organizer ticks merged tasks at the story's close."""
        return self.plat and self.batch is None

    @property
    def tasks_md(self):
        return f".specs/features/{self.feature}/tasks.md"

    def write_tick(self):
        """Before a round's commit: when the worktree's tasks.md is the base's byte for byte, write it with task n ticked. A worker's
        own edit is never overwritten: the trust check judges it."""
        base, path = blob(self.sandbox, self.base, self.tasks_md), self.task_wt / self.tasks_md
        want = ticked(base, self.n)
        if want is None or os.path.realpath(path) != os.path.join(os.path.realpath(self.task_wt), self.tasks_md):
            return  # a symlinked folder on the way could point the write out of the worktree (a boxed worker at a host path)
        try:
            with _open_regular(path) as f:  # nor a symlinked tasks.md
                if f.read() != base:
                    return
            path.write_bytes(want)
        except OSError:
            return  # missing or not a regular file: nothing to tick, and the trust check judges whatever is there

    def tick_ok(self, meta):
        """v200: tasks.md at the head is exactly the base's with task n ticked, its mode unchanged; the verdict is journaled."""
        base, head = (blob(self.sandbox, rev, self.tasks_md) for rev in (self.base, self.head))
        want, m = ticked(base, self.n), meta.get(self.tasks_md, "").split()
        why = ("no open line for task %d at the base" % self.n if want is None else "mode changed" if len(m) < 2 or m[0][1:] != m[1]
               else "ok" if head == want else "tasks.md is not the base's with only task %d ticked" % self.n)
        self.tick_why = why
        self.journal.write("tick", path=self.tasks_md, verdict=why)
        return why == "ok"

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
