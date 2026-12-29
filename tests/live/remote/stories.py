"""Two made-up stories in the test factory's journal, each in a repository of its own."""
import json
import time
from pathlib import Path

folder = Path.home() / ".specter-run" / "journal"
folder.mkdir(parents=True)
t = time.time() - 60
for i, (repo, issue, text) in enumerate((("example/shop", 204, "SHOPSTORY refunds"), ("example/bank", 7, "BANKSTORY loans"))):
    events = [{"event": "up_next", "repo": repo, "picks": [{"issue": issue, "title": text, "at": None, "why": "next"}]},
              {"event": "organize_stage", "issue": issue, "repo": repo, "stage": "tasks", "step": text, "feature": f"v{i + 1}00-made-up"}]
    run = time.strftime("%Y%m%dT%H%M%S", time.gmtime(t + i)) + f"-{i + 1}"
    lines = [json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t + i)), "run": run, **e}) for e in events]
    (folder / f"{run}.jsonl").write_text("\n".join(lines) + "\n")
