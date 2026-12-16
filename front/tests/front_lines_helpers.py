"""Helpers the tests of the front server's new lines share (docs/plans/2026-12-16-sentry-plan.md,
unit B2): the application built on buckets the test hands it, a log that has a bucket as the
real one does, and a bucket that refuses writes the way the bucket interface notes them.

Nothing here reads the real clock or sleeps."""

from flask.testing import FlaskClient

from front_helpers import Lines, environ
from penguin_front.app import create_app
from penguin_front.buckets import BucketUnavailable, FolderBucket, noting_writes
from penguin_front.context import EXTENSION
from penguin_front.settings import Settings


class Refusing(FolderBucket):
    """The folder form, refusing every write while `refuse_writes` is set and every read while
    `refuse_reads` is set, each refusal noted as the bucket interface notes a write that
    failed (`last_write`), and refusing writes to names under `refuse_prefix` alone."""

    def __init__(self, root, clock):
        super().__init__(root, clock)
        self.refuse_writes = False
        self.refuse_reads = False
        self.refuse_prefix = None
        #: Every name read, for a test that holds what a piece of work reads.
        self.read_names = []

    @noting_writes
    def put(self, name, data, **condition):
        if self.refuse_writes or (self.refuse_prefix and name.startswith(self.refuse_prefix)):
            raise BucketUnavailable("the bucket refuses writes, by the test")
        return FolderBucket.put.__wrapped__(self, name, data, **condition)

    def open(self, name):
        if self.refuse_reads:
            raise BucketUnavailable("the bucket refuses reads, by the test")
        self.read_names.append(name)
        return super().open(name)

    def list(self, prefix):
        if self.refuse_reads:
            raise BucketUnavailable("the bucket refuses reads, by the test")
        return super().list(prefix)


class BucketLines(Lines):
    """The log's stand-in, with the log bucket the real log writes its files to."""

    def __init__(self, bucket):
        super().__init__()
        self.bucket = bucket


def application(tmp_path, clock, *, log=None, state_bucket=None, relay_package=None,
                **extra):
    """The front server's application on fresh folders, with the state bucket and the log
    the test gives; `extra` as for `front_helpers.environ`."""
    return create_app(Settings.from_environ(environ(tmp_path, **extra)), clock=clock,
                      log=log if log is not None else Lines(), state_bucket=state_bucket,
                      relay_package=relay_package)


class BufferedClient(FlaskClient):
    """The test client, reading each answer whole and closing it, as the web server does: a
    request's timing ends at its body's close (requests_timing.py)."""

    def open(self, *args, **kwargs):
        kwargs.setdefault("buffered", True)
        return super().open(*args, **kwargs)


def buffered(app):
    """`app`, its test clients closing every answer."""
    app.test_client_class = BufferedClient
    return app


def context_of(app):
    return app.extensions[EXTENSION]


def wait_for_count(log, event, count, timeout_s=30):
    """Block until `count` lines of `event` are written (by another thread); the time-out is a
    hang guard only."""
    with log._written:
        if not log._written.wait_for(lambda: len(log.events(event)) >= count, timeout_s):
            raise AssertionError(f"{len(log.events(event))} {event} lines, not {count}")


def of_work(log, event, work):
    """The lines of `event` about `work`."""
    return [line for line in log.events(event) if line.get("work") == work]
