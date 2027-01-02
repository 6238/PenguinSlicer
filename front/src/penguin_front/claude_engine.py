"""The plate engine as the front server sees it: one Node process, started with the front server,
that runs Claude's tools on the wizard's own code (contracts/plate-engine.md;
docs/specs/2027-01-01-claude-prints-design-details.md, "Engine messages").

- Each message is a 4-byte length, most significant byte first, a JSON head of that length, then the
  bytes the head's `bytes` lists by length. One thread reads what the process says and hands each
  message to its call; one writes, so that a call never waits for a process that does not read.
- `call` runs on the caller's own thread: it sends the call, makes each request the engine asks for,
  one after another, through the `ask` it is given, and gives the engine's `done`. It is ended
  after `CALL_S` with `TookTooLong`.
- When the process ends, the calls it held raise `EngineStopped`. It is started again at once, then
  with the waits of `retrying.py` until it has answered a call.
- The process is given no environment of the front server's: its keys are none of the engine's.

A line the process prints to standard error is a line of the log: an object of JSON as it is, its
event `claude_engine` unless it names another; anything else, `what` `said` with the text.
"""

import json
import os
import struct
import subprocess
import threading
import traceback
from collections import deque
from dataclasses import dataclass, field
from itertools import count

from .retrying import Waits
from .settings import CHECKOUT

#: The engine's program, beside the page's own code it runs.
MAIN = CHECKOUT / "wizard" / "engine" / "main.js"
#: The longest one call may take (*proposed*): a tool that takes a file must answer within 60 s.
CALL_S = 50
#: The longest one line of standard error is kept, in characters.
SAID_CHARS = 2000
_LENGTH = struct.Struct(">I")
#: Told to a call whose process has ended.
_ENDED = object()


class EngineStopped(Exception):
    """The process ended while it held the call."""


class TookTooLong(Exception):
    """The call was ended after its time."""


@dataclass
class Done:
    """The engine's answer to a call: `structured` the result; `pictures` `[({mime_type} or
    {format}, bytes)]`; `plate` `(document, [(sha256, units, bytes)])` when it changed; `wait`
    `{for, id, seen}`; `error` the refusal, `structured` then None."""
    structured: dict | None
    pictures: list = field(default_factory=list)
    plate: tuple | None = None
    wait: dict | None = None
    error: dict | None = None


def encode(head, bodies=()):
    """One message's bytes."""
    if bodies:
        head = {**head, "bytes": [len(body) for body in bodies]}
    text = json.dumps(head).encode()
    return b"".join((_LENGTH.pack(len(text)), text, *bodies))


def read_message(stream):
    """The next message of `stream` as (head, bodies), or None at its end."""
    length = _exactly(stream, _LENGTH.size)
    text = None if length is None else _exactly(stream, _LENGTH.unpack(length)[0])
    if text is None:
        return None
    head = json.loads(text)
    bodies = []
    for size in head.pop("bytes", ()):
        body = _exactly(stream, size)
        if body is None:
            return None
        bodies.append(body)
    return head, bodies


def _exactly(stream, size):
    data = stream.read(size)
    return data if len(data) == size else None


class _Waited:
    """Something one thread waits for on the front server's clock and another tells."""

    def __init__(self, clock):
        self._clock = clock
        self._told = threading.Event()
        self._messages = deque()

    def tell(self, message):
        self._messages.append(message)
        self._told.set()
        self._clock.wake()

    def next(self, until):
        """The next thing told, or None once the clock has passed `until`."""
        while True:
            self._told.clear()
            if self._messages:
                return self._messages.popleft()
            left = until - self._clock.now()
            if left <= 0:
                return None
            self._clock.sleep(left, self._told)


class _Process:
    """One run of the program: its two pipes, the calls it holds, and the threads beside it."""

    def __init__(self, command, log):
        self._log = log
        self.calls = {}
        self.answered = False
        self._lock = threading.Lock()
        self._said = threading.Condition()
        self._out = deque()
        self.proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, env={},
                                     start_new_session=True)     # a Ctrl-C is the front server's
        self._threads = [threading.Thread(target=run, name="claude-engine", daemon=True)
                         for run in (self._write, self._errors)]
        for thread in self._threads:
            thread.start()

    def send(self, head, bodies=()):
        with self._said:
            self._out.append(encode(head, bodies))
            self._said.notify()

    def close(self):
        """Ask the process to end: its standard input ends."""
        with self._said:
            self._out.append(None)
            self._said.notify()

    def _write(self):
        while True:
            with self._said:
                self._said.wait_for(lambda: self._out)
                message = self._out.popleft()
            try:
                if message is None:
                    self.proc.stdin.close()
                    return
                self.proc.stdin.write(message)
                self.proc.stdin.flush()
            except (OSError, ValueError):
                return                       # the process has ended: its reader says so

    def _errors(self):
        for line in self.proc.stderr:
            text = line.decode("utf-8", "replace").rstrip("\n")
            try:
                said = json.loads(text)
            except ValueError:
                said = None
            if not isinstance(said, dict):
                said = {"what": "said", "detail": text[:SAID_CHARS]}
            self._log.write(said.pop("event", "claude_engine"), **said)

    def hold(self, number, waited):
        with self._lock:
            if self.calls is None:
                return False
            self.calls[number] = waited
            return True

    def drop(self, number):
        with self._lock:
            if self.calls is not None:
                self.calls.pop(number, None)

    def held(self, number):
        with self._lock:
            return None if self.calls is None else self.calls.get(number)

    def ended(self):
        """Wait for the process's end and give (the calls it held, the most memory it took, in
        MB)."""
        _pid, status, usage = os.wait4(self.proc.pid, 0)
        self.proc.returncode = os.waitstatus_to_exitcode(status)
        self.close()
        for thread in self._threads:
            thread.join()
        for pipe in (self.proc.stdin, self.proc.stdout, self.proc.stderr):
            try:
                pipe.close()
            except OSError:                  # bytes it never read
                pass
        with self._lock:
            held, self.calls = self.calls, None
        return list(held.values()), round(usage.ru_maxrss / 1024)


class Engine:
    """The plate engine: `start`, `tools`, `call`, `stop`."""

    def __init__(self, command, *, clock, log):
        self._command = [str(word) for word in command]
        self._clock = clock
        self._log = log
        self._numbers = count(1)
        self._ready = threading.Condition()
        #: The process that is ready to take calls, or None.
        self._process = None
        self._tools = None
        self._waiting = []
        self._stop = threading.Event()
        self._running = None
        self._ended = threading.Event()
        self._thread = None

    def start(self):
        self._thread = threading.Thread(target=self._run, name="claude-engine", daemon=True)
        self._thread.start()

    def _run(self):
        waits, at_once = Waits(), True
        try:
            while not self._stop.is_set():
                if self._one():
                    waits.reset()
                    at_once = True
                if at_once:
                    at_once = False
                elif self._clock.sleep(waits.take(), self._stop):
                    return
        finally:
            self._ended.set()
            self._clock.wake()

    def _one(self):
        """Run the process once, from its start to its end; whether it answered a call."""
        began = self._clock.now()
        try:
            process = _Process(self._command, self._log)
        except OSError as exc:
            self._log.write("claude_engine", what="not_started",
                            detail=f"{type(exc).__name__}: {exc}")
            return False
        with self._ready:
            self._running = process
            if self._stop.is_set():
                process.close()
        fault = None
        try:
            while (message := read_message(process.proc.stdout)) is not None:
                self._take(process, *message, began)
        except Exception as exc:             # what it says cannot be read: nothing after it can be
            fault = "".join(traceback.format_exception(exc))
            process.proc.kill()
        with self._ready:
            self._process = None
        held, memory = process.ended()
        self._log.write("claude_engine", what="stopped", ms=self._ms(began), calls=len(held),
                        memory_mb=memory, exit_code=process.proc.returncode,
                        **({"trace": fault} if fault else {}))
        for waited in held:
            waited.tell(_ENDED)
        return process.answered

    def _take(self, process, head, bodies, began):
        if head["kind"] == "ready":
            with self._ready:
                self._process, self._tools = process, head["tools"]
                waiting, self._waiting = self._waiting, []
            self._log.write("claude_engine", what="started", ms=self._ms(began),
                            code=head.get("code"))
            for waited in waiting:
                waited.tell(True)
            return
        waited = process.held(head["call"])
        if waited is not None:               # a call given up is spoken of no more
            waited.tell((head, bodies))

    def _ms(self, began):
        return round((self._clock.now() - began) * 1000)

    def _until_ready(self, until):
        """The process that takes calls, once there is one, or None once the clock has passed
        `until`."""
        while True:
            waited = _Waited(self._clock)
            with self._ready:
                if self._process is not None:
                    return self._process
                self._waiting.append(waited)
            if waited.next(until) is None:
                with self._ready:
                    if waited in self._waiting:
                        self._waiting.remove(waited)
                    return self._process

    def tools(self, wait_s=0):
        """The tools' definitions as the engine gave them, kept while it starts again; None when
        it has never been ready and is not within `wait_s`."""
        with self._ready:
            if self._tools is not None:
                return self._tools
        self._until_ready(self._clock.now() + wait_s)
        with self._ready:
            return self._tools

    def call(self, tool, input, user, *, ask, part, plate=None, files=()):
        """Run `tool` and give its `Done`. `ask(method, path, headers, body)` makes one request of
        the engine's and gives (status, headers, body); `part(sha256, units)` gives a part's bytes of
        the call's plate in the same form; `files` is `[(name, sha256, bytes)]`. Raises
        `EngineStopped` or `TookTooLong`."""
        until = self._clock.now() + CALL_S
        process = self._until_ready(until)
        if process is None:
            raise TookTooLong()
        number, waited = next(self._numbers), _Waited(self._clock)
        if not process.hold(number, waited):
            raise EngineStopped()
        head = {"kind": "call", "call": number, "tool": tool, "input": input, "user": user}
        if plate is not None:
            head["plate"] = plate
        if files:
            head["files"] = [{"name": name, "sha256": digest} for name, digest, _data in files]
        try:
            process.send(head, [data for _name, _digest, data in files])
            while True:
                told = waited.next(until)
                if told is _ENDED:
                    raise EngineStopped()
                if told is None:
                    process.send({"kind": "end", "call": number})
                    raise TookTooLong()
                said, bodies = told
                if said["kind"] == "done":
                    process.answered = True
                    return _done(said, bodies)
                if said["kind"] == "part":
                    answer = part(said["sha256"], said["units"])
                else:
                    answer = ask(said["method"], said["path"], said["headers"],
                                 bodies[0] if bodies else b"")
                status, headers, body = answer
                process.send({"kind": "answer", "call": number, "request": said["request"],
                              "status": status, "headers": headers}, [body] if body else [])
        finally:
            process.drop(number)

    def stop(self, bound_s=None):
        """Ask the process to end and wait for it, for at most `bound_s`; past it the process is
        killed. Gives whether it ended by itself."""
        with self._ready:
            self._stop.set()
            running = self._running
        self._clock.wake()
        if self._thread is None:
            return True
        if running is not None:
            running.close()
        if bound_s is None:
            self._ended.wait()
            return True
        if self._ended.is_set() or self._clock.sleep(bound_s, self._ended):
            return True
        running.proc.kill()
        self._ended.wait()
        return False


def _done(said, bodies):
    bodies = iter(bodies)
    pictures = [(picture, next(bodies)) for picture in said.get("pictures") or ()]
    plate = said.get("plate")
    if plate is not None:
        plate = (plate["document"], [(part["sha256"], part["units"], next(bodies))
                                     for part in plate.get("new_parts") or ()])
    return Done(structured=said.get("structured"), pictures=pictures, plate=plate,
                wait=said.get("wait"), error=said.get("error"))
