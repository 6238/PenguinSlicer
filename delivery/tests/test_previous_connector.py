"""The printer connector as released against the new relay (the plan before other Onshape
groups, unit 2J1; the several printers design, "The moment this ships").

The run loop of the copy taken from `main` before several printers
(tests/previous_connector/, `make previous-connector`) is driven through the seams it takes
today (its clock, its relay client, its printer link: the stand-in printer) against the relay
of several printers, on one fake clock, from a home paired before the deploy: the
paired-printer record of before in the store, a delivery job sent and not yet collected, and a
print going at the printer whose delivery job was started before the deploy. It runs past the
overlap (`overlap_s`) and the removal of the paired-printer record, and on for a fake day; each
route that connector calls (the sync, telemetry, the ping, the start gate, the
acknowledgement) is called and its answer kept. Then the current code starts on the same home.

What it shows, which the relay's own test of the upgrade (relay/tests/test_relay_upgrade.py)
cannot: the connector as released, unchanged, reads every answer of the new relay without
harm to the printer, without a loop and without forgetting its token, and the current code
started on its home takes the printer up by `assign`. The exact behaviour is written into
unit 2J1's build record (docs/orchestration/before-other-teams/build/2J1.md)."""

import dataclasses
import json
from collections import Counter

import pytest

from penguin_delivery_connector import config as cfg
from penguin_delivery_connector.relay_client import RelayClient
from penguin_delivery_connector.run_loop import InlineExecutor, RunLoop
from penguin_delivery_relay import RelaySettings
from penguin_delivery_relay import outage as og
from previous_connector import config as old_cfg
from previous_connector import telemetry as old_telemetry
from previous_connector.relay_client import RelayClient as OldClient
from previous_connector.run_loop import InlineExecutor as OldInline
from previous_connector.run_loop import RunLoop as OldLoop

import connector_fakes
import joined_steps
from service_fakes import ALEX, CONNECTOR, GROUP, Bench, MemoryStore, sliced_file
from together.stand_in import StandInPrinter
from together.transport import InProcessSession

BASE = 'https://relay.test'
PAIRED_AT = '2026-11-28T18:00:00Z'
#: The paired-printer record of before (contracts/relay-caller.md as built), its serial made up.
LEGACY = {
    'format': 1, 'group': GROUP, 'connector': CONNECTOR, 'printer_name': 'Bambu Lab H2S',
    'printer_model': 'H2S', 'printer_serial': '0938ABCD00004F2A',
    'paired_by': {'user_key': ALEX.user_key, 'name': 'Alex Chen'}, 'paired_at': PAIRED_AT,
    'code_hash': None, 'token_collected_at': '2026-11-28T18:00:10Z',
    'token_key': None, 'silent_since': None, 'connector_os': 'Windows', 'last_ending': None,
}
PRINTER = og.printer_id(GROUP, CONNECTOR, PAIRED_AT)
WAITING, PRINTING = 'j0000a001', 'j0000a002'
FILE = 'Gusset_Plate-20261128-1205.gcode.3mf'
DATA = b'sliced file bytes'
#: A day of the fake clock, and the first stretch of it driven a second at a time.
DAY_S, FINE_S = 24 * 3600, 15 * 60


def job_of_before(job, **moments):
    """A delivery job's record as the relay of before wrote it: no `printer`."""
    record = {'format': 1, 'id': job, 'group': GROUP, 'connector': CONNECTOR,
              'slice': '5e2b8c19', 'file': FILE, 'size_bytes': len(DATA),
              'sha256': sliced_file(data=DATA).sha256,
              'sender': {'user_key': ALEX.user_key, 'name': 'Alex Chen'},
              'description': '8 instances of Gusset Plate', 'sent_at': '2026-11-28T18:10:00Z',
              'collected_at': None, 'cancel_asked_at': None, 'start_allowed_at': None,
              'start_allowed_to': None, 'start_sent_at': None, 'download': '1' * 32,
              'sequence': 1, 'ended_at': None, 'ended': None, 'final_report': None}
    record.update(moments)
    return record


class Heard(InProcessSession):
    """The in-process session, keeping each request's path and its answer's status with the
    fake time it was made at."""

    def __init__(self, app, clock):
        super().__init__(app)
        self.clock = clock
        self.heard = []

    def _send(self, method, url, **kwargs):
        response = super()._send(method, url, **kwargs)
        self.heard.append((self.clock(), self.calls[-1][1], response.status_code))
        return response


class Deployed:
    """The store as the relay of before left it, the relay of several printers started on it,
    the connector as released running from its home, and the stand-in printer printing the
    delivery job started before the deploy."""

    def __init__(self, tmp_path):
        store = MemoryStore()
        store.put(f'printer/paired/{GROUP}.json', json.dumps(LEGACY).encode())
        for record in (job_of_before(WAITING),
                       job_of_before(PRINTING, collected_at='2026-11-28T18:10:05Z',
                                     start_allowed_at='2026-11-28T18:10:20Z',
                                     start_allowed_to='shop-pc-1',
                                     start_sent_at='2026-11-28T18:10:21Z', sequence=6)):
            store.put(f'printer/deliveries/{GROUP}/{record["id"]}.json',
                      json.dumps(record).encode())
        self.bench = Bench(store=store, overlap=True,
                           settings=RelaySettings(end_settle_s=0.0, overlap_s=120.0))
        self.bench.files.add(sliced_file(data=DATA), DATA)
        self.relay = self.bench.relay
        self.mono = connector_fakes.FakeClock()
        self.session = Heard(self.relay.connector_app, self.bench.clock.now)
        self.printer = StandInPrinter()
        remote = f'Gusset_Plate-20261128-1205-{PRINTING}.gcode.3mf'
        self.printer.received[remote] = DATA
        assert self.printer.start(remote)
        self.printer.started.clear()                # started before the deploy
        self.printer.uploads.clear()
        self.home = tmp_path
        self.config_path = str(tmp_path / 'config.toml')
        # The token the connector holds: issued by the relay of before, under the same key
        # and claims (`connector`, `group`, `paired`), which the new relay keeps.
        self.token = self.relay.issue_token(CONNECTOR, GROUP, PAIRED_AT)
        old_cfg.save_config(old_cfg.ConnectorConfig(
            backend_url=BASE, token=self.token, connector_id=CONNECTOR,
            printer_ip='192.168.1.40', printer_serial=LEGACY['printer_serial'],
            access_code='40917253', printer_name='Bambu Lab H2S', printer_model='H2S'),
            path=self.config_path)
        self.logged = []
        config = old_cfg.load_config(self.config_path)
        self.client = OldClient(BASE, token=config.token, session=self.session)
        self.telemetry = old_telemetry.Telemetry(self.client, config, clock=self.mono,
                                                 wall=self.bench.clock.now, rand=lambda: 0.0,
                                                 boot='b71c0e2a',
                                                 platform={'os': 'Windows'})
        self.loop = OldLoop(config, self.client, self.printer, clock=self.mono,
                            sleep=self.advance, executor=OldInline(), rand=lambda: 0.5,
                            log=lambda *a: self.logged.append(' '.join(map(str, a))),
                            download_dir=str(tmp_path / 'downloads'),
                            start_record_path=str(tmp_path / 'start.json'),
                            telemetry=self.telemetry)

    def advance(self, seconds):
        self.bench.clock.advance(seconds)
        self.mono.advance(seconds)

    def drive(self, seconds, step=1):
        for _ in range(int(seconds // step)):
            self.advance(step)
            self.relay.tick()
            self.loop.tick()

    def progress(self, job):
        return self.relay.delivery(ALEX, job).body['progress']

    def printer_object(self):
        return self.relay.printers(ALEX).body['printers'][0]


@pytest.fixture(scope='module')
def deployed(tmp_path_factory):
    """The day driven, read by the tests below and changed by none of them."""
    return driven(tmp_path_factory.mktemp('home'))


def driven(home):
    shop = Deployed(home)
    shop.drive(FINE_S)                                    # a second at a time, past the overlap
    shop.fine = list(shop.session.heard)
    # The routes it calls besides the sync and telemetry, as it calls them: the ping (`status`),
    # the start gate for the job it was never handed, the acknowledgement of the going print.
    shop.routes = {}
    for route, call in (('ping', lambda: shop.client.ping()),
                        ('start', lambda: shop.client.start_gate(WAITING, 'shop-pc-1')),
                        ('ack', lambda: shop.client.ack(PRINTING, True))):
        made = len(shop.session.heard)
        try:
            shop.routes[route] = ('answered', call())
        except Exception as error:                    # noqa: BLE001  (its answer, recorded)
            shop.routes[route] = (type(error).__name__, str(error)[:120])
        shop.routes[route] += (shop.session.heard[made][2],)
    shop.drive(DAY_S - FINE_S, step=60)                   # on for the rest of the day
    return shop


def statuses(heard, path):
    return Counter(status for _at, called, status in heard if called == path)


def test_every_sync_and_telemetry_request_is_answered_200_and_nothing_else_is_asked(deployed):
    heard = deployed.session.heard
    assert statuses(heard, '/printer/connector/sync') == Counter(
        {200: statuses(heard, '/printer/connector/sync')[200]})
    assert statuses(heard, '/printer/connector/telemetry')[200] >= 1
    assert {status for _at, _path, status in heard} == {200} | {
        status for _route, (_how, _value, status) in deployed.routes.items()}
    assert {path for _at, path, _status in heard} == {
        '/printer/connector/sync', '/printer/connector/telemetry', '/printer/connector/ping',
        f'/printer/connector/jobs/{WAITING}/start', f'/printer/connector/jobs/{PRINTING}/ack'}


def test_the_routes_it_calls_beside_answer_as_recorded(deployed):
    # The ping answers, the connector not counted online (its syncs, answered with the word
    # that it must restart, are not taken as heard); the start gate of the job ended for want
    # of a restart is `unknown`, which the connector reads as no start; the acknowledgement of
    # the going print's job is answered `404`, read as a job no longer held.
    assert deployed.routes == {
        'ping': ('answered', {'ok': True, 'online': False, 'waiting': True}, 200),
        'start': ('answered', 'unknown', 404),
        'ack': ('answered', False, 404)}


def test_it_keeps_its_token_and_its_printer_in_its_settings_file(deployed):
    kept = old_cfg.load_config(deployed.config_path)
    assert kept.token == deployed.token
    assert kept.printer_serial == LEGACY['printer_serial']
    assert deployed.client.token == deployed.token


def test_nothing_it_does_reaches_the_printer(deployed):
    printer = deployed.printer
    assert (printer.started, printer.uploads, printer.deleted, printer.stops) == ([], [], [], 0)


def test_the_job_not_yet_started_ends_with_the_word_that_it_must_restart(deployed):
    progress = deployed.progress(WAITING)
    assert (progress['state'], progress['error']['code']) == (
        'failed', 'delivery.connector_needs_restart')
    assert deployed.printer_object()['outage']['case'] == 'connector_needs_restart'


def test_the_going_prints_job_stays_live_and_the_record_of_before_is_removed(deployed):
    assert deployed.progress(PRINTING)['state'] == 'running'
    assert f'printer/paired/{GROUP}.json' not in deployed.bench.store.records
    assert deployed.bench.log.events('paired_printer_record_removed')


def test_it_does_not_loop(deployed):
    """Within its own rhythm: a sync every five seconds of an idle connector (twelve a
    minute), telemetry at most every ten, no 429 of the relay's limits."""
    per_minute = Counter(int(at // 60) for at, path, _status in deployed.fine
                         if path == '/printer/connector/sync')
    assert per_minute and max(per_minute.values()) <= 12, per_minute
    telemetry = Counter(int(at // 60) for at, path, _status in deployed.fine
                        if path == '/printer/connector/telemetry')
    assert max(telemetry.values()) <= 6
    assert 429 not in {status for _at, _path, status in deployed.session.heard}
    assert deployed.bench.log.events('loop_guard_tripped') == []


def start_the_current_code(shop):
    """The restart of the connector as released: the current code on the same home."""
    config = cfg.load_config(shop.config_path)
    assert config.token == shop.token
    client = RelayClient(BASE, token=config.token, session=shop.session)
    shop.loop = RunLoop(config, client, shop.printer, clock=shop.mono, sleep=shop.advance,
                        executor=InlineExecutor(), rand=lambda: 0.5,
                        log=lambda *a: shop.logged.append(' '.join(map(str, a))),
                        download_dir=str(shop.home / 'downloads2'),
                        start_record_path=str(shop.home / 'start.json'))


def test_a_move_needs_nothing_at_the_computer(tmp_path):
    """Moved while the connector as released runs, which is given no token before it is
    restarted: it goes on being served with the one it has, and the current code started on
    its home takes its printer up in the other configuration."""
    shop = Deployed(tmp_path)
    shop.drive(10)
    moved = shop.relay.move_connector(ALEX, CONNECTOR, joined_steps.MOVED_TO,
                                      from_name='6238', to_name='FRC 1678')
    assert moved.status == 200, moved.body
    made = len(shop.session.heard)
    shop.drive(FINE_S)
    assert statuses(shop.session.heard[made:], '/printer/connector/sync').keys() == {200}
    assert old_cfg.load_config(shop.config_path).token == shop.token
    shop.printer.finish()
    start_the_current_code(shop)
    shop.drive(30)
    there = dataclasses.replace(ALEX, group=joined_steps.MOVED_TO)
    listed = shop.relay.printers(there).body['printers']
    assert [(p['id'], p['state']) for p in listed] == [(PRINTER, 'free')]
    assert shop.relay.read_token(cfg.load_config(shop.config_path).token) == (
        CONNECTOR, joined_steps.MOVED_TO)


def test_the_current_code_started_on_its_home_takes_the_printer_up_and_prints(tmp_path):
    """The print ends before the restart; the current code, started on the same home (its
    settings file of before, the same token), is given its printer's id by `assign`, ends the
    going print's job from the printer's own word, and a send goes through. (A day of its
    own: it changes what the tests above read.)"""
    shop = driven(tmp_path)
    shop.printer.finish()
    start_the_current_code(shop)
    shop.drive(30)
    assert [p.printer for p in cfg.load_config(shop.config_path).printers] == [PRINTER]
    listed = shop.relay.printers(ALEX).body['printers']
    assert [(p['id'], p['state']) for p in listed] == [(PRINTER, 'free')]
    assert shop.progress(PRINTING)['state'] == 'done'
    shop.bench.files.add(sliced_file('6f3c9d20', data=DATA), DATA)
    sent = shop.relay.send(ALEX, sliced_file('6f3c9d20', data=DATA))
    assert sent.status == 202, sent.body
    shop.drive(30)
    assert [name for name in shop.printer.started if sent.body['delivery']['id'] in name]
