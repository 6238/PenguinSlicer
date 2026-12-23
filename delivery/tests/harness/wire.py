"""The harness's end of the wire (docs/plans/2026-12-23-rust-connector-plan.md, "The wire"):
a connector's process, the commands sent to it, and the answers to its questions.

`Process.do` sends one command and reads the process's lines until that command is done. A
question found on the way is handed to its function in `answers`; that function may itself
call `do` (the stack rule: the inner command ends before the question is answered). An
exception out of such a function, `link_faults.ConnectorDied` above all, passes through
every open command: the question is never answered, and the process can only be ended.

A process is started by `python_connector()`, a fork of one Python that has the connector
imported already (python_build.py), or by `program(path)`, the Rust test build. Both take the
names of the faults to plant in it."""

import atexit
import collections
import functools
import json
import os
import select
import signal
import socket
import subprocess
import sys
import tempfile

#: The version of the wire this harness speaks.
WIRE = 1
#: The most commands open at once.
MOST_OPEN = 4
#: The questions a connector may ask with a lock held (the plan's stack rule): a command sent
#: before their answer could wait for that lock for ever.
NO_COMMAND_INSIDE = frozenset({'stop', 'answer_warning', 'ask_report', 'open_port',
                               'read_certificate', 'run_tool', 'own_address', 'system_opens',
                               'login'})
#: The longest the harness waits for one line of a process: no limit, since a process on a busy
#: computer is slow and not silent. A test of the rule gives a `guard_s` of its own.
GUARD_SECONDS = None

_BUILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'python_build.py')


class WireFault(AssertionError):
    """The process, or the harness, broke the rules of the wire."""


class ProcessEnded(WireFault):
    """The process ended without being told to."""


class ProcessSilent(WireFault):
    """The process said nothing for the guard's time, and was ended."""


# --- starting a process ----------------------------------------------------------------------

class _Forks:
    """The one Python that has everything imported, and forks a process for each connector."""

    def __init__(self):
        ours, its = socket.socketpair()
        self._socket = ours
        # A session of its own: a Ctrl-C at the terminal is pytest's, and its end closes the
        # socket, which ends this process and with it every connector's standard input.
        self._server = subprocess.Popen(
            [sys.executable, _BUILD, '--serve', str(its.fileno())],
            pass_fds=[its.fileno()], stdin=subprocess.DEVNULL, start_new_session=True)
        its.close()
        self._replies = ours.makefile('rb')

    def _asked(self, request, fds=()):
        socket.send_fds(self._socket, [json.dumps(request).encode() + b'\n'], fds)
        ready, _, _ = select.select([self._socket], [], [], GUARD_SECONDS)
        reply = self._replies.readline() if ready else b''
        if not reply:
            raise WireFault('the Python that forks the connectors is gone or silent')
        return json.loads(reply)

    def fork(self, faults, stdin, stdout, stderr):
        return self._asked({'fork': faults}, (stdin, stdout, stderr))['pid']

    def end(self, pid):
        """Kill the process if it still runs; its exit status (minus the signal's number for
        one ended by a signal)."""
        return self._asked({'end': pid})['status']

    def close(self):
        self._replies.close()
        self._socket.close()
        self._server.wait()


@functools.cache
def _forks():
    forks = _Forks()
    atexit.register(forks.close)
    return forks


def python_connector(*faults):
    """Starts the Python test build, with these faults planted (python_build.py, `FAULTS`)."""
    def start(stdin, stdout, stderr):
        forks = _forks()
        pid = forks.fork(faults, stdin, stdout, stderr)
        return lambda: forks.end(pid)
    return start


def program(*command):
    """Starts a program that speaks the wire."""
    def start(stdin, stdout, stderr):
        running = subprocess.Popen(command, stdin=stdin, stdout=stdout, stderr=stderr)

        def end():
            running.send_signal(signal.SIGKILL)         # nothing, once it was waited for
            return running.wait()
        return end
    return start


def named_program():
    """The path of the Rust test build in `PENGUIN_TEST_CONNECTOR`; None for the Python one."""
    chosen = os.environ.get('PENGUIN_TEST_CONNECTOR') or 'python'
    return None if chosen == 'python' else chosen


def chosen_connector(*faults):
    """The connector the tests run: `PENGUIN_TEST_CONNECTOR`, `python` (the default) or the
    path of a Rust test build; with these faults planted in it."""
    chosen = named_program()
    return python_connector(*faults) if chosen is None else program(chosen, *faults)


# --- the exchange ----------------------------------------------------------------------------

#: Every process not ended yet, for `end_all`.
_running = set()
#: The last processes of the test that runs, for `last_words`.
_of_this_test = collections.deque(maxlen=6)
#: How much of each process a failed test shows: its last lines, and so much of each.
LINES_SHOWN, CHARACTERS_SHOWN = 40, 400


def end_all():
    """End every process a test left running (tests/conftest.py, after each test)."""
    for process in list(_running):
        process.end()
    _of_this_test.clear()


def last_words():
    """What a failed test shows of its connectors, since a failure seen once on a busy machine
    may not come again (tests/conftest.py): how each stood and the last lines that passed."""
    return '\n'.join(
        f'-- connector {number} ({process.connector}): '
        + ('running' if process.status is None else f'ended, status {process.status}')
        + f', {process.exchanges} exchanges\n' + '\n'.join(process.passed)
        for number, process in enumerate(_of_this_test, 1))


class Process:
    """One connector's process. `answers` maps each question's name to a function given the
    question's fields and returning the answer's; `told(message)` is called with each `tell`
    but `hello`; `clock()` gives `(now, wall)`, which every command and answer carries;
    `events()` gives the printers' events since the last line, which go with the next one;
    `record(arrow, line)` with each line as it passed (`→` to the process, `←` from it)."""

    def __init__(self, start, *, answers, told=None, clock=lambda: (0.0, 0.0),
                 events=lambda: (), guard_s=GUARD_SECONDS, record=None):
        self.answers = answers
        self.told = told or (lambda message: None)
        self.clock = clock
        self.events = events
        self.guard_s = guard_s
        self.record = record
        self.connector = None                   # what `hello` says it is
        self.status = None                      # its exit status, once it ended
        self.exchanges = 0                      # how many times it was waited for
        self.passed = collections.deque(maxlen=LINES_SHOWN)     # its last lines, both ways
        self._open = []                         # the numbers of the commands not done
        self._asked = []                        # the questions not answered, by name
        self._commands = self._asks = 0
        self._unwound = False
        self._ended = False
        self._launch(start)
        _running.add(self)
        _of_this_test.append(self)

    def _launch(self, start):
        self._read = b''
        self._stderr = tempfile.TemporaryFile()
        stdin, self._to = os.pipe()
        self._from, stdout = os.pipe()
        try:
            self._end = start(stdin, stdout, self._stderr.fileno())
        finally:
            os.close(stdin)
            os.close(stdout)
        self._poll = select.poll()
        self._poll.register(self._from, select.POLLIN)

    # -- commands --------------------------------------------------------------------------

    def do(self, command, **fields):
        """Send a command, answer what the process asks meanwhile, and return its `done`."""
        if self._ended or self._unwound:
            raise WireFault(f'{command}: this connector is ended, or a question of it was '
                            'left without its answer')
        if len(self._open) >= MOST_OPEN:
            raise WireFault(f'{command}: {MOST_OPEN} commands are open already')
        if self._asked and self._asked[-1] in NO_COMMAND_INSIDE:
            raise WireFault(f'{command}: no command goes inside {self._asked[-1]}, which a '
                            'connector may ask with a lock held')
        self._commands += 1
        number = self._commands
        self._open.append(number)
        try:
            return self._carried_out({'do': command, 'n': number, **fields})
        except BaseException:
            self._unwound = True
            raise
        finally:
            self._open.pop()

    def _carried_out(self, command):
        """Send the command, answer what the process asks, and return its `done`."""
        self._send(command)
        while True:
            message = self.next_line()
            if 'tell' in message:
                self._tell(message)
            elif self.connector is None:
                raise WireFault(f'the first line is not hello: {message}')
            elif 'ask' in message:
                self._answer(message)
            elif message.get('done') == command['n']:
                return message
            else:
                raise WireFault(f'command {command["n"]} is open, and the process said {message}')

    def close(self):
        """The command `close`, sent with no question open: the process ends by itself,
        with status 0."""
        self.do('close')
        if self._line() is not None:
            raise WireFault('the process went on after close')
        if self.end() != 0:
            raise ProcessEnded(self._words(f'close ended it with status {self.status}'))

    def end(self):
        """End the process wherever it is, as a crash or a pulled plug does."""
        if not self._ended:
            self._ended = True
            _running.discard(self)
            self.status = self._ended_now()
        return self.status

    def _ended_now(self):
        status = self._end()
        os.close(self._to)
        os.close(self._from)
        return status

    # -- its lines -------------------------------------------------------------------------

    def _tell(self, message):
        if self.connector is None:
            if message['tell'] != 'hello' or message.get('wire') != WIRE:
                raise WireFault(f'the first line is not hello of wire {WIRE}: {message}')
            self.connector = message.get('connector')
        else:
            self.told(message)

    def _answer(self, message):
        self._asks += 1
        if message.get('n') != self._asks:
            raise WireFault(f'question {self._asks} came with another number: {message}')
        fields = {key: value for key, value in message.items() if key not in ('ask', 'n')}
        self._send({'answer': message['n'], **self._given(message['ask'], fields)})

    def _given(self, question, fields):
        """The answer to a question."""
        answer = self.answers.get(question)
        if answer is None:
            raise WireFault(f'the process asked an unknown question: {question} {fields}')
        self._asked.append(question)
        try:
            return answer(**fields) or {}
        finally:
            self._asked.pop()

    def _with_the_time(self, message):
        """The message with what every line to a connector carries: the clocks, the events."""
        message['now'], message['wall'] = self.clock()
        events = self.events()
        if events:
            message['events'] = events
        return message

    def _send(self, message):
        self.send_line(json.dumps(self._with_the_time(message)))

    def send_line(self, line):
        self.passed.append('→ ' + line[:CHARACTERS_SHOWN])
        if self.record is not None:
            self.record('→', line)
        data = line.encode() + b'\n'
        try:
            while data:
                data = data[os.write(self._to, data):]
        except BrokenPipeError:
            pass                                # it ended: the next read says how

    def next_line(self):
        """The next line, as the object it is; a process that ended by itself is a fault."""
        line = self._line()
        if line is None:
            self.end()
            raise ProcessEnded(self._words(f'the process ended by itself, status {self.status}'))
        said = line.decode('utf-8', 'replace')
        self.passed.append('← ' + said[:CHARACTERS_SHOWN])
        if self.record is not None:
            self.record('←', said)
        try:
            message = json.loads(line)
        except ValueError:
            message = None
        if not isinstance(message, dict):
            raise WireFault(f'not a line of the wire: {line[:300]!r}')
        return message

    def _line(self):
        """The next line, or None once the process closed its end."""
        while b'\n' not in self._read:
            self.exchanges += 1
            if not self._poll.poll(None if self.guard_s is None else self.guard_s * 1000):
                self.end()
                raise ProcessSilent(self._words(
                    f'the process said nothing for {self.guard_s:g} s and was ended'))
            data = os.read(self._from, 1 << 18)
            if not data:
                return None
            self._read += data
        line, _, self._read = self._read.partition(b'\n')
        return line

    def _words(self, what):
        self._stderr.seek(0)
        said = self._stderr.read().decode('utf-8', 'replace').strip()
        return f'{what}. Its standard error:\n{said or "(nothing)"}'


# --- the two ends agree ----------------------------------------------------------------------

def open_tick_and_close(start, home):
    """Start a connector in the settings folder `home`, let it make one pass with a relay that
    cannot be reached, and close it: what every connector can do, however much of it is built.
    What it says it is. The Rust project's own tests call this too, without this package's
    other modules, so it needs Python's standard library only."""
    with open(os.path.join(home, 'config.toml'), 'w', encoding='utf-8') as fh:
        fh.write('backend_url = "http://127.0.0.1:9"\n')
    process = Process(start, answers={'http': lambda **_request: {'failed': 'no_connection'}},
                      clock=lambda: (1000.0, 1766500000.0))
    try:
        process.do('open', wire=WIRE, home=str(home), code='ABCD2345', new_codes=[], rand=[0.5],
                   seconds={}, additions='at_once', points=[])
        process.do('tick')
        process.close()
    finally:
        process.end()
    return process.connector
