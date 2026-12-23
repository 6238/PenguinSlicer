"""How the joined suite waits.

A test waits for an event (a line a server writes, a report on a progress stream, a process
ending), with no limit of time: on a slow machine it comes late, and the test passes late. What an
event rules out, a process that ended first or a stream that closed, fails the wait at once. A
test in which nothing can move any more is ended by test_support/slow_and_stuck.py, which prints
what was waited for and does not judge it by how long it took.
"""

from slow_and_stuck import waiting_for


def seen_last(what, seen):
    """For `waiting_for` and a failure: `what`, and the last things seen, read when it is asked."""
    def text():
        lines = "\n".join(f"  {item!r}" for item in list(seen)[-20:])
        return f"{what}\nlast seen:\n{lines or '  nothing'}"
    return text


__all__ = ["seen_last", "waiting_for"]
