"""`python -m penguin_front sentry-test --mark M` (the plan's decision 7 and its calibration
run's step 3), against the fake ingest: one error, fingerprint `[front, test]`, and one line,
each ending in the mark; the DSN's key, a documentation-range address, and a made-up serial
number and access code given to the gate as values in hand never arrive; no record is written
to the state bucket; a drop is exit status 1."""

import io
import json
from pathlib import Path

import pytest

from front_helpers import environ
from penguin_front.__main__ import main
from sentry_ingest import KEY, FakeIngest

MARK = "0123456789ab"


@pytest.fixture
def ingest():
    ingest = FakeIngest()
    ingest.start()
    yield ingest
    ingest.stop()


def _run(tmp_path, ingest, *args):
    out, err = io.StringIO(), io.StringIO()
    status = main(["sentry-test", *args],
                  environ=environ(tmp_path, PENGUIN_SENTRY_DSN=ingest.dsn,
                                  PENGUIN_SENTRY_LOG_FLUSH_S="0.05"),
                  stdout=out, stderr=err)
    return status, out.getvalue(), err.getvalue()


def test_one_error_and_one_line_each_ending_in_the_mark_with_nothing_planted(tmp_path,
                                                                             ingest):
    from penguin_front import sentry as sentry_test

    status, out, _err = _run(tmp_path, ingest, "--mark", MARK)
    assert status == 0, out
    [event] = ingest.of_type("event")
    assert event["fingerprint"] == ["front", "test"]
    assert event["message"].endswith(MARK)
    [logs] = ingest.of_type("log")
    [line] = logs["items"]
    assert line["body"].endswith(MARK)
    assert line["trace_id"]                                 # the library's seven keys kept
    raw = repr(ingest.items)
    for planted in (KEY, sentry_test.PLANTED_ADDRESS, sentry_test.PLANTED_SERIAL,
                    sentry_test.PLANTED_ACCESS_CODE):
        assert planted not in raw, planted
    assert sentry_test.PLANTED_SERIAL[-4:] in raw            # its last four may go
    assert not (tmp_path / "state" / "sentry").exists()
    assert KEY not in out and MARK in out


def test_what_the_test_send_plants_is_the_shared_tables_front_entry():
    """contracts/examples/sentry-test-planted.json, which the deploy command's `sentry-test`
    looks for in what it reads back (deploy/tests/test_sentry_read.py holds it to the same
    table)."""
    from penguin_front import sentry as sentry_test

    table = json.loads((Path(__file__).resolve().parents[2] / "contracts" / "examples" /
                        "sentry-test-planted.json").read_text())
    assert table["senders"]["front"] == {"address": sentry_test.PLANTED_ADDRESS,
                                         "serial_number": sentry_test.PLANTED_SERIAL,
                                         "access_code": sentry_test.PLANTED_ACCESS_CODE}


def test_a_drop_is_exit_status_one(tmp_path):
    ingest = FakeIngest(status=429)
    ingest.start()
    try:
        status, out, _err = _run(tmp_path, ingest, "--mark", MARK)
    finally:
        ingest.stop()
    assert status == 1 and "not sent" in out


def test_a_mark_not_of_its_form_and_no_dsn_are_refused(tmp_path, ingest):
    status, _out, err = _run(tmp_path, ingest, "--mark", "NOT-A-MARK")
    assert status == 2 and "--mark" in err
    out, err = io.StringIO(), io.StringIO()
    assert main(["sentry-test", "--mark", MARK], environ=environ(tmp_path), stdout=out,
                stderr=err) == 2
    assert "PENGUIN_SENTRY_DSN" in err.getvalue()
