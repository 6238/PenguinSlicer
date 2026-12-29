"""A Prusa through the front server (contracts/wizard-front-server.md, "Prusa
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

ADDRESS, PLANTED = "192.0.2.160", ("planteduser", "planted made up words")
LOGIN = {"username": PLANTED[0], "password": PLANTED[1]}
VALUES = {"address": ADDRESS, **LOGIN}
TOO_LONG = "x" * 1025
CHANGE = "/api/printer/connection-change"
ABILITIES = ["print_stop", "prusa_link", "prusa_models"]


def example(name):
    return json.loads((EXAMPLES / name).read_text())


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
        "addition": ADD["addition"], "kind": "prusa", "model": "Prusa MK4S"}]
    # A page of before names no model: the relay takes it for an MK3S+.
    assert post(client, "/api/printer/printers", {k: v for k, v in ADD.items() if k != "model"}).status_code == 202
    assert "model" not in calls(relay, "add_printer")[1]


@pytest.mark.parametrize("body", [
    dict(ADD, kind="other"), dict(ADD, model="Prusa iX"), dict(ADD, model=["Prusa MK4S"]), dict(ADD, kind=["prusa"]), dict(ADD, kind="bambu"),
    {name: value for name, value in ADD.items() if name != "kind"},
    dict(ADD, values=LOGIN), dict(ADD, values=dict(VALUES, serial="0938TESTSERIAL01")),
    dict(ADD, values=dict(VALUES, password=7)), dict(ADD, values=dict(VALUES, password=TOO_LONG))])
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
    words = dict(zip(LOGIN, ("rejected", "not_prusalink")))
    write("relay", "connection_change", {"results": words})
    write("relay", "connection_change", {"results": {"username": PLANTED[0]}, "password": PLANTED[1]})
    said, held = log.events("connection_change")
    assert said["results"] == words
    assert (held["results"], held["password"]) == ({"username": WITHHELD}, WITHHELD)



def test_the_reduced_record_keeps_a_prusas_names_of_the_catalog_and_the_reason():
    line = {"component": "relay", "event": "connector_lacks_kind", "group": "b" * 24, "kind": "prusa",
            "why": "not_out", "on": "add", "printer_model": "Prusa MK3S+", "model": "MK3S+",
            "printer_profile": "Prusa MK3S+ 0.4 nozzle", "process": "0.20mm Speed @MK3S 0.4"}
    assert Record(()).kept(line) == dict(line, reduced=True)


def heard_by(record):
    def heard(path, status, body, method="GET", **more):
        return record.kept({"time": "2026-12-29T17:31:04Z", "component": "connector", "event": "printer_message",
                            "group": "b" * 24, "connector": "d1", "printer": "p1",
                            "message": {"prusalink": {"method": method, "path": path, "status": status,
                                                      "body": body, **more}}})
    return heard


def test_a_prusas_answer_leaves_a_line_of_what_it_does():
    heard = heard_by(Record(()))
    [message, _upload] = example("connector-relay/telemetry-prusa.json")["printer_messages"]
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


def test_what_explains_an_untried_prusa_is_in_the_reduced_record():
    """Its models and versions, each refusal in PrusaLink's words, the upload and the storage; no
    name of a part, serial number, address, user name or host name."""
    record = Record(())
    heard = heard_by(record)
    line = {"component": "relay", "event": "prusa_stated", "group": "b" * 24, "connector": "d1", "printer": "p1",
            "model": "Prusa CORE One", "stated_model": "Prusa MK4S", "stated_as": "1.4.1",
            "firmware": "9.2.0+13478", "prusalink_version": "2.1.2", "api_version": "2.0.0"}
    assert record.kept(line) == dict(line, reduced=True)
    assert record.kept(dict(line, stated_as="PrusaLink I3MK3S"))["stated_as"] == "PrusaLink I3MK3S"
    assert "stated_as" not in record.kept(dict(line, stated_as="plantwell.local"))

    upload = example("connector-relay/telemetry-prusa.json")["printer_messages"][1]["message"]["prusalink"]
    name = "Plantwell_bracket-20261229-0940-j5b20e7c4.gcode"
    said = dict(upload, path=f"/api/v1/files/usb/{name}", body=f"No room for {name} at 192.0.2.160")
    sent = heard(**said)
    assert (sent["event"], sent["path"], sent["prusalink_status"], sent["said"]) == (
        "prusalink_upload", "/api/v1/files/usb/[file]", 507, "No room for [file] at [address]")
    assert (sent["bytes"], sent["bytes_sent"], sent["took_ms"], sent["broke"]) == (4120833, 1048576, 2140, None)
    broken = heard(**dict(said, status=None, body=None, upload=dict(upload["upload"], broke="the connection was broken off")))
    assert (broken["said"], broken["broke"]) == (None, "the connection was broken off")
    named = heard(**dict(said, status=None, body=None, upload=dict(
        upload["upload"], broke=f"{name} broke off at 192.0.2.160, plantwell.local:8080 and plantwell:8080")))
    assert named["broke"] == "[file] broke off at [address], [address] and [address]"
    added = {"component": "relay", "event": "printer_addition", "group": "b" * 24, "printer": "p1", "kind": "prusa",
             "result": "not_prusalink", "detail": "http://plantwell.local/ answered 404: HTTP/1.1 at 192.0.2.160"}
    assert record.kept(added)["detail"] == "http://[address]/ answered 404: HTTP/1.1 at [address]"

    lost = heard("/api/v1/job/18", 502, "507: no way to plantwell.local.", method="DELETE")
    assert lost["said"] == "507: no way to [address]."
    storage = heard("/api/v1/storage", 200, {"storage_list": [
        {"type": "USB", "path": "/usb/", "name": "Plantwell", "available": False, "read_only": False}]})
    assert (storage["event"], storage["storage"]) == (
        "prusalink_storage", [{"type": "USB", "available": False, "read_only": False}])

    refusal = {"title": "Conflict", "text": "Not printing", "hostname": "plantwell"}
    stop = heard("/api/v1/job/17", 409, refusal, method="DELETE")
    assert (stop["event"], stop["method"], stop["path"], stop["prusalink_status"], stop["said"]) == (
        "prusalink_refused", "DELETE", "/api/v1/job/17", 409, "Conflict Not printing")
    assert heard("/api/v1/job/17", 409, refusal, method="DELETE") is not None
    # A question asked again and again is one line while it is refused in the same words.
    assert heard("/api/v1/job", 401, None)["prusalink_status"] == 401
    assert heard("/api/v1/job", 401, None) is None
    assert heard("/api/version", 404, "<html>plantwell.local</html>")["said"] is None
    assert heard("/api/v1/info", 200, {"serial": "10589-3742441630007F2K", "hostname": "plantwell"}) is None
    written = json.dumps([sent, broken, named, lost, storage, stop]).lower()
    assert "plantwell" not in written and "192.0.2" not in written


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
        before = ",".join(sorted(set(AGENT["X-PenguinSlicer-Abilities"].split(",")) - {"prusa_link", "prusa_models"}))
        connector.headers = lambda: dict(AGENT, Authorization=f"Bearer {connector.token}",
                                         **{"X-PenguinSlicer-Abilities": before})
        paired(client, connector)
        assert connector.sync(dict(IDLE, os=os)).status_code == 200
        [listed] = page(client, "GET", "/api/printers").get_json()["connectors"]
        assert listed["adds"] == {"prusa": word, "prusa_models": word}
        answer = page(client, "POST", "/api/printer/printers", json=dict(ADD, connector=connector.connector))
        assert (answer.status_code, answer.get_json()["code"]) == (409, "delivery.connector_lacks_kind")
        # A Prusa's values are not a Bambu Lab printer's: only the relay knows which this one is.
        refused(page(client, "POST", CHANGE, json={"printer": connector.printer, "values": LOGIN}))
    finally:
        shut(app, standin)
