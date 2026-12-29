#!/usr/bin/env python3
"""The organizer's story PR and retro input (v210 task 4), mixed into organize.Organizer: the draft story PR from orch/<f>/integration
to the default branch once that branch is ahead, its scripted sections once every task but the story-PR task is ticked, and one
retro input comment. It never marks the PR ready, merges it or pushes to the default branch: the final review and the merge are
people's (final-pr.md steps 5 and 6)."""
import sys
sys.dont_write_bytecode = True
import re
from collections import Counter
from datetime import datetime

import escalation
import core
from kitload import kit
from record import fill
from resume import ESCALATED
from scan import pr_text
from task_loop import RELEASE, Held

FILLED = "<!-- specter:story-filled -->"  # added to the story PR body once its scripted sections are filled: the stage is then review
AT = "<!-- specter:story-tip {} -->"  # beside FILLED when the final step is on (v510): the tip the sections were filled at
SECTION = "<!-- story:section1 -->"  # spec_station.SECTION: around section 1's draft in the spec PR body
LATER, SESSION = "- (filled once every task but the story-PR task is merged)", "- (the session writes this at the final review)"
TITLES = {"3": "What changed, wave by wave", "4": "Decisions taken along the way", "6": "Risks and known limits", "8": "Cost and wall time"}
END = {"pushed": "0", "escalated": "1", "stopped": "3"}  # a run's closing journal event, read as its exit code


def five(story):
    """#806: a `Spec:` story has no spec PR to take section 1 from, so it is pr_body.py's skeleton of the five parts check reads, the
    User story's lines under For you (check reads a label's text up to the next label); every other slot stays the skeleton's
    placeholder, which check names until the session fills it."""
    parts = kit("pr_body").skeleton().split("\n\n### Evidence")[0]
    return re.sub(r"(?m)^(- \*\*For you:\*\*) <[^>\n]*>$", lambda m: m[1] + "\n\n" + "\n".join(story), parts, count=1).splitlines()


def put(body, k, title, text):
    """body with section k (`## <k>. ...`) replaced by text, added at the end when it has none."""
    new = f"## {k}. {title}\n{text}\n\n"
    body, hit = re.subn(rf"(?ms)^## {k}\. [^\n]*\n.*?(?=^## |^<!-- specter:bot |\Z)", lambda _: new, body, count=1)
    return body + ("" if hit else f"\n\n{new}")


def hours(a, b):
    """Hours from GitHub timestamp a to b, one decimal; "?" when either is missing or malformed."""
    try:
        t0, t1 = (datetime.strptime(x, "%Y-%m-%dT%H:%M:%SZ") for x in (a, b))
    except (TypeError, ValueError):
        return "?"
    return f"{(t1 - t0).total_seconds() / 3600:.1f}"


class StoryPR:
    """Needs the organizer's plat, journal, human(), ours(), pr(), save(), tip(), journals(), cost(), tip_gates(), follow_up() and
    story_end()."""

    def screen(self, s, text):
        out = pr_text(text)  # agent text (titles, the spec's section 1) and anything edited on the platform since: screened before it posts
        if not out:
            raise Held(s.n, "kit/scripts/scan_text.py did not load: the story PR text cannot be screened", "infra",
                       f"fix the kit, {RELEASE}")
        return out[0]

    def story_pr(self, s, f):
        """[REQ-V210-10] The story PR in the marker: the marker's, else the bot's open PR from orch/<f>/integration, else a new draft
        once that branch is ahead of the default branch (after the spec merge, or a `Spec:` story's first task merge); else none."""
        integ = f"orch/{f}/integration"
        if s.m.get("story_pr"):
            return self.redraft(f, s.m["story_pr"])  # v510: a story that goes on is not ready
        base = self.plat.default_branch()
        if not base:  # an empty remote: nothing for the integration branch to be ahead of
            return
        p = next((p for p in self.plat.prs("number,state,author,baseRefName", "--head", integ)
                  if p.get("state") == "OPEN" and p.get("baseRefName") == base and self.ours(p)), None)
        if p is None:
            tip, main = self.plat.fetch(f"refs/heads/{integ}"), self.plat.fetch("HEAD")
            ahead = core._git(self.plat.owned(), "rev-list", "--count", f"{main}..{tip}").stdout.strip() if tip and main else ""
            if ahead in ("", "0"):  # guard: ORCH_SELFTEST_ONLY=o33
                return
            file = self.plat._body(self.draft(s, f, tip), "story-pr", f"key={f} issue={s.n}")
            r = self.plat.gh("pr", "create", "--draft", "--head", integ, "--base", base, "--title", self.screen(s, f"story: {f} (#{s.n})"),
                             "--body-file", str(file))
            num = re.search(r"/pull/(\d+)$", r.stdout.strip())
            if r.returncode or not num:
                raise Held(s.n, f"gh pr create of the story PR failed (exit {r.returncode}): {r.stderr.strip()[-200:]}", "infra",
                           f"rerun; a PR opened anyway is found by its head, {RELEASE}")
            self.journal.write("story_pr_opened", issue=s.n, feature=f, url=r.stdout.strip())
            p = {"number": int(num[1])}
        s.m["story_pr"] = str(p["number"])
        self.save(s)

    def draft(self, s, f, tip):
        """final-pr.md's template: section 1 from the spec PR's markers (a `Spec:` story: five(), its User story under For you, masked), the scripted
        sections waiting for close(), the rest for the final review; screened, then the fill markers added."""
        if s.m.get("spec_pr"):
            parts = ((self.pr(f"orch/{f}/spec", s.m["spec_pr"], "number,body") or {}).get("body") or "").split(SECTION)
            sec = parts[1].strip("\n").splitlines() if len(parts) == 3 else []
        else:
            r = core._git(self.plat.owned(), "show", f"{tip}:.specs/features/{f}/requirements.md")
            sec = escalation.section("" if r.returncode else r.stdout, "User story")
            sec = sec and five(sec)
        one = "\n".join(sec) if sec else "Withheld: kit/scripts/scan_text.py flags it or did not load." if sec is None else SESSION
        text = "\n\n".join([f"Draft story PR for #{s.n}, opened by the organizer: the maintainer merges it after the final review.",
                            f"## 1. What it does and for whom\n{one}", f"## 2. Goal and end state\n{SESSION}", f"## 3. {TITLES['3']}\n{LATER}",
                            f"## 4. {TITLES['4']}\n{LATER}", f"## 5. Where to look\n{SESSION}", f"## 6. {TITLES['6']}\n{LATER}",
                            f"## 7. Evidence, gates and review\n### Evidence\n{SESSION}"])
        return f"{self.screen(s, text)}\n\n{fill()[0]}\n### Gates\n{SESSION}\n{fill()[1]}\n\n## 8. {TITLES['8']}\n{LATER}"

    def close(self, s, f):
        """[REQ-V210-10] Every task but the story-PR task ticked or merged (v490: close_tick ticks the merged ones first): the tip gated at its head
        (tip_gates, REQ-V260-07; not green holds, nothing filled), the story's follow-up issue (follow_up, REQ-V270-08: its line goes in section 6, a
        failure is a line, never a hold), sections 3, 4, 6 and 8 of the story PR rewritten (gh pr edit), the filled marker added, then the retro
        input. Sections 1, 2, 5 and 7, the review and `pr ready` stay with the session; the Gates block is the one tip_gates posted."""
        pr = s.m.get("story_pr") and self.pr(f"orch/{f}/integration", s.m["story_pr"], "number,body,createdAt")
        if not pr:
            raise Held(s.n, f"every task is ticked but there is no story PR: orch/{f}/integration is not ahead of the default branch", "unexpected",
                       f"check where the tasks were merged, {RELEASE}")
        self.close_tick(s, f)  # v490: merged tasks still unticked get their tick first, so the gated and filled tip carries it
        tip = self.tip(s, f)[1]
        self.tip_gates(s, f, pr["number"], tip)  # first: the fill below describes the tip that was gated
        follow = self.follow_up(s, f, tip)  # before the fill, so section 6 can carry its link
        main, landed = self.plat.fetch("HEAD"), self.merged(f)
        rec = re.compile(rf"^<!-- specter:\w+ obj=(escalation (?:task={re.escape(f)}/\d+ run=\S+)|organize key={s.n}(?:-holds)?) -->$", re.M)
        link = lambda c: c.get("html_url") or f"#{s.n}, comment {c.get('id')}"
        records = [f"- {m[1]}: {link(c)}" for c in self.plat._list(f"issues/{s.n}/comments?per_page=100") if self.plat.is_our_bot(c.get("user"))
                   for m in rec.finditer(c.get("body") or "")]
        cut, file = [], None
        # the pinned diff format of guards.py: a user's diff.noprefix or diff.mnemonicPrefix, or a quoted non-ASCII name, hides no line
        diff = core._git(self.plat.owned(), "-c", "core.quotePath=false", "diff", "--no-color", "--src-prefix=a/", "--dst-prefix=b/", "-U0", main, tip)
        for line in diff.stdout.splitlines():
            if line.startswith("+++ "):
                file = line[6:].removesuffix("\t") if line.startswith("+++ b/") else None  # git appends a tab to a name with a space
            elif line.startswith("+") and "shortcut:" in line and file:
                cut.append(f"- {line[line.index('shortcut:'):].strip()} ({file})")
        spent = sum(map(self.cost, self.journals(s, f)))
        new = {"3": [f"- Task {n}: {p.get('title') or ''} (#{p['number']})" for n, p in landed] or ["- None merged"],
               "4": records or ["- None: no release or hold on the picked issue"], "6": (cut or ["- None added"]) + [follow],
               "8": [f"- cost: {spent:.2f} USD (the local journals of this story's runs)",
                     f"- wall time: {hours(s.at, pr.get('createdAt'))} h from the pick to this PR"]}
        body = re.sub(r"(?m)^<!-- specter:story-(?:filled|tip \w+) -->\n?", "", pr.get("body") or "")  # a fill of an older tip (v510)
        for k, lines in new.items():
            body = put(body, k, TITLES[k], self.screen(s, "\n".join(lines)))
        self.retro_input(s, f, pr, landed, spent)  # before the fill: FILLED is the commit marker (tip_stage), a crash must leave the retro to a rerun
        out = self.plat.dir / "story.md"
        out.write_text(body.rstrip("\n") + f"\n{FILLED}\n" + (AT.format(tip) + "\n" if self.cfg.get("final") else ""))
        r = self.plat.gh("pr", "edit", str(pr["number"]), "--body-file", str(out))
        if r.returncode:
            raise Held(s.n, f"gh pr edit of the story PR failed (exit {r.returncode})", "infra", f"rerun, {RELEASE}")
        self.story_end(s, f)  # after the fill: a failure here leaves stage review, which retries it (operations.py, REQ-V260-08)
        print("the story PR is filled; the next pass starts the final step" if self.cfg.get("final") else "waiting: final review")

    def retro_input(self, s, f, pr, landed, spent):
        """One comment (edited in place) of numbers for the session's retro.md, read from the journals and the platform: no agent."""
        runs = {}
        for ev in self.journals(s, f):
            st = next((e for e in ev if e.get("event") == "task_start" and e.get("feature") == f), None)
            if st:
                runs.setdefault(st.get("n"), []).append(ev)
        rows = []
        for n in sorted(runs, key=str):
            evs = runs[n]
            codes = [next((END[e["event"]] for e in reversed(ev) if e.get("event") in END), "?") for ev in evs]
            rounds = sum(max([e["round"] for e in ev if e.get("event") == "review" and type(e.get("round")) is int] or [0]) for ev in evs)
            esc = Counter(str(e.get("rung")) for ev in evs for e in ev if e.get("event") == "escalated")
            rows.append(f"| {n} | {len(evs)} | {', '.join(codes)} | {rounds} | {sum(map(self.cost, evs)):.2f} | "
                        f"{', '.join(f'{r}: {c}' for r, c in sorted(esc.items())) or 'none'} | {sum(e.get('event') == 'released' for ev in evs for e in ev)} |")
        under = [str(n) for n in sorted(runs, key=str)  # [REQ-V520-03] the Planner's fix round ran: a seat or a lens has its own role
                 if any(e.get("event") == "dispatch" and e.get("role") == "planner" for ev in runs[n] for e in ev)]
        spec = s.m.get("spec_pr") and self.pr(f"orch/{f}/spec", s.m["spec_pr"], "number,mergedBy")
        merges = int(bool(spec and self.human({"actor": spec.get("mergedBy")})))
        removed = lambda ev: sum(e.get("event") == "unlabeled" and (e.get("label") or {}).get("name") == ESCALATED and self.human(e) for e in ev)
        rel = removed(s.ev) + sum(removed(self.plat.events(p["number"])) for _, p in landed)
        text = ("Retro input: numbers read from the journals and the platform, for the session's retro.md; it decides nothing.\n\n"
                "| Task | Runs | Exit codes | Fix rounds | Cost (USD) | Escalations by rung | Releases |\n|---|---|---|---|---|---|---|\n"
                + ("\n".join(rows) or "| none | 0 | | 0 | 0.00 | none | 0 |")
                + f"\n\n- under-specified (needed the Planner's fix round): {('tasks ' + ', '.join(under)) if under else 'none'}"
                + f"\n- lead time, pick to story PR: {hours(s.at, pr.get('createdAt'))} h\n"
                f"- maintainer touches: {1 + merges + rel} (the pick, {merges} spec merge, {rel} removals of specter:escalated)\n"
                f"- total cost: {spent:.2f} USD (local journals only)")
        key = f"key={s.n}-retro"
        self.plat.post_comment(s.n, "organize", key, self.screen(s, text), self.plat.find_comment(s.n, "organize", key))
