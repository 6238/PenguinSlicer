"""The connector's log file: the record, on the connector's own computer, of what happened
while `run` ran, including while the server could not be reached (that is why it is the
connector's and not the relay's).

Each line is written as `YYYY-MM-DD HH:MM:SS <line>`, in that computer's time, UTF-8, to
`connector.log` in the folder given. When a line would take the file past `max_bytes`, the
files move up one (`connector.log` becomes `connector.log.1`, and so on to `.4`, the oldest
going), so there are never more than `files` of them.

A log file must never stop the connector: a failure to write or to rotate is counted
(`failures`) and swallowed. The file is closed before each rotation, since on Windows an
open file cannot be renamed. When a rotation fails (another process holding a file), the
line is written all the same, until `connector.log` would pass twice `max_bytes`; past that,
lines are dropped and counted (`dropped`) until a rotation succeeds, so the files stay
bounded whatever holds them.

Only `run` makes one: `pair` and `status` write none, since two processes rotating one file
collide on Windows. Printer messages are never written here; they go to the relay alone.
"""

import os
import threading
import time

NAME = 'connector.log'
MAX_BYTES = 2_097_152
FILES = 5


class LogFile:
    def __init__(self, folder, wall, max_bytes=MAX_BYTES, files=FILES):
        self.folder = folder
        self.wall = wall
        self.max_bytes = max_bytes
        self.files = max(1, files)
        self.failures = 0
        self.dropped = 0
        self._file = None
        self._size = 0
        self._lock = threading.Lock()

    def _path(self, index):
        name = NAME if index == 0 else f'{NAME}.{index}'
        return os.path.join(self.folder, name)

    def write(self, line):
        """Write one line with its date and time. Never raises."""
        try:
            stamp = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(self.wall()))
            text = ' '.join(str(line).splitlines())
            data = f'{stamp} {text}\n'.encode('utf-8')
        except Exception:                   # noqa: BLE001  (a log line never stops anything)
            self.failures += 1
            return
        with self._lock:
            try:
                self._write(data)
            except Exception:               # noqa: BLE001
                self.failures += 1
                # The next line opens the file afresh, rather than trusting this handle.
                try:
                    self._close()
                except Exception:           # noqa: BLE001
                    pass

    def _open(self, truncate=False):
        """`connector.log` for appending, made mode 600 as the pairing code's own file is:
        `run` writes its screen lines here, the pairing code's among them. (On Windows the
        mode is ignored and the file is the user's as any other.)"""
        flags = os.O_WRONLY | os.O_CREAT | (os.O_TRUNC if truncate else os.O_APPEND)
        flags |= getattr(os, 'O_BINARY', 0)
        return os.fdopen(os.open(self._path(0), flags, 0o600), 'ab')

    def _write(self, data):
        if self._file is None:
            os.makedirs(self.folder, mode=0o700, exist_ok=True)
            self._file = self._open()
            self._size = self._file.tell()
        if self._size and self._size + len(data) > self.max_bytes:
            if not self._rotate() and self._size + len(data) > 2 * self.max_bytes:
                self.dropped += 1
                return
        self._file.write(data)
        self._file.flush()
        self._size += len(data)

    def _rotate(self):
        """Move each file up one, the oldest going, and begin `connector.log` afresh.
        Returns whether it worked; on a failure, `connector.log` is opened again as it is."""
        self._close()
        try:
            if self.files == 1:
                self._file = self._open(truncate=True)
                self._size = 0
                return True
            for index in range(self.files - 1, 0, -1):
                if os.path.exists(self._path(index - 1)):
                    os.replace(self._path(index - 1), self._path(index))
            rotated = True
        except OSError:
            self.failures += 1
            rotated = False
        self._file = self._open()
        self._size = self._file.tell()
        return rotated

    def _close(self):
        if self._file is not None:
            try:
                self._file.close()
            finally:
                self._file = None

    def close(self):
        """Close the file; a later line opens it again. Never raises."""
        with self._lock:
            try:
                self._close()
            except Exception:               # noqa: BLE001
                self.failures += 1
