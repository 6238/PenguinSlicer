"""Titles stay under 100 characters in the details' slice service forms (details, "Titles"),
each with the longest name its place takes; a longer one is cut."""
import pytest

from penguin_slice import errors, limits, sentry
from sentry_helpers import made_sender

LONGEST_CODE = max((c for c in errors.SERVICE_CODES if c not in sentry.ROUTINE_CODES), key=len)
LONGEST_SETTING = max((name for name in vars(limits).values() if isinstance(name, str)
                       and name.startswith("PENGUIN_")), key=len)
LONGEST_EVENT = max(sentry.ROUTES, key=len)


@pytest.mark.parametrize("line", [
    {"event": "slice_job", "state": "failed", "job": "j" * 17, "error_code": LONGEST_CODE},
    {"event": "part_upload", "state": "refused", "error_code": "slice.scratch_unwritable", "user_key": "u"},
    {"event": "slice_http_refused", "path": "/slices/x/summary", "method": "DELETE", "error_code": LONGEST_CODE},
    {"event": "slice_cleanup_error", "traceback": "x"},
    {"event": LONGEST_EVENT, "traceback": "x"},
    {"event": "thread_failed", "exception_class": "UnreadableOutputFromTheSlicerError",
     "frames": [{"file": "penguin_slice/slicer.py", "line": 1, "function": "read_the_sliced_file_and_its_summary"}]},
    {"event": "slice_service_start_failed", "setting": LONGEST_SETTING},
    {"event": "slice_service_restarted", "refreshed_at": 1_000, "now_s": 9_000_000},
], ids=lambda line: line["event"])
def test_each_form_stays_under_a_hundred_characters(tmp_path, sentry_sent, line):
    _sender, log, _buffer = made_sender(tmp_path)
    log(line)
    (error,) = sentry_sent
    assert len(error["message"]) < 100 and error["message"].endswith("(slice service)")


def test_the_held_error_stays_under_a_hundred_characters(tmp_path, sentry_sent):
    sender, _log, _buffer = made_sender(tmp_path)
    for n in range(sentry.SENTRY_ERRORS_PER_DAY + 1):
        sender.decide(["slice", f"f{n}"])
    assert len(sentry_sent[0]["message"]) < 100


def test_a_title_too_long_is_cut_under_a_hundred_keeping_its_sender():
    title = sentry.short_title("Unexpected failure: " + "x" * 300 + " (slice service)")
    assert len(title) == sentry.TITLE_MOST < 100 and title.endswith("x… (slice service)")
    assert len(sentry.short_title("y" * 300)) == sentry.TITLE_MOST
