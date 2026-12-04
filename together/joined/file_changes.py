"""A wait on a change of a file, told by the kernel (Linux's inotify), so that a test waiting
for a line in a file another process writes waits on that event, never on a duration.

`FileChanges(parent, folder)` watches `folder` for any file written, made or moved in, and
`parent` for `folder` itself being made (a log folder that does not exist until the process
writes its first line). `wait(seconds)` returns True at the next change, False when `seconds`
pass with none: the backstop's, never a wait to see whether something has happened.
"""

import ctypes
import os
import select

IN_MODIFY = 0x00000002
IN_CLOSE_WRITE = 0x00000008
IN_MOVED_TO = 0x00000080
IN_CREATE = 0x00000100
IN_NONBLOCK = os.O_NONBLOCK
IN_CLOEXEC = 0o2000000
WATCHED = IN_MODIFY | IN_CLOSE_WRITE | IN_MOVED_TO | IN_CREATE

_libc = ctypes.CDLL(None, use_errno=True)


class FileChanges:
    def __init__(self, parent, folder):
        self.parent = os.fsencode(str(parent))
        self.folder = os.fsencode(str(folder))
        self.fd = None
        self._folder_watched = False

    def __enter__(self):
        self.fd = _libc.inotify_init1(IN_NONBLOCK | IN_CLOEXEC)
        if self.fd < 0:
            raise OSError(ctypes.get_errno(), "inotify_init1")
        self._watch(self.parent)
        self._watch_folder()
        return self

    def _watch(self, path):
        return _libc.inotify_add_watch(self.fd, path, WATCHED) >= 0

    def _watch_folder(self):
        if not self._folder_watched:
            self._folder_watched = self._watch(self.folder)

    def wait(self, seconds):
        """True at the next change (the folder made counts), False after `seconds` with none."""
        ready, _, _ = select.select([self.fd], [], [], max(0.0, seconds))
        if not ready:
            return False
        try:
            while os.read(self.fd, 65536):
                pass
        except BlockingIOError:
            pass
        self._watch_folder()
        return True

    def __exit__(self, *_exc):
        os.close(self.fd)
