"""`InProcess`: the Python test build (python_build.py) in the test's own process, with no
process and no pipe, for the tests that run hundreds of connectors (the random sequences). The
questions, the answers, the clocks and the events are those of the wire, passed by a call; so is
the rule of which command goes inside which question.

What a process shows and this does not: that a killed connector leaves only its files behind (a
death here unwinds the connector's code, whose questions meanwhile get no answer), and that it
never reads the real clock. The tests that start a process show both, test_fixed_sequences.py
among them with sequences of the same kind; test_harness.py holds the two forms to each other."""

from harness import python_build, wire
from harness.connector import Connector


def chosen_connector():
    """The connector for a test of random sequences: the Python one in this process, or the Rust
    test build, whose process costs little to start."""
    named = wire.named_program()
    return InProcess if named is None else wire.program(named)


class _Unwound(BaseException):
    """What the harness did for a question raised: the connector is dead from there on."""


class _Calls(python_build.Wire):
    """The connector's end of the wire, calling the harness's (`process`)."""

    def __init__(self, process):
        super().__init__()
        self._process = process
        #: What a question raised in the harness, which the test gets, whatever the connector's
        #: code made of it on the way.
        self.raised = None

    def tell(self, what, **fields):
        if self.raised is None:
            self._process.told({'tell': what, **fields})

    def ask(self, what, **fields):
        if self.raised is not None:
            raise _Unwound()
        try:
            answer = self._process.answered(what, fields)
        except BaseException as error:
            self.raised = error
            raise _Unwound() from error
        return self.heard(answer)


class InProcess(Connector):
    """A `Connector` that is no process."""

    def _launch(self, _start):
        self._calls = _Calls(self)
        self._build = python_build.Build(self._calls, ())
        self.connector = 'python'

    def _carried_out(self, command):
        self.exchanges += 1
        self._calls.heard(self._with_the_time(command))
        try:
            done = self._calls.commands[command['do']](command)
        except _Unwound:
            pass
        if self._calls.raised is not None:
            raise self._calls.raised
        return {'done': command['n'], **(done or {})}

    def answered(self, question, fields):
        self.exchanges += 1
        return self._with_the_time(dict(self._given(question, fields)))

    def _ended_now(self):
        """Put back what it changed outside itself, and let go what its end would."""
        for module, name, before in reversed(self._build.changed):
            setattr(module, name, before)
        if self._build.lock is not None:
            self._build.lock.release()
        return 0
