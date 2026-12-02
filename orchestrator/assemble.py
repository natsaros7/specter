"""Station: assemble, pr.md in the kit's block order, screened, with ready.py's verdict. Mixed into TaskRun."""
import sys
sys.dont_write_bytecode = True
import re

from dispatch import FAMILY_TIER
from halt import Halt
from record import pr_text
from review import HEADER


def gates_text(block):
    """The ### Gates block for pr.md: a passing row's quoted last line that kit/scripts/scan_text.py flags reads
    (agent-directed text withheld), and every one reads <text withheld: scan_text.py did not load> when it does not load.
    No allow-list: PR text reaches review bots, and an allowed clause still addresses an agent."""
    from scan import WITHHELD, load
    scan = load()
    hide = lambda t: "<text withheld: scan_text.py did not load>" if scan is None else WITHHELD if scan.scan(t, []) else t
    quoted = lambda m: m.group(1) + hide(m.group(2)) + ")"
    return re.sub(r"^(- .*?: pass \()(.*)\)$", quoted, block, flags=re.M)


class Assemble:
    """Hands the line pr.md and stop, the draft reason when not ready."""

    def pr(self):
        """pr.md in the kit's block order, ready.py's verdict appended, screened whole by pr_text: the one text a later post step
        reads. Nothing is pushed unless ready.py says ready."""
        rng, pr = f"{self.base}...{self.head}", self.runs / "pr.md"
        m = re.search(r"^### Behaviour[ \t]*\n(.*?)(?=^### |\Z)", self.last_report, re.M | re.S)
        behaviour = "\n".join(l for l in (m.group(1).splitlines() if m else []) if l.startswith("- "))  # bullets only: no free prose in the PR text
        sd = self.kit("sort_diff.py", "--specs", ".specs", "--range", rng)
        if sd is not None and sd.returncode:
            raise Halt(1, f"sort_diff.py exited {sd.returncode}: {sd.stderr.strip()[-200:]}", kind="infra")
        gates = list(re.finditer(r"^### Gates\n", self.outputs[-1].read_text(), re.M))
        if not gates:
            raise Halt(1, "the last gate output has no ### Gates block", kind="tripwire")
        gate_block = gates_text(self.outputs[-1].read_text()[gates[-1].start():].strip())
        runners = self.cfg["runners"]
        rt = FAMILY_TIER.get(runners["reviewer"]["model"].split("-")[1], "")
        review = [f"### Review\n- implementer: {runners['generator']['model']}\n- reviewer: {runners['reviewer']['model']}{f' ({rt})' if rt else ''}\n"
                  f"- rules: {self.base}\n- reviewed at: {self.head}\n- rounds: {self.round}"]  # review() read self.head
        if self.complexity:
            review.append(f"- complexity: {self.complexity}")
        review += [HEADER, "|---|---|---|---|---|---|", *self.rows]
        blocks = ["### Behaviour\n" + (behaviour or "- Visible change: unknown"),
                  sd.stdout.strip() if sd is not None else "### Where to look\nsort_diff.py not at base",
                  gate_block, self.tier_text, "\n".join(review)]
        self.runs.mkdir(parents=True, exist_ok=True)
        body, withheld = pr_text("\n\n".join(blocks) + "\n")
        pr.write_text(body)  # ready.py judges the screened text, the one that is posted
        rd = self.kit("ready.py", "--range", rng, "--pr", str(pr))
        if rd is None:
            raise Halt(1, ".specs/kit/scripts/ready.py missing at base", kind="decision")
        text, more = pr_text(body + "\n" + rd.stdout.strip() + "\n")  # ready.py's block quotes file names too
        pr.write_text(text)
        self.journal.write("pr", path=str(pr), ready_rc=rd.returncode, withheld=withheld + more)
        if not behaviour:
            self.stop = Halt(1, "the generator's report has no ### Behaviour section (pr.md written" + ("" if self.plat else ", nothing pushed") + ")", kind="decision")
        elif rd.returncode:
            v = re.search(r"^- verdict: (.*)$", rd.stdout, re.M)
            self.stop = Halt(1, ("not ready: " if rd.returncode == 1 else f"ready.py exited {rd.returncode}: ") + (v.group(1) if v else rd.stdout.strip()[-200:] or rd.stderr.strip()[-200:]), kind="decision")
        if self.stop and (not self.plat or rd.returncode > 1):  # platform mode posts a draft for not ready; anything else, and offline, stops before a push
            raise self.stop
