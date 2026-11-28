"""The store the front server hands the relay for its records (README-details.md, "Running
the relay, from phase 5"; contracts/relay-caller.md, "The store").

`RelayStore` is a thin adapter over the state bucket, through the bucket interface: the
contract's four methods, each the bucket's own operation, with the bucket's `NotFound`,
`ConditionFailed` and `BucketUnavailable` turned into the relay's exceptions of those
meanings, which are the relay package's own classes (given as `relay_package`, so the
front server imports nothing of printer delivery's here).

The relay names every record under `printer/`, which nothing else in the state bucket uses.
The adapter holds it to that: a name, or a listing's prefix, that does not begin `printer/`,
leaves it (a part `.` or `..`), holds a character outside the contract's (letters, digits,
`-`, `_`, `.`, `/`) or is longer than 1,024 bytes is a fault of the caller, `ValueError`,
and reaches no bucket, so no fault of the relay can read or overwrite the front server's own
records.
"""

import re

from . import buckets

#: The start of every name the relay may use.
PREFIX = "printer/"
#: A name, or a listing's prefix, of the contract's form within the relay's part.
_NAME = re.compile(r"printer/[A-Za-z0-9._/-]*")
#: The longest name, as the contract and the bucket's own limit.
MAX_NAME_BYTES = buckets.MAX_NAME_BYTES


def check_relay_name(name, what="name"):
    """Refuse a name (or a prefix) outside the relay's part of the state bucket."""
    if not isinstance(name, str) or not _NAME.fullmatch(name) \
            or len(name.encode()) > MAX_NAME_BYTES \
            or any(part in (".", "..") for part in name.split("/")):
        raise ValueError(f"the relay's store takes no {what} {name!r}: every one begins "
                         f"{PREFIX!r} and is at most {MAX_NAME_BYTES} bytes of letters, "
                         "digits, '-', '_', '.' and '/'")
    return name


class RelayStore:
    """The state bucket, as the relay's store."""

    def __init__(self, bucket, relay_package):
        self._bucket = bucket
        self._relay = relay_package

    def get(self, name):
        """(bytes, marker) of the whole record."""
        check_relay_name(name)
        try:
            return self._bucket.get(name)
        except buckets.NotFound:
            raise self._relay.NotFound(name) from None
        except buckets.BucketUnavailable as exc:
            raise self._relay.StoreUnavailable(str(exc)) from None

    def put(self, name, data, *, if_marker=None, if_absent=False):
        """Write the record whole, on the conditions given; the new marker."""
        check_relay_name(name)
        # Bytes of any kind, never a number (`bytes(3)` is three zero bytes) or a list.
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError(f"the relay's store takes a record's contents as bytes, not "
                            f"{type(data).__name__}")
        try:
            return self._bucket.put(name, bytes(data), if_marker=if_marker,
                                    if_absent=if_absent)
        except buckets.ConditionFailed as exc:
            raise self._relay.ConditionFailed(str(exc)) from None
        except buckets.BucketUnavailable as exc:
            raise self._relay.StoreUnavailable(str(exc)) from None

    def delete(self, name):
        """Remove the record; one already gone is not an error."""
        check_relay_name(name)
        try:
            self._bucket.delete(name)
        except buckets.BucketUnavailable as exc:
            raise self._relay.StoreUnavailable(str(exc)) from None

    def list(self, prefix):
        """The names of every record starting with `prefix`, sorted."""
        check_relay_name(prefix, "prefix")
        try:
            return [entry.name for entry in self._bucket.list(prefix)]
        except buckets.BucketUnavailable as exc:
            raise self._relay.StoreUnavailable(str(exc)) from None
