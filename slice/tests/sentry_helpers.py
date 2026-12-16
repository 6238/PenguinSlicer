"""What the Sentry sender's tests share: a moved clock, a sender on a SafeLog over a
LogBuffer, the lines of each row, and the planted values."""
from penguin_slice import limits, sentry
from penguin_slice.jobs import SafeLog
from penguin_slice.log_buffer import LogBuffer

RELEASE = "a" * 40
START = 1_797_000_000.0          # the moment the moved clocks start at
DSN_KEY = "5eed5eed5eed5eed5eed5eed5eed5eed"
DSN = f"https://{DSN_KEY}@o0.ingest.example.invalid/42"

# The planted values (details, "The planted-values test").
PART = "PLANTED-PART-7f3a"
CONTENTS = "solid PLANTEDSTL7f3a"
ACCESS_CODE = "PLANTEDCODE01"
TOKEN = "PLANTEDTOKEN7f3a"
COOKIE = "penguin=PLANTEDCOOKIE7f3a"
SERIAL = "0938PLANTEDSNQZXW"
IPV4 = "192.0.2.77"
IPV6 = "2001:db8::77"
PLANTED_KEY = "PLANTEDKEY7f3a"


class Clock:
    """A wall clock the test moves."""

    def __init__(self, now=START):
        self.now = now

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def settings(dsn=None):
    return limits.SentrySettings(dsn, False, False, limits.DEFAULT_SENTRY_LOG_FLUSH_S,
                                 limits.DEFAULT_SENTRY_PROGRESS_S)


def made_sender(work, clock=None, dsn=None, release=RELEASE, memory_limit=0, running_record=False, **kwargs):
    """(sender, log, buffer): a Sender on `work` registered on a SafeLog over a LogBuffer; it
    keeps a record of running only when asked (a process's sender, as serve makes it)."""
    clock = clock or Clock()
    sender = sentry.Sender(work, settings(dsn), release=release, version="v1", clock=clock,
                           memory_limit=memory_limit, running_record=running_record, **kwargs)
    buffer = LogBuffer(clock=clock)
    log = SafeLog(buffer)
    sender.start(log, process=buffer.process)
    return sender, log, buffer


def finished(job="j1", state="failed", code=None, **fields):
    line = {"event": "slice_job", "job": job, "state": state, "user_key": "user-a", "waited_s": 0.5,
            "wall_s": 3.0, **fields}
    if code:
        line.update(error_code=code, error_detail=f"the detail of {code}")
    return line


def refused(code, event="slice_http_refused", user_key="user-a", **fields):
    line = {"event": event, "path": "/slices/j1", "method": "GET", "user_key": user_key, "http_status": 400,
            "error_code": code, "error_detail": f"the detail of {code}", **fields}
    if event == "slice_job":
        line.update(state="refused", job=None)
        line.pop("path"), line.pop("method")
    if event == "part_upload":
        line.update(state="refused")
        line.pop("path"), line.pop("method")
    return line


def kinds(lines):
    return [line["kind"] for line in lines]
