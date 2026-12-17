"""The gate on whole reports (docs/specs/2026-12-15-other-bambu-models-design-details.md, "The
gate"): every request for the printer's whole report (`pushall`) goes through one gate that
keeps the family's least gap since the last, 300 s until a sync answer names the family (`run
--whole-report-seconds`, hidden from --help). A request the gate holds is sent when the gap
ends, never dropped. The askers: the run loop's waits (`whole_report`, `request_report`), the
connection's request, a change before any whole report (rule 4 of the merge), the printer
library's own request after a silence, and the connection check's. Time is a fake clock."""

import json

from penguin_delivery_connector import connection_check
from penguin_delivery_connector import printer as pr

from connector_fakes import FakeBambuPrinter, FakeClock, FakeMqtt

H2S_FAMILY = {'standing': 'seen', 'start_address': 'store', 'upload_folder': '',
              'whole_report_every_s': 3, 'reports': 'whole'}
P1_FAMILY = {'standing': 'believed', 'start_address': 'sdcard', 'upload_folder': 'sdcard/',
             'whole_report_every_s': 300, 'reports': 'changes'}


# -- the gate alone ---------------------------------------------------------------------------

def test_the_first_request_goes_at_once_and_the_next_waits_for_the_gap():
    clock = FakeClock()
    gate = pr.WholeReportGate(clock, every_s=300)
    sent = []
    assert gate.ask(lambda: sent.append(clock())) is True
    clock.advance(10)
    assert gate.ask(lambda: sent.append(clock())) is False
    assert gate.pending
    clock.advance(289)
    assert gate.tick(lambda: sent.append(clock())) is False
    clock.advance(1)
    assert gate.tick(lambda: sent.append(clock())) is True
    assert sent == [1000.0, 1300.0] and not gate.pending
    assert gate.tick(lambda: sent.append(clock())) is False


def test_many_held_requests_are_one_request_when_the_gap_ends():
    clock = FakeClock()
    gate = pr.WholeReportGate(clock, every_s=5)
    sent = []
    gate.ask(lambda: sent.append(1))
    for _ in range(4):
        clock.advance(1)
        gate.ask(lambda: sent.append(1))
    clock.advance(1)
    gate.ask(lambda: sent.append(1))
    assert sent == [1, 1]


def test_a_wanted_request_is_sent_at_the_next_tick_once_the_gap_allows():
    clock = FakeClock()
    gate = pr.WholeReportGate(clock, every_s=3)
    sent = []
    gate.want()
    assert gate.tick(lambda: sent.append(clock())) is True
    gate.want()
    clock.advance(2)
    gate.tick(lambda: sent.append(clock()))
    clock.advance(1)
    gate.tick(lambda: sent.append(clock()))
    assert sent == [1000.0, 1003.0]


def test_a_send_that_raises_still_counts_and_is_not_repeated_at_once():
    clock = FakeClock()
    gate = pr.WholeReportGate(clock, every_s=3)

    def boom():
        raise RuntimeError('not connected')

    assert gate.ask(boom) is True
    assert gate.ask(boom) is False


# -- the printer link's gate ------------------------------------------------------------------

def link(clock, **kwargs):
    made = pr.PrinterLink('10.0.0.42', '01P00A', '12345678', printer_factory=FakeBambuPrinter,
                          clock=clock, **kwargs)
    made.connect()
    return made


def test_until_the_family_is_named_the_gap_is_the_setting_300_by_default():
    clock = FakeClock()
    one = link(clock)
    assert one.whole_report_gap_s == 300
    assert link(clock, whole_report_seconds=0.05).whole_report_gap_s == 0.05


def test_the_family_names_its_gap_and_the_setting_caps_it():
    clock = FakeClock()
    one = link(clock)
    one.take_family(H2S_FAMILY)
    assert one.whole_report_gap_s == 3
    one.take_family(P1_FAMILY)
    assert one.whole_report_gap_s == 300
    fast = link(clock, whole_report_seconds=0.05)
    fast.take_family(P1_FAMILY)
    assert fast.whole_report_gap_s == 0.05
    one.take_family(None)                    # the model no longer known
    assert one.whole_report_gap_s == 300
    one.take_family({'whole_report_every_s': 'soon'})
    assert one.whole_report_gap_s == 300


def test_the_run_loops_requests_go_through_the_gate_and_are_sent_when_it_opens():
    clock = FakeClock()
    one = link(clock)
    one.take_family(H2S_FAMILY)
    printer = one._printer
    one.whole_report()
    one.request_report()
    assert printer.pushalls == 1
    clock.advance(3)
    one.snapshot()                           # the connector's tick sends the held one
    assert printer.pushalls == 2
    one.snapshot()
    assert printer.pushalls == 2


def test_the_librarys_own_request_after_a_silence_waits_for_the_gate():
    clock = FakeClock()
    one = link(clock)
    printer = one._printer
    one.request_report()
    assert printer.pushalls == 1
    # The library asks for itself (its `_update` after 60 s of silence): held by the gate.
    assert printer.mqtt_client.pushall() is True
    clock.advance(299)
    one.snapshot()
    assert printer.pushalls == 1
    clock.advance(1)
    one.snapshot()
    assert printer.pushalls == 2


class Hooked(FakeBambuPrinter):
    """The library with paho's client and its hooks, as the real one has them."""

    def __init__(self, *a):
        super().__init__(*a)
        self.mqtt_client = FakeMqtt()
        self.mqtt_client.pushall_aggressive = True


def hooked(clock, **kwargs):
    made = pr.PrinterLink('10.0.0.42', '01P00A', '12345678', printer_factory=Hooked,
                          clock=clock, **kwargs)
    made.connect()
    return made


def pushalls_published(mqtt):
    return [payload for topic, payload, _qos in mqtt._client.published
            if 'pushing' in json.loads(payload)]


def test_the_connections_request_is_the_connectors_own_through_the_gate():
    clock = FakeClock()
    one = hooked(clock)
    mqtt = one._printer.mqtt_client
    # The library's own request at each connection is turned off; the connector asks.
    assert mqtt.pushall_aggressive is False
    mqtt.attempt_connects()
    assert [json.loads(p) for p in pushalls_published(mqtt)] == [pr.PUSHALL_MESSAGE]
    clock.advance(10)
    mqtt.drops()
    mqtt.attempt_connects()                  # within the gap: held
    assert len(pushalls_published(mqtt)) == 1


def test_a_held_connection_request_goes_at_the_tick_once_the_gap_ends():
    clock = FakeClock()
    one = hooked(clock)
    mqtt = one._printer.mqtt_client
    asked = []
    mqtt.pushall = lambda: asked.append(clock()) or True
    one._library_pushall = mqtt.pushall
    mqtt.attempt_connects()
    clock.advance(1)
    mqtt.drops()
    mqtt.attempt_connects()
    clock.advance(299)
    one.snapshot()
    assert asked == [1300.0]


def test_a_change_before_any_whole_report_asks_for_one_through_the_gate():
    clock = FakeClock()
    one = hooked(clock)
    one.take_family(P1_FAMILY)
    mqtt = one._printer.mqtt_client
    mqtt.attempt_connects()                  # the connection's request goes
    clock.advance(400)
    mqtt.delivers(json.dumps({'print': {'command': 'push_status', 'msg': 1,
                                        'mc_percent': 3}}).encode())
    assert len(pushalls_published(mqtt)) == 2
    mqtt.delivers(json.dumps({'print': {'command': 'push_status', 'msg': 1,
                                        'mc_percent': 4}}).encode())
    assert len(pushalls_published(mqtt)) == 2   # held: the gap since the last


def test_requests_before_any_connection_never_raise():
    one = pr.PrinterLink('10.0.0.42', '01P00A', '12345678')
    one.request_report()
    one.whole_report()


# -- the connection check's request -------------------------------------------------------------

class FakeSessionClient:
    def __init__(self, answers=True):
        self.published = []
        self.on_message = None
        self.answers = answers

    def subscribe(self, topic):
        self.topic = topic

    def publish(self, topic, payload):
        self.published.append((topic, json.loads(payload)))

    def loop(self, timeout=None):
        if self.answers and self.on_message is not None:
            self.on_message(self, None, object())
        return 0


def test_the_connection_checks_request_goes_through_a_gate():
    clock = FakeClock()
    gate = pr.WholeReportGate(clock, every_s=300)
    gate.ask(lambda: None)                   # a request went a moment ago
    client = FakeSessionClient(answers=True)
    heard = connection_check.MqttSession(client).first_message('01P00A', 1.0, gate=gate)
    assert heard is True                     # the printer spoke on its own
    assert client.published == []            # the request was held
    assert gate.pending


def test_the_connection_check_asks_at_once_with_a_gate_of_its_own():
    client = FakeSessionClient(answers=True)
    assert connection_check.MqttSession(client).first_message('01P00A', 1.0) is True
    assert client.published == [(connection_check.request_topic('01P00A'),
                                 connection_check.PUSHALL)]


def test_the_check_hands_its_gate_to_the_first_message():
    seen = {}

    class Session:
        def first_message(self, serial, wait_s, gate=None):
            seen['gate'] = gate
            return True

        def close(self):
            pass

    gate = pr.WholeReportGate(FakeClock(), every_s=3)
    connection_check.check('10.0.0.42', '01P00A', '12345678',
                           connect=lambda *a: type('S', (), {'close': lambda s: None})(),
                           tls=lambda *a: 'TLSv1.2', mqtt=lambda *a: Session(),
                           ftps=lambda *a: None, system=lambda *a: None, gate=gate,
                           clock=FakeClock())
    assert seen['gate'] is gate
