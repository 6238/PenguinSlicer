"""Progress streams for delivery jobs, `GET /api/printer/deliveries/<delivery>/events`,
counted with the slice jobs' streams toward the four for one user (README-details.md,
"Running the relay, from phase 5", item 8, and "Progress streams";
contracts/wizard-front-server.md, "`GET /api/printer/deliveries/<delivery>/events`";
contracts/relay-caller.md, "Following a delivery job"), on a fake clock against the stand-in
relay. A page reads its stream on a thread of its own (`test_streams.Reader`)."""

import json

import pytest

import relay_fake
from front_helpers import shut
from printer_helpers import (ASKER, EXAMPLES, bucket, calls, client, example,  # noqa: F401
                             log, open_, printer_app, relay)
from sliced_helpers import running
from test_streams import Reader, Recording

DELIVERY = "j5b20e7c4"
EVENTS = (EXAMPLES / "printer-delivery-events.txt").read_text()
#: The example's reports, in order.
REPORTS = [json.loads(line[len("data: "):]) for line in EVENTS.splitlines()
           if line.startswith('data: {"job"')]
#: The version the example's stream names.
EXAMPLE_VERSION = json.loads(EVENTS.split("\n", 2)[1][len("data: "):])["version"]
PATH = f"/api/printer/deliveries/{DELIVERY}/events"


@pytest.fixture
def clock():
    return Recording()


@pytest.fixture
def app(tmp_path, clock, log, standin, bucket):
    app = printer_app(tmp_path, clock, log, standin, bucket)
    app.extensions["penguin_front"]["version"] = EXAMPLE_VERSION
    yield app
    shut(app, standin)


def streams(app):
    return app.extensions["penguin_front"]["streams"]


def open_stream(client, delivery=DELIVERY, close_after=None):
    answer = open_(client, "GET", f"/api/printer/deliveries/{delivery}/events",
                   buffered=False)
    assert answer.status_code == 200, answer.get_data(as_text=True)
    return Reader(answer, close_after)


def refused(client, delivery=DELIVERY):
    answer = open_(client, "GET", f"/api/printer/deliveries/{delivery}/events",
                   buffered=False)
    body = answer.get_json()
    answer.close()
    return answer.status_code, body["code"], answer.headers["Content-Type"]


def subscriptions(relay):
    return relay._subscriptions


# The stream, event by event.

def test_the_stream_is_the_contracts_example_event_for_event(client, relay, clock):
    reader = open_stream(client)
    reader.wait(lambda r: len(r.progress()) == 1, "the first report")
    [arguments] = calls(relay, "subscribe")
    assert (arguments["asker"], arguments["delivery_id"]) == (ASKER, DELIVERY)
    for report in REPORTS[1:5]:  # the sequences 3, 6, 9 and 11, as the example skips some
        relay.feed(DELIVERY, report)
    reader.wait(lambda r: len(r.progress()) == 5, "five reports")
    clock.wait_for_sleepers(1)
    clock.advance(15)
    reader.wait(lambda r: r.events()[-1][0] == "comment", "the comment line")
    relay.feed(DELIVERY, REPORTS[5])
    reader.wait(lambda r: len(r.progress()) == 6, "the report at layer 76")
    relay.feed(DELIVERY, REPORTS[6])  # final, with sliced_file_kept
    reader.wait_for_end()
    assert reader.text.strip() == EVENTS.strip()
    assert reader.answer.headers["Content-Type"] == "text/event-stream"
    assert reader.answer.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize("final", ["printer-delivery-stopped-at-printer.json",
                                   "printer-delivery-ended-while-waiting.json"])
def test_a_stopped_print_s_final_report_closes_the_stream(client, relay, log, final):
    # A print stopped at the printer ends `cancelled` with `stopped_by`, a final state the
    # progress report allows: the stream sends it as it is and closes, as after any final
    # report (contracts/wizard-front-server.md, "How a print ended").
    report = example(final)["progress"]
    reader = open_stream(client, delivery=report["job"])
    reader.wait(lambda r: len(r.progress()) == 1, "the first report")
    relay.feed(report["job"], report)
    reader.wait_for_end()
    assert reader.progress()[-1] == report
    assert log.events("stream_closed")[0]["why"] == "final"


def test_a_report_the_relay_gives_before_subscribe_returns_follows_the_first(client, relay):
    # The real relay hands over, inside `subscribe`, a report made between its `first` and
    # its taking the listener (penguin_delivery_relay's `Relay.subscribe`): the page gets it
    # after the first report, as any other.
    relay.during_subscribe[DELIVERY] = [REPORTS[1]]
    reader = open_stream(client)
    reader.wait(lambda r: len(r.progress()) == 2, "the first report and the early one")
    assert [r["sequence"] for r in reader.progress()] == [1, 3]
    relay.feed(DELIVERY, REPORTS[6])
    reader.wait_for_end()


def test_a_relay_stopped_before_subscribe_returns_closes_the_stream_at_once(client, relay,
                                                                           log):
    # The real relay, already stopping, gives its listener None inside `subscribe`.
    relay.during_subscribe[DELIVERY] = [None]
    reader = open_stream(client)
    reader.wait_for_end()
    assert len(reader.progress()) == 1
    [closed] = log.events("stream_closed")
    assert closed["why"] == "relay_ended"


def test_a_report_of_a_sequence_already_sent_is_not_sent_again(client, relay):
    reader = open_stream(client)
    reader.wait(lambda r: len(r.progress()) == 1, "the first report")
    relay.feed(DELIVERY, REPORTS[2])           # 6
    relay.feed(DELIVERY, REPORTS[1])           # 3: lower, skipped
    relay.feed(DELIVERY, dict(REPORTS[2], stale=True))  # 6 again: skipped
    relay.feed(DELIVERY, REPORTS[3])           # 9
    reader.wait(lambda r: len(r.progress()) == 3, "three reports")
    assert [r["sequence"] for r in reader.progress()] == [1, 6, 9]


def test_the_first_report_is_the_relays_current_one_whatever_its_sequence(client, relay):
    # After a restart of the front server the relay goes on from the record's sequence,
    # which may be lower than one a page saw: the stream's first report is taken as it is.
    relay.firsts[DELIVERY] = dict(REPORTS[5], sequence=2)
    reader = open_stream(client)
    reader.wait(lambda r: len(r.progress()) == 1, "the first report")
    assert reader.events()[1] == ("progress", "2", dict(REPORTS[5], sequence=2))


def test_the_listeners_none_closes_the_stream_without_a_final_report(client, relay, log,
                                                                    app):
    reader = open_stream(client)
    reader.wait(lambda r: len(r.progress()) == 1, "the first report")
    relay.feed(DELIVERY, None)
    reader.wait_for_end()
    assert [r["state"] for r in reader.progress()] == ["queued"]
    assert streams(app).held("dev-user") == 0
    [line] = log.events("stream_closed")
    assert (line["why"], line["delivery"], line["group"]) == \
        ("relay_ended", DELIVERY, "dev-group")
    assert all(s.closed for s in subscriptions(relay))


def test_the_relays_stop_ends_every_delivery_stream(client, relay, app, log):
    reader = open_stream(client)
    reader.wait(lambda r: len(r.progress()) == 1, "the first report")
    relay.stop()
    streams(app).stop()
    reader.wait_for_end()
    assert log.events("stream_closed")[0]["why"] in ("relay_ended", "stopping")


def test_the_front_servers_stop_ends_a_delivery_stream(client, app, log):
    reader = open_stream(client)
    reader.wait(lambda r: len(r.progress()) == 1, "the first report")
    streams(app).stop()
    reader.wait_for_end()
    assert log.events("stream_closed")[0]["why"] == "stopping"


def test_a_page_that_goes_closes_the_subscription_and_leaves_the_count(client, relay, app,
                                                                      log):
    reader = open_stream(client, close_after=2)
    reader.wait_for_end()
    assert streams(app).held("dev-user") == 0
    assert all(s.closed for s in subscriptions(relay))
    [opened] = log.events("stream_opened")
    assert opened["streams_held"] == 1 and opened["delivery"] == DELIVERY
    assert log.events("stream_closed")[0]["why"] == "page_gone"


def test_a_stream_whose_first_report_is_final_is_sent_at_once_and_never_counted(
        client, relay, app, log):
    relay.firsts[DELIVERY] = REPORTS[6]
    for _ in range(5):
        reader = open_stream(client)
        reader.wait_for_end()
        assert [r["state"] for r in reader.progress()] == ["done"]
    assert streams(app).held("dev-user") == 0
    assert log.events("stream_opened") == [] and log.events("stream_closed") == []


def test_a_head_is_answered_with_the_streams_headers_and_holds_nothing(client, relay, app):
    answer = open_(client, "HEAD", PATH)
    assert answer.status_code == 200 and answer.get_data() == b""
    assert answer.headers["Content-Type"] == "text/event-stream"
    assert streams(app).held("dev-user") == 0
    assert all(s.closed for s in subscriptions(relay))


# Refused before the stream starts.

def test_unknown_delivery_and_a_failing_store_are_refused_with_ordinary_json(client, relay):
    relay.fail("subscribe", relay_fake.UnknownDelivery("by the test"))
    assert refused(client) == (404, "front.delivery_unknown", "application/json")
    relay.fail("subscribe", relay_fake.StoreUnavailable("by the test"))
    assert refused(client) == (503, "front.state_bucket_unreachable", "application/json")


def test_a_stream_asked_for_once_stopping_says_so_in_its_detail(client, relay, app,
                                                                 standin):
    standin.add_job("j1", "dev-user", "p", "s", running("j1", 5), file=b"sliced")
    streams(app).stop()
    for path in (PATH, "/api/slices/j1/events"):
        answer = open_(client, "GET", path, buffered=False)
        body = answer.get_json()
        answer.close()
        assert (answer.status_code, body["code"]) == (429, "front.too_many_streams")
        assert body["detail"] == "the front server is stopping and opens no more streams"
    assert all(s.closed for s in subscriptions(relay))


def test_a_fifth_stream_across_slice_and_delivery_jobs_is_refused_before_it_starts(
        client, relay, app, standin):
    standin.add_job("j1", "dev-user", "p", "s", running("j1", 5), file=b"sliced")
    standin.add_job("j2", "dev-user", "p", "s", running("j2", 5), file=b"sliced")
    readers = [Reader(open_(client, "GET", f"/api/slices/{job}/events", buffered=False))
               for job in ("j1", "j2")]
    readers += [open_stream(client, "j1aaaaaaa"), open_stream(client, "j2bbbbbbb")]
    for reader in readers:
        reader.wait(lambda r: len(r.progress()) == 1, "a first report")
    assert streams(app).held("dev-user") == 4
    answer = open_(client, "GET", "/api/printer/deliveries/j3ccccccc/events", buffered=False)
    body = answer.get_json()
    answer.close()
    assert (answer.status_code, body["code"], answer.headers["Content-Type"]) == \
        (429, "front.too_many_streams", "application/json")
    assert body["detail"] == "4 progress streams held, the most one user may hold"
    assert body == example("printer-delivery-too-many-streams.json")
    assert "Retry-After" not in answer.headers
    # The refused stream's subscription is closed, and nothing more is counted.
    assert [s.closed for s in subscriptions(relay) if s.delivery_id == "j3ccccccc"] == [True]
    # A slice job already followed is let in at the limit, its oldest stream replaced.
    again = Reader(open_(client, "GET", "/api/slices/j1/events", buffered=False))
    again.wait(lambda r: len(r.progress()) == 1, "the reopened slice stream")
    readers[0].wait_for_end()
    assert streams(app).held("dev-user") == 4
    relay.feed("j1aaaaaaa", dict(REPORTS[6], job="j1aaaaaaa"))  # one print ends
    readers[2].wait_for_end()
    assert streams(app).held("dev-user") == 3
    accepted = open_stream(client, "j3ccccccc")
    accepted.wait(lambda r: len(r.progress()) == 1, "the new stream's first report")
    assert streams(app).held("dev-user") == 4


def test_at_the_limit_a_new_stream_on_a_delivery_already_followed_replaces_the_oldest(
        client, app, log):
    readers = [open_stream(client, f"j{n}aaaaaaa") for n in range(3)]
    readers.append(open_stream(client))
    for reader in readers:
        reader.wait(lambda r: len(r.progress()) == 1, "a first report")
    again = open_stream(client)
    again.wait(lambda r: len(r.progress()) == 1, "the reopened stream's first report")
    readers[3].wait_for_end()
    assert streams(app).held("dev-user") == 4
    assert "replaced" in [line["why"] for line in log.events("stream_closed")]


def test_a_slice_job_and_a_delivery_job_of_one_id_are_two_jobs(client, app, standin):
    standin.add_job(DELIVERY, "dev-user", "p", "s", running(DELIVERY, 5), file=b"sliced")
    readers = [Reader(open_(client, "GET", f"/api/slices/{DELIVERY}/events", buffered=False))
               for _ in range(2)]
    readers += [open_stream(client) for _ in range(2)]
    for reader in readers:
        reader.wait(lambda r: len(r.progress()) == 1, "a first report")
    assert refused(client, "j9fffffff")[0] == 429
    assert all(not reader.ended for reader in readers)
