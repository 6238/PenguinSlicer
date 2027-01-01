"""The printer a user last sent to, `last_printer` of `GET /api/me`
(contracts/wizard-front-server.md, "Choosing a printer"), against the stand-in relay on a fake
clock."""

import json

from printer_helpers import (app, bucket, client, log, open_, printer_app,  # noqa: F401
                             relay)
from sliced_helpers import JOB, write_stored

PRINTER = "p2179899153f1b1a3"
OTHER = "p2179899153f1b1a4"


def send(client, printer=PRINTER):
    return open_(client, "POST", "/api/printer/deliveries",
                 data=json.dumps({"slice": JOB, "printer": printer}))


def last(client):
    answer = client.get("/api/me")
    assert answer.status_code == 200
    return answer.get_json()["last_printer"]


def test_none_then_the_printer_of_the_latest_accepted_send(client, bucket):
    write_stored(bucket)
    assert last(client) is None
    for printer in (PRINTER, OTHER):
        assert send(client, printer).status_code == 202
        assert last(client) == printer


def test_a_send_refused_does_not_change_it(client, relay, bucket):
    write_stored(bucket)
    send(client)
    relay.answer("send", "printer-send-storage-card-missing.json")
    assert send(client, OTHER).status_code == 409
    assert last(client) == PRINTER


def test_a_write_that_fails_does_not_fail_the_send(client, bucket, log):
    write_stored(bucket)
    real_put = bucket.put

    def put(name, data, **condition):
        bucket.refuse_writes = name.startswith("last-printer/")
        return real_put(name, data, **condition)

    bucket.put = put
    assert send(client).status_code == 202
    [line] = log.events("last_printer_unwritten")
    assert line["printer"] == PRINTER


def test_me_without_the_state_bucket_answers_no_printer(client, bucket, log):
    write_stored(bucket)
    send(client)
    bucket.refuse_reads = True
    assert last(client) is None
    assert len(log.events("last_printer_unread")) == 1


def test_a_record_of_another_form_answers_no_printer(client, bucket):
    for body in (b"not JSON", b'{"format": 2, "printer": "p1"}', b'{"format": 1, "printer": 7}'):
        bucket.put("last-printer/dev-user.json", body)
        assert last(client) is None
