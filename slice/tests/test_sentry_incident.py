"""`incident` is put by SafeLog's prepare hook on every line whose row can make an error, held
by a limit or not, and it is on the line in the buffer GET /log serves; the error carries the
same id (details, "The incident id")."""
import re

from helpers import USER_KEY
from penguin_slice import sentry
from penguin_slice.web import create_app
from sentry_helpers import finished, made_sender, refused

INCIDENT = re.compile(r"[0-9a-f]{12}")


def test_a_line_that_can_make_an_error_carries_its_incident_in_the_buffer_and_on_the_error(tmp_path, sentry_sent):
    app = create_app(tmp_path / "work", start_sweeper=False)
    client = app.test_client()
    client.get("/slices/j1")                                # no user key: an error of the service's kind
    client.get("/slices", headers={"X-Penguin-User-Key": USER_KEY})      # a line of no error
    served = client.get("/log?after=0").get_json()["lines"]
    (refusal,) = [line for line in served if line["event"] == "slice_http_refused"]
    assert INCIDENT.fullmatch(refusal["incident"])
    (error,) = sentry_sent
    assert error["tags"]["incident"] == error["extra"]["incident"] == refusal["incident"]


def test_a_held_line_carries_its_incident_too(tmp_path, sentry_sent):
    sender, log, buffer = made_sender(tmp_path)
    codes = [c for c in sentry.errors.SERVICE_CODES if c not in sentry.ROUTINE_CODES]
    assert len(codes) > sentry.SENTRY_ERRORS_PER_DAY
    for code in codes:                                      # more new faults than the day's share
        log(refused(code, event="slice_job"))
    lines = buffer.read(0)["lines"]
    assert len(lines) == len(codes) and all(INCIDENT.fullmatch(line.get("incident", "")) for line in lines)
    assert sender.errors_today() == sentry.SENTRY_ERRORS_PER_DAY
    assert len(sentry_sent) == sentry.SENTRY_ERRORS_PER_DAY + 1          # the share, and the one `held` error


def test_lines_that_make_no_error_carry_none(tmp_path):
    _sender, log, buffer = made_sender(tmp_path)
    for line in (finished(state="queued"), refused("slice.too_many_parts"), refused("slice.unknown_job"),
                 {"event": "slice_service_started"}, finished(code="slice.timeout")):
        log(line)
    assert [line for line in buffer.read(0)["lines"] if "incident" in line] == []
