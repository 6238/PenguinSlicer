"""J1, a join test of the Sentry plan (docs/plans/2026-12-16-sentry-plan.md, "Join tests"):
the planted-values test on every relay path, with printer delivery's real relay and its real
`values_in_hand()` asked by the front server's gate, and the relay's own exception fields.

What no faster test can show: the relay's suite holds what `values_in_hand()` gathers, and
the front server's planted test holds the gate against a stand-in relay that names its values
itself; only here does the real relay, made by the front server as it runs, hand the gate a
whole serial number and an address it holds in nothing but a sync's kept snapshot, and only
here does a line the real relay writes from an exception reach the gate.

The serial number and the address are planted in the snapshot of a sync answered while the
state bucket refuses writes, so the paired-printer record never takes them: the relay holds
them only in the snapshot its engine keeps. The bucket's refusal quotes the record it was
asked to write, so the relay's real `record_write_failed` line carries the planted values in
its exception's message. Then every event of the relay's rows is written through the log
with both values in every free-text field.

The secret watch (tests/secret_watch.py) is off for this file alone, as in
test_sentry_planted.py: its values are planted to be written into the log on purpose."""

import io
import json

import pytest

import penguin_delivery_relay as real
from front_helpers import environ, shut, sign_in
from penguin_front import sentry
from penguin_front.app import create_app
from penguin_front.buckets import BucketUnavailable
from penguin_front.log import Log
from penguin_front.settings import Settings
from sliced_helpers import Failing
from test_real_relay import IDLE, Connector, paired

SERIAL = "0938PLANTEDSNQZXW"
ADDRESS = "192.168.77.7"     # a private address: the connector passes no other on
#: The planted snapshot: the printer's serial and address, and the address it was followed to.
PLANTED_SNAPSHOT = dict(IDLE, printer={**IDLE["printer"], "serial": SERIAL, "address": ADDRESS},
                        followed={"from": "192.168.77.6", "to": ADDRESS, "age_s": 5})
TEXT = f"printer {SERIAL} at {ADDRESS}"
#: What each relay row needs to make what it makes.
NEEDED = {"delivery": "d1", "connector": "c1", "group": "g-1", "user_key": "u-1",
          "code": "delivery.request_too_large", "error_kind": "service", "ended": "failed",
          "model": "H2S", "path": "print.x", "warning": "printer-messages-high",
          "status": 202, "size_bytes": 1000}


@pytest.fixture(autouse=True)
def _no_secret_written():
    """The suite's secret watch, off for this file alone (its docstring says why)."""
    yield


class QuotingBucket(Failing):
    """A state bucket whose refused write quotes what it was asked to write, as a real
    store's error might."""

    def put(self, name, data, **condition):
        if self.refuse_writes:
            raise BucketUnavailable(f"refused writing {name}: {bytes(data)[:400]!r}")
        return super().put(name, data, **condition)


@pytest.fixture
def made(tmp_path, clock, standin):
    bucket = QuotingBucket(tmp_path / "state", clock)
    log = Log(clock, io.StringIO(), None)
    app = create_app(Settings.from_environ(environ(tmp_path, PENGUIN_SLICE_URL=standin.url)),
                     clock=clock, log=log, state_bucket=bucket,
                     version="20261127T221405Z-ab12cd3", relay_package=real)
    relay = app.extensions["penguin_front"]["relay"]
    relay.start()
    yield app, bucket, log, relay
    relay.stop()
    shut(app, standin)


def _planted_everywhere(made, clock, holding=True):
    app, bucket, log, relay = made
    sender = app.extensions["penguin_front"]["sentry"]
    sender.record_read = True
    client = app.test_client()
    sign_in(client)
    connector = Connector(app.test_client())
    paired(client, connector)
    bucket.refuse_writes = True
    assert connector.sync(PLANTED_SNAPSHOT).status_code == 200
    bucket.refuse_writes = False
    stored = "".join(bucket.get(entry.name)[0].decode() for entry in bucket.list("printer/"))
    assert SERIAL not in stored, "the paired-printer record never took the planted serial"
    in_memory = [group.paired for group in relay._groups.values() if group.paired]
    assert in_memory and all(r.get("printer_serial") != SERIAL for r in in_memory), \
        "nor did the record the relay holds in memory: the snapshot alone names it"
    if holding:
        assert {SERIAL, ADDRESS} <= relay.values_in_hand(), "the real relay holds them in hand"
    # The clock stands still: the real relay's thread runs its rounds on it, and a round on a
    # clock moved on forgets the snapshot as stale. Each fault is made new by emptying the
    # record of faults sent instead.
    for event in sentry.ROUTES["relay"]:
        with sender._lock:
            sender._record["errors_today"] = 0
            sender._record["faults"].clear()
            sender._repeats.clear()
        log.write_as("relay", event, **NEEDED, detail=TEXT, error=TEXT, message=TEXT,
                     why=TEXT, exception_class="ValueError", exception_message=TEXT,
                     frames=[{"file": "penguin_delivery_relay/service.py", "line": 1,
                              "function": "tick"}], serial=SERIAL, printer_address=ADDRESS)


def test_no_serial_or_address_held_only_in_a_snapshot_leaves_on_any_relay_path(
        made, clock, sentry_sent, sentry_lines):
    _planted_everywhere(made, clock)
    assert {SERIAL, ADDRESS} <= made[3].values_in_hand(), "the real relay holds them in hand"
    real_lines = [e for e in sentry_sent if "refused writing" in json.dumps(e)]
    assert real_lines and all(e["extra"]["exception_class"] == "StoreUnavailable"
                              and e["extra"]["frames"] for e in real_lines), \
        "the real relay's record_write_failed, with its exception's fields, reached the gate"
    assert len(sentry_sent) > 5 and len(sentry_lines) > 3
    text = json.dumps([sentry_sent, sentry_lines])
    assert SERIAL not in text and ADDRESS not in text
    assert "QZXW" in text                               # the serial number's last four only


def test_without_the_relays_values_in_hand_the_serial_would_leave(
        made, clock, sentry_sent, sentry_lines, monkeypatch):
    # The test can fail: with the gate no longer asking the real relay, the whole serial
    # number reaches a payload (the address is still caught by its shape).
    relay = made[3]
    monkeypatch.setattr(relay, "values_in_hand", lambda: frozenset())
    _planted_everywhere(made, clock, holding=False)
    assert SERIAL in json.dumps([sentry_sent, sentry_lines])
