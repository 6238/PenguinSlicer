"""A Prusa through the front server (contracts/wizard-front-server.md, "To be built: Prusa
printers"): the bodies its routes take and refuse, the file its Download gives, what the log
keeps of it, and what the front server tells the relay of the connector version served. Against
the stand-in relay, and through the real one for what the two decide together. Every username and
password here is made up."""

import io
import json
import zipfile

import pytest

import relay_fake
from front_helpers import Lines, environ, shut, sign_in
from penguin_front.app import create_app
from penguin_front.reduced_log import Record
from penguin_front.relaying import WITHHELD, relay_log
from penguin_front.settings import Settings, SettingError
from printer_helpers import ASKER, app, bucket, calls, client, log, open_, relay  # noqa: F401
from sliced_helpers import EXAMPLES, JOB, SUMMARY, get, write_stored
from test_connector_versions import EARLIER, EARLIER_BUILT, app_with, make_version
from test_real_relay import AGENT, IDLE, Connector, page, paired, real

ADDRESS, USERNAME, PASSWORD = "192.0.2.160", "planteduser", "planted-password"
LOGIN = {"username": USERNAME, "password": PASSWORD}
VALUES = {"address": ADDRESS, **LOGIN}
CHANGE = "/api/printer/connection-change"
ABILITIES = ["print_stop", "prusa_link"]


def example(name):
    """The contract's example, in `to-be-built/` or as built."""
    waiting = EXAMPLES / "to-be-built" / name
    return json.loads((waiting if waiting.exists() else EXAMPLES / name).read_text())


ADD = dict(example("wizard-front/printer-add-request-prusa.json"), values=VALUES)
TO_CHANGE = dict(example("wizard-front/printer-connection-change-request-prusa.json"), values=LOGIN)
PRINTER = TO_CHANGE["printer"]


def post(client, path, body):
    return open_(client, "POST", path, data=json.dumps(body))


def refused(answer):
    assert (answer.status_code, answer.get_json()["code"]) == (400, "front.bad_request")
    assert not any(value in answer.get_data(as_text=True) for value in VALUES.values())


# The bodies.

def test_an_addition_reaches_the_relay_with_its_kind(client, relay):
    assert post(client, "/api/printer/printers", ADD).status_code == 202
    assert calls(relay, "add_printer") == [{
        "asker": ASKER, "connector": ADD["connector"], "name": ADD["name"], "values": VALUES,
        "addition": ADD["addition"], "kind": "prusa"}]


@pytest.mark.parametrize("body", [
    dict(ADD, kind="other"), dict(ADD, kind=["prusa"]), dict(ADD, kind="bambu"),
    {name: value for name, value in ADD.items() if name != "kind"},
    dict(ADD, values=LOGIN), dict(ADD, values=dict(VALUES, serial="0938TESTSERIAL01")),
    dict(ADD, values=dict(VALUES, password=7)), dict(ADD, values=dict(VALUES, password="x" * 1025))])
def test_an_addition_of_another_shape_is_refused_and_names_no_value(client, relay, body):
    refused(post(client, "/api/printer/printers", body))
    assert calls(relay, "add_printer") == []


def test_a_change_reaches_the_relay(client, relay):
    assert post(client, CHANGE, TO_CHANGE).status_code == 202
    assert calls(relay, "connection_change")[0]["values"] == LOGIN


def test_a_change_with_values_of_two_kinds_is_refused(client, relay):
    refused(post(client, CHANGE, dict(TO_CHANGE, values=dict(LOGIN, access_code="12345678"))))
    assert calls(relay, "connection_change") == []


# Download.

GCODE = b"; made up\nG28\n" * 100_000


def archive():
    held = io.BytesIO()
    with zipfile.ZipFile(held, "w", zipfile.ZIP_DEFLATED) as files:
        files.writestr("Metadata/plate_1.gcode", GCODE)
        files.writestr("Metadata/slice_info.config", "<config/>")
    return held.getvalue()


@pytest.mark.parametrize("summary, query, gcode", [
    ("prusa", "?as=printer", True), ("prusa", "", False), ("bambu", "?as=printer", False)])
def test_download_gives_the_file_the_printer_takes(client, bucket, summary, query, gcode):
    summary = example("sliced-file-prusa.json") if summary == "prusa" else SUMMARY
    whole = archive()
    write_stored(bucket, summary=summary, file=whole)
    answer = get(client, f"/api/slices/{JOB}/file{query}", buffered=True)
    data, name = (GCODE, summary["file"].removesuffix(".3mf")) if gcode else (whole, summary["file"])
    assert answer.status_code == 200 and answer.get_data() == data
    assert answer.headers["Content-Type"].split(";")[0] == (
        "text/x.gcode" if gcode else "application/octet-stream")
    assert answer.headers["Content-Length"] == str(len(data))
    assert answer.headers["Content-Disposition"] == f'attachment; filename="{name}"'


# The log.

def test_a_results_words_are_written_and_a_username_and_a_password_are_not(log):
    write = relay_log(log)
    write("relay", "connection_change", {"results": {"username": "rejected", "password": "not_prusalink"}})
    write("relay", "connection_change", {"results": {"username": USERNAME}, "password": PASSWORD})
    said, held = log.events("connection_change")
    assert said["results"] == {"username": "rejected", "password": "not_prusalink"}
    assert (held["results"], held["password"]) == ({"username": WITHHELD}, WITHHELD)



def test_the_reduced_record_keeps_a_prusas_names_of_the_catalog_and_the_reason():
    line = {"component": "relay", "event": "connector_lacks_kind", "group": "b" * 24, "kind": "prusa",
            "why": "not_out", "on": "add", "printer_model": "Prusa MK3S+", "model": "MK3S+",
            "printer_profile": "Prusa MK3S+ 0.4 nozzle", "process": "0.20mm Speed @MK3S 0.4"}
    assert Record(()).kept(line) == dict(line, reduced=True)


def test_a_prusas_answer_leaves_a_line_of_what_it_does():
    record = Record(())

    def heard(path, status, body):
        return record.kept({"time": "2026-12-29T17:31:04Z", "component": "connector", "event": "printer_message",
                            "group": "b" * 24, "connector": "d1", "printer": "p1",
                            "message": {"prusalink": {"path": path, "status": status, "body": body}}})

    [message] = example("connector-relay/telemetry-prusa.json")["printer_messages"]
    said = message["message"]["prusalink"]
    first = heard(**said)
    assert first["event"] == "printer_state"
    assert {name: first[name] for name in ("prusalink_status", "prusalink_state", "prusalink_job", "percent")} == {
        "prusalink_status": 200, "prusalink_state": "ATTENTION", "prusalink_job": True, "percent": 40}
    assert heard(**said) is None
    assert heard("/api/v1/job", 200, {"file": {"display_name": "Plantwell bracket"}}) is None
    without = heard("/api/v1/status", 503, {"title": "Plantwell"})
    assert (without["prusalink_status"], without["prusalink_state"]) == (503, None)
    assert "Plantwell" not in json.dumps(without)


# What a restart would give.

@pytest.mark.parametrize("version, macos, windows", [
    (None, None, None), ({}, set(), set()), ({"abilities": ABILITIES}, set(ABILITIES), set(ABILITIES)),
    ({"abilities": ABILITIES, "earlier": {"mac": {"code": EARLIER, "built": EARLIER_BUILT}}},
     set(), set(ABILITIES))])
def test_the_relay_is_told_what_the_program_served_for_each_system_can_do(tmp_path, clock, version, macos, windows):
    folder = None if version is None else make_version(tmp_path / "version", **version)
    told = app_with(tmp_path, clock, folder).extensions["penguin_front"]["relay"].made_with["settings"]
    assert (told.program_abilities("macOS"), told.program_abilities("Windows")) == (macos, windows)
    assert told.program_abilities("Plan 9") is None


def test_what_is_served_now_says_what_its_programs_can_do(tmp_path, clock):
    """The deploy command makes a connector version again from this answer."""
    app = app_with(tmp_path, clock, make_version(tmp_path / "version", abilities=ABILITIES))
    assert app.test_client().get("/connector/current").json["abilities"] == ABILITIES


@pytest.mark.parametrize("abilities", ["prusa_link", ["Prusa Link"], [7]])
def test_abilities_of_another_form_stop_the_start(tmp_path, clock, abilities):
    with pytest.raises(SettingError, match="not of its form in abilities"):
        app_with(tmp_path, clock, make_version(tmp_path / "version", abilities=abilities))


# Through the real relay.

@pytest.mark.parametrize("earlier, os, word", [
    ({}, "macOS", "restart"), ({"mac": {"code": EARLIER, "built": EARLIER_BUILT}}, "macOS", "not_out"),
    ({"mac": {"code": EARLIER, "built": EARLIER_BUILT}}, "Windows", "restart")])
def test_whether_a_restart_gives_a_connector_of_before_the_ability_is_told_and_decides_an_addition(
        tmp_path, clock, standin, bucket, earlier, os, word):
    """What only the two together show: the relay's word rests on the connector version that the
    front server serves."""
    folder = make_version(tmp_path / "version", abilities=ABILITIES, earlier=earlier)
    app = create_app(Settings.from_environ(environ(tmp_path, PENGUIN_SLICE_URL=standin.url,
                                                   PENGUIN_CONNECTOR_VERSION_DIR=str(folder))),
                     clock=clock, log=Lines(), state_bucket=bucket, relay_package=real)
    try:
        client = app.test_client()
        sign_in(client)
        connector = Connector(app.test_client())
        before = ",".join(sorted(set(AGENT["X-PenguinSlicer-Abilities"].split(",")) - {"prusa_link"}))
        connector.headers = lambda: dict(AGENT, Authorization=f"Bearer {connector.token}",
                                         **{"X-PenguinSlicer-Abilities": before})
        paired(client, connector)
        assert connector.sync(dict(IDLE, os=os)).status_code == 200
        [listed] = page(client, "GET", "/api/printers").get_json()["connectors"]
        assert listed["adds"] == {"prusa": word}
        answer = page(client, "POST", "/api/printer/printers", json=dict(ADD, connector=connector.connector))
        assert (answer.status_code, answer.get_json()["code"]) == (409, "delivery.connector_lacks_kind")
        # A Prusa's values are not a Bambu Lab printer's: only the relay knows which this one is.
        refused(page(client, "POST", CHANGE, json={"printer": connector.printer, "values": LOGIN}))
    finally:
        shut(app, standin)
