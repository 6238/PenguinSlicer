"""The store of the relay's records (contracts/relay-caller.md, "The store").

The caller supplies an object with four methods, `get`, `put`, `delete` and `list`, which
raise the relay's own `NotFound`, `ConditionFailed` and `StoreUnavailable`. `FolderStore` is
one such object over a folder, for printer delivery's own tests and its stand-in caller;
the front server's store wraps its state bucket instead, and both pass the same tests
(`penguin_delivery_relay.testing.store_tests`).
"""

import hashlib
import os
import re
import secrets
import threading

from .contract import ConditionFailed, NotFound, StoreUnavailable

#: A record's name: at most 1,024 bytes of letters, digits, `-`, `_`, `.` and `/`.
NAME_RE = re.compile(r'[A-Za-z0-9._/-]{1,1024}')


def check_name(name):
    """The name when it is one a store takes, else ValueError: the relay's own fault."""
    if not isinstance(name, str) or not NAME_RE.fullmatch(name):
        raise ValueError(f'not a record name: {name!r:.80}')
    parts = name.split('/')
    if name.startswith('/') or any(part in ('', '.', '..') for part in parts):
        raise ValueError(f'not a record name: {name!r:.80}')
    return name


def marker_of(data):
    """A marker that changes whenever the contents change: the SHA-256 of the bytes."""
    return hashlib.sha256(data).hexdigest()


class FolderStore:
    """The relay's records as files under one folder, one file per record.

    A record is written whole through a file beside it and a rename, so a reader sees the
    old record or the new and never half. The conditions of `put` are kept by one lock of
    this object: two FolderStores over one folder, or two processes, do not see each other's
    conditions (enough for a test and for the stand-in caller on one machine). Every failure
    of the folder is `StoreUnavailable`."""

    TEMP_SUFFIX = '.writing'

    def __init__(self, root):
        self.root = os.fspath(root)
        self._lock = threading.Lock()

    def _path(self, name):
        return os.path.join(self.root, *check_name(name).split('/'))

    def _read(self, path):
        try:
            with open(path, 'rb') as handle:
                return handle.read()
        except FileNotFoundError:
            return None
        except IsADirectoryError:
            return None
        except OSError as error:
            raise StoreUnavailable(f'reading a record failed: {error}') from error

    def get(self, name):
        data = self._read(self._path(name))
        if data is None:
            raise NotFound(name)
        return data, marker_of(data)

    def put(self, name, data, *, if_marker=None, if_absent=False):
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError(f'a record is bytes, not {type(data).__name__}')
        data = bytes(data)
        path = self._path(name)
        with self._lock:
            if if_marker is not None or if_absent:
                current = self._read(path)
                if if_absent and current is not None:
                    raise ConditionFailed(f'{name} exists')
                if if_marker is not None and (current is None
                                              or marker_of(current) != if_marker):
                    raise ConditionFailed(f'{name} has changed')
            temp = f'{path}.{secrets.token_hex(4)}{self.TEMP_SUFFIX}'
            try:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(temp, 'wb') as handle:
                    handle.write(data)
                os.replace(temp, path)
            except OSError as error:
                try:
                    os.unlink(temp)
                except OSError:
                    pass
                raise StoreUnavailable(f'writing a record failed: {error}') from error
        return marker_of(data)

    def delete(self, name):
        path = self._path(name)
        with self._lock:
            try:
                os.unlink(path)
            except FileNotFoundError:
                pass
            except OSError as error:
                raise StoreUnavailable(f'removing a record failed: {error}') from error

    def list(self, prefix):
        if not isinstance(prefix, str):
            raise ValueError(f'not a prefix: {prefix!r:.80}')
        names = []
        try:
            for folder, _dirs, files in os.walk(self.root):
                for file in files:
                    if file.endswith(self.TEMP_SUFFIX):
                        continue
                    relative = os.path.relpath(os.path.join(folder, file), self.root)
                    name = relative.replace(os.sep, '/')
                    if name.startswith(prefix):
                        names.append(name)
        except OSError as error:
            raise StoreUnavailable(f'listing records failed: {error}') from error
        return sorted(names)
