"""The gate (details, "What never goes to Sentry"): the never fields dropped by name at any
depth, the DSN and its key replaced in every string, every IPv4 and IPv6 shape replaced, each
replacement counted, and each free text cut at SENTRY_TEXT_CHARS with `cut` true."""
import json

import pytest

from penguin_slice import sentry
from sentry_helpers import DSN, DSN_KEY, finished, made_sender, refused

NEVER_FIELDS = ("parts", "instances", "size_mm", "volume_mm3", "triangles", "sha256", "headers", "query")


@pytest.mark.parametrize("name", NEVER_FIELDS)
def test_each_never_field_is_dropped_at_any_depth(name):
    line = {"event": "x", name: "PLANTED", "nested": {name: "PLANTED", "list": [{name: "PLANTED", "kept": 1}]}}
    assert "PLANTED" not in json.dumps(sentry.without_never(line))
    assert sentry.without_never(line)["nested"]["list"] == [{"kept": 1}]


def test_an_exceptions_frames_keep_their_file_line_and_function_only():
    line = {"file": "x.3mf", "frames": [{"file": "penguin_slice/web.py", "line": 3, "function": "f", "locals": {}}]}
    assert sentry.without_never(line) == {"frames": [{"file": "penguin_slice/web.py", "line": 3, "function": "f"}]}


def test_nothing_of_a_never_field_reaches_a_line_or_an_error(tmp_path, sentry_sent, sentry_lines):
    _sender, log, _buffer = made_sender(tmp_path)
    planted = {name: f"PLANTED-{name}" for name in NEVER_FIELDS}
    log(finished(state="queued", **planted))
    log(finished(code="slice.orca_crashed", **planted))
    log(refused("slice.busy", event="slice_job", **planted))
    assert sentry_sent and sentry_lines
    assert "PLANTED-" not in json.dumps([sentry_sent, sentry_lines])


@pytest.mark.parametrize("text, expected", [
    ("from 192.0.2.77 then", "from [address] then"),
    ("to 2001:db8::77.", "to [address]."),
    ("mapped ::ffff:192.0.2.1 here", "mapped [address] here"),
    ("link fe80::1%eth0", "link [address]%eth0"),
    ("full 2001:0db8:0000:0000:0000:0000:0000:0001", "full [address]"),
    ("at 12:34:56 on version 2.78.0 and 1.2.3.4.5", "at 12:34:56 on version 2.78.0 and 1.2.3.4.5"),
    ("Slic3r::Print::process and Bridge::addEdge", "Slic3r::Print::process and Bridge::addEdge"),
    ("999.1.1.1 is no address", "999.1.1.1 is no address"),
    ("a ::: b and a :: c", "a ::: b and a :: c"),
])
def test_address_shapes_are_replaced_and_other_text_is_not(text, expected):
    assert sentry.replaced(text)[0] == expected


def test_the_dsn_and_its_key_are_replaced_in_every_string_and_counted(tmp_path, sentry_sent):
    sender, log, _buffer = made_sender(tmp_path, dsn=DSN)
    assert sender.in_hand == (DSN, DSN_KEY)
    log({"event": "slice_http_error", "path": "/slices", "method": "GET", "error_code": "slice.unexpected",
         "exception_class": "ValueError", "exception_message": f"key {DSN_KEY} at 192.0.2.77",
         "frames": [{"file": "penguin_slice/web.py", "line": 1, "function": f"f_{DSN_KEY}"}],
         "error": f"whole {DSN}"})
    (error,) = sentry_sent
    text = json.dumps(error)
    assert DSN_KEY not in text and "192.0.2.77" not in text
    assert "[removed]" in error["exception"]["values"][0]["value"] and "[address]" in text
    assert DSN_KEY not in error["message"] and DSN_KEY not in json.dumps(error["fingerprint"])
    assert sender.counts["values_replaced"] >= 4


def test_a_free_text_is_cut_with_cut_true(tmp_path, sentry_lines):
    _sender, log, buffer = made_sender(tmp_path)
    reason = "r" * (sentry.SENTRY_TEXT_CHARS + 500)
    log(finished(code="slice.timeout", orca_reason=reason))
    (finish,) = sentry_lines
    assert len(finish["attributes"]["orca_reason"]) == sentry.SENTRY_TEXT_CHARS
    assert finish["attributes"]["cut"] is True
    assert buffer.read(0)["lines"][0]["orca_reason"] == reason          # the log keeps it whole
