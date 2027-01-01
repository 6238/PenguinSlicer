"""The front server with printer delivery's real relay, `penguin_delivery_relay`, in place of
the stand-in (README-details.md, "Phase 5: the printer", item 10; contracts/relay-caller.md,
"Tests on each side").

Everything here runs on the fake clock and the folder form of the state bucket, in the
front server's process, with the connector played over HTTP by the test (`Connector`): through the
application's test client, or over waitress on a port the system chooses for the tests that
need real request threads (a held sync, a stop). The stand-in relay's tests
(`test_relay_fake.py` and the rest) hold each of the front server's answers to every example
file; these hold that the real relay meets the same seam."""

import base64
import hashlib
import io
import json
import re
import socket
import threading

import httpx
import pytest

import penguin_delivery_relay as real
import secret_watch
from penguin_delivery_relay import abilities as real_abilities
from front_fakes import FakeClock
from front_helpers import DEV_GROUP, KEY, Lines, environ, shut, sign_in
from penguin_delivery_relay.testing import store_tests
from penguin_front import sliced
from penguin_front.__main__ import parse_args
from penguin_front.app import create_app
from penguin_front.buckets import FolderBucket
from penguin_front.cookie import COOKIE_NAME, CookieKey, Identity
from penguin_front.records import write_record
from penguin_front.relay_store import RelayStore
from penguin_front.relaying import SlicedFiles
from penguin_front.server import serve, stop_server
from penguin_front.settings import Settings
from sliced_helpers import EXAMPLES, ENDED_AT, FILE, GROUP, JOB, SUMMARY, USER, Failing, done

#: A connector of this version: it lists every ability the relay lists, `several_printers`
#: among them (a connector without it is answered with the word that it must restart).
AGENT = {"User-Agent": "penguincam-printer/1.1.0",
         "X-PenguinSlicer-Abilities": ",".join(sorted(real_abilities.RELAYS))}
#: The idle status a connector syncs with, as the connector's printer link reads one.
IDLE = {"state": "idle", "file": "", "percent": None, "remaining_min": None, "layer": 0,
        "layers": 0, "error": None, "model": "H2S", "found_by": "typed", "found_age_s": None}
CODE = "B6MQ-DN77"
CONNECTOR = "d3f8a61c09b27e450"
INSTANCE = "shop-pc-4182-1732816300"
DESCRIPTION = "3 instances of Bracket"
#: The page's addition of the connector's printer: its id and the three values typed (made up).
ADDITION = "c00000000000000a1"
VALUES = {"serial": "0930000A0000001", "address": "192.168.1.40", "access_code": "73915820"}


def printers_body(snapshot, printer, changes=()):
    """A sync body of a connector of several printers: `hold`, `boot` and `os` at the top,
    the snapshot as the one printer's entry (`printers` empty while it holds none), its
    descriptive `printer` read as `model`, `found_by` and `found_age_s`, and `changes` its
    `connection_changes`."""
    entry = dict(snapshot)
    body = {"connection_changes": list(changes), "checking": []}
    for key in ("hold", "boot", "os"):
        if key in entry:
            body[key] = entry.pop(key)
    named = entry.pop("printer", None)
    if isinstance(named, dict):
        entry.update({key: named[key] for key in ("model", "found_by", "found_age_s")
                      if key in named})
    body["printers"] = [dict(entry, printer=printer)] if printer else []
    return body


def running(file, percent, *, state="running"):
    return dict(IDLE, state=state, file=file, job_name=file, percent=percent,
                remaining_min=0 if percent == 100 else 30, layer=percent, layers=100,
                stage="printing", stage_label="Printing")


class Connector:
    """A connector, played by the test over HTTP through `http` (a test client of the front
    server's application, or an `httpx.Client` on the running server)."""

    def __init__(self, http, connector=CONNECTOR, code=CODE):
        self.http = http
        self.connector = connector
        self.code = code
        self.token = None
        #: The id of the printer it holds, once added.
        self.printer = None

    def _json(self, answer):
        return answer.get_json() if hasattr(answer, "get_json") else answer.json()

    def offer(self):
        answer = self.http.post("/printer/connector/pair", json={
            "code": self.code, "connector": self.connector}, headers=AGENT)
        if answer.status_code == 200:
            self.token = self._json(answer)["token"]
        return answer

    def headers(self):
        return dict(AGENT, Authorization=f"Bearer {self.token}")

    def sync(self, snapshot=IDLE, progress=None, hold=False, changes=()):
        entry = dict(snapshot)
        if progress is not None:
            entry["job_progress"] = progress
        if hold:
            entry["hold"] = True
        return self.http.post("/printer/connector/sync",
                              json=printers_body(entry, self.printer, changes),
                              headers=self.headers())

    def job(self, snapshot=IDLE):
        """A sync, and the one delivery job its answer hands out, or None."""
        jobs = self._json(self.sync(snapshot))["jobs"]
        return jobs[0] if jobs else None

    def start(self, job):
        return self.http.post(f"/printer/connector/jobs/{job}/start", json={"instance": INSTANCE},
                              headers=self.headers())

    def ack(self, job, ok=True):
        return self.http.post(f"/printer/connector/jobs/{job}/ack", json={"ok": ok},
                              headers=self.headers())


def stored(bucket, job=JOB, *, data=FILE):
    """A stored sliced file of the development identity's group, with its SHA-256 and its
    description, as the following writes it."""
    bucket.put(sliced.file_name(USER, job), data)
    record = {"slice": job, "group": GROUP, "state": "stored", "file": SUMMARY["file"],
              "size_bytes": len(data), "summary": SUMMARY, "slice_ended_at": ENDED_AT,
              "stored_at": ENDED_AT, "report": done(job, 41),
              "sha256": hashlib.sha256(data).hexdigest(), "description": DESCRIPTION}
    write_record(bucket, sliced.record_name(USER, job), sliced.KIND, record)
    return record


# The command and the store.

def test_the_command_serves_with_printer_deliverys_real_relay(monkeypatch):
    from penguin_front import __main__ as command
    import penguin_front.server as server_module

    given = []
    monkeypatch.setattr(server_module, "serve", lambda *a, **k: given.append(k) or 0)
    assert command.main(["serve", "--port", "0"], environ={}, stdout=io.StringIO(),
                        stderr=io.StringIO()) == 0
    assert given[0]["relay_package"] is real


@pytest.mark.parametrize("name", sorted(store_tests))
def test_the_front_servers_store_passes_the_relays_own_store_tests(name, tmp_path, clock):
    store_tests[name](RelayStore(FolderBucket(tmp_path / "state", clock), real))


# The relay made, and the page's requests through it.

@pytest.fixture
def bucket(tmp_path, clock):
    return Failing(tmp_path / "state", clock)


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log, standin, bucket):
    app = create_app(Settings.from_environ(environ(tmp_path, PENGUIN_SLICE_URL=standin.url)),
                     clock=clock, log=log, state_bucket=bucket,
                     version="20261127T221405Z-ab12cd3", relay_package=real)
    relay = app.extensions["penguin_front"]["relay"]
    relay.start()
    yield app
    relay.stop()
    shut(app, standin)


@pytest.fixture
def relay(app):
    return app.extensions["penguin_front"]["relay"]


@pytest.fixture
def client(app):
    client = app.test_client()
    sign_in(client)
    return client


@pytest.fixture
def connector(app):
    return Connector(app.test_client())


def page(client, method, path, **kwargs):
    return client.open(path, method=method, headers={**DEV_GROUP, **kwargs.pop("headers", {})},
                       **kwargs)


def test_the_relay_made_is_the_real_one_with_what_the_front_server_supplies(app, relay):
    ctx = app.extensions["penguin_front"]
    assert isinstance(relay, real.Relay)
    assert isinstance(relay.store, RelayStore) and isinstance(relay.sliced_files, SlicedFiles)
    assert relay.settings == real.RelaySettings()
    assert "dev" not in real.RelaySettings.__dataclass_fields__
    assert relay.settings.printer_messages is True
    assert relay.clock is ctx["clock"]


def test_the_rate_limits_a_joined_run_raises_are_the_real_relays_own_counts(tmp_path, clock):
    # The names the joined suite gives (together/joined/servers.py) are fields of the real
    # relay's settings, and reach it.
    given = "syncs_per_minute=6000,status_per_minute=6000,offers_per_address_per_minute=6000"
    app = create_app(Settings.from_environ(environ(tmp_path, PENGUIN_RELAY_RATE_LIMITS=given)),
                     clock=clock, log=Lines(), version="20261127T221405Z-ab12cd3",
                     relay_package=real)
    assert app.extensions["penguin_front"]["relay"].settings == real.RelaySettings(
        syncs_per_minute=6000, status_per_minute=6000, offers_per_address_per_minute=6000)


def paired(client, connector):
    """The development identity's Onshape group paired with the printer connector Shop, its
    token collected and its first sync made; then its printer Shop H2S added on the page,
    checked by the connector and listed at its next sync."""
    assert connector.offer().status_code == 404      # now on offer, no record yet
    answer = page(client, "POST", "/api/printer/connectors",
                  json={"code": CODE.lower(), "name": "Shop"})
    assert answer.status_code == 201, answer.get_json()
    assert answer.get_json() == {"connector": connector.connector}
    assert connector.offer().status_code == 200
    assert connector.sync().status_code == 200
    added = page(client, "POST", "/api/printer/printers", json={
        "connector": connector.connector, "name": "Shop H2S", "values": dict(VALUES),
        "addition": ADDITION})
    assert added.status_code == 202, added.get_json()
    connector.printer = added.get_json()["printer"]
    applied = {"id": ADDITION, "printer": connector.printer, "results": {"add": "applied"},
               "existing": None}
    assert connector.sync(changes=[applied]).status_code == 200


def test_a_walk_from_pairing_to_a_finished_print_through_the_front_server(
        client, connector, bucket, relay, log, clock):
    answer = page(client, "GET", "/api/printer")
    assert (answer.status_code, answer.get_json()["printer"]["state"]) == (200, "no_printer")
    paired(client, connector)
    assert page(client, "GET", "/api/printer").get_json()["printer"]["state"] == "free"
    stored(bucket)
    sent = page(client, "POST", "/api/printer/deliveries", json={"slice": JOB})
    assert sent.status_code == 202, sent.get_json()
    delivery = sent.get_json()["delivery"]
    assert delivery["slice"] == JOB
    record = json.loads(bucket.get(f"printer/deliveries/{GROUP}/{delivery['id']}.json")[0])
    assert (record["description"], record["size_bytes"]) == (DESCRIPTION, len(FILE))
    job = connector.job()
    assert job["id"] == delivery["id"] and job["sha256"] == hashlib.sha256(FILE).hexdigest()
    fetched = connector.http.get(job["download_path"])
    assert fetched.status_code == 200 and fetched.data == FILE
    assert connector.start(job["id"]).get_json()["start"] is True
    assert connector.ack(job["id"]).status_code == 200
    file = f"Bracket-{job['id']}.gcode.3mf"
    assert connector.sync(running(file, 40)).status_code == 200
    progress = page(client, "GET", f"/api/printer/deliveries/{job['id']}").get_json()["progress"]
    assert (progress["state"], progress["stage"]) == ("running", "printing")
    assert connector.sync(running(file, 100, state="finished")).status_code == 200
    progress = page(client, "GET", f"/api/printer/deliveries/{job['id']}").get_json()["progress"]
    assert progress["state"] == "done"
    assert progress["sliced_file_kept"]["slice"] == JOB
    mine = page(client, "GET", "/api/printer/mine").get_json()
    assert mine["live"] is None and mine["last_print"]["id"] == job["id"]
    relay_lines = [line for line in log.lines if line.get("component") == "relay"]
    assert "delivery_ended" in [line["event"] for line in relay_lines]
    assert [line["event"] for line in log.events("sliced_file_served")] == ["sliced_file_served"]


def test_the_status_asked_with_a_slice_carries_the_real_relays_verdict_on_that_plate(
        client, connector, bucket):
    """The front server finds the plate's needs and hands them to the real relay as its
    `PlateNeeds`; the relay's verdict reaches the page. The connector sends no printer's
    report, so nothing of the nozzle is checked and the send is allowed."""
    paired(client, connector)
    stored(bucket)
    plain = page(client, "GET", "/api/printer").get_json()["printer"]
    assert plain["for_plate"] is None
    asked = page(client, "GET", f"/api/printer?slice={JOB}").get_json()["printer"]
    assert asked["for_plate"]["send_allowed"] is True
    assert asked["for_plate"]["refusal"] is None
    assert asked["nozzle"] is None and asked["filament_sources"] is None


def test_a_send_naming_the_external_spool_reaches_the_real_relay_with_the_plates_needs(
        client, connector, bucket):
    paired(client, connector)
    stored(bucket)
    sent = page(client, "POST", "/api/printer/deliveries",
                json={"slice": JOB, "print_from": {"kind": "external"}})
    assert sent.status_code == 202, sent.get_json()
    delivery = sent.get_json()["delivery"]
    record = json.loads(bucket.get(f"printer/deliveries/{GROUP}/{delivery['id']}.json")[0])
    assert record["print_from"] == {"kind": "external"}
    assert record["needs"] == {"material": SUMMARY["material"],
                               "nozzle_diameter_mm": SUMMARY["nozzle_diameter_mm"],
                               "nozzle_flow": SUMMARY["nozzle_flow"]}


def test_a_user_of_another_group_cannot_take_a_paired_connector_by_its_id(
        app, client, connector, clock, bucket):
    """Through the front server's cookie and routing: a signed-in user of another Onshape
    group who knows a paired connector's id offers a pairing code of her own under it and
    types it into her own group. A connector's records are its Onshape group's (the several
    printers design, rule 9: a record in another Onshape group stays), so she pairs a printer
    connector of her own group only: her token names her group, her group has no printer,
    and the first group's printer connector, printer and deliveries are still its own, none
    handed to her even when her sync names its printer's id."""
    paired(client, connector)
    other = app.test_client()
    other.set_cookie(COOKIE_NAME, CookieKey(KEY).seal(Identity(
        "mallory", "Mallory Stone", (("other-group", "Other Group"),), None, int(clock.now()))))
    other_group = {"X-PenguinSlicer-Group": "other-group", "X-PenguinSlicer-Wizard": "1"}
    hers = Connector(app.test_client(), connector=CONNECTOR, code="X4KZ-9QW2")
    assert hers.offer().status_code == 404
    typed = other.post("/api/printer/connectors", json={"code": "x4kz 9qw2", "name": "Hers"},
                       headers=other_group)
    assert typed.status_code == 201, typed.get_json()
    assert hers.offer().status_code == 200
    relay = app.extensions["penguin_front"]["relay"]
    assert relay.read_token(hers.token) == (CONNECTOR, "other-group")
    theirs = other.get("/api/printer", headers=other_group).get_json()["printer"]
    assert theirs["state"] == "no_printer"
    ours = page(client, "GET", "/api/printer").get_json()["printer"]
    assert (ours["state"], ours["pairing"], ours["name"]) == ("free", "complete", "Shop H2S")
    stored(bucket)
    sent = page(client, "POST", "/api/printer/deliveries", json={"slice": JOB})
    assert sent.status_code == 202, sent.get_json()
    hers.printer = connector.printer                 # she names the first group's printer
    assert hers.sync().get_json()["jobs"] == []
    assert connector.job()["id"] == sent.get_json()["delivery"]["id"]


def test_a_paired_connectors_printer_messages_reach_the_log_through_the_real_relay(
        client, connector, log):
    """The contract's example request (contracts/connector-relay.md, printer messages in the
    telemetry request), with one message grown so the request is near the 1,048,576 bytes a
    paired connector may send: the real relay answers with its mark and hands each message
    to the log as sent, and told at the sync to send them."""
    paired(client, connector)
    synced = connector.sync()
    assert synced.get_json()["printer_messages"] is True
    body = json.loads((EXAMPLES / "connector-relay" / "telemetry-printer-messages.json")
                      .read_text(encoding="utf-8"))
    body["connector"] = CONNECTOR
    large = {"print": {"command": "push_status", "token": "a printer's own field",
                       "note": "x" * 250_000}}
    body["printer_messages"] += [{"seq": n, "at": "2026-11-28T18:12:43.000Z", "bytes": 250_100,
                                  "message": large} for n in (4, 5, 6)]
    assert 750_000 < len(json.dumps(body)) <= 1_048_576
    answer = connector.http.post("/printer/connector/telemetry", json=body,
                                 headers=connector.headers())
    assert answer.status_code == 200, answer.get_json()
    assert answer.get_json()["printer_messages_through"] == 6
    kept = log.events("printer_message")
    assert [line["seq"] for line in kept] == [1, 2, 3, 4, 5, 6]
    assert all((line["component"], line["connector"], line["group"], line["boot"])
               == ("connector", CONNECTOR, GROUP, body["boot"]) for line in kept)
    sent = body["printer_messages"]
    assert kept[0]["message"] == sent[0]["message"] and kept[0]["bytes"] == sent[0]["bytes"]
    assert kept[0]["connector_time"] == sent[0]["at"]
    assert kept[1]["raw_base64"] == sent[1]["raw_base64"]
    assert kept[2]["access_code_found"] is True
    assert kept[3]["message"] == large              # not cut, and `token` kept as sent
    # The same request again is taken once: nothing is kept twice.
    again = connector.http.post("/printer/connector/telemetry", json=body,
                                headers=connector.headers())
    assert again.get_json()["printer_messages_through"] == 6
    assert len(log.events("printer_message")) == 6


def test_a_printer_connector_moved_through_the_real_relay_prints_in_the_other_configuration(
        client, connector, bucket, log):
    """What the stand-in cannot show: that the real relay takes the page's move and the
    history lines it writes are ones the front server's history keeps, in both configurations."""
    paired(client, connector)
    stored(bucket)
    moved = page(client, "PATCH", f"/api/printer/connectors/{CONNECTOR}",
                 json={"configuration": USER})
    assert (moved.status_code, moved.get_json()["configuration"]) == (200, USER)
    assert connector.sync().status_code == 200              # with the token of before
    listed = page(client, "GET", "/api/printers?configurations=all").get_json()
    assert [(p["name"], p["configuration"]) for p in listed["printers"]] == [("Shop H2S", USER)]
    for group, how, other in ((GROUP, "moved_out", "Only me"),
                              (USER, "moved_in", "Development Group")):
        entries = page(client, "GET", "/api/configuration/history",
                       headers={"X-PenguinSlicer-Group": group}).get_json()["entries"]
        assert {"what": "printer_connector", "how": how, "name": "Shop",
                "configuration": other} in [line for entry in entries for line in entry["lines"]]
    assert log.events("configuration_history_failed") == []
    # Sliced in the Onshape group, sent to the printer where it is now.
    sent = page(client, "POST", "/api/printer/deliveries",
                json={"slice": JOB, "printer": connector.printer},
                headers={"X-PenguinSlicer-Group": USER})
    assert sent.status_code == 202, sent.get_json()
    assert connector.job()["id"] == sent.get_json()["delivery"]["id"]


def test_a_camera_picture_of_the_largest_size_reaches_the_page_and_no_line(
        client, connector, log, sentry_sent):
    """The connector's request is larger than any other the front server takes from one: the
    real relay's own limit is the one that holds, and no line has the picture."""
    paired(client, connector)
    shares = dict(IDLE, printer_report={"ipcam": {
        "rtsp_url": "rtsps://192.0.2.10:322/streaming/live/1"}})
    assert connector.sync(shares).status_code == 200
    place = f"/api/printer/printers/{connector.printer}/pictures"
    asked = page(client, "POST", place)
    assert asked.status_code == 202, asked.get_json()
    picture = asked.get_json()["picture"]
    [told] = connector.sync(shares).get_json()["pictures_asked"]
    assert told["picture"] == picture
    data = base64.b64encode(b"\0\0\0\1" + b"Uu" * 999_998).decode()
    sent = connector.http.post("/printer/connector/picture", headers=connector.headers(), json={
        "picture": picture, "printer": connector.printer, "taken_s": 0.5, "light": "turned_on",
        "format": "h264", "data": data})
    assert sent.status_code == 204
    # A HEAD carries no picture, so it neither counts as given nor uses the picture up.
    assert page(client, "HEAD", f"{place}/{picture}").status_code == 404
    assert not log.events("picture_given")
    answer = page(client, "GET", f"{place}/{picture}")
    assert answer.status_code == 200 and answer.get_json()["data"] == data
    assert answer.headers["Cache-Control"] == "no-store"
    assert log.events("picture_given") and data[1000:1040] not in repr(log.lines)
    assert data[1000:1040] not in repr(sentry_sent)
    gone = page(client, "GET", f"{place}/{picture}")
    assert (gone.status_code, gone.get_json()["code"]) == (404, "delivery.picture_unknown")


def test_a_cancel_of_a_job_the_real_relays_connector_holds_is_202_then_cancelled(
        client, connector, bucket, relay):
    # contracts/wizard-front-server.md, "cancel a send": the connector holds the delivery job, so
    # the cancel is marked (202, the report saying `cancel_requested`), and the job ends
    # `cancelled` once the connector has stopped. The stand-in's tests hold the same mapping;
    # this holds it with the real relay's 'cancelling'.
    paired(client, connector)
    stored(bucket)
    delivery = page(client, "POST", "/api/printer/deliveries",
                    json={"slice": JOB}).get_json()["delivery"]
    job = connector.job()
    assert job["id"] == delivery["id"]
    answer = page(client, "POST", f"/api/printer/deliveries/{job['id']}/cancel")
    assert answer.status_code == 202, answer.get_json()
    example = json.loads((EXAMPLES / "wizard-front" / "printer-cancel-marked.json").read_text())
    body = answer.get_json()
    assert set(body) == set(example)
    assert body["progress"]["cancel_requested"] is True
    assert body["progress"]["state"] == "running" and body["progress"]["job"] == job["id"]
    started = connector.start(job["id"]).get_json()
    assert (started["start"], started["outcome"]) == (False, "cancelled")
    assert connector.ack(job["id"], ok=False).status_code == 200
    progress = page(client, "GET", f"/api/printer/deliveries/{job['id']}").get_json()["progress"]
    assert progress["state"] == "cancelled", progress
    assert "cancel_requested" not in progress
    assert progress["sliced_file_kept"]["slice"] == JOB
    again = page(client, "POST", f"/api/printer/deliveries/{job['id']}/cancel")
    assert again.status_code == 200 and again.get_json()["progress"]["state"] == "cancelled"


def test_after_a_restart_a_running_prints_status_is_not_known_until_the_connectors_next_sync(
        tmp_path, clock, log, standin, bucket):
    # docs/architecture.md, "What a restart does", the row "A print was running": the
    # printer's status is the relay's memory, so a front server started again reads the
    # printer `not_heard_from`, `current` naming the print, until the connector's next sync
    # brings it back.
    from front_helpers import RELAY_KEY

    def started():
        made = create_app(Settings.from_environ(environ(
            tmp_path, PENGUIN_SLICE_URL=standin.url, PENGUIN_RELAY_SECRET_KEY=RELAY_KEY)),
            clock=clock, log=log, state_bucket=bucket, version="20261127T221405Z-ab12cd3",
            relay_package=real)
        made.extensions["penguin_front"]["relay"].start()
        signed = made.test_client()
        sign_in(signed)
        return made, signed

    first, client = started()
    connector = Connector(first.test_client())
    paired(client, connector)
    stored(bucket)
    delivery = page(client, "POST", "/api/printer/deliveries", json={"slice": JOB}).get_json()
    job = connector.job()
    assert connector.http.get(job["download_path"]).status_code == 200
    assert connector.start(job["id"]).get_json()["start"] is True
    assert connector.ack(job["id"]).status_code == 200
    file = f"Bracket-{job['id']}.gcode.3mf"
    assert connector.sync(running(file, 40)).status_code == 200
    assert page(client, "GET", "/api/printer").get_json()["printer"]["state"] == "printing"
    first.extensions["penguin_front"]["relay"].stop()
    shut(first)
    again, after = started()
    try:
        printer = page(after, "GET", "/api/printer").get_json()["printer"]
        assert printer["state"] == "not_heard_from", printer
        assert printer["current"]["delivery"] == delivery["delivery"]["id"]
        connector.http = again.test_client()
        assert connector.sync(running(file, 60)).status_code == 200
        printer = page(after, "GET", "/api/printer").get_json()["printer"]
        assert printer["state"] == "printing", printer
    finally:
        again.extensions["penguin_front"]["relay"].stop()
        shut(again, standin)


class StoppingConnector(Connector):
    """A connector of this version: it lists `print_stop` and names the print it watches."""
    WATCH = "w91c3e07a5b2d84f6"

    def sync(self, snapshot=IDLE, progress=None, hold=False, job=None, changes=()):
        watching = None if snapshot.get("state") != "running" else {"id": self.WATCH,
                                                                     "job": job}
        return super().sync(dict(snapshot, watching=watching, print_stops_sent=[]),
                            progress, hold, changes)


def test_a_print_stop_survives_the_application_built_again_on_the_same_state(
        tmp_path, clock, log, standin, bucket):
    # The print stop is written to the state bucket before the page is answered, so a front
    # server built again on the same state still holds it, shows it on the page and gives it
    # to the connector at its next sync (contracts/relay-caller.md, "The paired-printer
    # record").
    from front_helpers import RELAY_KEY

    def started():
        made = create_app(Settings.from_environ(environ(
            tmp_path, PENGUIN_SLICE_URL=standin.url, PENGUIN_RELAY_SECRET_KEY=RELAY_KEY)),
            clock=clock, log=log, state_bucket=bucket, version="20261127T221405Z-ab12cd3",
            relay_package=real)
        made.extensions["penguin_front"]["relay"].start()
        signed = made.test_client()
        sign_in(signed)
        return made, signed

    first, client = started()
    connector = StoppingConnector(first.test_client())
    paired(client, connector)
    stored(bucket)
    page(client, "POST", "/api/printer/deliveries", json={"slice": JOB})
    job = connector.job()
    assert connector.http.get(job["download_path"]).status_code == 200
    assert connector.start(job["id"]).get_json()["start"] is True
    assert connector.ack(job["id"]).status_code == 200
    file = f"Bracket-{job['id']}.gcode.3mf"
    assert connector.sync(running(file, 40), job=job["id"]).status_code == 200
    asked = page(client, "POST", "/api/printer/print-stop", json={"print": job["id"]})
    assert asked.status_code == 202, asked.get_json()
    stop = asked.get_json()["printer"]["current"]["print_stop"]
    assert stop["state"] == "asked"
    first.extensions["penguin_front"]["relay"].stop()
    shut(first)
    again, after = started()
    try:
        connector.http = again.test_client()
        given, = connector.sync(running(file, 41), job=job["id"]).get_json()["print_stops"]
        assert given["printer"] == connector.printer
        assert (given["watch"], given["job"]) == (StoppingConnector.WATCH, job["id"])
        current = page(after, "GET", "/api/printer").get_json()["printer"]["current"]
        assert current["print_stop"]["state"] in ("asked", "given")
        assert current["print_stop"]["asked_at"] == stop["asked_at"]
    finally:
        again.extensions["penguin_front"]["relay"].stop()
        shut(again, standin)


def test_the_real_relays_429_and_its_retry_after_reach_the_page(client):
    # The user's status requests, 120 a minute (contracts/wizard-front-server.md): the
    # relay's own `Answer.headers` pass through the front server unchanged.
    for _ in range(120):
        assert page(client, "GET", "/api/printer").status_code == 200
    answer = page(client, "GET", "/api/printer")
    assert answer.status_code == 429, answer.get_json()
    assert answer.get_json()["code"] == "delivery.rate_limited"
    assert int(answer.headers["Retry-After"]) >= 1


def test_an_unknown_delivery_job_of_the_real_relay_is_the_front_servers_404(client):
    answer = page(client, "GET", "/api/printer/deliveries/j00000000")
    assert answer.status_code == 404
    assert answer.get_json()["code"] == "front.delivery_unknown"


def test_a_state_bucket_that_fails_under_the_real_relay_is_the_front_servers_503(
        client, bucket):
    bucket.refuse_reads = True
    answer = page(client, "GET", "/api/printer")
    assert answer.status_code == 503
    assert answer.get_json()["code"] == "front.state_bucket_unreachable"


def test_the_watch_knows_every_code_token_and_download_address_of_the_real_relay(
        client, connector, bucket, _no_secret_written):
    paired(client, connector)
    stored(bucket)
    assert page(client, "POST", "/api/printer/deliveries", json={"slice": JOB}).status_code == 202
    job = connector.job()
    watched = _no_secret_written.secrets
    download = job["download_path"].rsplit("/", 1)[1]
    assert {connector.token, CODE.replace("-", ""), download} <= watched


# The running server: a held sync at a stop.

def run_with_real_relay(tmp_path, clock, use, **extra):
    """Serve on a port the system chooses with the real relay, call `use(port, app)`, stop;
    gives the lines on standard output and the exit status."""
    import penguin_front.server as server_module

    built, stdout, listening, servers, result = [], io.StringIO(), threading.Event(), [], []
    real_build = server_module.build

    def keep(*args, **kwargs):
        made = real_build(*args, **kwargs)
        built.append(made[0])
        return made

    server_module.build = keep
    try:
        thread = threading.Thread(target=lambda: result.append(serve(
            parse_args(["serve", "--port", "0"]),
            environ=environ(tmp_path, **{"PENGUIN_FRONT_THREADS": "8", **extra}),
            stdout=stdout,
            stderr=io.StringIO(), clock=clock,
            on_listening=lambda s: (servers.append(s), listening.set()),
            relay_package=real)))
        thread.start()
        assert listening.wait()
        try:
            use(int(servers[0].effective_port), built[0], servers[0])
        finally:
            stop_server(servers[0])
            thread.join()
    finally:
        server_module.build = real_build
    return [json.loads(line) for line in stdout.getvalue().splitlines()], result


def collected_token(relay, connector, group, user, code=CODE, *, http=None):
    """A printer connector of `group` paired and holding its token, through the relay's own
    calls; with `http` (a test client of the front server's application), its printer added
    and listed too, the connector's syncs played through it."""
    offer = {"code": code, "connector": connector}
    relay.offer(offer, AGENT["User-Agent"])
    asker = real.Asker(user_key=user, user_name=f"User {user}", group=group)
    assert relay.pair_connector(asker, offer["code"], "Shop").status == 201
    answer, _connector, _group, _why = relay.offer(offer, AGENT["User-Agent"])
    assert answer
    token = answer["token"]
    secret_watch.current.secret(token)
    if http is not None:
        played = Connector(http, connector=connector)
        played.token = token
        assert played.sync().status_code == 200
        added = relay.add_printer(asker, connector, "Shop H2S", dict(VALUES), ADDITION)
        assert added.status == 202, added.body
        played.printer = added.body["printer"]
        assert played.sync(changes=[{"id": ADDITION, "printer": played.printer,
                                     "results": {"add": "applied"},
                                     "existing": None}]).status_code == 200
        return token, played.printer
    return token


def stopping_answer(status, body):
    """Is this the answer a held sync gets at the stop: 200, nothing handed out, `holds` and
    `stopping` true?"""
    return (status == 200 and body["jobs"] == [] and body["connection_changes"] == []
            and body["holds"] is True and body["stopping"] is True)


def held(relay):
    """An event set each time the relay begins a held wait."""
    began = threading.Event()
    real_begin = relay.hold_begin

    def hold_begin(connector):
        event = real_begin(connector)
        began.set()
        return event

    relay.hold_begin = hold_begin
    return began


def test_a_held_sync_is_answered_at_a_stop_before_the_front_server_ends(tmp_path, clock):
    answers, threads = [], []

    def use(port, app, _server):
        relay = app.extensions["penguin_front"]["relay"]
        token = collected_token(relay, CONNECTOR, "dev-group", USER)
        began = held(relay)

        def sync():
            with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=None) as http:
                answer = http.post("/printer/connector/sync",
                                   json=printers_body(dict(IDLE, hold=True), None),
                                   headers=dict(AGENT, Authorization=f"Bearer {token}"))
                answers.append((answer.status_code, answer.json()))

        threads.append(threading.Thread(target=sync, daemon=True))
        threads[0].start()
        assert began.wait()
        assert answers == []

    lines, result = run_with_real_relay(tmp_path, clock, use)
    threads[0].join()
    assert result == [0]
    assert [stopping_answer(status, body) for status, body in answers] == [True]
    events = [line["event"] for line in lines]
    assert events.index("relay_stopped") < events.index("stop")
    assert "stop_connector_answers_cut" not in events


class _Jumping(FakeClock):
    """The fake clock, moving ten seconds at each reading once `jump` is set: the stop's
    bound on the connectors' answers then passes at its first look."""

    jump = False
    readings = 0
    #: Called at the third reading after the jump: the second is the stop's look that finds its
    #: bound passed, the third the time of the line it then writes, whose count of requests in
    #: flight is taken by then. A test lets its held request go there, so the stop need not
    #: wait for it.
    on_third = None

    def now(self):
        if self.jump:
            self.advance(10)
            self.readings += 1
            if self.readings == 3 and self.on_third is not None:
                self.on_third()
        return super().now()


def test_a_connectors_request_still_in_flight_at_the_stops_bound_is_cut_with_a_line(tmp_path):
    clock = _Jumping()
    entered, release, threads = threading.Event(), threading.Event(), []
    clock.on_third = release.set

    def use(port, app, _server):
        relay = app.extensions["penguin_front"]["relay"]
        real_app, real_stop = relay.connector_app, relay.stop

        def connector_app(environ, start_response):
            entered.set()
            release.wait()
            return real_app(environ, start_response)

        def stop():
            real_stop()
            clock.jump = True

        relay.connector_app, relay.stop = connector_app, stop

        def fetch():
            try:
                httpx.get(f"http://127.0.0.1:{port}/printer/connector/ping", timeout=None)
            except httpx.HTTPError:
                pass            # cut by the stop, as the test means
        threads.append(threading.Thread(target=fetch, daemon=True))
        threads[0].start()
        assert entered.wait()

    try:
        lines, result = run_with_real_relay(tmp_path, clock, use)
    finally:
        release.set()
        threads[0].join()
    assert result == [0]
    [cut] = [line for line in lines if line["event"] == "stop_connector_answers_cut"]
    assert (cut["bound_s"], cut["in_flight"]) == (5, 1)
    events = [line["event"] for line in lines]
    assert events.index("relay_stopped") < events.index("stop_connector_answers_cut") \
        < events.index("stop")


#: A sliced file larger than the web server's buffer for one connection's answer
#: (waitress's `outbuf_high_watermark`, 16,777,216 bytes) and the sockets' own buffers, so
#: that its fetch is still being sent when the stop begins. It finishes with the stop's wait
#: for the connectors' answers removed too: waitress's request threads send their own answers,
#: and its shutdown waits for them (the batch's record, "Decisions made"); this holds the
#: outcome, whichever part of the stop gives it.
LARGE_BYTES = 40 * 1024 * 1024


def test_a_connectors_fetch_of_a_large_sliced_file_in_flight_at_the_stop_finishes(tmp_path, clock):
    import os

    from test_users_at_once import cookie

    data = os.urandom(LARGE_BYTES)
    stored(FolderBucket(tmp_path / "state", clock), data=data)
    fetched, begun, go, threads = [], threading.Event(), threading.Event(), []

    def use(port, app, _server):
        relay = app.extensions["penguin_front"]["relay"]
        token, printer = collected_token(relay, CONNECTOR, "dev-group", USER,
                                         http=app.test_client())
        real_stop = relay.stop

        def stop():
            real_stop()
            go.set()                     # the connector reads the rest once the stop has begun

        relay.stop = stop
        connector = httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=None,
                              headers=dict(AGENT, Authorization=f"Bearer {token}"))
        body = printers_body(IDLE, printer)
        assert connector.post("/printer/connector/sync", json=body).status_code == 200
        with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=None,
                          cookies={COOKIE_NAME: cookie(clock, USER)}) as page_client:
            sent = page_client.post("/api/printer/deliveries", json={"slice": JOB},
                                    headers=DEV_GROUP)
            assert sent.status_code == 202, sent.json()
        job, = connector.post("/printer/connector/sync", json=body).json()["jobs"]

        def fetch():
            try:
                with connector.stream("GET", job["download_path"]) as answer:
                    chunks = answer.iter_bytes()
                    got = [next(chunks)]
                    begun.set()
                    go.wait()
                    got.extend(chunks)
                    fetched.append(b"".join(got))
            except httpx.HTTPError as exc:
                fetched.append(exc)
            finally:
                begun.set()
                connector.close()

        threads.append(threading.Thread(target=fetch, daemon=True))
        threads[0].start()
        assert begun.wait()

    lines, result = run_with_real_relay(tmp_path, clock, use)
    threads[0].join()
    assert result == [0]
    assert len(fetched) == 1 and not isinstance(fetched[0], Exception), fetched
    assert len(fetched[0]) == LARGE_BYTES and fetched[0] == data
    assert "stop_connector_answers_cut" not in [line["event"] for line in lines]


class _Channel:
    def __init__(self, connector=False, buffered=0, requests=()):
        self.connector, self.total_outbufs_len, self.requests = connector, buffered, list(requests)


class _Counted:
    def __init__(self, apart=0):
        self.apart = apart

    def count_apart(self):
        return self.apart


@pytest.mark.parametrize("channels, apart, waiting", [
    ([], 0, False),
    ([], 1, True),                                         # a connector's request being served
    ([_Channel(connector=True, buffered=10)], 0, True),       # its answer not yet all sent
    ([_Channel(connector=True, requests=["queued"])], 0, True),   # queued, not yet started
    ([_Channel(connector=False, buffered=10)], 0, False),     # a page's stalled answer
    ([_Channel(connector=False, requests=["queued"])], 0, False),
    ([_Channel(connector=True), _Channel(buffered=99)], 0, False),
])
def test_the_stop_waits_for_the_connectors_connections_only(channels, apart, waiting):
    from penguin_front.server import connector_answers_waiting

    assert connector_answers_waiting(channels, _Counted(apart)) is waiting


def test_a_connection_that_carried_a_connectors_request_is_marked_a_connectors(tmp_path, clock):
    marks = []

    def use(port, _app, server):
        with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=None) as connector, \
                httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=None) as page:
            connector.get("/printer/connector/ping", headers=AGENT)
            page.get("/api/me")
            marks.extend(sorted(getattr(channel, "connector", None)
                                for channel in list(server._map.values())
                                if hasattr(channel, "total_outbufs_len")))

    _lines, result = run_with_real_relay(tmp_path, clock, use)
    assert result == [0]
    assert marks == [False, True]


def _answers(sock, count):
    """Reads `count` whole HTTP answers (each with its Content-Length) from `sock`."""
    data = b""
    while True:
        rest, done = data, 0
        while done < count:
            head, sep, after = rest.partition(b"\r\n\r\n")
            if not sep:
                break
            length = int(re.search(rb"(?im)^content-length:\s*(\d+)", head).group(1))
            if len(after) < length:
                break
            rest, done = after[length:], done + 1
        if done == count:
            return data
        chunk = sock.recv(65536)
        assert chunk, data
        data += chunk


def test_a_connection_whose_connectors_request_follows_a_pages_in_one_read_is_marked(
        tmp_path, clock):
    # Two requests pipelined in one write reach `received` together, the page's first: the
    # connection carried a connector's request, so it is a connector's.
    marks = []

    def use(port, _app, server):
        with socket.create_connection(("127.0.0.1", port), timeout=None) as sock:
            sock.sendall(b"GET /api/me HTTP/1.1\r\nHost: h\r\n\r\n"
                         b"GET /printer/connector/ping HTTP/1.1\r\nHost: h\r\n"
                         b"User-Agent: penguincam-printer/1.1.0\r\n\r\n")
            answered = _answers(sock, 2)
            assert answered.count(b"HTTP/1.1 ") == 2, answered
            marks.extend(getattr(channel, "connector", None)
                         for channel in list(server._map.values())
                         if hasattr(channel, "total_outbufs_len"))

    _lines, result = run_with_real_relay(tmp_path, clock, use)
    assert result == [0]
    assert marks == [True]


def test_the_stops_waits_share_one_deadline_of_its_own_bound(tmp_path, clock, monkeypatch):
    """`PENGUIN_FRONT_STOP_S` bounds the whole stop, not each wait: the time the relay's stop
    took is taken from the connectors' answers' wait, and what that wait used is taken from the
    storing's. The relay's stop takes 1 s of the 4 here, the connectors' answers then use the
    3 s left in full, and the storing gets none."""
    import penguin_front.server as server_module

    bounds = []

    def answers(_server, _in_flight, the_clock, _log, bound):
        bounds.append(("answers", bound))
        the_clock.advance(bound)

    monkeypatch.setattr(server_module, "_send_connector_answers", answers)

    def use(_port, app, _server):
        ctx = app.extensions["penguin_front"]
        relay, follower = ctx["relay"], ctx["follower"]
        real_stop, real_finish = relay.stop, follower.finish_storing

        def stop():
            real_stop()
            clock.advance(1)

        def finish_storing(bound):
            bounds.append(("storing", bound))
            return real_finish(bound)

        relay.stop, follower.finish_storing = stop, finish_storing

    lines, result = run_with_real_relay(tmp_path, clock, use, PENGUIN_FRONT_STOP_S="4")
    assert result == [0]
    assert bounds == [("answers", 3), ("storing", 0)]
    assert "stop" in [line["event"] for line in lines]


# Fifty held syncs beside forty progress streams.

#: The target of the front server's guide ("Capacity" in printer delivery's guide): fifty
#: idle connectors' held syncs, beside the forty pages following a slice job of
#: test_users_at_once.py (ten users of four streams, so ten followings), with short
#: requests still answered by the threads left over.
HELD, SPARE = 50, 7
#: httpx loads the system's certificate store for every client unless told not to verify;
#: every address here is plain HTTP on loopback, where it is never used.
PLAIN = {"verify": False}


def test_fifty_held_syncs_beside_forty_progress_streams_leave_short_requests_answered(
        tmp_path, clock, standin):
    from test_users_at_once import PER_USER, SHORT, STREAMS, USERS, cookie, open_stream
    from sliced_helpers import running as slicing

    users = [f"user-{n}" for n in range(USERS)]
    for user in users:
        standin.add_job(f"j{user[-1]}", user, "p", "s", slicing(f"j{user[-1]}", 5),
                        file=b"sliced")
    held_answers, held_threads, opened, short_answers = [], [], [], []

    def use(port, app, _server):
        relay = app.extensions["penguin_front"]["relay"]
        # A front server serving for a while, its start's overlap over: during the overlap
        # (another front server's relay may still write the store) the relay reads each Onshape
        # group's records again at every need and every round, which on this clock, which
        # otherwise never moves, would last the whole test and make it fifty groups' reads
        # long (the cause of its one failure under load, unit 2J1's record).
        clock.advance(relay.settings.overlap_s + 1)
        began, count = threading.Condition(), [0]
        real_begin = relay.hold_begin

        def hold_begin(connector):
            event = real_begin(connector)
            with began:
                count[0] += 1
                began.notify_all()
            return event

        relay.hold_begin = hold_begin
        for n in range(HELD):
            token = collected_token(relay, f"d{n:016x}", f"group-{n}", f"owner-{n}",
                                    code=f"{n:04d}ABCD")

            def sync(token=token):
                with httpx.Client(base_url=f"http://127.0.0.1:{port}",
                                  timeout=None, **PLAIN) as http:
                    answer = http.post("/printer/connector/sync",
                                       json=printers_body(dict(IDLE, hold=True), None),
                                       headers=dict(AGENT, Authorization=f"Bearer {token}"))
                    held_answers.append((answer.status_code, answer.json()))
            held_threads.append(threading.Thread(target=sync, daemon=True))
            held_threads[-1].start()
        with began:
            assert began.wait_for(lambda: count[0] == HELD)
        ctx = app.extensions["penguin_front"]
        try:
            for user in users:
                for _ in range(PER_USER):
                    opened.append(open_stream(port, clock, user, f"j{user[-1]}"))
            assert ctx["streams"].count() == STREAMS
            with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=None, **PLAIN,
                              cookies={COOKIE_NAME: cookie(clock, users[0])}) as short:
                for n in range(SHORT):
                    path = "/api/me" if n % 2 else "/api/printer"
                    short_answers.append(short.get(path, headers=DEV_GROUP).status_code)
            assert held_answers == []     # every sync still held
        finally:
            for page_client, answer in opened:
                answer.close()
                page_client.close()

    lines, result = run_with_real_relay(
        tmp_path, clock, use, PENGUIN_FRONT_THREADS=str(HELD + STREAMS + USERS + SPARE),
        PENGUIN_COOKIE_KEY=KEY, PENGUIN_SLICE_URL=standin.url)
    for thread in held_threads:
        thread.join()
    assert result == [0]
    assert short_answers == [200] * SHORT
    # At the stop, every held sync was answered at once, and the answers were sent.
    assert [stopping_answer(status, body) for status, body in held_answers] == [True] * HELD
    assert "stop_connector_answers_cut" not in [line["event"] for line in lines]
