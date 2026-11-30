"""Evidence for #154. Usage: ev154.py before|after ORCH_DIR SANDBOX REPORT... --pr PR_MD
before: main's Foreman logic (board_queue.flagged on the whole report, pr.md block copied as is).
after: the branch's real TaskRun.screened() and gates_text(), with the sandbox's committed allow-list as the base."""
import subprocess
import sys
import types

mode, orch, sandbox, *rest = sys.argv[1:]
reports, pr = rest[:rest.index("--pr")], rest[rest.index("--pr") + 1]
sys.path.insert(0, orch)
sys.dont_write_bytecode = True


class Journal:
    def write(self, event, **kw):
        print(f"journal: {event} {kw}")


block = open(pr).read()
block = block[block.index("### Gates\n"):].split("\n\n")[0]
if mode == "before":
    from board_queue import flagged
    for path in reports:
        text = open(path).read()
        print(f"== {path.rsplit('/', 1)[-1]}")
        if flagged(text):
            Journal().write("withheld", file="review-0.report.md", reason="scan_text.py flags the implementer's report")
            print("reviewer gets: Withheld: kit/scripts/scan_text.py flags this report; judge the patch alone.")
        else:
            print("reviewer gets: the report unchanged")
    print("== pr.md ### Gates block (copied as is)\n" + block)
else:
    import task
    base = subprocess.run(["git", "-C", sandbox, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    for path in reports:
        text = open(path).read()
        print(f"== {path.rsplit('/', 1)[-1]}")
        me = types.SimpleNamespace(sandbox=sandbox, base=base, last_report=text, journal=Journal())
        out = task.TaskRun.screened(me, "review-0.report.md")
        changed = [(i, a, b) for i, (a, b) in enumerate(zip(text.split("\n"), out.split("\n")), 1) if a != b]
        print("reviewer gets: " + ("the report unchanged" if out == text else f"{len(changed)} line(s) changed"))
        for i, a, b in changed:
            print(f"  line {i}: {b}")
    print("== pr.md ### Gates block (gates_text)\n" + task.gates_text(block))
