"""Station: review, the risk tier at the head, the screened report, the reviewer's verdict table. Mixed into TaskRun."""
import sys
sys.dont_write_bytecode = True
import difflib
import json
import os
import re
import tempfile

from dispatch import FAMILY_TIER, ROUNDS, TIER_RANK
import escalation
from halt import Halt
from record import NOSCAN
from core import _git

MASK = "[withheld: scan_text flagged this line]"
MASK_MAX = 5  # flagged lines in a report past which the reviewer gets none of it
KNOWN = "[known library notice: jqwik]"  # what the reviewer reads in place of text the base allow-list clears
HEADER = "| Severity | Location | Evidence | Trigger | Consequence | Fix |"
SHAPE = (f"one verdict table with exactly this header line, then the separator `|---|---|---|---|---|---|`:\n{HEADER}\n"
         "then one row per finding with 6 cells: Severity (`blocker` or `advisory`), Location, Evidence, Trigger, Consequence, Fix. "
         "No verdict row outside the table; keep the `- complexity:` line.")
VERSION = re.compile(r"[ \t]*<version>[^<>]*</version>[ \t]*")
TAG = re.compile(r"""<(/?)([A-Za-z][\w.-]*)(?:[^>"']|"[^"]*"|'[^']*')*?(/?)>""")  # an open or close tag; a quoted `>` stays inside it
NOISE = re.compile(r"<!--.*?-->|<\?.*?\?>", re.S)  # comments and processing instructions; any CDATA left keeps the line deep
LEAD = re.compile(r"^\s*(?:(?:[-*+>]|\d+[.)])\s*)+")  # list and quote markers, dropped as kit/scripts/ready.py#check_review does
STANDARD = "Depth: standard."
ON_DEEP = "### On deep: adversarial"  # the card's section: the deep checklist's one home (REQ-V270-06)
DEEP = "Depth: deep, adversarial. Work through the card's \"On deep: adversarial\" section, up to its Done line."
# for a kit installed before that section, as gatebox.takes_scope adapts to an older kit
DEEP_INLINE = ("Depth: deep, adversarial. Confirm each root cause from the code path; the author's report is a claim to refute. "
               "Sweep sibling call sites for the same fault. For each new guard or branch, name the test that goes red without it "
               "and say why, or file its missing test as a finding. Check that every fake keeps the real contract.")
FIRST = "This is the first review of this change in this run: review the whole patch."
UNCONFIRMED = "unconfirmed:"
CLOSED = re.compile(r"^\s*-\s*closed:[ \t]*(.+)$", re.M | re.I)  # [ \t]: a bare `- closed:` never takes the next line (#800)


def with_model(runner, model):
    """runner with each --model value in its cmd swapped for model; None when cmd names no --model token: an appended flag
    might never reach the agent (a `sh -c` string, a wrapper), and the Review block would claim a model that did not run."""
    cmd, named = list(runner["cmd"]), False
    for i, a in enumerate(cmd):
        if a == "--model" and i + 1 < len(cmd):
            cmd[i + 1], named = model, True
        elif a.startswith("--model="):
            cmd[i], named = f"--model={model}", True
    return {**runner, "cmd": cmd, "model": model} if named else None


def enclosing(text, line):
    """The elements open around a line of an XML text: what a `<version>` on that line belongs to. Comments and processing
    instructions are dropped first, so markup in them opens and closes nothing; None when the line sits inside one, or after
    any CDATA (rare in a pom; read as a whole it could hide a tag, so it fails closed)."""
    head, stack = NOISE.sub("", "\n".join(text.splitlines()[:line])), []
    if re.search(r"<!--|<!\[CDATA\[|<\?", head):
        return None
    for close, name, empty in TAG.findall(head):
        if close and name in stack:
            del stack[len(stack) - 1 - stack[::-1].index(name):]
        elif not close and not empty:
            stack.append(name)
    return stack


def bom(lines, i):
    """True when the `<dependency>` around line i imports a BOM (`<scope>import</scope>`): one bump moves every version it manages."""
    start = next((k for k in range(i, -1, -1) if re.search(r"<dependency[\s>]", lines[k])), 0)
    end = next((k for k in range(i, len(lines)) if "</dependency>" in lines[k]), len(lines) - 1)
    return bool(re.search(r"<scope>\s*import\s*</scope>", "\n".join(lines[start:end + 1])))


def version_only(old, new):
    """#656 P1: True when a pom.xml diff changes nothing but the `<version>` of dependencies that were already there: every changed
    line a `<version>` line replaced one for one, right inside a `<dependency>`, with no `<plugin>` around it.
    A new dependency, a BOM import, a plugin, a parent, a property, a repository, a scope or a comment change is not one."""
    if old is None or new is None:
        return False
    a, b = old.splitlines(), new.splitlines()
    ops = [op for op in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op[0] != "equal"]
    return bool(ops) and all(tag == "replace" and i2 - i1 == j2 - j1 and all(
        VERSION.fullmatch(a[i]) and VERSION.fullmatch(b[j]) and (s := enclosing(old, i) or [])[-1:] == ["dependency"]
        and "plugin" not in s and not bom(a, i) for i, j in zip(range(i1, i2), range(j1, j2))) for tag, i1, i2, j1, j2 in ops)


def fenced(rows):
    """Quoted rows in a fence: each starts with `| ` (rebuilt or read so), so none can close it."""
    return ["```", *(rows or ["(none)"]), "```"]


def cells(line):
    """A table row's cells, split on unescaped `|` only, as gates.split_row does; `\\|` stays as written. A `|` inside a code span
    is escaped first (#656 P4): the reviewer meant one cell, and GitHub would split it there too, so the rebuilt row carries `\\|`."""
    line = re.sub(r"`[^`]*`", lambda m: re.sub(r"(?<!\\)\|", r"\\|", m.group(0)), line)
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def complete(c):
    """A blocker the kit reads as one (kit/scripts/ready.py#check_review): Location, Evidence, Trigger and Consequence filled; Fix may be empty."""
    return c[0] == "blocker" and all(c[1:5])


def complete_blockers(text):
    """The complete blocker rows anywhere in a report, inside or outside a table: a pipe line whose first cell, list and quote markers
    dropped, names a blocker. A row that does not split into 6 cells counts as complete: what a reformat may not lose."""
    rows = [cells(LEAD.sub("", line)) for line in text.splitlines() if "|" in line]
    return sum(1 for c in rows if re.search(r"(?<![a-z])(?<!non[- _])blocker(?![a-z])", c[0], re.I) and (len(c) != 6 or all(c[1:5])))  # `P1 blocker`,
    # `**Blocker**`, `_blocker_` count (no \b: `_` is a word character); a `| Blockers | 0 |` summary row and a `Non-blocker` (#701) do not


def verdictish(line):
    """True when a pipe and a severity word stand on the line. A code span that holds a pipe and no severity is a quoted pattern, such as
    `foo|bar`, and its pipe does not count (#931); ready.py#verdictish is the same reader."""
    word = re.compile("blocker|advisory", re.I)
    return bool(word.search(line)) and "|" in re.sub(r"`[^`]*`", lambda m: m[0] if word.search(m[0]) else "", line)


def parse_review(text):
    """(complexity or None, [(row line, 6 cells)]) of the verdict table in a review report; Halt on no table, a short
    row or an unknown severity. Cells split on unescaped `|` only, as gates.split_row does; `\\|` stays as written."""
    lines = text.splitlines()
    heads = [i for i, l in enumerate(lines) if " ".join(l.split()) == HEADER]
    if not heads:
        raise Halt(1, f"the reviewer's report has no verdict table (header {HEADER})", kind="review-shape")
    if len(heads) > 1:
        raise Halt(1, "malformed review: the verdict table header appears more than once", kind="review-shape")
    start = heads[0]
    rows = []
    end = next((i for i, l in enumerate(lines) if i > start and not l.strip().startswith("|")), len(lines))
    for line in lines[start + 1:end]:
        c = cells(line)
        if "-" in line and set("".join(c)) <= set("-: "):
            continue  # the |---| separator
        if len(c) != 6:
            raise Halt(1, f"the reviewer's verdict row has {len(c)} cells, not 6: {line.strip()[:80]}", kind="review-shape")
        c[0] = c[0].strip("_*` ").lower()  # markdown emphasis on the severity does not change it
        if c[0] not in ("blocker", "advisory"):
            raise Halt(1, f"the reviewer's verdict row has severity {c[0]!r}, not blocker or advisory", kind="review-shape")
        rows.append(("| " + " | ".join(c) + " |", c))  # rebuilt, so pr.md and the feedback carry the clean severity
    # any line with a pipe and a severity word anywhere (no \b: `_advisory_` has no word boundary); every table row is one,
    # the header is not. Prose with both halts: fail closed beats chasing row shapes
    every = [(i, l) for i, l in enumerate(lines) if verdictish(l)]
    if len(every) != len(rows):  # a verdict row anywhere else (second table, after a blank line, in a fence) would be lost
        raise Halt(1, f"malformed review: {len(every)} verdict rows in the report, {len(rows)} in the table; outside it: "
                      + " / ".join(l.strip()[:80] for i, l in every if not start < i < end)[:300], kind="review-shape")
    m = re.search(r"^- complexity: *(\S+) *$", text, re.M | re.I)
    return (m.group(1).lower() if m else None), rows


class Review:
    """Hands the line the verdict: tier, complexity, rows, blockers as feedback, advisories.md."""
    review_prompt = "inspector"  # final_run.py's is final-review (v510)
    review_runner, depth = None, STANDARD  # tier() picks them: the runner and the depth line of this run's reviews
    review_model = None  # dispatch_once sets it to the model each review dispatch ran: the Review block's claim
    reviewed, blocker_rows = None, []  # the head the last review read and its complete blockers: the next review's scope

    def tier(self):
        """[REQ-V360-01] The risk tier of what the worker changed: the factory's own pass list and tasks.md tick, which build()
        checked this round, are left out, so a profile without a `.specs/` row does not rate every task critical (#781)."""
        own, view = self.factory_own(), self.head
        if own:  # guard: ORCH_SELFTEST_ONLY=o5
            view = self.tier_view(own)
        rng = f"{self.base}...{view}"
        j, t = (self.kit("tiers.py", "--specs", ".specs", "--range", rng, *a) for a in (("--json",), ()))
        if j is None:
            raise Halt(1, ".specs/kit/scripts/tiers.py missing at base", kind="decision", cause=escalation.ENVIRONMENT)
        try:
            data = json.loads(j.stdout)
        except ValueError:
            data = None
        self.journal.write("tier", rc=j.returncode, tier=data)
        if j.returncode or t.returncode:
            raise Halt(1, f"tiers.py exited {j.returncode or t.returncode}: " + (j.stderr.strip() or t.stderr.strip())[-200:], kind="infra")
        self.tier_text = t.stdout.strip()
        if view != self.head:  # the view is never pushed: the block names the head and what the rating left out
            self.tier_text = self.tier_text.replace(view, self.head) + "\n- left out: " + ", ".join(own) + " (the factory's own, checked by the build)"
        want = self.tier_reviewer = (data or {}).get("reviewer") or ""  # the Review block names it when the model's tier differs
        if want == "deep":  # only the depth drops: tier_reviewer stays the label's, which the Review block and ready.py read
            want = self.bumped(own) or want
        self.review_runner = self.pick_runner(want)
        self.depth = STANDARD if want != "deep" else DEEP if ON_DEEP in self.card("inspector") else DEEP_INLINE

    def factory_own(self):
        """The changed files the tier leaves out: this task's pass list and tasks.md."""
        return [p for p in (self.passlist, self.tasks_md) if p in self.changed(self.base)]

    def bumped(self, own):
        """#656 P1: "standard" when the label is deep only because of pom.xml files whose diff changes nothing but dependency versions
        (version_only) and the rest of the change, rated alone, asks for no more than standard; else None. The label, its Human column
        and the Risk tier block stay as tiers.py gave them: one line in the block says why the review is lighter."""
        files = [p for p in self.changed(self.base) if p not in own]
        bumps = [p for p in files if p.rsplit("/", 1)[-1] == "pom.xml" and version_only(self.blob(self.base, p), self.blob(self.head, p))]
        if not bumps:
            return None
        if len(bumps) < len(files):  # an empty rest would rate as the last tier, so only a non-empty one is rated
            j = self.kit("tiers.py", "--specs", ".specs", "--range", f"{self.base}...{self.tier_view(own + bumps)}", "--json")
            try:
                rest = json.loads(j.stdout).get("reviewer") if j and not j.returncode else None
            except (ValueError, AttributeError):
                rest = None
            if TIER_RANK.get(rest, 9) > TIER_RANK["standard"]:  # an unknown or failed rating keeps deep
                return None
        self.tier_text += f"\n- review depth: standard ({', '.join(bumps)} changes only dependency versions; the rest asks no more; #656)"
        self.journal.write("review_bumps", files=bumps)
        return "standard"

    def blob(self, rev, path):
        """path's text at rev, or None when rev has no such file."""
        r = _git(self.task_wt, "show", f"{rev}:{path}", adm=self.adm["task"])
        return None if r.returncode else r.stdout

    def tier_view(self, own):
        """A commit on the base with the head's tree less the paths in own, each put back as it is at the base: built in a
        private index, so no ref, worktree or index of the run changes."""
        with tempfile.TemporaryDirectory() as d:
            env = {"GIT_INDEX_FILE": os.path.join(d, "index")}
            steps = [("read-tree", self.head)]
            for p in own:
                at = self.git("ls-tree", self.base, "--", p).split("\t")[0].split()  # mode, type, id; empty when the base lacks it
                steps.append(("update-index", "--cacheinfo", f"{at[0]},{at[2]},{p}") if at else ("update-index", "--force-remove", "--", p))
            for step in [*steps, ("write-tree",)]:
                r = _git(self.task_wt, *step, adm=self.adm["task"], env=env)
                if r.returncode:
                    raise Halt(1, f"git {step[0]} failed for the tier view: {r.stderr.strip()}", kind="infra")
            return self.git(*self.ident, "commit-tree", r.stdout.strip(), "-p", self.base, "-m", "tier view (#781)").strip()

    def pick_runner(self, want):
        """The review's runner (Q1 c): runners.inspector when its model reaches the label's tier, else the inspector's command on
        runners.planner's model when that one does and is not the builder's, else a decision halt. The command stays the
        inspector's: a deep review gets a deeper model, never the planner's tools. An unknown family or label proceeds on the
        inspector: no tier is claimed, and ready.py still warns."""
        rs = self.cfg["runners"]
        tier = {m: FAMILY_TIER.get(m.split("-")[1]) for m in (rs["inspector"]["model"], rs["planner"]["model"])}
        need, chosen = TIER_RANK.get(want, -1), rs["inspector"]
        if TIER_RANK.get(tier[chosen["model"]], 9) < need:
            deep = rs["planner"]["model"]
            swapped = with_model(chosen, deep)
            # an unknown planner family proves no tier. shortcut: round 2's author is the planner, so a deep review there shares
            # its model in a fresh context, as an Opus inspector did before; pick another model when a review misses its defect
            if TIER_RANK.get(tier[deep], -1) < need or deep == rs["builder"]["model"] or swapped is None:  # guard: ORCH_SELFTEST_ONLY=o5
                raise Halt(1, f"reviewer model is {tier[chosen['model']]} but the label asks for {want}, and runners.planner.model "
                              f"({deep}, {tier[deep]}) is shallower, unknown or runners.builder.model, or runners.inspector.cmd "
                              "names no --model to swap: configure a deeper runners.inspector.model", kind="decision",
                           cause=escalation.ENVIRONMENT)
            chosen = swapped
        self.journal.write("review_depth", tier=want or None, model=chosen["model"],
                           via="inspector" if chosen is rs["inspector"] else "planner model")
        return chosen

    def patch(self, since):
        """The diff since..head a reviewer reads: --text and --no-color, so a `-diff` attribute or a color setting in the
        change never hides its code (#883)."""
        return self.git("diff", "--no-renames", "--no-ext-diff", "--no-textconv", "--text", "--no-color", f"{since}..{self.head}")

    def scope(self):
        """What this review reads (Q2 b): after a review in this run left complete blockers, the fix since that review as its own
        patch in inputs/, those blockers quoted and the advisories already recorded; else the whole patch. A real defect outside
        the fix still blocks."""
        if not (self.reviewed and self.blocker_rows):
            return FIRST
        fix = self.inputs / f"review-{self.round}.fix.patch"
        fix.write_text(self.patch(self.reviewed))
        return "\n".join([
            f"This is a re-review. The blockers quoted below are open from the reviews before it; the fix since the last one, which "
            f"read `{self.reviewed}`, is the patch file `{fix}`.",
            "1. Each quoted blocker still open goes in your table again as a blocker row. For each one closed, write one line below "
            "the table, `- closed: <Location>: <what changed, path:line>`, with no `|` in it.",
            "2. Review the fix patch for new defects. The whole patch is context: the rest of it was reviewed at that commit.",
            "3. A real defect outside the fix is still a blocker; its Fix cell starts `(outside the fix)`.",
            "4. The advisories quoted below are already recorded: write only new ones.",
            "Open blockers (quoted, not rows of yours):", *fenced(self.blocker_rows),
            "Advisories already recorded:", *fenced([r for r in self.recorded() if not cells(r)[5].startswith(UNCONFIRMED)])])

    def recorded(self):
        """The verdict rows advisories.md holds so far in this run (its headers left out)."""
        f = self.runs / "advisories.md"
        return [line for line in f.read_text().splitlines() if line.startswith("| ") and len(c := cells(line)) == 6
                and c[0] in ("blocker", "advisory")] if f.is_file() else []

    def screened(self, name):
        """The last report for the reviewer: the lines kit/scripts/scan_text.py flags, after the base's allow-list, masked, or a
        one-line note past MASK_MAX of them, and every text the allow-list clears replaced by KNOWN, so an allowed match never
        reaches the reviewer in the worker's words. Halts as a decision when the scanner does not load: no screen, no review.
        Masking removes flagged phrases only: against an instruction no phrase matches, the reviewer treats the report as
        data and the orchestrator parses its verdict."""
        from scan import load
        scan, rel = load(), ".specs/steering/scan-allow.txt"
        if scan is None:
            raise Halt(1, NOSCAN, kind="decision", cause=escalation.ENVIRONMENT)
        r = _git(self.sandbox, "show", f"{self.base}:{rel}", errors=None)  # strict: a non-UTF-8 file raises, an "internal error" halt, fails closed
        try:
            allowed = scan.parse_allow(r.stdout) if r.returncode == 0 else []
        except re.error as e:
            raise Halt(1, f"{rel} at base has a bad re: line: {e}", kind="decision", cause=escalation.SPEC)
        except ValueError as e:  # a literal under scan_text.ALLOW_MIN characters
            raise Halt(1, f"{rel} at base: {e}", kind="decision", cause=escalation.SPEC)
        bad = {n for first, _, _, last in scan.scan(self.last_report, allowed) for n in range(first, last + 1)}
        # redact() keeps every "\n", and the text is NFKC as the phrase pass reads it; split on "\n" only: scan_text numbers lines
        # by "\n", splitlines() would also split on \r, \x85 and U+2028
        lines = scan.redact(self.last_report, allowed, KNOWN).split("\n")
        out = [MASK if i in bad else line for i, line in enumerate(lines, 1)]
        # the reviewer reads the delivered (NFKC) text, which the checks above never saw as such: a fullwidth "<!--" arrives as a
        # real one. Scan it as delivered, with no allow-list, and mask what it flags too
        late = {n for first, _, _, last in scan.scan("\n".join(out), []) for n in range(first, last + 1)}
        hit = bad | late  # one decision, one journal event, so report_table.py counts each review once
        if len(hit) > MASK_MAX:
            self.journal.write("withheld", file=name, lines=len(hit), reason="scan_text.py flags the implementer's report")
            return "Withheld: kit/scripts/scan_text.py flags this report; judge the patch alone.\n"
        if hit:
            self.journal.write("masked", file=name, lines=len(hit))
        return "\n".join(MASK if i in hit else line for i, line in enumerate(out, 1))

    def review(self):
        """Tier label, then the reviewer in a fresh detached worktree of the head. True when no complete blocker is left."""
        self.tier()
        adm = self.fresh_wt()
        patch = self.inputs / f"review-{self.round}.patch"
        patch.write_text(self.patch(self.base))
        genreport = self.inputs / f"review-{self.round}.report.md"  # last_report came through read_report: regular file, capped
        genreport.write_text(self.screened(genreport.name))
        scope = self.scope()
        quoted = self.blocker_rows if scope != FIRST else []
        text = self.dispatch("inspector", self.review_prompt, f"review-{self.round}", self.review_wt, runner=self.review_runner, base=self.base,
                             basewt=str(self.base_wt), patch=str(patch), genreport=str(genreport), author=ROUNDS[self.round][0],
                             passlist=self.done, depth=self.depth, scope=scope)
        self.untouched(adm)
        clean, self.reviewed = self.verdict(text, quoted), self.head
        return clean

    def fresh_wt(self):
        """The admin dir of a new detached worktree of the head at review_wt, which a box mounts read-only."""
        self.verify("before review")
        if self.review_wt.exists():
            _git(self.sandbox, "worktree", "remove", "--force", str(self.review_wt))
        r = _git(self.sandbox, "worktree", "add", "--detach", str(self.review_wt), self.head)
        adm = _git(self.review_wt, "rev-parse", "--absolute-git-dir").stdout.strip() if not r.returncode else ""
        if not adm:
            raise Halt(1, f"cannot create the reviewer worktree: {r.stderr.strip()}", kind="infra")
        self.inv["gitdir"], self.inv["work"] = self.gitstate(), sorted(p.name for p in self.work.iterdir())  # our own worktree add
        return adm

    def untouched(self, adm):
        st = _git(self.review_wt, "status", "--porcelain", "--ignored", adm=adm)
        if st.returncode or st.stdout.strip():
            raise Halt(1, "reviewer edited code", kind="tripwire")

    def verdict(self, text, quoted=()):
        """The review report's verdict, with one reformat dispatch (a retry, in its outbox) for a shape fault: feedback from the complete
        blockers, the rest to advisories.md. quoted: the last review's blockers a scoped re-review was asked about; one it neither
        lists again (a blocker row with its Location or Evidence) nor closes (a `- closed: <Location>` line) is an unconfirmed
        advisory row of this review, so it reaches the PR's table and the follow-up without a stop, and is quoted again to the
        next review. True when no complete blocker is left."""
        said = text  # the reviewer's own words: a reformat keeps the table, not the `closed` lines
        try:
            self.complexity, rows = parse_review(text)
        except Halt as h:  # parse_review raises review-shape only
            had = complete_blockers(text)
            text = self.dispatch("inspector", "reformat", f"review-{self.round}-reformat", None, True, runner=self.review_runner,
                                 fault=h.reason, old=text, shape=SHAPE)
            self.complexity, rows = parse_review(text)  # a second fault halts review-shape
            kept = sum(1 for _, c in rows if complete(c))
            if kept < had:  # guard: ORCH_SELFTEST_ONLY=o5
                raise Halt(1, f"the reformatted review holds {kept} complete blockers, the report held {had}", kind="review-shape")
        self.rows = [line for line, _ in rows]
        for _, c in rows:  # as kit/scripts/ready.py#check_review reads it: a blocker with a cell missing is an advisory
            if c[0] == "blocker" and not complete(c):
                self.journal.write("warning", message=f"review blocker at {c[1][:80] or '(no location)'} is an advisory: "
                                                      "Location, Evidence, Trigger or Consequence is empty")
        blockers = [line for line, c in rows if complete(c)]
        bare = lambda x: x.replace("`", "") or x  # noqa: E731  backticks only: kept, since "" would match any such cell (#763, #800)
        listed = {bare(x) for b in blockers for x in cells(b)[1:3]}
        closed = [m.strip().replace("`", "") for m in CLOSED.findall(said + "\n" + text)]  # backticks on either side are no mismatch (#763)
        # shortcut: an unaccounted blocker is an advisory, not a blocker (a forgotten `closed` line would cost a round and a stop);
        # keep it a blocker when a story review finds a defect a re-review dropped
        unconfirmed, ask = [], []
        for q in quoted:
            c = cells(q)
            loc = bare(c[1])
            if not {loc, bare(c[2])} & listed and not any(m == loc or m.startswith((loc + ":", loc + " ")) for m in closed):
                ask.append(q)
                self.journal.write("warning", message=f"review blocker at {c[1][:80]} is unconfirmed: the re-review neither listed nor closed it")
                unconfirmed.append("| " + " | ".join(["advisory", *c[1:5], f"{UNCONFIRMED} the re-review did not say it was closed. {c[5]}"]) + " |")
        self.rows += unconfirmed
        self.blocker_rows = blockers + ask  # the next review, if any, is asked about an unconfirmed one again
        seen = {tuple(cells(line)[:3]) for line in self.recorded()}  # Severity, Location and Evidence: a repeat is not written again
        advisories = [line for line, c in rows if not complete(c)] + unconfirmed
        new = [line for line in advisories if tuple(cells(line)[:3]) not in seen]
        if new:
            self.runs.mkdir(parents=True, exist_ok=True)
            with open(self.runs / "advisories.md", "a") as f:
                f.write(f"## Review at fix round {self.round}\n\n{HEADER}\n|---|---|---|---|---|---|\n" + "\n".join(new) + "\n\n")
        self.feedback = f"Review blockers, fix the root cause:\n{HEADER}\n" + "\n".join(blockers) if blockers else ""
        self.journal.write("review", round=self.round, blockers=len(blockers), advisories=len(advisories))
        return not blockers
