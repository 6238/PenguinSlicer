"""The reduced record (penguin_front/reduced_log.py): every kind of line the front server, the
relay, the page, a printer connector and the slice service can write, with made-up names, a
serial number and addresses in every field, and none of them afterwards in the log bucket, the
printed output or what goes to Sentry; the same lines whole for a group kept in full; and which
group decides."""

import io
import json
import types
from pathlib import Path

import flask
import pytest
import test_log_reading as reading
import test_log_reading_sends_names as sends_names
from penguin_delivery_relay import telemetry

from front_helpers import front
from panel_helpers import pick_body, post_pick
from penguin_front import reduced_log, sentry
from penguin_front.buckets import FolderBucket
from penguin_front.cookie import Identity
from penguin_front.identity import GROUP_HEADER
from penguin_front.log import Log
from penguin_front.reduced_log import Record
from penguin_front.settings import Settings, SettingError
from penguin_front.slice_client import log_header
from pick_fixtures import *  # noqa: F403 - the fixtures
from sentry_helpers import kept_lines, routed

CONTRACTS = Path(__file__).resolve().parents[2] / "contracts"
FULL, OTHER = "aaaaaaaaaaaaaaaaaaaaaaaa", "bbbbbbbbbbbbbbbbbbbbbbbb"
TEXTS = json.loads((CONTRACTS / "examples" / "reduced-texts.json").read_text())["cases"]
PLANTED = {"person": "Dana Plantwell", "group": "Plantwell Robotics", "part": "Plantwell bracket",
           "document": "Plantwell drivetrain", "printer": "Plantwell H2S", "file": "Plantwell_bracket",
           "profile": "Plantwell PETG", "serial": "09X00A123456789", "ipv4": "192.0.2.77",
           "ipv6": "2001:db8::77", "mail": "dana@plantwell.example"}
#: How a text of the code's own holds a name: quoted, or one the line carries itself.
TEXT = (f"reading '{PLANTED['part']}' of \"{PLANTED['document']}\" by {PLANTED['person']} at "
        f"{PLANTED['ipv4']}:8883 and {PLANTED['ipv6']}, serial {PLANTED['serial']}, {PLANTED['mail']}, "
        f"for {PLANTED['printer']} with {PLANTED['part']}")
NAMED = {"user_name": PLANTED["person"], "printer_name": PLANTED["printer"], "connector_name": PLANTED["printer"],
         "group_name": PLANTED["group"], "profile_name": PLANTED["profile"], "filament_name": PLANTED["profile"],
         "part": {"name": PLANTED["part"]}, "parts": {"k1": {"name": PLANTED["part"], "sha256": "ab" * 32}},
         "instances": [{"name": PLANTED["file"] + " #1", "ref": "k1"}],
         "groups": [{"id": OTHER, "name": PLANTED["group"]}], "serial": PLANTED["serial"],
         "printer_address": PLANTED["ipv4"], "body": json.dumps([{"name": PLANTED["part"]}]),
         "pick": json.dumps({"name": PLANTED["part"]}), "message": TEXT, "a_field_added_later": PLANTED["part"],
         "context": {"document_id": OTHER, "document_name": PLANTED["document"]},
         "lost": {"printers": [PLANTED["printer"]], "filaments": []}}
FIELDS = sorted(frozenset().union(*(getattr(reduced_log, name) for name in (
    "IDS", "WORDS", "MOMENTS", "CODE", "CATALOG", "FREE", "OUTSIDE", "WITHIN")), reduced_log.KINDS, {"file"}) - NAMED.keys()
    - {"time", "component", "event", "group", "user_key", "incident"})
EVERY_EVENT = [(component, event) for component, rows in sentry.ROUTES.items() for event in rows] + [
    ("connector", event) for event in telemetry.EVENTS] + [("slice", "slice_job"), ("slice", "part_upload")]


@pytest.fixture(autouse=True)
def _no_secret_written():
    """The suite's secret watch, off for this file: its values are planted on purpose."""
    yield


def every_line(group):
    """A line of every event, every field that a reduced line can keep holding a planted text."""
    for component, event in EVERY_EVENT:
        yield component, event, {"group": group, "user_key": "u1", **{name: TEXT for name in FIELDS}, **NAMED,
                                **({"groups": [{"id": FULL, "name": PLANTED["group"]}]} if group == FULL else {})}


def planted_in(text):
    return [name for name, value in PLANTED.items() if value in text]


@pytest.mark.parametrize("case", TEXTS, ids=[case["text"][:30] for case in TEXTS])
def test_a_text_is_kept_as_the_contract_says_and_a_kept_one_stays(case):
    kept = reduced_log.text(case["text"], case["names"])
    assert kept == case["kept"]
    assert reduced_log.text(kept, case["names"]) == kept


@pytest.mark.parametrize("group", [OTHER, None])
def test_no_line_of_any_kind_holds_a_name_a_serial_number_or_an_address(tmp_path, clock, sentry_sent, sentry_lines,
                                                                        group):
    _sender, log, _said = routed(tmp_path, clock)
    log.record = Record((FULL,))
    for component, event, fields in every_line(group):
        if component == "slice":
            log.gather([{"component": component, "event": event, **fields}])
        else:
            log.write_as(component, event, **fields)
        clock.advance(86_400)                    # each a new day: no limit holds a line back
    kept = kept_lines(log)
    assert len(kept) == len(EVERY_EVENT) and all(line["reduced"] for line in kept)
    assert len(sentry_sent) > 5 and len(sentry_lines) > 5
    assert planted_in(json.dumps(kept)) == []
    assert planted_in(log.stdout.getvalue()) == []
    assert planted_in(json.dumps([sentry_sent, sentry_lines])) == []
    assert all(line["user_key"] == "u1" for line in kept)


def test_no_field_holds_a_name_that_stands_alone_in_it():
    """But for the texts of the code's own (`FREE`), which name what they quote, and a name of one
    word where the code writes an id, a name of its own or a kind of computer: no form tells them apart.
    `file` is none of these, since a sliced file is named after its part."""
    record = Record(())
    one_word = reduced_log.IDS | reduced_log.CODE | reduced_log.KINDS.keys() | {"route", "exception_class"}
    assert "file" in FIELDS and "file" not in one_word
    for name in FIELDS:
        for value in PLANTED.values():
            for held in (value, [value], {"name": value, name: value}):
                line = {"component": "front", "event": "error", name: held}
                kept = json.dumps(record.kept(line))
                if name not in reduced_log.FREE or value in (PLANTED["serial"], PLANTED["ipv4"], PLANTED["ipv6"]):
                    allowed = [PLANTED["file"]] if name in one_word else []
                    assert [one for one in PLANTED.values() if one in kept and one not in allowed] == [], (name, held)


@pytest.mark.parametrize("field, names", [
    ("alias", ["Prusament PETG", "Elegoo PAHT-CF", "addnorth PA Adura", "BETA PLA", "FilAr PLA", "COEX NYLEX PA6-CF"]),
    ("filament", ["Generic PETG @BBL H2S", "Elas ASA @MK4S HF0.4", "NIT PLA @System", "Eolas Prints PLA @CORE One"]),
    ("process", ["0.24mm Balanced Quality @BBL H2S 0.6 nozzle", "0.20mm Speed @MK3S 0.4", "0.15mm Standard @MK3.5",
                 "0.20mm STRUCTURAL @MK4S HF0.4", "0.15mm Standard @MINIIS", "0.10mm FAST DETAIL @CORE One L 0.4",
                 "0.20mm Speed @Prusa XL 0.4"]),
    ("printer_profile", ["Bambu Lab H2S 0.6 nozzle", "Prusa CORE One L HF 0.4 nozzle", "Prusa MINI+ 0.25 nozzle"]),
    ("model", ["MK3S+", "MK3.5", "MK4", "MK4S", "MINI+", "XL", "CORE One", "CORE One L"])])
def test_a_name_of_the_profile_catalog_is_kept(field, names):
    record = Record(())
    for name in names:
        assert record.kept({"component": "front", "event": "error", field: name})[field] == name


def test_a_file_is_kept_only_where_it_is_a_file_of_the_code():
    name = PLANTED["file"] + "_plus1-20261229-0810.gcode.3mf"
    kept = reduced("relay", "delivery_stage", file=name, frames=[{"file": "penguin_front/app.py"}, {"file": name}])
    assert "file" not in kept and kept["frames"] == [{"file": "penguin_front/app.py"}, {}]


@pytest.mark.parametrize("groups, names", [((OTHER,), []), ((FULL,), [PLANTED["person"]])])
def test_a_plain_error_line_reaches_sentry_with_no_name_of_another_groups_user(tmp_path, clock, sentry_sent, groups,
                                                                               names):
    """Nothing in the line needs taking out: only the sign-in of its request holds the name."""
    _sender, log, _said = routed(tmp_path, clock)
    log.record = Record((FULL,))
    with flask.Flask("test").test_request_context("/"):
        flask.g.penguin_identity = types.SimpleNamespace(user_id="u1", user_name=PLANTED["person"],
                                                         groups=tuple((one, PLANTED["group"]) for one in groups))
        log.write_as("front", "error", code="front.unexpected", status=500, user_key="u1", error_kind="service")
    [event] = sentry_sent
    assert "u1" in json.dumps(event)
    assert [name for name in PLANTED.values() if name in json.dumps(event)] == names


def test_a_line_about_the_logs_own_failure_is_reduced(tmp_path, clock, sentry_sent, monkeypatch):
    _sender, log, _said = routed(tmp_path, clock)
    log.record = Record((FULL,))

    def refused(*_args, **_kwargs):
        raise OSError(f"'{PLANTED['part']}' at {PLANTED['ipv4']} for {PLANTED['mail']}, {PLANTED['serial']}")
    monkeypatch.setattr(log.bucket, "put", refused)
    log.write_as("front", "start")
    assert log.flush() is None
    assert "log_bucket_unwritable" in log.stdout.getvalue() and len(sentry_sent) == 1
    said = log.stdout.getvalue() + json.dumps(sentry_sent)
    assert planted_in(said) == []


def test_the_same_lines_of_a_group_kept_in_full_are_whole(tmp_path, clock, sentry_sent, sentry_lines):
    _sender, log, _said = routed(tmp_path, clock)
    log.record = Record((FULL,))
    given = []
    for component, event, fields in every_line(FULL):
        if component != "slice":
            given.append(json.loads(json.dumps({"component": component, "event": event, **fields})))
            log.write_as(component, event, **fields)
            clock.advance(86_400)
    kept = [{key: value for key, value in line.items() if key not in ("time", "incident")} for line in kept_lines(log)]
    assert kept == given


# -- One line of each kind the table names --------------------------------------------------

def reduced(component, event, **fields):
    return Record(()).kept({"component": component, "event": event, **fields})


def test_an_answer_of_onshapes_keeps_its_status_size_and_how_many_parts():
    body = json.dumps([{"name": PLANTED["part"], "partId": "JHD"}, {"name": "b", "partId": "JHE"}])
    line = {"user_key": "u1", "step": "parts", "status": 200, "bytes": 210, "cut": False,
            "endpoint": f"/parts/d/{OTHER}/w/{FULL}/e/{OTHER}/partid/JHD/stl"}
    assert reduced("front", "onshape_answer", body=body, **line) == {
        "component": "front", "event": "onshape_answer", **line, "parts_listed": 2, "reduced": True}


def test_a_panel_message_keeps_its_name_its_status_and_its_ids():
    message = {"messageName": "REQUESTED_SELECTION", "messageId": "penguinslicer-1", "note": PLANTED["part"],
               "status": {"statusCode": "SUCCESS", "text": PLANTED["part"]},
               "selections": [{"selectionType": "BODY", "selectionId": "JHD", "name": PLANTED["part"]}]}
    kept = reduced("onshape", "panel_message_heard", origin="https://plantwell.onshape.com",
                   message=json.dumps(message))
    assert kept["origin"] == "other"
    assert json.loads(kept["message"]) == {
        "messageName": "REQUESTED_SELECTION", "messageId": "penguinslicer-1", "status": {"statusCode": "SUCCESS"},
        "selections": [{"selectionType": "BODY", "selectionId": "JHD"}]}


def test_a_text_from_the_page_or_a_connector_keeps_the_failures_class_and_its_place():
    detail = f"TypeError: cannot read {PLANTED['part']} at parts.3f9a1c2b7e04.js:12:40 slice.part_missing"
    assert reduced("wizard", "failure_report", detail=detail)["detail"] == \
        "TypeError parts.3f9a1c2b7e04.js:12:40 slice.part_missing"
    assert "detail" not in reduced("connector", "note", detail=r"C:\Users\Dana\connector")


SENT = "Plantwell bracket; 2's-j0123abc.gcode.3mf"


@pytest.mark.parametrize("component, event, said, kept", [
    ("connector", "upload_failed", "the printer answered: 553 Could not create file.", None),
    ("connector", "upload_failed", f"the printer answered: 553 {SENT}: No space left on device",
     "the printer answered: 553 [file]: No space left on device"),
    ("connector", "upload_failed", "reply none; library said: Exception occurred: 553 Could not create file.", None),
    ("connector", "file_removed", "550 Delete operation failed.", None),
    ("connector", "file_removed", f"550 /{SENT}: Permission denied", "550 [file]: Permission denied"),
    ("connector", "file_removed", "550 Could not delete /[file]; its listing does not hold it", None),
    ("connector", "printer_connect_failed", f"192.0.2.77:8883 refused serial {PLANTED['serial']}",
     "[address]:8883 refused serial …6789"),
    ("connector", "printer_connect_failed", "prusalink.local answered 401: Unauthorized",
     "[address] answered 401: Unauthorized"),
    ("connector", "printer_connection_lost", "keep alive timeout", None),
    ("relay", "delivery_ended", f"PUT /api/v1/files/usb/{SENT} answered 507: Failed to create file",
     "[file] answered 507: Failed to create file"),
    ("relay", "delivery_ended", r"C:\Users\Dana Plantwell\AppData\start.json: disk full", "[path]: disk full"),
    ("relay", "delivery_ended", "/Users/Dana Plantwell/Library/start.json: disk full", "[path]: disk full")])
def test_what_a_printer_answered_to_a_failure_is_kept_without_names_and_addresses(component, event, said, kept):
    line = reduced(component, event, reason=said, detail=said)
    assert (line["reason"], line["detail"]) == (kept or said,) * 2


def test_a_printers_fault_codes_are_kept():
    codes = ["0300-8003", "0300-400C", "0C00-0300-0002-0013"]
    line = reduced("relay", "delivery_ended", printer_codes=[*codes, PLANTED["part"]])
    assert line["printer_codes"] == codes
    assert reduced("relay", "warning_answer_refused", err_code="0300800A")["err_code"] == "0300800A"


def test_a_path_keeps_the_words_of_the_routes_and_the_ids():
    record = Record(())
    record.know_paths(["/api/slices/<job>/file"])
    assert record.path("/api/slices/j18b82be40bed9734/file?name=x") == "/api/slices/j18b82be40bed9734/file"
    assert record.path("/api/Plantwell") == "/api/…"


def test_a_followed_printer_says_that_its_address_changed_and_a_serial_its_end():
    kept = reduced("connector", "printer_followed", **{"from": "192.0.2.77", "to": "192.0.2.78"},
                   serial=PLANTED["serial"])
    assert kept == {"component": "connector", "event": "printer_followed", "address_changed": True,
                    "serial_end": "6789", "reduced": True}


def test_a_printers_messages_leave_a_line_when_what_it_does_changed_and_every_five_minutes(tmp_path, clock):
    log = Log(clock, io.StringIO(), FolderBucket(tmp_path / "log", clock), record=Record((FULL,)))

    def heard(group=OTHER, **said):
        log.write_as("connector", "printer_message", False, group=group, connector="d1", printer="p1", boot="b1", seq=1,
                     message={"print": {"subtask_name": PLANTED["part"], "sn": PLANTED["serial"], **said}})

    heard(gcode_state="RUNNING", mc_percent=4, stg_cur=2, nozzle_diameter="0.6", hms=[{"attr": 1, "code": 2}],
          ams={"ams": [{"tray": [{"tray_type": "PETG", "tray_id_name": PLANTED["part"]}]}]})
    heard(gcode_state="RUNNING", nozzle_temper=250)
    heard(mc_percent=5)
    clock.advance(299)
    heard(nozzle_temper=251)
    clock.advance(1)
    heard(nozzle_temper=251)                    # five minutes: the release command reads who prints
    heard(group=FULL, gcode_state="RUNNING")
    first, second, again, whole = kept_lines(log)
    assert first["event"] == second["event"] == again["event"] == "printer_state"
    assert (again["gcode_state"], again["mc_percent"]) == ("RUNNING", 5)
    assert {name: first[name] for name in ("group", "connector", "printer", "gcode_state", "mc_percent", "stg_cur",
                                           "nozzle_diameter", "fault_codes", "filament_types")} == {
        "group": OTHER, "connector": "d1", "printer": "p1", "gcode_state": "RUNNING", "mc_percent": 4, "stg_cur": 2,
        "nozzle_diameter": "0.6", "fault_codes": [{"attr": 1, "code": 2}], "filament_types": ["PETG"]}
    assert second["mc_percent"] == 5 and planted_in(json.dumps([first, second])) == []
    assert whole["message"]["print"]["subtask_name"] == PLANTED["part"]
    assert log.stdout.getvalue().count("printer_state") == 3


def test_a_sign_in_is_whole_only_when_every_group_it_names_is_kept_in_full():
    record = Record((FULL,))
    line = {"component": "front", "event": "sign_in", "user_key": "u1", "user_name": PLANTED["person"],
            "groups": [{"id": FULL, "name": "a"}]}
    assert record.kept(line) == line
    line["groups"].append({"id": OTHER, "name": PLANTED["group"]})
    assert record.kept(line) == {"component": "front", "event": "sign_in", "user_key": "u1",
                                 "groups": [{"id": FULL}, {"id": OTHER}], "reduced": True}


def test_onshapes_list_of_groups_is_whole_only_when_every_group_it_names_is_kept_in_full():
    """Whichever group the request acts for."""
    record = Record((FULL,))

    def kept(body):
        line = {"component": "front", "event": "onshape_answer", "step": "groups", "endpoint": "/companies",
                "status": 200, "body": body}
        with flask.Flask("test").test_request_context("/"):
            flask.g.penguin_identity = types.SimpleNamespace(user_name=PLANTED["person"], groups=((FULL, "a"),))
            return line, record.kept(line)

    own, other = {"id": FULL, "name": "a"}, {"id": OTHER, "name": PLANTED["group"]}
    line, whole = kept(json.dumps({"items": [own]}))
    assert whole == line
    for body, listed in ((json.dumps({"items": [own, other]}), 2),
                         (json.dumps({"items": [own, {"name": PLANTED["group"]}]}), 2),
                         (json.dumps({"items": [own, other]})[:-9], None), (json.dumps({"items": []}), 0)):
        line, out = kept(body)
        del line["body"]
        assert out == {**line, **({} if listed is None else {"parts_listed": listed}), "reduced": True}


def test_a_line_that_cannot_be_reduced_is_never_written_whole(monkeypatch):
    monkeypatch.setattr(reduced_log, "_Rules", None)
    assert reduced("front", "error", detail=PLANTED["part"]) == {
        "time": None, "component": "front", "event": "error", "reduced": True}


# -- Which group decides --------------------------------------------------------------------

@pytest.mark.parametrize("groups, checked, header, full", [
    ((FULL,), None, None, True), ((OTHER,), None, None, False), ((FULL, OTHER), None, None, False),
    ((FULL, OTHER), None, FULL.upper(), True), ((FULL, OTHER), None, OTHER, False), ((OTHER,), None, FULL, False),
    ((FULL, OTHER), FULL, None, True), ((FULL, OTHER), OTHER, FULL, False)])
def test_the_group_in_use_decides(groups, checked, header, full):
    record = Record((FULL,))
    app = flask.Flask("test")
    with app.test_request_context("/", headers={GROUP_HEADER: header} if header else {}):
        flask.g.penguin_identity = Identity("u1", PLANTED["person"],
                                            tuple((one, "x") for one in groups), None, 0)
        flask.g.penguin_group = checked
        line = {"component": "front", "event": "error", "body": "x"}
        assert (record.kept(line) == line) is full and record.in_full_here() is full
        # The names of the person and of their groups are known, quoted or not.
        named = {**line, "group": OTHER, "detail": f"of {PLANTED['person']}"}
        assert record.kept(named)["detail"] == "of [user]"
    assert record.kept(line) != line                # no request, no group known


def test_a_line_of_the_slice_service_is_whole_when_it_or_its_group_says_so():
    record = Record((FULL,))
    line = {"component": "slice", "event": "part_upload", "body": "x"}
    assert record.kept({**line, "in_full": True}) == line
    assert record.kept({**line, "group": FULL}) == {**line, "group": FULL}
    assert "body" not in record.kept(line)
    assert "body" not in record.kept({**line, "component": "front", "in_full": True})


def test_each_request_to_the_slice_service_says_whether_the_record_is_kept_in_full(tmp_path, clock):
    log = Log(clock, io.StringIO(), FolderBucket(tmp_path / "log", clock), record=Record(("dev-group",)))
    app = front(tmp_path, clock, log)
    client, seen = app.extensions["penguin_front"]["slice"], []

    def opened(_path, headers, last):
        seen.append(headers.get("X-Penguin-Log"))
        raise KeyError
    client._open = opened
    for url, headers in (("/", {GROUP_HEADER: "dev-group"}), ("/", {GROUP_HEADER: "another"})):
        with app.test_request_context(url, headers=headers):
            from penguin_front.identity import DEV_IDENTITY
            flask.g.penguin_identity = DEV_IDENTITY
            with pytest.raises(KeyError), client.stream("/x", again=False):
                pass
    assert seen == ["full", None]
    assert client.in_full("dev-group") and not client.in_full(OTHER) and log_header(False) == {}


def test_the_setting_names_the_groups_and_nothing_is_kept_in_full_without_it_when_hosted():
    dev = {"PENGUIN_DEV_IDENTITY": "1"}
    assert Settings.from_environ(dev).log_in_full is None                    # one machine: its user's own log
    assert Settings.from_environ({**dev, "PENGUIN_LOG_IN_FULL": f"{FULL}, {OTHER}"}).log_in_full == (FULL, OTHER)
    with pytest.raises(SettingError, match="PENGUIN_LOG_IN_FULL"):
        Settings.from_environ({**dev, "PENGUIN_LOG_IN_FULL": "Plantwell Robotics"})


# -- The log's reports --------------------------------------------------------------------

@pytest.mark.parametrize("test", [
    reading.test_whether_slicing_queued, reading.test_the_report_of_sends_prints_one_line_a_send_and_the_two_counts,
    reading.test_a_send_whose_choice_could_not_be_worked_out_reads_not_known,
    reading.test_the_story_of_each_page_in_onshapes_panel,
    reading.test_a_page_that_dropped_its_own_lines_says_so_under_its_heading], ids=lambda test: test.__name__)
def test_a_report_reads_the_same_from_the_reduced_lines(test, tmp_path, monkeypatch):
    write = reading.write
    monkeypatch.setattr(reading, "write", lambda folder, written, *lines, **more: write(
        folder, written, *(Record(()).kept(line) for line in lines), **more))
    test(tmp_path)


def test_a_send_of_the_reduced_record_names_its_filament_and_profile_by_their_ids():
    line = sends_names.sliced("2026-12-06T00:38:00Z", "s0000003", filament_name=PLANTED["profile"],
                              profile_name=PLANTED["profile"], config_filament_id="f3a9", config_profile_id="p77c")
    assert sends_names.log_reading.slices_named([(None, Record(()).kept(line))]) == {"s0000003": ("f3a9", "p77c")}


def test_the_connectors_report_and_an_incident_are_read_from_the_reduced_lines(tmp_path):
    kept = Record(()).kept(reading.line(
        "2026-12-06T00:50:00Z", "connector", "connector_started", group=OTHER, connector="d1", verified=True,
        runtime="Rust 1.100.1", os="Windows", os_version="10.0.26300", machine="AMD64",
        code_of="79965804fcd3", incident="1919c24d49b5"))
    reading.write(tmp_path, "2026-12-06T00:51:00Z", kept)
    assert "Rust" in "\n".join(reading.run(tmp_path, "--report", "connectors", "--since", "2h")[1])
    assert len(reading.run(tmp_path, "--incident", "1919c24d49b5", "--since", "2h")[1]) == 1


# -- The real requests ----------------------------------------------------------------------

@pytest.fixture
def log(tmp_path, clock):
    return Log(clock, io.StringIO(), FolderBucket(tmp_path / "log", clock), record=Record(()))


def test_a_sign_in_and_its_picks_leave_ids_and_no_name(client, log, onshape):
    assert post_pick(client).status_code == 200
    refused = pick_body("pick-request-assembly.json")
    refused["pick"]["occurrencePath"] = ["MScrewInstance00000004"]
    post_pick(client, refused)
    lines = kept_lines(log)
    written = json.dumps(lines) + log.stdout.getvalue()
    for name in ("Shooter Hood Rib", onshape.user["name"], onshape.companies[0]["name"]):
        assert name not in written
    [good, bad] = [line for line in lines if line["event"] == "pick"]
    assert (good["user_key"], good["group"], good["outcome"], good["part"]["part_id"], good["triangles"]) == (
        onshape.user["id"], onshape.companies[0]["id"], "part", "JHD", 12)
    assert bad["outcome"] == "onshape.standard_content"
    assert [line["parts_listed"] for line in lines if line["event"] == "onshape_answer" and line["step"] == "parts"]
