"""The answer for a printer's three values (the several printers design, "The three values
fetched for a printer's screen"): an ask in a sync answer's `values_asked` is answered once,
on its own route, from the settings file, or `missing` for a printer the connector does not
hold; no value is in the connector's log file, on its screen or in a report, but the note
`printer_values_given` with the printer and the ask."""
import json

from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector import telemetry as telemetry_module
from penguin_delivery_connector.relay_client import RelayUnreachable

from test_connector_several_printers import P1, P2, P3, SERIAL1, SeveralCase, printer_entry

ASK = 'v6e2a0c4d8b1f9357'
ASK2 = 'v6e2a0c4d8b1f9358'


class TestTheAnswer(SeveralCase):
    def make(self, *args, **kwargs):
        loop = super().make(*args, **kwargs)
        self.telemetry = telemetry_module.Telemetry(
            self.relay, loop.config, clock=self.clock, wall=lambda: 1e9, boot='b71c0e2a',
            platform={'os': 'Linux', 'os_version': '6', 'machine': 'x', 'runtime': 'x'})
        loop.telemetry = self.telemetry
        loop.telling.telemetry = self.telemetry
        return loop

    def ask(self, loop, *asks):
        self.relay.answers.append({'values_asked': [{'ask': a, 'printer': p}
                                                    for a, p in asks]})
        loop.tick()                                   # the sync brings the asks
        for _ in asks:
            loop.tick()                               # one answer a tick

    def test_an_ask_is_answered_from_the_settings_file(self):
        loop = self.make()
        self.ask(loop, (ASK, P1))
        assert self.relay.values_given == [
            (ASK, P1, {'serial': SERIAL1, 'address': '192.168.1.41',
                       'access_code': 'code0001'}, False)]

    def test_a_printer_not_held_is_answered_missing(self):
        loop = self.make()
        self.ask(loop, (ASK, P3))
        assert self.relay.values_given == [(ASK, P3, None, True)]

    def test_the_simulated_printers_ports_travel_with_its_address(self):
        loop = self.make(printers=[printer_entry(P1, SERIAL1, '127.0.0.1',
                                                 printer_mqtt_port=18883,
                                                 printer_ftps_port=1990)])
        self.ask(loop, (ASK, P1))
        assert self.relay.values_given[0][2]['address'] == '127.0.0.1:18883,1990'

    def test_each_ask_is_answered_once_however_often_it_is_given(self):
        loop = self.make()
        self.ask(loop, (ASK, P1), (ASK2, P2))
        self.relay.answers.append({'values_asked': [{'ask': ASK, 'printer': P1}]})
        self.clock.advance(rl.SYNC_INTERVAL)
        loop.tick()
        loop.tick()
        assert [given[0] for given in self.relay.values_given] == [ASK, ASK2]

    def test_an_answer_the_relay_no_longer_waits_for_is_not_sent_again(self):
        loop = self.make()
        self.relay.values_answer = False              # 404 unknown ask
        self.ask(loop, (ASK, P1))
        for _ in range(3):
            self.clock.advance(rl.SYNC_INTERVAL)
            loop.tick()
        assert len(self.relay.values_given) == 1
        assert self.said('PenguinSlicer no longer waited for the ask')

    def test_an_answer_that_fails_is_not_sent_again(self):
        loop = self.make()
        self.relay.values_answer = RelayUnreachable('printer-values failed')
        self.ask(loop, (ASK, P1))
        loop.tick()
        assert len(self.relay.values_given) == 1
        assert self.said(f"could not answer PenguinSlicer's ask {ASK}")

    def test_no_value_is_on_the_screen_in_the_log_file_or_in_a_report(self):
        loop = self.make()
        self.ask(loop, (ASK, P1))
        reports = [r for r in self.telemetry.pending()]
        # The event of the contract's (connector-relay.md, "The three values"), with the
        # printer's id beside its row's field, as the six printer events carry it.
        given = [r for r in reports if r['event'] == 'printer_values_given']
        assert given and given[0]['fields'] == {'printer': P1, 'ask': ASK}
        text = '\n'.join(self.logged) + json.dumps(reports)
        for value in (SERIAL1, '192.168.1.41', 'code0001'):
            assert value not in text, value

    def test_a_relay_client_without_the_route_is_answered_nothing(self):
        loop = self.make()
        self.relay.printer_values = None              # a stand-in with no such call
        self.relay.answers.append({'values_asked': [{'ask': ASK, 'printer': P1}]})
        loop.tick()
        loop.tick()
        assert self.relay.values_given == []
