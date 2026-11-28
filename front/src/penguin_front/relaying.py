"""Making the relay, from phase 5 (README-details.md, "Running the relay, from phase 5";
contracts/relay-caller.md, "Making the relay" and "What the front server supplies").

The relay is printer delivery's, and runs inside the front server's process. The front
server is handed its package (`relay_package`: an object offering the names the contract's
import lists) and never imports one itself here, so that it is built and tested against a
stand-in until printer delivery's `penguin_delivery_relay` joins it (item 10 of the details'
phase 5 list). Without a package no relay is made, and no path under `/printer/` is served.

`make_relay` makes the one relay of an application with what the front server supplies: the
store over the state bucket (`RelayStore`), the sliced files, the front server's clock, a
`log` function, the relay's secret keys and `RelaySettings(dev=...)`, `dev` being the
development identity and no other field set. With the development identity on and no key
given, the current key is made here, 32 random bytes kept in memory only: a restart then
makes every daemon's token fail, which on one machine is accepted. The running server starts
the relay before it serves and stops it first when asked to stop (`server.py`).
"""

import re
import secrets
import traceback

from . import sliced
from .buckets import BadName, BucketUnavailable, NotFound
from .keeping import Use
from .records import UnreadableRecord, read_record
from .relay_store import RelayStore

#: The form of a slice job's id (as `asking` reads one).
_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")

#: The bytes of a relay key made at start, when none is given (the development identity on).
MADE_KEY_BYTES = 32


def secret_keys(relay_package, settings):
    """(the relay's `SecretKeys`, whether the current one was made here)."""
    made = settings.relay_key is None
    current = secrets.token_bytes(MADE_KEY_BYTES) if made else settings.relay_key
    return relay_package.SecretKeys(current=current,
                                    previous=settings.relay_key_previous), made


def relay_log(log):
    """The relay's `log(component, event, fields)`: one line of that component through the
    front server's log, which adds `time`, `component` and `event` first, prints it and
    keeps it for the minute's file. It never raises, so no failure of the log reaches the
    relay."""

    def write(component, event, fields):
        try:
            log.write_as(component, event, **dict(fields or {}))
        except Exception:  # noqa: BLE001 - the log never fails the relay
            pass

    return write


class SlicedFiles:
    """The sliced files the relay reads through (contracts/relay-caller.md, "The sliced
    files"), over the state bucket. Neither method calls the relay.

    - `open(user_key, slice)`: the sliced file of that user's slice job, read from the state
      bucket in pieces of at most `CHUNK_BYTES` (1 MB) and never held whole. It refuses
      (`SlicedFileGone`) only a sliced file already removed: no record, a record not
      `stored` (`expired`, or one that never had a file), or the file gone. It never applies
      the two-hour rule, since the relay opens a sliced file only for a delivery job that
      has not ended, which the rule always keeps. Closing the reader writes the line
      `sliced_file_served` (`to` `daemon`).
    - `expiry(user_key, slice, *, print_live, last_print_ended_at)`: the delivery job's
      final report's `sliced_file_kept`, `{"slice", "expires_at", "expires_in_s"}`, reckoned
      now from the record and the two arguments alone; `null` times while `print_live`;
      None once the sliced file is no longer kept (due, or its record not `stored`).

    A state bucket that does not answer, or a record of a format this front server does not
    read, is the relay's `StoreUnavailable`."""

    def __init__(self, bucket, clock, relay_package, log):
        self._bucket = bucket
        self._clock = clock
        self._relay = relay_package
        self._log = log

    def _record(self, user_key, slice_id):
        """The slice job's record, or None when it has none (or no record could be named
        so); `StoreUnavailable` when the state bucket or the record's format fails."""
        try:
            sliced.check_user_key(user_key)
            if not isinstance(slice_id, str) or not _ID.fullmatch(slice_id):
                return None
            record, _marker = read_record(self._bucket, sliced.record_name(user_key, slice_id),
                                          sliced.KIND, self._log)
        except (BadName, NotFound):
            return None
        except (BucketUnavailable, UnreadableRecord) as exc:
            raise self._relay.StoreUnavailable(str(exc)) from None
        return record

    def open(self, user_key, slice):  # noqa: A002 - the contract's name
        record = self._record(user_key, slice)
        if record is None or record.get("state") != "stored":
            raise self._relay.SlicedFileGone(
                f"slice {str(slice)[:64]!r}: " + ("no record" if record is None else
                                                  f"its record is {record.get('state')!r}"))
        try:
            stored = self._bucket.open(sliced.file_name(user_key, slice))
        except NotFound:
            raise self._relay.SlicedFileGone(f"slice {slice}: its sliced file is gone") \
                from None
        except BucketUnavailable as exc:
            raise self._relay.StoreUnavailable(str(exc)) from None
        return _Reader(stored, self._log, user_key, record)

    def expiry(self, user_key, slice, *, print_live, last_print_ended_at):  # noqa: A002
        record = self._record(user_key, slice)
        if record is None or record.get("state") != "stored":
            return None
        use = Use(live=bool(print_live), last_ended_at=last_print_ended_at)
        moment = sliced.expires(record, use)
        now = self._clock.now()
        if moment is not None and now >= moment:
            return None
        return {"slice": slice, "expires_at": None if moment is None else sliced.utc(moment),
                "expires_in_s": None if moment is None else int(moment - now)}


class _Reader:
    """A sliced file opened for the daemon's fetch: `size_bytes`, `chunks()`, `close()`."""

    def __init__(self, stored, log, user_key, record):
        self._stored = stored
        self._log = log
        self._user_key = user_key
        self._record = record
        self.size_bytes = stored.size
        self._sent = 0
        self._closed = False

    def chunks(self):
        for piece in self._stored.chunks():
            self._sent += len(piece)
            yield piece

    def close(self):
        if self._closed:
            return
        self._closed = True
        self._stored.close()
        self._log.write("sliced_file_served", user_key=self._user_key,
                        group=self._record.get("group"), slice=self._record.get("slice"),
                        to="daemon", size_bytes=self.size_bytes, sent_bytes=self._sent,
                        whole=self._sent == self.size_bytes)

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()


def make_relay(relay_package, *, settings, bucket, clock, log):
    """(the relay, whether its current key was made at start)."""
    keys, made = secret_keys(relay_package, settings)
    relay = relay_package.Relay(
        store=RelayStore(bucket, relay_package),
        sliced_files=SlicedFiles(bucket, clock, relay_package, log),
        clock=clock,
        log=relay_log(log),
        secret_keys=keys,
        settings=relay_package.RelaySettings(dev=settings.dev_identity),
    )
    return relay, made


def stop_relay(relay, log):
    """Stop the relay; a failure of its stop is a line with its trace, and the front
    server's own stop goes on."""
    try:
        relay.stop()
    except Exception as exc:  # noqa: BLE001 - the stop line and the log are still written
        log.write("relay_stop_failed", trace="".join(traceback.format_exception(exc)))
