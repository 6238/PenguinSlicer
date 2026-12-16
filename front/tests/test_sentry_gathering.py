"""The gathering routes nothing (docs/specs/2026-12-15-sentry-design-details.md, "Where each
sender routes"): the slice service's lines, holding every planted value and of every kind the
slice service would itself send, gathered through the real gathering from the stand-in slice
service, reach the log bucket and send nothing at all to Sentry."""

from front_helpers import environ
from penguin_front.buckets import FolderBucket
from penguin_front.gathering import Gatherer
from penguin_front.sentry import Sender
from penguin_front.settings import Settings
from penguin_front.slice_client import SliceClient
from test_gathering import Followed, Kept

PLANTED = {"parts": [{"name": "PLANTED-PART-7f3a"}], "error_detail": "PLANTED-PART-7f3a",
           "access_code": "PLANTEDCODE01", "serial": "0938PLANTEDSNQZXW",
           "address": "192.0.2.77", "why": "at 2001:db8::77 with PLANTEDTOKEN7f3a"}


def test_gathered_lines_send_nothing_at_all(tmp_path, clock, standin, sentry_sent,
                                            sentry_lines):
    settings = Settings.from_environ(environ(tmp_path))
    log = Kept(clock, tmp_path / "log")
    log.sentry = Sender(settings, clock, release="r")
    log.sentry.record_read = True
    for state in ("queued", "running", "failed"):
        standin.log_line("slice_job", state=state, job="j1", user_key="u-1",
                         error_code="slice.orca_crashed", **PLANTED)
    for event in ("slice_http_error", "unexpected_exit", "thread_failed", "slice_near_limit",
                  "slice_service_started", "following_failed", "error"):
        standin.log_line(event, user_key="u-1", code="slice.unexpected", **PLANTED)
    client = SliceClient(standin.url)
    try:
        Gatherer(clock=clock, slice_client=client,
                 bucket=FolderBucket(tmp_path / "state", clock), follower=Followed(),
                 log=log).gather_once()
    finally:
        client.close()
    assert len(log.gathered) == 10
    assert (sentry_sent, sentry_lines) == ([], [])
    assert log.sentry.total["errors_sent"] == 0 and log.sentry.unrouted == 0
