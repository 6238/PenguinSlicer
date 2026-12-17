"""Each row of the architecture's restart tables that concerns a print and the front server
(docs/architecture.md, "What a restart does"; contracts/wizard-front-server.md, "What a
restart of the front server does"; contracts/relay-caller.md, "Start, restart and stop"):
the front server's half, against the stand-in relay.

What happens inside the relay at a restart (its codes on offer lost, its offline time, its
sequence going on from the record's) is printer delivery's and tested there; here each row
checks what the front server does for it: the state bucket it hands the relay holds the
relay's records and the sliced files across the restart, the sliced file a print uses is
kept and opened for the connector, the relay is started again and stopped first, its answers
reach the page unchanged, and a page's delivery stream is closed and opens again. A front
server is stopped here as a deploy stops it (the relay first, then the pages' streams and
the followings) and started again on the same folders. Nothing waits a number of seconds."""

import json

import pytest

import relay_fake
from front_helpers import DEV_GROUP, Lines, environ, shut, sign_in
from penguin_front.app import create_app
from penguin_front.relay_store import RelayStore
from penguin_front.settings import Settings
from printer_helpers import ASKER, EXAMPLES, example
from sliced_helpers import ENDED, FILE, GROUP, JOB, USER, at, write_stored
from test_restarts import Restarts
from test_streams import Reader

HOUR = 3600
DELIVERY = "j5b20e7c4"
#: The paired-printer record the relay wrote when the code was typed, before the restart.
PAIRED = json.loads((EXAMPLES.parent / "relay-caller" / "paired-printer-record.json")
                    .read_text())


class PrinterRestarts(Restarts):
    """Front servers with the stand-in relay, started one after another on the same folders;
    each relay started as the running server starts it, and stopped first."""

    def start(self):
        log = Lines()
        app = create_app(Settings.from_environ(environ(self.tmp_path,
                                                       PENGUIN_SLICE_URL=self.standin.url)),
                         clock=self.clock, log=log, version="20261127T221405Z-ab12cd3",
                         relay_package=relay_fake)
        app.penguin_log = log
        app.extensions["penguin_front"]["relay"].start()
        self.apps.append(app)
        return app

    def stop(self, app):
        ctx = app.extensions["penguin_front"]
        ctx["relay"].stop()
        ctx["streams"].stop()
        ctx["follower"].stop()
        ctx["follower"].join()
        self.apps.remove(app)

    def close(self):
        for app in list(self.apps):
            self.stop(app)
            shut(app)


@pytest.fixture
def restarts(tmp_path, clock, standin):
    found = PrinterRestarts(tmp_path, clock, standin)
    yield found
    found.close()


def relay_of(app):
    return app.extensions["penguin_front"]["relay"]


def bucket_of(app):
    return app.extensions["penguin_front"]["state_bucket"]


def signed_in(app):
    client = app.test_client()
    sign_in(client)
    return client


def send(client):
    return client.post("/api/printer/deliveries", data=json.dumps({"slice": JOB}),
                       headers=DEV_GROUP)


# The front server restarts.

def test_a_delivery_job_waiting_for_its_connector_fetches_its_sliced_file_after_a_restart(
        restarts, standin):
    first = restarts.start()
    write_stored(bucket_of(first))
    assert send(signed_in(first)).status_code == 202
    restarts.stop(first)
    standin.stop()  # the connector's fetch passes through no slice service
    second = restarts.start()
    relay_of(second).uses[(GROUP, JOB)] = relay_fake.SliceUse(live=True, last_ended_at=None)
    files = relay_of(second).made_with["sliced_files"]
    with files.open(USER, JOB) as reader:
        assert b"".join(reader.chunks()) == FILE


def test_a_print_running_keeps_its_sliced_file_through_a_restart_and_its_sweep(
        restarts, clock):
    first = restarts.start()
    write_stored(bucket_of(first))
    restarts.stop(first)
    at(clock, ENDED + 6 * HOUR)  # the print outlasts the slice's two hours
    second = restarts.start()
    relay_of(second).uses[(GROUP, JOB)] = relay_fake.SliceUse(live=True, last_ended_at=None)
    assert second.extensions["penguin_front"]["sweeper"].sweep()["files_expired"] == 0
    kept = signed_in(second).get(f"/api/slices/{JOB}/summary", headers=DEV_GROUP)
    assert kept.status_code == 200 and kept.get_json()["sliced_file"]["expires_at"] is None
    # The printer's status is the relay's, passed unchanged: here a followed print gone quiet.
    relay_of(second).answer("printer", "printer-gone-quiet.json")
    answer = signed_in(second).get("/api/printer", headers=DEV_GROUP)
    assert answer.get_json() == example("printer-gone-quiet.json")


def test_a_page_following_a_print_has_its_stream_closed_and_opens_it_again_after_a_restart(
        restarts):
    first = restarts.start()
    client = signed_in(first)
    reader = Reader(client.get(f"/api/printer/deliveries/{DELIVERY}/events",
                               headers=DEV_GROUP, buffered=False))
    reader.wait(lambda r: len(r.progress()) == 1, "the first report")
    restarts.stop(first)
    reader.wait_for_end()
    assert [r["state"] for r in reader.progress()] == ["queued"]  # no final report
    second = restarts.start()
    # The relay goes on from its record's sequence, lower than one the page saw.
    relay_of(second).firsts[DELIVERY] = dict(relay_fake.events_first(), state="running",
                                             stage="printing", sequence=1)
    again = Reader(signed_in(second).get(f"/api/printer/deliveries/{DELIVERY}/events",
                                         headers=DEV_GROUP, buffered=False))
    again.wait(lambda r: len(r.progress()) == 1, "the reopened stream's first report")
    assert again.progress()[0]["stage"] == "printing"
    relay_of(second).feed(DELIVERY, None)
    again.wait_for_end()


def test_a_connector_silent_before_the_restart_is_offline_at_least_as_the_relay_answers(
        restarts):
    first = restarts.start()
    restarts.stop(first)
    second = restarts.start()
    relay = relay_of(second)
    assert relay.started and relay.started_at is not None  # what `silent_at_least` counts from
    relay.answer("printer", "printer-offline-at-least.json")
    answer = signed_in(second).get("/api/printer", headers=DEV_GROUP)
    assert answer.status_code == 200
    assert answer.get_json() == example("printer-offline-at-least.json")
    assert calls_of(relay, "printer") == [{"asker": ASKER, "plate": None}]


def calls_of(relay, name):
    return [arguments for call, arguments in relay.calls if call == name]


def test_a_pairing_code_just_typed_is_in_its_record_after_the_restart(restarts):
    first = restarts.start()
    name = f"printer/paired/{GROUP}.json"
    RelayStore(bucket_of(first), relay_fake).put(name, json.dumps(PAIRED).encode(),
                                                 if_absent=True)
    restarts.stop(first)
    second = restarts.start()
    store = relay_of(second).made_with["store"]
    body, _marker = store.get(name)
    assert json.loads(body) == PAIRED
    assert store.list("printer/paired/") == [name]


def test_a_pairing_code_typed_just_after_the_restart_gets_the_wrong_code_answer(restarts):
    first = restarts.start()
    restarts.stop(first)
    second = restarts.start()
    # A pairing of several printers: the code as typed, and the printer connector's name.
    relay_of(second).answer_with("pair_connector", relay_fake.Answer(
        404, example("printer-pairing-code-unknown.json")))
    answer = signed_in(second).post("/api/printer/connectors", headers=DEV_GROUP,
                                    data=json.dumps({**example("printer-pairing-request.json"),
                                                     "name": "Shop"}))
    assert answer.status_code == 404
    assert answer.get_json() == example("printer-pairing-code-unknown.json")


# The slice container restarts.

def test_a_print_being_sent_or_printing_needs_no_slice_service(restarts, standin):
    app = restarts.start()
    write_stored(bucket_of(app))
    standin.stop()
    answer = send(signed_in(app))
    assert answer.status_code == 202
    assert answer.get_json() == example("printer-send-accepted.json")
    with relay_of(app).made_with["sliced_files"].open(USER, JOB) as reader:
        assert b"".join(reader.chunks()) == FILE
    standin.start()
