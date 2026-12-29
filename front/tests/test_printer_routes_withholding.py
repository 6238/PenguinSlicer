"""A printer's serial number, IP address and access code never reach the log folder or the
service's printed output (several printers' details, "The three values fetched for a printer's
screen" and "The front server's log"; the plan before other Onshape groups, Verification, "The
fetch of a printer's serial number, IP address and access code"), each shown with made-up
values planted through the real log writer (`log.Log`, printing to a string and keeping its
files in a folder) and the front server's application with the stand-in relay:

- the whole body of an addition, of a connection change and of the fetch is withheld: no line
  holds any part of `values`, even in the trace of a failure inside the request or a line the
  relay writes while the request runs;
- fields named `access_code` or `serial` at any depth, and a field `values` holding an object,
  are withheld in the relay's lines, but an addition's result word;
- the connector's telemetry lines that may name an IP address or a serial number are kept for
  the log files and never printed.

All on a fake clock; none waits."""

import io
import json

import pytest

import relay_fake
from front_helpers import shut, sign_in
from penguin_delivery_relay import telemetry
from penguin_front import log as log_module
from penguin_front.buckets import FolderBucket
from penguin_front.log import Log
from penguin_front.relaying import (PRINTED_CONNECTOR_EVENTS, RESULT_WORDS, WITHHELD,
                                    relay_log)
from printer_helpers import ASKER, bucket, calls, client, open_, printer_app  # noqa: F401

SERIAL, ADDRESS, ACCESS_CODE = "0938PLANTSERIAL7", "198.51.100.77", "PLANTCODE"
PLANTED = {"serial": SERIAL, "address": ADDRESS, "access_code": ACCESS_CODE}
CONNECTOR, PRINTER = "d3f8a61c09b27e450", "p2179899153f1b1a3"
ADDITION = {"connector": CONNECTOR, "name": "Garage H2S", "values": PLANTED,
            "addition": "c4b8e1d0a93f2c756"}


@pytest.fixture
def stdout():
    return io.StringIO()


@pytest.fixture
def log(tmp_path, clock, stdout):
    return Log(clock, stdout, FolderBucket(tmp_path / "log", clock))


@pytest.fixture
def app(tmp_path, clock, log, standin, bucket):
    app = printer_app(tmp_path, clock, log, standin, bucket)
    yield app
    shut(app, standin)


@pytest.fixture
def relay(app):
    return app.extensions["penguin_front"]["relay"]


def everything(tmp_path, log, stdout):
    """Every line printed and every line of the log folder, as text, after the minute's
    file."""
    log.flush()
    kept = "".join(path.read_text() for path in sorted((tmp_path / "log").rglob("*.jsonl")))
    return stdout.getvalue(), kept


def assert_withheld(tmp_path, log, stdout, *planted):
    printed, kept = everything(tmp_path, log, stdout)
    assert kept, "the log folder holds the request's lines"
    for value in planted or PLANTED.values():
        assert value not in printed, f"printed: {value[:4]}…"
        assert value not in kept, f"in the log folder: {value[:4]}…"


def kept_lines(tmp_path, log):
    log.flush()
    return [json.loads(text) for path in sorted((tmp_path / "log").rglob("*.jsonl"))
            for text in path.read_text().splitlines()]


# The addition.

def test_an_additions_values_are_in_no_line_when_the_relay_fails_with_them(
        tmp_path, client, relay, log, stdout):
    relay.fail("add_printer", RuntimeError(f"could not add {PLANTED!r}"))
    answer = open_(client, "POST", "/api/printer/printers", data=json.dumps(ADDITION))
    assert (answer.status_code, answer.get_json()["code"]) == (500, "front.unexpected")
    [error] = [line for line in kept_lines(tmp_path, log) if line["event"] == "error"]
    assert "RuntimeError: could not add" in error["trace"] and WITHHELD in error["trace"]
    assert_withheld(tmp_path, log, stdout)


def test_a_prusas_username_and_password_are_in_no_line_when_the_relay_fails_with_them(
        tmp_path, client, relay, log, stdout):
    login = ("bob", "planted made up words")
    values = {"address": ADDRESS, "username": login[0], "password": login[1]}
    relay.fail("add_printer", RuntimeError(f"could not add {values!r}"))
    answer = open_(client, "POST", "/api/printer/printers",
                   data=json.dumps(dict(ADDITION, kind="prusa", values=values)))
    assert (answer.status_code, answer.get_json()["code"]) == (500, "front.unexpected")
    [error] = [line for line in kept_lines(tmp_path, log) if line["event"] == "error"]
    assert "RuntimeError: could not add" in error["trace"] and WITHHELD in error["trace"]
    assert_withheld(tmp_path, log, stdout, *values.values())


def test_a_line_the_relay_writes_while_an_addition_runs_holds_none_of_its_values(
        tmp_path, client, relay, log, stdout, monkeypatch):
    answered = relay.add_printer

    def add_printer(asker, connector, name, values, addition, kind):
        relay.write("relay", "printer_addition_held",
                    {"group": asker.group, "note": f"at {values['address']} code "
                     f"{values['access_code']} serial {values['serial']}"})
        return answered(asker, connector, name, values, addition, kind)

    monkeypatch.setattr(relay, "add_printer", add_printer)
    assert open_(client, "POST", "/api/printer/printers",
                 data=json.dumps(ADDITION)).status_code == 202
    [line] = [line for line in kept_lines(tmp_path, log)
              if line["event"] == "printer_addition_held"]
    assert line["note"] == f"at {WITHHELD} code {WITHHELD} serial {WITHHELD}"
    assert_withheld(tmp_path, log, stdout)


def test_an_addition_refused_for_its_shape_names_no_value(tmp_path, client, relay, log,
                                                         stdout):
    body = dict(ADDITION, values=dict(PLANTED, port=8883))
    answer = open_(client, "POST", "/api/printer/printers", data=json.dumps(body))
    assert answer.status_code == 400 and calls(relay, "add_printer") == []
    assert_withheld(tmp_path, log, stdout)


def test_the_values_are_withheld_only_while_their_request_runs(tmp_path, client, relay, log,
                                                              stdout):
    # The test client runs the request in this thread, so what it held would show here.
    assert open_(client, "POST", "/api/printer/printers",
                 data=json.dumps(ADDITION)).status_code == 202
    assert log_module.held_here() == []
    relay.fail("add_printer", RuntimeError("refused"))
    assert open_(client, "POST", "/api/printer/printers",
                 data=json.dumps(ADDITION)).status_code == 500
    assert log_module.held_here() == []


# The connection change.

def test_a_connection_changes_values_are_in_no_line_when_the_relay_fails_with_them(
        tmp_path, client, relay, log, stdout):
    relay.fail("connection_change", ValueError(f"refused {ACCESS_CODE} at {ADDRESS}"))
    answer = open_(client, "POST", "/api/printer/connection-change",
                   data=json.dumps({"printer": PRINTER, "values": {
                       "access_code": ACCESS_CODE, "address": ADDRESS}}))
    assert answer.status_code == 500
    assert_withheld(tmp_path, log, stdout, ACCESS_CODE, ADDRESS)


# The fetch.

def test_the_fetched_values_are_in_no_line(tmp_path, client, relay, log, stdout):
    relay.answer_with("printer_values", relay_fake.Answer(200, dict(PLANTED)))
    answer = open_(client, "GET", f"/api/printer/printers/{PRINTER}/values")
    assert (answer.status_code, answer.get_json()) == (200, PLANTED)
    assert answer.headers["Cache-Control"] == "no-store"
    assert_withheld(tmp_path, log, stdout)


def test_a_line_written_after_the_answer_inside_the_fetch_holds_none_of_them(
        tmp_path, app, relay, log, stdout):
    relay.answer_with("printer_values", relay_fake.Answer(200, dict(PLANTED)))

    @app.after_request
    def a_line_after(response):
        app.extensions["penguin_front"]["log"].write("after_the_answer",
                                                     body=response.get_data(as_text=True))
        return response

    client = app.test_client()
    sign_in(client)
    assert open_(client, "GET", f"/api/printer/printers/{PRINTER}/values").status_code == 200
    line = [line for line in kept_lines(tmp_path, log) if line["event"] == "after_the_answer"][-1]
    assert WITHHELD in line["body"]
    assert_withheld(tmp_path, log, stdout)


def test_a_fetch_that_got_no_answer_writes_its_error_line_with_no_value(
        tmp_path, client, relay, log, stdout):
    relay.answer("printer_values", "printer-values-no-answer.json")
    answer = open_(client, "GET", f"/api/printer/printers/{PRINTER}/values")
    assert answer.status_code == 504
    [error] = [line for line in kept_lines(tmp_path, log) if line["event"] == "error"]
    assert error["code"] == "delivery.values_no_answer"
    assert_withheld(tmp_path, log, stdout)


# The relay's lines, by the names of their fields.

def relay_line(tmp_path, clock, stdout, fields, component="relay", event="printer_added"):
    log = Log(clock, stdout, FolderBucket(tmp_path / "log", clock))
    relay_log(log)(component, event, fields)
    log.flush()
    [line] = [line for line in (json.loads(text)
                                for path in sorted((tmp_path / "log").rglob("*.jsonl"))
                                for text in path.read_text().splitlines())
              if line["event"] == event]
    return line


def test_a_field_named_serial_or_access_code_is_withheld_at_any_depth(tmp_path, clock,
                                                                     stdout):
    line = relay_line(tmp_path, clock, stdout, {
        "serial": SERIAL, "deep": {"list": [{"Serial": SERIAL, "access_code": ACCESS_CODE}]}})
    assert line["serial"] == WITHHELD
    assert line["deep"] == {"list": [{"Serial": WITHHELD, "access_code": WITHHELD}]}
    assert sorted(line["withheld"]) == ["deep.list.0.Serial", "deep.list.0.access_code",
                                        "serial"]
    assert SERIAL not in stdout.getvalue() and ACCESS_CODE not in stdout.getvalue()


def test_a_field_named_values_holding_an_object_is_withheld_whole(tmp_path, clock, stdout):
    line = relay_line(tmp_path, clock, stdout, {"addition": {"values": dict(PLANTED)}})
    assert line["addition"] == {"values": WITHHELD}
    assert ADDRESS not in stdout.getvalue()


def test_a_list_of_the_values_names_is_written_as_it_is(tmp_path, clock, stdout):
    line = relay_line(tmp_path, clock, stdout, {"values": ["access_code", "address"]},
                      event="connection_change")
    assert line["values"] == ["access_code", "address"]


@pytest.mark.parametrize("word", ["already_added", "not_accepting", "not_added", "removed"])
def test_an_additions_result_word_is_written_as_it_is(tmp_path, clock, stdout, word):
    assert word in RESULT_WORDS
    line = relay_line(tmp_path, clock, stdout, {"results": {"access_code": word}},
                      event="connection_change")
    assert line["results"] == {"access_code": word}


# The connector's telemetry: in the log files, never printed.

@pytest.mark.parametrize("event, fields", [
    ("printer_connecting", {"attempt": 1, "printer_address": ADDRESS, "found_by": "typed"}),
    ("printer_probe", {"case": "no_answer", "address_now": ADDRESS, "address_then": ADDRESS}),
    ("printer_followed", {"from": ADDRESS, "to": ADDRESS, "found_by": "searched"}),
    ("printer_follow_refused", {"address": ADDRESS, "found_by": "searched"}),
    ("note", {"kind": "model_answer", "answer": f"sn {SERIAL} at {ADDRESS}"}),
    ("printer_certificate", {"port": "status", "issuer": f"BBL {SERIAL}"}),
    ("error", {"kind": "OSError", "message": f"connect {ADDRESS} refused", "trace": SERIAL}),
    ("printer_connect_failed", {"attempt": 2, "reason": "refused",
                                "detail": f"{ADDRESS}:8883 refused"}),
    ("printer_message", {"printer": PRINTER, "message": {"print": {"sn": SERIAL}}}),
])
def test_a_telemetry_line_that_may_name_an_address_or_serial_is_kept_never_printed(
        tmp_path, clock, stdout, event, fields):
    line = relay_line(tmp_path, clock, stdout, {"connector": CONNECTOR, **fields},
                      component="connector", event=event)
    assert line["event"] == event
    assert SERIAL in json.dumps(line) or ADDRESS in json.dumps(line), \
        "kept in the log files as the connector sent it"
    assert stdout.getvalue().count(SERIAL) == stdout.getvalue().count(ADDRESS) == 0


def test_a_telemetry_line_of_a_printed_event_is_printed(tmp_path, clock, stdout):
    relay_line(tmp_path, clock, stdout, {"connector": CONNECTOR, "paired": True},
               component="connector", event="connector_started")
    assert '"event": "connector_started"' in stdout.getvalue()


#: The text fields of the printed events, each named for what it holds: none can hold a
#: printer's IP address or serial number.
PRINTED_TEXTS = {"relay_host", "printer_model", "code_of", "tls_version", "since",
                 "printer_state", "print_stop", "watch", "warning_answer", "why", "change_id", "code", "stage"}
#: The one free text printed: why the connector could not fetch its code from PenguinSlicer
#: at its start, which concerns PenguinSlicer's address, never the printer's.
PRINTED_DETAILS = {("connector_started", "fetch_error")}


def test_every_printed_event_is_one_the_relay_takes_with_no_free_text_from_the_computer():
    assert PRINTED_CONNECTOR_EVENTS <= set(telemetry.EVENTS)
    for event in sorted(PRINTED_CONNECTOR_EVENTS):
        row = telemetry.EVENTS[event]
        assert not row["open"], event
        for name, kind in row["fields"].items():
            assert kind not in (telemetry.DETAIL, telemetry.TRACE) or \
                (event, name) in PRINTED_DETAILS, (event, name)
            assert "address" not in name and "serial" not in name, (event, name)
            if kind == telemetry.TEXT:
                assert name in PRINTED_TEXTS, (event, name)


# The writer's own rule.

def test_a_thread_withholds_its_values_only_while_it_holds_them(tmp_path, clock, stdout):
    log = Log(clock, stdout, FolderBucket(tmp_path / "log", clock))
    with log_module.withholding(lambda: [SERIAL, "ab"]):
        log.write("held", note=f"{SERIAL} ab", **{SERIAL: 1})
    log.write("free", note=SERIAL)
    held, free = [json.loads(text) for text in stdout.getvalue().splitlines()]
    # a value shorter than the relay's shortest username (3) is not looked for
    assert held["note"] == f"{WITHHELD} ab" and WITHHELD in held and SERIAL not in held
    assert free["note"] == SERIAL


def test_a_value_of_the_shortest_length_the_relay_takes_is_withheld_in_any_text(
        tmp_path, clock, stdout):
    """The relay takes an access code from 4 characters and a username from 3, so the log looks
    for a held value from 3: one is withheld in free text and a trace, not only under the names
    the log withholds (the stage 2 review's F13)."""
    from penguin_delivery_relay.connection_change import access_code_refusal, username_refusal

    assert access_code_refusal("Ab3$") is None and access_code_refusal("Ab3") is not None
    assert username_refusal("Zq9") is None and username_refusal("Zq") is not None
    assert log_module.SHORTEST_WITHHELD == 3
    log = Log(clock, stdout, FolderBucket(tmp_path / "log", clock))
    with log_module.withholding(lambda: ["Ab3$", "Zq9"]):
        log.write("held", trace="failed with Ab3$ and Zq9")
    [held] = [json.loads(text) for text in stdout.getvalue().splitlines()]
    assert held["trace"] == f"failed with {WITHHELD} and {WITHHELD}"
