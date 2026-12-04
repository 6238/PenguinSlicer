"""The once-a-minute line on how full the front server is (README-details.md, "The log" and
"Threads"), event `load`:

- `memory_bytes`: the process's resident memory, from the kernel (`VmRSS`), or None where
  the kernel does not say;
- `slices_followed`, and of them `slices_running` and `slices_waiting`, by the latest report
  pages see of each (`queued` is waiting; anything else, a slice whose sliced file is being
  stored among them, is running);
- `streams_open`, the pages' progress streams, and `connections_open`, those and the
  followings' own streams to the slice service together;
- `threads`, the threads of the process that serve (`PENGUIN_FRONT_THREADS`), and
  `threads_in_use`, the request threads busy (`InFlight`, the requests in flight: a
  progress stream holds one for as long as it is open) and the followings' threads, which
  are counted among them.
"""

import threading
from pathlib import Path

#: How often the line is written.
LOAD_LINE_S = 60
STATUS = Path("/proc/self/status")


def memory_bytes(status=STATUS):
    """The process's resident memory in bytes, or None when the kernel's account of the
    process cannot be read (a system without `/proc`)."""
    try:
        text = status.read_text()
    except OSError:
        return None
    for line in text.splitlines():
        if line.startswith("VmRSS:"):
            return int(line.split()[1]) * 1024
    return None


class InFlight:
    """The application, counting the requests in flight: from the web server's call to the
    close of the answer, which for a progress stream is its end. Each holds one of the web
    server's threads for that time, so this is the request threads busy, counted directly;
    the web server's own count of busy threads is all but those that have gone idle, which
    at start counts every thread not yet started.

    `apart(environ)`, when given, picks the requests also counted apart (`count_apart`): the
    connectors' requests, whose answers a stop lets be sent once the relay has stopped
    (server.py, `_send_connector_answers`)."""

    def __init__(self, app, apart=None):
        self._app = app
        self._apart = apart
        self._lock = threading.Lock()
        self._count = 0
        self._count_apart = 0

    def count(self):
        with self._lock:
            return self._count

    def count_apart(self):
        with self._lock:
            return self._count_apart

    def _add(self, by, apart):
        with self._lock:
            self._count += by
            if apart:
                self._count_apart += by

    def __call__(self, environ, start_response):
        apart = self._apart is not None and self._apart(environ)
        self._add(1, apart)
        try:
            answer = self._app(environ, start_response)
        except BaseException:
            self._add(-1, apart)
            raise
        return _Closing(answer, lambda: self._add(-1, apart))


class _Closing:
    """An answer's body, telling `done` once when the web server closes it."""

    def __init__(self, answer, done):
        self._answer = answer
        self._done = done
        self._closed = False

    def __iter__(self):
        return iter(self._answer)

    def close(self):
        if self._closed:
            return
        self._closed = True
        try:
            close = getattr(self._answer, "close", None)
            if close is not None:
                close()
        finally:
            self._done()


class Load:
    def __init__(self, *, follower, streams, threads, busy, log):
        self._follower = follower
        self._streams = streams
        self._threads = threads
        self._busy = busy
        self._log = log

    def fields(self):
        states = self._follower.states()
        waiting = states.count("queued")
        streams = self._streams.count()
        return {"memory_bytes": memory_bytes(), "slices_followed": len(states),
                "slices_running": len(states) - waiting, "slices_waiting": waiting,
                "streams_open": streams, "connections_open": streams + len(states),
                "threads": self._threads, "threads_in_use": self._busy() + len(states)}

    def write(self):
        self._log.write("load", **self.fields())
