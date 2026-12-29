"""The world of the table of required orderings (the several printers design, "Adding and
removing across a restart", "Tests: the orderings required"): a connector's process (harness/)
and the relay on one fake clock, the store in memory shared between two relays, the page's calls
made by a fake tab, and a fake network between the connector and the relays that holds, drops
or repeats each request and each answer until the test says (link_faults.FaultyLink). No test
waits on a real interval.

`World` holds them: `relay` the relay answering now (a `Bench`), `other` a second one on the
same store during a deploy's overlap, `connector` the connector's process running from its home
(a restart ends it, and the next reads what it wrote there), `link` the network, `tab` the
page's calls with what each answered. The check of an added printer runs at once, unless
`checks_held`: then at `run_checks()`. `settled()` is the table's stated end, checked at the end
of each test.
"""

import json
from collections import Counter

from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import pairing
from penguin_delivery_relay import RelaySettings
from penguin_delivery_relay import printer_records as prc

import connector_fakes
from harness import Connector, Messages
from link_faults import BASE, CountingPrinter, FaultyLink
from service_fakes import ALEX, CODE, CONNECTOR, GROUP, KEY, Bench, Clock, MemoryStore, \
    SlicedFiles, sliced_file
from penguin_delivery_relay import SecretKeys

#: The relays' settings: the overlap of a deploy kept (each reads the store anew while another
#: may write it), an end read at once.
SETTINGS = RelaySettings(end_settle_s=0.0, overlap_s=120.0)
SERIALS = ('0938TESTPRINTR1', '0938TESTPRINTR2', '0938TESTPRINTR3')
DATA = b'sliced bytes of the orderings'


def values(serial=SERIALS[0], access_code='73915820'):
    return {'serial': serial, 'address': '192.168.1.52', 'access_code': access_code}


def addition(number):
    return f'c{number:016x}'


class Tab:
    """The page's calls, as the front server makes them, each answer kept."""

    def __init__(self, world):
        self.world = world
        self.answers = []

    def call(self, name, *args, relay=None, asker=ALEX, **kwargs):
        relay = relay or self.world.relay
        answer = getattr(relay.relay, name)(asker, *args, **kwargs)
        self.answers.append((name, answer))
        return answer

    def add(self, number=1, serial=SERIALS[0], name='Garage H2S', connector=CONNECTOR,
            relay=None, access_code='73915820'):
        return self.call('add_printer', connector, name, values(serial, access_code),
                         addition(number), relay=relay)

    def remove(self, printer, relay=None, asker=ALEX):
        return self.call('remove_printer', printer, relay=relay, asker=asker)

    def remove_connector(self, pairing, relay=None):
        return self.call('remove_connector', CONNECTOR, pairing, relay=relay)

    def listed(self, relay=None):
        return (relay or self.world.relay).relay.printers(ALEX).body


class World:
    def __init__(self, tmp_path, *, check=None):
        self.tmp_path = tmp_path
        self.clock = Clock()
        self.mono = connector_fakes.FakeClock()
        self.store = MemoryStore()
        self.files = SlicedFiles(self.clock)
        self.keys = SecretKeys(current=KEY)
        #: Every history entry handed to the caller's writer: (group, user, entry, lines).
        self.history = []
        self.relay = self.new_relay()
        self.other = None
        self.link = FaultyLink(self.relay.relay.connector_app, self)
        #: Their prints go on until the test ends them.
        self.printers = {serial: CountingPrinter(self, print_seconds=float('inf'))
                         for serial in SERIALS}
        self.checked = []
        self.check = check or self.applied
        self.checks_held = False
        self.config_path = str(tmp_path / 'config.toml')
        self.code_path = str(tmp_path / 'pairing-code.json')
        cfg.save_config(cfg.ConnectorConfig(backend_url=BASE, connector_id=CONNECTOR),
                        path=self.config_path)
        self.codes = [CODE] + [f'NEWC0DE{n}' for n in range(1, 10)]
        self.tab = Tab(self)
        self.logged = []
        self.connector = None
        self.start_connector()

    # -- the clocks -------------------------------------------------------------------------

    def __call__(self):
        return self.clock.now()

    def advance(self, seconds):
        before = self.clock.now()
        self.clock.advance(seconds)
        self.mono.advance(seconds)
        tick = SETTINGS.tick_s
        if int((before - self.started) // tick) != int((self.clock.now() - self.started) // tick):
            for bench in self.relays():
                bench.relay.tick()

    @property
    def started(self):
        return 0.0

    # -- the parts --------------------------------------------------------------------------

    def new_relay(self):
        bench = Bench(store=self.store, clock=self.clock, files=self.files, keys=self.keys,
                      settings=SETTINGS, overlap=True)
        bench.relay.history = self.write_history
        return bench

    def write_history(self, group, user, entry, lines):
        self.history.append((group, user, entry, lines))
        return True

    def relays(self):
        return [bench for bench in (self.relay, self.other) if bench is not None]

    def deploy(self, *, overlap=False):
        """A new relay on the same store answers the connector from now on; with `overlap`
        the old one stays alive (`other`), else it is stopped."""
        new = self.new_relay()
        if overlap:
            self.other = self.relay
        else:
            self.relay.relay.stop()
        self.relay = new
        self.link.use_app(new.relay.connector_app)
        return new

    def route_to(self, bench):
        """The connector's requests reach this relay from now on (a deploy's overlap)."""
        self.link.use_app(bench.relay.connector_app)

    def applied(self, address, ports, serial):
        self.checked.append(serial)
        return 'applied'

    def start_connector(self):
        """A connector's process starting from its home; the one that ran is ended."""
        if self.connector is not None:
            self.connector.end()
        self.connector = Connector(
            self.tmp_path, self.link, now=self.mono, wall=self, sleep=self.sleep,
            printers=[Messages(self, printer, serial=serial)
                      for serial, printer in self.printers.items()],
            code=self.codes.pop(0), new_codes=self.codes[:3], additions='held',
            check=lambda *asked: self.check(*asked), said=self.logged.append)
        return self.connector

    def run_checks(self):
        """The checks of added printers that wait, carried out."""
        while self.connector.do('addition')['ran']:
            pass

    def let_checks_run(self):
        """The checks that wait, and each later one at once."""
        self.checks_held = False
        self.run_checks()

    def pair_command(self, code):
        """`pair` run on the connector's computer, which it does only while the connector is
        not running: the token goes, the printers stay, and the connector started next offers
        the code. (The code is given, where the command draws one.)"""
        self.connector.end()
        config = cfg.load_config(self.config_path)
        config.token = ''
        cfg.save_config(config, path=self.config_path)
        pairing.save_code(self.code_path, code)
        self.start_connector()

    def sleep(self, seconds):
        self.advance(seconds)

    def tick(self, seconds=1):
        self.advance(seconds)
        self.connector_tick()

    def connector_tick(self):
        self.connector.tick()
        if not self.checks_held:
            self.run_checks()

    def drive(self, seconds, until=None):
        for _ in range(int(seconds)):
            if until is not None and until():
                return True
            self.tick()
        return until() if until is not None else None

    # -- the steps ----------------------------------------------------------------------------

    def paired(self):
        """The connector paired: its code offered, typed on the page, its token collected and
        its first sync made."""
        self.connector_tick()
        assert self.tab.call('pair_connector', self.code, 'Shop').status == 201
        made = len(self.link.delivered)
        assert self.drive(60, lambda: self.token and any(
            path.endswith('/sync') for _m, path in self.link.delivered[made:]))
        return self

    def added(self, number=1, serial=SERIALS[0], name=None):
        """A printer added and listed; its id."""
        answer = self.tab.add(number, serial, name=name or f'Printer {number}')
        assert answer.status == 202, answer.body
        printer = answer.body['printer']
        assert self.drive(60, lambda: self.record(printer)['state'] == 'added'), \
            self.record(printer)
        return printer

    def pairing(self):
        return self.store.json(prc.connector_name(GROUP, CONNECTOR))['paired_at']

    def send(self, printer=None):
        sliced = sliced_file(f'{len(self.tab.answers):08x}', data=DATA)
        self.files.add(sliced, DATA)
        return self.tab.call('send', sliced, None, printer=printer)

    # -- what is where ------------------------------------------------------------------------

    @property
    def token(self):
        """The connector's token, None without one."""
        return cfg.load_config(self.config_path).token or None

    @property
    def code(self):
        """The pairing code the connector shows and offers."""
        return pairing.load_code(self.code_path)

    def collected(self, printer):
        """Has the connector collected the addition of `printer`? A sync answer that reached
        it handed the addition out, or it says itself that it checks it."""
        given = (self.connector.answer('sync') or {}).get('connection_changes') or ()
        return self.checking(printer) or any(
            change['printer'] == printer and change.get('add') for change in given)

    def checking(self, printer):
        """Did the connector's last sync say that it checks the addition of `printer`?"""
        return printer in (self.connector.synced or {}).get('checking', ())

    def record(self, printer):
        name = prc.printer_name(GROUP, printer)
        return self.store.json(name) if name in self.store.records else None

    def records(self):
        prefix = prc.printers_prefix(GROUP)
        return {name[len(prefix):-len('.json')]: self.store.json(name)
                for name in self.store.records if name.startswith(prefix)}

    def held(self):
        """The printers the settings file holds: id -> entry."""
        return {entry.printer: entry for entry in cfg.load_config(self.config_path).printers}

    def settled(self):
        """The table's stated end: the printer in both the records and the settings file or in
        neither (or kept as unknown); no printer on the page that is in no settings file; no
        record `removing` once its connector was heard from; one history entry for each
        change."""
        held = self.held()
        known = {printer for printer, entry in held.items() if not entry.unknown}
        added = {printer for printer, record in self.records().items()
                 if record['state'] == 'added'}
        assert known == added, (known, added)
        removing = [p for p, r in self.records().items() if r['state'] == 'removing']
        assert removing == [], removing
        listed = {p['id'] for p in self.tab.listed()['printers']}
        assert listed <= known, (listed, known)
        entries = Counter(entry for _group, _user, entry, _lines in self.history)
        assert all(count == 1 for count in entries.values()), entries
        assert all(not entry.unknown or printer not in listed for printer, entry in held.items())
        return held

    def access_codes_written(self):
        return [entry.access_code for entry in cfg.load_config(self.config_path).printers]

    def lines(self, event):
        return [fields for bench in self.relays() for fields in bench.log.events(event)]


def file_text(path):
    with open(path, encoding='utf-8') as handle:
        return handle.read()


def dumped(world):
    return json.dumps({name: world.store.json(name) for name in world.store.records})
