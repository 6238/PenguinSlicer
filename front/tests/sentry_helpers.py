"""What the tests of the front server's sender to Sentry share: a real log over a folder
bucket, routing to a sender on the test's clock, and a line written through it."""

import io
import json

from front_helpers import VERSION, environ
from penguin_front.buckets import FolderBucket
from penguin_front.log import Log
from penguin_front.sentry import Sender
from penguin_front.settings import Settings

RELEASE = "a" * 40


class Said(list):
    """What the sender prints, one text each."""

    def __call__(self, text):
        self.append(text)


def routed(tmp_path, clock, *, relay=None, connector=None, read=True, **env):
    """(sender, log, said): a real log whose every line is routed to a sender of the
    settings of `env`, the record of faults sent read (empty) unless `read` is false."""
    settings = Settings.from_environ(environ(tmp_path, **env))
    said = Said()
    sender = Sender(settings, clock, bucket=FolderBucket(tmp_path / "state", clock),
                    release=RELEASE, version=VERSION, say=said, relay=relay,
                    connector=connector)
    sender.record_read = read
    log = Log(clock, io.StringIO(), FolderBucket(tmp_path / "logs", clock))
    log.sentry = sender
    return sender, log, said


def kept_lines(log):
    """Every line the log has kept, as written."""
    with log._lock:
        return [json.loads(text) for text in log._pending]
