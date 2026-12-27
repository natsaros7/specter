#!/usr/bin/env python3
"""The story's one follow-up issue (v270 task 4, REQ-V270-08), mixed into organize.Organizer: at stage close, after the tip is
gated and before the fill, the orchestrator's own kit/scripts/inspection.py follow-up assembles it from the PRs merged into
orch/<f>/integration and the requirements' Out of scope at the tip. Task runs file none. Named follow_up, not inspection: kitload
puts kit/scripts first on sys.path, where the kit's inspection.py would shadow a module of that name."""
import sys
sys.dont_write_bytecode = True
import json
import subprocess
from pathlib import Path

import core
from platform_gh import PlatformError
from record import FOLLOW_UP

INSPECTION = Path(__file__).resolve().parent.parent / "kit" / "scripts" / "inspection.py"  # the orchestrator's own copy, never the project's
TIMEOUT = 60  # seconds for the child: one paged REST list, a few hundred PRs


class Inspection:
    """Needs the organizer's plat, journal and screen()."""

    def follow_up(self, s, f, tip):
        """The section 6 line. Count 0: none. Else one issue (marker `follow-up story=<f>`), created once; on a rerun its body stays
        as filed (Platform.api refuses a PATCH of an issue) and one bot comment on it (`follow-up-update story=<f>`) holds the current
        list, edited in place. Title, body and comment are screened as the story PR is. A failure is a line and a journal event, never
        a hold: the maintainer's final review goes on."""
        integ, req = f"orch/{f}/integration", f".specs/features/{f}/requirements.md"
        args = ["follow-up", "--repo", self.plat.repo, "--integration", integ, "--feature", f, "--requirements"]
        try:
            shown = core._git(self.plat.owned(), "show", f"{tip}:{req}", errors=None)
            if shown.returncode:
                raise ValueError(f"git show {tip[:12]}:{req} failed")
            local = self.plat.dir / "follow-up-requirements.md"
            local.write_text(shown.stdout)
            r = subprocess.run([sys.executable, "-I", "-B", str(INSPECTION), *args, str(local), "--json"], cwd=self.plat.dir,
                               env=self.plat._env(), capture_output=True, text=True, timeout=TIMEOUT)
            if r.returncode:
                raise ValueError(f"inspection.py exited {r.returncode}: {(r.stderr.strip().splitlines() or [''])[-1][:160]}")
            got = json.loads(r.stdout)
            count, title, body = int(got["count"]), str(got["title"]), str(got["body"])
            if not count:
                return "- follow-up: none"
            key, found = f"story={f}", self.plat.find_issue(FOLLOW_UP, "follow-up", f"story={f}")
            if found:
                n = found["number"]
                self.plat.post_comment(n, "follow-up-update", key, self.screen(s, body), self.plat.find_comment(n, "follow-up-update", key))
                url = found["html_url"]
            else:
                url = self.plat.create_issue(self.screen(s, title), self.screen(s, body), FOLLOW_UP, "follow-up", key)
            return f"- follow-up: {url} ({count} items)"
        except (OSError, ValueError, KeyError, TypeError, UnicodeError, subprocess.TimeoutExpired, PlatformError) as e:
            why = (f"inspection.py ran past {TIMEOUT} s" if isinstance(e, subprocess.TimeoutExpired)  # its str is the argv: local paths
                   else " ".join(str(e).split())[:200] or type(e).__name__)
            self.journal.write("follow_up_failed", issue=s.n, feature=f, why=why)
            return (f"- follow-up: not filed ({why}); run python3 .specs/kit/scripts/inspection.py {' '.join(args)} {req}, "
                    "then file its output with track.py file")
