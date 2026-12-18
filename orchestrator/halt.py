"""The one exception a station raises to end a task: code 1 escalates (kind required), code 3 stops."""
import sys
sys.dont_write_bytecode = True
import escalation


class Halt(Exception):
    """Ends a task early: code 1 escalates to a human (worktrees kept as evidence), code 3 is a stop (cleaned up)."""
    def __init__(self, code, reason, kind=None, cause=None):
        if code == 1 and kind == "decision" and not cause:  # a test-time error; at run time task.halt_of makes it `unexpected`
            raise ValueError("a decision halt names its cause (escalation.CAUSES)")
        reason = escalation.clean(reason)  # every sink (terminal, journal, board, escalation.md) gets the same stripped text
        super().__init__(reason)
        self.code, self.reason, self.kind = code, reason, kind  # kind (a key of escalation.KINDS) is required for code 1
        self.cause = escalation.cause(kind, cause) if code == 1 else None  # whose fault: the given one, else the kind's
