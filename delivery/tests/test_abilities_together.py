"""Abilities with both halves together (contracts/connector-relay.md, "Every request"; the
design of Thu 2026-12-03, "Old and new together"): the connector's real RelayClient and RunLoop
talking to the contract's Relay through an in-process session, as in `test_pairing_together.py`.

Each side lists its abilities in one header on every exchange and uses a new thing only when
the other has listed it. A connector of now and the relay each hear the other's list, and the
code id and build time its User-Agent names reach the printer object.
A connector that lists none, which stands for a connector started before a deploy of the relay
(`no_abilities_connector.NoAbilitiesClient`), still pairs and prints, is called out of date in
the printer object, and is asked for nothing new; its code decides nothing."""

from penguin_delivery_connector import USER_AGENT, relay_client, user_agent
from penguin_delivery_connector import abilities as connector_abilities
from penguin_delivery_connector import config as cfg
from penguin_delivery_connector.relay_client import RelayClient
from penguin_delivery_connector.run_loop import InlineExecutor, RunLoop
from penguin_delivery_relay import abilities

from no_abilities_connector import NoAbilitiesClient
from test_pairing_together import BASE, CONNECTOR, Shop
from together.transport import InProcessSession


class HeardSession(InProcessSession):
    """The in-process session, which also keeps each request's headers and each answer's
    abilities header, in order."""

    def __init__(self, app):
        super().__init__(app)
        self.sent = []          # (path, the request's headers)
        self.answered = []      # (path, the answer's abilities header, or None)

    def _send(self, method, url, headers=None, json=None, **ignored):
        response = super()._send(method, url, headers=headers, json=json, **ignored)
        path = self.calls[-1][1]
        self.sent.append((path, dict(headers or {})))
        self.answered.append((path, response.headers.get(abilities.HEADER)))
        return response


class AbilitiesShop(Shop):
    """The pairing shop, its connector started with `client_class` and its requests heard."""

    def __init__(self, tmp_path, client_class=RelayClient):
        self.client_class = client_class
        super().__init__(tmp_path)

    def start_connector(self):
        self.session = HeardSession(self.relay.connector_app)
        config = cfg.load_config(self.config_path)
        client = self.client_class(BASE, token=config.token or None, session=self.session)
        return RunLoop(config, client, self.printer, clock=self.mono, sleep=self.advance,
                       log=lambda *a: self.logged.append(' '.join(str(x) for x in a)),
                       executor=InlineExecutor(),
                       download_dir=str(self.tmp_path / 'downloads'),
                       pairing_code_path=self.code_path,
                       new_code=lambda: next(self.codes))

    def print_once(self):
        """A send printed to its end: the delivery job's id and its record."""
        answer = self.send()
        assert answer.status == 202, answer
        delivery = answer.body['delivery']['id']
        self.tick(5)                              # the sync hands the job out; it runs
        assert len(self.printer.started) == 1
        self.tick(10)
        self.printer.finish()
        for _ in range(3):
            self.tick(10)
        return delivery, self.relay_bench.record(delivery)


def test_a_connector_of_this_code_and_the_relay_each_hear_the_others_abilities_and_code(
        tmp_path, monkeypatch):
    # The code id and build time a packed wheel holds; the suite runs the code unpacked.
    monkeypatch.setattr(relay_client, 'USER_AGENT',
                        user_agent('fd9f31483dc2', '2026-12-05T22:03:11Z'))
    shop = AbilitiesShop(tmp_path).paired()
    assert shop.session.sent, 'the connector made no request'
    for path, headers in shop.session.sent:
        # The connector's own list, which each side grows in the pull request that builds
        # what a name names, and so is not always the relay's.
        assert headers.get(abilities.HEADER) == connector_abilities.write(
            connector_abilities.OURS), path
    for path, listed in shop.session.answered:
        assert listed == abilities.write(abilities.RELAYS), path
    assert shop.loop.relay.relay_can('printer_messages')
    assert shop.relay.connector_can(CONNECTOR, 'printer_messages')
    assert shop.printer_object()['connector'] == {
        'code_of': 'fd9f31483dc2', 'build_time': '2026-12-05T22:03:11Z', 'outdated': False}


def test_a_connector_that_lists_no_abilities_pairs_prints_and_is_called_out_of_date(tmp_path):
    shop = AbilitiesShop(tmp_path, NoAbilitiesClient).paired()
    printer = shop.printer_object()
    assert (printer['state'], printer['pairing']) == ('free', 'complete')
    delivery, record = shop.print_once()
    assert record['ended'] == 'done', (record['ended'], record['final_report'])
    assert shop.printer.started == [f'Gusset_Plate-20261128-1205-{delivery}.gcode.3mf']
    # No request carried the header, though every answer listed the relay's abilities.
    assert len(shop.session.sent) > 5
    for path, headers in shop.session.sent:
        assert abilities.HEADER not in headers, path
        assert headers['User-Agent'] == USER_AGENT, path
    for path, listed in shop.session.answered:
        assert listed == abilities.write(abilities.RELAYS), path
    # The relay holds it to none; its code, unpacked here and so not known, decides nothing.
    assert not shop.relay.connector_can(CONNECTOR, 'printer_messages')
    assert shop.printer_object()['connector'] == {
        'code_of': None, 'build_time': None, 'outdated': True}
    # The connector asks for nothing new: it knows no ability of the relay's.
    assert not any(shop.loop.relay.relay_can(name) for name in abilities.RELAYS)


def test_a_connector_of_now_with_a_relay_that_lists_none_of_the_three(tmp_path, monkeypatch):
    """A printer that cannot be connected to (contracts/connector-relay.md, "Old and new
    together, for a printer that cannot be connected to"): the connector of now, its looking
    on, against a relay that lists none of the three abilities of a connection change, as a
    front server rolled back is. It pairs and syncs as before; the relay hears none of the three and holds no change for it, so the
    page's change is refused; and the connector, which knows the relay cannot give one, asks
    for nothing."""
    from test_connection_change_together import ChangeShop
    three = {'connection_change', 'connection_value_access_code', 'connection_value_address'}
    before = tuple(name for name in abilities.RELAYS if name not in three)
    monkeypatch.setattr(abilities, 'RELAYS', before)
    monkeypatch.setattr(abilities, 'HEARD', frozenset(before))
    shop = ChangeShop(tmp_path).paired()
    shop.ticks()
    assert not any(shop.loop.relay.relay_can(name) for name in three)
    assert not any(shop.relay.connector_can(CONNECTOR, name) for name in three)
    printer = shop.printer_object()
    assert (printer['state'], printer['connector']['outdated']) == ('free', False)
    refused = shop.change({'access_code': 'NEWCODE9'})
    assert (refused.status, refused.body['code']) == (
        409, 'delivery.connection_change_unavailable')
    shop.ticks()
    assert shop.loop.looking.changes.report() is None
    assert shop.printer_object()['connection_change'] is None
    assert cfg.load_config(shop.config_path).access_code == 'OLDCODE1'


def test_a_connector_restarted_with_its_abilities_is_no_longer_out_of_date(tmp_path):
    """A connector started before a deploy is out of date only until it is started again: each
    request heard replaces the list the relay keeps."""
    shop = AbilitiesShop(tmp_path, NoAbilitiesClient).paired()
    assert shop.printer_object()['connector']['outdated'] is True
    shop.loop.stop()
    shop.client_class = RelayClient
    shop.loop = shop.start_connector()
    shop.tick()
    assert shop.relay.connector_can(CONNECTOR, 'printer_messages')
    assert shop.printer_object()['connector'] == {
        'code_of': None, 'build_time': None, 'outdated': False}
