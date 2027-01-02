"""Abilities with both halves together (contracts/connector-relay.md, "Every request"; the
design of Thu 2026-12-03, "Old and new together"): a connector's process (harness/)
talking to the contract's Relay through an in-process session, as in `test_pairing_together.py`.

Each side lists its abilities in one header on every exchange and uses a new thing only when
the other has listed it. A connector of now and the relay each hear the other's list, and the
code id and build time its User-Agent names reach the printer object.
A connector that lists none, which stands for a connector started before a deploy of the relay
(`no_abilities_connector.NoAbilitiesSession`), still pairs, lacks `several_printers` and so is
given no printer and no job, is called out of date in the list of printer connectors, and is
asked for nothing new; its code decides nothing."""

import pathlib
import re

from penguin_delivery_relay import abilities

import joined_steps
import settings_folder
from no_abilities_connector import NoAbilitiesSession
from service_fakes import ALEX
from test_pairing_together import CONNECTOR, Shop
from together.transport import InProcessSession


#: The User-Agent of a connector whose code was not packed, or was packed at that time.
AGENT_FORM = re.compile(r'penguinslicer-connector/(unpacked|[0-9a-f]{12}( \(built \S+Z\))?)')
UNPACKED = {'code_of': None, 'build_time': None}


def user_agent(code_of, build_time=None):
    """The User-Agent of a connector of that code, built at that time."""
    return ('penguinslicer-connector/unpacked' if code_of is None else
            f'penguinslicer-connector/{code_of} (built {build_time})')


def the_connectors_own():
    """The abilities in the connector's source, as its packing reads them (scripts/pack.py)."""
    rust = pathlib.Path(__file__).resolve().parents[1] / 'connector-rust'
    listed = re.search(r'pub const OURS: \[&str; \d+\] = \[(.*?)\];',
                       (rust / 'src' / 'abilities.rs').read_text(encoding='utf-8'), re.DOTALL)
    return re.findall(r'"([a-z_]+)"', listed.group(1))


class HeardSession(InProcessSession):
    """The in-process session, which also keeps each request's headers and each answer's
    abilities header, in order. The User-Agent the connector sends is held to its form and
    then replaced by `agent`: what a connector is packed with is fixed when it is built, and
    the suite runs one that is not packed."""

    def __init__(self, app, agent=user_agent(None)):
        super().__init__(app)
        self.agent = agent
        self.sent = []          # (path, the request's headers)
        self.answered = []      # (path, the answer's abilities header, or None)

    def _send(self, method, url, headers=None, json=None, **ignored):
        assert AGENT_FORM.fullmatch(headers['User-Agent']), headers
        headers = dict(headers, **{'User-Agent': self.agent})
        response = super()._send(method, url, headers=headers, json=json, **ignored)
        path = self.calls[-1][1]
        self.sent.append((path, dict(headers or {})))
        self.answered.append((path, response.headers.get(abilities.HEADER)))
        return response


class AbilitiesShop(Shop):
    """The pairing shop, its connector's requests heard; with `lists` false it is a connector
    that lists no abilities."""

    def __init__(self, tmp_path, lists=True, agent=user_agent(None), **opened):
        self.lists = lists
        self.agent = agent
        super().__init__(tmp_path, **opened)

    def start_connector(self):
        self.heard = HeardSession(self.relay.connector_app, self.agent)
        self.session = self.heard if self.lists else NoAbilitiesSession(self.heard)
        return super().start_connector()

    def connector_listed(self):
        """The printer connector as `GET /api/printers` lists it."""
        connector, = self.relay.printers(ALEX).body['connectors']
        return connector


def test_a_connector_of_this_code_and_the_relay_each_hear_the_others_abilities_and_code(
        tmp_path):
    told = []
    shop = AbilitiesShop(tmp_path, agent=user_agent('fd9f31483dc2', '2026-12-05T22:03:11Z'),
                         reports={'boot': 'b71c0e2a', 'platform': {'os': 'Linux'}},
                         sends=lambda path, body: told.append((path, body))).paired()
    assert shop.heard.sent, 'the connector made no request'
    for path, headers in shop.heard.sent:
        # The connector's own list, which each side grows in the pull request that builds
        # what a name names, and so is not always the relay's.
        assert headers[abilities.HEADER] == ','.join(the_connectors_own()), path
    for path, listed in shop.heard.answered:
        assert listed == abilities.write(abilities.RELAYS), path
    # It passes the printer's messages on, which it does only to a relay that lists them.
    for _ in range(30):
        shop.tick()
    assert any(body.get('printer_messages') for path, body in told
               if path.endswith('/telemetry'))
    assert shop.relay.connector_can(CONNECTOR, 'printer_messages')
    assert shop.printer_object()['connector'] == {
        'code_of': 'fd9f31483dc2', 'build_time': '2026-12-05T22:03:11Z', 'outdated': False}


def test_a_connector_that_lists_no_abilities_pairs_is_called_out_of_date_and_given_nothing(
        tmp_path):
    """A connector that lists no abilities lacks `several_printers`, the ability that stands
    for the whole release (the several printers design, "The moment this ships"): it pairs,
    and its syncs are answered with no job and no addition, so no printer is added to it;
    the page calls it out of date."""
    shop = AbilitiesShop(tmp_path, lists=False).connector_paired()
    answer = shop.relay.add_printer(ALEX, CONNECTOR, 'Shop H2S',
                                    dict(joined_steps.STAND_IN_VALUES), joined_steps.ADDITION)
    assert answer.status == 202, answer.body
    for _ in range(30):
        shop.tick()
    assert shop.loop.synced['printers'] == []
    assert settings_folder.load(shop.config_path).printers == []
    assert shop.printer_object()['state'] == 'no_printer'
    # No request carried the header, though every answer listed the relay's abilities.
    assert len(shop.heard.sent) > 5
    for path, headers in shop.heard.sent:
        assert abilities.HEADER not in headers, path
    for path, listed in shop.heard.answered:
        assert listed == abilities.write(abilities.RELAYS), path
    # The relay holds it to none; its code, unpacked here and so not known, decides nothing.
    assert not shop.relay.connector_can(CONNECTOR, 'several_printers')
    assert shop.connector_listed()['connector'] == {
        **UNPACKED, 'outdated': True}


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
    assert not any(shop.relay.connector_can(CONNECTOR, name) for name in three)
    printer = shop.printer_object()
    assert (printer['state'], printer['connector']['outdated']) == ('free', False)
    refused = shop.change({'access_code': 'NEWCODE9'})
    assert (refused.status, refused.body['code']) == (
        409, 'delivery.connection_change_unavailable')
    shop.ticks()
    assert shop.syncs() and all(body['connection_changes'] == [] for body in shop.syncs())
    assert shop.printer_object()['connection_change'] is None
    assert settings_folder.load(shop.config_path).printers[0].access_code == 'OLDCODE1'


def test_a_connector_restarted_with_its_abilities_is_no_longer_out_of_date(tmp_path):
    """A connector started before a deploy is out of date only until it is started again: each
    request heard replaces the list the relay keeps."""
    shop = AbilitiesShop(tmp_path, lists=False).connector_paired()
    assert shop.connector_listed()['connector']['outdated'] is True
    shop.loop.end()
    shop.lists = True
    shop.loop = shop.start_connector()
    shop.tick()
    assert shop.relay.connector_can(CONNECTOR, 'several_printers')
    assert shop.connector_listed()['connector'] == {
        **UNPACKED, 'outdated': False}
    shop.printer_added()                          # and now a printer is added to it
    assert shop.printer_object()['connector']['outdated'] is False
