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

Beside it, the early warning `memory-high` (the Sentry design's details, "Early warnings"):
once the resident memory reaches `MEMORY_HIGH_SHARE` of the container's limit, the cgroup's
`memory.max` (`memory_limit_bytes`), one `early_warning` line, not again while it stays
there; none where the limit cannot be read or is `max`.
"""

import threading
from pathlib import Path

#: How often the line is written.
LOAD_LINE_S = 60
STATUS = Path("/proc/self/status")
#: The container's memory limit, as the kernel's cgroup gives it.
MEMORY_MAX = Path("/sys/fs/cgroup/memory.max")
#: The share of that limit at which the memory warns.
MEMORY_HIGH_SHARE = 0.75


def memory_limit_bytes(path=MEMORY_MAX):
    """The container's memory limit in bytes, or None when it cannot be read or is `max`
    (none set)."""
    try:
        text = path.read_text().strip()
    except OSError:
        return None
    return int(text) if text.isdigit() and int(text) > 0 else None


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
    def __init__(self, *, follower, streams, threads, busy, log, status=STATUS,
                 memory_max=MEMORY_MAX):
        self._follower = follower
        self._streams = streams
        self._threads = threads
        self._busy = busy
        self._log = log
        self._status = status
        self._memory_max = memory_max
        self._memory_high = False

    def fields(self):
        states = self._follower.states()
        waiting = states.count("queued")
        streams = self._streams.count()
        return {"memory_bytes": memory_bytes(self._status), "slices_followed": len(states),
                "slices_running": len(states) - waiting, "slices_waiting": waiting,
                "streams_open": streams, "connections_open": streams + len(states),
                "threads": self._threads, "threads_in_use": self._busy() + len(states)}

    def write(self):
        fields = self.fields()
        self._log.write("load", **fields)
        memory, limit = fields["memory_bytes"], memory_limit_bytes(self._memory_max)
        high = memory is not None and limit is not None and memory >= MEMORY_HIGH_SHARE * limit
        if high and not self._memory_high:
            self._log.write("early_warning", warning="memory-high", subject="front",
                            share=round(memory / limit, 3), limit=limit, memory_bytes=memory)
        self._memory_high = high
